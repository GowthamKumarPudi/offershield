"""Tests for scoring bands, deduplication, AI cap, and safety wording."""

from app.schemas import AIFlag, ChecksStatus, RuleMatch
from app.scoring import score_findings

_OK_CHECKS = ChecksStatus(ai="ok", domain="ok")
_NO_AI_CHECKS = ChecksStatus(ai="unavailable", domain="unavailable")


def test_low_risk_wording_never_claims_genuine() -> None:
    result = score_findings(rule_matches=[], ai_flags=[], checks=_OK_CHECKS)
    assert result.score == 0
    assert result.risk_level == "low"
    assert "No major warning signs found." in result.summary
    assert "does not prove the offer is real" in result.summary
    assert "official website" in result.summary
    lower = result.summary.lower()
    for banned in ("genuine", "verified", "100% safe"):
        assert banned not in lower


def test_deduplicates_rule_and_ai_for_same_issue() -> None:
    rules = [
        RuleMatch(
            category="payment",
            points=60,
            evidence="registration fee of Rs. 999",
            reason="Asks for upfront fee.",
        )
    ]
    ai_flags = [
        AIFlag(
            category="registration_fee",
            evidence="registration fee of Rs. 999",
            reason="AI also flagged the fee.",
            severity="high",
        )
    ]
    result = score_findings(rule_matches=rules, ai_flags=ai_flags, checks=_OK_CHECKS)
    assert result.score == 60
    assert result.risk_level == "high"
    assert len(result.flags) == 1
    assert result.flags[0].source == "rule"


def test_ai_points_capped_at_40_and_never_lower_score() -> None:
    ai_flags = [
        AIFlag(category="tone", evidence="a", reason="r", severity="high"),
        AIFlag(category="grammar", evidence="b", reason="r", severity="high"),
        AIFlag(category="vague_role", evidence="c", reason="r", severity="high"),
    ]
    result = score_findings(rule_matches=[], ai_flags=ai_flags, checks=_OK_CHECKS)
    assert result.score == 40
    assert result.risk_level == "medium"


def test_total_score_capped_at_100() -> None:
    rules = [
        RuleMatch(category="payment", points=60, evidence="fee", reason="fee"),
        RuleMatch(category="credentials", points=60, evidence="otp", reason="otp"),
    ]
    result = score_findings(rule_matches=rules, ai_flags=[], checks=_OK_CHECKS)
    assert result.score == 100
    assert result.risk_level == "high"


def test_high_risk_next_steps_include_helpline() -> None:
    rules = [RuleMatch(category="payment", points=60, evidence="fee", reason="fee")]
    result = score_findings(rule_matches=rules, ai_flags=[], checks=_NO_AI_CHECKS)
    joined = " ".join(result.next_steps)
    assert "1930" in joined
    assert "cybercrime.gov.in" in joined
    assert "AI check did not run" in result.summary
