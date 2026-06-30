"""
diff.py
=======
Compare two versions of a structured rule or written policy — field-level
changes, logic JSON diff, and claim-level impact analysis.
"""

from __future__ import annotations

import difflib
import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .engine import evaluate
from .schema import Rule


@dataclass
class FieldChange:
    field: str
    old: str
    new: str

    def to_dict(self) -> Dict[str, str]:
        return {"field": self.field, "old": self.old, "new": self.new}


@dataclass
class ClaimImpact:
    claim_id: str
    old_verdict: str
    new_verdict: str
    codes: str

    def to_dict(self) -> Dict[str, str]:
        return {
            "claim_id": self.claim_id,
            "old_verdict": self.old_verdict,
            "new_verdict": self.new_verdict,
            "codes": self.codes,
        }


@dataclass
class RuleDiff:
    rule_id: str
    label_a: str
    label_b: str
    identical: bool
    field_changes: List[FieldChange] = field(default_factory=list)
    logic_diff_lines: List[str] = field(default_factory=list)
    claim_impacts: List[ClaimImpact] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "rule_id": self.rule_id,
            "label_a": self.label_a,
            "label_b": self.label_b,
            "identical": self.identical,
            "field_changes": [c.to_dict() for c in self.field_changes],
            "logic_diff_lines": self.logic_diff_lines,
            "claim_impacts": [c.to_dict() for c in self.claim_impacts],
        }


def _verdict_label(rule: Rule, claim: Dict[str, Any], history: List[Dict]) -> str:
    res = evaluate(rule, claim, history)
    return res.action if res.violated else "PASS"


def diff_policy_text(old: str, new: str, from_label: str = "before",
                     to_label: str = "after") -> List[str]:
    """Unified diff of written policy prose."""
    return list(difflib.unified_diff(
        old.splitlines(keepends=True),
        new.splitlines(keepends=True),
        fromfile=from_label,
        tofile=to_label,
        lineterm="",
    ))


def diff_rules(
    old: Rule,
    new: Rule,
    label_a: str = "version A",
    label_b: str = "version B",
    claims: Optional[List[Dict[str, Any]]] = None,
    histories: Optional[Dict[str, List[Dict[str, Any]]]] = None,
) -> RuleDiff:
    """Compare two rule versions and optionally measure claim-level impact."""
    histories = histories or {}
    field_changes: List[FieldChange] = []
    for fname in ("title", "rule_type", "source", "action", "message"):
        old_v = str(getattr(old, fname, ""))
        new_v = str(getattr(new, fname, ""))
        if old_v != new_v:
            field_changes.append(FieldChange(fname, old_v, new_v))

    old_logic = json.dumps(old.logic, indent=2, sort_keys=True).splitlines(keepends=True)
    new_logic = json.dumps(new.logic, indent=2, sort_keys=True).splitlines(keepends=True)
    logic_diff = list(difflib.unified_diff(
        old_logic, new_logic, fromfile=label_a, tofile=label_b, lineterm="",
    ))

    claim_impacts: List[ClaimImpact] = []
    if claims:
        for claim in claims:
            cid = claim.get("claim_id", "?")
            history = histories.get(cid, [])
            old_v = _verdict_label(old, claim, history)
            new_v = _verdict_label(new, claim, history)
            if old_v != new_v:
                codes = ", ".join(ln.get("code", "") for ln in claim.get("lines", []))
                claim_impacts.append(ClaimImpact(cid, old_v, new_v, codes))

    identical = not field_changes and not logic_diff and not claim_impacts
    return RuleDiff(
        rule_id=old.rule_id or new.rule_id,
        label_a=label_a,
        label_b=label_b,
        identical=identical and old.logic == new.logic,
        field_changes=field_changes,
        logic_diff_lines=logic_diff,
        claim_impacts=claim_impacts,
    )


def diff_summary(diff: RuleDiff) -> str:
    if diff.identical:
        return "No differences — rules are equivalent."
    parts = []
    if diff.field_changes:
        parts.append(f"{len(diff.field_changes)} metadata change(s)")
    if diff.logic_diff_lines:
        parts.append("logic tree changed")
    if diff.claim_impacts:
        parts.append(f"{len(diff.claim_impacts)} claim verdict(s) affected")
    return "; ".join(parts).capitalize() + "."


def diff_html(diff: RuleDiff) -> str:
    """Color-coded HTML summary for Streamlit."""
    if diff.identical:
        return '<p style="color:#16a34a;font-weight:600">✓ Rules are identical.</p>'

    blocks = [f'<p><strong>{diff.rule_id}</strong>: {diff_summary(diff)}</p>']

    if diff.field_changes:
        rows = "".join(
            f"<tr><td>{c.field}</td><td style='color:#991b1b'>{_esc(c.old)}</td>"
            f"<td style='color:#166534'>{_esc(c.new)}</td></tr>"
            for c in diff.field_changes
        )
        blocks.append(
            "<h4>Metadata changes</h4>"
            "<table style='width:100%;border-collapse:collapse;font-size:0.9em'>"
            "<tr style='background:#f1f5f9'><th>Field</th><th>Before</th><th>After</th></tr>"
            f"{rows}</table>"
        )

    if diff.claim_impacts:
        rows = "".join(
            f"<tr><td>{i.claim_id}</td><td>{i.codes}</td>"
            f"<td><span style='color:#991b1b'>{i.old_verdict}</span> → "
            f"<span style='color:#166534'>{i.new_verdict}</span></td></tr>"
            for i in diff.claim_impacts
        )
        blocks.append(
            "<h4>Claim impact</h4>"
            "<table style='width:100%;border-collapse:collapse;font-size:0.9em'>"
            "<tr style='background:#f1f5f9'><th>Claim</th><th>Codes</th><th>Verdict change</th></tr>"
            f"{rows}</table>"
        )

    if diff.logic_diff_lines:
        body = "".join(_diff_line_html(ln) for ln in diff.logic_diff_lines)
        blocks.append(
            "<h4>Logic diff</h4>"
            f"<pre style='background:#0f172a;color:#e2e8f0;padding:12px;"
            f"border-radius:6px;font-size:0.8em;overflow-x:auto'>{body}</pre>"
        )

    return "<div style='font-family:system-ui,sans-serif'>" + "".join(blocks) + "</div>"


def _esc(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _diff_line_html(line: str) -> str:
    esc = _esc(line.rstrip("\n"))
    if line.startswith("+") and not line.startswith("+++"):
        return f'<span style="color:#4ade80">{esc}</span>\n'
    if line.startswith("-") and not line.startswith("---"):
        return f'<span style="color:#f87171">{esc}</span>\n'
    if line.startswith("@@"):
        return f'<span style="color:#60a5fa">{esc}</span>\n'
    return esc + "\n"
