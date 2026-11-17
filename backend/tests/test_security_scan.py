
import pytest

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.database import Base
from app.models.project import Project
from app.models.scan import Scan
from app.models.finding import Finding
from app.models.source_version import SourceVersion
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
def scan_context(db, tmp_path, monkeypatch):
    project = Project(
        name="Combined Scan Test",
        description="Testing Semgrep and Trivy integration",
    )

    db.add(project)
    db.commit()
    db.refresh(project)

    storage_root = tmp_path / "storage"

    source_directory = (
        storage_root
        / "projects"
        / f"project_{project.id}"
        / "source_v1"
    )

    source_directory.mkdir(parents=True)

    (source_directory / "requirements.txt").write_text(
        "Django==2.2.0",
        encoding="utf-8",
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "STORAGE_ROOT",
        storage_root,
    )

    source_version = SourceVersion(
        project_id=project.id,
        version=1,
        storage_path=(
            f"projects/project_{project.id}/source_v1"
        ),
        sha256="a" * 64,
    )

    db.add(source_version)
    db.commit()
    db.refresh(source_version)

    scan = scan_orchestrator.create_scan_record(
        db,
        project.id,
        source_version.id,
    )

    return scan


@pytest.fixture
def fake_semgrep_result():
    return {
        "results": [
            {
                "check_id": "test.sql-injection",
                "path": "/src/app.py",
                "start": {"line": 10, "col": 5},
                "end": {"line": 10, "col": 25},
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


@pytest.fixture
def fake_trivy_result():
    return {
        "Results": [
            {
                "Target": "requirements.txt",
                "Type": "pip",
                "Vulnerabilities": [
                    {
                        "VulnerabilityID": "CVE-2021-44420",
                        "PkgName": "Django",
                        "InstalledVersion": "2.2.0",
                        "FixedVersion": "2.2.25",
                        "Severity": "HIGH",
                        "Title": "Django security vulnerability",
                        "Description": "Test vulnerability.",
                        "CweIDs": ["CWE-22"],
                        "CVSS": {
                            "nvd": {
                                "V3Score": 7.3,
                            }
                        },
                        "References": [
                            "https://example.com/advisory"
                        ],
                    }
                ],
            }
        ]
    }


def test_both_scanners_succeed(
    db,
    scan_context,
    fake_semgrep_result,
    fake_trivy_result,
    monkeypatch,
):
    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        lambda source_dir: fake_semgrep_result,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        lambda source_dir: fake_trivy_result,
    )

    completed_scan = scan_orchestrator.execute_security_scan(
        db,
        scan_context.id,
    )

    assert completed_scan.status == "completed"
    assert completed_scan.started_at is not None
    assert completed_scan.completed_at is not None

    findings = db.query(Finding).filter(
        Finding.scan_id == scan_context.id
    ).all()

    assert len(findings) == 2

    scanners = {finding.scanner for finding in findings}

    assert scanners == {"semgrep", "trivy"}


def test_semgrep_failure_preserves_trivy_findings(
    db,
    scan_context,
    fake_trivy_result,
    monkeypatch,
):
    def failing_semgrep(source_dir):
        raise RuntimeError("Semgrep unavailable")

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        failing_semgrep,
    )

    monkeypatch.setattr(
        scan_orchestrator,
        "run_trivy",
        lambda source_dir: fake_trivy_result,
    )

    with pytest.raises(
        scan_orchestrator.ScannerExecutionError,
        match="semgrep",
    ):
        scan_orchestrator.execute_security_scan(
            db,
            scan_context.id,
        )

    failed_scan = db.query(Scan).filter(
        Scan.id == scan_context.id
    ).first()

    assert failed_scan.status == "failed"

    findings = db.query(Finding).filter(
        Finding.scan_id == scan_context.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "trivy"
    assert findings[0].rule_id == "CVE-2021-44420"


def test_trivy_failure_preserves_semgrep_findings(
    db,
    scan_context,
    fake_semgrep_result,
    monkeypatch,
):
    def failing_trivy(source_dir):
        raise RuntimeError("Trivy unavailable")

    monkeypatch.setattr(
        scan_orchestrator,
        "run_semgrep",
        lambda source_dir: fake_semgrep_result,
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
            scan_context.id,
        )

    failed_scan = db.query(Scan).filter(
        Scan.id == scan_context.id
    ).first()

    assert failed_scan.status == "failed"

    findings = db.query(Finding).filter(
        Finding.scan_id == scan_context.id
    ).all()

    assert len(findings) == 1
    assert findings[0].scanner == "semgrep"


def test_both_scanners_fail(
    db,
    scan_context,
    monkeypatch,
):
    def failing_semgrep(source_dir):
        raise RuntimeError("Semgrep unavailable")

    def failing_trivy(source_dir):
        raise RuntimeError("Trivy unavailable")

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
    ):
        scan_orchestrator.execute_security_scan(
            db,
            scan_context.id,
        )

    failed_scan = db.query(Scan).filter(
        Scan.id == scan_context.id
    ).first()

    assert failed_scan.status == "failed"

    findings = db.query(Finding).filter(
        Finding.scan_id == scan_context.id
    ).all()

    assert findings == []
