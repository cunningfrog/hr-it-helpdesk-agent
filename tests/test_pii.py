from app.guardrails.pii import redact


def test_redacts_personal_email_and_phone():
    r = redact("Mail me at rahul.v1994@gmail.com or call 9876543210")
    assert "rahul.v1994@gmail.com" not in r.text and "9876543210" not in r.text
    assert set(r.found) == {"EMAIL", "PHONE"}


def test_keeps_company_email():
    r = redact("Write to itsupport@northwindlabs.example")
    assert r.text == "Write to itsupport@northwindlabs.example" and not r.has_pii


def test_indian_identifiers():
    r = redact("PAN ABCDE1234F, Aadhaar 2345 6789 0123, phone +91 98450 11223")
    assert r.found == ["AADHAAR", "PAN", "PHONE"]
    assert "ABCDE1234F" not in r.text and "6789" not in r.text


def test_credit_card_requires_luhn():
    assert redact("card 4111 1111 1111 1111").found == ["CREDIT_CARD"]
    assert redact("order 1234 5678 9012 3456").found != ["CREDIT_CARD"]


def test_password_and_bank_account_values_hidden():
    r = redact("my password is hunter22, acct no 50100234567891")
    assert "hunter22" not in r.text and "50100234567891" not in r.text
    assert "password is [REDACTED_PASSWORD]" in r.text


def test_no_false_positives_on_normal_text():
    text = "How many leave days does E102 have left in 2026? Ticket TCK-00012, extension 4357."
    assert redact(text).text == text
