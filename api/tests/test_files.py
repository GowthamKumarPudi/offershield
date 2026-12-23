"""Tests for file upload validation (size and magic bytes) and extraction errors."""

from fastapi.testclient import TestClient

from app import main
from app.files import MAX_FILE_BYTES, validate_uploaded_file

_VALID_PNG = b"\x89PNG\r\n\x1a\n" + b"fake-png-content"
_VALID_JPG = b"\xff\xd8\xff\xe0" + b"fake-jpg-content"
_VALID_PDF = b"%PDF-1.4\n%content"


def test_valid_magic_bytes_accepted() -> None:
    assert validate_uploaded_file(_VALID_PNG) == "image/png"
    assert validate_uploaded_file(_VALID_JPG) == "image/jpeg"
    assert validate_uploaded_file(_VALID_PDF) == "application/pdf"


def test_spoofed_extension_rejected() -> None:
    client = TestClient(main.create_app())
    resp = client.post(
        "/api/analyze",
        files={"file": ("offer.pdf", b"#!/bin/bash\necho hacked", "application/pdf")},
    )
    assert resp.status_code == 400
    assert "Unsupported file type" in resp.json()["detail"]


def test_oversized_file_rejected() -> None:
    client = TestClient(main.create_app())
    big_pdf = _VALID_PDF + b"0" * MAX_FILE_BYTES
    resp = client.post(
        "/api/analyze",
        files={"file": ("huge.pdf", big_pdf, "application/pdf")},
    )
    assert resp.status_code == 400
    assert "5 MB" in resp.json()["detail"]


def test_unreadable_file_returns_error_not_low_risk(monkeypatch) -> None:
    def _fail(_bytes: bytes, _mime: str) -> str:
        raise RuntimeError("No readable text was found in the uploaded file.")

    monkeypatch.setattr(main, "extract_text_from_file", _fail)
    client = TestClient(main.create_app())
    resp = client.post(
        "/api/analyze",
        files={"file": ("blank.png", _VALID_PNG, "image/png")},
    )
    assert resp.status_code == 422
    assert "No readable text" in resp.json()["detail"]


def test_valid_file_extraction_runs_full_pipeline(monkeypatch) -> None:
    monkeypatch.setattr(
        main,
        "extract_text_from_file",
        lambda _b, _m: "Pay a registration fee of Rs. 999 to confirm your offer.",
    )
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    client = TestClient(main.create_app())
    resp = client.post(
        "/api/analyze",
        files={"file": ("offer.png", _VALID_PNG, "image/png")},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["risk_level"] == "high"
    assert body["score"] >= 60
    assert body["extracted_text"] == "Pay a registration fee of Rs. 999 to confirm your offer."
