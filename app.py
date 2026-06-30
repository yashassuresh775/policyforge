"""
app.py
======
PolicyForge hackathon demo — multi-tab UI with glass-box explainability,
claim sandbox, governance linting, and coverage analytics.

Run:
    pip install -r requirements.txt
    python3 -m streamlit run app.py
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any, Dict, List, Optional, Tuple

import streamlit as st

import os

from src.policyforge import (
    POLICIES, POLICY_BY_ID, SAMPLE_CLAIMS, CLAIM_HISTORY,
    RULE_REVISIONS, POLICY_TEXT_REVISIONS,
    convert_policy, conversion_mode, active_llm_provider, BEDROCK_MODELS,
    evaluate, evaluate_explain,
    generate_python, lint_rule, lint_summary, run_audit,
    trace_html, trace_lines,
    diff_rules, diff_policy_text, diff_html,
    generate_audit_pdf, generate_diff_pdf, pdf_available,
)
from src.policyforge.rag import retrieve_similar_policies
from src.policyforge.builder import build_rule

st.set_page_config(
    page_title="PolicyForge",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .metric-card { background: linear-gradient(135deg,#1e3a5f 0%,#0f172a 100%);
        padding:1rem 1.2rem;border-radius:10px;color:white;margin-bottom:0.5rem; }
    .metric-card h3 { margin:0;font-size:1.6rem; }
    .metric-card p { margin:0;opacity:0.85;font-size:0.85rem; }
    .badge { display:inline-block;padding:2px 8px;border-radius:12px;
        font-size:0.75rem;font-weight:600; }
    .badge-deny { background:#fecaca;color:#991b1b; }
    .badge-flag { background:#fed7aa;color:#9a3412; }
    .badge-pass { background:#bbf7d0;color:#166534; }
</style>
""", unsafe_allow_html=True)


def _badge(action: str, violated: bool) -> str:
    if not violated:
        return '<span class="badge badge-pass">PASS</span>'
    cls = "badge-deny" if action == "DENY" else "badge-flag"
    return f'<span class="badge {cls}">{action}</span>'


def _load_rules(force_demo: bool) -> list:
    return [convert_policy(p.policy_id, force_demo=force_demo) for p in POLICIES]


def _build_claim_from_sandbox(
    claim_id: str, dos: date, age: int, sex: str, lines: List[Dict],
    hist_code: str, hist_date: Optional[date],
) -> Tuple[Dict[str, Any], List[Dict]]:
    claim = {
        "claim_id": claim_id,
        "patient": {"id": "SANDBOX", "age": age, "sex": sex},
        "date_of_service": dos.isoformat(),
        "lines": [
            {
                "line": i + 1,
                "code": str(row.get("code", "")).strip(),
                "modifiers": [
                    m.strip() for m in str(row.get("modifiers", "")).split(",") if m.strip()
                ],
                "units": int(row.get("units", 1) or 1),
            }
            for i, row in enumerate(lines)
            if str(row.get("code", "")).strip()
        ],
    }
    history: List[Dict] = []
    if hist_code.strip() and hist_date:
        history = [{"code": hist_code.strip(), "date": hist_date.isoformat()}]
    return claim, history


def _rule_pack(rule) -> Dict[str, str]:
    lint_issues = lint_rule(rule)
    return {
        "rule.json": json.dumps(rule.to_dict(), indent=2),
        "rule.py": generate_python(rule),
        "lint_report.json": json.dumps([i.to_dict() for i in lint_issues], indent=2),
        "README.txt": (
            f"PolicyForge Rule Pack: {rule.rule_id}\n"
            f"Title: {rule.title}\n"
            f"Source: {rule.source}\n"
            f"Lint: {lint_summary(lint_issues)}\n\n"
            "Review rule.json and rule.py before production deployment.\n"
        ),
    }


