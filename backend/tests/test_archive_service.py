
import stat
import zipfile

import pytest

from app.services.archive_service import (
    ArchiveValidationError,
    extract_zip_safely,
)


@pytest.fixture
def archive_factory(tmp_path):
    """Create ZIP archives for security testing."""

    def create_archive(name, entries):
        archive_path = tmp_path / name

        with zipfile.ZipFile(archive_path, "w") as archive:
            for filename, content in entries:
                archive.writestr(filename, content)

        return archive_path

    return create_archive


def test_extract_valid_archive(tmp_path, archive_factory):
    archive = archive_factory(
        "valid.zip",
        [
            ("app.py", "print('Hello SecureRelease')"),
            ("requirements.txt", "fastapi"),
        ],
    )

    destination = tmp_path / "projects" / "project_1"
    destination.parent.mkdir()

    result = extract_zip_safely(archive, destination)

    assert result == destination
    assert (destination / "app.py").read_text() == (
        "print('Hello SecureRelease')"
    )
    assert (destination / "requirements.txt").read_text() == "fastapi"


def test_reject_path_traversal(tmp_path, archive_factory):
    archive = archive_factory(
        "traversal.zip",
        [("../malicious.txt", "malicious content")],
    )

    destination = tmp_path / "projects" / "project_2"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()
    assert not (tmp_path / "malicious.txt").exists()


def test_reject_absolute_path(tmp_path, archive_factory):
    archive = archive_factory(
        "absolute.zip",
        [("/outside.txt", "malicious content")],
    )

    destination = tmp_path / "projects" / "project_3"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_symbolic_link(tmp_path):
    archive_path = tmp_path / "symlink.zip"

    info = zipfile.ZipInfo("malicious_link")
    info.create_system = 3
    info.external_attr = (stat.S_IFLNK | 0o777) << 16

    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr(info, "/etc/passwd")

    destination = tmp_path / "projects" / "project_4"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive_path, destination)

    assert not destination.exists()


def test_reject_existing_destination(tmp_path, archive_factory):
    archive = archive_factory(
        "existing.zip",
        [("app.py", "print('test')")],
    )

    destination = tmp_path / "projects" / "project_5"
    destination.mkdir(parents=True)

    with pytest.raises(
        ArchiveValidationError,
        match="already exists",
    ):
        extract_zip_safely(archive, destination)


def test_reject_too_many_entries(
    tmp_path,
    archive_factory,
    monkeypatch,
):
    from app.services import archive_service

    monkeypatch.setattr(
        archive_service,
        "MAX_FILES",
        2,
    )

    archive = archive_factory(
        "many_files.zip",
        [
            ("one.txt", "1"),
            ("two.txt", "2"),
            ("three.txt", "3"),
        ],
    )

    destination = tmp_path / "projects" / "project_6"
    destination.parent.mkdir()

    with pytest.raises(
        ArchiveValidationError,
        match="too many entries",
    ):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_invalid_zip(tmp_path):
    archive_path = tmp_path / "invalid.zip"
    archive_path.write_text("This is not a ZIP archive")

    destination = tmp_path / "projects" / "project_7"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive_path, destination)

    assert not destination.exists()


# Additional Windows-specific security tests


def test_reject_windows_drive_path(tmp_path, archive_factory):
    archive = archive_factory(
        "drive_path.zip",
        [("C:/Windows/system32/malicious.txt", "malicious")],
    )

    destination = tmp_path / "projects" / "project_8"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_alternate_data_stream(tmp_path, archive_factory):
    archive = archive_factory(
        "ads.zip",
        [("app.py:malicious", "malicious content")],
    )

    destination = tmp_path / "projects" / "project_9"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


@pytest.mark.parametrize(
    "filename",
    [
        "CON",
        "NUL.txt",
        "COM1.log",
        "LPT1",
        "folder/PRN.txt",
    ],
)
def test_reject_windows_reserved_names(
    tmp_path,
    archive_factory,
    filename,
):
    archive = archive_factory(
        "reserved.zip",
        [(filename, "malicious content")],
    )

    destination = tmp_path / "projects" / "reserved"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


@pytest.mark.parametrize(
    "filename",
    [
        "filename.",
        "filename ",
        "folder/name. ",
    ],
)
def test_reject_trailing_dots_and_spaces(
    tmp_path,
    archive_factory,
    filename,
):
    archive = archive_factory(
        "trailing_chars.zip",
        [(filename, "content")],
    )

    destination = tmp_path / "projects" / "trailing"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_case_insensitive_filename_collision(
    tmp_path,
    archive_factory,
):
    archive = archive_factory(
        "case_collision.zip",
        [
            ("Readme.txt", "first"),
            ("README.txt", "second"),
        ],
    )

    destination = tmp_path / "projects" / "case_collision"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_non_normalized_unicode_filename(
    tmp_path,
    archive_factory,
):
    # The final character is represented as 'e' + combining accent.
    decomposed_filename = "cafe\u0301.txt"

    archive = archive_factory(
        "unicode.zip",
        [(decomposed_filename, "content")],
    )

    destination = tmp_path / "projects" / "unicode"
    destination.parent.mkdir()

    with pytest.raises(
        ArchiveValidationError,
        match="Unicode",
    ):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_nested_path_traversal(
    tmp_path,
    archive_factory,
):
    archive = archive_factory(
        "nested_traversal.zip",
        [("src/modules/../../outside.txt", "malicious")],
    )

    destination = tmp_path / "projects" / "nested_traversal"
    destination.parent.mkdir()

    with pytest.raises(ArchiveValidationError):
        extract_zip_safely(archive, destination)

    assert not destination.exists()


def test_reject_file_directory_conflict(
    tmp_path,
    archive_factory,
):
    archive = archive_factory(
        "file_directory_conflict.zip",
        [
            ("src", "this is a file"),
            ("src/app.py", "this requires src to be a directory"),
        ],
    )

    destination = tmp_path / "projects" / "conflict"
    destination.parent.mkdir()

    with pytest.raises(
        ArchiveValidationError,
        match="conflicting file paths",
    ):
        extract_zip_safely(archive, destination)

    assert not destination.exists()
