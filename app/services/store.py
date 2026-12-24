"""In-memory storage for findings.

A real service would use a database. Memory is enough here because the
project is about the delivery pipeline, not persistence. The trade-off is
documented in the README: data is lost whenever the container restarts.
"""

from datetime import UTC, datetime
from threading import Lock
from uuid import UUID, uuid4

from app.schemas.finding import (
    BLOCKING_SEVERITIES,
    Finding,
    FindingCreate,
    FindingStatus,
    FindingSummary,
    Scanner,
    Severity,
)


class StoreFullError(Exception):
    """Raised when the store has reached its configured capacity."""


class FindingStore:
    def __init__(self, max_items: int = 500) -> None:
        self._max_items = max_items
        self._items: dict[UUID, Finding] = {}
        # FastAPI runs sync endpoints in a thread pool, so guard the dict.
        self._lock = Lock()

    def add(self, payload: FindingCreate) -> Finding:
        with self._lock:
            if len(self._items) >= self._max_items:
                raise StoreFullError
            finding = Finding(
                id=uuid4(),
                created_at=datetime.now(UTC),
                **payload.model_dump(),
            )
            self._items[finding.id] = finding
            return finding

    def get(self, finding_id: UUID) -> Finding | None:
        with self._lock:
            return self._items.get(finding_id)

    def list(
        self,
        severity: Severity | None = None,
        status: FindingStatus | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> list[Finding]:
        with self._lock:
            items = list(self._items.values())
        if severity is not None:
            items = [f for f in items if f.severity == severity]
        if status is not None:
            items = [f for f in items if f.status == status]
        return items[offset : offset + limit]

    def set_status(self, finding_id: UUID, status: FindingStatus) -> Finding | None:
        with self._lock:
            current = self._items.get(finding_id)
            if current is None:
                return None
            updated = current.model_copy(update={"status": status})
            self._items[finding_id] = updated
            return updated

    def delete(self, finding_id: UUID) -> bool:
        with self._lock:
            return self._items.pop(finding_id, None) is not None

    def summary(self) -> FindingSummary:
        with self._lock:
            items = list(self._items.values())
        open_items = [f for f in items if f.status == FindingStatus.OPEN]
        open_blocking = sum(1 for f in open_items if f.severity in BLOCKING_SEVERITIES)
        return FindingSummary(
            total=len(items),
            open=len(open_items),
            by_severity={s: sum(1 for f in items if f.severity == s) for s in Severity},
            open_blocking=open_blocking,
            deployment_blocked=open_blocking > 0,
        )


# Clearly synthetic examples so the public demo has something to show.
DEMO_FINDINGS = (
    FindingCreate(
        title="[sample] Hard-coded credential in source file",
        severity=Severity.HIGH,
        scanner=Scanner.GITLEAKS,
        resource="app/example.py",
        description="Sample data. Shows the kind of finding that blocks a deployment.",
    ),
    FindingCreate(
        title="[sample] S3 bucket allows public ACLs",
        severity=Severity.MEDIUM,
        scanner=Scanner.CHECKOV,
        resource="infrastructure/terraform/main.tf",
        description="Sample data. Checkov check CKV_AWS_53.",
    ),
    FindingCreate(
        title="[sample] Outdated base image package",
        severity=Severity.LOW,
        scanner=Scanner.TRIVY,
        resource="python:3.14-alpine",
        description="Sample data. Low severity findings are reported but do not block.",
    ),
)


def seed_demo_findings(store: FindingStore) -> None:
    for payload in DEMO_FINDINGS:
        store.add(payload)
