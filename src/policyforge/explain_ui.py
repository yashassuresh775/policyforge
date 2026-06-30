"""
explain_ui.py
=============
Render glass-box evaluation traces for the Streamlit UI.
"""

from __future__ import annotations

from typing import List

from .schema import EvalTrace


def trace_lines(trace: EvalTrace, depth: int = 0) -> List[str]:
    """Flatten trace tree into indented lines for terminal / markdown display."""
    icon = {"all": "∧", "any": "∨", "not": "¬", "op": "●"}[trace.kind]
    status = "VIOLATION" if trace.fired else "ok"
    line = f"{'  ' * depth}{icon} [{status}] {trace.label}"
    if trace.explanation:
        line += f" — {trace.explanation}"
    lines = [line]
    for child in trace.children:
        lines.extend(trace_lines(child, depth + 1))
    return lines


def trace_html(trace: EvalTrace, violated: bool) -> str:
    """Color-coded HTML tree for Streamlit."""

    def _node(t: EvalTrace, depth: int) -> str:
        if t.kind in ("all", "any", "not"):
            border = "#6366f1" if t.fired else "#94a3b8"
            bg = "#eef2ff" if t.fired and violated else "#f8fafc"
        else:
            border = "#dc2626" if t.fired else "#16a34a"
            bg = "#fef2f2" if t.fired else "#f0fdf4"
        status = "TRUE" if t.fired else "FALSE"
        expl = f'<div style="font-size:0.85em;color:#64748b;margin-top:2px">{t.explanation}</div>' if t.explanation else ""
        kids = "".join(_node(c, depth + 1) for c in t.children)
        margin = depth * 16
        return (
            f'<div style="margin-left:{margin}px;margin-bottom:6px;padding:8px 10px;'
            f'border-left:3px solid {border};background:{bg};border-radius:4px">'
            f'<strong>{t.label}</strong> '
            f'<span style="font-size:0.8em;color:{border}">→ {status}</span>'
            f'{expl}{kids}</div>'
        )

    verdict_color = "#dc2626" if violated else "#16a34a"
    verdict = "VIOLATED" if violated else "PASS"
    return (
        f'<div style="font-family:system-ui,sans-serif">'
        f'<div style="font-weight:600;color:{verdict_color};margin-bottom:8px">'
        f'Root verdict: {verdict}</div>{_node(trace, 0)}</div>'
    )
