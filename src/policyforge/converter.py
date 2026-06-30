"""
converter.py
============
Turns a written policy (free text) into a structured `Rule`.

Three modes:

  * Bedrock  - Amazon Bedrock (Claude via boto3); uses AWS credential chain.
  * Anthropic - Direct Anthropic API when ANTHROPIC_API_KEY is set.
  * Demo      - Cached rules from library.CACHED_RULES (offline / reproducible).

Set POLICYFORGE_LLM_PROVIDER to ``bedrock``, ``anthropic``, or ``auto`` (default).
"""

from __future__ import annotations

import json
import os
from typing import Literal, Optional

from .schema import Rule
from .library import CACHED_RULES, POLICY_BY_ID

Provider = Literal["bedrock", "anthropic", "auto"]

CONVERSION_SYSTEM_PROMPT = """\
You convert written U.S. healthcare billing/coding policies into a single
structured JSON rule. Output ONLY a JSON object, no prose, no code fences.

Schema:
{
  "rule_id": str, "title": str,
  "rule_type": "PTP"|"MUE"|"FREQUENCY"|"ADDON"|"DEMOGRAPHIC",
  "source": str,
  "logic": <condition>,   # True means the policy is VIOLATED
  "action": "DENY"|"FLAG",
  "message": str
}

Condition grammar:
  {"all":[...]} {"any":[...]} {"not": cond}
  {"op":"code_present","code":str}
  {"op":"codes_both_present","a":str,"b":str}
  {"op":"modifier_present_on","code":str,"modifiers":[str]}
  {"op":"units_exceed","code":str,"max":int}
  {"op":"addon_without_primary","addon":str,"primaries":[str]}
  {"op":"frequency_exceed","code":str,"max":int,"period_days":int}
  {"op":"patient_age_lt","value":int} {"op":"patient_age_ge","value":int}
  {"op":"patient_sex","value":"M"|"F"}
"""

# Inference profile IDs (on-demand Claude 4.x requires profiles, not raw model IDs)
BEDROCK_MODELS = {
    "claude-sonnet-4-6": "us.anthropic.claude-sonnet-4-6",
    "claude-opus-4-6": "us.anthropic.claude-opus-4-6-v1",
}
DEFAULT_BEDROCK_MODEL = BEDROCK_MODELS["claude-sonnet-4-6"]
DEFAULT_ANTHROPIC_MODEL = "claude-sonnet-4-6"


def _provider_setting() -> Provider:
    raw = os.environ.get("POLICYFORGE_LLM_PROVIDER", "auto").strip().lower()
    if raw in ("bedrock", "anthropic", "auto"):
        return raw  # type: ignore[return-value]
    return "auto"


def _bedrock_configured() -> bool:
    try:
        import boto3  # noqa: F401
    except ImportError:
        return False
    if os.environ.get("BEDROCK_MODEL_ID"):
        return True
    if os.environ.get("AWS_ACCESS_KEY_ID") and os.environ.get("AWS_SECRET_ACCESS_KEY"):
        return True
    if os.environ.get("AWS_PROFILE"):
        return True
    if os.environ.get("AWS_ROLE_ARN") or os.environ.get("AWS_WEB_IDENTITY_TOKEN_FILE"):
        return True
    # ECS/EC2/Lambda instance role — boto3 resolves at runtime
    return os.path.isfile(os.path.expanduser("~/.aws/credentials"))


def _anthropic_configured() -> bool:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        return False
    try:
        import anthropic  # noqa: F401
        return True
    except ImportError:
        return False


def active_llm_provider() -> Optional[str]:
    """Return ``bedrock``, ``anthropic``, or None if demo mode."""
    setting = _provider_setting()
    bedrock_ok = _bedrock_configured()
    anthropic_ok = _anthropic_configured()

    if setting == "bedrock":
        return "bedrock" if bedrock_ok else None
    if setting == "anthropic":
        return "anthropic" if anthropic_ok else None
    if bedrock_ok:
        return "bedrock"
    if anthropic_ok:
        return "anthropic"
    return None


def _llm_available() -> bool:
    return active_llm_provider() is not None


def _user_prompt(policy_text: str, source: str, rule_id: str) -> str:
    return (
        f"rule_id to use: {rule_id}\n"
        f"source to use: {source}\n\n"
        f"Policy:\n{policy_text}"
    )


def _parse_llm_json(text: str) -> Rule:
    text = text.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return Rule.from_dict(json.loads(text))


