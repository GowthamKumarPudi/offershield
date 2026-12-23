"""Scoring, deduplication, and safe user-facing wording for OfferShield."""

from app.schemas import (
    AIFlag,
    AnalyzeResponse,
    ChecksStatus,
    Flag,
    RiskLevel,
    RuleMatch,
)

AI_SEVERITY_POINTS: dict[str, int] = {
    "low": 5,
    "medium": 10,
    "high": 20,
}

AI_POINTS_CAP = 40
MAX_SCORE = 100
LOW_MAX_SCORE = 29
MEDIUM_MAX_SCORE = 59

_CANONICAL_CATEGORY: dict[str, str] = {
    "payment": "payment",
    "fee": "payment",
    "fees": "payment",
    "deposit": "payment",
    "registration_fee": "payment",
    "money": "payment",
    "credentials": "credentials",
    "otp": "credentials",
    "pin": "credentials",
    "password": "credentials",
    "card": "credentials",
    "card_details": "credentials",
    "bank_details": "credentials",
    "remote_access": "remote_access",
    "apk": "remote_access",
    "malware": "remote_access",
    "screen_share": "remote_access",
    "free_email": "free_email",
    "personal_email": "free_email",
    "recruiter_email": "free_email",
    "new_domain": "new_domain",
    "domain_age": "new_domain",
    "lookalike_domain": "lookalike_domain",
    "lookalike": "lookalike_domain",
    "typosquatting": "lookalike_domain",
    "impersonation_domain": "lookalike_domain",
    "no_interview": "no_interview",
    "direct_selection": "no_interview",
    "unrealistic_pay": "unrealistic_pay",
    "too_good_to_be_true": "unrealistic_pay",
    "task_scam": "unrealistic_pay",
    "messaging_only": "messaging_only",
    "whatsapp": "messaging_only",
    "telegram": "messaging_only",
    "urgency": "urgency",
    "pressure": "urgency",
}


def canonical_category(raw_category: str) -> str:
    """Map category aliases to a single key so each issue is counted once."""
    normalized = raw_category.strip().lower().replace("-", "_").replace(" ", "_")
    return _CANONICAL_CATEGORY.get(normalized, normalized)


def risk_level_for_score(score: int) -> RiskLevel:
    """Convert a numeric score (0-100) into a risk band."""
    if score <= LOW_MAX_SCORE:
        return "low"
    if score <= MEDIUM_MAX_SCORE:
        return "medium"
    return "high"


def build_summary(risk_level: RiskLevel, flag_count: int, checks: ChecksStatus) -> str:
    """Generate a careful summary that never claims an offer is safe or real."""
    ai_note = ""
    if checks.ai != "ok":
        ai_note = " Note: the AI check did not run, so this result is based on rule checks only."

    if risk_level == "low":
        base = (
            "No major warning signs found. This does not prove the offer is real. "
            "Confirm it on the company's official website."
        )
        if flag_count > 0:
            base = (
                f"{flag_count} minor warning sign(s) found, but no major warning signs found. "
                "This does not prove the offer is real. Confirm it on the company's official website."
            )
        return base + ai_note

    if risk_level == "medium":
        return (
            f"Caution: {flag_count} warning sign(s) found. Pause and verify the recruiter "
            "and role through official company channels before replying or sharing details."
            + ai_note
        )

    return (
        f"High risk: {flag_count} warning sign(s) detected, including strong indicators "
        "commonly seen in job scams. Do not pay or share sensitive details."
        + ai_note
    )


def build_next_steps(risk_level: RiskLevel) -> list[str]:
    """Return actionable safety next steps for the detected risk level."""
    if risk_level == "high":
        return [
            "Do not pay any fees, deposits, or charges, and do not share OTPs, PINs, passwords, or card details.",
            "Verify the job opening independently on the company's official website or careers portal.",
            "If you already lost money or shared banking details, call 1930 immediately or report at cybercrime.gov.in.",
        ]

    if risk_level == "medium":
        return [
            "Do not pay money or install unfamiliar apps until you independently confirm the offer.",
            "Contact the company using a phone number or careers email from its official website.",
            "Ask for a formal interview and an offer email from the company's official domain.",
        ]

    return [
        "Confirm the job listing directly on the company's official careers page.",
        "Check that the recruiter's email domain matches the company's real website.",
        "Never pay upfront fees or share OTPs, PINs, or passwords during hiring.",
    ]


def score_findings(
    rule_matches: list[RuleMatch],
    ai_flags: list[AIFlag],
    checks: ChecksStatus,
    extracted_text: str | None = None,
) -> AnalyzeResponse:
    """Combine rule/domain matches with verified AI flags without double-counting."""
    flags: list[Flag] = []
    seen_categories: dict[str, int] = {}
    rule_points = 0

    for match in rule_matches:
        key = canonical_category(match.category)
        existing_points = seen_categories.get(key)
        if existing_points is not None:
            if match.points > existing_points:
                rule_points += match.points - existing_points
                seen_categories[key] = match.points
            continue
        seen_categories[key] = match.points
        rule_points += match.points
        flags.append(
            Flag(
                category=key,
                evidence=match.evidence,
                reason=match.reason,
                source=match.source,
            )
        )

    ai_points = 0
    ai_category_points: dict[str, int] = {}
    for ai_flag in ai_flags:
        key = canonical_category(ai_flag.category)
        if key in seen_categories:
            continue
        pts = AI_SEVERITY_POINTS.get(ai_flag.severity, 0)
        prev = ai_category_points.get(key)
        if prev is not None:
            if pts > prev:
                ai_points += pts - prev
                ai_category_points[key] = pts
            continue
        ai_category_points[key] = pts
        ai_points += pts
        flags.append(
            Flag(
                category=key,
                evidence=ai_flag.evidence,
                reason=ai_flag.reason,
                source="ai",
            )
        )

    capped_ai_points = min(AI_POINTS_CAP, ai_points)
    total_score = min(MAX_SCORE, rule_points + capped_ai_points)
    risk_level = risk_level_for_score(total_score)

    return AnalyzeResponse(
        risk_level=risk_level,
        score=total_score,
        summary=build_summary(risk_level, len(flags), checks),
        flags=flags,
        next_steps=build_next_steps(risk_level),
        checks=checks,
        extracted_text=extracted_text,
    )
