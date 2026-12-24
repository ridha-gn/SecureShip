"""Shared FastAPI dependencies."""

import secrets
from typing import Annotated

from fastapi import Depends, HTTPException, Request, Security, status
from fastapi.security import APIKeyHeader

from app.config import Settings
from app.services.store import FindingStore

api_key_header = APIKeyHeader(
    name="X-API-Key",
    auto_error=False,
    description="Required for write operations.",
)


def get_app_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_store(request: Request) -> FindingStore:
    return request.app.state.store


SettingsDep = Annotated[Settings, Depends(get_app_settings)]
StoreDep = Annotated[FindingStore, Depends(get_store)]


def require_api_key(
    settings: SettingsDep,
    provided: Annotated[str | None, Security(api_key_header)] = None,
) -> None:
    """Protect write endpoints with a shared API key.

    Secure by default: when no key is configured the write endpoints are
    disabled rather than left open. ``compare_digest`` runs in constant time
    so the response time does not leak how many characters matched.
    """
    if settings.api_key is None:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Write operations are disabled: no API key is configured.",
        )
    expected = settings.api_key.get_secret_value().encode()
    if provided is None or not secrets.compare_digest(provided.encode(), expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid API key.",
            headers={"WWW-Authenticate": "APIKey"},
        )
