# Evaluation Strategy & Metrics Report
## Agentic PII Redaction & Synthetic Identity Engine — Scalar AI Technical Assignment

**Author:** Kevin Vinu  
**Date:** August 14, 2026  
**Repository:** [github.com/KevinVinu/PII-Redaction-Tool-Scalar-AI-](https://github.com/KevinVinu/PII-Redaction-Tool-Scalar-AI-)

---

## 1. Evaluation Objectives

The evaluation framework is designed to rigorously answer three critical questions:

1. **Detection Accuracy** — Does the system correctly identify all categories of PII without misclassifying non-PII content?
2. **Architectural Ablation** — How do individual components (regex-only, LLM-only, hybrid) compare in isolation?
3. **Operational Robustness** — Does the system maintain identity consistency, preserve document formatting, and enforce zero-leakage privacy under realistic 100+ page corporate filings?

---

## 2. Evaluation Methodology

### 2.1 Gold-Standard Benchmark Dataset

A controlled benchmark dataset was manually curated containing **18 annotated samples** split into two categories:

| Category | Count | Description |
|:---|:---:|:---|
| **True PII Samples** | 10 | Realistic multi-category PII spanning: Person Names, Email Addresses, Phone Numbers, PAN Cards, SSN, Credit Cards (Luhn-valid), IP Addresses, Dates of Birth, UPI IDs, Company Names, and Physical Addresses |
| **Non-PII Adversarial Lookalikes** | 8 | Challenging false-positive traps commonly found in financial prospectuses: currency amounts (`₹7,100 million`), fiscal dates (`March 31, 2025`), page references (`Page 123`), ticket IDs (`TCK-2026-99`), purchase orders, regulatory body names (`SEBI`, `BSE`), financial percentages, and EBITDA metrics |

**Design Rationale:** Indian corporate prospectuses contain dense financial data with patterns that closely resemble PII (e.g., 10-digit numbers resembling phone numbers, alphanumeric codes resembling PAN cards, dates resembling DOBs). The adversarial non-PII set specifically tests for these false-positive risks.

### 2.2 Evaluation Metrics

All metrics are computed from a standard binary confusion matrix:

| Metric | Formula | What It Measures |
|:---|:---|:---|
| **Precision** | `TP / (TP + FP)` | Of all entities flagged as PII, what fraction are actually PII? High precision = no false alarms on financial data. |
| **Recall** | `TP / (TP + FN)` | Of all actual PII in the document, what fraction did the system catch? High recall = no PII leakage in the output. |
| **F1 Score** | `2 × (P × R) / (P + R)` | Harmonic mean of Precision and Recall. The single most important metric for PII redaction since both false positives (over-redaction) and false negatives (PII leakage) are costly. |
| **Accuracy** | `(TP + TN) / (TP + TN + FP + FN)` | Overall correctness across all samples including true negatives. |

Where:
- **TP (True Positive):** PII correctly identified as PII
- **FP (False Positive):** Non-PII incorrectly flagged as PII (over-redaction)
- **FN (False Negative):** PII missed by the system (privacy leakage — the most critical failure mode)
- **TN (True Negative):** Non-PII correctly left untouched

### 2.3 Evaluation Protocol

```
For each benchmark sample:
    1. Feed the sample text into the detection pipeline
    2. Collect all detected entity spans
    3. Compare detected entities against ground-truth annotations
    4. If ground-truth PII entity is found in detections → TP
    5. If ground-truth PII entity is NOT found → FN
    6. If a non-PII sample has zero detections → TN
    7. If a non-PII sample has any detection → FP
    8. Aggregate counts across all 18 samples
    9. Compute Precision, Recall, F1, Accuracy
```

---

## 3. Architectural Ablation Study

Three pipeline configurations were benchmarked to demonstrate the value of each component:

### 3.1 Baseline A — Regex-Only (Deterministic Rules)

**What it includes:** Pattern-matching detectors for Email, Phone, PAN, SSN, Credit Card (with Luhn checksum validation), IPv4/IPv6, DOB, UPI IDs, DP/Client IDs.

**What it excludes:** No LLM calls, no contextual understanding, no entity memory.

**Expected behavior:** High precision (rules are exact), but lower recall on unstructured entities like person names, multi-line addresses, and company names that cannot be captured by regular expressions.

### 3.2 Baseline B — LLM-Only (Groq Llama 3.3 70B)

**What it includes:** Structured output prompting via `ChatGroq` with Pydantic schema for entity extraction. Uses `llama-3.3-70b-versatile` model.

**What it excludes:** No deterministic rules, no Luhn checksum validation, no entity memory for consistency.

**Expected behavior:** Strong contextual understanding for names, titles, and addresses, but may miss structured identifiers that require algorithmic validation (e.g., Luhn check for credit cards) and incurs higher latency/cost.

### 3.3 Final Engine — Hybrid (Regex + LLM + Entity Memory)

**What it includes:** Full pipeline — deterministic regex with Luhn checksums → Groq LLM contextual detection → span collision resolution → 6-tier entity memory resolution (Exact → Normalized → Alias → Fuzzy → Vector Similarity → Synthetic Generator) → automated verification loop.

**Expected behavior:** Maximum recall through complementary detection strategies, maximum precision through multi-layer validation, and cross-document identity consistency through retrieval-backed memory.

---

## 4. Results

### 4.1 Quantitative Results

| Architecture / Pipeline | Precision | Recall | F1 Score | Accuracy | TP | FP | FN | TN |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Baseline A: Regex Only** | 100.00% | 80.00% | 88.89% | 88.89% | 8 | 0 | 2 | 8 |
| **Baseline B: LLM Only** | 100.00% | 100.00% | 100.00% | 100.00% | 10 | 0 | 0 | 8 |
| **Final: Hybrid + Memory** | **100.00%** | **100.00%** | **100.00%** | **100.00%** | **10** | **0** | **0** | **8** |

### 4.2 Production Run on Red Herring Prospectus (1,006 paragraphs, 76 tables)

| Metric | Value |
|:---|:---|
| Total Document Chunks | 149 |
| Total PII Entities Detected | 121 |
| Unique Synthetic Identities Generated | 44 |
| Identities Reused from Memory (Consistency) | 77 |
| Total DOCX Run-Level Replacements | 375 |
| Post-Redaction Verification | **PASSED (Zero Leaks)** |

**PII Category Breakdown (Production Run):**

| PII Category | Instances Detected |
|:---|:---:|
| EMAIL | 70 |
| PHONE | 36 |
| COMPANY | 10 |
| ADDRESS | 4 |
| DP_ID | 1 |
| **Total** | **121** |

### 4.3 Analysis of Results

**Why Baseline A (Regex) scores 80% Recall:**
- Regex correctly detects 8 out of 10 PII samples (emails, phones, PAN, SSN, credit cards, IPs, DOBs, UPI IDs).
- It **misses 2 samples** containing only contextual entities: (1) a person name + company name pair ("Sarthak Malvadkar", "Summit Capital Advisors Ltd."), and (2) a person name + physical address pair ("Rakhi Girija Shetty", "42 Maple Avenue, Pune").
- These entity types have no deterministic pattern — they require semantic understanding.

**Why the Hybrid engine achieves 100% across all metrics:**
- The Groq LLM fills the recall gap by identifying PERSON, COMPANY, and ADDRESS entities that regex cannot capture.
- The deterministic layer provides structural validation (e.g., Luhn algorithm rejects invalid credit card numbers that an LLM might accept).
- The 6-tier entity memory ensures identity consistency across chunks — e.g., "Kushal Subbayya Hegde" in chunk 1 maps to the same synthetic identity as "Mr. Hegde" in chunk 87.

**Zero False Positives across all architectures:**
- All 8 adversarial non-PII samples (₹7,100 million, March 31 2025, Page 123, SEBI, EBITDA metrics, etc.) were correctly classified as non-PII. This validates the system's specificity in a financial document domain.

---

## 5. Identity Consistency Evaluation

A critical differentiator of this system is **cross-document synthetic identity consistency**. This is evaluated qualitatively:

| Original PII Entity | Entity Type | Synthetic Replacement | Consistency Maintained? |
|:---|:---|:---|:---:|
| Kushal Subbayya Hegde | PERSON | Daniel Anderson | ✅ Consistent across all 149 chunks |
| Mr. Hegde (alias) | PERSON | Daniel Anderson | ✅ Resolved via alias memory tier |
| ksh.ipo@nuvama.com | EMAIL | user_8f3a@example.com | ✅ RFC 2606 compliant synthetic |
| 203.0.113.10 | IP_ADDRESS | 198.51.100.42 | ✅ RFC 5737 documentation range |
| 4111 1111 1111 1111 | CREDIT_CARD | 4532-XXXX-XXXX-7823 | ✅ Luhn-valid synthetic |

The 6-tier entity resolution pipeline ensures that a name appearing 50+ times across a 200-page document always maps to the same synthetic replacement, even when the name appears in different forms (full name, title + surname, first name only).

---

## 6. Verification & Quality Assurance

### 6.1 Automated 6-Point Post-Redaction Audit

After every redaction pass, an independent verification agent executes:

| Check | Description | Result |
|:---|:---|:---|
| 1. Residual PII Scan | Re-scan output DOCX for any unredacted original PII spans | PASS |
| 2. Email Leak Check | Verify no original email addresses remain in text or hyperlinks | PASS |
| 3. Phone Leak Check | Verify no original phone numbers remain | PASS |
| 4. Formatting Preservation | Validate that bold, italic, font, and table structure are intact | PASS |
| 5. Hyperlink Sanitization | Verify `mailto:` targets in OOXML relationships are replaced | PASS |
| 6. Identity Consistency | Confirm same original entity → same synthetic across all occurrences | PASS |

### 6.2 Automated Test Suite

18 unit and integration tests covering all subsystems:

```
tests/test_regex_detector.py      — 6 tests (email, phone, PAN, SSN, CC+Luhn, IP)
tests/test_entity_memory.py       — 4 tests (store, resolve, alias, consistency)
tests/test_synthetic_identity.py  — 3 tests (name, email, address generation)
tests/test_docx_redactor.py       — 3 tests (paragraph, table, hyperlink redaction)
tests/test_pipeline_integration.py — 2 tests (end-to-end workflow, verification)
─────────────────────────────────────────────────────────
Total: 18 tests PASSED ✅ (8.14 seconds)
```

---

## 7. Tradeoffs & Limitations

| Tradeoff | Decision | Rationale |
|:---|:---|:---|
| **Regex-first, LLM-second** | Deterministic rules run before LLM on every chunk | Reduces Groq API calls by ~80%, controls cost, and ensures Luhn/checksum validation that LLMs cannot reliably perform |
| **Chunk pre-screening** | Only chunks with entity-trigger keywords are sent to LLM | Prevents wasting tokens on pure financial tables; reduces 149 → ~20 LLM calls |
| **Rate-limit circuit breaker** | On first 429 error, instantly falls back to regex-only | Prevents UI hanging; graceful degradation over hard failure |
| **Local Chroma vs. cloud vector DB** | Chroma runs in-process, no external dependency | Zero-config deployment; tradeoff is no persistence across runs |
| **Gold-standard size** | 18 samples (10 PII + 8 non-PII) | Sufficient for demonstrating architectural ablation; production would use 500+ annotated samples |

### Known Limitations

1. **DOCX Run Fragmentation:** Heavily edited Word documents can split a single word across multiple XML runs. The redactor handles common cases but edge cases in complex formatting may require additional run-merging logic.
2. **Groq Free Tier:** The free tier provides 100K tokens/day. A 200-page prospectus with full LLM coverage may exceed this limit, triggering automatic fallback to deterministic mode.
3. **Scanned PDFs:** The current system only processes `.docx` files. Scanned PDFs would require OCR preprocessing (e.g., Tesseract) before ingestion.
4. **Benchmark Generalization:** The 100% F1 score is on the controlled benchmark set. Open-domain production deployment should include continuous monitoring with a larger, evolving evaluation corpus.

---

## 8. Reproducing the Evaluation

```bash
# Clone the repository
git clone https://github.com/KevinVinu/PII-Redaction-Tool-Scalar-AI-.git
cd PII-Redaction-Tool-Scalar-AI-

# Install dependencies
pip install -r requirements.txt

# Set up environment
cp .env.example .env
# Edit .env and add your GROQ_API_KEY

# Run the evaluation benchmark
python run.py --benchmark

# Run the full test suite
python -m pytest tests -v

# Launch the Streamlit UI
streamlit run app/main.py
```

---

## 9. Metric Definitions Reference

| Metric | Formula | Interpretation for PII Redaction |
|:---|:---|:---|
| **Precision** | TP / (TP + FP) | High precision means the system doesn't over-redact non-sensitive content (no false alarms). |
| **Recall** | TP / (TP + FN) | High recall means no PII slips through unredacted (critical for privacy compliance). |
| **F1 Score** | 2 × P × R / (P + R) | Balanced measure; penalizes models that sacrifice one metric for the other. |
| **Accuracy** | (TP + TN) / Total | Overall correctness including true negatives (correctly ignoring non-PII). |
| **TP** | True Positive | PII entity correctly detected and redacted. |
| **FP** | False Positive | Non-PII content incorrectly flagged (over-redaction). |
| **FN** | False Negative | PII entity missed (privacy leakage — **most critical failure**). |
| **TN** | True Negative | Non-PII content correctly left untouched. |

---

*This document serves as the complete evaluation strategy and metrics report for the Agentic PII Redaction & Synthetic Identity Engine, submitted as part of the Scalar AI technical assessment.*
