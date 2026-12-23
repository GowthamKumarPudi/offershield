"""File upload validation using size limits and real magic-byte inspection."""

from fastapi import HTTPException, status

MAX_FILE_BYTES = 5 * 1024 * 1024  # 5 MB

_PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
_JPEG_MAGIC = b"\xff\xd8\xff"
_PDF_MAGIC = b"%PDF-"


def detect_supported_mime(file_bytes: bytes) -> str | None:
    """Detect PNG, JPEG, or PDF from raw file header bytes (magic numbers)."""
    if file_bytes.startswith(_PNG_MAGIC):
        return "image/png"
    if file_bytes.startswith(_JPEG_MAGIC):
        return "image/jpeg"
    if file_bytes.startswith(_PDF_MAGIC):
        return "application/pdf"
    return None


def validate_uploaded_file(file_bytes: bytes) -> str:
    """Validate uploaded file size and magic bytes, returning the verified MIME type."""
    if not file_bytes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )
    if len(file_bytes) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is too large. Maximum size is 5 MB.",
        )
    mime_type = detect_supported_mime(file_bytes)
    if mime_type is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Unsupported file type. Please upload a PNG, JPG, or PDF file.",
        )
    return mime_type
