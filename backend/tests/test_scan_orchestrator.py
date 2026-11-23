
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.project import Project
from app.models.scan import Scan
from app.models.finding import Finding
from app.models.source_version import SourceVersion
from app.models.application_settings import ApplicationSettings
from app.services import scan_orchestrator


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
def project(db):
    new_project = Project(
        name="Orchestrator Test Project",
        description="Isolated orchestration test",
    )

    db.add(new_project)
    db.commit()
    db.refresh(new_project)

    return new_project


@pytest.fixture
def source_version(db, project, tmp_path, monkeypatch):
    storage_root = tmp_path / "storage"
    source_directory = (
        storage_root
        / "projects"
        / f"project_{project.id}"
        / "source_v1"
    )

    source_directory.mkdir(parents=True)

    (source_directory / "vulnerable.py").write_text(
        "print('test source')",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "STORAGE_ROOT",
        storage_root,
    )

    source = SourceVersion(
        project_id=project.id,
        version=1,
        storage_path=f"projects/project_{project.id}/source_v1",
        sha256="a" * 64,
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    return source


@pytest.fixture
def queued_scan(db, project, source_version):
    return scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )


def fake_semgrep_result():
    return {
        "results": [
            {
                "check_id": "test.sql-injection",
                "path": "/src/vulnerable.py",
                "start": {"line": 9, "col": 5},
                "end": {"line": 9, "col": 26},
                "extra": {
                    "message": "Possible SQL injection.",
                    "severity": "ERROR",
                    "metadata": {
                        "cwe": ["CWE-89: SQL Injection"],
                    },
                },
            }
        ]
    }


def fake_trivy_result():
    return {
        "Results": [
            {
                "Target": "requirements.txt",
                "Type": "pip",
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-2024-TEST",
                        "PkgName": "django",
                        "InstalledVersion": "2.2.0",
                        "FixedVersion": "3.2.25",
                        "Severity": "HIGH",
                        "Title": "Test Django vulnerability",
                        "Description": "Test vulnerability description.",
                        "CweIDs": ["CWE-89"],
                        "CVSS": {},
                        "References": ["https://example.com/test"],
                    }
                ],
            }
        ]
    }


def save_scanner_settings(db, semgrep_enabled, trivy_enabled):
    settings = ApplicationSettings(
        id=1,
        semgrep_enabled=semgrep_enabled,
        trivy_enabled=trivy_enabled,
    )

    db.add(settings)
    db.commit()

    return settings


# ---------------------------------------------------------
# Existing tests: scan creation and validation
# ---------------------------------------------------------


def test_create_scan_record(db, project, source_version):
    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    assert scan.id is not None
    assert scan.project_id == project.id
    assert scan.source_version_id == source_version.id
    assert scan.status == "queued"


def test_create_scan_for_missing_project(db):
    with pytest.raises(ValueError, match="Project not found"):
        scan_orchestrator.create_scan_record(db, 9999, 1)


def test_create_scan_for_missing_source_version(db, project):
    with pytest.raises(
        ValueError,
        match="Source version not found",
    ):
        scan_orchestrator.create_scan_record(
            db,
            project.id,
            9999,
        )


def test_reject_source_version_from_another_project(db, project):
    other_project = Project(
        name="Another Project",
        description="Separate project",
    )

    db.add(other_project)
    db.commit()
    db.refresh(other_project)

    source = SourceVersion(
        project_id=other_project.id,
        version=1,
        storage_path="projects/project_2/source_v1",
        sha256="b" * 64,
    )

    db.add(source)
    db.commit()
    db.refresh(source)

    with pytest.raises(
        ValueError,
        match="Source version not found",
    ):
        scan_orchestrator.create_scan_record(
            db,
            project.id,
            source.id,
        )


# ---------------------------------------------------------
# Existing tests: Semgrep-only workflow
# ---------------------------------------------------------


