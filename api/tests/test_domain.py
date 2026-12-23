"""Tests for domain extraction, lookalike detection, and RDAP age handling."""

from app import domain


def test_extracts_non_free_domains_and_skips_filenames() -> None:
    text = (
        "Email hr@tcs-careers.com or hr@gmail.com. "
        "Visit https://apply.infosys-jobs.in/form and open offer.pdf or app.apk."
    )
    found = domain.extract_domains(text)
    assert "tcs-careers.com" in found
    assert "infosys-jobs.in" in found
    assert "gmail.com" not in found
    assert "offer.pdf" not in found
    assert "app.apk" not in found


def test_lookalike_detection() -> None:
    assert domain.find_lookalike_match("tcs-careers.com") == "tcs.com"
    assert domain.find_lookalike_match("inf0sys.com") == "infosys.com"
    assert domain.find_lookalike_match("amazon-hiring.xyz") == "amazon.com"
    assert domain.find_lookalike_match("careers.tcs.com") is None
    assert domain.find_lookalike_match("infosys.com") is None
    assert domain.find_lookalike_match("statistics.com") is None


def test_check_domains_flags_new_domain(monkeypatch) -> None:
    monkeypatch.setattr(domain, "fetch_domain_age_days", lambda _d: 12)
    matches, status = domain.check_domains("Apply at https://tcs-careers.com/job")
    assert status == "ok"
    categories = {m.category for m in matches}
    assert "lookalike_domain" in categories
    assert "new_domain" in categories


def test_failed_rdap_adds_zero_points_and_reports_could_not_check(monkeypatch) -> None:
    monkeypatch.setattr(domain, "fetch_domain_age_days", lambda _d: None)
    matches, status = domain.check_domains("Apply at https://acme-company.in/careers")
    assert status == "could_not_check"
    assert matches == []
