
import shutil
import stat
import tempfile
import unicodedata
import zipfile

from pathlib import Path, PurePosixPath


# Archive security limits
MAX_ARCHIVE_SIZE = 100 * 1024 * 1024
MAX_EXTRACTED_SIZE = 500 * 1024 * 1024
MAX_FILE_SIZE = 100 * 1024 * 1024
MAX_FILES = 5000
MAX_COMPRESSION_RATIO = 100
CHUNK_SIZE = 1024 * 1024


# Windows reserved device names
WINDOWS_RESERVED_NAMES = {
    "CON",
    "PRN",
    "AUX",
    "NUL",
    *(f"COM{i}" for i in range(1, 10)),
    *(f"LPT{i}" for i in range(1, 10)),
    "COM¹",
    "COM²",
    "COM³",
    "LPT¹",
    "LPT²",
    "LPT³",
}


class ArchiveValidationError(Exception):
    """Raised when an uploaded archive violates security rules."""


def _validate_archive_path(filename: str) -> PurePosixPath:
    """Validate a ZIP entry path against traversal and platform-specific attacks."""

    if not filename or "\x00" in filename:
        raise ArchiveValidationError("Invalid archive entry name")

    # ZIP paths must use forward slashes.
    if "\\" in filename:
        raise ArchiveValidationError("Backslashes are not allowed in paths")

    # Reject absolute paths and Windows drive/UNC-style paths.
    if filename.startswith("/"):
        raise ArchiveValidationError("Absolute paths are not allowed")

    # Only a single trailing slash is allowed for directory entries.
    is_directory = filename.endswith("/")
    raw_path = filename[:-1] if is_directory else filename

    if not raw_path:
        raise ArchiveValidationError("Invalid archive path")

    raw_parts = raw_path.split("/")

    # Validate raw components before PurePosixPath normalises them.
    for part in raw_parts:

        if part in ("", ".", ".."):
            raise ArchiveValidationError("Invalid or traversing archive path")

        # Reject Windows drive syntax and alternate data streams.
        if ":" in part:
            raise ArchiveValidationError("Colon characters are not allowed in paths")

        # Reject Windows-invalid filename characters and control characters.
        if any(
            ord(char) < 32 or char in '<>:"|?*'
            for char in part
        ):
            raise ArchiveValidationError("Invalid filename characters")

        # Windows ignores trailing spaces and dots in many filesystem operations.
        if part.endswith((" ", ".")):
            raise ArchiveValidationError(
                "Trailing spaces and dots are not allowed"
            )

        # Reject Windows reserved device names, including names with extensions.
        device_name = part.split(".", 1)[0].upper()

        if device_name in WINDOWS_RESERVED_NAMES:
            raise ArchiveValidationError(
                "Windows reserved device names are not allowed"
            )

        # Reject Unicode names that are not in canonical NFC form.
        if unicodedata.normalize("NFC", part) != part:
            raise ArchiveValidationError(
                "Non-normalised Unicode filenames are not allowed"
            )

    path = PurePosixPath(*raw_parts)

    if path.is_absolute() or not path.parts:
        raise ArchiveValidationError("Invalid archive path")

    return path


def _path_collision_key(path: PurePosixPath) -> tuple[str, ...]:
    """Build a case-insensitive path key for collision detection."""

    return tuple(
        unicodedata.normalize("NFC", part).casefold()
        for part in path.parts
    )


