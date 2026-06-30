"""
schema.py
=========
Defines the structured, machine-readable representation that every written
policy is converted into. A `Rule` is intentionally declarative: it describes
*what* to check, not *how*, so it can be executed by the engine, rendered to
Python by the code generator, audited by a human, or version-controlled like
any other configuration artifact.

The condition language is a small JSON-serializable expression tree:

    {"all": [cond, cond, ...]}                # logical AND
    {"any": [cond, cond, ...]}                # logical OR
    {"not": cond}                             # logical NOT
    {"op": "<operator>", ...operands}         # a leaf predicate

Leaf operators understood by the engine (see engine.py):

    code_present            {"code": "80053"}
    codes_both_present      {"a": "80048", "b": "80053"}
    modifier_present_on     {"code": "80048", "modifiers": ["59","XU"]}
    units_exceed            {"code": "11042", "max": 1}
    addon_without_primary   {"addon": "11045", "primaries": ["11042"]}
    frequency_exceed        {"code": "G0121", "max": 1, "period_days": 3650}
    patient_age_lt          {"value": 50}
    patient_age_ge          {"value": 65}
    patient_sex             {"value": "F"}
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Any, Dict, List


@dataclass
class Rule:
    """A written policy compiled into an executable specification."""

    rule_id: str
    title: str
    rule_type: str           # PTP | MUE | FREQUENCY | ADDON | DEMOGRAPHIC
    source: str              # citation for the originating policy
    logic: Dict[str, Any]    # condition tree; True => the policy is violated
    action: str              # DENY | FLAG
    message: str             # human-readable rationale emitted on violation

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @staticmethod
    def from_dict(d: Dict[str, Any]) -> "Rule":
        return Rule(
            rule_id=d["rule_id"],
            title=d["title"],
            rule_type=d["rule_type"],
            source=d["source"],
            logic=d["logic"],
            action=d.get("action", "FLAG"),
            message=d.get("message", ""),
        )


@dataclass
class Result:
    """Outcome of evaluating a Rule against a single claim."""

    rule_id: str
    claim_id: str
    violated: bool
    action: str
    message: str
    explanation: str = ""        # which conditions fired, in plain language

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class EvalTrace:
    """Tree of how a rule's condition logic evaluated against one claim."""

    kind: str                  # all | any | not | op
    label: str                 # human-readable node description
    fired: bool                # whether this node evaluated True
    explanation: str = ""
    children: List["EvalTrace"] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


@dataclass
class ExplainResult:
    """Verdict plus a glass-box evaluation trace for auditors."""

    result: Result
    trace: EvalTrace
