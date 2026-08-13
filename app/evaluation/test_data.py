from typing import List, Dict, Any
from pydantic import BaseModel

class BenchmarkSample(BaseModel):
    text: str
    is_pii: bool
    expected_type: str  # e.g. PERSON, EMAIL, PHONE, NON_PII, etc.
    expected_entities: List[str]

GOLD_STANDARD_BENCHMARK_DATASET: List[BenchmarkSample] = [
    # --- TRUE PII SAMPLES ---
    BenchmarkSample(
        text="Contact Kushal Subbayya Hegde at ksh.ipo@nuvama.com for equity share queries.",
        is_pii=True,
        expected_type="PERSON_EMAIL",
        expected_entities=["Kushal Subbayya Hegde", "ksh.ipo@nuvama.com"]
    ),
    BenchmarkSample(
        text="The Whole-time Director is Rakhi Girija Shetty, residing at 42 Maple Avenue, Pune, Maharashtra 411001.",
        is_pii=True,
        expected_type="PERSON_ADDRESS",
        expected_entities=["Rakhi Girija Shetty", "42 Maple Avenue, Pune, Maharashtra 411001"]
    ),
    BenchmarkSample(
        text="Call our helpline at +91 9876543210 or 022-22881234 during office hours.",
        is_pii=True,
        expected_type="PHONE",
        expected_entities=["+91 9876543210", "022-22881234"]
    ),
    BenchmarkSample(
        text="The promoter's Permanent Account Number is ABCDE1234F.",
        is_pii=True,
        expected_type="PAN",
        expected_entities=["ABCDE1234F"]
    ),
    BenchmarkSample(
        text="Applicant SSN recorded as 123-45-6789 in the overseas compliance filing.",
        is_pii=True,
        expected_type="SSN",
        expected_entities=["123-45-6789"]
    ),
    BenchmarkSample(
        text="Test corporate card number: 4111 1111 1111 1111 with expiry 12/28.",
        is_pii=True,
        expected_type="CREDIT_CARD",
        expected_entities=["4111 1111 1111 1111"]
    ),
    BenchmarkSample(
        text="Internal gateway router IP: 203.0.113.10 and server at 198.51.100.25.",
        is_pii=True,
        expected_type="IP_ADDRESS",
        expected_entities=["203.0.113.10", "198.51.100.25"]
    ),
    BenchmarkSample(
        text="Key managerial person DOB: 14 August 1982 according to the statutory register.",
        is_pii=True,
        expected_type="DOB",
        expected_entities=["14 August 1982"]
    ),
    BenchmarkSample(
        text="Remit payment using UPI ID registrar.ipo@okhdfcbank before 5:00 PM.",
        is_pii=True,
        expected_type="UPI_ID",
        expected_entities=["registrar.ipo@okhdfcbank"]
    ),
    BenchmarkSample(
        text="Company Secretary Sarthak Malvadkar confirmed the filing with Summit Capital Advisors Ltd.",
        is_pii=True,
        expected_type="PERSON_COMPANY",
        expected_entities=["Sarthak Malvadkar", "Summit Capital Advisors Ltd."]
    ),

    # --- NON-PII LOOKALIKE SAMPLES ---
    BenchmarkSample(
        text="The total issue size is ₹7,100 million comprising 5,000,000 equity shares.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Financial statements as of March 31, 2025 were audited in accordance with Ind AS.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Please refer to Page 123 of this Draft Red Herring Prospectus.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Application tracking ticket: Ticket TCK-2026-99 processed successfully.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Purchase order Order 12345 was finalized during Q3 FY2025.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Filed with the Securities and Exchange Board of India (SEBI) and BSE Limited.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="Revenue from operations grew by 24.5% year-over-year.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    ),
    BenchmarkSample(
        text="The EBITDA margin expanded by 180 bps to 32.4% in FY24.",
        is_pii=False,
        expected_type="NON_PII",
        expected_entities=[]
    )
]
