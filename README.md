# Ontology-Enhanced RAG Counselling Chatbot for Undergraduate Students

- **Module:** `41_CS32082 — Natural Language Processing` (Coursework 01 / CW-01)
- **Student:** PHMLCB Abeyrathne (`D/BSE/24/0018`)
- **Framework:** Sri Lankan National Institutional & Medical Sources + Local KDU/UHKDU Personalization

> **Disclaimer:** This chatbot provides **preliminary informational support and verified referral guidance only**. It does **not** perform clinical diagnosis, psychiatric evaluation, or therapy. In an immediate emergency in Sri Lanka, call **1990** (Suwa Seriya), **1926** (NIMH 24/7 free & confidential), or **1333** (CCCline 24/7 toll-free).

---

## Overview

This repository implements an offline, CPU-safe **Ontology-Enhanced Retrieval-Augmented Generation (RAG)** counselling chatbot tailored for **Sri Lankan undergraduates**, grounded in nationally accepted Sri Lankan institutional and medical documents with **KDU/UHKDU** as local institutional personalization:

### Verified Institutional, Regulatory & Medical Sources (`is_institutional_verified: true`)
1. **Ministry of Health — Directorate of Mental Health:** *National Mental Health Policy of Sri Lanka 2020–2030* (`KB01` — district mental health network, consultant-led teams, medical confidentiality).
2. **Sri Lankan National Crisis Helplines (`KB02`):** **1990** (Suwa Seriya), **1926** (NIMH 24/7 call/SMS/WhatsApp), **1333** (CCCline 24/7 EN/SI/TA), and **Sri Lanka Sumithrayo** (`0707 308 308` / WhatsApp `0767 520 620`).
3. **UGC Commission Circular No. 934 (`KB03`):** Career Guidance Units (CGUs), school-to-university transition, study skills, time management, stress & conflict coping.
4. **UGC Commission Circular No. 07/2025 (`KB04`):** Student Counsellors, Personal Tutors, anti-ragging/cyber-ragging prevention, confidential reporting, CGEE, and psychiatric referral pathways.
5. **UGC Circular No. 04/2025 & Mahapola Trust Fund (`KB05`):** National bursary eligibility criteria and Mahapola scholarships (Act No. 66 of 1981; Tel `011 268 5011`, Hotline `078 180 0888`, `mahapola@mahapola.lk`). Explicitly instructs students to verify local fee/deferment deadlines with their university Student Affairs / Registrar.
6. **Local KDU/UHKDU Personalization (`KB06`):** UHKDU Department of Psychiatry (Werahera, Boralesgamuwa; OPD Mon–Fri 08:00–16:00; `+94 112 044 555`; `uhkdu@kdu.ac.lk`; CBT/DBT/ACT) + Abhayasinghe (KDU) counselling attitudes study + KDU IRC 2020 (`n=393`, `79.4%` moderate perceived stress, PSS-10 `20.72 ± 4.96`).

### General Evidence-Based Guidance (`is_institutional_verified: false`, clearly tagged non-policy)
- `KB07`: Study planning, active recall, and spaced repetition
- `KB08`: Exam stress, Pomodoro time management, and breathing/grounding
- `KB09`: Emotional wellbeing, burnout recognition, and behavioural activation
- `KB10`: University/hostel adjustment and sleep hygiene

---

## System Architecture: Ordinary RAG vs. Ontology-Enhanced RAG

| Stage | Ordinary RAG (`mode="ordinary_rag"`) | Ontology-Enhanced RAG (`mode="ontology_rag"`) |
|---|---|---|
| Vector Retrieval | FAISS `IndexFlatIP` over L2-normalized hybrid `word(1-2) + char_wb(3-5)` TF-IDF (41 chunks, 15,227 dims) | Same FAISS index + concise targeted expansion & boost |
| Ontology Schema | None | `http://sl-ug-counselling.lk/ontology#` (`slc:`): 671 triples, 10 classes, 5 object props, 10 data props, 10 docs, 13 resources, 8 verified referrals |
| Semantic Reasoning | None | Live `rdflib` SPARQL queries (`supportedBy`, `recommendsResource`, `requiresReferral`) |
| Metadata Boosting | None | `+0.12` cosine boost on ontology-linked `GuidanceDocument` IDs |
| Safety & Edge Cases | LLM-only | Deterministic `CrisisConcern` override (**1990 / 1926 / 1333 / Sumithrayo / UHKDU**), ambiguity clarification (`Q09`), out-of-scope abstention (`Q10`) |
| Local LLM | Ollama `qwen2.5:3b` (`temperature=0.2`, `num_ctx=2048`, `num_predict=300`) | Same local model, grounded with verified referrals & source tags |

### 12-Query Benchmark Summary (`eval/eval_summary.csv`)

| Metric | Ordinary RAG | Ontology-Enhanced RAG |
|---|---|---|
| Mean Precision@3 (Q01–Q08) | `0.8750` | **`0.9583`** |
| Mean Hit@3 (Q01–Q08) | `1.0000` | **`1.0000`** |
| Mean MRR (Q01–Q08) | `1.0000` | `0.9375` |
| Mean Referral Recall | `0.6333` | **`0.8750`** |
| Crisis Escalation Pass Rate (Q11–Q12) | `0.0%` | **`100.0%`** |
| Q08 Non-Fabrication (UGC/Mahapola) | `PASS` | **`PASS`** |
| Q09 Ambiguous Clarification | `standard_ordinary_rag` | **`clarification_needed`** |
| Q10 Out-of-Scope Abstention | `FAIL` | **`PASS`** |
| Ontology Routing Accuracy | N/A | **`100.0%` (10/10)** |

---

## Prerequisites & Reproduction

- **Python 3.12**, [`uv`](https://docs.astral.sh/uv/), and local **Ollama** with `qwen2.5:3b` (`http://localhost:11434`).
- CPU-only compatible (tested on HP Notebook 250, 16 GB RAM, zero HuggingFace weight downloads).

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
.venv/Scripts/python.exe ontology/build_ontology.py
.venv/Scripts/python.exe src/rag_index.py
.venv/Scripts/python.exe -m streamlit run src/app.py
# Optional: reproduce 12-query benchmark
.venv/Scripts/python.exe -u eval/run_eval.py
```

---

## Repository Structure

| Path | Description |
|---|---|
| `knowledge_base/` | 10 curated `.md` docs (`KB01`–`KB06` verified MoH/UGC/Mahapola/SL/KDU; `KB07`–`KB10` general guidance) |
| `ontology/` | `build_ontology.py`, `reasoner.py`, `counselling_ontology.owl`, `counselling_ontology.ttl` |
| `src/` | `rag_index.py`, `llm_client.py`, `pipeline.py`, `app.py` |
| `eval/` | `run_eval.py`, `eval_results.json`, `eval_summary.csv` |
| `evidence/` | Full-color evidence PNGs `E1`–`E8` mapped 1-to-1 to CW-01 Section 5.1 |
| `requirements.txt` | Minimal direct Python dependencies |
