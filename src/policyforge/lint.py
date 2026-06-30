"""
lint.py
=======
Pre-deployment governance checks for structured rules. Surfaces issues before
a converted policy is promoted to production — a human-in-the-loop gate that
pairs with LLM-first conversion.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Set

from .engine import _OPERATORS
from .schema import Rule

_VALID_TYPES = {"PTP", "MUE", "FREQUENCY", "ADDON", "DEMOGRAPHIC"}
_VALID_ACTIONS = {"DENY", "FLAG"}


@dataclass
class LintIssue:
    level: str       # error | warn | info
    code: str
    message: str

    def to_dict(self) -> Dict[str, str]:
        return {"level": self.level, "code": self.code, "message": self.message}


def _walk_ops(cond: Dict[str, Any], ops: Set[str]) -> None:
    if "all" in cond:
        for c in cond["all"]:
            _walk_ops(c, ops)
    elif "any" in cond:
        for c in cond["any"]:
            _walk_ops(c, ops)
    elif "not" in cond:
        _walk_ops(cond["not"], ops)
    elif "op" in cond:
        ops.add(cond["op"])


def lint_rule(rule: Rule) -> List[LintIssue]:
    """Return governance findings for a rule (empty list = ready to review)."""
    issues: List[LintIssue] = []

    if not rule.rule_id.strip():
        issues.append(LintIssue("error", "MISSING_ID", "rule_id is required"))
    if not rule.title.strip():
        issues.append(LintIssue("warn", "MISSING_TITLE", "title is empty"))
    if rule.rule_type not in _VALID_TYPES:
        issues.append(LintIssue(
            "warn", "UNKNOWN_TYPE",
            f"rule_type {rule.rule_type!r} is not a known category"))
    if rule.action not in _VALID_ACTIONS:
        issues.append(LintIssue(
            "error", "INVALID_ACTION",
            f"action must be DENY or FLAG, got {rule.action!r}"))
    if not rule.message.strip():
        issues.append(LintIssue(
            "warn", "MISSING_MESSAGE",
            "violation message is empty — auditors need a rationale"))
    if not rule.source.strip():
        issues.append(LintIssue(
            "warn", "MISSING_SOURCE",
            "no policy citation — add CMS/AMA source for traceability"))
    if not rule.logic:
        issues.append(LintIssue("error", "EMPTY_LOGIC", "logic tree is empty"))

    ops: Set[str] = set()
    if rule.logic:
        _walk_ops(rule.logic, ops)
    for op in sorted(ops):
        if op not in _OPERATORS:
            issues.append(LintIssue(
                "error", "UNKNOWN_OPERATOR",
                f"operator {op!r} is not supported by the engine"))

    if "frequency_exceed" in ops:
        issues.append(LintIssue(
            "info", "NEEDS_HISTORY",
            "frequency rule — ensure claim history is supplied at evaluation time"))

    if rule.action == "DENY" and rule.rule_type == "MUE":
        issues.append(LintIssue(
            "info", "MUE_DENY",
            "MUE edits are often FLAG-for-review rather than hard DENY"))

    errors = sum(1 for i in issues if i.level == "error")
    if not errors and not issues:
        issues.append(LintIssue(
            "info", "READY",
            "no blocking issues — ready for human compliance review"))

    return issues


def lint_summary(issues: List[LintIssue]) -> str:
    errors = sum(1 for i in issues if i.level == "error")
    warns = sum(1 for i in issues if i.level == "warn")
    if errors:
        return f"{errors} error(s), {warns} warning(s) — fix before deploy"
    if warns:
        return f"0 errors, {warns} warning(s) — review recommended"
    return "Ready for compliance review"
