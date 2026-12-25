"""Application entry point.

``create_app`` is a factory so tests can build an isolated app with their own
settings and an empty store. ``app`` at the bottom is what uvicorn serves.
"""

from fastapi import FastAPI

from app.config import Settings, get_settings
from app.errors import register_error_handlers
from app.middleware import register_middleware
from app.routes import findings, search, system
from app.services.store import FindingStore, seed_demo_findings

DESCRIPTION = """
A small findings tracker used to demonstrate **SecureShip**, a CI/CD pipeline
that only deploys when every security gate passes.

Read endpoints are public. Write endpoints require the `X-API-Key` header.
"""


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()

    app = FastAPI(
        title=settings.app_name,
        version=settings.version,
        description=DESCRIPTION,
    )
    app.state.settings = settings
    app.state.store = FindingStore(max_items=settings.max_findings)
    if settings.seed_demo_data:
        seed_demo_findings(app.state.store)

    register_middleware(app)
    register_error_handlers(app)
    app.include_router(system.router)
    app.include_router(findings.router)
    app.include_router(search.router)
    return app


app = create_app()