def test_execute_semgrep_scan_success(
    db,
    project,
    source_version,
    monkeypatch,
):
    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    received_paths = []

    def fake_scanner(source_dir):
        received_paths.append(source_dir)
        return fake_semgrep_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_scanner,
    )

    completed_scan = scan_orchestrator.execute_semgrep_scan(
        db,
        scan.id,
    )

    assert completed_scan.status == "completed"
    assert completed_scan.started_at is not None
    assert completed_scan.completed_at is not None

    expected_directory = (
        scan_orchestrator.STORAGE_ROOT
        / source_version.storage_path
    ).resolve()

    assert received_paths == [expected_directory]

    findings = db.query(Finding).filter(
        Finding.scan_id == scan.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "semgrep"
    assert findings[0].file_path == "vulnerable.py"
    assert findings[0].start_line == 9


def test_execute_semgrep_scan_failure(
    db,
    project,
    source_version,
    monkeypatch,
):
    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    def failing_scanner(source_dir):
        raise RuntimeError("Simulated scanner failure")

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        failing_scanner,
    )

    with pytest.raises(
        RuntimeError,
        match="Simulated scanner failure",
    ):
        scan_orchestrator.execute_semgrep_scan(db, scan.id)

    failed_scan = db.query(Scan).filter(
        Scan.id == scan.id
    ).first()

    assert failed_scan.status == "failed"
    assert failed_scan.completed_at is not None

    findings = db.query(Finding).filter(
        Finding.scan_id == scan.id
    ).all()

    assert len(findings) == 0


def test_reject_non_queued_scan(
    db,
    project,
    source_version,
):
    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    scan.status = "completed"
    db.commit()

    with pytest.raises(
        ValueError,
        match="cannot be executed",
    ):
        scan_orchestrator.execute_semgrep_scan(db, scan.id)


def test_reject_scan_without_source_version(db, project):
    scan = Scan(
        project_id=project.id,
        source_version_id=None,
        status="queued",
    )

    db.add(scan)
    db.commit()
    db.refresh(scan)

    with pytest.raises(
        ValueError,
        match="no associated source version",
    ):
        scan_orchestrator.execute_semgrep_scan(db, scan.id)


def test_reject_source_path_outside_storage(
    db,
    project,
    source_version,
):
    source_version.storage_path = "../outside"
    db.commit()

    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    with pytest.raises(
        ValueError,
        match="Invalid source storage path",
    ):
        scan_orchestrator.execute_semgrep_scan(db, scan.id)

    db.refresh(scan)
    assert scan.status == "queued"


# ---------------------------------------------------------
# Existing tests: combined Semgrep + Trivy workflow
# ---------------------------------------------------------


def test_execute_security_scan_success(
    db,
    queued_scan,
    monkeypatch,
):
    calls = []

    def fake_semgrep(source_dir):
        calls.append("semgrep")
        return fake_semgrep_result()

    def fake_trivy(source_dir):
        calls.append("trivy")
        return fake_trivy_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        fake_trivy,
    )

    completed_scan = scan_orchestrator.execute_security_scan(
        db,
        queued_scan.id,
    )

    assert completed_scan.status == "completed"
    assert completed_scan.started_at is not None
    assert completed_scan.completed_at is not None
    assert calls == ["semgrep", "trivy"]

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 2
    assert {finding.scanner for finding in findings} == {
        "semgrep",
        "trivy",
    }


def test_execute_security_scan_trivy_failure_preserves_semgrep_findings(
    db,
    queued_scan,
    monkeypatch,
):
    def fake_semgrep(source_dir):
        return fake_semgrep_result()

    def failing_trivy(source_dir):
        raise RuntimeError("Simulated Trivy failure")

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        failing_trivy,
    )

    with pytest.raises(
        scan_orchestrator.ScannerExecutionError,
        match="trivy",
    ):
        scan_orchestrator.execute_security_scan(
            db,
            queued_scan.id,
        )

    db.refresh(queued_scan)

    assert queued_scan.status == "failed"
    assert queued_scan.completed_at is not None

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "semgrep"


