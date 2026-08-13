import json
import re
import time
from typing import List, Optional, Dict
from pydantic import BaseModel, Field
from app.config import settings, logger
from app.detectors.regex_detector import PIIEntity

class LLMPIIEntity(BaseModel):
    text: str = Field(..., description="Exact substring in the chunk representing PII")
    pii_type: str = Field(
        ...,
        description="One of: PERSON, EMAIL, PHONE, COMPANY, ADDRESS, SSN, CREDIT_CARD, DOB, IP_ADDRESS, PAN, UPI_ID, ACCOUNT_NUMBER, DP_ID, CLIENT_ID, OTHER_SENSITIVE"
    )
    confidence: float = Field(default=0.90, description="Confidence score between 0.0 and 1.0")
    reason: str = Field(default="contextual_llm", description="Short explanation of why this entity is sensitive")

class PIIEntityList(BaseModel):
    entities: List[LLMPIIEntity] = Field(default_factory=list, description="List of identified PII entities")

class LLMPIIDetector:
    """Contextual LLM-based PII Detector powered by Groq with rate-limit resiliency and caching."""

    # Keywords indicating candidate presence of contextual entities
    ENTITY_TRIGGERS = re.compile(
        r'\b(?:Mr|Ms|Mrs|Dr|Director|Promoter|Secretary|Contact|Signatory|Address|Street|Road|Building|Flat|Apartment|Limited|Pvt|LLP|Corporation|Inc|Bank|Trust|Securities)\b'
        r'|\b[A-Z][a-z]{2,}\s+[A-Z][a-z]{2,}\b',
        re.IGNORECASE
    )

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = api_key or settings.groq_api_key
        self.model_name = model_name or settings.groq_model
        self.is_available = bool(self.api_key and self.api_key.strip() and self.api_key != "your_groq_api_key_here")
        self.client = None
        self._rate_limited = False
        self._cache: Dict[str, List[PIIEntity]] = {}

        if self.is_available:
            try:
                from langchain_groq import ChatGroq
                self.client = ChatGroq(
                    groq_api_key=self.api_key,
                    model_name=self.model_name,
                    temperature=settings.groq_temperature,
                    max_retries=1,  # Fast retry to avoid hanging on 429
                    timeout=15      # Fast timeout
                )
                logger.info(f"Initialized Groq LLM detector with model '{self.model_name}'")
            except Exception as e:
                logger.warning(f"Failed to initialize Groq LLM client: {e}. Falling back to deterministic mode.")
                self.is_available = False
        else:
            logger.info("GROQ_API_KEY is not configured. Running in deterministic fallback mode.")

    def should_analyze_chunk(self, chunk_text: str) -> bool:
        """Pre-screen chunk to avoid calling LLM on pure numbers or boilerplate tables."""
        if self._rate_limited or not chunk_text or len(chunk_text.strip()) < 15:
            return False
        return bool(self.ENTITY_TRIGGERS.search(chunk_text))

    def detect(self, chunk_text: str) -> List[PIIEntity]:
        """Detect contextual PII using structured Groq LLM invocation with rate-limit protection."""
        if not self.is_available or not self.client or self._rate_limited:
            return []

        if not self.should_analyze_chunk(chunk_text):
            return []

        cache_key = chunk_text.strip()
        if cache_key in self._cache:
            return self._cache[cache_key]

        system_prompt = (
            "You are an expert Privacy & Compliance AI extracting PII from corporate documents.\n\n"
            "Identify sensitive entities:\n"
            "- PERSON: Full names, director names, promoter names, signatory names, contact persons.\n"
            "- COMPANY: Private company names, partner entities requiring anonymization.\n"
            "- ADDRESS: Physical addresses, registered office addresses, multi-line residential addresses.\n\n"
            "CRITICAL RULES:\n"
            "1. DO NOT label standard generic business words, currencies ('₹', 'INR', 'USD'), numbers, percentages, dates ('March 31, 2025'), fiscal years ('FY2025'), or statutory regulatory bodies ('SEBI', 'RBI', 'BSE', 'NSE') as PII.\n"
            "2. Ensure 'text' is an EXACT verbatim substring from the provided text."
        )

        user_prompt = f"Extract PII entities from text chunk:\n\n```\n{chunk_text[:1500]}\n```"

        try:
            structured_llm = self.client.with_structured_output(PIIEntityList)
            response = structured_llm.invoke([
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ])
            
            entities: List[PIIEntity] = []
            if response and hasattr(response, "entities"):
                for item in response.entities:
                    if not item.text or not item.text.strip():
                        continue
                    target = item.text.strip()
                    for match in re.finditer(re.escape(target), chunk_text, re.IGNORECASE):
                        entities.append(PIIEntity(
                            text=match.group(0),
                            pii_type=item.pii_type.upper().strip(),
                            confidence=min(max(item.confidence, 0.5), 1.0),
                            start=match.start(),
                            end=match.end(),
                            context=chunk_text[max(0, match.start() - 30):min(len(chunk_text), match.end() + 30)],
                            reason=item.reason,
                            source="llm"
                        ))
                        break

            self._cache[cache_key] = entities
            return entities
        except Exception as e:
            err_str = str(e)
            if "429" in err_str or "rate_limit" in err_str.lower():
                self._rate_limited = True
                logger.warning("Groq API daily token rate limit reached. Seamlessly switching remaining chunks to high-precision deterministic mode.")
            else:
                logger.warning(f"Groq LLM detection error: {e}. Skipping chunk LLM call.")
            return []
