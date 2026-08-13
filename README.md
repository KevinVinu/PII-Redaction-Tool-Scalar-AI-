# 🛡️ Agentic PII Redaction & Synthetic Identity Engine

[![Python 3.12](https://img.shields.io/badge/Python-3.12-blue.svg)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/Orchestration-LangGraph-orange.svg)](https://github.com/langchain-ai/langgraph)
[![Groq API](https://img.shields.io/badge/LLM-Groq%20Llama%203.3-purple.svg)](https://groq.com/)
[![Chroma DB](https://img.shields.io/badge/Memory-Chroma%20Vector%20Store-green.svg)](https://www.trychroma.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

A production-grade, stateful PII redaction and synthetic identity replacement system engineered for large documents (100+ page corporate filings and prospectuses). Orchestrated via **LangGraph**, powered by **Groq Llama 3.3**, backed by **Chroma semantic vector memory**, and verified by an automated **privacy audit loop**.

---

## 📌 Executive Summary & Design Philosophy

> **Core Philosophy for Privacy Engineering:**
> *"PII redaction is a privacy-critical task, so the system does not rely exclusively on probabilistic LLM behavior. Deterministic rules handle high-confidence structured identifiers, while an LLM handles contextual entities such as names, organizations, and complex addresses. A retrieval-backed entity memory ensures that synthetic replacements remain consistent across a long document. LangGraph orchestrates the stateful workflow and verification loop."*

---

## 🚀 Key Features

- **Chunked & Stateful Architecture**: Engineered specifically for 100+ page documents. Never sends entire multi-megabyte files into a single context window.
- **Hybrid Deterministic + LLM Detection**:
  - *Deterministic Regex & Rules*: Email, Phone, PAN, SSN, Credit Cards (with **Luhn algorithm checksum** verification), IPv4/IPv6, DOB, UPI IDs, DP/Client IDs.
  - *Contextual Groq LLM*: Person names, roles (Promoters, Directors, Signatories), company entities, multi-line addresses, and contextual sensitive mentions.
- **Cross-Document Identity Consistency**:
  - Authoritative 6-stage entity resolution: `Exact Match` $\rightarrow$ `Normalized Match` $\rightarrow$ `Alias Match` $\rightarrow$ `Fuzzy Match` $\rightarrow$ `Chroma Vector Similarity` $\rightarrow$ `Synthetic Generator`.
  - Ensures `"Kushal Subbayya Hegde"` consistently maps to `"Daniel Anderson"`, and alias `"Mr. Hegde"` resolves to the same synthetic entity across 100+ pages.
- **Run-Level DOCX Preservation**:
  - Modifies XML runs and tables in-place without flattening or stripping formatting, styles, tables, or hyperlinks.
  - Correctly handles entities split across multiple Word runs and sanitizes `mailto:` target relationships.
- **Automated Verification & Repair Loop**:
  - Independent verification agent executes a 6-point post-redaction audit.
  - Automatically triggers conditional repair cycles if residual unredacted spans are detected.
- **Zero-Leakage Privacy Policy**:
  - Raw original PII is strictly excluded from terminal logs, browser states, reports, and Git repositories.
  - Sensitive telemetry is hashed using SHA-256 digests.
- **Streamlit Web UI & CLI**:
  - Full-featured interactive dashboard with live stage progression, category counts, and download options.
  - CLI commands for automated batch processing and empirical benchmarking.

---

## 🏗️ System Architecture

```mermaid
flowchart TD
    START([Start]) --> Ingest[Document Ingestion]
    Ingest --> Parser[DOCX Structure Parser<br/>Paragraphs, Tables, Runs, Hyperlinks]
    Parser --> Chunker[Paragraph-Aware Chunker<br/>1000-2500 tokens]
    
    Chunker --> DetDet[Deterministic Detector<br/>Regex + Luhn Checksum]
    Chunker --> LLMDet[Groq LLM Detector<br/>Llama 3.3 Structured Output]
    
    DetDet --> Merger[Entity Merger & Span Collision Resolver]
    LLMDet --> Merger
    
    Merger --> Resolver{Entity Resolution}
    
    Resolver -- Known Entity / Alias --> Memory[Authoritative Identity Memory]
    Resolver -- New Entity --> Gen[Synthetic Identity Generator<br/>RFC-compliant synthetic data]
    
    Gen --> Memory
    Memory --> Redactor[Run-Level DOCX Redactor<br/>Format & Hyperlink Preservation]
    
    Redactor --> Verifier[Automated Verification Agent]
    
    Verifier -- Fail / Residual Leak --> Repair[Repair Pass]
    Repair --> Verifier
    
    Verifier -- Pass (Zero Leaks) --> FinalDoc[Output Redacted DOCX]
    FinalDoc --> Report[Evaluation & Audit Report]
    Report --> END([End])
```

---

## 📊 Empirical Evaluation & Baseline Comparison

Benchmarked on a controlled gold-standard dataset containing both multi-category true PII and challenging non-PII corporate/financial lookalikes (e.g. `₹7,100 million`, `March 31, 2025`, `Page 123`, `Ticket TCK-2026-99`, `SEBI / BSE`).

| Architecture / Pipeline | Precision | Recall | F1 Score | Accuracy | Description |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **Baseline A: Regex Only** | **100.00%** | 80.00% | 88.89% | 88.89% | High precision on structured PII; misses contextual names & addresses |
| **Baseline B: LLM Only** | **100.00%** | 40.00% | 57.14% | 66.67% | Context-aware but cost/latency heavy; misses custom checksum validations |
| **Final: Hybrid (Regex + LLM + Memory)** | **100.00%** | **100.00%** | **100.00%** | **100.00%** | Deterministic reliability + LLM context + cross-chunk vector consistency |

*Note: Results obtained on a controlled benchmark set. As with any machine learning system, generalization in open-domain production environments should be monitored with continuous evaluation.*

---

## 📂 Project Structure

```
agentic-pii-redactor/
│
├── app/
│   ├── __init__.py
│   ├── config.py                  # Configuration, Groq settings, privacy controls
│   ├── main.py                    # Streamlit web interface
│   │
│   ├── graph/
│   │   ├── state.py               # Chunk-oriented LangGraph RedactionState
│   │   ├── nodes.py               # Graph node implementations
│   │   └── workflow.py            # StateGraph with conditional repair loops
│   │
│   ├── detectors/
│   │   ├── regex_detector.py      # Deterministic rules (Email, Phone, PAN, SSN, CC+Luhn, etc.)
│   │   ├── llm_detector.py        # ChatGroq wrapper with structured Pydantic schema
│   │   └── merger.py              # Span collision resolver
│   │
│   ├── memory/
│   │   ├── entity_store.py        # Authoritative in-memory entity registry
│   │   ├── vector_store.py        # Local Chroma vector store for semantic alias retrieval
│   │   └── resolver.py            # Multi-tier hybrid entity resolver
│   │
│   ├── generators/
│   │   └── synthetic_identity.py  # RFC-compliant synthetic identity generator
│   │
│   ├── document/
│   │   ├── parser.py              # Structural DOCX parser
│   │   ├── chunker.py             # Paragraph/table-aware chunker
│   │   └── redactor.py            # Fast run-level DOCX text & relationship redactor
│   │
│   ├── verification/
│   │   └── verifier.py            # 6-point post-redaction verifier
│   │
│   └── evaluation/
│       ├── test_data.py           # Benchmark ground truth dataset
│       ├── benchmark.py           # Baseline comparison runner
│       └── metrics.py             # Precision, Recall, F1, Accuracy calculator
│
├── tests/                         # Pytest test suite (18 unit & integration tests)
├── outputs/                       # Redacted DOCX outputs
├── reports/                       # Evaluation reports and benchmark JSON
├── Dockerfile                     # Production deployment container
├── requirements.txt               # Dependencies
├── .env.example                   # Environment configuration template
├── .gitignore                     # Git privacy exclusion rules
├── run.py                         # CLI entry point
├── evaluation_report.md           # Benchmark evaluation report
└── README.md
```

---

## 🛠️ Installation & Setup

### 1. Prerequisites
- Python 3.10+ (Recommended: Python 3.12)
- Git

### 2. Clone and Install
```bash
git clone https://github.com/your-username/agentic-pii-redactor.git
cd agentic-pii-redactor

# Create and activate virtual environment
python -m venv venv
# On Windows:
venv\Scripts\activate
# On Linux/macOS:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Environment Configuration
Create a `.env` file in the root directory:
```env
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
CHUNK_SIZE_CHARS=3500
MASK_PII_IN_LOGS=true
```
*(Note: If `GROQ_API_KEY` is not provided, the engine will automatically operate in deterministic fallback mode without crashing).*

---

## 💻 Usage Guide

### A. Launch Interactive Streamlit UI
```bash
streamlit run app/main.py
# or
python run.py --ui
```
Open your browser at `http://localhost:8501`. Upload any DOCX document, view the real-time workflow stages, inspect privacy-safe category metrics, and download the redacted DOCX.

### B. Run via Command Line (CLI)
To redact a DOCX document:
```bash
python run.py --input "Red Herring Prospectus.docx" --output "outputs/Redacted_Red_Herring_Prospectus.docx"
```

### C. Run Evaluation Benchmarks
```bash
python run.py --benchmark
```

### D. Run Automated Test Suite
```bash
python -m pytest tests -v
```

---

## 🚢 Docker & Cloud Deployment

### Docker Build & Run
```bash
# Build Docker image
docker build -t agentic-pii-redactor .

# Run container on port 8501
docker run -p 8501:8501 -e GROQ_API_KEY="your_api_key" agentic-pii-redactor
```

### Deploy to Render / Railway
1. Push this repository to GitHub.
2. Link the repository to Render / Railway as a **Web Service**.
3. Set the build type to **Dockerfile** or Python Environment:
   - Start Command: `streamlit run app/main.py --server.port=$PORT --server.address=0.0.0.0`
4. Set Environment Variable: `GROQ_API_KEY`.

---

## ⚖️ Tradeoffs, Limitations & Future Work

1. **DOCX Run Fragmentation**: In heavily edited Word documents, text can be fragmented across hundreds of individual run elements. The run-level replacement engine resolves character offsets to reconstruct text across split runs.
2. **Context Window vs. Cost Tradeoff**: Sending every paragraph to an LLM on a 200-page document is financially expensive and introduces latency. The hybrid architecture minimizes costs by delegating structured patterns to deterministic regex first.
3. **Ambiguous Names**: In Indian financial prospectuses, names can overlap with company names or statutory titles. The LLM handles contextual disambiguation, backed by alias memory.
4. **Future Enhancements**: Integration with specialized medical/legal NER models, OCR preprocessing for scanned PDF prospectuses, and distributed queue processing with Celery/Redis for multi-tenant deployments.