def test_execute_security_scan_semgrep_failure_preserves_trivy_findings(
    db,
    queued_scan,
    monkeypatch,
):
    def failing_semgrep(source_dir):
        raise RuntimeError("Simulated Semgrep failure")

    def fake_trivy(source_dir):
        return fake_trivy_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        failing_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        fake_trivy,
    )

    with pytest.raises(
        scan_orchestrator.ScannerExecutionError,
        match="semgrep",
    ):
        scan_orchestrator.execute_security_scan(
            db,
            queued_scan.id,
        )

    db.refresh(queued_scan)

    assert queued_scan.status == "failed"
    assert queued_scan.completed_at is not None

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "trivy"


def test_execute_security_scan_both_scanners_fail(
    db,
    queued_scan,
    monkeypatch,
):
    def failing_semgrep(source_dir):
        raise RuntimeError("Simulated Semgrep failure")

    def failing_trivy(source_dir):
        raise RuntimeError("Simulated Trivy failure")

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        failing_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        failing_trivy,
    )

    with pytest.raises(
        scan_orchestrator.ScannerExecutionError,
        match="semgrep.*trivy",
    ):
        scan_orchestrator.execute_security_scan(
            db,
            queued_scan.id,
        )

    db.refresh(queued_scan)

    assert queued_scan.status == "failed"
    assert queued_scan.completed_at is not None

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 0


# ---------------------------------------------------------
# New tests: saved scanner configuration
# ---------------------------------------------------------


def test_semgrep_enabled_trivy_disabled(
    db,
    queued_scan,
    monkeypatch,
):
    save_scanner_settings(
        db,
        semgrep_enabled=True,
        trivy_enabled=False,
    )

    calls = []

    def fake_semgrep(source_dir):
        calls.append("semgrep")
        return fake_semgrep_result()

    def fake_trivy(source_dir):
        calls.append("trivy")
        return fake_trivy_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        fake_trivy,
    )

    completed_scan = scan_orchestrator.execute_security_scan(
        db,
        queued_scan.id,
    )

    assert completed_scan.status == "completed"
    assert calls == ["semgrep"]

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "semgrep"


def test_semgrep_disabled_trivy_enabled(
    db,
    queued_scan,
    monkeypatch,
):
    save_scanner_settings(
        db,
        semgrep_enabled=False,
        trivy_enabled=True,
    )

    calls = []

    def fake_semgrep(source_dir):
        calls.append("semgrep")
        return fake_semgrep_result()

    def fake_trivy(source_dir):
        calls.append("trivy")
        return fake_trivy_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        fake_trivy,
    )

    completed_scan = scan_orchestrator.execute_security_scan(
        db,
        queued_scan.id,
    )

    assert completed_scan.status == "completed"
    assert calls == ["trivy"]

    findings = db.query(Finding).filter(
        Finding.scan_id == queued_scan.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "trivy"


def test_both_scanners_disabled_rejects_scan(
    db,
    queued_scan,
    monkeypatch,
):
    save_scanner_settings(
        db,
        semgrep_enabled=False,
        trivy_enabled=False,
    )

    calls = []

    def fake_semgrep(source_dir):
        calls.append("semgrep")
        return fake_semgrep_result()

    def fake_trivy(source_dir):
        calls.append("trivy")
        return fake_trivy_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        fake_trivy,
    )

    with pytest.raises(
        ValueError,
        match="No security scanners are enabled",
    ):
        scan_orchestrator.execute_security_scan(
            db,
            queued_scan.id,
        )

    db.refresh(queued_scan)

    assert queued_scan.status == "failed"
    assert queued_scan.completed_at is not None
    assert calls == []


def test_legacy_semgrep_scan_respects_disabled_setting(
    db,
    queued_scan,
    monkeypatch,
):
    save_scanner_settings(
        db,
        semgrep_enabled=False,
        trivy_enabled=True,
    )

    calls = []

    def fake_semgrep(source_dir):
        calls.append("semgrep")
        return fake_semgrep_result()

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        fake_semgrep,
    )

    with pytest.raises(
        ValueError,
        match="Semgrep is disabled",
    ):
        scan_orchestrator.execute_semgrep_scan(
            db,
            queued_scan.id,
        )

    db.refresh(queued_scan)

    assert queued_scan.status == "failed"
    assert queued_scan.completed_at is not None
    assert calls == []
