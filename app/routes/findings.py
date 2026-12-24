"""CRUD endpoints for security findings."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status

from app.dependencies import StoreDep, require_api_key
from app.schemas import (
    ErrorResponse,
    Finding,
    FindingCreate,
    FindingStatus,
    FindingStatusUpdate,
    FindingSummary,
    Severity,
)
from app.services.store import StoreFullError

router = APIRouter(prefix="/api/v1/findings", tags=["findings"])

NOT_FOUND = {404: {"model": ErrorResponse, "description": "Finding not found"}}
AUTH_ERRORS = {
    401: {"model": ErrorResponse, "description": "Missing or invalid API key"},
    503: {"model": ErrorResponse, "description": "Write operations are disabled"},
}


def _not_found(finding_id: UUID) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Finding {finding_id} was not found.",
    )


@router.post(
    "",
    response_model=Finding,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_api_key)],
    responses={**AUTH_ERRORS, 507: {"model": ErrorResponse, "description": "Store is full"}},
    summary="Record a finding",
)
def create_finding(payload: FindingCreate, store: StoreDep, response: Response) -> Finding:
    try:
        finding = store.add(payload)
    except StoreFullError:
        raise HTTPException(
            status_code=status.HTTP_507_INSUFFICIENT_STORAGE,
            detail="The findings store is full.",
        ) from None
    response.headers["Location"] = f"/api/v1/findings/{finding.id}"
    return finding


@router.get("", response_model=list[Finding], summary="List findings")
def list_findings(
    store: StoreDep,
    severity: Severity | None = None,
    finding_status: Annotated[FindingStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
) -> list[Finding]:
    return store.list(severity=severity, status=finding_status, limit=limit, offset=offset)


# Declared before "/{finding_id}" so "summary" is not parsed as an id.
@router.get("/summary", response_model=FindingSummary, summary="Counts and gate verdict")
def findings_summary(store: StoreDep) -> FindingSummary:
    return store.summary()


@router.get("/{finding_id}", response_model=Finding, responses=NOT_FOUND, summary="Get a finding")
def get_finding(finding_id: UUID, store: StoreDep) -> Finding:
    finding = store.get(finding_id)
    if finding is None:
        raise _not_found(finding_id)
    return finding


@router.patch(
    "/{finding_id}",
    response_model=Finding,
    dependencies=[Depends(require_api_key)],
    responses={**NOT_FOUND, **AUTH_ERRORS},
    summary="Change the status of a finding",
)
def update_finding_status(
    finding_id: UUID, payload: FindingStatusUpdate, store: StoreDep
) -> Finding:
    finding = store.set_status(finding_id, payload.status)
    if finding is None:
        raise _not_found(finding_id)
    return finding


@router.delete(
    "/{finding_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(require_api_key)],
    responses={**NOT_FOUND, **AUTH_ERRORS},
    summary="Delete a finding",
)
def delete_finding(finding_id: UUID, store: StoreDep) -> Response:
    if not store.delete(finding_id):
        raise _not_found(finding_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
