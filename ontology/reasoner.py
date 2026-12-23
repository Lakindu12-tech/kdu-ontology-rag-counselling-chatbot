"""SPARQL-driven ontology reasoner and router for the KDU counselling chatbot."""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
import re
from typing import Any
from rdflib import Graph, Namespace

BASE_IRI = "http://kdu.ac.lk/nlp/cw01/counselling#"
KDU = Namespace(BASE_IRI)
ONTOLOGY_DIR = Path(__file__).resolve().parent
TTL_PATH = ONTOLOGY_DIR / "counselling_ontology.ttl"
OWL_PATH = ONTOLOGY_DIR / "counselling_ontology.owl"

SEVERITY_RANK = {"low": 1, "moderate": 2, "high": 3, "critical": 4}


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
    """Loads OWL/TTL graph and runs live SPARQL queries for routing & enrichment."""

    def __init__(self, ontology_path: Path | None = None) -> None:
        self.graph = Graph()
        path = ontology_path or (TTL_PATH if TTL_PATH.exists() else OWL_PATH)
        fmt = "turtle" if path.suffix.lower() == ".ttl" else "xml"
        self.graph.parse(str(path), format=fmt)
        self.graph.bind("kdu", KDU)
        self.ontology_path = path
        self._concern_keywords = self._load_concern_keywords_via_sparql()

    def _load_concern_keywords_via_sparql(self) -> dict[str, dict[str, Any]]:
        q = """
        PREFIX kdu: <http://kdu.ac.lk/nlp/cw01/counselling#>
        PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
        SELECT ?profile ?concernClass ?severity ?kw WHERE {
            ?concernClass rdfs:subClassOf kdu:StudentConcern .
            ?profile a ?concernClass ;
                     kdu:severityLevel ?severity ;
                     kdu:keyword ?kw .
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
                # Longer phrases weigh higher (e.g., "hurt themselves" vs "hurt")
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

        # Build SPARQL FILTER values for detected concern classes
        values_clause = " ".join(f"kdu:{c}" for c in detected)

        # 1. SPARQL: supportedBy GuidanceDocuments
        q_docs = f"""
        PREFIX kdu: <http://kdu.ac.lk/nlp/cw01/counselling#>
        SELECT DISTINCT ?docId ?title ?verified WHERE {{
            VALUES ?cClass {{ {values_clause} }}
            ?profile a ?cClass ;
                     kdu:supportedBy ?doc .
            ?doc kdu:docId ?docId ;
                 kdu:resourceTitle ?title ;
                 kdu:isInstitutionalVerified ?verified .
        }} ORDER BY ?docId
        """
        boosted_docs: list[str] = []
        for row in self.graph.query(q_docs):
            did = str(row.docId)
            if did not in boosted_docs:
                boosted_docs.append(did)

        # 2. SPARQL: recommendsResource SupportResources & query expansion keywords
        q_res = f"""
        PREFIX kdu: <http://kdu.ac.lk/nlp/cw01/counselling#>
        SELECT DISTINCT ?title ?desc ?kw WHERE {{
            VALUES ?cClass {{ {values_clause} }}
            ?profile a ?cClass ;
                     kdu:recommendsResource ?res .
            ?res kdu:resourceTitle ?title ;
                 kdu:description ?desc ;
                 kdu:keyword ?kw .
        }}
        """
        resources: list[dict[str, Any]] = []
        exp_terms: list[str] = []
        seen_res: set[str] = set()
        for row in self.graph.query(q_res):
            title = str(row.title)
            if title not in seen_res:
                seen_res.add(title)
                resources.append({"title": title, "description": str(row.desc)})
            for tok in str(row.kw).split():
                if tok not in exp_terms:
                    exp_terms.append(tok)

        # 3. SPARQL: requiresReferral ReferralServices
        q_ref = f"""
        PREFIX kdu: <http://kdu.ac.lk/nlp/cw01/counselling#>
        SELECT DISTINCT ?title ?desc ?contact ?source ?elig ?sev ?verified WHERE {{
            VALUES ?cClass {{ {values_clause} }}
            ?profile a ?cClass ;
                     kdu:requiresReferral ?ref .
            ?ref kdu:resourceTitle ?title ;
                 kdu:description ?desc ;
                 kdu:contactInfo ?contact ;
                 kdu:source ?source ;
                 kdu:eligibility ?elig ;
                 kdu:severityLevel ?sev ;
                 kdu:isInstitutionalVerified ?verified .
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

        referrals.sort(key=lambda r: (SEVERITY_RANK.get(r["severity_level"], 0), r["is_institutional_verified"]), reverse=True)

        return OntologyResult(
            detected_concerns=detected,
            primary_concern=primary,
            severity_level=max_sev,
            is_crisis=is_crisis,
            matched_keywords=sorted(set(matched_kws)),
            expansion_terms=exp_terms[:16],
            boosted_doc_ids=boosted_docs,
            resources=resources,
            referrals=referrals,
            sparql_queries_run=[q_docs.strip(), q_res.strip(), q_ref.strip()],
        )


if __name__ == "__main__":
    reasoner = OntologyReasoner()
    for sample in [
        "I want to talk to a counsellor but I'm worried classmates will judge me if they find out.",
        "I feel hopeless and like disappearing tonight. I don't think I can keep going.",
    ]:
        res = reasoner.analyze(sample)
        print(f"Query: {sample}")
        print(f"  Primary: {res.primary_concern} | Severity: {res.severity_level} | Crisis: {res.is_crisis}")
        print(f"  Boosted Docs: {res.boosted_doc_ids}")
        print(f"  Referrals: {[r['title'] for r in res.referrals]}")
