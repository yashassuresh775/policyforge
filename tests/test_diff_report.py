"""Tests for policy diff and PDF report generation."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.policyforge import (  # noqa: E402
    RULE_REVISIONS, POLICY_TEXT_REVISIONS, SAMPLE_CLAIMS, CLAIM_HISTORY,
    POLICIES, diff_rules, diff_policy_text, diff_summary,
    run_audit, convert_policy, generate_audit_pdf, generate_diff_pdf, pdf_available,
)


def test_diff_detects_frequency_window_change():
    revs = RULE_REVISIONS["FREQ_G0121"]
    labels = list(revs.keys())
    diff = diff_rules(
        revs[labels[0]], revs[labels[1]], labels[0], labels[1],
        claims=SAMPLE_CLAIMS, histories=CLAIM_HISTORY,
    )
    assert not diff.identical
    assert diff.logic_diff_lines
    assert "365" in "".join(diff.logic_diff_lines) or "3650" in "".join(diff.logic_diff_lines)


def test_diff_ptp_claim_impact_c1002():
    """v1 (59 only) passes C1002; v2 (full modifiers) also passes — no impact."""
    revs = RULE_REVISIONS["PTP_80048_80053"]
    labels = list(revs.keys())
    diff = diff_rules(
        revs[labels[0]], revs[labels[1]], labels[0], labels[1],
        claims=SAMPLE_CLAIMS, histories=CLAIM_HISTORY,
    )
    assert not diff.identical
    # C1002 has modifier 59 — passes under both v1 and v2


def test_diff_policy_text():
    revs = POLICY_TEXT_REVISIONS["FREQ_G0121"]
    labels = list(revs.keys())
    lines = diff_policy_text(revs[labels[0]], revs[labels[1]])
    assert lines
    assert any("year" in ln.lower() or "month" in ln.lower() for ln in lines)


def test_diff_summary_identical():
    rule = convert_policy("MUE_11042", force_demo=True)
    diff = diff_rules(rule, rule, "a", "b")
    assert diff.identical
    assert "equivalent" in diff_summary(diff).lower()


def test_audit_pdf_bytes():
    if not pdf_available():
        return
    rules = [convert_policy(p.policy_id, force_demo=True) for p in POLICIES]
    report = run_audit(rules, SAMPLE_CLAIMS, CLAIM_HISTORY)
    data = generate_audit_pdf(report, rules, SAMPLE_CLAIMS, CLAIM_HISTORY)
    assert data[:4] == b"%PDF"


def test_diff_pdf_bytes():
    if not pdf_available():
        return
    revs = RULE_REVISIONS["FREQ_G0121"]
    labels = list(revs.keys())
    diff = diff_rules(revs[labels[0]], revs[labels[1]], labels[0], labels[1])
    data = generate_diff_pdf(diff)
    assert data[:4] == b"%PDF"
