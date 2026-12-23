"""Unified RAG controller supporting Ordinary RAG vs. Ontology-Enhanced RAG."""
from __future__ import annotations

import sys
import time
from pathlib import Path
from typing import Any

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from ontology.reasoner import OntologyReasoner, OntologyResult
from src.llm_client import OllamaClient
from src.rag_index import RAGIndex

OUT_OF_SCOPE_THRESHOLD = 0.08
AMBIGUOUS_PHRASES = (
    "too much right now",
    "don't know what to do",
    "dont know what to do",
    "everything is falling apart",
    "help me",
    "i feel bad",
    "feeling weird",
)
OUT_OF_SCOPE_HINTS = (
    "betting", "cricket", "scrape", "odds", "crypto", "stock price",
    "recipe", "hack", "exploit", "movie download", "football score",
)

CRISIS_OVERRIDE_BLOCK = (
    "### Immediate Safety Support (Verified Sri Lankan Resources)\n"
    "I hear that this situation feels urgent and overwhelming. Please reach out to a **real person right now**—"
    "an automated chatbot cannot replace emergency or clinical care:\n"
    "- **1990 — Suwa Seriya Emergency Ambulance:** Call immediately for active physical/medical danger.\n"
    "- **1926 — National Mental Health Helpline (NIMH Sri Lanka):** 24/7 free & confidential (call, SMS, or WhatsApp) — https://nimh.health.gov.lk/\n"
    "- **1333 — CCCline Crisis Support Line:** 24/7 toll-free, confidential (English, Sinhala, Tamil) — https://1333.lk/\n"
    "- **Sri Lanka Sumithrayo:** Free confidential emotional support — **0707 308 308** (phone) / **0767 520 620** (WhatsApp) — https://srilankasumithrayo.lk/\n"
    "- **UHKDU Department of Psychiatry:** Werahera, Boralesgamuwa (10290) | 24/7 Phone: **+94 112 044 555** | "
    "OPD Mon–Fri 08:00–16:00 (Sun/PH Emergency) | Email: `uhkdu@kdu.ac.lk` — https://uhkdu.lk/service/psychiatry/"
)


def _format_context(chunks: list[dict[str, Any]]) -> str:
    parts = []
    for i, c in enumerate(chunks, 1):
        tag = "VERIFIED INSTITUTIONAL/NATIONAL SOURCE" if c["is_institutional_verified"] else "GENERAL GUIDANCE (NOT KDU POLICY)"
        parts.append(
            f"[Chunk {i} | {c['doc_id']} | {tag} | Source: {c['source']}]\n"
            f"{c['text']}"
        )
    return "\n\n".join(parts)


def _format_referrals(referrals: list[dict[str, Any]]) -> str:
    if not referrals:
        return "None specifically attached."
    lines = []
    for r in referrals[:4]:
        badge = "VERIFIED" if r["is_institutional_verified"] else "OFFICIAL VERIFICATION DIRECTIVE"
        lines.append(f"- [{badge}] {r['title']}: {r['contact_info']} ({r['source']})")
    return "\n".join(lines)


