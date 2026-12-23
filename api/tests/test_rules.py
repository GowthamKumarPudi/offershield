"""Positive and negation unit tests for every deterministic text rule."""

from app.rules import (
    check_credentials_request,
    check_fee_or_deposit,
    check_free_email,
    check_messaging_only,
    check_no_interview,
    check_remote_access_or_apk,
    check_unrealistic_pay,
    check_urgency,
    run_rules,
)


def test_fee_positive_cases() -> None:
    samples = [
        "Please pay a registration fee of Rs. 999 to confirm your slot.",
        "A refundable security deposit of ₹2,500 is needed for your laptop.",
        "Transfer INR 1500 via UPI to complete onboarding.",
        "Candidates must buy a starter kit before training begins.",
    ]
    for sample in samples:
        match = check_fee_or_deposit(sample)
        assert match is not None, f"Expected fee match for: {sample}"
        assert match.category == "payment"
        assert match.points == 60
        assert match.evidence in sample


def test_fee_negation_cases() -> None:
    safe_samples = [
        "No registration fee required at any stage of hiring.",
        "We never ask for any security deposit or training fee.",
        "This internship is completely free. Registration fee is not required.",
        "Do not pay any fee to anyone claiming to represent our company.",
        "There is zero processing charge for applicants.",
        "Without any deposit, you can join our campus drive.",
        "Our reviewers will send feedback by the end of the week.",
        "Offer details: fixed pay Rs. 7,00,000 per year, location Chennai.",
    ]
    for sample in safe_samples:
        assert check_fee_or_deposit(sample) is None, f"False positive for: {sample}"


def test_credentials_positive_and_negation() -> None:
    positive = "To complete payroll setup, please share your OTP and debit card details immediately."
    match = check_credentials_request(positive)
    assert match is not None
    assert match.category == "credentials"
    assert match.points == 60
    assert match.evidence in positive

    negated = "Security notice: our HR team will never ask you to share your OTP or password."
    assert check_credentials_request(negated) is None


def test_remote_access_positive_and_negation() -> None:
    positive = "Install AnyDesk and send us your ID so we can set up your account."
    match = check_remote_access_or_apk(positive)
    assert match is not None
    assert match.category == "remote_access"
    assert match.points == 60
    assert match.evidence in positive

    apk_sample = "Please download hr-verify.apk from the link below to attend the test."
    assert check_remote_access_or_apk(apk_sample) is not None

    negated = "Never install AnyDesk or download unknown APK files for a job interview."
    assert check_remote_access_or_apk(negated) is None


def test_free_email_positive_and_corporate() -> None:
    positive = "Send your documents to tcs.careers.hr@gmail.com today."
    match = check_free_email(positive)
    assert match is not None
    assert match.category == "free_email"
    assert match.points == 25
    assert match.evidence == "tcs.careers.hr@gmail.com"

    corporate = "Write to careers@infosys.com with your resume."
    assert check_free_email(corporate) is None

    negated = "Beware of fake recruiters using hr.example@gmail.com."
    assert check_free_email(negated) is None


def test_no_interview_positive_and_genuine() -> None:
    positive = "Congratulations! Direct selection with no interview required."
    match = check_no_interview(positive)
    assert match is not None
    assert match.category == "no_interview"
    assert match.points == 20
    assert match.evidence in positive

    genuine = "The selection process includes two technical interviews and an HR round."
    assert check_no_interview(genuine) is None

    warning = "Beware of direct selection offers posted online."
    assert check_no_interview(warning) is None


def test_unrealistic_pay_positive_and_genuine() -> None:
    positive = "Part-time WFH: earn Rs. 5,000 per day by liking YouTube videos."
    match = check_unrealistic_pay(positive)
    assert match is not None
    assert match.category == "unrealistic_pay"
    assert match.points == 20
    assert match.evidence in positive

    genuine = "Annual CTC is Rs. 6,00,000 for the Junior Software Engineer role."
    assert check_unrealistic_pay(genuine) is None


def test_messaging_only_positive_and_negation() -> None:
    positive = "For joining details, contact HR only on Telegram or join t.me/fastjobshiring."
    match = check_messaging_only(positive)
    assert match is not None
    assert match.category == "messaging_only"
    assert match.points == 15
    assert match.evidence in positive

    negated = "We do not contact candidates via WhatsApp or Telegram."
    assert check_messaging_only(negated) is None


def test_urgency_positive_and_genuine() -> None:
    positive = "Only 2 slots left! Respond within 2 hours or your offer will expire today."
    match = check_urgency(positive)
    assert match is not None
    assert match.category == "urgency"
    assert match.points == 10
    assert match.evidence in positive

    genuine = "Please review the offer letter and let us know your decision by next Friday."
    assert check_urgency(genuine) is None


def test_run_rules_multiple_signals() -> None:
    scam = (
        "Urgent hiring! Direct selection with no interview. "
        "Earn Rs. 4,000 per day doing simple tasks. "
        "Contact us on Telegram and pay a registration fee of Rs. 499. "
        "Email: hiring.fast@gmail.com"
    )
    categories = {m.category for m in run_rules(scam)}
    assert {
        "payment",
        "free_email",
        "no_interview",
        "unrealistic_pay",
        "messaging_only",
        "urgency",
    }.issubset(categories)


def test_clean_offer_triggers_no_rules() -> None:
    clean = (
        "Dear Candidate, Thank you for completing two technical interviews and the HR round. "
        "We are pleased to invite you to discuss the Graduate Engineer role. "
        "No registration fee is required at any stage. Please reply to careers@acme-tech.in "
        "within five business days."
    )
    assert run_rules(clean) == []
