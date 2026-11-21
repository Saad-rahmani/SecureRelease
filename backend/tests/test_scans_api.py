
import pytest

from datetime import datetime, timezone

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.core.database import Base, get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.source_version import SourceVersion
from app.services.scan_orchestrator import ScannerExecutionError


@pytest.fixture
def db():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=engine)

    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=engine,
    )

    session = TestingSessionLocal()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)
        engine.dispose()


@pytest.fixture
def client(db):
    def override_get_db():
        yield db

    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()


def create_project(db, name="Scan API Test Project"):
    project = Project(
        name=name,
        description="Project for scan API testing",
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    return project


def create_source_version(db, project_id, version=1):
    source = SourceVersion(
        project_id=project_id,
        version=version,
        storage_path=f"projects/project_{project_id}/source_v{version}",
        sha256=f"{version:064x}",
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    return source


def create_queued_scan(db):
    project = create_project(db)
    source = create_source_version(db, project.id)

    scan = Scan(
        project_id=project.id,
        source_version_id=source.id,
        status="queued",
    )

    db.add(scan)
    db.commit()
    db.refresh(scan)

    return scan


def create_completed_scan(db, project_id):
    scan = Scan(
        project_id=project_id,
        source_version_id=None,
        status="completed",
        started_at=datetime.now(timezone.utc),
        completed_at=datetime.now(timezone.utc),
    )

    db.add(scan)
    db.commit()
    db.refresh(scan)

    return scan


def create_finding(
    db,
    scan_id,
    rule_id="python.sql-injection",
    file_path="src/app.py",
    start_line=10,
):
    finding = Finding(
        scan_id=scan_id,
        scanner="semgrep",
        rule_id=rule_id,
        title="SQL Injection",
        description="Potential SQL injection vulnerability",
        severity="HIGH",
        scanner_severity="ERROR",
        file_path=file_path,
        start_line=start_line,
        start_column=5,
        end_line=start_line,
        end_column=25,
        raw_finding={},
    )

    db.add(finding)
    db.commit()
    db.refresh(finding)

    return finding


def test_create_scan_with_valid_source_version(client, db):
    project = create_project(db)
    source = create_source_version(db, project.id)

    response = client.post(
        "/scans/",
        json={
            "project_id": project.id,
            "source_version_id": source.id,
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["project_id"] == project.id
    assert data["source_version_id"] == source.id
    assert data["status"] == "queued"


def test_create_scan_for_missing_project(client):
    response = client.post(
        "/scans/",
        json={
            "project_id": 9999,
            "source_version_id": 1,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Project not found."


def test_create_scan_for_missing_source_version(client, db):
    project = create_project(db)

    response = client.post(
        "/scans/",
        json={
            "project_id": project.id,
            "source_version_id": 9999,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Source version not found for this project."
    )


def test_reject_source_version_from_another_project(client, db):
    first_project = create_project(
        db,
        "First Test Project",
    )

    second_project = create_project(
        db,
        "Second Test Project",
    )

    source = create_source_version(
        db,
        first_project.id,
    )

    response = client.post(
        "/scans/",
        json={
            "project_id": second_project.id,
            "source_version_id": source.id,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == (
        "Source version not found for this project."
    )


def test_reject_scan_without_source_version(client, db):
    project = create_project(db)

    response = client.post(
        "/scans/",
        json={
            "project_id": project.id,
        },
    )

    assert response.status_code == 422


def test_retrieve_historical_scan_without_source_version(client, db):
    project = create_project(db)

    historical_scan = Scan(
        project_id=project.id,
        source_version_id=None,
        status="completed",
    )

    db.add(historical_scan)
    db.commit()
    db.refresh(historical_scan)

    response = client.get(
        f"/scans/{historical_scan.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == historical_scan.id
    assert data["project_id"] == project.id
    assert data["source_version_id"] is None
    assert data["status"] == "completed"


def test_execute_queued_scan_successfully(
    client,
    db,
    monkeypatch,
):
    scan = create_queued_scan(db)
    execution_calls = []

    def fake_execute_security_scan(db, scan_id):
        execution_calls.append(scan_id)

        current_scan = db.query(Scan).filter(
            Scan.id == scan_id
        ).first()

        current_scan.status = "completed"
        current_scan.started_at = datetime.now(timezone.utc)
        current_scan.completed_at = datetime.now(timezone.utc)

        db.commit()
        db.refresh(current_scan)

        return current_scan

    monkeypatch.setattr(
        "app.api.scans.execute_security_scan",
        fake_execute_security_scan,
    )

    response = client.post(
        f"/scans/{scan.id}/execute"
    )

    assert response.status_code == 200
    assert response.json()["status"] == "completed"
    assert response.json()["id"] == scan.id
    assert execution_calls == [scan.id]


def test_execute_nonexistent_scan_returns_404(client):
    response = client.post(
        "/scans/9999/execute"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Scan not found."


def test_execute_non_queued_scan_returns_409(
    client,
    db,
    monkeypatch,
):
    scan = create_queued_scan(db)
    scan.status = "completed"
    db.commit()

    def unexpected_execution(db, scan_id):
        pytest.fail("A completed scan must not be executed again")

    monkeypatch.setattr(
        "app.api.scans.execute_security_scan",
        unexpected_execution,
    )

    response = client.post(
        f"/scans/{scan.id}/execute"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == (
        "Scan cannot be executed from status: completed"
    )


def test_scanner_failure_returns_500_and_preserves_failed_status(
    client,
    db,
    monkeypatch,
):
    scan = create_queued_scan(db)

    def failing_execution(db, scan_id):
        current_scan = db.query(Scan).filter(
            Scan.id == scan_id
        ).first()

        current_scan.status = "failed"
        current_scan.completed_at = datetime.now(timezone.utc)

        db.commit()

        raise ScannerExecutionError(
            "Semgrep execution failed"
        )

    monkeypatch.setattr(
        "app.api.scans.execute_security_scan",
        failing_execution,
    )

    response = client.post(
        f"/scans/{scan.id}/execute"
    )

    assert response.status_code == 500
    assert "scanners failed" in response.json()["detail"]

    db.refresh(scan)
    assert scan.status == "failed"


# --------------------------------------------------
# Scan comparison API tests
# --------------------------------------------------


def test_compare_completed_scans_successfully(client, db):
    project = create_project(db)

    older_scan = create_completed_scan(db, project.id)
    newer_scan = create_completed_scan(db, project.id)

    # Finding present in both scans.
    create_finding(db, older_scan.id, rule_id="shared-rule")
    create_finding(db, newer_scan.id, rule_id="shared-rule")

    # Finding present only in the older scan.
    create_finding(db, older_scan.id, rule_id="fixed-rule")

    # Finding present only in the newer scan.
    create_finding(db, newer_scan.id, rule_id="new-rule")

    response = client.get(
        f"/scans/compare/{older_scan.id}/{newer_scan.id}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["project_id"] == project.id
    assert data["older_scan_id"] == older_scan.id
    assert data["newer_scan_id"] == newer_scan.id

    assert data["new_count"] == 1
    assert data["fixed_count"] == 1
    assert data["persistent_count"] == 1

    assert data["new"][0]["rule_id"] == "new-rule"
    assert data["fixed"][0]["rule_id"] == "fixed-rule"
    assert data["persistent"][0]["rule_id"] == "shared-rule"


def test_compare_scan_against_itself_returns_400(client, db):
    project = create_project(db)
    scan = create_completed_scan(db, project.id)

    response = client.get(
        f"/scans/compare/{scan.id}/{scan.id}"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Cannot compare a scan against itself."
    )


def test_compare_scans_from_different_projects_returns_400(
    client,
    db,
):
    first_project = create_project(db, "First Project")
    second_project = create_project(db, "Second Project")

    older_scan = create_completed_scan(db, first_project.id)
    newer_scan = create_completed_scan(db, second_project.id)

    response = client.get(
        f"/scans/compare/{older_scan.id}/{newer_scan.id}"
    )

    assert response.status_code == 400
    assert response.json()["detail"] == (
        "Both scans must belong to the same project."
    )


def test_compare_missing_older_scan_returns_404(client, db):
    project = create_project(db)
    newer_scan = create_completed_scan(db, project.id)

    response = client.get(
        f"/scans/compare/9999/{newer_scan.id}"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Older scan not found."


def test_compare_missing_newer_scan_returns_404(client, db):
    project = create_project(db)
    older_scan = create_completed_scan(db, project.id)

    response = client.get(
        f"/scans/compare/{older_scan.id}/9999"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Newer scan not found."


@pytest.mark.parametrize(
    "older_status,newer_status,expected_detail",
    [
        (
            "queued",
            "completed",
            "Older scan must be completed before comparison.",
        ),
        (
            "completed",
            "running",
            "Newer scan must be completed before comparison.",
        ),
        (
            "completed",
            "failed",
            "Newer scan must be completed before comparison.",
        ),
    ],
)
def test_compare_rejects_incomplete_scans(
    client,
    db,
    older_status,
    newer_status,
    expected_detail,
):
    project = create_project(db)

    older_scan = create_completed_scan(db, project.id)
    newer_scan = create_completed_scan(db, project.id)

    older_scan.status = older_status
    newer_scan.status = newer_status
    db.commit()

    response = client.get(
        f"/scans/compare/{older_scan.id}/{newer_scan.id}"
    )

    assert response.status_code == 409
    assert response.json()["detail"] == expected_detail
