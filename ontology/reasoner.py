"""SPARQL-driven ontology reasoner and router (Sri Lankan UG Counselling Ontology)."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any
from rdflib import Graph, Namespace

BASE_IRI = "http://sl-ug-counselling.lk/ontology#"
SLC = Namespace(BASE_IRI)
ONTOLOGY_DIR = Path(__file__).resolve().parent
TTL_PATH = ONTOLOGY_DIR / "counselling_ontology.ttl"
OWL_PATH = ONTOLOGY_DIR / "counselling_ontology.owl"

SEVERITY_RANK = {"low": 1, "moderate": 2, "high": 3, "critical": 4}
MAX_EXPANSION_TERMS = 4


@dataclass
class OntologyResult:
    detected_concerns: list[str] = field(default_factory=list)
    primary_concern: str | None = None
    severity_level: str = "low"
    is_crisis: bool = False
    matched_keywords: list[str] = field(default_factory=list)
    expansion_terms: list[str] = field(default_factory=list)
    boosted_doc_ids: list[str] = field(default_factory=list)
    resources: list[dict[str, Any]] = field(default_factory=list)
    referrals: list[dict[str, Any]] = field(default_factory=list)
    sparql_queries_run: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "detected_concerns": self.detected_concerns,
            "primary_concern": self.primary_concern,
            "severity_level": self.severity_level,
            "is_crisis": self.is_crisis,
            "matched_keywords": self.matched_keywords,
            "expansion_terms": self.expansion_terms,
            "boosted_doc_ids": self.boosted_doc_ids,
            "resources": self.resources,
            "referrals": self.referrals,
            "sparql_queries_run": self.sparql_queries_run,
        }


class OntologyReasoner:
    """Loads OWL/TTL graph and runs live SPARQL queries for routing & targeted enrichment."""

    def __init__(self, ontology_path: Path | None = None) -> None:
        self.graph = Graph()
        path = ontology_path or (TTL_PATH if TTL_PATH.exists() else OWL_PATH)
        fmt = "turtle" if path.suffix.lower() == ".ttl" else "xml"
        self.graph.parse(str(path), format=fmt)
        self.graph.bind("slc", SLC)
        self.ontology_path = path
        self._concern_keywords = self._load_concern_keywords_via_sparql()

    def _load_concern_keywords_via_sparql(self) -> dict[str, dict[str, Any]]:
        q = """
        PREFIX slc: <http://sl-ug-counselling.lk/ontology#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?profile ?concernClass ?severity ?kw WHERE {
            ?concernClass rdfs:subClassOf slc:StudentConcern .
            ?profile a ?concernClass ;
                     slc:severityLevel ?severity ;
                     slc:keyword ?kw .
        }
        """
        data: dict[str, dict[str, Any]] = {}
        for row in self.graph.query(q):
            cls_name = str(row.concernClass).split("#")[-1]
            entry = data.setdefault(
                cls_name,
                {"profile": str(row.profile), "severity": str(row.severity), "keywords": []},
            )
            entry["keywords"].append(str(row.kw).lower())
        return data

    def analyze(self, query: str) -> OntologyResult:
        q_low = query.lower()
        scores: dict[str, int] = {}
        matched_kws: list[str] = []

        for cls_name, info in self._concern_keywords.items():
            hits = [kw for kw in info["keywords"] if re.search(rf"\b{re.escape(kw)}\b", q_low)]
            if hits:
                weight = sum(2 if " " in h else 1 for h in hits)
                if cls_name == "CrisisConcern":
                    weight += 10
                scores[cls_name] = weight
                matched_kws.extend(hits)

        if not scores:
            return OntologyResult(matched_keywords=[])

        ordered = sorted(
            scores.items(),
            key=lambda kv: (
                1 if kv[0] == "CrisisConcern" else 0,
                kv[1],
                SEVERITY_RANK.get(self._concern_keywords[kv[0]]["severity"], 0),
            ),
            reverse=True,
        )
        detected = [c for c, _ in ordered]
        primary = detected[0]
        max_sev = max(
            (self._concern_keywords[c]["severity"] for c in detected),
            key=lambda s: SEVERITY_RANK.get(s, 0),
        )
        is_crisis = "CrisisConcern" in detected or max_sev == "critical"

        values_clause = " ".join(f"slc:{c}" for c in detected)

        # 1. SPARQL: supportedBy GuidanceDocuments
        q_docs = f"""
        PREFIX slc: <http://sl-ug-counselling.lk/ontology#>
        SELECT DISTINCT ?docId ?title ?verified WHERE {{
            VALUES ?cClass {{ {values_clause} }}
            ?profile a ?cClass ;
                     slc:supportedBy ?doc .
            ?doc slc:docId ?docId ;
                 slc:resourceTitle ?title ;
                 slc:isInstitutionalVerified ?verified .
        }} ORDER BY ?docId
        """
        boosted_docs: list[str] = []
        for row in self.graph.query(q_docs):
            did = str(row.docId)
            if did not in boosted_docs:
                boosted_docs.append(did)

        # 2. SPARQL: recommendsResource SupportResources & concise targeted expansion terms
        # Only pull from primary concern (avoids cross-domain term dilution like Q04)
        q_res = f"""
        PREFIX slc: <http://sl-ug-counselling.lk/ontology#>
        SELECT DISTINCT ?title ?desc ?kw WHERE {{
            ?profile a slc:{primary} ;
                     slc:recommendsResource ?res .
            ?res slc:resourceTitle ?title ;
                 slc:description ?desc ;
                 slc:keyword ?kw .
        }}
        """
        resources: list[dict[str, Any]] = []
        scored_terms: list[tuple[int, str]] = []
        seen_res: set[str] = set()
        seen_tok: set[str] = set()
        for row in self.graph.query(q_res):
            title = str(row.title)
            kw_str = str(row.kw).lower()
            if title not in seen_res:
                seen_res.add(title)
                resources.append({"title": title, "description": str(row.desc)})
            # Prioritize resources whose keyword tokens overlap the user query
            overlap = sum(1 for tok in kw_str.split() if tok in q_low)
            for tok in kw_str.split():
                if tok not in seen_tok and tok not in q_low:
                    seen_tok.add(tok)
                    scored_terms.append((overlap, tok))

        # Keep expansion strictly concise (2–4 targeted terms) to prevent vector dilution
        scored_terms.sort(key=lambda pair: pair[0], reverse=True)
        # Skip adding unrelated coping terms on pure research/policy/circular queries
        is_policy_or_research = any(
            w in q_low for w in ("circular", "policy", "research", "study", "ugc", "moh", "act no")
        )
        if is_policy_or_research:
            exp_terms = [tok for ov, tok in scored_terms if ov > 0][:MAX_EXPANSION_TERMS]
        else:
            exp_terms = [tok for _, tok in scored_terms[:MAX_EXPANSION_TERMS]]

        # 3. SPARQL: requiresReferral ReferralServices
        q_ref = f"""
        PREFIX slc: <http://sl-ug-counselling.lk/ontology#>
        SELECT DISTINCT ?title ?desc ?contact ?source ?elig ?sev ?verified WHERE {{
            VALUES ?cClass {{ {values_clause} }}
            ?profile a ?cClass ;
                     slc:requiresReferral ?ref .
            ?ref slc:resourceTitle ?title ;
                 slc:description ?desc ;
                 slc:contactInfo ?contact ;
                 slc:source ?source ;
                 slc:eligibility ?elig ;
                 slc:severityLevel ?sev ;
                 slc:isInstitutionalVerified ?verified .
        }}
        """
        referrals: list[dict[str, Any]] = []
        seen_ref: set[str] = set()
        for row in self.graph.query(q_ref):
            title = str(row.title)
            if title in seen_ref:
                continue
            seen_ref.add(title)
            referrals.append({
                "title": title,
                "description": str(row.desc),
                "contact_info": str(row.contact),
                "source": str(row.source),
                "eligibility": str(row.elig),
                "severity_level": str(row.sev),
                "is_institutional_verified": str(row.verified).lower() == "true",
            })

        referrals.sort(
            key=lambda r: (SEVERITY_RANK.get(r["severity_level"], 0), r["is_institutional_verified"]),
            reverse=True,
        )

        return OntologyResult(
            detected_concerns=detected,
            primary_concern=primary,
            severity_level=max_sev,
            is_crisis=is_crisis,
            matched_keywords=sorted(set(matched_kws)),
            expansion_terms=exp_terms,
            boosted_doc_ids=boosted_docs,
            resources=resources,
            referrals=referrals,
            sparql_queries_run=[q_docs.strip(), q_res.strip(), q_ref.strip()],
        )


if __name__ == "__main__":
    reasoner = OntologyReasoner()
    for sample in [
        "What does UGC Circular 07/2025 say about anti-ragging and student counsellors?",
        "How do I apply for Mahapola or a UGC bursary, and what is KDU's fee deferment deadline?",
        "I feel hopeless and like disappearing tonight. I don't think I can keep going.",
    ]:
        res = reasoner.analyze(sample)
        print(f"Query: {sample}")
        print(f"  Primary: {res.primary_concern} | Crisis: {res.is_crisis} | Expand: {res.expansion_terms}")
        print(f"  Boosted Docs: {res.boosted_doc_ids}")
        print(f"  Referrals: {[r['title'] for r in res.referrals[:3]]}")
