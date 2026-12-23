import os

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.middleware.cors import CORSMiddleware
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.domain import check_domains
from app.files import MAX_FILE_BYTES, validate_uploaded_file
from app.llm import analyze_with_gemini, extract_text_from_file
from app.redact import redact_pii
from app.rules import run_rules
from app.schemas import AnalyzeResponse, ChecksStatus, HealthResponse
from app.scoring import score_findings

MAX_TEXT_LENGTH = 10_000


def get_allowed_origins() -> list[str]:
    """Read the allowed frontend origin from the environment."""
    frontend_url = os.getenv("FRONTEND_URL", "http://localhost:3000").rstrip("/")
    return [frontend_url]


def _validate_text_input(text: str | None) -> str:
    """Ensure pasted text is non-empty and within the character limit."""
    cleaned = (text or "").strip()
    if not cleaned:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please paste a job offer message or upload a supported file.",
        )
    if len(cleaned) > MAX_TEXT_LENGTH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Text is too long. Maximum length is {MAX_TEXT_LENGTH:,} characters.",
        )
    return cleaned


async def _extract_input_content(
    text: str | None,
    file: UploadFile | None,
) -> tuple[str, str | None]:
    """Validate and return `(text_to_analyze, extracted_text_for_response)`."""
    if file is not None:
        # Read at most MAX_FILE_BYTES + 1 so oversized uploads fail without loading all bytes.
        raw_bytes = await file.read(MAX_FILE_BYTES + 1)
        mime_type = validate_uploaded_file(raw_bytes)
        try:
            extracted = extract_text_from_file(raw_bytes, mime_type)
        except RuntimeError as exc:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
                detail=str(exc),
            ) from exc
        if len(extracted) > MAX_TEXT_LENGTH:
            extracted = extracted[:MAX_TEXT_LENGTH]
        return extracted, extracted

    content = _validate_text_input(text)
    return content, None


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    limiter = Limiter(key_func=get_remote_address)

    application = FastAPI(
        title="OfferShield API",
        version="0.5.0",
    )
    application.state.limiter = limiter
    application.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    application.add_middleware(
        CORSMiddleware,
        allow_origins=get_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type"],
    )

    @application.get("/health", response_model=HealthResponse)
    def health_check() -> HealthResponse:
        """Return API health status for uptime and frontend connectivity checks."""
        return HealthResponse(status="ok", service="offershield-api")

    @application.post("/api/analyze", response_model=AnalyzeResponse)
    @limiter.limit("10/minute")
    async def analyze_offer(
        request: Request,
        text: str | None = Form(default=None),
        file: UploadFile | None = File(default=None),
    ) -> AnalyzeResponse:
        """Run rules, domain checks, PII redaction, and Gemini analysis in memory."""
        del request  # Required by slowapi decorator.
        content, extracted_text = await _extract_input_content(text=text, file=file)

        rule_matches = run_rules(content)
        domain_matches, domain_status = check_domains(content)
        all_matches = rule_matches + domain_matches

        redacted = redact_pii(content)
        ai_flags, ai_status = analyze_with_gemini(
            redacted_text=redacted,
            original_text=content,
        )

        checks = ChecksStatus(ai=ai_status, domain=domain_status)
        return score_findings(
            rule_matches=all_matches,
            ai_flags=ai_flags,
            checks=checks,
            extracted_text=extracted_text,
        )

    return application


app = create_app()
