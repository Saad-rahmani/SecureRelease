
import pytest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db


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


def test_get_settings_creates_default_record(client):
    response = client.get("/settings/")

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == 1
    assert data["semgrep_enabled"] is True
    assert data["trivy_enabled"] is True
    assert data["updated_at"] is not None


def test_update_semgrep_setting(client):
    response = client.patch(
        "/settings/",
        json={"semgrep_enabled": False},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["semgrep_enabled"] is False
    assert data["trivy_enabled"] is True


def test_update_both_scanner_settings(client):
    response = client.patch(
        "/settings/",
        json={
            "semgrep_enabled": False,
            "trivy_enabled": False,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["semgrep_enabled"] is False
    assert data["trivy_enabled"] is False


def test_settings_persist_after_update(client):
    update_response = client.patch(
        "/settings/",
        json={"semgrep_enabled": False},
    )

    assert update_response.status_code == 200

    get_response = client.get("/settings/")

    assert get_response.status_code == 200
    assert get_response.json()["semgrep_enabled"] is False
    assert get_response.json()["trivy_enabled"] is True


def test_reject_empty_settings_update(client):
    response = client.patch(
        "/settings/",
        json={},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "At least one setting must be provided."
    )


def test_reject_null_setting_value(client):
    response = client.patch(
        "/settings/",
        json={"semgrep_enabled": None},
    )

    assert response.status_code == 422
    assert response.json()["detail"] == (
        "Setting values cannot be null."
    )


def test_reject_invalid_setting_type(client):
    response = client.patch(
        "/settings/",
        json={"semgrep_enabled": "disabled"},
    )

    assert response.status_code == 422
