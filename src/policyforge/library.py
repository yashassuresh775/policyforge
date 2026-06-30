"""
library.py
==========
A small, citable library of real-world healthcare coding/payment policies, the
structured rules they compile to (used as a deterministic fallback so the demo
runs with no API key), and a set of sample claims to test against.

The policy *types* and citations are real CMS/AMA constructs. Specific code
pairs and thresholds are used as representative, illustrative examples; exact
edit values are published quarterly by CMS and the AMA and should be sourced
live in production. Citations point to the authoritative source for each.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from .schema import Rule


@dataclass
class Policy:
    policy_id: str
    title: str
    source: str
    text: str


# --------------------------------------------------------------------------- #
# Written policies (the human-authored input)
# --------------------------------------------------------------------------- #
POLICIES: List[Policy] = [
    Policy(
        policy_id="PTP_80048_80053",
        title="PTP edit: Basic vs. Comprehensive Metabolic Panel",
        source=("Centers for Medicare & Medicaid Services, National Correct "
                "Coding Initiative (NCCI) Procedure-to-Procedure Edits."),
        text=("A Basic Metabolic Panel (CPT 80048) is a component of the "
              "Comprehensive Metabolic Panel (CPT 80053) and must not be "
              "reported together with it on the same date of service. The two "
              "may be reported together only when a separate, distinct service "
              "is documented, indicated by an appropriate override modifier "
              "(59, XE, XP, XS, or XU). Otherwise the component code is denied."),
    ),
    Policy(
        policy_id="FREQ_G0121",
        title="Coverage frequency: Screening colonoscopy, average risk",
        source=("CMS Medicare Claims Processing Manual, Pub. 100-04, "
                "Chapter 18 (Preventive and Screening Services); HCPCS G0121."),
        text=("Screening colonoscopy for a beneficiary at average risk "
              "(HCPCS G0121) is covered once every 120 months (10 years). A "
              "claim for G0121 furnished within 120 months of a prior screening "
              "colonoscopy is not covered and should be denied."),
    ),
    Policy(
        policy_id="MUE_11042",
        title="Medically Unlikely Edit: Debridement units",
        source=("CMS National Correct Coding Initiative Medically Unlikely "
                "Edits (MUE) table; CPT 11042."),
        text=("CPT 11042 (debridement, subcutaneous tissue, first 20 sq cm or "
              "less) is reported once per date of service for the first area "
              "treated. Reporting more than 1 unit of 11042 on a single date of "
              "service exceeds the medically unlikely edit and should be "
              "flagged for review."),
    ),
    Policy(
        policy_id="ADDON_11045",
        title="Add-on code edit: Additional debridement area",
        source=("AMA CPT add-on code conventions; CMS NCCI add-on code edits. "
                "CPT 11045 is an add-on to CPT 11042."),
        text=("CPT 11045 (debridement, each additional 20 sq cm) is an add-on "
              "code. It may only be reported in addition to the primary code "
              "11042. A claim reporting 11045 without the primary code 11042 on "
              "the same date of service should be denied."),
    ),
]

POLICY_BY_ID: Dict[str, Policy] = {p.policy_id: p for p in POLICIES}


# --------------------------------------------------------------------------- #
# Cached structured rules (deterministic fallback for offline demo)
# These represent what the LLM converter produces for each policy.
# --------------------------------------------------------------------------- #
CACHED_RULES: Dict[str, Rule] = {
    "PTP_80048_80053": Rule(
        rule_id="PTP_80048_80053",
        title="Basic vs. Comprehensive Metabolic Panel",
        rule_type="PTP",
        source=POLICY_BY_ID["PTP_80048_80053"].source,
        logic={"all": [
            {"op": "codes_both_present", "a": "80048", "b": "80053"},
            {"not": {"op": "modifier_present_on", "code": "80048",
                     "modifiers": ["59", "XE", "XP", "XS", "XU"]}},
        ]},
        action="DENY",
        message=("80048 is a component of 80053 and is not separately payable "
                 "without an appropriate override modifier."),
    ),
    "FREQ_G0121": Rule(
        rule_id="FREQ_G0121",
        title="Screening colonoscopy frequency (average risk)",
        rule_type="FREQUENCY",
        source=POLICY_BY_ID["FREQ_G0121"].source,
        logic={"all": [
            {"op": "code_present", "code": "G0121"},
            {"op": "frequency_exceed", "code": "G0121", "max": 1,
             "period_days": 3650},
        ]},
        action="DENY",
        message=("G0121 (average-risk screening colonoscopy) is covered only "
                 "once every 120 months."),
    ),
    "MUE_11042": Rule(
        rule_id="MUE_11042",
        title="Debridement unit limit",
        rule_type="MUE",
        source=POLICY_BY_ID["MUE_11042"].source,
        logic={"op": "units_exceed", "code": "11042", "max": 1},
        action="FLAG",
        message="Units of 11042 exceed the medically unlikely edit of 1 per day.",
    ),
    "ADDON_11045": Rule(
        rule_id="ADDON_11045",
        title="Add-on debridement requires primary",
        rule_type="ADDON",
        source=POLICY_BY_ID["ADDON_11045"].source,
        logic={"op": "addon_without_primary", "addon": "11045",
               "primaries": ["11042"]},
        action="DENY",
        message="Add-on code 11045 cannot be billed without primary code 11042.",
    ),
}


# --------------------------------------------------------------------------- #
# Archived rule versions (for policy-diff demo)
# --------------------------------------------------------------------------- #
RULE_REVISIONS: Dict[str, Dict[str, Rule]] = {
    "FREQ_G0121": {
        "v1_draft (wrong: 1-year window)": Rule(
            rule_id="FREQ_G0121",
            title="Screening colonoscopy frequency (draft)",
            rule_type="FREQUENCY",
            source=POLICY_BY_ID["FREQ_G0121"].source,
            logic={"all": [
                {"op": "code_present", "code": "G0121"},
                {"op": "frequency_exceed", "code": "G0121", "max": 1,
                 "period_days": 365},
            ]},
            action="DENY",
            message="G0121 covered once per year (draft interpretation).",
        ),
        "v2_current (CMS: 120 months)": CACHED_RULES["FREQ_G0121"],
    },
    "PTP_80048_80053": {
        "v1_ncci_2024 (modifier 59 only)": Rule(
            rule_id="PTP_80048_80053",
            title="Basic vs. Comprehensive Metabolic Panel",
            rule_type="PTP",
            source=POLICY_BY_ID["PTP_80048_80053"].source,
            logic={"all": [
                {"op": "codes_both_present", "a": "80048", "b": "80053"},
                {"not": {"op": "modifier_present_on", "code": "80048",
                         "modifiers": ["59"]}},
            ]},
            action="DENY",
            message=("80048 is a component of 80053 and is not separately payable "
                     "without modifier 59."),
        ),
        "v2_current (full NCCI modifier set)": CACHED_RULES["PTP_80048_80053"],
    },
}

POLICY_TEXT_REVISIONS: Dict[str, Dict[str, str]] = {
    "FREQ_G0121": {
        "v1_draft (wrong: 1-year window)": (
            "Screening colonoscopy for average-risk beneficiaries (HCPCS G0121) "
            "is covered once per calendar year (365 days). Claims within one "
            "year of a prior screening should be denied."
        ),
        "v2_current (CMS: 120 months)": POLICY_BY_ID["FREQ_G0121"].text,
    },
    "PTP_80048_80053": {
        "v1_ncci_2024 (modifier 59 only)": (
            "A Basic Metabolic Panel (CPT 80048) must not be reported with a "
            "Comprehensive Metabolic Panel (CPT 80053) on the same date unless "
            "modifier 59 indicates a distinct procedural service."
        ),
        "v2_current (full NCCI modifier set)": POLICY_BY_ID["PTP_80048_80053"].text,
    },
}


# --------------------------------------------------------------------------- #
# Sample claims to test the rules against
# --------------------------------------------------------------------------- #
SAMPLE_CLAIMS: List[dict] = [
    {
        "claim_id": "C1001",
        "patient": {"id": "P1", "age": 58, "sex": "F"},
        "date_of_service": "2026-03-10",
        "lines": [
            {"line": 1, "code": "80053", "modifiers": [], "units": 1},
            {"line": 2, "code": "80048", "modifiers": [], "units": 1},
        ],
    },
    {
        "claim_id": "C1002",
        "patient": {"id": "P2", "age": 61, "sex": "M"},
        "date_of_service": "2026-03-11",
        "lines": [
            {"line": 1, "code": "80053", "modifiers": [], "units": 1},
            {"line": 2, "code": "80048", "modifiers": ["59"], "units": 1},
        ],
    },
    {
        "claim_id": "C1003",
        "patient": {"id": "P3", "age": 67, "sex": "F"},
        "date_of_service": "2026-04-02",
        "lines": [
            {"line": 1, "code": "G0121", "modifiers": [], "units": 1},
        ],
    },
    {
        "claim_id": "C1004",
        "patient": {"id": "P4", "age": 72, "sex": "M"},
        "date_of_service": "2026-04-05",
        "lines": [
            {"line": 1, "code": "11042", "modifiers": [], "units": 3},
            {"line": 2, "code": "11045", "modifiers": [], "units": 2},
        ],
    },
    {
        "claim_id": "C1005",
        "patient": {"id": "P5", "age": 70, "sex": "F"},
        "date_of_service": "2026-04-06",
        "lines": [
            {"line": 1, "code": "11045", "modifiers": [], "units": 1},
        ],
    },
]

# Prior service history (for frequency rules). P3 had a screening 4 years ago.
CLAIM_HISTORY: Dict[str, List[dict]] = {
    "C1003": [{"code": "G0121", "date": "2022-05-01"}],
}
