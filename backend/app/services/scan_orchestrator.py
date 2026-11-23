
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath

from sqlalchemy.orm import Session

from app.core.config import BASE_DIR
from app.models.project import Project
from app.models.scan import Scan
from app.models.finding import Finding
from app.models.source_version import SourceVersion
from app.models.application_settings import ApplicationSettings

from app.scanners.semgrep import run_semgrep
from app.scanners.trivy import run_trivy

from app.services.semgrep_normalizer import normalize_semgrep_results
from app.services.trivy_normalizer import normalize_trivy_results


STORAGE_ROOT = BASE_DIR / "storage"


class ScannerExecutionError(Exception):
    """Raised when one or more scanners fail during a security scan."""


def get_scanner_settings(db: Session) -> tuple[bool, bool]:
    """
    Retrieve the global scanner configuration.

    If no settings record exists, both scanners are enabled by default
    to preserve the existing application behavior.
    """

    settings = db.query(ApplicationSettings).filter(
        ApplicationSettings.id == 1
    ).first()

    if settings is None:
        return True, True

    return settings.semgrep_enabled, settings.trivy_enabled


def reject_scan(
    db: Session,
    scan_id: int,
    reason: str,
) -> None:
    """Reject a queued scan and record its failure status."""

    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise ValueError("Scan not found")

    if scan.status != "queued":
        raise ValueError(
            f"Scan cannot be executed from status: {scan.status}"
        )

    scan.status = "failed"
    scan.completed_at = datetime.now(timezone.utc)
    db.commit()

    raise ValueError(reason)


def resolve_source_directory(source_version: SourceVersion) -> Path:
    """
    Resolve and validate the directory belonging to a source version.

    The stored path must be relative to STORAGE_ROOT and must resolve
    to an existing directory inside STORAGE_ROOT.
    """

    raw_path = source_version.storage_path

    if not raw_path or "\\" in raw_path:
        raise ValueError("Invalid source storage path")

    relative_path = PurePosixPath(raw_path)

    if (
        relative_path.is_absolute()
        or not relative_path.parts
        or ".." in relative_path.parts
        or ":" in relative_path.parts[0]
    ):
        raise ValueError("Invalid source storage path")

    try:
        storage_root = STORAGE_ROOT.resolve(strict=True)
        source_directory = (
            storage_root / Path(*relative_path.parts)
        ).resolve(strict=True)

    except (OSError, RuntimeError) as exc:
        raise ValueError("Source directory does not exist") from exc

    if not source_directory.is_relative_to(storage_root):
        raise ValueError("Source directory is outside storage root")

    if not source_directory.is_dir():
        raise ValueError("Source directory does not exist")

    return source_directory


def create_scan_record(
    db: Session,
    project_id: int,
    source_version_id: int,
) -> Scan:
    """Create a queued scan for a specific project source version."""

    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if project is None:
        raise ValueError("Project not found")

    source_version = db.query(SourceVersion).filter(
        SourceVersion.id == source_version_id,
        SourceVersion.project_id == project_id,
    ).first()

    if source_version is None:
        raise ValueError("Source version not found for this project")

    scan = Scan(
        project_id=project_id,
        source_version_id=source_version.id,
        status="queued",
    )

    db.add(scan)
    db.commit()
    db.refresh(scan)

    return scan


def _execute_scanners(
    db: Session,
    scan_id: int,
    scanners: list[tuple[str, object, object]],
    preserve_original_error: bool = False,
) -> Scan:
    """
    Execute the requested scanners independently.

    Successful scanner findings are committed separately so that
    another scanner's failure cannot erase them.
    """

    if not scanners:
        reject_scan(
            db,
            scan_id,
            "No security scanners are enabled. Enable at least one scanner in Settings.",
        )

    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise ValueError("Scan not found")

    if scan.status != "queued":
        raise ValueError(
            f"Scan cannot be executed from status: {scan.status}"
        )

    if scan.source_version_id is None:
        raise ValueError("Scan has no associated source version")

    source_version = db.query(SourceVersion).filter(
        SourceVersion.id == scan.source_version_id,
        SourceVersion.project_id == scan.project_id,
    ).first()

    if source_version is None:
        raise ValueError("Source version not found for this scan")

    # Validate the source directory before changing scan status.
    source_directory = resolve_source_directory(source_version)

    scan.status = "running"
    scan.started_at = datetime.now(timezone.utc)
    db.commit()

    scanner_failures = []

    for scanner_name, scanner_function, normalizer in scanners:

        # Run and normalize this scanner independently.
        try:
            scan_result = scanner_function(source_directory)
            findings = normalizer(scan_result)

        except Exception as exc:
            scanner_failures.append((scanner_name, exc))
            continue

        # Persist successful results in their own transaction.
        try:
            for finding_data in findings:
                finding = Finding(
                    scan_id=scan.id,
                    **finding_data,
                )
                db.add(finding)

            db.commit()

        except Exception:
            db.rollback()

            failed_scan = db.query(Scan).filter(
                Scan.id == scan_id
            ).first()

            if failed_scan:
                failed_scan.status = "failed"
                failed_scan.completed_at = datetime.now(timezone.utc)
                db.commit()

            raise

    # Update the overall scan status after all scanners have run.
    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    scan.completed_at = datetime.now(timezone.utc)

    if scanner_failures:
        scan.status = "failed"
    else:
        scan.status = "completed"

    db.commit()
    db.refresh(scan)

    if scanner_failures:
        if preserve_original_error and len(scanner_failures) == 1:
            raise scanner_failures[0][1]

        failure_details = "; ".join(
            f"{name}: {error}"
            for name, error in scanner_failures
        )

        raise ScannerExecutionError(
            f"One or more security scanners failed: {failure_details}"
        ) from scanner_failures[0][1]

    return scan


def execute_semgrep_scan(
    db: Session,
    scan_id: int,
) -> Scan:
    """
    Execute Semgrep only.

    Retained for backward compatibility with existing callers.
    The saved global setting is still enforced.
    """

    semgrep_enabled, _ = get_scanner_settings(db)

    if not semgrep_enabled:
        reject_scan(
            db,
            scan_id,
            "Semgrep is disabled in application Settings.",
        )

    return _execute_scanners(
        db=db,
        scan_id=scan_id,
        scanners=[
            (
                "semgrep",
                run_semgrep,
                normalize_semgrep_results,
            )
        ],
        preserve_original_error=True,
    )


def execute_security_scan(
    db: Session,
    scan_id: int,
) -> Scan:
    """Execute the scanners enabled in application Settings."""

    semgrep_enabled, trivy_enabled = get_scanner_settings(db)

    scanners = []

    if semgrep_enabled:
        scanners.append(
            (
                "semgrep",
                run_semgrep,
                normalize_semgrep_results,
            )
        )

    if trivy_enabled:
        scanners.append(
            (
                "trivy",
                run_trivy,
                normalize_trivy_results,
            )
        )

    return _execute_scanners(
        db=db,
        scan_id=scan_id,
        scanners=scanners,
    )
