"""Deterministic rule engine for detecting common job scam warning signs."""

import re
from collections.abc import Callable

from app.schemas import RuleMatch

FREE_EMAIL_DOMAINS: frozenset[str] = frozenset(
    {
        "gmail.com",
        "yahoo.com",
        "yahoo.in",
        "yahoo.co.in",
        "ymail.com",
        "outlook.com",
        "hotmail.com",
        "live.com",
        "rediffmail.com",
        "icloud.com",
        "proton.me",
        "protonmail.com",
        "aol.com",
    }
)

_NEGATION_BEFORE_RE = re.compile(
    r"(?:\b(?:no|not|never|without|zero|neither|nor|avoid|beware\s+of|free\s+of|"
    r"don'?t|do\s+not|does\s+not|doesn'?t|won'?t|will\s+not|can'?t|cannot|"
    r"we\s+never|doesn'?t\s+require|does\s+not\s+require|no\s+longer|"
    r"report\s+anyone\s+(?:who\s+)?ask(?:s|ing)\s+for|scammers?\s+(?:often\s+)?ask\s+for)"
    r"\b[^.!?\n]{0,40})$",
    re.IGNORECASE,
)

_NEGATION_AFTER_RE = re.compile(
    r"^(?:\s+(?:is|are|will\s+be|should\s+be)?\s*(?:not\s+required|not\s+needed|"
    r"not\s+charged|not\s+applicable|strictly\s+prohibited|never\s+asked|never\s+required|"
    r"optional\s+and\s+free|is\s+waived|waived|free\s+of\s+cost|₹?\s*0|zero)\b)",
    re.IGNORECASE,
)

_SENTENCE_BOUNDARY_CHARS = ".!?\n;"

_FEE_PATTERNS: tuple[str, ...] = (
    r"(?:registration|security|training|processing|onboarding|verification|"
    r"documentation|background\s+check|laptop|uniform|starter\s+kit|kit|"
    r"joining|interview|refundable|enrollment|enrolment|application|seat\s+booking)"
    r"\s+(?:fee|fees|deposit|charges?|amount|payment)\b",
    r"(?<!fixed\s)(?<!base\s)(?<!monthly\s)(?<!annual\s)(?<!gross\s)(?<!net\s)(?<!total\s)"
    r"\b(?:pay|transfer|send|deposit)\s+(?:a\s+)?(?:refundable\s+|small\s+|token\s+|one[- ]time\s+)?"
    r"(?:(?:fee|fees|deposit|amount|charges?)\b|(?:rs\.?|inr|₹)\s*\d[\d,]*|\d{3,})",
    r"\b(?:fee|deposit)\s+(?:of\s+)?(?:rs\.?|inr|₹)\s*\d+",
    r"\b(?:upi|gpay|google\s+pay|phonepe|paytm|neft|imps)\b[^.!?\n]{0,40}\b(?:pay|send|transfer|deposit|fee|rs\.?|inr|₹|\d{3,})\b",
    r"\b(?:pay|send|transfer)\b[^.!?\n]{0,35}\b(?:upi|gpay|google\s+pay|phonepe|paytm|qr\s+code|bank\s+account)\b",
    r"\b(?:refundable\s+deposit|security\s+deposit|caution\s+deposit|processing\s+charge)\b",
    r"\b(?:buy|purchase)\s+(?:a\s+)?(?:starter\s+kit|software\s+license|company\s+laptop|id\s+card)\b",
)

_CREDENTIAL_PATTERNS: tuple[str, ...] = (
    r"\b(?:share|send|provide|enter|tell\s+us|forward|confirm|verify|submit|reply\s+with)\b"
    r"[^.!?\n]{0,35}\b(?:otp|one[- ]time\s+password|atm\s+pin|upi\s+pin|pin\s+number|"
    r"cvv|card\s+number|debit\s+card|credit\s+card|card\s+details|"
    r"password|net\s*banking|banking\s+password|mpin)\b",
    r"\b(?:otp|cvv|upi\s+pin|atm\s+pin|card\s+details|net\s*banking\s+password|"
    r"banking\s+credentials)\b[^.!?\n]{0,30}\b(?:to\s+verify|to\s+complete|for\s+salary|"
    r"for\s+verification|is\s+required|immediately|now)\b",
    r"\b(?:share|send)\s+(?:your\s+)?pin\b",
)

