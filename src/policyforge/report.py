"""
report.py
=========
One-click PDF audit and policy-diff reports for compliance export.
Requires fpdf2 (optional UI dependency).
"""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from .audit import AuditReport
from .diff import RuleDiff, diff_summary
from .schema import Rule

try:
    from fpdf import FPDF
    _PDF_AVAILABLE = True
except ImportError:
    _PDF_AVAILABLE = False


def pdf_available() -> bool:
    return _PDF_AVAILABLE


def _safe(text: str) -> str:
    """FPDF core fonts are Latin-1; replace unsupported characters."""
    return (
        str(text)
        .replace("\u2014", "-")
        .replace("\u2013", "-")
        .replace("\u2019", "'")
        .replace("\u201c", '"')
        .replace("\u201d", '"')
        .encode("latin-1", "replace")
        .decode("latin-1")
    )


class _ReportPDF(FPDF):
    def header(self):
        self.set_font("Helvetica", "B", 11)
        self.set_text_color(30, 58, 95)
        self.cell(0, 8, _safe("PolicyForge - Compliance Report"), align="L")
        self.set_font("Helvetica", "", 8)
        self.set_text_color(100, 116, 139)
        self.cell(0, 8, datetime.now().strftime("%Y-%m-%d %H:%M"), align="R", new_x="LMARGIN", new_y="NEXT")
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-12)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(148, 163, 184)
        self.cell(0, 8, _safe(f"Page {self.page_no()} - Review before production deployment"), align="C")

    def section_title(self, title: str):
        self.ln(2)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(15, 23, 42)
        self.cell(0, 8, _safe(title), new_x="LMARGIN", new_y="NEXT")
        self.ln(1)

    def body_text(self, text: str):
        self.set_font("Helvetica", "", 9)
        self.set_text_color(51, 65, 85)
        self._write_wrapped(_safe(text), 5)

    def mono_lines(self, lines: List[str], size: int = 7, max_chars: int = 95):
        self.set_font("Courier", "", size)
        self.set_text_color(30, 41, 59)
        for line in lines:
            self._write_wrapped(_safe(line.rstrip()), 4, max_chars=max_chars)

    def _write_wrapped(self, text: str, line_h: float, max_chars: int = 110):
        if not text:
            return
        self.set_x(self.l_margin)
        while text:
            chunk = text[:max_chars]
            text = text[max_chars:]
            self.multi_cell(self.epw, line_h, chunk)
            self.set_x(self.l_margin)
        self.ln(1)

    def kv_row(self, key: str, value: str):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(71, 85, 105)
        self.set_x(self.l_margin)
        self.cell(45, 6, _safe(key + ":"))
        self.set_font("Helvetica", "", 9)
        self.set_text_color(30, 41, 59)
        self._write_wrapped(_safe(value), 6, max_chars=90)


def _pdf_bytes(pdf: FPDF) -> bytes:
    out = pdf.output()
    return bytes(out) if isinstance(out, (bytes, bytearray)) else out.encode("latin-1")


