"""
audit.py
========
Batch evaluation and coverage analytics across rules and claims.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .engine import evaluate
from .schema import Rule, Result


@dataclass
class AuditRow:
    claim_id: str
    rule_id: str
    violated: bool
    action: str
    explanation: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "claim_id": self.claim_id,
            "rule_id": self.rule_id,
            "violated": self.violated,
            "action": self.action,
            "explanation": self.explanation,
        }


@dataclass
class AuditReport:
    rows: List[AuditRow] = field(default_factory=list)
    total_checks: int = 0
    violations: int = 0
    denies: int = 0
    flags: int = 0

    @property
    def violation_rate(self) -> float:
        if self.total_checks == 0:
            return 0.0
        return self.violations / self.total_checks

    def violation_matrix(self) -> Dict[str, Dict[str, str]]:
        """claim_id -> rule_id -> PASS | DENY | FLAG"""
        matrix: Dict[str, Dict[str, str]] = {}
        for row in self.rows:
            matrix.setdefault(row.claim_id, {})[row.rule_id] = (
                row.action if row.violated else "PASS"
            )
        return matrix


def run_audit(
    rules: List[Rule],
    claims: List[Dict[str, Any]],
    histories: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> AuditReport:
    """Evaluate every rule against every claim."""
    histories = histories or {}
    report = AuditReport()
    for claim in claims:
        cid = claim.get("claim_id", "?")
        history = histories.get(cid, [])
        for rule in rules:
            res: Result = evaluate(rule, claim, history)
            report.total_checks += 1
            if res.violated:
                report.violations += 1
                if res.action == "DENY":
                    report.denies += 1
                elif res.action == "FLAG":
                    report.flags += 1
            report.rows.append(AuditRow(
                claim_id=cid,
                rule_id=rule.rule_id,
                violated=res.violated,
                action=res.action,
                explanation=res.explanation,
            ))
    return report
