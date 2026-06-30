"""
cli.py
======
Command-line demonstration of the PolicyForge pipeline. Runs with zero
third-party dependencies.

Usage:
    python cli.py list                 # list available policies
    python cli.py convert FREQ_G0121   # show structured rule + generated code
    python cli.py run                  # evaluate every rule against all claims
"""

import json
import sys

from src.policyforge import (
    POLICIES, POLICY_BY_ID, SAMPLE_CLAIMS, CLAIM_HISTORY,
    convert_policy, conversion_mode, evaluate, generate_python,
)

BAR = "=" * 70


def cmd_list():
    print(f"Conversion mode: {conversion_mode()}\n")
    print("Available policies:")
    for p in POLICIES:
        print(f"  {p.policy_id:18}  {p.title}")


def cmd_convert(policy_id):
    policy = POLICY_BY_ID.get(policy_id)
    if not policy:
        print(f"Unknown policy '{policy_id}'. Try: python cli.py list")
        return
    print(BAR)
    print(f"WRITTEN POLICY  ({policy.policy_id})")
    print(BAR)
    print(policy.text)
    print(f"\nSource: {policy.source}\n")

    rule = convert_policy(policy_id, force_demo=True)
    print(BAR)
    print("STRUCTURED RULE (JSON)")
    print(BAR)
    print(json.dumps(rule.to_dict(), indent=2))

    print("\n" + BAR)
    print("GENERATED PYTHON")
    print(BAR)
    print(generate_python(rule))


def cmd_run():
    print(f"Conversion mode: {conversion_mode()}\n")
    rules = [convert_policy(p.policy_id, force_demo=True) for p in POLICIES]
    flagged = 0
    for claim in SAMPLE_CLAIMS:
        history = CLAIM_HISTORY.get(claim["claim_id"], [])
        codes = ", ".join(f"{ln['code']}x{ln.get('units',1)}" for ln in claim["lines"])
        print(f"Claim {claim['claim_id']}  [{codes}]")
        any_hit = False
        for rule in rules:
            res = evaluate(rule, claim, history)
            if res.violated:
                any_hit = True
                flagged += 1
                print(f"   {res.action}: {res.message}")
                print(f"      reason: {res.explanation}")
        if not any_hit:
            print("   PASS: no policy conflict detected")
        print()
    print(f"Total violations flagged: {flagged}")


def main():
    args = sys.argv[1:]
    if not args or args[0] == "list":
        cmd_list()
    elif args[0] == "convert" and len(args) > 1:
        cmd_convert(args[1])
    elif args[0] == "run":
        cmd_run()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