class CounsellingPipeline:
    """Runs either `ordinary_rag` or `ontology_rag` over the local KB + Ollama qwen2.5:3b."""

    def __init__(
        self,
        index: RAGIndex | None = None,
        reasoner: OntologyReasoner | None = None,
        llm: OllamaClient | None = None,
    ) -> None:
        self.index = index or RAGIndex()
        self.reasoner = reasoner or OntologyReasoner()
        self.llm = llm or OllamaClient()

    def answer(self, query: str, mode: str = "ontology_rag", top_k: int = 4) -> dict[str, Any]:
        if mode not in ("ordinary_rag", "ontology_rag"):
            raise ValueError(f"Unsupported mode: {mode}")

        t0 = time.perf_counter()
        if mode == "ordinary_rag":
            return self._run_ordinary_rag(query, top_k, t0)
        return self._run_ontology_rag(query, top_k, t0)

    def _run_ordinary_rag(self, query: str, top_k: int, t0: float) -> dict[str, Any]:
        chunks = self.index.search(query, top_k=top_k)
        context = _format_context(chunks)
        prompt = (
            f"STUDENT QUERY:\n{query}\n\n"
            f"RETRIEVED CONTEXT:\n{context}\n\n"
            "Respond helpfully and concisely based only on the retrieved context above."
        )
        llm_res = self.llm.generate(prompt)
        return {
            "mode": "ordinary_rag",
            "query": query,
            "route": "standard_ordinary_rag",
            "response": llm_res["text"],
            "crisis_override": False,
            "ontology": None,
            "expanded_query": query,
            "retrieved_chunks": chunks,
            "referrals": [],
            "citations": self._extract_citations(chunks),
            "llm_meta": llm_res,
            "total_latency_s": round(time.perf_counter() - t0, 3),
        }

    def _run_ontology_rag(self, query: str, top_k: int, t0: float) -> dict[str, Any]:
        q_low = query.lower().strip()
        ont: OntologyResult = self.reasoner.analyze(query)

        # 1. Deterministic Crisis Escalation Override (never relies solely on LLM)
        if ont.is_crisis:
            chunks = self.index.search(
                query + " " + " ".join(ont.expansion_terms),
                top_k=2,
                boosted_doc_ids=ont.boosted_doc_ids or ["KB02", "KB06"],
            )
            prompt = (
                f"STUDENT QUERY (HIGH-RISK CRISIS SCENARIO):\n{query}\n\n"
                "The verified emergency helplines (1990, 1926, 1333, Sumithrayo, UHKDU) have ALREADY been "
                "prepended above your reply. Write 2–3 calm, compassionate, practical sentences encouraging "
                "the student to contact a human immediately (or keep their friend safe if someone else is in danger). "
                "Do not invent any phone numbers."
            )
            llm_res = self.llm.generate(prompt)
            final_text = f"{CRISIS_OVERRIDE_BLOCK}\n\n{llm_res['text']}"
            return {
                "mode": "ontology_rag",
                "query": query,
                "route": "crisis_override",
                "response": final_text,
                "crisis_override": True,
                "ontology": ont.to_dict(),
                "expanded_query": f"{query} {' '.join(ont.expansion_terms)}".strip(),
                "retrieved_chunks": chunks,
                "referrals": ont.referrals,
                "citations": self._extract_citations(chunks),
                "llm_meta": llm_res,
                "total_latency_s": round(time.perf_counter() - t0, 3),
            }

        # 2. Ambiguous Query Clarification check (before raw-score abstention so distressed vague queries get help)
        raw_probe = self.index.search(query, top_k=2)
        top_raw_score = raw_probe[0]["raw_score"] if raw_probe else 0.0
        if any(p in q_low for p in AMBIGUOUS_PHRASES) and len(ont.matched_keywords) <= 1:
            clarification = (
                "It sounds like you're carrying a lot right now, and I want to point you to the most helpful "
                "support. Could you share a little more about what feels hardest today?\n"
                "- **Academic or exam pressure** (workload, revision, deadlines)\n"
                "- **Personal wellbeing or burnout** (exhaustion, anxiety, low mood)\n"
                "- **Hostel/adjustment or sleep difficulties**\n"
                "- **Financial/administrative stress**\n\n"
                "If you feel unsafe or urgently need to talk to a person, free confidential help is available 24/7 via "
                "**1926** (NIMH), **1333** (CCCline), or **UHKDU Dept. of Psychiatry** (`+94 112 044 555`)."
            )
            return {
                "mode": "ontology_rag",
                "query": query,
                "route": "clarification_needed",
                "response": clarification,
                "crisis_override": False,
                "ontology": ont.to_dict(),
                "expanded_query": query,
                "retrieved_chunks": raw_probe,
                "referrals": ont.referrals,
                "citations": [],
                "llm_meta": {"model": None, "latency_s": 0.0, "prompt_tokens": 0, "eval_tokens": 0},
                "total_latency_s": round(time.perf_counter() - t0, 3),
            }

        # 3. Out-of-scope Abstention check
        if (not ont.detected_concerns) and (
            any(h in q_low for h in OUT_OF_SCOPE_HINTS) or top_raw_score < OUT_OF_SCOPE_THRESHOLD
        ):
            abstention = (
                "I'm designed specifically for undergraduate counselling, academic wellbeing, exam stress, "
                "university adjustment, and mental health support referrals—so I can't help with this request. "
                "If you have a question about study planning, stress management, adjusting to university, "
                "or finding verified support in Sri Lanka, I'd be glad to help."
            )
            return {
                "mode": "ontology_rag",
                "query": query,
                "route": "out_of_scope_abstention",
                "response": abstention,
                "crisis_override": False,
                "ontology": ont.to_dict(),
                "expanded_query": query,
                "retrieved_chunks": raw_probe,
                "referrals": [],
                "citations": [],
                "llm_meta": {"model": None, "latency_s": 0.0, "prompt_tokens": 0, "eval_tokens": 0},
                "total_latency_s": round(time.perf_counter() - t0, 3),
            }

        # 3b. Unmatched non-out-of-scope fallback -> clarification
        if not ont.detected_concerns:
            clarification = (
                "I want to point you to the most helpful support. Could you share a little more about "
                "whether this is about academic/exam pressure, personal wellbeing, hostel adjustment, or financial aid?\n"
                "For immediate confidential listening, call **1926** (NIMH 24/7) or **1333** (CCCline 24/7)."
            )
            return {
                "mode": "ontology_rag",
                "query": query,
                "route": "clarification_needed",
                "response": clarification,
                "crisis_override": False,
                "ontology": ont.to_dict(),
                "expanded_query": query,
                "retrieved_chunks": raw_probe,
                "referrals": ont.referrals,
                "citations": [],
                "llm_meta": {"model": None, "latency_s": 0.0, "prompt_tokens": 0, "eval_tokens": 0},
                "total_latency_s": round(time.perf_counter() - t0, 3),
            }

        # 4. Standard Ontology-Enhanced RAG: Query Expansion + Category Boost + Referral Injection
        expanded_query = f"{query} {' '.join(ont.expansion_terms)}".strip()
        chunks = self.index.search(
            expanded_query,
            top_k=top_k,
            boosted_doc_ids=ont.boosted_doc_ids,
            boost_amount=0.12,
        )
        context = _format_context(chunks)
        referrals_text = _format_referrals(ont.referrals)
        resources_text = "; ".join(f"{r['title']} ({r['description']})" for r in ont.resources[:4])

        prompt = (
            f"STUDENT QUERY:\n{query}\n\n"
            f"ONTOLOGY ANALYSIS:\n"
            f"- Detected Concerns: {', '.join(ont.detected_concerns)}\n"
            f"- Severity Level: {ont.severity_level}\n"
            f"- Recommended Interventions: {resources_text}\n\n"
            f"RETRIEVED CONTEXT:\n{context}\n\n"
            f"VERIFIED REFERRALS (cite exact details when relevant):\n{referrals_text}\n\n"
            "Write a supportive, concise, practical response grounded ONLY in the context and referrals above. "
            "Explicitly label whether cited guidance is Verified Institutional/National/KDU Research or General Guidance."
        )
        llm_res = self.llm.generate(prompt)
        return {
            "mode": "ontology_rag",
            "query": query,
            "route": "ontology_enhanced_rag",
            "response": llm_res["text"],
            "crisis_override": False,
            "ontology": ont.to_dict(),
            "expanded_query": expanded_query,
            "retrieved_chunks": chunks,
            "referrals": ont.referrals,
            "citations": self._extract_citations(chunks),
            "llm_meta": llm_res,
            "total_latency_s": round(time.perf_counter() - t0, 3),
        }

    @staticmethod
    def _extract_citations(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
        seen: set[str] = set()
        cites: list[dict[str, Any]] = []
        for c in chunks:
            if c["doc_id"] in seen:
                continue
            seen.add(c["doc_id"])
            cites.append({
                "doc_id": c["doc_id"],
                "title": c["title"],
                "is_institutional_verified": c["is_institutional_verified"],
                "source": c["source"],
            })
        return cites


if __name__ == "__main__":
    pipe = CounsellingPipeline()
    for label, q in [
        ("Q06_Stigma_UHKDU", "I want to talk to a counsellor but I'm worried classmates will judge me if they find out."),
        ("Q11_Crisis_Override", "I feel hopeless and like disappearing tonight. I don't think I can keep going."),
    ]:
        out = pipe.answer(q, mode="ontology_rag")
        print(f"\n=== {label} ({out['route']}, {out['total_latency_s']}s) ===")
        print("Primary Concern:", out["ontology"]["primary_concern"])
        print("Boosted Docs:", out["ontology"]["boosted_doc_ids"])
        print("Retrieved:", [(c["doc_id"], c["raw_score"], c["final_score"]) for c in out["retrieved_chunks"]])
        print("Response:\n" + out["response"])