_REMOTE_ACCESS_PATTERNS: tuple[str, ...] = (
    r"\b(?:install|download|open|share\s+code\s+from|sideload)\b"
    r"[^.!?\n]{0,35}\b(?:anydesk|teamviewer|rustdesk|quicksupport|screenconnect|"
    r"ammyy|supremo|ultraviewer|remote\s+access\s+app)\b",
    r"\b(?:anydesk|teamviewer|rustdesk|quicksupport|ammyy|ultraviewer)\b"
    r"[^.!?\n]{0,30}\b(?:id|code|app|link|download|install)\b",
    r"\b(?:install|download|open)\b[^.!?\n]{0,40}\.apk\b",
    r"\b(?:install|download|sideload)\b[^.!?\n]{0,35}\b(?:apk\s+file|unknown\s+app|hr\s+app\.apk)\b",
    r"\b[\w-]+\.apk\b",
)

_NO_INTERVIEW_PATTERNS: tuple[str, ...] = (
    r"\b(?:no|without\s+(?:any\s+)?)\s*interview(?:s|\s+required|\s+needed|\s+round)?\b",
    r"\bdirect\s+(?:joining|selection|hiring|offer)\b",
    r"\binstant\s+(?:selection|joining|offer\s+letter)\b",
    r"\b(?:selected|won\s+(?:the\s+)?(?:campus\s+)?selection(?:\s+round)?)\s+without\s+(?:an?\s+|any\s+)?(?:interview|test|assessment)\b",
    r"\bguaranteed\s+(?:job|placement|selection)\s+(?:without|with\s+no)\b",
    r"\bskip\s+the\s+interview\b",
)

_UNREALISTIC_PAY_PATTERNS: tuple[str, ...] = (
    r"\bearn\s+(?:up\s*to\s+)?(?:rs\.?|inr|₹)\s*(?:[2-9],?\d{3}|\d{2,},?\d{3})\s*(?:/|-|\s+per\s+|\s+a\s+|\s+every\s+|\s+)(?:day|daily)\b",
    r"\b(?:rs\.?|inr|₹)\s*(?:[2-9],?\d{3}|\d{2,},?\d{3})\s*(?:/|-|\s+per\s+|\s+a\s+|\s+)(?:day|daily)\b"
    r"[^.!?\n]{0,50}\b(?:simple\s+task|typing|copy\s*paste|data\s+entry|like\s+videos|youtube|review|rating|hours?\s+a\s+day|part[- ]time|work\s+from\s+home|wfh|payout|guaranteed)\b",
    r"\b(?:simple\s+tasks?|liking\s+videos|youtube\s+likes?|google\s+maps?\s+reviews?|copy[- ]?paste|captcha\s+typing|form\s+filling)\b"
    r"[^.!?\n]{0,60}\b(?:earn|income|salary|payout|rs\.?|inr|₹)\b",
    r"\bwork\s+(?:just\s+)?[1-3]\s*(?:-\s*[2-4]\s*)?hours?\s+(?:a\s+day|daily|per\s+day)\b"
    r"[^.!?\n]{0,50}\b(?:earn|salary|payout|rs\.?|inr|₹)\b",
    r"\b(?:daily|weekly)\s+(?:income|payout|earning)s?\s+(?:of\s+)?(?:rs\.?|inr|₹)\s*(?:[2-9],?\d{3}|\d{2,},?\d{3})\b",
    r"\bguaranteed\s+(?:daily\s+)?income\b",
)

