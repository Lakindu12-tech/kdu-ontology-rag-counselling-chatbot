"""Document ingestion, section-aware chunking, hybrid TF-IDF + FAISS IndexFlatIP.

Run: .venv\\Scripts\\python.exe src/rag_index.py
"""
from __future__ import annotations

import json
import pickle
import re
import time
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import faiss
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import FeatureUnion
from sklearn.preprocessing import normalize

ROOT_DIR = Path(__file__).resolve().parent.parent
KB_DIR = ROOT_DIR / "knowledge_base"
INDEX_DIR = Path(__file__).resolve().parent / "index_store"
FAISS_FILE = INDEX_DIR / "kb.faiss"
VEC_FILE = INDEX_DIR / "vectorizer.pkl"
META_FILE = INDEX_DIR / "chunks.json"


@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    filename: str
    title: str
    section: str
    category: str
    is_institutional_verified: bool
    source_type: str
    source: str
    text: str


def parse_frontmatter(raw: str) -> tuple[dict[str, str], str]:
    """Parse minimal YAML frontmatter (key: value) without extra dependencies."""
    if not raw.startswith("---"):
        return {}, raw
    parts = raw.split("---", 2)
    if len(parts) < 3:
        return {}, raw
    meta: dict[str, str] = {}
    for line in parts[1].splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue
        k, v = line.split(":", 1)
        meta[k.strip()] = v.strip()
    return meta, parts[2].strip()


def split_sections(body: str) -> list[tuple[str, str]]:
    """Split Markdown body by '##' headings preserving section titles."""
    sections: list[tuple[str, str]] = []
    current_heading = "Overview"
    buf: list[str] = []
    for line in body.splitlines():
        m = re.match(r"^##\s+(.+)$", line.strip())
        if m:
            content = "\n".join(buf).strip()
            if content:
                sections.append((current_heading, content))
            current_heading = m.group(1).strip()
            buf = []
        else:
            buf.append(line)
    tail = "\n".join(buf).strip()
    if tail:
        sections.append((current_heading, tail))
    return sections


def chunk_section(text: str, max_words: int = 110, overlap_words: int = 20) -> list[str]:
    """Keep crisp section chunks; split long sections with word overlap."""
    words = text.split()
    if len(words) <= max_words:
        return [text]
    chunks: list[str] = []
    step = max(1, max_words - overlap_words)
    for start in range(0, len(words), step):
        piece = " ".join(words[start:start + max_words])
        chunks.append(piece)
        if start + max_words >= len(words):
            break
    return chunks


def load_kb_chunks(kb_dir: Path = KB_DIR) -> tuple[int, list[Chunk]]:
    md_files = sorted(kb_dir.glob("*.md"))
    all_chunks: list[Chunk] = []
    for fpath in md_files:
        raw = fpath.read_text(encoding="utf-8")
        meta, body = parse_frontmatter(raw)
        doc_id = meta.get("doc_id", fpath.stem)
        title = meta.get("title", fpath.stem)
        category = meta.get("category", "General")
        verified = meta.get("is_institutional_verified", "false").lower() == "true"
        source_type = meta.get("source_type", "General Guidance")
        source = meta.get("source", fpath.name)

        c_idx = 0
        for heading, sec_text in split_sections(body):
            for piece in chunk_section(sec_text):
                c_idx += 1
                all_chunks.append(
                    Chunk(
                        chunk_id=f"{doc_id}_C{c_idx:02d}",
                        doc_id=doc_id,
                        filename=fpath.name,
                        title=title,
                        section=heading,
                        category=category,
                        is_institutional_verified=verified,
                        source_type=source_type,
                        source=source,
                        text=f"{title} — {heading}: {piece}",
                    )
                )
    return len(md_files), all_chunks


def build_vectorizer() -> FeatureUnion:
    return FeatureUnion([
        ("word", TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")),
        ("char", TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), sublinear_tf=True)),
    ])


def build_and_save_index(kb_dir: Path = KB_DIR, index_dir: Path = INDEX_DIR) -> dict[str, Any]:
    t0 = time.perf_counter()
    n_docs, chunks = load_kb_chunks(kb_dir)
    texts = [c.text for c in chunks]

    vectorizer = build_vectorizer()
    sparse_mat = vectorizer.fit_transform(texts)
    dense_vec = sparse_mat.astype(np.float32).toarray()
    dense_vec = normalize(dense_vec, norm="l2", axis=1).astype(np.float32)

    dim = dense_vec.shape[1]
    index = faiss.IndexFlatIP(dim)
    index.add(dense_vec)

    index_dir.mkdir(parents=True, exist_ok=True)
    faiss.write_index(index, str(index_dir / "kb.faiss"))
    with open(index_dir / "vectorizer.pkl", "wb") as f:
        pickle.dump(vectorizer, f)
    with open(index_dir / "chunks.json", "w", encoding="utf-8") as f:
        json.dump([asdict(c) for c in chunks], f, indent=2, ensure_ascii=False)

    elapsed = time.perf_counter() - t0
    stats = {
        "documents": n_docs,
        "chunks": len(chunks),
        "vector_dim": int(dim),
        "build_time_s": round(elapsed, 3),
        "index_dir": str(index_dir),
    }
    return stats


class RAGIndex:
    """Loads persisted FAISS IndexFlatIP + hybrid TF-IDF vectorizer for fast CPU search."""

    def __init__(self, index_dir: Path = INDEX_DIR) -> None:
        if not (index_dir / "kb.faiss").exists():
            build_and_save_index(KB_DIR, index_dir)
        self.index = faiss.read_index(str(index_dir / "kb.faiss"))
        with open(index_dir / "vectorizer.pkl", "rb") as f:
            self.vectorizer = pickle.load(f)
        with open(index_dir / "chunks.json", "r", encoding="utf-8") as f:
            self.chunks: list[dict[str, Any]] = json.load(f)

    def _embed_query(self, text: str) -> np.ndarray:
        vec = self.vectorizer.transform([text]).astype(np.float32).toarray()
        vec = normalize(vec, norm="l2", axis=1).astype(np.float32)
        return vec

    def search(
        self,
        query: str,
        top_k: int = 4,
        boosted_doc_ids: list[str] | None = None,
        boost_amount: float = 0.12,
    ) -> list[dict[str, Any]]:
        q_vec = self._embed_query(query)
        k_search = len(self.chunks) if boosted_doc_ids else min(top_k, len(self.chunks))
        scores, indices = self.index.search(q_vec, k_search)

        boost_set = set(boosted_doc_ids or [])
        results: list[dict[str, Any]] = []
        for raw_score, idx in zip(scores[0], indices[0]):
            if idx < 0:
                continue
            chunk = self.chunks[int(idx)]
            raw_s = float(raw_score)
            bonus = boost_amount if chunk["doc_id"] in boost_set else 0.0
            results.append({
                **chunk,
                "raw_score": round(raw_s, 4),
                "ontology_boost": round(bonus, 4),
                "final_score": round(raw_s + bonus, 4),
            })

        results.sort(key=lambda r: r["final_score"], reverse=True)
        return results[:top_k]


if __name__ == "__main__":
    s = build_and_save_index()
    print(f"RAG Index Built -> docs={s['documents']}, chunks={s['chunks']}, dim={s['vector_dim']}, time={s['build_time_s']}s")
    print(f"Saved at: {s['index_dir']}")
