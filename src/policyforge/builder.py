"""
builder.py
==========
RAG-grounded multi-step LLM rule builder: retrieve → draft → lint → refine.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import List, Optional

from .schema import Rule
from .rag import retrieve_similar_policies, RetrievalResult, best_cached_rule
from .lint import lint_rule, LintIssue, lint_summary
from .converter import (
    active_llm_provider,
    _llm_available,
    _parse_llm_json,
    _call_llm,
    CONVERSION_SYSTEM_PROMPT,
)

REFINE_SYSTEM_PROMPT = """\
You fix a structured healthcare billing rule JSON. Output ONLY the corrected JSON object.
Preserve rule_id unless instructed. Fix lint issues while keeping the policy intent.
Use only operators from the condition grammar. logic=True means VIOLATED.
"""


@dataclass
class BuildStep:
    name: str
    detail: str

    def to_dict(self):
        return {"name": self.name, "detail": self.detail}


@dataclass
class BuildResult:
    rule: Rule
    retrieval: RetrievalResult
    lint_issues: List[LintIssue]
    steps: List[BuildStep] = field(default_factory=list)
    refined: bool = False
    mode: str = "llm"

    def to_dict(self):
        return {
            "rule": self.rule.to_dict(),
            "retrieval": {
                "query_codes": self.retrieval.query_codes,
                "hits": [h.to_dict() for h in self.retrieval.hits],
            },
            "lint_issues": [i.to_dict() for i in self.lint_issues],
            "lint_summary": lint_summary(self.lint_issues),
            "steps": [s.to_dict() for s in self.steps],
            "refined": self.refined,
            "mode": self.mode,
        }


def _draft_prompt(policy_text: str, source: str, rule_id: str, retrieval: RetrievalResult) -> str:
    return (
        f"{retrieval.context_block()}\n\n"
        "---\n"
        "Convert the NEW policy below into a structured rule JSON.\n"
        "Mirror the structure of similar examples but use the new policy's codes and thresholds.\n\n"
        f"rule_id to use: {rule_id}\n"
        f"source to use: {source}\n\n"
        f"NEW Policy:\n{policy_text}"
    )


def _refine_prompt(rule: Rule, issues: List[LintIssue]) -> str:
    issue_lines = "\n".join(f"- [{i.level}] {i.code}: {i.message}" for i in issues)
    return (
        f"Fix this rule JSON:\n{json.dumps(rule.to_dict(), indent=2)}\n\n"
        f"Lint issues to address:\n{issue_lines}"
    )


def build_rule(
    rule_id: str,
    policy_text: str,
    source: str = "Provided by user.",
    top_k: int = 3,
    auto_refine: bool = True,
    force_demo: bool = False,
) -> BuildResult:
    """
  Multi-step builder:
    1. RAG — retrieve similar library policies
    2. LLM draft — convert with retrieved context
    3. Lint — governance checks
    4. LLM refine — fix lint errors (optional)
    """
    steps: List[BuildStep] = []
    retrieval = retrieve_similar_policies(policy_text, top_k=top_k)
    steps.append(BuildStep(
        "retrieve",
        f"Found {len(retrieval.hits)} similar policies; codes in query: "
        f"{', '.join(retrieval.query_codes) or 'none'}",
    ))

    if not force_demo and _llm_available():
        draft = _call_llm(
            CONVERSION_SYSTEM_PROMPT,
            _draft_prompt(policy_text, source, rule_id, retrieval),
        )
        rule = _parse_llm_json(draft)
        steps.append(BuildStep("draft", f"LLM drafted rule via {active_llm_provider()}"))
        mode = "llm+rags"
    else:
        cached = best_cached_rule(policy_text)
        if cached:
            rule = Rule(
                rule_id=rule_id,
                title=cached.title,
                rule_type=cached.rule_type,
                source=source,
                logic=cached.logic,
                action=cached.action,
                message=cached.message,
            )
            steps.append(BuildStep(
                "demo_fallback",
                f"No LLM — adapted nearest cached rule {cached.rule_id}",
            ))
            mode = "demo+rags"
        else:
            raise ValueError("No LLM and no similar cached rule for demo build.")

    issues = lint_rule(rule)
    steps.append(BuildStep("lint", lint_summary(issues)))
    refined = False

    errors = [i for i in issues if i.level == "error"]
    if auto_refine and errors and _llm_available() and not force_demo:
        fixed = _call_llm(REFINE_SYSTEM_PROMPT, _refine_prompt(rule, issues))
        rule = _parse_llm_json(fixed)
        issues = lint_rule(rule)
        refined = True
        steps.append(BuildStep("refine", f"LLM refined rule; lint now: {lint_summary(issues)}"))

    return BuildResult(
        rule=rule,
        retrieval=retrieval,
        lint_issues=issues,
        steps=steps,
        refined=refined,
        mode=mode,
    )