_MESSAGING_ONLY_PATTERNS: tuple[str, ...] = (
    r"\b(?:contact|reach|message|msg|ping|reply|apply|connect|chat|confirm)\s+(?:us\s+|me\s+|hr\s+)?"
    r"(?:only\s+)?(?:on|via|through|at)\s+(?:whatsapp|telegram)\b",
    r"\b(?:whatsapp|telegram)\s+only\b",
    r"\b(?:join|message)\s+(?:our|the|this)?\s*(?:official\s+)?telegram\s*(?:group|channel|hr|manager|bot)?\b",
    r"\b(?:t\.me|wa\.me)/\S+",
    r"\bonly\s+(?:available\s+)?(?:on|via|through)\s+(?:whatsapp|telegram)\b",
)

_URGENCY_PATTERNS: tuple[str, ...] = (
    r"\b(?:apply|respond|reply|confirm|pay|join|register|send)\s+(?:within|in)\s+"
    r"(?:the\s+next\s+)?(?:[1-9]\d?\s*(?:min(?:ute)?s?|hrs?|hours?)|today|24\s*hours?)\b",
    r"\b(?:offer|link|slot|seat|position)\s+(?:will\s+)?(?:expire|expires|expiring|be\s+cancelled|close|closes)\s+"
    r"(?:today|tonight|soon|immediately|within|in\s+\d+)\b",
    r"\b(?:limited|only\s+[1-5])\s+(?:slots?|seats?|openings?|vacancies?)\s*(?:left|remaining|available)?\b",
    r"\b(?:act|respond|reply|confirm|join)\s+(?:immediately|now|urgently|asap)\b",
    r"\b(?:urgent(?:ly)?\s+(?:required|hiring|action|response)|last\s+chance|final\s+warning|don'?t\s+(?:wait|delay))\b",
    r"\bimmediate\s+response\s+required\b",
)

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

RuleFunc = Callable[[str], RuleMatch | None]


def _clause_window_before(text: str, start: int, max_chars: int = 48) -> str:
    """Return text immediately before `start` within the same sentence or clause."""
    window_start = max(0, start - max_chars)
    prefix = text[window_start:start]
    for sep in _SENTENCE_BOUNDARY_CHARS:
        idx = prefix.rfind(sep)
        if idx != -1:
            prefix = prefix[idx + 1 :]
    return prefix


def _clause_window_after(text: str, end: int, max_chars: int = 48) -> str:
    """Return text immediately after `end` within the same sentence or clause."""
    window_end = min(len(text), end + max_chars)
    suffix = text[end:window_end]
    for sep in _SENTENCE_BOUNDARY_CHARS:
        idx = suffix.find(sep)
        if idx != -1:
            suffix = suffix[:idx]
    return suffix


def _is_negated(text: str, start: int, end: int) -> bool:
    """Return True when a match appears inside a negation or safety disclaimer."""
    before = _clause_window_before(text, start)
    if _NEGATION_BEFORE_RE.search(before):
        return True
    after = _clause_window_after(text, end)
    if _NEGATION_AFTER_RE.search(after):
        return True
    return False


def _find_match(
    text: str,
    patterns: tuple[str, ...],
    *,
    check_negation: bool = True,
) -> re.Match[str] | None:
    """Find the first matching phrase, skipping negated matches if enabled."""
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.IGNORECASE):
            if check_negation and _is_negated(text, match.start(), match.end()):
                continue
            return match
    return None


def _exact_evidence(match: re.Match[str]) -> str:
    """Return the exact matched substring trimmed of outer whitespace."""
    return match.group(0).strip()


def check_fee_or_deposit(text: str) -> RuleMatch | None:
    """Flag requests for upfront fees, deposits, or payments."""
    match = _find_match(text, _FEE_PATTERNS, check_negation=True)
    if match is None:
        return None
    return RuleMatch(
        category="payment",
        points=60,
        evidence=_exact_evidence(match),
        reason="Legitimate employers do not charge fees, deposits, or equipment payments to apply or join.",
    )


