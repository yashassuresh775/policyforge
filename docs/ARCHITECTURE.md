# PolicyForge — System Architecture

**Hackathon Topic 3:** Content Management in Health Care — Conversion of Written Policy into Programming Languages, Rules, Features, or Models.

---

## 1. Executive summary

PolicyForge is a proof-of-concept pipeline that converts **written healthcare billing/coding policy** (CMS/NCCI-style prose) into **executable, auditable rules**, then evaluates those rules against **claims** to produce **DENY / FLAG / PASS** verdicts with human-readable explanations.

**Design principle:** LLMs draft; deterministic engines execute; humans govern.

---

## 2. High-level architecture

```mermaid
flowchart TB
    subgraph INPUT["Content layer"]
        P1["Written policy<br/>(CMS / NCCI bulletins)"]
        P2["Policy revisions<br/>(v1 → v2)"]
        C1["Claims + history"]
    end

    subgraph CONVERT["Conversion layer"]
        LLM["LLM converter<br/>Bedrock Sonnet / Anthropic"]
        CACHE["Cached rules<br/>(offline demo)"]
        RULE["Structured Rule JSON<br/>schema.py"]
    end

    subgraph ARTIFACTS["Artifact layer"]
        PY["Generated Python<br/>codegen.py"]
        LINT["Governance linter<br/>lint.py"]
        PACK["Rule pack export<br/>JSON + Python + lint"]
    end

    subgraph EXECUTE["Execution layer"]
        ENG["Rule engine<br/>engine.py"]
        TRACE["Glass-box trace<br/>evaluate_explain()"]
        VERDICT["Result<br/>DENY / FLAG / PASS"]
    end

    subgraph GOVERNANCE["Governance & audit layer"]
        DIFF["Policy diff<br/>diff.py"]
        AUDIT["Coverage audit<br/>audit.py"]
        PDF["PDF reports<br/>report.py"]
    end

    subgraph UI["Presentation layer"]
        APP["Streamlit app<br/>app.py"]
        CLI["CLI demo<br/>cli.py"]
    end

    P1 --> LLM
    P1 --> CACHE
    LLM --> RULE
    CACHE --> RULE
    RULE --> PY
    RULE --> LINT
    RULE --> PACK
    RULE --> ENG
    C1 --> ENG
    ENG --> TRACE
    TRACE --> VERDICT
    P2 --> DIFF
    RULE --> DIFF
    RULE --> AUDIT
    C1 --> AUDIT
    AUDIT --> PDF
    DIFF --> PDF
    APP --> CONVERT
    APP --> EXECUTE
    APP --> GOVERNANCE
    CLI --> CONVERT
    CLI --> EXECUTE
```

---

## 3. End-to-end data flow

```mermaid
sequenceDiagram
    actor User as Compliance analyst
    participant UI as Streamlit UI
    participant Conv as converter.py
    participant Bedrock as Amazon Bedrock
    participant Schema as Rule JSON
    participant Lint as lint.py
    participant Eng as engine.py
    participant Claim as Claim data

    User->>UI: Paste / select policy prose
    UI->>Conv: convert_policy(id, text)
    alt Live LLM
        Conv->>Bedrock: Claude Sonnet (structured prompt)
        Bedrock-->>Conv: JSON rule
    else Demo mode
        Conv-->>Schema: CACHED_RULES[id]
    end
    Conv-->>Schema: Rule object
    UI->>Lint: lint_rule(rule)
    Lint-->>UI: errors / warnings
    User->>UI: Mark human-reviewed
    User->>UI: Select / build claim
    UI->>Eng: evaluate_explain(rule, claim, history)
    Eng-->>UI: Result + EvalTrace tree
    UI-->>User: DENY/FLAG/PASS + explanation
```

---

## 4. Core components

| Module | Responsibility | Dependencies |
|--------|----------------|--------------|
| `schema.py` | `Rule`, `Result`, `EvalTrace`, condition grammar | stdlib |
| `converter.py` | Prose → `Rule` via Bedrock/Anthropic or cache | boto3 / anthropic (optional) |
| `codegen.py` | `Rule` → reviewable Python source | stdlib |
| `engine.py` | Walk condition tree; leaf operators; no `eval` | stdlib |
| `lint.py` | Pre-deploy governance checks | stdlib |
| `diff.py` | Rule version diff + claim impact | stdlib |
| `audit.py` | Rules × claims batch evaluation | stdlib |
| `report.py` | PDF audit & diff reports | fpdf2 (optional) |
| `explain_ui.py` | HTML/text trace rendering | stdlib |
| `library.py` | Policies, cached rules, sample claims, revisions | stdlib |
| `app.py` | Multi-tab Streamlit demo | streamlit |
| `cli.py` | Terminal demo | stdlib |

---

## 5. Rule model (declarative contract)

A `Rule` is the **machine-readable contract** between conversion and execution:

