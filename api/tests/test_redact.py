"""Tests for PII redaction preserving email domains."""

from app.redact import redact_pii


def test_masks_email_local_part_and_keeps_domain() -> None:
    text = "Contact hr.scam.team@gmail.com or recruiter@infosys.com for details."
    redacted = redact_pii(text)
    assert "hr.scam.team" not in redacted
    assert "recruiter@" not in redacted
    assert "[REDACTED_EMAIL]@gmail.com" in redacted
    assert "[REDACTED_EMAIL]@infosys.com" in redacted


def test_masks_phone_aadhaar_pan_and_bank_number() -> None:
    text = (
        "Call +91 98765 43210 or 9123456789. "
        "Aadhaar: 2345 6789 0123. "
        "PAN: ABCDE1234F. "
        "Account no: 12345678901234."
    )
    redacted = redact_pii(text)
    assert "98765" not in redacted
    assert "9123456789" not in redacted
    assert "2345 6789 0123" not in redacted
    assert "ABCDE1234F" not in redacted
    assert "12345678901234" not in redacted
    assert "[REDACTED_PHONE]" in redacted
    assert "[REDACTED_AADHAAR]" in redacted
    assert "[REDACTED_PAN]" in redacted
    assert "[REDACTED_ACCOUNT]" in redacted


def test_keeps_non_pii_scam_signals_intact() -> None:
    text = "Pay a registration fee of Rs. 999 today via UPI."
    assert redact_pii(text) == text
