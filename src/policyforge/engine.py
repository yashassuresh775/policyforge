"""
engine.py
=========
Executes a structured `Rule` (see schema.py) against a claim. Pure standard
library: no third-party dependencies, so the core POC runs anywhere Python 3
runs. Evaluation is done by walking the condition tree; each leaf operator is a
small, auditable predicate over the claim. The engine never executes arbitrary
code, which keeps policy logic safe to run in a claims pipeline.

Claim format (a plain dict):

    {
        "claim_id": "C1001",
        "patient": {"id": "P1", "age": 62, "sex": "F"},
        "date_of_service": "2026-03-10",
        "lines": [
            {"line": 1, "code": "80053", "modifiers": [], "units": 1},
            {"line": 2, "code": "80048", "modifiers": [], "units": 1}
        ]
    }

`history` (optional) is a flat list of prior service events used by frequency
rules: [{"code": "G0121", "date": "2019-06-01"}, ...]
"""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List, Optional

from .schema import Rule, Result, EvalTrace, ExplainResult


# --------------------------------------------------------------------------- #
# Small helpers over the claim structure
# --------------------------------------------------------------------------- #
def _lines(claim: Dict[str, Any]) -> List[Dict[str, Any]]:
    return claim.get("lines", [])


def _code_lines(claim: Dict[str, Any], code: str) -> List[Dict[str, Any]]:
    return [ln for ln in _lines(claim) if ln.get("code") == code]


def _has_code(claim: Dict[str, Any], code: str) -> bool:
    return len(_code_lines(claim, code)) > 0


def _parse_date(value: str) -> date:
    return datetime.strptime(value, "%Y-%m-%d").date()


# --------------------------------------------------------------------------- #
# Leaf operators. Each returns (fired: bool, explanation: str)
# --------------------------------------------------------------------------- #
def _op_code_present(claim, cond, history):
    code = cond["code"]
    fired = _has_code(claim, code)
    return fired, f"code {code} is on the claim" if fired else ""


def _op_codes_both_present(claim, cond, history):
    a, b = cond["a"], cond["b"]
    fired = _has_code(claim, a) and _has_code(claim, b)
    return fired, f"codes {a} and {b} are billed together" if fired else ""


def _op_modifier_present_on(claim, cond, history):
    code = cond["code"]
    mods = set(cond.get("modifiers", []))
    present = False
    for ln in _code_lines(claim, code):
        if mods.intersection(set(ln.get("modifiers", []))):
            present = True
            break
    expl = f"an override modifier {sorted(mods)} is present on {code}" if present else ""
    return present, expl


def _op_units_exceed(claim, cond, history):
    code, mx = cond["code"], cond["max"]
    total = sum(ln.get("units", 1) for ln in _code_lines(claim, code))
    fired = total > mx
    expl = f"{code} billed {total} unit(s), exceeding the limit of {mx}" if fired else ""
    return fired, expl


def _op_addon_without_primary(claim, cond, history):
    addon = cond["addon"]
    primaries = cond["primaries"]
    if not _has_code(claim, addon):
        return False, ""
    has_primary = any(_has_code(claim, p) for p in primaries)
    fired = not has_primary
    expl = (
        f"add-on code {addon} billed without a required primary code "
        f"({', '.join(primaries)})"
        if fired else ""
    )
    return fired, expl


def _op_frequency_exceed(claim, cond, history):
    code = cond["code"]
    mx = cond["max"]
    window = cond["period_days"]
    if not _has_code(claim, code):
        return False, ""
    dos = _parse_date(claim["date_of_service"])
    count_in_window = sum(1 for ln in _code_lines(claim, code))  # current claim
    for ev in (history or []):
        if ev.get("code") != code:
            continue
        ev_date = _parse_date(ev["date"])
        if 0 <= (dos - ev_date).days <= window:
            count_in_window += 1
    fired = count_in_window > mx
    expl = (
        f"{code} furnished {count_in_window} time(s) within {window} days; "
        f"covered at most {mx} time(s) in that period"
        if fired else ""
    )
    return fired, expl


def _op_patient_age_lt(claim, cond, history):
    age = claim.get("patient", {}).get("age")
    fired = age is not None and age < cond["value"]
    return fired, (f"patient age {age} is under {cond['value']}" if fired else "")


def _op_patient_age_ge(claim, cond, history):
    age = claim.get("patient", {}).get("age")
    fired = age is not None and age >= cond["value"]
    return fired, (f"patient age {age} is at least {cond['value']}" if fired else "")


def _op_patient_sex(claim, cond, history):
    sex = claim.get("patient", {}).get("sex")
    fired = sex == cond["value"]
    return fired, (f"patient sex is {sex}" if fired else "")


