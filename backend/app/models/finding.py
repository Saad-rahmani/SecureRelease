
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Finding(Base):
    __tablename__ = "findings"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        index=True,
    )

    scan_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("scans.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    scanner: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    rule_id: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    title: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
    )

    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    severity: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    scanner_severity: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    file_path: Mapped[str] = mapped_column(
        String(1000),
        nullable=False,
    )

    start_line: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    start_column: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    end_line: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    end_column: Mapped[int | None] = mapped_column(
        Integer,
        nullable=True,
    )

    cwe: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    owasp: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    package_name: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    package_type: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    installed_version: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    fixed_version: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    cvss: Mapped[dict | None] = mapped_column(
        JSON,
        nullable=True,
    )

    references: Mapped[list | None] = mapped_column(
        JSON,
        nullable=True,
    )

    raw_finding: Mapped[dict] = mapped_column(
        JSON,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    scan: Mapped["Scan"] = relationship(
        back_populates="findings",
    )