```json
{
  "rule_id": "PTP_80048_80053",
  "title": "Basic vs. Comprehensive Metabolic Panel",
  "rule_type": "PTP",
  "source": "CMS NCCI Procedure-to-Procedure Edits",
  "logic": { "... condition tree ..." },
  "action": "DENY",
  "message": "Human-readable violation rationale"
}
```

**Convention:** `logic` evaluates to `true` when the policy is **violated**.

### Condition grammar

| Node | Meaning |
|------|---------|
| `{"all": [c1, c2]}` | AND |
| `{"any": [c1, c2]}` | OR |
| `{"not": c}` | NOT |
| `{"op": "...", ...}` | Leaf predicate |

### Leaf operators (engine)

| Operator | Use case |
|----------|----------|
| `code_present` | Code on claim |
| `codes_both_present` | PTP pair billed together |
| `modifier_present_on` | Override modifier (59, XU, …) |
| `units_exceed` | MUE unit limits |
| `addon_without_primary` | Add-on without primary CPT |
| `frequency_exceed` | Coverage frequency windows |
| `patient_age_lt` / `patient_age_ge` | Age screening rules |
| `patient_sex` | Sex-specific coverage |

---

## 6. Execution architecture

```mermaid
flowchart LR
    CLAIM["Claim dict<br/>lines, DOS, patient"]
    HIST["Optional history<br/>prior services"]
    LOGIC["Rule.logic<br/>condition tree"]
    EVAL["_eval()<br/>recursive walk"]
    OPS["_OPERATORS<br/>leaf predicates"]
    RES["Result<br/>violated, action, message"]
    TRACE["EvalTrace<br/>glass-box tree"]

    CLAIM --> EVAL
    HIST --> EVAL
    LOGIC --> EVAL
    EVAL --> OPS
    OPS --> EVAL
    EVAL --> RES
    EVAL --> TRACE
```

**Safety:** The engine only runs **whitelisted operators**. Policy logic is never passed to `eval()` or arbitrary code execution.

**Equivalence:** `codegen.py` renders the same logic as Python boolean expressions for human review in PRs.

---

## 7. LLM conversion architecture

```mermaid
flowchart TB
    ENV["Environment"]
    ENV --> P{"POLICYFORGE_LLM_PROVIDER"}
    P -->|bedrock| B["boto3 bedrock-runtime<br/>converse API"]
    P -->|anthropic| A["anthropic SDK"]
    P -->|auto| B
    P -->|auto| A
    B --> M["Claude Sonnet 4.6<br/>inference profile"]
    PROMPT["System prompt<br/>JSON schema + grammar"]
    TEXT["Policy prose"]
    PROMPT --> M
    TEXT --> M
    M --> JSON["Parse JSON → Rule.from_dict()"]
```

**Providers:**
- Amazon Bedrock: `us.anthropic.claude-sonnet-4-6` (default)
- Anthropic direct: `ANTHROPIC_API_KEY`
- Demo: `CACHED_RULES` in `library.py`

---

## 8. Governance architecture

```mermaid
flowchart TB
    RULE["Converted Rule"]
    RULE --> LINT["lint.py<br/>errors / warnings"]
    RULE --> DIFF["diff.py<br/>v1 vs v2"]
    RULE --> PACK["Export pack<br/>JSON + Python + lint"]
    LINT --> HUMAN["Human compliance review"]
    DIFF --> IMPACT["Claim impact analysis"]
    HUMAN --> DEPLOY["Promote to production"]
    AUDIT["audit.py"] --> PDF["report.py"]
    DIFF --> PDF
```

---

## 9. UI architecture (Streamlit)

| Page | Purpose |
|------|---------|
| **Policy Studio** | Convert, lint, evaluate, export |
| **Claim Sandbox** | Interactive claim builder + live verdicts |
| **Coverage Board** | Rules × claims matrix + audit PDF |
| **Policy Diff** | Version comparison + impact + diff PDF |
| **Glass-Box Audit** | Deep-dive explainability trace |

---

## 10. Deployment view (conceptual production path)

```mermaid
flowchart LR
    subgraph POC["Hackathon POC"]
        PF["PolicyForge"]
    end
    subgraph PROD["Production path"]
        CMS["CMS / AMA feeds"]
        GIT["Rule registry<br/>(Git / config DB)"]
        PIPE["Claims pipeline"]
        REV["Compliance review queue"]
    end
    CMS --> PF
    PF --> GIT
    GIT --> REV
    REV --> PIPE
    PIPE --> ENG2["PolicyForge engine"]
    ENG2 --> OUT["Deny / flag / pay"]
```

---

## 11. Non-goals (POC scope)

- Live EDI 837 ingestion
- Real-time CMS edit table sync
- Autonomous deployment without human review
- Guaranteed LLM conversion accuracy

---

## 12. Test architecture

```
tests/
├── test_engine.py           # Core rule evaluation
├── test_explain_lint_audit.py
├── test_diff_report.py
└── test_converter_providers.py
```

Run: `python3 -m pytest -q` (24 tests)
