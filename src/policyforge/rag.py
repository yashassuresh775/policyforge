"""
rag.py
======
Retrieval-augmented policy conversion. Indexes the built-in policy library
and retrieves similar prose + structured rules to ground the LLM converter.
Uses stdlib only (no vector DB required for the POC).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Dict, List, Set

from .library import POLICIES, CACHED_RULES, POLICY_BY_ID

_CODE_RE = re.compile(
    r"\b(?:G\d{4}|(?:\d{5})|(?:[A-Z]\d{4,5}))\b",
    re.IGNORECASE,
)

_TYPE_KEYWORDS = {
    "PTP": ("component", "together", "ncci", "procedure-to-procedure", "bundled", "modifier"),
    "MUE": ("unit", "unlikely", "mue", "per day", "per date"),
    "FREQUENCY": ("month", "year", "frequency", "every", "within", "prior", "screening"),
    "ADDON": ("add-on", "addon", "primary", "in addition"),
    "DEMOGRAPHIC": ("age", "sex", "female", "male", "beneficiary", "patient"),
}


@dataclass
class RetrievalHit:
    policy_id: str
    title: str
    score: float
    matched_codes: List[str]
    rule_type_hint: str
    prose_excerpt: str
    rule_json: Dict

    def to_dict(self) -> Dict:
        return {
            "policy_id": self.policy_id,
            "title": self.title,
            "score": round(self.score, 3),
            "matched_codes": self.matched_codes,
            "rule_type_hint": self.rule_type_hint,
            "prose_excerpt": self.prose_excerpt,
            "rule_json": self.rule_json,
        }


@dataclass
class RetrievalResult:
    query_codes: List[str]
    hits: List[RetrievalHit] = field(default_factory=list)

    def context_block(self, max_hits: int = 3) -> str:
        """Format retrieved examples for LLM prompt injection."""
        if not self.hits:
            return "No similar library policies found."
        parts = [
            "Similar policies from the PolicyForge library (structural examples only):"
        ]
        for hit in self.hits[:max_hits]:
            parts.append(f"\n### {hit.policy_id} — {hit.title} (score {hit.score:.2f})")
            parts.append(f"Type hint: {hit.rule_type_hint}")
            if hit.matched_codes:
                parts.append(f"Shared codes: {', '.join(hit.matched_codes)}")
            parts.append(f"Prose:\n{hit.prose_excerpt}")
            parts.append(
                "Structured rule:\n"
                + json.dumps(hit.rule_json, indent=2)
            )
        return "\n".join(parts)


def extract_codes(text: str) -> Set[str]:
    return {m.upper() for m in _CODE_RE.findall(text)}


def _token_set(text: str) -> Set[str]:
    return {w.lower() for w in re.findall(r"[a-zA-Z]{3,}", text)}


def _type_hint(text: str) -> str:
    lower = text.lower()
    best, best_n = "PTP", 0
    for rtype, kws in _TYPE_KEYWORDS.items():
        n = sum(1 for k in kws if k in lower)
        if n > best_n:
            best, best_n = rtype, n
    return best


def _score_query(query: str, policy_id: str, prose: str, rule_type: str) -> tuple[float, List[str]]:
    q_codes = extract_codes(query)
    p_codes = extract_codes(prose)
    shared = sorted(q_codes & p_codes)
    code_score = len(shared) * 15.0

    q_tokens = _token_set(query)
    p_tokens = _token_set(prose)
    union = q_tokens | p_tokens
    jaccard = (len(q_tokens & p_tokens) / len(union)) if union else 0.0
    text_score = jaccard * 20.0

    type_score = 8.0 if _type_hint(query) == rule_type else 0.0

    # Boost if policy_id appears in query
    id_score = 5.0 if policy_id.lower() in query.lower() else 0.0

    return code_score + text_score + type_score + id_score, shared


def retrieve_similar_policies(query_text: str, top_k: int = 3) -> RetrievalResult:
    """Return top-k library policies most similar to the query prose."""
    query_codes = sorted(extract_codes(query_text))
    scored: List[RetrievalHit] = []

    for policy in POLICIES:
        cached = CACHED_RULES.get(policy.policy_id)
        if not cached:
            continue
        score, shared = _score_query(query_text, policy.policy_id, policy.text, cached.rule_type)
        if score <= 0:
            continue
        excerpt = policy.text if len(policy.text) <= 400 else policy.text[:397] + "..."
        scored.append(RetrievalHit(
            policy_id=policy.policy_id,
            title=policy.title,
            score=score,
            matched_codes=shared,
            rule_type_hint=cached.rule_type,
            prose_excerpt=excerpt,
            rule_json=cached.to_dict(),
        ))

    scored.sort(key=lambda h: h.score, reverse=True)
    return RetrievalResult(query_codes=query_codes, hits=scored[:top_k])


def best_cached_rule(query_text: str):
    """Offline fallback: return cached rule closest to query (for demo without LLM)."""
    result = retrieve_similar_policies(query_text, top_k=1)
    if not result.hits:
        return None
    pid = result.hits[0].policy_id
    return CACHED_RULES.get(pid)
