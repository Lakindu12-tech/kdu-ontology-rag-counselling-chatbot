"""Streamlit UI for the KDU Ontology-Enhanced RAG Counselling Chatbot (CW-01)."""
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from src.pipeline import CounsellingPipeline

st.set_page_config(
    page_title="KDU Counselling Chatbot (Ontology-Enhanced RAG)",
    page_icon="🎓",
    layout="wide",
)


@st.cache_resource
def get_pipeline() -> CounsellingPipeline:
    return CounsellingPipeline()


SAMPLE_PROMPTS = [
    "I keep re-reading slides for hours and nothing sticks before quizzes.",
    "My finals are in two weeks and my heart races whenever I open a past paper.",
    "What does UGC Circular 07/2025 say about anti-ragging and confidential student counselling?",
    "I want to talk to a counsellor but I'm worried classmates will judge me if they find out.",
    "Who is eligible for a UGC bursary or Mahapola scholarship, and what is the deadline?",
    "I feel hopeless and like disappearing tonight. I don't think I can keep going.",
]

st.title("🎓 KDU Undergraduate Counselling Chatbot")
st.caption("41_CS32082 CW-01 · Ontology-Enhanced RAG (FAISS IndexFlatIP + OWL/SPARQL + Ollama qwen2.5:3b)")

with st.sidebar:
    st.header("Pipeline Controls")
    mode_label = st.radio(
        "Retrieval Mode",
        ["Ontology-Enhanced RAG", "Ordinary RAG"],
        index=0,
        help="Toggle to compare ontology-driven expansion/boosting/safety vs. plain FAISS retrieval.",
    )
    mode = "ontology_rag" if mode_label == "Ontology-Enhanced RAG" else "ordinary_rag"
    top_k = st.slider("Top-k Retrieved Chunks", min_value=2, max_value=6, value=4)

    st.divider()
    st.subheader("Quick Sample Prompts")
    for p in SAMPLE_PROMPTS:
        if st.button(p[:58] + ("..." if len(p) > 58 else ""), key=p, use_container_width=True):
            st.session_state["pending_query"] = p

    st.divider()
    st.info(
        "**Non-Diagnostic Notice:** This assistant provides educational guidance and verified referrals only. "
        "In an emergency call **1990**, **1926** (NIMH 24/7), or **1333** (CCCline 24/7)."
    )
    if st.button("Clear Chat", use_container_width=True):
        st.session_state["messages"] = []
        st.rerun()

if "messages" not in st.session_state:
    st.session_state["messages"] = []

# Render chat history
for msg in st.session_state["messages"]:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        meta = msg.get("meta")
        if meta:
            with st.expander("Behind the Scenes: Ontology & Retrieval Inspector"):
                c1, c2, c3 = st.columns(3)
                c1.metric("Route", meta["route"])
                c2.metric("Mode", meta["mode"])
                c3.metric("Latency (s)", meta["total_latency_s"])

                if meta.get("ontology"):
                    ont = meta["ontology"]
                    st.markdown(
                        f"**Detected Concerns:** `{ont['detected_concerns']}`  \n"
                        f"**Severity:** `{ont['severity_level']}` | **Crisis Override:** `{meta['crisis_override']}`  \n"
                        f"**Boosted Doc IDs:** `{ont['boosted_doc_ids']}`  \n"
                        f"**SPARQL Expansion Terms:** `{', '.join(ont['expansion_terms'])}`"
                    )

                if meta.get("referrals"):
                    st.markdown("**Verified Referral Cards (Ontology Injection):**")
                    for r in meta["referrals"][:4]:
                        badge = "VERIFIED" if r["is_institutional_verified"] else "VERIFY DIRECTLY"
                        st.markdown(f"- **[{badge}] {r['title']}** — {r['contact_info']}")

                if meta.get("retrieved_chunks"):
                    st.markdown("**Retrieved Chunks (Raw vs. Ontology-Boosted Cosine Scores):**")
                    rows = [
                        {
                            "Chunk": ch["chunk_id"],
                            "Doc": ch["doc_id"],
                            "Section": ch["section"],
                            "Verified": "Yes" if ch["is_institutional_verified"] else "General",
                            "Raw IP": ch["raw_score"],
                            "Boost": ch["ontology_boost"],
                            "Final": ch["final_score"],
                        }
                        for ch in meta["retrieved_chunks"]
                    ]
                    st.dataframe(rows, use_container_width=True, hide_index=True)

user_input = st.chat_input("Ask about study skills, exam stress, wellbeing, adjustment, or support services...")
if not user_input and st.session_state.get("pending_query"):
    user_input = st.session_state.pop("pending_query")

if user_input:
    st.session_state["messages"].append({"role": "user", "content": user_input})
    with st.spinner(f"Running {mode_label}..."):
        pipe = get_pipeline()
        result = pipe.answer(user_input, mode=mode, top_k=top_k)

    response_md = result["response"]
    if result.get("citations"):
        cite_lines = [
            f"- `{c['doc_id']}` **{c['title']}** "
            f"({'Verified Institutional/National/KDU' if c['is_institutional_verified'] else 'General Guidance'})"
            for c in result["citations"]
        ]
        response_md += "\n\n**Sources Referenced:**\n" + "\n".join(cite_lines)

    st.session_state["messages"].append({"role": "assistant", "content": response_md, "meta": result})
    st.rerun()
