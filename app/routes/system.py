"""Operational endpoints: used by Docker, Render and the pipeline smoke test."""

from fastapi import APIRouter

from app.dependencies import SettingsDep
from app.schemas import AppInfo, HealthStatus

router = APIRouter(tags=["system"])


@router.get("/", include_in_schema=False)
def root(settings: SettingsDep) -> dict[str, str]:
    return {
        "name": settings.app_name,
        "docs": "/docs",
        "health": "/health",
        "info": "/info",
    }


@router.get("/health", response_model=HealthStatus, summary="Liveness check")
def health() -> HealthStatus:
    """Cheap liveness probe with no dependencies, safe to call every few seconds."""
    return HealthStatus()


@router.get("/info", response_model=AppInfo, summary="Build and runtime information")
def info(settings: SettingsDep) -> AppInfo:
    """Report which build is running.

    The pipeline compares ``commit_sha`` with the commit it just scanned to
    confirm that the image that passed the security gates is the one serving
    traffic.
    """
    return AppInfo(
        name=settings.app_name,
        version=settings.version,
        environment=settings.environment,
        commit_sha=settings.commit_sha,
    )
