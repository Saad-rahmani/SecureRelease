
import hashlib
import io

import pytest
from fastapi import UploadFile

from app.services.source_upload_service import (
    SourceUploadError,
    save_uploaded_archive,
)


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_valid_upload_is_saved(tmp_path):
    content = b"test zip archive content"

    upload = UploadFile(
        filename="project.zip",
        file=io.BytesIO(content)
    )

    saved_path, file_hash = await save_uploaded_archive(
        upload,
        tmp_path
    )

    assert saved_path.exists()
    assert saved_path.read_bytes() == content
    assert file_hash == hashlib.sha256(content).hexdigest()


@pytest.mark.anyio
async def test_empty_upload_is_rejected(tmp_path):
    upload = UploadFile(
        filename="empty.zip",
        file=io.BytesIO(b"")
    )

    with pytest.raises(SourceUploadError):
        await save_uploaded_archive(upload, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_oversized_upload_is_rejected(tmp_path, monkeypatch):
    import app.services.source_upload_service as upload_service

    monkeypatch.setattr(
        upload_service,
        "MAX_ARCHIVE_SIZE",
        10
    )

    upload = UploadFile(
        filename="large.zip",
        file=io.BytesIO(b"A" * 11)
    )

    with pytest.raises(SourceUploadError):
        await save_uploaded_archive(upload, tmp_path)

    assert list(tmp_path.iterdir()) == []


@pytest.mark.anyio
async def test_upload_uses_server_generated_filename(tmp_path):
    upload = UploadFile(
        filename="../../malicious.zip",
        file=io.BytesIO(b"test content")
    )

    saved_path, _ = await save_uploaded_archive(
        upload,
        tmp_path
    )

    assert saved_path.parent == tmp_path.resolve()
    assert saved_path.name != "../../malicious.zip"
    assert saved_path.suffix == ".zip"


@pytest.mark.anyio
async def test_temporary_file_is_cleaned_after_write_failure(
    tmp_path
):
    import app.services.source_upload_service as upload_service

    class FailingUpload:
        async def read(self, size=-1):
            raise RuntimeError("Simulated upload failure")

        async def close(self):
            pass

    with pytest.raises(RuntimeError):
        await upload_service.save_uploaded_archive(
            FailingUpload(),
            tmp_path
        )

    assert list(tmp_path.iterdir()) == []
