"""Unit tests for the PolicyForge engine. Run: python -m pytest -q"""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.policyforge import convert_policy, evaluate, generate_python  # noqa: E402
from src.policyforge import SAMPLE_CLAIMS, CLAIM_HISTORY  # noqa: E402


def _claim(cid):
    return next(c for c in SAMPLE_CLAIMS if c["claim_id"] == cid)


def test_ptp_violation_when_no_modifier():
    rule = convert_policy("PTP_80048_80053", force_demo=True)
    res = evaluate(rule, _claim("C1001"))
    assert res.violated and res.action == "DENY"


def test_ptp_allowed_with_override_modifier():
    rule = convert_policy("PTP_80048_80053", force_demo=True)
    res = evaluate(rule, _claim("C1002"))
    assert not res.violated


def test_frequency_violation_within_window():
    rule = convert_policy("FREQ_G0121", force_demo=True)
    res = evaluate(rule, _claim("C1003"), CLAIM_HISTORY["C1003"])
    assert res.violated


def test_frequency_allowed_with_no_history():
    rule = convert_policy("FREQ_G0121", force_demo=True)
    res = evaluate(rule, _claim("C1003"), [])  # no prior screening
    assert not res.violated


def test_mue_units_exceed():
    rule = convert_policy("MUE_11042", force_demo=True)
    res = evaluate(rule, _claim("C1004"))
    assert res.violated and res.action == "FLAG"


def test_addon_without_primary():
    rule = convert_policy("ADDON_11045", force_demo=True)
    res = evaluate(rule, _claim("C1005"))
    assert res.violated


def test_addon_present_with_primary_ok():
    rule = convert_policy("ADDON_11045", force_demo=True)
    res = evaluate(rule, _claim("C1004"))  # has 11042 primary
    assert not res.violated


def test_codegen_is_valid_python():
    for pid in ["PTP_80048_80053", "FREQ_G0121", "MUE_11042", "ADDON_11045"]:
        rule = convert_policy(pid, force_demo=True)
        src = generate_python(rule)
        compile(src, f"<{pid}>", "exec")  # raises if invalid
