"""Request and response models for security findings."""

from datetime import datetime
from enum import StrEnum
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class Severity(StrEnum):
    CRITICAL = "critical"
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"
    INFO = "info"


class Scanner(StrEnum):
    SEMGREP = "semgrep"
    GITLEAKS = "gitleaks"
    TRIVY = "trivy"
    CHECKOV = "checkov"
    MANUAL = "manual"


class FindingStatus(StrEnum):
    OPEN = "open"
    FIXED = "fixed"
    ACCEPTED = "accepted"


# Severities that block a deployment while a finding is still open.
BLOCKING_SEVERITIES = frozenset({Severity.CRITICAL, Severity.HIGH})


class FindingCreate(BaseModel):
    """Payload accepted when recording a new finding.

    ``extra="forbid"`` rejects unknown fields instead of silently dropping
    them, so a client typo becomes a clear 422 rather than lost data.
    """

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

    title: str = Field(min_length=3, max_length=120, examples=["Hard-coded API key"])
    severity: Severity
    scanner: Scanner
    resource: str = Field(
        min_length=1,
        max_length=200,
        description="File, image or cloud resource the finding applies to.",
        examples=["app/config.py"],
    )
    cve_id: str | None = Field(
        default=None,
        pattern=r"^CVE-\d{4}-\d{4,7}$",
        examples=["CVE-2024-12345"],
    )
    description: str | None = Field(default=None, max_length=2000)


class FindingStatusUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: FindingStatus


class Finding(FindingCreate):
    id: UUID
    status: FindingStatus = FindingStatus.OPEN
    created_at: datetime


class FindingSummary(BaseModel):
    total: int
    open: int
    by_severity: dict[Severity, int]
    open_blocking: int = Field(description="Open findings rated critical or high.")
    deployment_blocked: bool