def _convert_with_bedrock_prompt(system: str, user_content: str) -> str:
    import boto3

    region = (
        os.environ.get("BEDROCK_REGION")
        or os.environ.get("AWS_REGION")
        or os.environ.get("AWS_DEFAULT_REGION")
        or "us-east-1"
    )
    model_id = os.environ.get("BEDROCK_MODEL_ID", DEFAULT_BEDROCK_MODEL)
    client = boto3.client("bedrock-runtime", region_name=region)

    try:
        response = client.converse(
            modelId=model_id,
            system=[{"text": system}],
            messages=[{"role": "user", "content": [{"text": user_content}]}],
            inferenceConfig={"maxTokens": 2048, "temperature": 0},
        )
        return response["output"]["message"]["content"][0]["text"]
    except Exception:
        body = json.dumps({
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 2048,
            "temperature": 0,
            "system": system,
            "messages": [{"role": "user", "content": user_content}],
        })
        response = client.invoke_model(modelId=model_id, body=body)
        payload = json.loads(response["body"].read())
        return payload["content"][0]["text"]


def _convert_with_anthropic_prompt(system: str, user_content: str) -> str:
    import anthropic

    model = os.environ.get("ANTHROPIC_MODEL", DEFAULT_ANTHROPIC_MODEL)
    client = anthropic.Anthropic()
    msg = client.messages.create(
        model=model,
        max_tokens=2048,
        temperature=0,
        system=system,
        messages=[{"role": "user", "content": user_content}],
    )
    return "".join(b.text for b in msg.content if getattr(b, "type", "") == "text")


def call_llm(system: str, user_content: str) -> str:
    """Shared LLM entry point for converter and builder."""
    provider = active_llm_provider()
    if provider == "bedrock":
        return _convert_with_bedrock_prompt(system, user_content)
    if provider == "anthropic":
        return _convert_with_anthropic_prompt(system, user_content)
    raise RuntimeError("No LLM provider configured")


# Private alias used internally
_call_llm = call_llm


def _convert_with_bedrock(policy_text: str, source: str, rule_id: str) -> Rule:
    text = _convert_with_bedrock_prompt(
        CONVERSION_SYSTEM_PROMPT,
        _user_prompt(policy_text, source, rule_id),
    )
    return _parse_llm_json(text)


def _convert_with_anthropic(policy_text: str, source: str, rule_id: str) -> Rule:
    text = _convert_with_anthropic_prompt(
        CONVERSION_SYSTEM_PROMPT,
        _user_prompt(policy_text, source, rule_id),
    )
    return _parse_llm_json(text)


def _convert_with_llm(policy_text: str, source: str, rule_id: str) -> Rule:
    provider = active_llm_provider()
    if provider == "bedrock":
        return _convert_with_bedrock(policy_text, source, rule_id)
    if provider == "anthropic":
        return _convert_with_anthropic(policy_text, source, rule_id)
    raise RuntimeError("No LLM provider configured")


def convert_policy(policy_id: str, policy_text: Optional[str] = None,
                   force_demo: bool = False) -> Rule:
    """
    Convert a policy to a structured Rule.

    If a live LLM is configured and force_demo=False, policy text is converted
    via Bedrock or Anthropic. Otherwise the cached rule is returned when available.
    """
    if not force_demo and _llm_available():
        policy = POLICY_BY_ID.get(policy_id)
        text = policy_text or (policy.text if policy else "")
        if not text.strip():
            raise ValueError("Policy text is required for live LLM conversion.")
        source = policy.source if policy else "Provided by user."
        return _convert_with_llm(text, source, policy_id)

    if policy_id in CACHED_RULES:
        return CACHED_RULES[policy_id]

    raise ValueError(
        f"No LLM configured and no cached rule for '{policy_id}'. "
        "Configure Amazon Bedrock (AWS credentials + BEDROCK_MODEL_ID) or "
        "set ANTHROPIC_API_KEY for direct Anthropic access."
    )


def conversion_mode() -> str:
    provider = active_llm_provider()
    if provider == "bedrock":
        model = os.environ.get("BEDROCK_MODEL_ID", DEFAULT_BEDROCK_MODEL)
        region = (
            os.environ.get("BEDROCK_REGION")
            or os.environ.get("AWS_REGION")
            or "us-east-1"
        )
        return f"LLM (Amazon Bedrock — {model} @ {region})"
    if provider == "anthropic":
        return "LLM (Anthropic direct)"
    return "Demo (cached rules)"