with st.sidebar:
    st.title("🩺 PolicyForge")
    st.caption("Written policy → executable, auditable rules")
    mode = conversion_mode()
    st.info(f"**{mode}**")
    if active_llm_provider() == "bedrock":
        bedrock_choice = st.selectbox(
            "Bedrock model",
            list(BEDROCK_MODELS.keys()),
            format_func=lambda k: k.replace("-", " ").title(),
        )
        os.environ["BEDROCK_MODEL_ID"] = BEDROCK_MODELS[bedrock_choice]
        os.environ.setdefault("AWS_PROFILE", "policyforge")
        st.caption(f"Profile ID: `{BEDROCK_MODELS[bedrock_choice]}`")
    elif mode.startswith("Demo"):
        st.caption(
            "Live LLM: set `POLICYFORGE_LLM_PROVIDER=bedrock` + AWS creds, "
            "or `ANTHROPIC_API_KEY` for direct Anthropic."
        )
    st.divider()
    page = st.radio(
        "Navigate",
        [
            "🏠 Policy Studio",
            "🧠 RAG + LLM Builder",
            "🧪 Claim Sandbox",
            "📊 Coverage Board",
            "📋 Policy Diff",
            "🔍 Glass-Box Audit",
        ],
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**Hackathon differentiators**")
    st.markdown(
        "- Glass-box explainability tree\n"
        "- Pre-deploy rule linter\n"
        "- Interactive claim sandbox\n"
        "- Full coverage matrix\n"
        "- Audit-ready rule pack export\n"
        "- Policy version diff + impact\n"
        "- One-click PDF audit report\n"
        "- RAG-grounded LLM rule builder"
    )

force_demo = mode.startswith("Demo")
pid = POLICIES[0].policy_id

if page == "🏠 Policy Studio":
    st.header("Policy Studio")
    st.caption("Convert written CMS/AMA policy prose into structured rules and reviewable Python.")

    src_tab, custom_tab = st.tabs(["Library policies", "Custom policy (LLM)"])

    with src_tab:
        labels = {p.policy_id: p.title for p in POLICIES}
        pid = st.selectbox("Policy", list(labels), format_func=lambda k: labels[k])
        policy = POLICY_BY_ID[pid]
        rule = convert_policy(pid, force_demo=force_demo)
        st.markdown(f"**{policy.title}**")
        st.write(policy.text)
        st.caption(f"📎 {policy.source}")

    with custom_tab:
        st.markdown(
            "Paste any billing policy prose — requires **Amazon Bedrock** or **ANTHROPIC_API_KEY**."
        )
        custom_id = st.text_input("Rule ID", value="CUSTOM_001")
        custom_text = st.text_area(
            "Policy text",
            height=160,
            placeholder="Describe the coding edit, codes, thresholds, and action (deny/flag)...",
        )
        if st.button("Convert with LLM", type="primary", disabled=force_demo):
            with st.spinner("Converting policy..."):
                try:
                    rule = convert_policy(custom_id, policy_text=custom_text, force_demo=False)
                    st.success(f"Converted → `{rule.rule_id}`")
                except Exception as exc:
                    st.error(str(exc))
                    rule = convert_policy(pid, force_demo=force_demo)
        else:
            rule = convert_policy(pid, force_demo=force_demo)
            if force_demo:
                st.warning("Demo mode — showing library policy. Set API key to convert custom text.")

    st.divider()

    col_rule, col_gov = st.columns([3, 2])

    with col_rule:
        st.subheader("Compiled artifacts")
        t_json, t_py, t_lint = st.tabs(["JSON rule", "Generated Python", "Governance lint"])
        with t_json:
            st.json(rule.to_dict())
        with t_py:
            st.code(generate_python(rule), language="python")
        with t_lint:
            issues = lint_rule(rule)
            st.caption(lint_summary(issues))
            for issue in issues:
                if issue.level == "error":
                    st.error(f"**{issue.code}** — {issue.message}")
                elif issue.level == "warn":
                    st.warning(f"**{issue.code}** — {issue.message}")
                else:
                    st.info(f"**{issue.code}** — {issue.message}")
            if st.checkbox("✅ Mark as human-reviewed (session)", key="approved"):
                st.success("Rule marked for demo deploy queue.")

    with col_gov:
        st.subheader("Live evaluation")
        claim_pick = st.selectbox(
            "Sample claim",
            SAMPLE_CLAIMS,
            format_func=lambda c: (
                f"{c['claim_id']} — {', '.join(ln['code'] for ln in c['lines'])}"
            ),
        )
        history = CLAIM_HISTORY.get(claim_pick["claim_id"], [])
        explained = evaluate_explain(rule, claim_pick, history)
        res = explained.result
        st.markdown(_badge(res.action, res.violated), unsafe_allow_html=True)
        if res.violated:
            st.error(res.message)
            st.caption(res.explanation)
        else:
            st.success(res.message)
        st.markdown("**Explainability trace**")
        st.markdown(trace_html(explained.trace, res.violated), unsafe_allow_html=True)

    st.divider()
    st.subheader("📦 Export rule pack")
    pack = _rule_pack(rule)
    exp_cols = st.columns(4)
    for col, (fname, content) in zip(exp_cols, pack.items()):
        with col:
            st.download_button(f"Download {fname}", content, fname, use_container_width=True)

    st.subheader("Quick scan — all sample claims")
    cols = st.columns(len(SAMPLE_CLAIMS))
    for col, claim in zip(cols, SAMPLE_CLAIMS):
        hist = CLAIM_HISTORY.get(claim["claim_id"], [])
        r = evaluate(rule, claim, hist)
        codes = ", ".join(f"{ln['code']}×{ln.get('units', 1)}" for ln in claim["lines"])
        with col:
            st.markdown(f"**{claim['claim_id']}**")
            st.caption(codes)
            st.markdown(_badge(r.action, r.violated), unsafe_allow_html=True)

elif page == "🧠 RAG + LLM Builder":
    st.header("RAG + LLM Rule Builder")
    st.caption(
        "Retrieve similar library policies to ground the LLM, then draft → lint → refine."
    )

    _RAG_SAMPLES = {
        "MUE — office visit units (99213)": (
            "CUSTOM_MUE_99213",
            "CPT 99213 is reported once per date of service per provider. "
            "Billing more than 1 unit on a single date exceeds the MUE and should be flagged.",
        ),
        "PTP — chest X-ray (71046/71047)": (
            "CUSTOM_PTP_71046",
            "CPT 71046 must not be billed with CPT 71047 on the same date unless modifier 59 "
            "is on the component code. Otherwise deny the component.",
        ),
        "Frequency — wellness visit (G0438)": (
            "CUSTOM_FREQ_G0438",
            "HCPCS G0438 is covered once every 365 days. Claims within 365 days of a prior "
            "G0438 should be denied.",
        ),
    }

    col_in, col_out = st.columns([1, 1])

    with col_in:
        sample = st.selectbox("Load sample policy", ["(custom)"] + list(_RAG_SAMPLES.keys()))
        if sample == "(custom)":
            rid = st.text_input("Rule ID", value="CUSTOM_RAG_001")
            ptext = st.text_area("Policy prose", height=180)
        else:
            rid, ptext = _RAG_SAMPLES[sample]
            st.text_input("Rule ID", value=rid, disabled=True)
            st.text_area("Policy prose", value=ptext, height=180, disabled=True)

        top_k = st.slider("Retrieve top-K similar policies", 1, 4, 3)
        auto_refine = st.checkbox("Auto-refine with LLM if lint errors", value=True)
        demo_only = st.checkbox("Demo mode (RAG retrieve + nearest cached rule)", value=force_demo)

        if st.button("Build rule", type="primary", disabled=not ptext.strip()):
            with st.spinner("Retrieving context and building rule..."):
                try:
                    result = build_rule(
                        rid, ptext,
                        top_k=top_k,
                        auto_refine=auto_refine,
                        force_demo=demo_only or force_demo,
                    )
                    st.session_state["build_result"] = result
                except Exception as exc:
                    st.error(str(exc))

        if ptext.strip():
            preview = retrieve_similar_policies(ptext, top_k=top_k)
            st.subheader("Retrieved context (preview)")
            for hit in preview.hits:
                with st.expander(f"{hit.policy_id} — score {hit.score:.1f}"):
                    st.caption(f"Type: {hit.rule_type_hint} · Codes: {', '.join(hit.matched_codes) or '—'}")
                    st.write(hit.prose_excerpt[:300] + "...")

    with col_out:
        result = st.session_state.get("build_result")
        if not result:
            st.info("Build a rule to see the pipeline output.")
        else:
            st.subheader("Build pipeline")
            for step in result.steps:
                st.success(f"**{step.name}** — {step.detail}")

            st.caption(f"Mode: `{result.mode}`" + (" · refined" if result.refined else ""))
            rule = result.rule

            t1, t2, t3 = st.tabs(["Rule JSON", "Python", "Lint"])
            with t1:
                st.json(rule.to_dict())
            with t2:
                st.code(generate_python(rule), language="python")
            with t3:
                st.caption(lint_summary(result.lint_issues))
                for issue in result.lint_issues:
                    if issue.level == "error":
                        st.error(f"{issue.code}: {issue.message}")
                    elif issue.level == "warn":
                        st.warning(f"{issue.code}: {issue.message}")
                    else:
                        st.info(f"{issue.code}: {issue.message}")

            with st.expander("RAG context sent to LLM"):
                st.code(result.retrieval.context_block(), language="text")

            st.download_button(
                "Download build report JSON",
                json.dumps(result.to_dict(), indent=2),
                file_name=f"{rule.rule_id}_build_report.json",
            )

elif page == "🧪 Claim Sandbox":
    st.header("Claim Sandbox")
    st.caption("Build a custom claim and see live policy verdicts — no code required.")

    sb_left, sb_right = st.columns([1, 1])

    with sb_left:
        st.subheader("Build your claim")
        preset = st.selectbox(
            "Load preset",
            ["Blank", "C1001 (PTP violation)", "C1003 (frequency)", "C1005 (add-on)"],
        )
        presets = {
            "Blank": (date.today(), 55, "F",
                      [{"code": "", "modifiers": "", "units": 1}], "", None),
            "C1001 (PTP violation)": (date(2026, 3, 10), 58, "F",
                [{"code": "80053", "modifiers": "", "units": 1},
                 {"code": "80048", "modifiers": "", "units": 1}], "", None),
            "C1003 (frequency)": (date(2026, 4, 2), 67, "F",
                [{"code": "G0121", "modifiers": "", "units": 1}], "G0121", date(2022, 5, 1)),
            "C1005 (add-on)": (date(2026, 4, 6), 70, "F",
                [{"code": "11045", "modifiers": "", "units": 1}], "", None),
        }
        default_dos, default_age, default_sex, default_lines, default_hist_code, default_hist_date = (
            presets[preset]
        )

        dos = st.date_input("Date of service", value=default_dos)
        demo = st.columns(2)
        with demo[0]:
            age = st.number_input("Patient age", 0, 120, default_age)
        with demo[1]:
            sex = st.selectbox("Sex", ["F", "M"], index=0 if default_sex == "F" else 1)

        st.markdown("**Service lines** *(modifiers comma-separated)*")
        lines = st.data_editor(
            default_lines,
            num_rows="dynamic",
            column_config={
                "code": st.column_config.TextColumn("CPT/HCPCS"),
                "modifiers": st.column_config.TextColumn("Modifiers"),
                "units": st.column_config.NumberColumn("Units", min_value=1),
            },
            use_container_width=True,
            key="sandbox_lines",
        )

        st.markdown("**Prior history** *(for frequency rules)*")
        hcol1, hcol2 = st.columns(2)
        with hcol1:
            hist_code = st.text_input("Prior code", value=default_hist_code or "")
        with hcol2:
            hist_date = st.date_input(
                "Prior date",
                value=default_hist_date or date(2020, 1, 1),
                disabled=not hist_code.strip(),
            )

        claim, history = _build_claim_from_sandbox(
            "SANDBOX", dos, age, sex, lines,
            hist_code, hist_date if hist_code.strip() else None,
        )

    with sb_right:
        st.subheader("Live verdicts")
        st.json(claim)
        if history:
            st.caption(f"History: {history}")

        rules = _load_rules(force_demo=True)
        for r in rules:
            explained = evaluate_explain(r, claim, history)
            res = explained.result
            with st.expander(f"{r.rule_id} — {_badge(res.action, res.violated)}", expanded=res.violated):
                if res.violated:
                    st.write(res.message)
                    st.caption(res.explanation)
                st.markdown(trace_html(explained.trace, res.violated), unsafe_allow_html=True)

elif page == "📊 Coverage Board":
    st.header("Coverage Board")
    st.caption("Rules × claims matrix — see your entire policy library at a glance.")

    rules = _load_rules(force_demo=True)
    report = run_audit(rules, SAMPLE_CLAIMS, CLAIM_HISTORY)

    pdf_col, _ = st.columns([1, 3])
    with pdf_col:
        if pdf_available():
            try:
                audit_pdf = generate_audit_pdf(
                    report, rules, SAMPLE_CLAIMS, CLAIM_HISTORY,
                )
                st.download_button(
                    "📄 Download audit PDF",
                    audit_pdf,
                    file_name=f"policyforge_audit_{date.today().isoformat()}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(f"PDF generation failed: {exc}")
        else:
            st.warning("Install fpdf2 for PDF export: `pip install fpdf2`")

    m1, m2, m3, m4 = st.columns(4)
    with m1:
        st.markdown(
            f'<div class="metric-card"><h3>{report.total_checks}</h3><p>Total checks</p></div>',
            unsafe_allow_html=True,
        )
    with m2:
        st.markdown(
            f'<div class="metric-card"><h3>{report.violations}</h3><p>Violations</p></div>',
            unsafe_allow_html=True,
        )
    with m3:
        st.markdown(
            f'<div class="metric-card"><h3>{report.denies}</h3><p>Auto-denies</p></div>',
            unsafe_allow_html=True,
        )
    with m4:
        pct = f"{report.violation_rate:.0%}"
        st.markdown(
            f'<div class="metric-card"><h3>{pct}</h3><p>Hit rate</p></div>',
            unsafe_allow_html=True,
        )

    matrix = report.violation_matrix()
    claim_ids = [c["claim_id"] for c in SAMPLE_CLAIMS]
    rule_ids = [r.rule_id for r in rules]

    grid = []
    for cid in claim_ids:
        row = {"claim": cid}
        for rid in rule_ids:
            row[rid] = matrix.get(cid, {}).get(rid, "—")
        grid.append(row)

    st.dataframe(grid, use_container_width=True, hide_index=True)

    st.subheader("Violation detail")
    violations = [r for r in report.rows if r.violated]
    if violations:
        st.dataframe(
            [{"claim": r.claim_id, "rule": r.rule_id,
              "action": r.action, "reason": r.explanation}
             for r in violations],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.success("No violations across the sample set.")

elif page == "📋 Policy Diff":
    st.header("Policy Version Diff")
    st.caption(
        "Compare archived rule versions — see metadata changes, logic diffs, "
        "and which sample claims would get a different verdict."
    )

    diff_policy_id = st.selectbox(
        "Policy",
        list(RULE_REVISIONS.keys()),
        format_func=lambda k: POLICY_BY_ID[k].title if k in POLICY_BY_ID else k,
    )
    versions = RULE_REVISIONS[diff_policy_id]
    vlabels = list(versions.keys())

    dc1, dc2 = st.columns(2)
    with dc1:
        label_a = st.selectbox("Before (version A)", vlabels, index=0, key="diff_a")
    with dc2:
        default_b = 1 if len(vlabels) > 1 else 0
        label_b = st.selectbox("After (version B)", vlabels, index=default_b, key="diff_b")

    rule_a = versions[label_a]
    rule_b = versions[label_b]
    diff = diff_rules(
        rule_a, rule_b, label_a, label_b,
        claims=SAMPLE_CLAIMS, histories=CLAIM_HISTORY,
    )

    st.markdown(diff_html(diff), unsafe_allow_html=True)

    text_revs = POLICY_TEXT_REVISIONS.get(diff_policy_id, {})
    if label_a in text_revs and label_b in text_revs:
        with st.expander("Written policy prose diff"):
            prose_diff = diff_policy_text(text_revs[label_a], text_revs[label_b], label_a, label_b)
            st.code("".join(prose_diff) or "(no prose changes)", language="diff")

    dcol1, dcol2, dcol3 = st.columns(3)
    with dcol1:
        st.json(rule_a.to_dict())
        st.caption(f"**{label_a}**")
    with dcol2:
        st.json(rule_b.to_dict())
        st.caption(f"**{label_b}**")
    with dcol3:
        if pdf_available():
            try:
                prose = None
                if label_a in text_revs and label_b in text_revs:
                    prose = diff_policy_text(text_revs[label_a], text_revs[label_b], label_a, label_b)
                diff_pdf = generate_diff_pdf(diff, prose)
                st.download_button(
                    "📄 Download diff PDF",
                    diff_pdf,
                    file_name=f"policyforge_diff_{diff_policy_id}_{date.today().isoformat()}.pdf",
                    mime="application/pdf",
                    type="primary",
                    use_container_width=True,
                )
            except Exception as exc:
                st.error(str(exc))
        else:
            st.warning("Install fpdf2 for PDF export.")

    if diff.claim_impacts:
        st.subheader("Affected claims")
        st.dataframe(
            [i.to_dict() for i in diff.claim_impacts],
            use_container_width=True,
            hide_index=True,
        )
    elif not diff.identical:
        st.info("Logic or metadata changed, but no sample claim verdicts differ.")

else:
    st.header("Glass-Box Audit")
    st.caption("Deep-dive explainability — every branch of the condition tree, evaluated.")

    rules = _load_rules(force_demo=True)
    rule_labels = {r.rule_id: r.title for r in rules}
    claim_labels = {
        c["claim_id"]: f"{c['claim_id']} — {', '.join(ln['code'] for ln in c['lines'])}"
        for c in SAMPLE_CLAIMS
    }

    ac1, ac2 = st.columns(2)
    with ac1:
        audit_rule = st.selectbox("Rule", list(rule_labels), format_func=lambda k: rule_labels[k])
    with ac2:
        audit_claim_id = st.selectbox(
            "Claim", list(claim_labels), format_func=lambda k: claim_labels[k],
        )

    rule = next(r for r in rules if r.rule_id == audit_rule)
    claim = next(c for c in SAMPLE_CLAIMS if c["claim_id"] == audit_claim_id)
    history = CLAIM_HISTORY.get(audit_claim_id, [])

    explained = evaluate_explain(rule, claim, history)
    res = explained.result

    st.markdown(f"### Verdict: {_badge(res.action, res.violated)}", unsafe_allow_html=True)
    if res.violated:
        st.error(res.message)
    else:
        st.success(res.message)

    t_vis, t_text, t_policy = st.tabs(["Visual tree", "Text trace", "Source policy"])
    with t_vis:
        st.markdown(trace_html(explained.trace, res.violated), unsafe_allow_html=True)
    with t_text:
        st.code("\n".join(trace_lines(explained.trace)), language="text")
    with t_policy:
        pol = POLICY_BY_ID.get(audit_rule)
        if pol:
            st.write(pol.text)
            st.caption(pol.source)
        else:
            st.info("No library prose for this rule ID.")

    st.divider()
    st.subheader("Condition logic (JSON)")
    st.json(rule.logic)
