# PolicyForge

**Convert written healthcare billing/coding policy into executable, auditable rules — and run them against claims.**

PolicyForge is a hackathon proof-of-concept for the topic *Content Management in
Health Care: Conversion of Written Policy into Programming Languages, Rules,
Features, or Models.* It demonstrates the full arc in one small pipeline:

```
Written policy (English)  ──►  Structured rule (JSON)  ──►  Generated Python  ──►  Claim verdict (DENY / FLAG / PASS + reason)
        (NLP/LLM)                  (machine-readable)         (policy as code)         (executed by the engine)
```

## Why it matters
Payers and integrity vendors maintain enormous libraries of payment policies and
coding edits that live as prose in manuals and bulletins. Turning that prose into
governed, testable, version-controlled logic is slow and manual. PolicyForge shows
how an LLM can do the first-draft conversion while a deterministic engine provides
safe, explainable execution — keeping a human in the loop for review.

## Quick start (zero dependencies for the core)
```bash
python cli.py list                 # list policies
python cli.py convert FREQ_G0121   # see structured rule + generated Python
python cli.py run                  # evaluate all rules against all sample claims
python -m pytest -q                # run the test suite (pip install pytest)
```

## Interactive demo (used in the video)
```bash
pip install -r requirements.txt
streamlit run app.py
```

## Live LLM conversion (optional)
By default the demo uses cached rules so it runs offline and reproducibly.

### Amazon Bedrock (recommended for AWS teams)
```bash
pip install boto3
export POLICYFORGE_LLM_PROVIDER=bedrock
export AWS_REGION=us-east-1
export BEDROCK_MODEL_ID=anthropic.claude-3-5-sonnet-20241022-v2:0
# AWS credentials via ~/.aws/credentials, AWS_PROFILE, or IAM role
python3 -m streamlit run app.py
```

Enable model access in the [Bedrock console](https://console.aws.amazon.com/bedrock/) for your chosen Claude model.

### Anthropic API (direct)
```bash
pip install anthropic
export POLICYFORGE_LLM_PROVIDER=anthropic
export ANTHROPIC_API_KEY=sk-...
python3 -m streamlit run app.py
```

### Provider selection
| `POLICYFORGE_LLM_PROVIDER` | Behavior |
|---|---|
| `auto` (default) | Bedrock if AWS is configured, else Anthropic if API key set |
| `bedrock` | Amazon Bedrock only |
| `anthropic` | Direct Anthropic API only |

## Hackathon differentiators
| Feature | What it does |
|---|---|
| **Glass-box explainability** | Color-coded condition tree shows exactly which branches fired |
| **Governance linter** | Pre-deploy checks (missing citation, unknown operators, etc.) |
| **Claim sandbox** | Build custom claims in the UI and see live verdicts |
| **Coverage board** | Rules × claims matrix with violation analytics |
| **Rule pack export** | Download JSON + Python + lint report for compliance review |
| **Custom policy (LLM)** | Paste arbitrary policy prose and convert live |
| **Policy version diff** | Compare rule revisions with logic diff and claim impact analysis |
| **One-click PDF audit** | Download full audit or diff report for compliance archives |
| **RAG + LLM builder** | Retrieve similar policies to ground Sonnet; draft → lint → refine |

## How it works
| Module | Role |
|---|---|
| `converter.py` | Policy text → structured `Rule` (LLM, with cached fallback) |
| `rag.py` | Retrieve similar library policies to ground LLM conversion |
| `builder.py` | Multi-step pipeline: RAG → draft → lint → LLM refine |
| `schema.py` | The declarative rule + condition grammar |
| `engine.py` | Safe executor — walks the condition tree, no `eval` of policy logic |
| `codegen.py` | Renders the same rule as standalone, reviewable Python |
| `lint.py` | Pre-deployment governance checks on converted rules |
| `audit.py` | Batch evaluation and coverage matrix across rules × claims |
| `explain_ui.py` | Renders glass-box evaluation traces for the UI |
| `diff.py` | Version comparison — metadata, logic diff, claim impact |
| `report.py` | One-click PDF audit and diff reports |
| `library.py` | Example policies, cached rules, and sample claims |

## Project layout
```
policyforge/
├── app.py                 # Streamlit demo UI
├── cli.py                 # command-line demo
├── docs/
│   └── ARCHITECTURE.md    # full system architecture (Mermaid diagrams)
├── presentation/
│   ├── build_deck.py              # regenerates PowerPoint + PNG
│   ├── architecture_diagram.py    # one-page architecture PNG
│   ├── architecture_one_page.png
│   ├── SPEAKER_NOTES.md           # full presenter script
│   └── PolicyForge_Hackathon.pptx # includes embedded speaker notes
├── requirements.txt
├── src/policyforge/       # the library
│   ├── schema.py  engine.py  codegen.py  converter.py  library.py
│   └── lint.py  diff.py  audit.py  report.py  explain_ui.py
└── tests/
```

### Regenerate the hackathon deck
```bash
pip install python-pptx matplotlib
python3 presentation/build_deck.py
```

View speaker notes in PowerPoint: **View → Notes** or read `presentation/SPEAKER_NOTES.md`.

## Scope & honesty
This is a proof of concept. The example code pairs and thresholds are
representative; production use requires sourcing live CMS/AMA edit tables,
broader code coverage, and human review of every generated rule before
deployment. Policy citations are included in `library.py`.
