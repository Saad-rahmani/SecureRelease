from pydantic import BaseModel

from app.schemas.finding import FindingResponse


class ScanComparisonResponse(BaseModel):
    """Response containing the differences between two scans."""

    project_id: int

    older_scan_id: int
    newer_scan_id: int

    new_count: int
    fixed_count: int
    persistent_count: int

    new: list[FindingResponse]
    fixed: list[FindingResponse]
    persistent: list[FindingResponse]