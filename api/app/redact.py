"""Mask personal data before sending offer text to the AI analysis call."""

import re

# Preserve the email domain so AI can still inspect recruiter domains (e.g. gmail.com).
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+)@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

# PAN format: 5 letters, 4 digits, 1 letter (case-insensitive).
_PAN_RE = re.compile(r"\b[A-Za-z]{5}\d{4}[A-Za-z]\b")

# Aadhaar: 12 digits grouped as 4-4-4 (spaces or hyphens) or continuous.
_AADHAAR_RE = re.compile(r"\b\d{4}[\s-]\d{4}[\s-]\d{4}\b|\b(?<!\d)[2-9]\d{11}(?!\d)\b")

# Indian & international phone numbers (optional +91/0 prefix, 10 digits with optional separators).
_PHONE_RE = re.compile(
    r"(?<!\w)(?:\+?91[\s.-]?|0)?[6-9]\d{4}[\s.-]?\d{5}(?!\w)"
    r"|(?<!\w)\+\d{1,3}[\s.-]?\d{3,5}[\s.-]?\d{3,5}[\s.-]?\d{2,5}(?!\w)"
)

# Bank account numbers: 9-18 digits, either continuous or labeled with account keywords.
_LABELED_BANK_RE = re.compile(
    r"(?i)((?:account|a/c|acct|bank)\s*(?:no\.?|number|#|:)?\s*)(\d[\d\s-]{7,20}\d)"
)
_LONG_DIGITS_RE = re.compile(r"(?<!\d)\d{9,18}(?!\d)")


def mask_emails(text: str) -> str:
    """Replace the local part of email addresses while keeping the domain."""
    return _EMAIL_RE.sub(r"[REDACTED_EMAIL]@\2", text)


def mask_pan(text: str) -> str:
    """Mask Indian PAN card numbers."""
    return _PAN_RE.sub("[REDACTED_PAN]", text)


def mask_aadhaar(text: str) -> str:
    """Mask 12-digit Indian Aadhaar numbers."""
    return _AADHAAR_RE.sub("[REDACTED_AADHAAR]", text)


def mask_phones(text: str) -> str:
    """Mask phone numbers."""
    return _PHONE_RE.sub("[REDACTED_PHONE]", text)


def mask_bank_numbers(text: str) -> str:
    """Mask bank account numbers."""
    text = _LABELED_BANK_RE.sub(r"\1[REDACTED_ACCOUNT]", text)
    return _LONG_DIGITS_RE.sub("[REDACTED_ACCOUNT]", text)


def redact_pii(text: str) -> str:
    """Mask sensitive personal details while keeping email domains intact."""
    result = mask_emails(text)
    result = mask_pan(result)
    result = mask_aadhaar(result)
    result = mask_phones(result)
    result = mask_bank_numbers(result)
    return result
