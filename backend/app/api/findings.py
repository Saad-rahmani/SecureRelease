
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.scan import Scan
from app.models.finding import Finding
from app.schemas.finding import FindingCreate, FindingResponse


router = APIRouter(
    prefix="/findings",
    tags=["Findings"]
)


# Create a finding under an existing scan
@router.post(
    "/",
    response_model=FindingResponse,
    status_code=status.HTTP_201_CREATED
)
def create_finding(
    finding_data: FindingCreate,
    db: Session = Depends(get_db)
):
    scan = db.query(Scan).filter(
        Scan.id == finding_data.scan_id
    ).first()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    new_finding = Finding(
        **finding_data.model_dump()
    )

    db.add(new_finding)
    db.commit()
    db.refresh(new_finding)

    return new_finding


# Retrieve all findings
@router.get(
    "/",
    response_model=list[FindingResponse]
)
def get_findings(
    db: Session = Depends(get_db)
):
    findings = db.query(Finding).order_by(
        Finding.created_at.desc()
    ).all()

    return findings


# Retrieve a specific finding by ID
@router.get(
    "/{finding_id}",
    response_model=FindingResponse
)
def get_finding(
    finding_id: int,
    db: Session = Depends(get_db)
):
    finding = db.query(Finding).filter(
        Finding.id == finding_id
    ).first()

    if not finding:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Finding not found"
        )

    return finding


# Retrieve all findings belonging to a specific scan
@router.get(
    "/scan/{scan_id}",
    response_model=list[FindingResponse]
)
def get_findings_by_scan(
    scan_id: int,
    db: Session = Depends(get_db)
):
    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if not scan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found"
        )

    findings = db.query(Finding).filter(
        Finding.scan_id == scan_id
    ).order_by(
        Finding.created_at.desc()
    ).all()

    return findings
