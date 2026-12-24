from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app

URL = "/api/v1/findings"


def create(client: TestClient, auth: dict, payload: dict, **overrides) -> dict:
    response = client.post(URL, json={**payload, **overrides}, headers=auth)
    assert response.status_code == 201, response.text
    return response.json()


# --- create -----------------------------------------------------------------


def test_create_returns_201_with_location(client, auth, payload):
    response = client.post(URL, json=payload, headers=auth)
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "open"
    assert body["title"] == payload["title"]
    assert response.headers["Location"] == f"{URL}/{body['id']}"


def test_create_strips_surrounding_whitespace(client, auth, payload):
    body = create(client, auth, payload, title="   Padded title   ")
    assert body["title"] == "Padded title"


def test_create_accepts_valid_cve_id(client, auth, payload):
    body = create(client, auth, payload, cve_id="CVE-2024-12345")
    assert body["cve_id"] == "CVE-2024-12345"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("title", "ab"),
        ("title", "x" * 121),
        ("severity", "catastrophic"),
        ("scanner", "nessus"),
        ("resource", ""),
        ("cve_id", "CVE-24-1"),
        ("cve_id", "not-a-cve"),
        ("description", "x" * 2001),
    ],
)
def test_create_rejects_invalid_values(client, auth, payload, field, value):
    response = client.post(URL, json={**payload, field: value}, headers=auth)
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "validation_error"
    assert error["details"][0]["field"] == f"body.{field}"


def test_create_rejects_unknown_fields(client, auth, payload):
    response = client.post(URL, json={**payload, "is_admin": True}, headers=auth)
    assert response.status_code == 422


def test_create_rejects_missing_required_field(client, auth, payload):
    del payload["severity"]
    response = client.post(URL, json=payload, headers=auth)
    assert response.status_code == 422


def test_validation_error_does_not_echo_input(client, auth, payload):
    response = client.post(URL, json={**payload, "severity": "secret-value-123"}, headers=auth)
    assert "secret-value-123" not in str(response.json()["error"]["details"][0].get("input", ""))
    assert "input" not in response.json()["error"]["details"][0]


def test_create_returns_507_when_store_is_full(client, auth, payload):
    for _ in range(5):
        create(client, auth, payload)
    response = client.post(URL, json=payload, headers=auth)
    assert response.status_code == 507
    assert response.json()["error"]["code"] == "store_full"


# --- authentication ---------------------------------------------------------


def test_write_without_key_is_rejected(client, payload):
    response = client.post(URL, json=payload)
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "unauthorized"
    assert response.headers["WWW-Authenticate"] == "APIKey"


def test_write_with_wrong_key_is_rejected(client, payload):
    response = client.post(URL, json=payload, headers={"X-API-Key": "wrong"})
    assert response.status_code == 401


def test_writes_are_disabled_when_no_key_is_configured(payload):
    client = TestClient(create_app(Settings(seed_demo_data=False)))
    response = client.post(URL, json=payload, headers={"X-API-Key": "anything"})
    assert response.status_code == 503
    assert response.json()["error"]["code"] == "service_unavailable"


def test_patch_and_delete_require_key(client, auth, payload):
    finding_id = create(client, auth, payload)["id"]
    assert client.patch(f"{URL}/{finding_id}", json={"status": "fixed"}).status_code == 401
    assert client.delete(f"{URL}/{finding_id}").status_code == 401


def test_reads_do_not_require_key(client):
    assert client.get(URL).status_code == 200
    assert client.get(f"{URL}/summary").status_code == 200


# --- read -------------------------------------------------------------------


def test_list_is_empty_at_start(client):
    assert client.get(URL).json() == []


def test_get_returns_created_finding(client, auth, payload):
    created = create(client, auth, payload)
    response = client.get(f"{URL}/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_id_returns_404(client):
    response = client.get(f"{URL}/{uuid4()}")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_get_malformed_id_returns_422(client):
    assert client.get(f"{URL}/not-a-uuid").status_code == 422


def test_list_filters_by_severity_and_status(client, auth, payload):
    high = create(client, auth, payload, severity="high")
    create(client, auth, payload, severity="low")
    client.patch(f"{URL}/{high['id']}", json={"status": "fixed"}, headers=auth)

    assert [f["severity"] for f in client.get(URL, params={"severity": "low"}).json()] == ["low"]
    assert [f["id"] for f in client.get(URL, params={"status": "fixed"}).json()] == [high["id"]]
    assert client.get(URL, params={"severity": "critical"}).json() == []


def test_list_supports_pagination(client, auth, payload):
    ids = [create(client, auth, payload)["id"] for _ in range(4)]
    page = client.get(URL, params={"limit": 2, "offset": 1}).json()
    assert [f["id"] for f in page] == ids[1:3]


@pytest.mark.parametrize(
    "params", [{"limit": 0}, {"limit": 101}, {"offset": -1}, {"severity": "x"}]
)
def test_list_rejects_invalid_query(client, params):
    assert client.get(URL, params=params).status_code == 422


# --- update and delete ------------------------------------------------------


def test_patch_changes_status(client, auth, payload):
    finding_id = create(client, auth, payload)["id"]
    response = client.patch(f"{URL}/{finding_id}", json={"status": "accepted"}, headers=auth)
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"


def test_patch_rejects_invalid_status(client, auth, payload):
    finding_id = create(client, auth, payload)["id"]
    response = client.patch(f"{URL}/{finding_id}", json={"status": "ignored"}, headers=auth)
    assert response.status_code == 422


def test_patch_unknown_id_returns_404(client, auth):
    response = client.patch(f"{URL}/{uuid4()}", json={"status": "fixed"}, headers=auth)
    assert response.status_code == 404


def test_delete_removes_finding(client, auth, payload):
    finding_id = create(client, auth, payload)["id"]
    response = client.delete(f"{URL}/{finding_id}", headers=auth)
    assert response.status_code == 204
    assert response.content == b""
    assert client.get(f"{URL}/{finding_id}").status_code == 404


def test_delete_unknown_id_returns_404(client, auth):
    assert client.delete(f"{URL}/{uuid4()}", headers=auth).status_code == 404


# --- summary ----------------------------------------------------------------


def test_summary_of_empty_store(client):
    body = client.get(f"{URL}/summary").json()
    assert body["total"] == 0
    assert body["deployment_blocked"] is False


def test_summary_blocks_on_open_high_or_critical(client, auth, payload):
    blocker = create(client, auth, payload, severity="critical")
    create(client, auth, payload, severity="medium")

    body = client.get(f"{URL}/summary").json()
    assert body["total"] == 2
    assert body["open"] == 2
    assert body["by_severity"]["critical"] == 1
    assert body["open_blocking"] == 1
    assert body["deployment_blocked"] is True

    client.patch(f"{URL}/{blocker['id']}", json={"status": "fixed"}, headers=auth)
    body = client.get(f"{URL}/summary").json()
    assert body["open_blocking"] == 0
    assert body["deployment_blocked"] is False