def check_credentials_request(text: str) -> RuleMatch | None:
    """Flag requests for OTPs, PINs, passwords, or card details."""
    match = _find_match(text, _CREDENTIAL_PATTERNS, check_negation=True)
    if match is None:
        return None
    return RuleMatch(
        category="credentials",
        points=60,
        evidence=_exact_evidence(match),
        reason="Asking for OTPs, PINs, passwords, or card details is a strong sign of financial fraud.",
    )


def check_remote_access_or_apk(text: str) -> RuleMatch | None:
    """Flag requests to install remote access apps or unknown APK files."""
    match = _find_match(text, _REMOTE_ACCESS_PATTERNS, check_negation=True)
    if match is None:
        return None
    return RuleMatch(
        category="remote_access",
        points=60,
        evidence=_exact_evidence(match),
        reason="Remote access apps and APK files outside official app stores can let scammers take over your device.",
    )


def check_free_email(text: str) -> RuleMatch | None:
    """Flag recruiter email addresses hosted on free personal email providers."""
    for match in _EMAIL_RE.finditer(text):
        domain = match.group(1).lower()
        if domain not in FREE_EMAIL_DOMAINS:
            continue
        if _is_negated(text, match.start(), match.end()):
            continue
        return RuleMatch(
            category="free_email",
            points=25,
            evidence=_exact_evidence(match),
            reason=f"Uses a free email provider ({domain}) instead of an official company domain.",
        )
    return None


def check_no_interview(text: str) -> RuleMatch | None:
    """Flag job offers granted without an interview or assessment."""
    match = _find_match(text, _NO_INTERVIEW_PATTERNS, check_negation=False)
    if match is None:
        return None
    # Guard against disclaimers like "beware of direct selection offers".
    before = _clause_window_before(text, match.start(), max_chars=30)
    if re.search(r"\b(?:beware|warning|scam|avoid|never\s+offer)\b", before, re.IGNORECASE):
        return None
    return RuleMatch(
        category="no_interview",
        points=20,
        evidence=_exact_evidence(match),
        reason="Offers claiming direct selection with no interview are commonly used in recruitment scams.",
    )


def check_unrealistic_pay(text: str) -> RuleMatch | None:
    """Flag high daily/weekly pay promises for very simple or brief tasks."""
    match = _find_match(text, _UNREALISTIC_PAY_PATTERNS, check_negation=True)
    if match is None:
        return None
    return RuleMatch(
        category="unrealistic_pay",
        points=20,
        evidence=_exact_evidence(match),
        reason="Promising unusually high pay for simple or short daily tasks is a common task-scam pattern.",
    )


def check_messaging_only(text: str) -> RuleMatch | None:
    """Flag offers restricting communication to Telegram or WhatsApp."""
    match = _find_match(text, _MESSAGING_ONLY_PATTERNS, check_negation=True)
    if match is None:
        return None
    return RuleMatch(
        category="messaging_only",
        points=15,
        evidence=_exact_evidence(match),
        reason="Scammers often keep hiring strictly on WhatsApp or Telegram to avoid traceable official channels.",
    )


def check_urgency(text: str) -> RuleMatch | None:
    """Flag pressure tactics urging immediate action or tight deadlines."""
    match = _find_match(text, _URGENCY_PATTERNS, check_negation=False)
    if match is None:
        return None
    return RuleMatch(
        category="urgency",
        points=10,
        evidence=_exact_evidence(match),
        reason="Creating pressure to respond quickly tries to stop you from verifying the offer first.",
    )


ALL_TEXT_RULES: tuple[RuleFunc, ...] = (
    check_fee_or_deposit,
    check_credentials_request,
    check_remote_access_or_apk,
    check_free_email,
    check_no_interview,
    check_unrealistic_pay,
    check_messaging_only,
    check_urgency,
)


def run_rules(text: str) -> list[RuleMatch]:
    """Run all deterministic text rules in memory and return matched signals."""
    matches: list[RuleMatch] = []
    for rule in ALL_TEXT_RULES:
        match = rule(text)
        if match is not None:
            matches.append(match)
    return matches
