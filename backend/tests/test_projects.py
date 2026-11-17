import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db


# Create an isolated in-memory test database
SQLALCHEMY_DATABASE_URL = "sqlite://"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool
)

TestingSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine
)


# Create database tables before each test
@pytest.fixture
def client():
    Base.metadata.create_all(bind=engine)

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

def test_create_project(client):
    response = client.post(
        "/projects/",
        json={
            "name": "Test Project",
            "description": "Testing project creation",
            "repository_url": "https://github.com/example/test"
        }
    )

    assert response.status_code == 201

    data = response.json()

    assert data["name"] == "Test Project"
    assert data["description"] == "Testing project creation"
    assert data["repository_url"] == "https://github.com/example/test"
    assert "id" in data
    assert "created_at" in data

def test_get_projects(client):
    # First, create a project
    client.post(
        "/projects/",
        json={
            "name": "GET Test Project",
            "description": "Testing project retrieval",
            "repository_url": "https://github.com/example/get-test"
        }
    )

    # Retrieve all projects
    response = client.get("/projects/")

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["name"] == "GET Test Project"

def test_get_project_by_id(client):
    # Create a project
    create_response = client.post(
        "/projects/",
        json={
            "name": "Individual GET Test",
            "description": "Testing retrieval by ID",
            "repository_url": "https://github.com/example/individual"
        }
    )

    project_id = create_response.json()["id"]

    # Retrieve that specific project
    response = client.get(f"/projects/{project_id}")

    assert response.status_code == 200
    assert response.json()["id"] == project_id
    assert response.json()["name"] == "Individual GET Test"

def test_update_project(client):
    # Create a project
    create_response = client.post(
        "/projects/",
        json={
            "name": "Update Test Project",
            "description": "Original description",
            "repository_url": "https://github.com/example/update"
        }
    )

    project_id = create_response.json()["id"]

    # Update only the description
    response = client.patch(
        f"/projects/{project_id}",
        json={
            "description": "Updated description"
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["description"] == "Updated description"
    assert data["name"] == "Update Test Project"
    assert data["repository_url"] == "https://github.com/example/update"

def test_delete_project(client):
    # Create a temporary project
    create_response = client.post(
        "/projects/",
        json={
            "name": "Delete Test Project",
            "description": "Testing project deletion",
            "repository_url": "https://github.com/example/delete"
        }
    )

    project_id = create_response.json()["id"]

    # Delete the project
    response = client.delete(f"/projects/{project_id}")

    assert response.status_code == 204

    # Verify that the project no longer exists
    get_response = client.get(f"/projects/{project_id}")

    assert get_response.status_code == 404

def test_duplicate_project_name(client):
    project_data = {
        "name": "Duplicate Test",
        "description": "First project",
        "repository_url": "https://github.com/example/first"
    }

    first_response = client.post("/projects/", json=project_data)
    second_response = client.post("/projects/", json=project_data)

    assert first_response.status_code == 201
    assert second_response.status_code == 409

def test_get_nonexistent_project(client):
    response = client.get("/projects/9999")

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."