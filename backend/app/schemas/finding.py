
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class FindingCreate(BaseModel):
    scan_id: int

    scanner: str = Field(min_length=1, max_length=30)
    rule_id: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=255)

    description: str | None = None
    severity: str | None = None
    scanner_severity: str | None = None

    file_path: str = Field(min_length=1, max_length=1000)

    start_line: int | None = None
    start_column: int | None = None
    end_line: int | None = None
    end_column: int | None = None

    cwe: list | None = None
    owasp: list | None = None

    package_name: str | None = None
    package_type: str | None = None
    installed_version: str | None = None
    fixed_version: str | None = None

    cvss: dict | None = None
    references: list | None = None

    raw_finding: dict


class FindingResponse(BaseModel):
    id: int
    scan_id: int

    scanner: str
    rule_id: str
    title: str

    description: str | None
    severity: str | None
    scanner_severity: str | None

    file_path: str

    start_line: int | None
    start_column: int | None
    end_line: int | None
    end_column: int | None

    cwe: list | None
    owasp: list | None

    package_name: str | None
    package_type: str | None
    installed_version: str | None
    fixed_version: str | None

    cvss: dict | None
    references: list | None

    raw_finding: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
