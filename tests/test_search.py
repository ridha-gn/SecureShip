from fastapi.testclient import TestClient


def test_search_never_returns_html(client: TestClient):
    response = client.get("/api/v1/search", params={"term": "<script>alert(1)</script>"})
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    assert response.json()["term"] == "<script>alert(1)</script>"
