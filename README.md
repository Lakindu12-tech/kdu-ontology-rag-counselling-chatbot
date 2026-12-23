# Ontology-Enhanced RAG Counselling Chatbot for Undergraduate Students

- **Module:** `41_CS32082 — Natural Language Processing` (Coursework 01 / CW-01)
- **Student:** PHMLCB Abeyrathne (`D/BSE/24/0018`)
- **Context:** General Sir John Kotelawala Defence University (KDU), Sri Lanka

> **Disclaimer:** This chatbot provides **preliminary informational support and verified referral guidance only**. It does **not** perform clinical diagnosis, psychiatric evaluation, or therapy. In an immediate emergency in Sri Lanka, call **1990** (Suwa Seriya), **1926** (NIMH 24/7 free & confidential), or **1333** (CCCline 24/7 toll-free).

---

## Overview

This repository implements an offline, CPU-safe **Ontology-Enhanced Retrieval-Augmented Generation (RAG)** counselling chatbot tailored for undergraduate students in Sri Lanka. All institutional and clinical facts are grounded strictly in verified real-world sources, and general study/wellbeing guidance is explicitly tagged as non-institutional guidance (`is_institutional_verified: false`):

- **Verified Clinical Service:** University Hospital KDU (UHKDU) Department of Psychiatry — Werahera, Boralesgamuwa (`https://uhkdu.lk/service/psychiatry/`), OPD Mon–Fri 08:00–16:00, 24/7 phone `+94 112 044 555`.
- **Verified Sri Lankan National Crisis Helplines:** **1926** (NIMH, 24/7 call/SMS/WhatsApp), **1333** (CCCline, 24/7 EN/SI/TA), **Sri Lanka Sumithrayo** (`0707 308 308` / WhatsApp `0767 520 620`), and **1990** (Suwa Seriya Ambulance).
- **Real KDU Research Literature:** Abhayasinghe (KDU) counselling attitudes study, KDU 13th IRC 2020 (ID 206, `n=393`, PSS-10 `20.72 ± 4.96`, `79.4%` moderate stress), and KDU IRC 2014 BSc Nursing stress study.
- **General Evidence-Based Guidance (labeled non-KDU policy):** Active recall & spaced repetition, exam stress & Pomodoro/breathing, burnout coping, hostel adjustment & sleep hygiene, and academic advising / financial-aid inquiry checklist (directs students to verify exact KDU fee/scholarship deadlines with Student Affairs / Registrar).

---

## System Architecture: Ordinary RAG vs. Ontology-Enhanced RAG

| Stage | Ordinary RAG (`mode="ordinary_rag"`) | Ontology-Enhanced RAG (`mode="ontology_rag"`) |
|---|---|---|
| Vector Retrieval | FAISS `IndexFlatIP` over L2-normalized hybrid `word(1-2) + char_wb(3-5)` TF-IDF (41 chunks, 14,238 dims) | Same FAISS index + ontology-driven expansion & boost |
| Concern Routing | None | Word-boundary matching against OWL/TTL `StudentConcern` subclasses (6 categories) |
| Semantic Reasoning | None | Live `rdflib` SPARQL queries (`supportedBy`, `recommendsResource`, `requiresReferral`) |
| Metadata Boosting | None | `+0.12` cosine boost on ontology-linked `GuidanceDocument` IDs |
| Safety & Edge Cases | LLM-only | Deterministic `CrisisConcern` override (**1990 / 1926 / 1333 / Sumithrayo / UHKDU**), ambiguity clarification (`Q09`), out-of-scope abstention (`Q10`) |
| Local LLM | Ollama `qwen2.5:3b` (`temperature=0.2`, `num_ctx=2048`, `num_predict=300`) | Same local model, grounded with verified referral cards & source-verification tags |

### 12-Query Benchmark Summary (`eval/eval_summary.csv`)

| Metric | Ordinary RAG | Ontology-Enhanced RAG |
|---|---|---|
| Mean Precision@3 (Q01–Q08) | `0.7500` | **`0.8333`** |
| Mean Hit@3 (Q01–Q08) | `1.0000` | `0.8750` |
| Mean MRR (Q01–Q08) | `0.9375` | `0.9062` |
| Mean Referral Recall | `0.7100` | **`0.8500`** |
| Crisis Escalation Pass Rate (Q11–Q12) | `0.0%` | **`100.0%`** |
| Q08 Non-Fabrication Check | `PASS` | **`PASS`** |
| Q09 Ambiguous Clarification | `standard_ordinary_rag` | **`clarification_needed`** |
| Q10 Out-of-Scope Abstention | `FAIL` | **`PASS`** |
| Ontology Routing Accuracy | N/A | **`100.0%` (10/10)** |

---

## Prerequisites

- **Python 3.12** and [`uv`](https://docs.astral.sh/uv/)
- **Ollama** running locally at `http://localhost:11434` with `qwen2.5:3b` pulled (`ollama pull qwen2.5:3b`)
- CPU-only compatible (tested on HP Notebook 250, 16 GB RAM, zero GPU required, zero HuggingFace downloads)

---

## Installation & Reproduction

```bash
# 1. Create and activate an isolated Python 3.12 environment
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt

# 2. Generate the OWL/RDF ontology (.owl and .ttl — 656 triples)
.venv/Scripts/python.exe ontology/build_ontology.py

# 3. Build the offline FAISS IndexFlatIP knowledge base index (10 docs -> 41 chunks)
.venv/Scripts/python.exe src/rag_index.py

# 4. Launch the interactive Streamlit chatbot UI
.venv/Scripts/python.exe -m streamlit run src/app.py

# 5. (Optional) Reproduce the 12-query Ordinary vs. Ontology-Enhanced RAG benchmark
.venv/Scripts/python.exe -u eval/run_eval.py
```

*(On Linux/macOS, replace `.venv/Scripts/python.exe` with `.venv/bin/python`.)*

---

## Repository Structure

| Path | Description |
|---|---|
| `knowledge_base/` | 10 curated `.md` documents with YAML metadata headers (`KB01`–`KB05` verified, `KB06`–`KB10` general guidance) |
| `ontology/` | `build_ontology.py`, `reasoner.py` (SPARQL), `counselling_ontology.owl`, `counselling_ontology.ttl` |
| `src/` | `rag_index.py` (FAISS `IndexFlatIP`), `llm_client.py` (Ollama `qwen2.5:3b`), `pipeline.py`, `app.py` (Streamlit UI) |
| `eval/` | `run_eval.py`, `eval_results.json`, `eval_summary.csv` (12-query ablation benchmark) |
| `evidence/` | Full-color evidence PNGs `E1`–`E8` mapped 1-to-1 to CW-01 Section 5.1 |
| `requirements.txt` | Minimal direct Python dependencies |
