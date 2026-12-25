from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


def test_health_returns_ok(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_info_reports_build_details(client: TestClient):
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json() == {
        "name": "SecureShip",
        "version": "1.1.0",
        "environment": "test",
        "commit_sha": "abc1234",
    }


def test_info_never_exposes_the_api_key(client: TestClient):
    assert "unit-test-key" not in client.get("/info").text


def test_root_points_to_docs(client: TestClient):
    body = client.get("/").json()
    assert body["docs"] == "/docs"


def test_openapi_schema_is_served(client: TestClient):
    response = client.get("/openapi.json")
    assert response.status_code == 200
    assert "/api/v1/findings" in response.json()["paths"]


def test_security_headers_are_set(client: TestClient):
    headers = client.get("/health").headers
    assert headers["X-Content-Type-Options"] == "nosniff"
    assert headers["X-Frame-Options"] == "DENY"
    assert headers["Referrer-Policy"] == "no-referrer"
    assert headers["Cross-Origin-Resource-Policy"] == "same-origin"
    assert "max-age" in headers["Strict-Transport-Security"]
    assert headers["Content-Security-Policy"].startswith("default-src 'none'")
    assert headers["Cache-Control"] == "no-store"


def test_docs_are_not_given_the_strict_csp(client: TestClient):
    assert "Content-Security-Policy" not in client.get("/docs").headers


def test_unknown_route_uses_error_envelope(client: TestClient):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_wrong_method_returns_405(client: TestClient):
    response = client.post("/health")
    assert response.status_code == 405
    assert response.json()["error"]["code"] == "method_not_allowed"


def test_unexpected_error_returns_500_without_details():
    app = create_app(Settings(seed_demo_data=False))

    @app.get("/boom")
    def boom():
        raise RuntimeError("database password is hunter2")

    response = TestClient(app, raise_server_exceptions=False).get("/boom")
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert "hunter2" not in response.text


def test_demo_data_is_seeded_by_default():
    client = TestClient(create_app(Settings()))
    findings = client.get("/api/v1/findings").json()
    assert len(findings) == 3
    assert all(f["title"].startswith("[sample]") for f in findings)
