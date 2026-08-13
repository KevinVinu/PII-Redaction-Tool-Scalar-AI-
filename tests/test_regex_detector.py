import pytest
from app.detectors.regex_detector import DeterministicPIIDetector, luhn_checksum_is_valid

@pytest.fixture
def detector():
    return DeterministicPIIDetector()

def test_luhn_algorithm():
    # Standard valid test numbers
    assert luhn_checksum_is_valid("4111111111111111") is True
    assert luhn_checksum_is_valid("4111 1111 1111 1111") is True
    # Invalid card numbers
    assert luhn_checksum_is_valid("4111111111111112") is False
    assert luhn_checksum_is_valid("1234567890123456") is False

def test_email_detection(detector):
    text = "Please reach out to support@nuvama.com or ksh.ipo@example.org for filings."
    entities = detector.detect(text)
    email_entities = [e for e in entities if e.pii_type == "EMAIL"]
    assert len(email_entities) == 2
    assert any("support@nuvama.com" in e.text for e in email_entities)
    assert any("ksh.ipo@example.org" in e.text for e in email_entities)

def test_indian_pan_detection(detector):
    text = "The PAN provided is ABCDE1234F for statutory verification."
    entities = detector.detect(text)
    pan_entities = [e for e in entities if e.pii_type == "PAN"]
    assert len(pan_entities) == 1
    assert pan_entities[0].text == "ABCDE1234F"

def test_ssn_detection(detector):
    text = "Tax identification SSN: 123-45-6789 registered."
    entities = detector.detect(text)
    ssn_entities = [e for e in entities if e.pii_type == "SSN"]
    assert len(ssn_entities) == 1
    assert ssn_entities[0].text == "123-45-6789"

def test_credit_card_detection(detector):
    text = "Paid via card: 4111 1111 1111 1111 (valid test card)."
    entities = detector.detect(text)
    cc_entities = [e for e in entities if e.pii_type == "CREDIT_CARD"]
    assert len(cc_entities) == 1
    assert "4111 1111 1111 1111" in cc_entities[0].text

def test_ip_address_detection(detector):
    text = "Access log from 203.0.113.195 on port 443."
    entities = detector.detect(text)
    ip_entities = [e for e in entities if e.pii_type == "IP_ADDRESS"]
    assert len(ip_entities) == 1
    assert ip_entities[0].text == "203.0.113.195"

def test_dob_detection(detector):
    text = "Promoter DOB: 12 March 1985 in the passport."
    entities = detector.detect(text)
    dob_entities = [e for e in entities if e.pii_type == "DOB"]
    assert len(dob_entities) == 1
    assert "12 March 1985" in dob_entities[0].text

def test_non_pii_lookalikes_not_flagged(detector):
    text = "The issue price is ₹7,100 million for 5,000,000 equity shares as of March 31, 2025 on Page 123."
    entities = detector.detect(text)
    # Should not produce false positives on financial quantities or standard dates without DOB prefix
    assert len(entities) == 0
