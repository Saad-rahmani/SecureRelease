
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ScanCreate(BaseModel):
    project_id: int
    source_version_id: int


class ScanResponse(BaseModel):
    id: int
    project_id: int
    source_version_id: int | None = None
    status: str
    started_at: datetime | None
    completed_at: datetime | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
