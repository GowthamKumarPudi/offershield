"""Sender email and link domain checks (lookalike detection + RDAP domain age)."""

from datetime import datetime, timezone
import re

import httpx
import tldextract

from app.rules import FREE_EMAIL_DOMAINS
from app.schemas import CheckStatus, RuleMatch

NEW_DOMAIN_DAYS = 90
RDAP_TIMEOUT_SECONDS = 4.0
MAX_RDAP_LOOKUPS = 3
RDAP_BASE_URL = "https://rdap.org/domain"

# Offline suffix extractor so we never depend on outbound PSL downloads.
_EXTRACTOR = tldextract.TLDExtract(suffix_list_urls=())

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
_URL_RE = re.compile(
    r"(?:https?://)?\b((?:[A-Za-z0-9-]+\.)+[A-Za-z]{2,})(?::\d+)?(?:/[^\s]*)?",
    re.IGNORECASE,
)

# Common messaging/social/shortlink domains we should not treat as employer domains.
_IGNORED_DOMAINS: frozenset[str] = FREE_EMAIL_DOMAINS | frozenset(
    {
        "t.me",
        "wa.me",
        "whatsapp.com",
        "telegram.org",
        "linkedin.com",
        "naukri.com",
        "indeed.com",
        "internshala.com",
        "cybercrime.gov.in",
        "forms.gle",
        "docs.google.com",
        "drive.google.com",
        "zoom.us",
        "meet.google.com",
        "bit.ly",
    }
)

# Known employer domains commonly impersonated in fresher job scams in India.
KNOWN_COMPANY_DOMAINS: dict[str, str] = {
    "tcs": "tcs.com",
    "infosys": "infosys.com",
    "wipro": "wipro.com",
    "hcltech": "hcltech.com",
    "techmahindra": "techmahindra.com",
    "accenture": "accenture.com",
    "cognizant": "cognizant.com",
    "capgemini": "capgemini.com",
    "deloitte": "deloitte.com",
    "ibm": "ibm.com",
    "microsoft": "microsoft.com",
    "google": "google.com",
    "amazon": "amazon.com",
    "flipkart": "flipkart.com",
    "zoho": "zoho.com",
    "paytm": "paytm.com",
    "razorpay": "razorpay.com",
    "swiggy": "swiggy.com",
    "zomato": "zomato.com",
    "hdfcbank": "hdfcbank.com",
    "icicibank": "icicibank.com",
    "axisbank": "axisbank.com",
    "mahindra": "mahindra.com",
    "myntra": "myntra.com",
    "meesho": "meesho.com",
    "phonepe": "phonepe.com",
    "sbi": "sbi.co.in",
    "ril": "ril.com",
}

_OFFICIAL_REGISTERED_DOMAINS: frozenset[str] = frozenset(
    KNOWN_COMPANY_DOMAINS.values()
) | frozenset({"amazon.in", "amazon.jobs", "careers.google.com", "microsoft.co.in"})


def _normalize_homoglyphs(label: str) -> str:
    """Replace common lookalike characters (0->o, 1->l, rn->m, vv->w)."""
    normalized = label.lower()
    normalized = normalized.replace("rn", "m").replace("vv", "w")
    normalized = normalized.replace("0", "o").replace("1", "l").replace("3", "e")
    return normalized


def _levenshtein(a: str, b: str) -> int:
    """Compute edit distance between two short strings."""
    if a == b:
        return 0
    if not a:
        return len(b)
    if not b:
        return len(a)

    prev = list(range(len(b) + 1))
    for i, char_a in enumerate(a, start=1):
        curr = [i]
        for j, char_b in enumerate(b, start=1):
            cost = 0 if char_a == char_b else 1
            curr.append(min(curr[j - 1] + 1, prev[j] + 1, prev[j - 1] + cost))
        prev = curr
    return prev[-1]


def _registered_domain(host: str) -> str | None:
    """Return the registrable domain (e.g. 'sub.example.co.in' -> 'example.co.in')."""
    ext = _EXTRACTOR(host.lower().strip("."))
    if not ext.domain or not ext.suffix:
        return None
    return f"{ext.domain}.{ext.suffix}"


def _looks_like_file_extension(candidate: str) -> bool:
    """Avoid mistaking filenames like 'offer.pdf' or 'app.apk' for web domains."""
    file_suffixes = {
        "apk",
        "pdf",
        "png",
        "jpg",
        "jpeg",
        "doc",
        "docx",
        "txt",
        "csv",
        "zip",
        "exe",
    }
    ext = candidate.rsplit(".", 1)[-1].lower()
    return ext in file_suffixes


