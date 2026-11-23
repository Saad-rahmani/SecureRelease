
from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ApplicationSettingsUpdate(BaseModel):
    semgrep_enabled: bool | None = None
    trivy_enabled: bool | None = None


class ApplicationSettingsResponse(BaseModel):
    id: int
    semgrep_enabled: bool
    trivy_enabled: bool
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)
