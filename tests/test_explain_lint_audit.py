"""Tests for explainability, linting, and audit modules."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.policyforge import (  # noqa: E402
    convert_policy, evaluate, evaluate_explain, lint_rule,
    run_audit, trace_lines, SAMPLE_CLAIMS, CLAIM_HISTORY, POLICIES,
)


def test_evaluate_explain_matches_evaluate():
    rule = convert_policy("PTP_80048_80053", force_demo=True)
    claim = SAMPLE_CLAIMS[0]
    plain = evaluate(rule, claim)
    explained = evaluate_explain(rule, claim)
    assert plain.violated == explained.result.violated
    assert plain.action == explained.result.action


def test_trace_has_root():
    rule = convert_policy("FREQ_G0121", force_demo=True)
    claim = SAMPLE_CLAIMS[2]
    explained = evaluate_explain(rule, claim, CLAIM_HISTORY["C1003"])
    lines = trace_lines(explained.trace)
    assert any("frequency" in ln.lower() for ln in lines)
    assert explained.trace.fired


def test_lint_clean_rule():
    rule = convert_policy("PTP_80048_80053", force_demo=True)
    issues = lint_rule(rule)
    assert not any(i.level == "error" for i in issues)


def test_lint_catches_bad_action():
    rule = convert_policy("MUE_11042", force_demo=True)
    rule.action = "REJECT"
    issues = lint_rule(rule)
    assert any(i.code == "INVALID_ACTION" for i in issues)


def test_audit_matrix():
    rules = [convert_policy(p.policy_id, force_demo=True) for p in POLICIES]
    report = run_audit(rules, SAMPLE_CLAIMS, CLAIM_HISTORY)
    assert report.total_checks == len(rules) * len(SAMPLE_CLAIMS)
    assert report.violations == 4
    matrix = report.violation_matrix()
    assert matrix["C1001"]["PTP_80048_80053"] == "DENY"
    assert matrix["C1002"]["PTP_80048_80053"] == "PASS"
