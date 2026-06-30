"""PolicyForge: convert written healthcare policy into executable rules."""

from .schema import Rule, Result, EvalTrace, ExplainResult
from .engine import evaluate, evaluate_explain
from .codegen import generate_python
from .converter import (
    convert_policy, conversion_mode, active_llm_provider,
    BEDROCK_MODELS, DEFAULT_BEDROCK_MODEL,
)
from .library import (
    POLICIES, POLICY_BY_ID, CACHED_RULES, SAMPLE_CLAIMS, CLAIM_HISTORY,
    RULE_REVISIONS, POLICY_TEXT_REVISIONS,
)
from .lint import lint_rule, lint_summary, LintIssue
from .audit import run_audit, AuditReport
from .explain_ui import trace_html, trace_lines
from .diff import diff_rules, diff_policy_text, diff_summary, diff_html, RuleDiff
from .report import generate_audit_pdf, generate_diff_pdf, pdf_available
from .rag import retrieve_similar_policies, RetrievalResult, RetrievalHit
from .builder import build_rule, BuildResult, BuildStep

__all__ = [
    "Rule", "Result", "EvalTrace", "ExplainResult",
    "evaluate", "evaluate_explain", "generate_python",
    "convert_policy", "conversion_mode", "active_llm_provider",
    "BEDROCK_MODELS", "DEFAULT_BEDROCK_MODEL",
    "lint_rule", "lint_summary", "LintIssue",
    "run_audit", "AuditReport",
    "trace_html", "trace_lines",
    "diff_rules", "diff_policy_text", "diff_summary", "diff_html", "RuleDiff",
    "generate_audit_pdf", "generate_diff_pdf", "pdf_available",
    "retrieve_similar_policies", "RetrievalResult", "RetrievalHit",
    "build_rule", "BuildResult", "BuildStep",
    "POLICIES", "POLICY_BY_ID", "CACHED_RULES",
    "SAMPLE_CLAIMS", "CLAIM_HISTORY",
    "RULE_REVISIONS", "POLICY_TEXT_REVISIONS",
]
