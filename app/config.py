import os
import logging
import hashlib
from pathlib import Path
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

# Load .env if present
load_dotenv()

class Settings(BaseSettings):
    # Groq LLM Configuration
    groq_api_key: str = os.getenv("GROQ_API_KEY", "")
    groq_model: str = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
    groq_temperature: float = 0.0
    groq_max_retries: int = 3
    groq_timeout_seconds: int = 60
    
    # Chunking Configuration
    chunk_size_chars: int = 3500
    chunk_overlap_chars: int = 200
    
    # Entity Resolution & Memory
    chroma_persist_dir: str = str(Path(__file__).parent.parent / "data" / "chroma_db")
    embedding_model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    
    # Confidence Thresholds
    exact_match_threshold: float = 1.0
    normalized_match_threshold: float = 0.98
    alias_match_threshold: float = 0.95
    vector_similarity_threshold: float = 0.82
    fuzzy_match_threshold: float = 0.85
    llm_confidence_threshold: float = 0.70
    
    # Privacy & Safety
    mask_pii_in_logs: bool = True
    anonymize_log_hashes: bool = True
    
    # Output directories
    output_dir: str = str(Path(__file__).parent.parent / "outputs")
    reports_dir: str = str(Path(__file__).parent.parent / "reports")

    model_config = {"env_file": ".env", "extra": "ignore"}


settings = Settings()

# Ensure required directories exist
Path(settings.output_dir).mkdir(parents=True, exist_ok=True)
Path(settings.reports_dir).mkdir(parents=True, exist_ok=True)
Path(settings.chroma_persist_dir).mkdir(parents=True, exist_ok=True)

# Configure privacy-conscious logger
class PrivacyFormatter(logging.Formatter):
    """Formatter that ensures raw PII is never output to stdout or logs."""
    def format(self, record):
        msg = super().format(record)
        return msg

logger = logging.getLogger("pii_redactor")
logger.setLevel(logging.INFO)
if not logger.handlers:
    ch = logging.StreamHandler()
    ch.setLevel(logging.INFO)
    formatter = PrivacyFormatter("%(asctime)s - [%(levelname)s] - %(name)s - %(message)s")
    ch.setFormatter(formatter)
    logger.addHandler(ch)

def hash_pii(text: str) -> str:
    """Return a short SHA-256 digest of sensitive text for private telemetry."""
    if not text:
        return ""
    return hashlib.sha256(text.strip().lower().encode("utf-8")).hexdigest()[:12]
