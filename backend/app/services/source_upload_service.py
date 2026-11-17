
import hashlib
import tempfile

from pathlib import Path

from fastapi import UploadFile

from app.services.archive_service import (
    MAX_ARCHIVE_SIZE,
    CHUNK_SIZE,
)


class SourceUploadError(Exception):
    """Raised when a source archive upload fails."""


async def save_uploaded_archive(
    upload: UploadFile,
    temporary_dir: str | Path,
) -> tuple[Path, str]:
    """
    Stream an uploaded archive to a server-generated temporary file.

    Returns:
        Temporary archive path and SHA-256 hash.
    """

    temporary_path = None
    sha256 = hashlib.sha256()
    total_size = 0

    try:
        temporary_dir = Path(temporary_dir).resolve()

        if not temporary_dir.is_dir():
            raise SourceUploadError(
                "Temporary upload directory does not exist"
            )

        with tempfile.NamedTemporaryFile(
            mode="wb",
            suffix=".zip",
            prefix="securerelease-upload-",
            dir=temporary_dir,
            delete=False,
        ) as temporary_file:

            temporary_path = Path(temporary_file.name)

            while True:
                chunk = await upload.read(CHUNK_SIZE)

                if not chunk:
                    break

                total_size += len(chunk)

                if total_size > MAX_ARCHIVE_SIZE:
                    raise SourceUploadError(
                        "Uploaded archive exceeds the 100 MB limit"
                    )

                sha256.update(chunk)
                temporary_file.write(chunk)

        if total_size == 0:
            raise SourceUploadError(
                "Uploaded archive is empty"
            )

        return temporary_path, sha256.hexdigest()

    except Exception:
        if temporary_path is not None:
            temporary_path.unlink(missing_ok=True)

        raise

    finally:
        await upload.close()