def extract_domains(text: str) -> list[str]:
    """Extract unique registrable domains from sender emails and URLs in text."""
    seen: set[str] = set()
    ordered: list[str] = []

    def _add(host: str) -> None:
        if _looks_like_file_extension(host):
            return
        reg = _registered_domain(host)
        if not reg or reg in _IGNORED_DOMAINS or reg in seen:
            return
        seen.add(reg)
        ordered.append(reg)

    for match in _EMAIL_RE.finditer(text):
        _add(match.group(1))
    for match in _URL_RE.finditer(text):
        _add(match.group(1))

    return ordered


def find_lookalike_match(domain: str) -> str | None:
    """Return the official company domain if `domain` looks like an impersonation."""
    reg = _registered_domain(domain)
    if not reg or reg in _OFFICIAL_REGISTERED_DOMAINS:
        return None

    label = _EXTRACTOR(reg).domain.lower()
    normalized = _normalize_homoglyphs(label)
    tokens = [tok for tok in re.split(r"[-_]+", normalized) if tok]

    for brand, official_domain in KNOWN_COMPANY_DOMAINS.items():
        # Token match catches 'tcs-careers.com' without flagging 'statistics.com'.
        if brand in tokens and reg != official_domain:
            return official_domain

        # Substring match for longer distinctive brand names (e.g. 'infosyshiring.in').
        if len(brand) >= 5 and brand in normalized and reg != official_domain:
            return official_domain

        # Typosquatting check via edit distance after homoglyph folding.
        if len(brand) >= 5:
            dist = _levenshtein(normalized, brand)
            if 0 <= dist <= 2 and reg != official_domain:
                return official_domain
        elif len(brand) >= 3:
            if _levenshtein(normalized, brand) == 1 and reg != official_domain:
                return official_domain

    return None


def _parse_registration_date(payload: dict[str, object]) -> datetime | None:
    """Extract the registration timestamp from an RDAP JSON payload."""
    events = payload.get("events")
    if not isinstance(events, list):
        return None

    for event in events:
        if not isinstance(event, dict):
            continue
        if event.get("eventAction") != "registration":
            continue
        raw_date = event.get("eventDate")
        if not isinstance(raw_date, str):
            continue
        try:
            parsed = datetime.fromisoformat(raw_date.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=timezone.utc)
            return parsed.astimezone(timezone.utc)
        except ValueError:
            return None
    return None


def fetch_domain_age_days(domain: str) -> int | None:
    """Query RDAP for the domain's registration age in days, or None on failure."""
    url = f"{RDAP_BASE_URL}/{domain}"
    try:
        with httpx.Client(timeout=RDAP_TIMEOUT_SECONDS, follow_redirects=True) as client:
            response = client.get(url)
            if response.status_code != 200:
                return None
            payload = response.json()
            if not isinstance(payload, dict):
                return None
            created_at = _parse_registration_date(payload)
            if created_at is None:
                return None
            now = datetime.now(timezone.utc)
            return max(0, (now - created_at).days)
    except (httpx.HTTPError, ValueError):
        return None


def check_domains(text: str) -> tuple[list[RuleMatch], CheckStatus]:
    """Run lookalike and RDAP age checks on domains found in the message text."""
    domains = extract_domains(text)
    if not domains:
        return [], "unavailable"

    matches: list[RuleMatch] = []
    any_lookup_failed = False

    for domain in domains[:MAX_RDAP_LOOKUPS]:
        official = find_lookalike_match(domain)
        if official is not None:
            matches.append(
                RuleMatch(
                    category="lookalike_domain",
                    points=30,
                    evidence=domain,
                    reason=(
                        f"The domain '{domain}' resembles the official company domain "
                        f"'{official}' and may be impersonating it."
                    ),
                    source="domain",
                )
            )

        age_days = fetch_domain_age_days(domain)
        if age_days is None:
            any_lookup_failed = True
        elif age_days < NEW_DOMAIN_DAYS:
            matches.append(
                RuleMatch(
                    category="new_domain",
                    points=25,
                    evidence=domain,
                    reason=(
                        f"The domain '{domain}' was registered only {age_days} days ago. "
                        "Newly created domains are frequently used in short-lived job scams."
                    ),
                    source="domain",
                )
            )

    if any_lookup_failed:
        return matches, "could_not_check"
    return matches, "ok"
