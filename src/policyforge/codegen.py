"""
codegen.py
==========
Renders a structured `Rule` into a standalone, human-readable Python function.

This is the literal "conversion of written policy into a programming language"
step from the topic prompt. The engine (engine.py) is the safe runtime executor;
this module shows the *same* logic as plain source a developer could drop into a
codebase, review in a pull request, or hand to a compliance auditor. The
generated text and the engine are kept equivalent by construction.
"""

from __future__ import annotations

from .schema import Rule

_PREAMBLE = '''\
# AUTO-GENERATED from a written policy by PolicyForge. Review before production use.
def _codes(claim):
    return [ln["code"] for ln in claim.get("lines", [])]

def _units(claim, code):
    return sum(ln.get("units", 1) for ln in claim.get("lines", []) if ln["code"] == code)

def _mods_on(claim, code):
    out = set()
    for ln in claim.get("lines", []):
        if ln["code"] == code:
            out |= set(ln.get("modifiers", []))
    return out
'''


def _expr(cond) -> str:
    """Translate one condition node into a Python boolean expression string."""
    if "all" in cond:
        return "(" + " and ".join(_expr(c) for c in cond["all"]) + ")"
    if "any" in cond:
        return "(" + " or ".join(_expr(c) for c in cond["any"]) + ")"
    if "not" in cond:
        return f"(not {_expr(cond['not'])})"

    op = cond.get("op")
    if op == "code_present":
        return f'("{cond["code"]}" in _codes(claim))'
    if op == "codes_both_present":
        return f'("{cond["a"]}" in _codes(claim) and "{cond["b"]}" in _codes(claim))'
    if op == "modifier_present_on":
        mods = set(cond.get("modifiers", []))
        return f'(bool({mods!r} & _mods_on(claim, "{cond["code"]}")))'
    if op == "units_exceed":
        return f'(_units(claim, "{cond["code"]}") > {cond["max"]})'
    if op == "addon_without_primary":
        prims = " or ".join(f'"{p}" in _codes(claim)' for p in cond["primaries"])
        return f'("{cond["addon"]}" in _codes(claim) and not ({prims}))'
    if op == "frequency_exceed":
        return (f'frequency_count(claim, history, "{cond["code"]}", '
                f'{cond["period_days"]}) > {cond["max"]}')
    if op == "patient_age_lt":
        return f'(claim.get("patient", {{}}).get("age", 999) < {cond["value"]})'
    if op == "patient_age_ge":
        return f'(claim.get("patient", {{}}).get("age", -1) >= {cond["value"]})'
    if op == "patient_sex":
        return f'(claim.get("patient", {{}}).get("sex") == "{cond["value"]}")'
    raise ValueError(f"Unknown operator: {op!r}")


def generate_python(rule: Rule) -> str:
    """Produce a complete, copy-pasteable Python module for one rule."""
    needs_history = "frequency_exceed" in repr(rule.logic)
    sig = "def evaluate(claim, history=None):" if needs_history else "def evaluate(claim):"
    history_helper = ('''
def frequency_count(claim, history, code, period_days):
    from datetime import datetime
    fmt = "%Y-%m-%d"
    dos = datetime.strptime(claim["date_of_service"], fmt).date()
    n = sum(1 for ln in claim.get("lines", []) if ln["code"] == code)
    for ev in (history or []):
        if ev.get("code") != code:
            continue
        d = datetime.strptime(ev["date"], fmt).date()
        if 0 <= (dos - d).days <= period_days:
            n += 1
    return n
''' if needs_history else "")

    return (
        f'"""\nRule {rule.rule_id}: {rule.title}\n'
        f'Type: {rule.rule_type}\nSource: {rule.source}\n"""\n\n'
        + _PREAMBLE
        + history_helper
        + "\n" + sig + "\n"
        + '    """Returns a verdict dict. ' + rule.message.replace('"', "'") + '"""\n'
        + f"    violated = {_expr(rule.logic)}\n"
        + "    return {\n"
        + f'        "rule_id": "{rule.rule_id}",\n'
        + "        \"violated\": violated,\n"
        + f'        "action": "{rule.action}" if violated else "ALLOW",\n'
        + f'        "message": "{rule.message}" if violated else "No policy conflict detected.",\n'
        + "    }\n"
    )
