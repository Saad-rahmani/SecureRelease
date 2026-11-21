
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import HTMLResponse, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.project import Project
from app.models.scan import Scan
from app.services.report_service import generate_scan_report_html
from app.services.pdf_report_service import generate_scan_report_pdf


router = APIRouter(
    prefix="/reports",
    tags=["Reports"],
)


def _report_http_exception(exc: ValueError) -> HTTPException:
    message = str(exc)

    if message in {"Scan not found.", "Project not found."}:
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=message,
        )

    return HTTPException(
        status_code=status.HTTP_409_CONFLICT,
        detail=message,
    )


@router.get("/projects/{project_id}/scans")
def get_reportable_scans(
    project_id: int,
    db: Session = Depends(get_db),
):
    """List completed scans available for report generation."""

    project = db.query(Project).filter(
        Project.id == project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    scans = db.query(Scan).filter(
        Scan.project_id == project_id,
        Scan.status == "completed",
    ).order_by(
        Scan.completed_at.desc(),
        Scan.id.desc(),
    ).all()

    return [
        {
            "id": scan.id,
            "project_id": scan.project_id,
            "source_version_id": scan.source_version_id,
            "status": scan.status,
            "started_at": scan.started_at,
            "completed_at": scan.completed_at,
            "created_at": scan.created_at,
        }
        for scan in scans
    ]


@router.get("/scans/{scan_id}")
def get_report_metadata(
    scan_id: int,
    db: Session = Depends(get_db),
):
    """Return metadata for a completed scan report."""

    scan = db.query(Scan).filter(
        Scan.id == scan_id
    ).first()

    if scan is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Scan not found.",
        )

    if scan.status != "completed":
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A report is only available for completed scans.",
        )

    project = db.query(Project).filter(
        Project.id == scan.project_id
    ).first()

    if project is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found.",
        )

    return {
        "project_id": project.id,
        "project_name": project.name,
        "scan_id": scan.id,
        "scan_status": scan.status,
        "source_version_id": scan.source_version_id,
        "started_at": scan.started_at,
        "completed_at": scan.completed_at,
        "report_format": "html",
    }


@router.get(
    "/scans/{scan_id}/html",
    response_class=HTMLResponse,
)
def download_scan_report(
    scan_id: int,
    db: Session = Depends(get_db),
):
    """Generate and return a downloadable HTML security report."""

    try:
        report_html = generate_scan_report_html(
            db=db,
            scan_id=scan_id,
        )
    except ValueError as exc:
        raise _report_http_exception(exc) from exc

    return HTMLResponse(
        content=report_html,
        headers={
            "Content-Disposition": (
                f'attachment; filename="securerelease-scan-{scan_id}.html"'
            )
        },
    )


@router.get("/scans/{scan_id}/pdf")
def download_scan_report_pdf(
    scan_id: int,
    db: Session = Depends(get_db),
):
    """Generate and return a downloadable PDF security report."""

    try:
        report_pdf = generate_scan_report_pdf(
            db=db,
            scan_id=scan_id,
        )
    except ValueError as exc:
        raise _report_http_exception(exc) from exc

    return Response(
        content=report_pdf,
        media_type="application/pdf",
        headers={
            "Content-Disposition": (
                f'attachment; filename="securerelease-scan-{scan_id}.pdf"'
            )
        },
    )