_OPERATORS = {
    "code_present": _op_code_present,
    "codes_both_present": _op_codes_both_present,
    "modifier_present_on": _op_modifier_present_on,
    "units_exceed": _op_units_exceed,
    "addon_without_primary": _op_addon_without_primary,
    "frequency_exceed": _op_frequency_exceed,
    "patient_age_lt": _op_patient_age_lt,
    "patient_age_ge": _op_patient_age_ge,
    "patient_sex": _op_patient_sex,
}


# --------------------------------------------------------------------------- #
# Human-readable labels for trace / UI
# --------------------------------------------------------------------------- #
def _cond_label(cond: Dict[str, Any]) -> str:
    if "all" in cond:
        return "ALL (every condition must hold)"
    if "any" in cond:
        return "ANY (at least one condition must hold)"
    if "not" in cond:
        return "NOT"
    op = cond.get("op", "?")
    if op == "code_present":
        return f"code {cond['code']} present"
    if op == "codes_both_present":
        return f"codes {cond['a']} and {cond['b']} both present"
    if op == "modifier_present_on":
        mods = ", ".join(cond.get("modifiers", []))
        return f"override modifier ({mods}) on {cond['code']}"
    if op == "units_exceed":
        return f"units of {cond['code']} exceed {cond['max']}"
    if op == "addon_without_primary":
        prims = ", ".join(cond["primaries"])
        return f"add-on {cond['addon']} without primary ({prims})"
    if op == "frequency_exceed":
        return (f"{cond['code']} frequency > {cond['max']} "
                f"in {cond['period_days']} days")
    if op == "patient_age_lt":
        return f"patient age < {cond['value']}"
    if op == "patient_age_ge":
        return f"patient age >= {cond['value']}"
    if op == "patient_sex":
        return f"patient sex is {cond['value']}"
    return op


# --------------------------------------------------------------------------- #
# Recursive condition-tree evaluation
# --------------------------------------------------------------------------- #
def _eval_trace(cond: Dict[str, Any], claim, history) -> EvalTrace:
    if "all" in cond:
        kids = [_eval_trace(c, claim, history) for c in cond["all"]]
        fired = all(k.fired for k in kids)
        return EvalTrace("all", _cond_label(cond), fired, children=kids)
    if "any" in cond:
        kids = [_eval_trace(c, claim, history) for c in cond["any"]]
        fired = any(k.fired for k in kids)
        return EvalTrace("any", _cond_label(cond), fired, children=kids)
    if "not" in cond:
        child = _eval_trace(cond["not"], claim, history)
        fired = not child.fired
        return EvalTrace("not", _cond_label(cond), fired, children=[child])
    op = cond.get("op")
    if op not in _OPERATORS:
        raise ValueError(f"Unknown operator: {op!r}")
    fired, expl = _OPERATORS[op](claim, cond, history)
    return EvalTrace("op", _cond_label(cond), fired, explanation=expl)


def _eval(cond: Dict[str, Any], claim, history, reasons: List[str]) -> bool:
    if "all" in cond:
        return all(_eval(c, claim, history, reasons) for c in cond["all"])
    if "any" in cond:
        # evaluate all so explanations are collected, then OR the results
        results = [_eval(c, claim, history, reasons) for c in cond["any"]]
        return any(results)
    if "not" in cond:
        return not _eval(cond["not"], claim, history, [])
    op = cond.get("op")
    if op not in _OPERATORS:
        raise ValueError(f"Unknown operator: {op!r}")
    fired, expl = _OPERATORS[op](claim, cond, history)
    if fired and expl:
        reasons.append(expl)
    return fired


def evaluate(rule: Rule, claim: Dict[str, Any],
             history: Optional[List[Dict[str, Any]]] = None) -> Result:
    """Run a single rule against a single claim."""
    return evaluate_explain(rule, claim, history).result


def evaluate_explain(rule: Rule, claim: Dict[str, Any],
                     history: Optional[List[Dict[str, Any]]] = None) -> ExplainResult:
    """Run a rule and return both the verdict and a glass-box trace tree."""
    reasons: List[str] = []
    violated = _eval(rule.logic, claim, history, reasons)
    explanation = "; ".join(reasons) if reasons else ""
    result = Result(
        rule_id=rule.rule_id,
        claim_id=claim.get("claim_id", "?"),
        violated=violated,
        action=rule.action if violated else "ALLOW",
        message=rule.message if violated else "No policy conflict detected.",
        explanation=explanation,
    )
    trace = _eval_trace(rule.logic, claim, history)
    return ExplainResult(result=result, trace=trace)
