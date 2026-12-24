"""Application settings.

Every value is read from an environment variable prefixed with ``SECURESHIP_``.
Nothing secret is ever hard-coded: the write API key only exists in the
environment of the running container (set in the Render dashboard).
"""

from functools import lru_cache

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="SECURESHIP_", extra="ignore")

    app_name: str = "SecureShip"
    version: str = "1.0.0"
    environment: str = "development"
    # Baked into the image at build time so a running container can prove
    # which commit it was built from (used by the post-deploy smoke test).
    commit_sha: str = "unknown"
    # Write operations stay disabled until an API key is configured.
    api_key: SecretStr | None = None
    # The store is in memory, so it is bounded to avoid unbounded growth.
    max_findings: int = Field(default=500, ge=1, le=10_000)
    seed_demo_data: bool = True


@lru_cache
def get_settings() -> Settings:
    return Settings()
