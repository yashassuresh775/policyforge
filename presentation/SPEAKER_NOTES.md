# PolicyForge — Speaker Notes

**Total time:** ~8–10 minutes (or 4-minute fast demo using slides 1–3, 4, 11–12, 15)  
**Repo:** https://github.com/yashassuresh775/policyforge  
**Live demo:** http://localhost:8501 (Streamlit)

---

## Slide 1 — Title

**Say:**  
"Good [morning/afternoon]. I'm presenting **PolicyForge** — a system that converts written healthcare billing policy into executable, auditable rules. This is our submission for **Topic 3: Content Management in Health Care** — turning policy prose into programming languages and rules."

**Pause** on the tagline: *Written policy → executable rules.*

**Transition:** "Let me start with why this problem matters."

---

## Slide 2 — The Problem

**Say:**  
"Payers and integrity vendors maintain **thousands** of coding policies as **English prose** in CMS and NCCI manuals. Today, turning that text into testable logic is **manual, slow, and error-prone**."

"Teams can't just throw an LLM at claims at payment time — they need **governed, versioned rules** with an audit trail."

"When CMS updates a quarterly bulletin, compliance needs to know: **what changed** and **which claims are affected**."

**Transition:** "PolicyForge solves this with a single governed pipeline."

---

## Slide 3 — Our Solution

**Say:**  
"Four stages: **written policy** → **structured JSON rule** → **generated Python** → **claim verdict** — DENY, FLAG, or PASS — with a plain-language reason."

"Key design choice: **LLM drafts, engine executes, humans govern.** Sonnet on Amazon Bedrock does the first-draft conversion. A **deterministic engine** runs the rule safely — no `eval`, no black box."

"Every violation includes a **glass-box explanation** — which conditions fired."

**Demo tease:** "I'll show this live in a moment."

---

## Slide 4 — System Architecture (one-page PNG)

**Say:**  
"This one-page diagram is the full system — also saved as `architecture_one_page.png` in the repo."

Walk **top to bottom**:
1. **Input** — policy prose, revisions, claims with history  
2. **Conversion** — Bedrock Sonnet or cached rules → `converter.py` → Rule JSON  
3. **Artifacts** — Python codegen, linter, export pack  
4. **Execution** — safe engine, trace tree, verdict  
5. **Governance** — diff, audit matrix, PDF, human review  
6. **UI** — Streamlit and CLI  

**Transition:** "The next slide names each layer explicitly."

---

## Slide 5 — Architecture Layers

**Say:**  
"Six layers: Input, Conversion, Artifacts, Execution, Governance, UI."

"The **Rule JSON** is the contract — everything downstream is deterministic."

---

## Slide 6 — End-to-End Data Flow

**Say:**  
"Policy prose goes to the LLM — or cached rules for offline demo. Output is always the same **Rule JSON contract**."

"Before deploy: **lint** and **human review**."

"Claims and optional history feed the **engine**. Output is a verdict plus an **EvalTrace** tree."

**If live:** Open Policy Studio tab.

---

## Slide 7 — Structured Rule Model

**Say:**  
"The Rule is the **contract** between conversion and execution."

"Important convention: `logic` evaluates to **TRUE when the policy is violated** — not when it passes."

"Example on screen: PTP edit — both metabolic panels present AND no override modifier on 80048."

**Types:** PTP, MUE, FREQUENCY, ADDON, DEMOGRAPHIC.

---

## Slide 8 — Safe Execution Engine

**Say:**  
"The engine walks a **condition tree** — AND, OR, NOT, plus nine leaf operators for codes, modifiers, units, frequency, demographics."

"**No arbitrary code execution.** This is what makes it safe for a claims pipeline."

"`evaluate_explain()` returns both the verdict and a **glass-box trace** for auditors."

"`codegen.py` renders the **same logic as Python** for pull-request review."

---

## Slide 9 — LLM Conversion Layer

**Say:**  
"We support **Amazon Bedrock Claude Sonnet 4.6** — live on our AWS account — plus direct Anthropic API, plus **cached rules** for offline judging."

"Same structured system prompt enforces the JSON schema regardless of provider."

**Backup plan:** If Bedrock fails live, switch to library policy — demo still works.

---

## Slide 10 — Governance & Human-in-the-Loop

**Say:**  
"We don't auto-deploy LLM output."

"**lint.py** catches missing citations and unknown operators. **diff.py** compares policy versions and shows **claim impact**."

"Export a **rule pack** — JSON, Python, lint report. **One-click PDF** for compliance archives."

"Human marks the rule **reviewed** before promotion."

**This is our answer to 'why not just use ChatGPT?'**

---

## Slide 11 — Hackathon Differentiators

**Say:**  
"Nine things that set us apart:" — read the grid quickly or pick top 3:
- Glass-box explainability  
- Policy version diff with claim impact  
- Live Bedrock conversion  
- PDF audit trail  

---

## Slide 12 — Demo Results

**Say:**  
"Four policies, five sample claims, four violations."

"**C1001** — both panels, no modifier → **DENY**. **C1002** — modifier 59 → **PASS**."

"**C1003** — colonoscopy too soon → **DENY**. **C1004** — too many units → **FLAG**. **C1005** — add-on without primary → **DENY**."

"All covered by **24 automated tests**."

---

## Slide 13 — Live Demo Script (4 min)

**Do this live** — narrate each step:

| Step | Action | ~Time |
|------|--------|-------|
| 1 | Policy Studio → PTP policy → show JSON + Python | 45s |
| 2 | Glass-box → C1001 DENY vs C1002 PASS | 45s |
| 3 | Custom policy → paste MUE rule → Sonnet converts | 60s |
| 4 | Claim Sandbox → 2 units of 99213 → FLAG | 45s |
| 5 | Policy Diff → FREQ v1 vs v2 → claim impact | 45s |
| 6 | Coverage Board → Download audit PDF | 30s |

**Closing line after demo:** "That's prose to governed rules to auditable verdicts — in under a minute."

---

## Slide 14 — Technology Stack

**Say:**  
"Core engine is **stdlib only** — runs anywhere Python runs."

"Optional: Streamlit, boto3, fpdf2, pytest."

"**24 tests** give confidence for demo and iteration."

---

## Slide 15 — Production Roadmap

**Say:**  
"Phase 1 POC is done. Production needs live CMS feeds, EDI integration, and **always** human sign-off."

"We're honest about scope — citations are real constructs; thresholds are illustrative."

---

## Slide 16 — Close

**Say:**  
"**PolicyForge** — LLM drafts, engine executes, humans govern."

"Repo: **github.com/yashassuresh775/policyforge**"

"Happy to take questions."

---

## Q&A — Prepared answers

**Q: Why not LLM-only at claim time?**  
A: Non-deterministic, not version-controlled, not auditable. We separate draft from execute.

**Q: How accurate is Sonnet conversion?**  
A: Good first draft; linter + human review required. Cached rules show expected output.

**Q: Real CMS data?**  
A: POC uses representative examples; production would ingest quarterly NCCI tables.

**Q: What if Bedrock is down?**  
A: Cached rules + offline engine — full demo without API.