def extract_zip_safely(
    archive_path: str | Path,
    destination_dir: str | Path,
) -> Path:
    """
    Validate and safely extract a ZIP archive.

    Extraction happens in a temporary directory.
    The final destination is created only after successful extraction.
    """

    archive_path = Path(archive_path).resolve()
    destination_dir = Path(destination_dir).resolve()

    if not archive_path.is_file():
        raise ArchiveValidationError("Archive file does not exist")

    if archive_path.stat().st_size > MAX_ARCHIVE_SIZE:
        raise ArchiveValidationError("Archive exceeds maximum allowed size")

    if destination_dir.exists():
        raise ArchiveValidationError("Destination directory already exists")

    destination_parent = destination_dir.parent

    if not destination_parent.is_dir():
        raise ArchiveValidationError(
            "Destination parent directory does not exist"
        )

    temporary_dir = None

    try:
        with zipfile.ZipFile(archive_path, "r") as archive:

            entries = archive.infolist()

            if len(entries) > MAX_FILES:
                raise ArchiveValidationError(
                    "Archive contains too many entries"
                )

            total_declared_size = 0
            validated_entries = []
            seen_paths = set()
            file_paths = set()

            # Validate every entry before extracting anything.
            for entry in entries:

                relative_path = _validate_archive_path(entry.filename)
                collision_key = _path_collision_key(relative_path)

                if collision_key in seen_paths:
                    raise ArchiveValidationError(
                        "Duplicate or case-colliding archive path detected"
                    )

                seen_paths.add(collision_key)

                if entry.flag_bits & 0x1:
                    raise ArchiveValidationError(
                        "Encrypted ZIP entries are not allowed"
                    )

                unix_mode = entry.external_attr >> 16
                file_type = stat.S_IFMT(unix_mode)

                if file_type not in (0, stat.S_IFREG, stat.S_IFDIR):
                    raise ArchiveValidationError(
                        "Special files and symbolic links are not allowed"
                    )

                if entry.is_dir():
                    if file_type == stat.S_IFREG:
                        raise ArchiveValidationError(
                            "Invalid directory entry"
                        )
                elif file_type == stat.S_IFDIR:
                    raise ArchiveValidationError(
                        "Invalid file entry"
                    )

                if entry.file_size < 0 or entry.compress_size < 0:
                    raise ArchiveValidationError(
                        "Invalid archive entry size"
                    )

                if entry.file_size > MAX_FILE_SIZE:
                    raise ArchiveValidationError(
                        "File exceeds maximum allowed size"
                    )

                total_declared_size += entry.file_size

                if total_declared_size > MAX_EXTRACTED_SIZE:
                    raise ArchiveValidationError(
                        "Extracted archive exceeds maximum allowed size"
                    )

                if entry.file_size > 0:

                    if entry.compress_size == 0:
                        raise ArchiveValidationError(
                            "Invalid compression size"
                        )

                    ratio = entry.file_size / entry.compress_size

                    if ratio > MAX_COMPRESSION_RATIO:
                        raise ArchiveValidationError(
                            "Suspicious compression ratio detected"
                        )

                if not entry.is_dir():
                    file_paths.add(collision_key)

                validated_entries.append((entry, relative_path))

            # Reject paths whose parent is already a file.
            for entry, relative_path in validated_entries:

                collision_key = _path_collision_key(relative_path)

                for index in range(1, len(collision_key)):

                    parent_key = collision_key[:index]

                    if parent_key in file_paths:
                        raise ArchiveValidationError(
                            "Archive contains conflicting file paths"
                        )

            # Extract into a temporary directory.
            temporary_dir = Path(
                tempfile.mkdtemp(
                    prefix=".securerelease-",
                    dir=destination_parent,
                )
            )

            actual_total_size = 0

            for entry, relative_path in validated_entries:

                output_path = temporary_dir.joinpath(
                    *relative_path.parts
                )

                if entry.is_dir():
                    output_path.mkdir(parents=True, exist_ok=True)
                    continue

                output_path.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                extracted_size = 0

                with archive.open(entry, "r") as source:
                    with output_path.open("xb") as destination:

                        while True:
                            chunk = source.read(CHUNK_SIZE)

                            if not chunk:
                                break

                            extracted_size += len(chunk)
                            actual_total_size += len(chunk)

                            if extracted_size > entry.file_size:
                                raise ArchiveValidationError(
                                    "Extracted file exceeds declared size"
                                )

                            if extracted_size > MAX_FILE_SIZE:
                                raise ArchiveValidationError(
                                    "Extracted file exceeds maximum allowed size"
                                )

                            if actual_total_size > MAX_EXTRACTED_SIZE:
                                raise ArchiveValidationError(
                                    "Actual extracted size exceeds maximum allowed size"
                                )

                            destination.write(chunk)

                if extracted_size != entry.file_size:
                    raise ArchiveValidationError(
                        "Extracted file size does not match archive metadata"
                    )

        # Publish only after successful extraction and validation.
        temporary_dir.rename(destination_dir)
        temporary_dir = None

        return destination_dir

    except (zipfile.BadZipFile, zipfile.LargeZipFile) as exc:
        raise ArchiveValidationError(
            "Invalid or unsupported ZIP archive"
        ) from exc

    except (OSError, RuntimeError) as exc:
        raise ArchiveValidationError(
            f"Archive extraction failed: {exc}"
        ) from exc

    finally:
        if temporary_dir is not None:
            shutil.rmtree(temporary_dir, ignore_errors=True)
