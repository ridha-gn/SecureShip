import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

# Synthetic value used only inside the test process. It is not a credential.
TEST_API_KEY = "unit-test-key"


@pytest.fixture
def settings() -> Settings:
    return Settings(
        environment="test",
        commit_sha="abc1234",
        api_key=TEST_API_KEY,
        seed_demo_data=False,
        max_findings=5,
    )


@pytest.fixture
def client(settings: Settings) -> TestClient:
    return TestClient(create_app(settings))


@pytest.fixture
def auth() -> dict[str, str]:
    return {"X-API-Key": TEST_API_KEY}


@pytest.fixture
def payload() -> dict:
    return {
        "title": "Hard-coded API key",
        "severity": "high",
        "scanner": "gitleaks",
        "resource": "app/config.py",
    }
