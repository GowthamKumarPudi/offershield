"""Tests for Gemini fallback, evidence verification, and mocked structured output."""

from types import SimpleNamespace
from unittest.mock import MagicMock

from app import llm
from app.schemas import AIFlag


def test_missing_api_key_falls_back_cleanly(monkeypatch) -> None:
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    flags, status = llm.analyze_with_gemini("Pay Rs. 500 registration fee.")
    assert flags == []
    assert status == "unavailable"


def test_verify_evidence_drops_unmatched_quotes() -> None:
    text = "Please join our Telegram channel for direct selection today."
    flags = [
        AIFlag(
            category="messaging_only",
            evidence="join our Telegram channel",
            reason="Uses Telegram.",
            severity="medium",
        ),
        AIFlag(
            category="payment",
            evidence="pay Rs. 5000 upfront",
            reason="Hallucinated fee quote.",
            severity="high",
        ),
        AIFlag(
            category="other",
            evidence="   ",
            reason="Blank evidence.",
            severity="low",
        ),
    ]
    verified = llm.verify_evidence_quotes(flags, redacted_text=text)
    assert len(verified) == 1
    assert verified[0].category == "messaging_only"


def test_gemini_error_falls_back_to_error_status(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key")
    mock_client = MagicMock()
    mock_client.models.generate_content.side_effect = RuntimeError("network timeout")
    monkeypatch.setattr(llm, "_build_client", lambda _key: mock_client)

    flags, status = llm.analyze_with_gemini("Sample offer text")
    assert flags == []
    assert status == "error"


def test_gemini_success_verifies_quotes(monkeypatch) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key")
    mock_response = SimpleNamespace(
        text=(
            '{"flags": ['
            '{"category": "vague_role", "evidence": "do simple online tasks", '
            '"reason": "Job duties are vague.", "severity": "medium"},'
            '{"category": "payment", "evidence": "not in the message", '
            '"reason": "Should be dropped.", "severity": "high"}'
            "]}"
        )
    )
    mock_client = MagicMock()
    mock_client.models.generate_content.return_value = mock_response
    monkeypatch.setattr(llm, "_build_client", lambda _key: mock_client)

    flags, status = llm.analyze_with_gemini("Earn money if you do simple online tasks.")
    assert status == "ok"
    assert len(flags) == 1
    assert flags[0].category == "vague_role"
