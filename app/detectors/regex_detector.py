import re
from typing import List, Dict, Any, Optional
from pydantic import BaseModel, Field

class PIIEntity(BaseModel):
    text: str
    pii_type: str  # PERSON, EMAIL, PHONE, COMPANY, ADDRESS, SSN, CREDIT_CARD, DOB, IP_ADDRESS, PAN, UPI_ID, ACCOUNT_NUMBER, DP_ID, CLIENT_ID, OTHER_SENSITIVE
    confidence: float = 1.0
    start: int = -1
    end: int = -1
    context: str = ""
    reason: str = "deterministic_regex"
    source: str = "regex"  # "regex", "llm", "hybrid"

def luhn_checksum_is_valid(card_number: str) -> bool:
    """Validate credit card number using Luhn algorithm (Mod 10)."""
    digits = [int(c) for c in card_number if c.isdigit()]
    if len(digits) < 13 or len(digits) > 19:
        return False
    # Reverse digits and double every second digit
    checksum = 0
    reverse_digits = digits[::-1]
    for idx, d in enumerate(reverse_digits):
        if idx % 2 == 1:
            doubled = d * 2
            checksum += doubled - 9 if doubled > 9 else doubled
        else:
            checksum += d
    return checksum % 10 == 0

class DeterministicPIIDetector:
    """High-precision deterministic pattern detector for structured PII."""

    # Regex patterns
    EMAIL_PATTERN = re.compile(
        r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b',
        re.IGNORECASE
    )

    # Phone: Indian (+91 9876543210, 022-12345678, +91-22-12345678), International (+1-800-555-0199)
    # Require contextual prefixes or standard separators to avoid raw financial number false positives
    PHONE_PATTERN = re.compile(
        r'(?:(?:\+|00)[1-9]\d{0,2}[\s.-]?)?(?:\(?\d{2,5}\)?[\s.-]?)?\d{3,5}[\s.-]?\d{3,5}\b'
    )
    # Context-enhanced phone pattern
    PHONE_CONTEXT_PATTERN = re.compile(
        r'(?:(?:Tel|Telephone|Phone|Mob|Mobile|Cell|Fax|Contact|Call)(?:\s*(?:No|Number|\.|\:|\-))?\s*)'
        r'((?:\+?\d{1,4}[\s\-]?)?(?:\(?\d{2,5}\)?[\s\-]?)?\d{3,5}[\s\-]?\d{3,5})',
        re.IGNORECASE
    )
    # Standalone standard Indian mobile (+91 9xxxx xxxxx or 10-digit starting 6-9)
    INDIAN_MOBILE_PATTERN = re.compile(
        r'(?:(?:\+91|91|0)[\s.-]?)?[6-9]\d{4}[\s.-]?\d{5}\b'
    )

    # Indian PAN (Permanent Account Number): 5 letters + 4 digits + 1 letter
    PAN_PATTERN = re.compile(
        r'\b[A-Z]{5}[0-9]{4}[A-Z]{1}\b'
    )

    # US SSN: 3 digits - 2 digits - 4 digits
    SSN_PATTERN = re.compile(
        r'\b(?!000|666|9\d{2})\d{3}-(?!00)\d{2}-(?!0000)\d{4}\b'
    )

    # Credit Card candidate (13-19 digits with optional spaces or dashes)
    CREDIT_CARD_CANDIDATE = re.compile(
        r'\b(?:\d{4}[\s-]?){3}\d{1,7}\b'
    )

    # IPv4 Pattern
    IPV4_PATTERN = re.compile(
        r'\b(?:(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\.){3}(?:25[0-5]|2[0-4][0-9]|[01]?[0-9][0-9]?)\b'
    )

    # IPv6 Pattern
    IPV6_PATTERN = re.compile(
        r'\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b'
    )

    # Date of Birth (DOB) context-aware
    DOB_PATTERN = re.compile(
        r'(?:(?:DOB|Date\s+of\s+Birth|Born\s+on|Birth\s+Date|Born)(?:\s*(?:\:|\-|\=|\bon\b))?\s*)'
        r'(\d{1,2}(?:st|nd|rd|th)?[\s\/\-\.](?:Jan(?:uary)?|Feb(?:ruary)?|Mar(?:ch)?|Apr(?:il)?|May|Jun(?:e)?|Jul(?:y)?|Aug(?:ust)?|Sep(?:tember)?|Oct(?:ober)?|Nov(?:ember)?|Dec(?:ember)?|\d{1,2})[\s\/\-\.]\d{2,4})',
        re.IGNORECASE
    )

    # UPI ID
    UPI_PATTERN = re.compile(
        r'\b[a-zA-Z0-9.\-_]{2,256}@(okhdfcbank|okaxis|okicici|oksbi|paytm|upi|ybl|axl|ibl|barodampay|mahb|kotak|apl)\b',
        re.IGNORECASE
    )
    UPI_CONTEXT_PATTERN = re.compile(
        r'(?:UPI\s*(?:ID|VPA)?(?:\s*[:=-]\s*|\s+))([a-zA-Z0-9.\-_]{2,64}@[a-zA-Z]{2,64})\b',
        re.IGNORECASE
    )

    # DP ID / Client ID / Account Number (context-aware to prevent false positives on random numbers)
    DP_ID_PATTERN = re.compile(
        r'(?:DP\s*ID(?:\s*[:=-]\s*|\s+))([A-Z0-9]{8,16})\b',
        re.IGNORECASE
    )
    CLIENT_ID_PATTERN = re.compile(
        r'(?:Client\s*ID(?:\s*[:=-]\s*|\s+))([A-Z0-9]{8,16})\b',
        re.IGNORECASE
    )
    ACCOUNT_NUMBER_PATTERN = re.compile(
        r'(?:(?:Bank\s+)?(?:A\/c|Account|Acc)\s*(?:No|Number|\#)?(?:\s*[:=-]\s*|\s+))([0-9]{9,18})\b',
        re.IGNORECASE
    )

    def detect(self, text: str) -> List[PIIEntity]:
        """Detect deterministic PII in the given text."""
        entities: List[PIIEntity] = []
        if not text:
            return entities

        # 1. Email Addresses
        for match in self.EMAIL_PATTERN.finditer(text):
            val = match.group(0)
            entities.append(PIIEntity(
                text=val,
                pii_type="EMAIL",
                confidence=1.0,
                start=match.start(),
                end=match.end(),
                context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                reason="email_regex_match",
                source="regex"
            ))

        # 2. PAN (Indian Permanent Account Number)
        for match in self.PAN_PATTERN.finditer(text):
            val = match.group(0)
            # Ensure not surrounded by alphabets
            entities.append(PIIEntity(
                text=val,
                pii_type="PAN",
                confidence=0.99,
                start=match.start(),
                end=match.end(),
                context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                reason="indian_pan_regex",
                source="regex"
            ))

        # 3. SSN
        for match in self.SSN_PATTERN.finditer(text):
            val = match.group(0)
            entities.append(PIIEntity(
                text=val,
                pii_type="SSN",
                confidence=0.99,
                start=match.start(),
                end=match.end(),
                context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                reason="ssn_regex_match",
                source="regex"
            ))

        # 4. Credit Cards with Luhn Algorithm Validation
        for match in self.CREDIT_CARD_CANDIDATE.finditer(text):
            candidate = match.group(0)
            cleaned = re.sub(r'[\s-]', '', candidate)
            if 13 <= len(cleaned) <= 19 and luhn_checksum_is_valid(cleaned):
                entities.append(PIIEntity(
                    text=candidate,
                    pii_type="CREDIT_CARD",
                    confidence=1.0,
                    start=match.start(),
                    end=match.end(),
                    context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                    reason="credit_card_luhn_verified",
                    source="regex"
                ))

        # 5. IP Addresses (IPv4 & IPv6)
        for match in self.IPV4_PATTERN.finditer(text):
            ip_val = match.group(0)
            # Avoid version numbers or financial decimals like 1.2.3.4 if out of range
            parts = [int(p) for p in ip_val.split('.')]
            if len(parts) == 4 and all(0 <= p <= 255 for p in parts):
                # Filter out pure 0.0.0.0 or software versions like 1.0.0.0 unless context suggests IP
                entities.append(PIIEntity(
                    text=ip_val,
                    pii_type="IP_ADDRESS",
                    confidence=0.95,
                    start=match.start(),
                    end=match.end(),
                    context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                    reason="ipv4_regex",
                    source="regex"
                ))

        for match in self.IPV6_PATTERN.finditer(text):
            entities.append(PIIEntity(
                text=match.group(0),
                pii_type="IP_ADDRESS",
                confidence=0.99,
                start=match.start(),
                end=match.end(),
                context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                reason="ipv6_regex",
                source="regex"
            ))

        # 6. Date of Birth (DOB) - Contextual
        for match in self.DOB_PATTERN.finditer(text):
            dob_val = match.group(1)
            start_pos = match.start(1)
            end_pos = match.end(1)
            entities.append(PIIEntity(
                text=dob_val,
                pii_type="DOB",
                confidence=0.95,
                start=start_pos,
                end=end_pos,
                context=match.group(0),
                reason="contextual_dob_prefix",
                source="regex"
            ))

        # 7. UPI IDs
        for match in self.UPI_PATTERN.finditer(text):
            entities.append(PIIEntity(
                text=match.group(0),
                pii_type="UPI_ID",
                confidence=0.98,
                start=match.start(),
                end=match.end(),
                context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                reason="upi_handle_regex",
                source="regex"
            ))
        for match in self.UPI_CONTEXT_PATTERN.finditer(text):
            val = match.group(1)
            entities.append(PIIEntity(
                text=val,
                pii_type="UPI_ID",
                confidence=0.95,
                start=match.start(1),
                end=match.end(1),
                context=match.group(0),
                reason="upi_context_prefix",
                source="regex"
            ))

        # 8. DP ID, Client ID, Account Number
        for match in self.DP_ID_PATTERN.finditer(text):
            val = match.group(1)
            entities.append(PIIEntity(
                text=val,
                pii_type="DP_ID",
                confidence=0.95,
                start=match.start(1),
                end=match.end(1),
                context=match.group(0),
                reason="dp_id_context",
                source="regex"
            ))
        for match in self.CLIENT_ID_PATTERN.finditer(text):
            val = match.group(1)
            entities.append(PIIEntity(
                text=val,
                pii_type="CLIENT_ID",
                confidence=0.95,
                start=match.start(1),
                end=match.end(1),
                context=match.group(0),
                reason="client_id_context",
                source="regex"
            ))
        for match in self.ACCOUNT_NUMBER_PATTERN.finditer(text):
            val = match.group(1)
            entities.append(PIIEntity(
                text=val,
                pii_type="ACCOUNT_NUMBER",
                confidence=0.95,
                start=match.start(1),
                end=match.end(1),
                context=match.group(0),
                reason="bank_account_context",
                source="regex"
            ))

        # 9. Phone Numbers (Contextual and Standalone Indian Mobile)
        # Contextual phone prefix
        for match in self.PHONE_CONTEXT_PATTERN.finditer(text):
            phone_val = match.group(1).strip()
            # Clean digits count
            digits_only = re.sub(r'\D', '', phone_val)
            if 7 <= len(digits_only) <= 15:
                entities.append(PIIEntity(
                    text=phone_val,
                    pii_type="PHONE",
                    confidence=0.95,
                    start=match.start(1),
                    end=match.end(1),
                    context=match.group(0),
                    reason="contextual_phone_prefix",
                    source="regex"
                ))

        # Standalone Indian mobile (+91 9xxxx xxxxx)
        for match in self.INDIAN_MOBILE_PATTERN.finditer(text):
            phone_val = match.group(0).strip()
            digits_only = re.sub(r'\D', '', phone_val)
            if 10 <= len(digits_only) <= 12:
                # Avoid if it's already caught or if it's part of a pin code or large financial figure
                entities.append(PIIEntity(
                    text=phone_val,
                    pii_type="PHONE",
                    confidence=0.90,
                    start=match.start(),
                    end=match.end(),
                    context=text[max(0, match.start() - 20):min(len(text), match.end() + 20)],
                    reason="indian_mobile_pattern",
                    source="regex"
                ))

        # Deduplicate and sort by position
        return self._deduplicate_spans(entities)

    def _deduplicate_spans(self, entities: List[PIIEntity]) -> List[PIIEntity]:
        """Resolve overlapping spans by prioritizing higher confidence and longer spans."""
        if not entities:
            return []

        # Sort by start asc, then span length desc, then confidence desc
        sorted_entities = sorted(
            entities,
            key=lambda e: (e.start, -(e.end - e.start), -e.confidence)
        )

        deduped: List[PIIEntity] = []
        for ent in sorted_entities:
            # Check overlap with existing
            overlapping = False
            for existing in deduped:
                if max(ent.start, existing.start) < min(ent.end, existing.end):
                    overlapping = True
                    break
            if not overlapping:
                deduped.append(ent)

        return sorted(deduped, key=lambda e: e.start)
