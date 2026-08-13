import pytest
from app.generators.synthetic_identity import SyntheticIdentityGenerator

@pytest.fixture
def generator():
    return SyntheticIdentityGenerator()

def test_person_synthetic_generation(generator):
    name1 = generator.generate("PERSON", canonical_value="Kushal Subbayya Hegde")
    name2 = generator.generate("PERSON", canonical_value="Mr. Hegde")
    assert isinstance(name1, str) and len(name1) > 3
    assert "Mr." in name2

def test_email_synthetic_rfc_domain(generator):
    email = generator.generate("EMAIL", canonical_value="test.user@company.com")
    assert any(dom in email for dom in ["example.com", "example.org", "example.net"])

def test_ip_synthetic_rfc_range(generator):
    ip = generator.generate("IP_ADDRESS", canonical_value="10.0.0.1")
    assert any(ip.startswith(prefix) for prefix in ["192.0.2.", "198.51.100.", "203.0.113."])

def test_ssn_synthetic_format(generator):
    ssn = generator.generate("SSN", canonical_value="123-45-6789")
    assert ssn.startswith("000-")

def test_pan_synthetic_format(generator):
    pan = generator.generate("PAN", canonical_value="ABCDE1234F")
    assert len(pan) == 10
    assert pan.startswith("ABCDE")
