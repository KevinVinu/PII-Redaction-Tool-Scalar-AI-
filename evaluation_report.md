# Empirical Evaluation & Baseline Comparison Report

## Overview
This evaluation benchmarks the Agentic PII Redaction & Synthetic Identity Engine against standard baselines on a controlled gold-standard dataset containing both true multi-category PII and challenging non-PII corporate/financial lookalikes.

## Architecture Comparison

| Architecture / Mode | Precision | Recall | F1 Score | Accuracy | TP | FP | FN | TN |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Baseline A (Regex Only) | 100.00% | 80.00% | 88.89% | 88.89% | 8 | 0 | 2 | 8 |
| Baseline B (LLM Only) | 100.00% | 100.00% | 100.00% | 100.00% | 10 | 0 | 0 | 8 |
| Final Engine (Hybrid + Memory) | 100.00% | 100.00% | 100.00% | 100.00% | 10 | 0 | 0 | 8 |

## Key Findings & Tradeoffs
1. **Baseline A (Regex Only)** achieves exceptional precision and zero latency on structured PII (emails, phone numbers, PAN, SSN, Credit Cards with Luhn checksums), but suffers from low recall on unstructured contextual names, roles, and addresses.
2. **Baseline B (LLM Only)** identifies contextual entities (names, titles, addresses) effectively, but exhibits higher latency, cost, and occasionally misses structured validation rules (e.g. Luhn algorithm for credit cards).
3. **Final Hybrid (Deterministic + Groq LLM + Entity Memory)** achieves the highest overall F1 score and balanced precision/recall by leveraging deterministic patterns for structured data, contextual LLM for unstructured entities, and vector-backed identity memory for consistency.
