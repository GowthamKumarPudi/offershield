from typing import Literal

from pydantic import BaseModel, Field

RiskLevel = Literal["low", "medium", "high"]
FlagSource = Literal["rule", "ai", "domain"]
Severity = Literal["low", "medium", "high"]
CheckStatus = Literal["ok", "unavailable", "could_not_check", "error"]


class HealthResponse(BaseModel):
    """Response model for the GET /health endpoint."""

    status: Literal["ok"]
    service: str


class Flag(BaseModel):
    """A single warning sign returned to the user."""

    category: str
    evidence: str
    reason: str
    source: FlagSource


class RuleMatch(BaseModel):
    """Internal match emitted by the deterministic rule or domain checks."""

    category: str
    points: int = Field(ge=0, le=100)
    evidence: str
    reason: str
    source: Literal["rule", "domain"] = "rule"


class AIFlag(BaseModel):
    """Structured warning sign emitted by Gemini."""

    category: str
    evidence: str
    reason: str
    severity: Severity


class AIAnalysisResult(BaseModel):
    """Structured JSON output expected from Gemini analysis."""

    flags: list[AIFlag] = Field(default_factory=list)


class ChecksStatus(BaseModel):
    """Availability status of optional checks."""

    ai: CheckStatus
    domain: CheckStatus


class AnalyzeResponse(BaseModel):
    """Response model for POST /api/analyze."""

    risk_level: RiskLevel
    score: int = Field(ge=0, le=100)
    summary: str
    flags: list[Flag]
    next_steps: list[str]
    checks: ChecksStatus
    extracted_text: str | None = None
