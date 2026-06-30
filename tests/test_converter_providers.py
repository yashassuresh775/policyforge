"""Tests for LLM provider selection (no live API calls)."""

import os
import sys

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.policyforge.converter import (  # noqa: E402
    active_llm_provider, conversion_mode, _parse_llm_json,
)


def test_demo_mode_without_credentials(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.delenv("BEDROCK_MODEL_ID", raising=False)
    monkeypatch.delenv("AWS_ACCESS_KEY_ID", raising=False)
    monkeypatch.setenv("POLICYFORGE_LLM_PROVIDER", "anthropic")
    assert active_llm_provider() is None
    assert conversion_mode().startswith("Demo")


def test_bedrock_provider_when_configured(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("POLICYFORGE_LLM_PROVIDER", "bedrock")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    assert active_llm_provider() == "bedrock"
    assert "Bedrock" in conversion_mode()


def test_anthropic_provider_when_configured(monkeypatch):
    monkeypatch.setenv("POLICYFORGE_LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    try:
        import anthropic  # noqa: F401
    except ImportError:
        return
    assert active_llm_provider() == "anthropic"
    assert "Anthropic" in conversion_mode()


def test_auto_prefers_bedrock(monkeypatch):
    monkeypatch.setenv("POLICYFORGE_LLM_PROVIDER", "auto")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    monkeypatch.setenv("BEDROCK_MODEL_ID", "anthropic.claude-3-5-sonnet-20241022-v2:0")
    try:
        import anthropic  # noqa: F401
        import boto3  # noqa: F401
    except ImportError:
        return
    assert active_llm_provider() == "bedrock"


def test_parse_llm_json_strips_fences():
    raw = '```json\n{"rule_id":"X","title":"T","rule_type":"MUE","source":"S",'
    raw += '"logic":{"op":"code_present","code":"99213"},"action":"FLAG","message":"m"}\n```'
    rule = _parse_llm_json(raw)
    assert rule.rule_id == "X"
    assert rule.logic["op"] == "code_present"
