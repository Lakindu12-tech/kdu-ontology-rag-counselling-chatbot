# Ontology-Enhanced RAG Counselling Chatbot for Undergraduate Students

- **Module:** `41_CS32082 — Natural Language Processing` (Coursework 01 / CW-01)
- **Student:** PHMLCB Abeyrathne (`D/BSE/24/0018`)
- **Framework:** Nationally Accepted Sri Lankan Institutional & Medical Evidence + Teaching Hospital Psychiatry

> **Disclaimer:** This system provides **preliminary informational support and verified referral guidance only**. It does **not** perform clinical diagnosis, psychiatric evaluation, or psychotherapy. In an immediate emergency in Sri Lanka, call **1990** (Suwa Seriya), **1926** (NIMH 24/7 free & confidential), or **1333** (CCCline 24/7 toll-free).

---

## Overview

This repository implements an offline, CPU-safe **Ontology-Enhanced Retrieval-Augmented Generation (RAG)** counselling chatbot tailored for Sri Lankan undergraduates. The knowledge base is anchored in **nationally accepted Sri Lankan policy, regulatory, and peer-reviewed medical literature** rather than single-institution papers:

### Verified Institutional, Regulatory & Medical Sources (`is_institutional_verified: true`)
1. **Ministry of Health — Directorate of Mental Health (`KB01`):** *National Mental Health Policy of Sri Lanka 2020–2030* (district care network, consultant-led teams, patient privacy and medical confidentiality).
2. **Sri Lankan National Crisis Helplines (`KB02`):** **1990** (Suwa Seriya), **1926** (NIMH 24/7 call/SMS/WhatsApp), **1333** (CCCline 24/7 EN/SI/TA), and **Sri Lanka Sumithrayo** (`0707 308 308` / WhatsApp `0767 520 620`).
3. **UGC Commission Circular No. 934 (`KB03`):** Career Guidance Units (CGUs), school-to-university transition, study skills, time management, stress & conflict coping.
4. **UGC Commission Circular No. 07/2025 (`KB04`):** Student Counsellors, Personal Tutors, anti-ragging/cyber-ragging prevention, confidential reporting, CGEE, and medical/psychiatric referral pathways.
5. **UGC Circular No. 04/2025 & Mahapola Trust Fund (`KB05`):** National bursary eligibility criteria and Mahapola scholarships (Act No. 66 of 1981; Tel `011 268 5011`, Hotline `078 180 0888`, `mahapola@mahapola.lk`). Explicitly instructs students to verify institution-specific fee/deferment deadlines with Student Affairs / Registrar.
6. **Sri Lankan Medical Literature & Teaching Hospital Psychiatry (`KB06`):** *Sri Lanka Journal of Psychiatry* (Vol. 13(1), 2022 — Abayabandara-Herath et al., validated Sinhala/Tamil DASS-21), *Pathirana et al.* (2023, PubMed/NIH, `n=359`: 53.7% stress, 41.8% anxiety, 63.8% depression), and verified hospital psychiatry referral endpoint **UHKDU Department of Psychiatry** (Werahera, Boralesgamuwa; OPD Mon–Fri 08:00–16:00; `+94 112 044 555`; `uhkdu@kdu.ac.lk`; CBT/DBT/ACT).

### General Evidence-Based Guidance (`is_institutional_verified: false`, clearly labeled non-policy)
- `KB07`: Study planning, active recall, and spaced repetition
- `KB08`: Exam stress, Pomodoro time management, and breathing/grounding
- `KB09`: Emotional wellbeing, burnout recognition, and behavioural activation
- `KB10`: University/hostel adjustment and sleep hygiene

---

## System Architecture & 12-Query Benchmark (`eval/eval_summary.csv`)

- **Vector Retrieval:** FAISS `IndexFlatIP` over L2-normalized hybrid `word(1-2) + char_wb(3-5)` TF-IDF (`41` chunks, `15,378` dims)
- **OWL/RDF Ontology:** `http://sl-ug-counselling.lk/ontology#` (`slc:`) — `671` triples, `10` classes, `5` object properties, `10` data properties, `10` `GuidanceDocument`, `13` `SupportResource`, `8` `ReferralService`
- **Local LLM:** Ollama `qwen2.5:3b` (`Q4_K_M`, `temperature=0.2`, `num_ctx=2048`, `num_predict=300`)
- **UI:** Streamlit dark-mode conversational interface (`.streamlit/config.toml`) with dual-mode ablation toggle & Inspector

| Metric | Ordinary RAG | Ontology-Enhanced RAG |
|---|---|---|
| Mean Precision@3 (Q01–Q08) | `0.8750` | **`0.9583`** |
| Mean Hit@3 (Q01–Q08) | `1.0000` | **`1.0000`** |
| Mean MRR (Q01–Q08) | `1.0000` | `0.9375` |
| Mean Referral Recall | `0.5500` | **`0.6667`** |
| Crisis Escalation Pass Rate (Q11–Q12) | `0.0%` | **`100.0%`** |
| Q08 Non-Fabrication (UGC/Mahapola) | `PASS` | **`PASS`** |
| Q09 Ambiguous Clarification | `standard_ordinary_rag` | **`clarification_needed`** |
| Q10 Out-of-Scope Abstention | `FAIL` | **`PASS`** |
| Ontology Routing Accuracy | N/A | **`100.0%` (10/10)** |
| Mean CPU Latency (all 12) | `53.82s` | **`48.05s`** |

---

## Reproduction

```bash
uv venv --python 3.12 .venv
uv pip install --python .venv/Scripts/python.exe -r requirements.txt
ollama pull qwen2.5:3b
.venv/Scripts/python.exe ontology/build_ontology.py
.venv/Scripts/python.exe src/rag_index.py
.venv/Scripts/python.exe -m streamlit run src/app.py
# Optional: reproduce 12-query benchmark
.venv/Scripts/python.exe -u eval/run_eval.py
```