def generate_audit_pdf(
    report: AuditReport,
    rules: List[Rule],
    claims: List[Dict[str, Any]],
    histories: Optional[Dict[str, List[Dict]]] = None,
) -> bytes:
    """Build a full rules x claims audit PDF."""
    if not _PDF_AVAILABLE:
        raise ImportError("fpdf2 is required for PDF export. Run: pip install fpdf2")

    histories = histories or {}
    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 12, "Policy Audit Report", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(100, 116, 139)
    pdf.cell(0, 6, _safe(f"Generated {datetime.now().strftime('%B %d, %Y at %H:%M')}"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(4)

    pdf.section_title("Executive summary")
    pdf.kv_row("Total checks", str(report.total_checks))
    pdf.kv_row("Violations", str(report.violations))
    pdf.kv_row("Auto-denies", str(report.denies))
    pdf.kv_row("Flags for review", str(report.flags))
    pdf.kv_row("Violation rate", f"{report.violation_rate:.1%}")

    pdf.section_title("Policy library")
    for rule in rules:
        pdf.body_text(
            f"- {rule.rule_id} ({rule.rule_type}): {rule.title} "
            f"[action={rule.action}]"
        )

    pdf.section_title("Coverage matrix")
    matrix = report.violation_matrix()
    claim_ids = [c.get("claim_id", "?") for c in claims]
    rule_ids = [r.rule_id for r in rules]

    col_w = min(36, 150 / max(len(rule_ids), 1))
    pdf.set_font("Helvetica", "B", 7)
    pdf.set_fill_color(241, 245, 249)
    pdf.cell(22, 6, "Claim", border=1, fill=True)
    for rid in rule_ids:
        short = rid[:14] + ".." if len(rid) > 16 else rid
        pdf.cell(col_w, 6, _safe(short), border=1, fill=True)
    pdf.ln()

    pdf.set_font("Helvetica", "", 7)
    for cid in claim_ids:
        pdf.cell(22, 6, _safe(cid), border=1)
        for rid in rule_ids:
            verdict = matrix.get(cid, {}).get(rid, "-")
            pdf.cell(col_w, 6, _safe(verdict), border=1)
        pdf.ln()

    pdf.section_title("Violation detail")
    violations = [r for r in report.rows if r.violated]
    if violations:
        for row in violations:
            pdf.body_text(
                f"Claim {row.claim_id} / Rule {row.rule_id}: "
                f"{row.action} - {row.explanation or 'No detail'}"
            )
    else:
        pdf.body_text("No violations detected across the sample claim set.")

    pdf.section_title("Sample claims evaluated")
    for claim in claims:
        cid = claim.get("claim_id", "?")
        codes = ", ".join(
            f"{ln.get('code')}x{ln.get('units', 1)}" for ln in claim.get("lines", [])
        )
        hist = histories.get(cid, [])
        hist_note = f" | history={len(hist)} event(s)" if hist else ""
        pdf.body_text(f"{cid}: {codes} (DOS {claim.get('date_of_service', '?')}){hist_note}")

    pdf.section_title("Disclaimer")
    pdf.body_text(
        "This report was generated by PolicyForge, a proof-of-concept tool. "
        "All rules and thresholds are illustrative. Human compliance review is "
        "required before production deployment."
    )

    return _pdf_bytes(pdf)


def generate_diff_pdf(diff: RuleDiff, policy_text_diff: Optional[List[str]] = None) -> bytes:
    """Build a policy version comparison PDF."""
    if not _PDF_AVAILABLE:
        raise ImportError("fpdf2 is required for PDF export. Run: pip install fpdf2")

    pdf = _ReportPDF()
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()

    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(15, 23, 42)
    pdf.cell(0, 12, "Policy Version Diff Report", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.section_title("Comparison")
    pdf.kv_row("Rule ID", diff.rule_id)
    pdf.kv_row("Before", diff.label_a)
    pdf.kv_row("After", diff.label_b)
    pdf.kv_row("Summary", diff_summary(diff))

    if diff.field_changes:
        pdf.section_title("Metadata changes")
        for ch in diff.field_changes:
            pdf.body_text(f"{ch.field}: [{ch.old}] -> [{ch.new}]")

    if diff.claim_impacts:
        pdf.section_title("Claim impact analysis")
        for imp in diff.claim_impacts:
            pdf.body_text(
                f"{imp.claim_id} ({imp.codes}): {imp.old_verdict} -> {imp.new_verdict}"
            )

    if diff.logic_diff_lines:
        pdf.section_title("Logic tree diff")
        pdf.mono_lines(diff.logic_diff_lines[:80])
        if len(diff.logic_diff_lines) > 80:
            pdf.body_text(f"... ({len(diff.logic_diff_lines) - 80} more lines)")

    if policy_text_diff:
        pdf.section_title("Written policy prose diff")
        pdf.mono_lines(policy_text_diff[:60])

    pdf.section_title("Disclaimer")
    pdf.body_text(
        "Version diffs must be reviewed by compliance staff before promoting "
        "a rule to production."
    )

    return _pdf_bytes(pdf)
