from fastapi.testclient import TestClient


def test_search_shows_the_term(client: TestClient):
    response = client.get("/api/v1/search", params={"term": "docker"})
    assert response.status_code == 200
    assert "docker" in response.text
