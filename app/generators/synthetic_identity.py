import random
import hashlib
from typing import Dict, List, Optional
from app.config import settings

class SyntheticIdentityGenerator:
    """Generates realistic yet strictly synthetic, non-colliding replacement identities."""

    # Synthetic Person Name pools
    FIRST_NAMES = [
        "Aarav", "Aditi", "Daniel", "Sarah", "Rohan", "Elena", "Vikram", "Pooja", 
        "Alex", "David", "Ananya", "Maya", "Kavita", "Sanjay", "Claire", "Marcus"
    ]
    LAST_NAMES = [
        "Anderson", "Mitchell", "Kapoor", "Sharma", "Taylor", "Verma", "Reynolds", 
        "Deshmukh", "Miller", "Mehta", "Patel", "Venkatesh", "Cooper", "Bhatia"
    ]

    # Synthetic Company Names
    COMPANIES = [
        "Summit Capital Advisors Ltd.",
        "Apex Global Ventures Pvt. Ltd.",
        "Vanguard Strategic Partners LLP",
        "Pinnacle Enterprises Ltd.",
        "Nexus Horizon Technologies Pvt. Ltd.",
        "Sterling Financial Solutions Corp.",
        "Beacon Crest Holdings Ltd.",
        "Nova Synergy Capital Pvt. Ltd."
    ]

    # Synthetic Addresses
    ADDRESSES = [
        "42 Maple Avenue, Sector 18, Pune, Maharashtra 411001",
        "108 Cyber Gateway, Hi-Tech City, Hyderabad, Telangana 500081",
        "75 Palm Grove Road, Koramangala, Bengaluru, Karnataka 560034",
        "240 Marine Drive, Nariman Point, Mumbai, Maharashtra 400021",
        "12 Horizon Tower, Sector 44, Gurugram, Haryana 122003",
        "15 Crystal Boulevard, Connaught Place, New Delhi 110001"
    ]

    # Reserved Documentation IP subnets (RFC 5737)
    DOC_IPS = [
        "192.0.2.",
        "198.51.100.",
        "203.0.113."
    ]

    # Reserved example domains (RFC 2606)
    RESERVED_DOMAINS = [
        "example.com",
        "example.org",
        "example.net"
    ]

    def __init__(self, seed: int = 42):
        self.rng = random.Random(seed)
        self._used_counter = 0

    def generate(self, pii_type: str, canonical_value: str = "", context: str = "") -> str:
        """Generate a realistic synthetic replacement based on the PII type and seed value."""
        self._used_counter += 1
        # Derive deterministic pseudo-random index from canonical value if provided
        seed_idx = int(hashlib.md5(canonical_value.encode('utf-8')).hexdigest()[:6], 16) if canonical_value else self._used_counter

        pii_type_upper = pii_type.upper().strip()

        if pii_type_upper == "PERSON":
            fname = self.FIRST_NAMES[seed_idx % len(self.FIRST_NAMES)]
            lname = self.LAST_NAMES[(seed_idx // len(self.FIRST_NAMES)) % len(self.LAST_NAMES)]
            
            # Preserve prefix if original had Mr./Ms./Dr.
            if canonical_value.lower().startswith("mr.") or canonical_value.lower().startswith("mr "):
                return f"Mr. {lname}"
            elif canonical_value.lower().startswith("ms.") or canonical_value.lower().startswith("ms "):
                return f"Ms. {lname}"
            elif canonical_value.lower().startswith("dr.") or canonical_value.lower().startswith("dr "):
                return f"Dr. {fname} {lname}"
            return f"{fname} {lname}"

        elif pii_type_upper == "EMAIL":
            domain = self.RESERVED_DOMAINS[seed_idx % len(self.RESERVED_DOMAINS)]
            clean_name = f"user.{seed_idx % 999:03d}"
            return f"{clean_name}@{domain}"

        elif pii_type_upper == "PHONE":
            # Realistic synthetic Indian / international phone with reserved prefixes
            suffix = f"{seed_idx % 89999 + 10000}"
            return f"+91 90000 {suffix}"

        elif pii_type_upper == "COMPANY":
            return self.COMPANIES[seed_idx % len(self.COMPANIES)]

        elif pii_type_upper == "ADDRESS":
            return self.ADDRESSES[seed_idx % len(self.ADDRESSES)]

        elif pii_type_upper == "PAN":
            # 5 letters + 4 digits + 1 letter (synthetic sample PAN)
            return f"ABCDE{seed_idx % 9000 + 1000:04d}F"

        elif pii_type_upper == "SSN":
            # Reserved invalid SSN range (000-xx-xxxx)
            return f"000-{seed_idx % 90 + 10:02d}-{seed_idx % 9000 + 1000:04d}"

        elif pii_type_upper == "CREDIT_CARD":
            # Standard test credit card number (valid format, synthetic)
            return "4111 1111 1111 1111"

        elif pii_type_upper == "IP_ADDRESS":
            prefix = self.DOC_IPS[seed_idx % len(self.DOC_IPS)]
            host = (seed_idx % 250) + 1
            return f"{prefix}{host}"

        elif pii_type_upper == "DOB":
            days = (seed_idx % 28) + 1
            months = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
            month = months[seed_idx % len(months)]
            year = 1980 + (seed_idx % 25)
            return f"{days} {month} {year}"

        elif pii_type_upper == "UPI_ID":
            return f"synthetic.user{seed_idx % 999}@okhdfcbank"

        elif pii_type_upper == "DP_ID":
            return f"IN30{seed_idx % 9000 + 1000:04d}"

        elif pii_type_upper == "CLIENT_ID":
            return f"CL{seed_idx % 90000000 + 10000000:08d}"

        elif pii_type_upper == "ACCOUNT_NUMBER":
            return f"9999{seed_idx % 90000000 + 10000000:08d}"

        else:
            return f"[REDACTED_{pii_type_upper}_{seed_idx % 1000:03d}]"
