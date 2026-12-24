"""Models for the operational endpoints and the shared error envelope."""

from typing import Any

from pydantic import BaseModel


class HealthStatus(BaseModel):
    status: str = "ok"


class AppInfo(BaseModel):
    name: str
    version: str
    environment: str
    commit_sha: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: list[dict[str, Any]] | None = None


class ErrorResponse(BaseModel):
    """Every error returned by the API uses this single shape."""

    error: ErrorBody
