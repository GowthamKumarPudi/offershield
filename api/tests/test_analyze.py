"""API tests for POST /api/analyze in rules mode."""

from fastapi.testclient import TestClient

from app.main import MAX_TEXT_LENGTH, create_app


def test_analyze_flags_high_risk_scam_text() -> None:
    client = TestClient(create_app())
    response = client.post(
        "/api/analyze",
        data={"text": "Pay a registration fee of Rs. 999 today and share your OTP."},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["risk_level"] == "high"
    assert body["score"] >= 60
    assert body["checks"] == {"ai": "unavailable", "domain": "unavailable"}
    assert any(flag["category"] == "payment" for flag in body["flags"])
    assert any("1930" in step for step in body["next_steps"])


def test_analyze_rejects_empty_text() -> None:
    client = TestClient(create_app())
    response = client.post("/api/analyze", data={"text": "   "})
    assert response.status_code == 400


def test_analyze_rejects_oversized_text() -> None:
    client = TestClient(create_app())
    response = client.post("/api/analyze", data={"text": "a" * (MAX_TEXT_LENGTH + 1)})
    assert response.status_code == 400


def test_analyze_rate_limit_blocks_eleventh_request() -> None:
    client = TestClient(create_app())
    for i in range(10):
        resp = client.post("/api/analyze", data={"text": f"Normal offer text {i}"})
        assert resp.status_code == 200
    limited = client.post("/api/analyze", data={"text": "One too many"})
    assert limited.status_code == 429
