
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.project import Project
from app.models.scan import Scan
from app.models.source_version import SourceVersion
from app.schemas.scan import ScanCreate, ScanResponse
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
