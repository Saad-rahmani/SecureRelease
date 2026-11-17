
import io
import zipfile

import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.api import uploads


# Isolated in-memory SQLite database.
engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def create_zip(files):
    """Create an in-memory ZIP archive."""

    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        for filename, content in files.items():
            archive.writestr(filename, content)

    buffer.seek(0)
    return buffer


@pytest.fixture
def client(tmp_path, monkeypatch):
    Base.metadata.create_all(bind=engine)

    # Redirect application storage to pytest's temporary directory.
    test_storage = tmp_path / "storage"
    monkeypatch.setattr(uploads, "STORAGE_ROOT", test_storage)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)


def create_test_project(client):
    response = client.post(
        "/projects/",
        json={
            "name": "Upload Test Project",
            "description": "Testing source uploads",
            "repository_url": "https://github.com/example/upload-test",
        },
    )

    assert response.status_code == 201
    return response.json()["id"]


def upload_archive(client, project_id, filename, files):
    """Upload a ZIP archive and return the API response."""

    archive = create_zip(files)

    return client.post(
        f"/projects/{project_id}/source",
        files={
            "file": (filename, archive, "application/zip"),
        },
    )


def test_upload_valid_source_archive(client):
    project_id = create_test_project(client)

    response = upload_archive(
        client,
        project_id,
        "source.zip",
        {
            "app.py": "print('SecureRelease')",
            "requirements.txt": "fastapi",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["duplicate"] is False
    assert data["project_id"] == project_id
    assert data["version"] == 1
    assert data["source_version_id"] > 0
    assert len(data["sha256"]) == 64

    extracted_dir = (
        uploads.STORAGE_ROOT
        / "projects"
        / f"project_{project_id}"
        / "source_v1"
    )

    assert (extracted_dir / "app.py").read_text() == (
        "print('SecureRelease')"
    )
    assert (extracted_dir / "requirements.txt").read_text() == "fastapi"


def test_duplicate_source_archive_is_not_registered_twice(client):
    project_id = create_test_project(client)

    archive_contents = {
        "app.py": "print('same source')",
    }

    first_response = upload_archive(
        client,
        project_id,
        "first.zip",
        archive_contents,
    )

    second_response = upload_archive(
        client,
        project_id,
        "second.zip",
        archive_contents,
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 200

    first_data = first_response.json()
    second_data = second_response.json()

    assert second_data["duplicate"] is True
    assert (
        second_data["source_version_id"]
        == first_data["source_version_id"]
    )
    assert second_data["version"] == 1

    project_dir = (
        uploads.STORAGE_ROOT
        / "projects"
        / f"project_{project_id}"
    )

    assert (project_dir / "source_v1").exists()
    assert not (project_dir / "source_v2").exists()


def test_different_archive_creates_next_version(client):
    project_id = create_test_project(client)

    first_response = upload_archive(
        client,
        project_id,
        "first.zip",
        {"app.py": "print('version one')"},
    )

    second_response = upload_archive(
        client,
        project_id,
        "second.zip",
        {"app.py": "print('version two')"},
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert first_response.json()["version"] == 1
    assert second_response.json()["version"] == 2

    assert (
        second_response.json()["source_version_id"]
        != first_response.json()["source_version_id"]
    )


def test_reject_invalid_zip_upload(client):
    project_id = create_test_project(client)

    response = client.post(
        f"/projects/{project_id}/source",
        files={
            "file": (
                "invalid.zip",
                b"This is not a ZIP archive",
                "application/zip",
            ),
        },
    )

    assert response.status_code == 400

    project_dir = (
        uploads.STORAGE_ROOT
        / "projects"
        / f"project_{project_id}"
    )

    assert not project_dir.exists()


def test_upload_to_nonexistent_project_returns_404(client):
    archive = create_zip({
        "app.py": "print('test')",
    })

    response = client.post(
        "/projects/9999/source",
        files={
            "file": ("source.zip", archive, "application/zip"),
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."


def test_temporary_upload_files_are_cleaned_up(client):
    project_id = create_test_project(client)

    response = upload_archive(
        client,
        project_id,
        "source.zip",
        {"app.py": "print('cleanup test')"},
    )

    assert response.status_code == 201

    temporary_dir = uploads.STORAGE_ROOT / "temporary_uploads"

    remaining_archives = list(
        temporary_dir.glob("securerelease-upload-*")
    )

    assert remaining_archives == []


# Source version retrieval tests


def test_get_sources_returns_empty_list_for_new_project(client):
    project_id = create_test_project(client)

    response = client.get(
        f"/projects/{project_id}/sources"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["project_id"] == project_id
    assert data["total"] == 0
    assert data["sources"] == []


def test_get_sources_returns_all_versions_newest_first(client):
    project_id = create_test_project(client)

    first_upload = upload_archive(
        client,
        project_id,
        "first.zip",
        {"app.py": "print('version one')"},
    )

    second_upload = upload_archive(
        client,
        project_id,
        "second.zip",
        {"app.py": "print('version two')"},
    )

    assert first_upload.status_code == 201
    assert second_upload.status_code == 201

    response = client.get(
        f"/projects/{project_id}/sources"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["project_id"] == project_id
    assert data["total"] == 2
    assert len(data["sources"]) == 2

    sources = data["sources"]

    assert sources[0]["version"] == 2
    assert sources[1]["version"] == 1

    assert (
        sources[0]["source_version_id"]
        == second_upload.json()["source_version_id"]
    )

    assert (
        sources[1]["source_version_id"]
        == first_upload.json()["source_version_id"]
    )

    for source in sources:
        assert len(source["sha256"]) == 64
        assert source["storage_path"].startswith("projects/")
        assert "uploaded_at" in source
        assert "source_version_id" in source


def test_get_sources_for_nonexistent_project_returns_404(client):
    response = client.get("/projects/9999/sources")

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."
