
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.finding import Finding
from app.models.project import Project
from app.models.scan import Scan
from app.models.source_version import SourceVersion
from app.schemas.comparison import ScanComparisonResponse
from app.schemas.finding import FindingResponse
from app.schemas.scan import ScanCreate, ScanResponse
from app.services.comparison_service import compare_findings
from app.services.scan_orchestrator import (
    ScannerExecutionError,
    execute_security_scan,
)


router = APIRouter(
    prefix="/scans",
    tags=["Scans"]
)


# Create a new queued scan for an uploaded source version.
@router.post(
    "/",
    response_model=ScanResponse,
    status_code=status.HTTP_201_CREATED
)
def create_scan(
    scan_data: ScanCreate,
    db: Session = Depends(get_db)
):
    project = db.query(Project).filter(
        Project.id == scan_data.project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found."
        )

    source_version = db.query(SourceVersion).filter(
        SourceVersion.id == scan_data.source_version_id,
        SourceVersion.project_id == scan_data.project_id
    ).first()

    if source_version is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Source version not found for this project."
        )

    new_scan = Scan(
        project_id=scan_data.project_id,
        source_version_id=source_version.id,
        status="queued"
    )

    db.add(new_scan)
    db.commit()
    db.refresh(new_scan)

    return new_scan


# Execute Semgrep and Trivy for an existing queued scan.
@router.post(
    "/{scan_id}/execute",
    response_model=ScanResponse
)
def execute_scan(
    scan_id: int,
    db: Session = Depends(get_db)
):
    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found."
        )

    if scan.status != "queued":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Scan cannot be executed from status: {scan.status}"
        )

    try:
        completed_scan = execute_security_scan(
            db=db,
            scan_id=scan_id
        )

        return completed_scan

    except ScannerExecutionError as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=(
                "One or more security scanners failed. "
                "The scan has been marked as failed. "
                "Retrieve the scan to check its status."
            )
        ) from exc

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc)
        ) from exc


# Compare findings between two completed scans.
@router.get(
    "/compare/{older_scan_id}/{newer_scan_id}",
    response_model=ScanComparisonResponse
)
def compare_scans(
    older_scan_id: int,
    newer_scan_id: int,
    db: Session = Depends(get_db)
):
    if older_scan_id == newer_scan_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Cannot compare a scan against itself."
        )

    older_scan = db.query(Scan).filter(
        Scan.id == older_scan_id
    ).first()

    if older_scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Older scan not found."
        )

    newer_scan = db.query(Scan).filter(
        Scan.id == newer_scan_id
    ).first()

    if newer_scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Newer scan not found."
        )

    if older_scan.project_id != newer_scan.project_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Both scans must belong to the same project."
        )

    if older_scan.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Older scan must be completed before comparison."
        )

    if newer_scan.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Newer scan must be completed before comparison."
        )

    older_findings = db.query(Finding).filter(
        Finding.scan_id == older_scan_id
    ).order_by(
        Finding.id.asc()
    ).all()

    newer_findings = db.query(Finding).filter(
        Finding.scan_id == newer_scan_id
    ).order_by(
        Finding.id.asc()
    ).all()

    result = compare_findings(
        older_findings=older_findings,
        newer_findings=newer_findings
    )

    return ScanComparisonResponse(
        project_id=older_scan.project_id,
        older_scan_id=older_scan.id,
        newer_scan_id=newer_scan.id,
        new_count=len(result.new),
        fixed_count=len(result.fixed),
        persistent_count=len(result.persistent),
        new=[
            FindingResponse.model_validate(finding)
            for finding in result.new
        ],
        fixed=[
            FindingResponse.model_validate(finding)
            for finding in result.fixed
        ],
        persistent=[
            FindingResponse.model_validate(finding)
            for finding in result.persistent
        ]
    )


# Retrieve all scans.
@router.get(
    "/",
    response_model=list[ScanResponse]
)
def get_scans(
    db: Session = Depends(get_db)
):
    scans = db.query(Scan).order_by(
        Scan.created_at.desc()
    ).all()

    return scans


# Retrieve a specific scan by ID.
@router.get(
    "/{scan_id}",
    response_model=ScanResponse
)
def get_scan(
    scan_id: int,
    db: Session = Depends(get_db)
):
    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found."
        )

    return scan
