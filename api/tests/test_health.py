from fastapi.testclient import TestClient

from app.main import create_app


def test_health_returns_ok() -> None:
    client = TestClient(create_app())
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "offershield-api"}


def test_cors_allows_configured_frontend_origin(monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:3000")
    client = TestClient(create_app())

    response = client.get("/health", headers={"Origin": "http://localhost:3000"})

    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"


def test_cors_blocks_unlisted_origin(monkeypatch) -> None:
    monkeypatch.setenv("FRONTEND_URL", "http://localhost:3000")
    client = TestClient(create_app())

    response = client.get("/health", headers={"Origin": "https://evil.example.com"})

    assert response.status_code == 200
    assert "access-control-allow-origin" not in response.headers
