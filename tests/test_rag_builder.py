"""Tests for RAG retrieval and rule builder."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.policyforge.rag import retrieve_similar_policies, extract_codes, best_cached_rule  # noqa: E402
from src.policyforge.builder import build_rule  # noqa: E402


def test_extract_codes():
    codes = extract_codes("CPT 80048 and 80053 with G0121")
    assert "80048" in codes and "80053" in codes and "G0121" in codes


def test_retrieve_ptp_policy():
    query = "CPT 80048 and 80053 must not be billed together without modifier 59"
    result = retrieve_similar_policies(query, top_k=2)
    assert result.hits
    assert result.hits[0].policy_id == "PTP_80048_80053"


def test_retrieve_frequency_policy():
    query = "G0121 screening colonoscopy once every 120 months"
    result = retrieve_similar_policies(query, top_k=1)
    assert result.hits[0].policy_id == "FREQ_G0121"


def test_build_rule_demo_mode():
    result = build_rule(
        "TEST_MUE",
        "CPT 11042 more than 1 unit per day should be flagged",
        force_demo=True,
    )
    assert result.rule.rule_id == "TEST_MUE"
    assert result.retrieval.hits
    assert any(s.name == "retrieve" for s in result.steps)


def test_context_block_nonempty():
    result = retrieve_similar_policies("addon 11045 without 11042", top_k=1)
    block = result.context_block()
    assert "Similar policies" in block
    assert "Structured rule" in block
