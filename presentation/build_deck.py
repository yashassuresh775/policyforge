#!/usr/bin/env python3
"""Generate PolicyForge hackathon PowerPoint deck."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_AUTO_SHAPE_TYPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.util import Inches, Pt

OUT = Path(__file__).parent / "PolicyForge_Hackathon.pptx"

# Brand colors
NAVY = RGBColor(0x1E, 0x3A, 0x5F)
TEAL = RGBColor(0x0D, 0x94, 0x88)
SLATE = RGBColor(0x47, 0x55, 0x69)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)
RED = RGBColor(0xDC, 0x26, 0x26)
GREEN = RGBColor(0x16, 0xA3, 0x4A)


def _blank_slide(prs: Presentation, title: str, subtitle: str = ""):
    slide = prs.slides.add_slide(prs.slide_layouts[6])  # blank
    # header bar
    bar = slide.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, prs.slide_width, Inches(0.55))
    bar.fill.solid()
    bar.fill.fore_color.rgb = NAVY
    bar.line.fill.background()
    tb = slide.shapes.add_textbox(Inches(0.4), Inches(0.08), Inches(9), Inches(0.4))
    tf = tb.text_frame
    p = tf.paragraphs[0]
    p.text = title
    p.font.size = Pt(20)
    p.font.bold = True
    p.font.color.rgb = WHITE
    if subtitle:
        sb = slide.shapes.add_textbox(Inches(0.4), Inches(0.65), Inches(9), Inches(0.35))
        sp = sb.text_frame.paragraphs[0]
        sp.text = subtitle
        sp.font.size = Pt(11)
        sp.font.color.rgb = SLATE
    return slide


def _bullets(slide, items: list[str], left=0.5, top=1.2, width=9, height=5.5, size=16):
    box = slide.shapes.add_textbox(Inches(left), Inches(top), Inches(width), Inches(height))
    tf = box.text_frame
    tf.word_wrap = True
    for i, item in enumerate(items):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.text = item
        p.level = 0
        p.font.size = Pt(size)
        p.font.color.rgb = SLATE
        p.space_after = Pt(8)


def _box(slide, left, top, width, height, text, fill=LIGHT, font_size=11, bold=False, font_color=NAVY):
    shape = slide.shapes.add_shape(
        MSO_AUTO_SHAPE_TYPE.ROUNDED_RECTANGLE,
        Inches(left), Inches(top), Inches(width), Inches(height),
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    shape.line.color.rgb = NAVY
    tf = shape.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.text = text
    p.font.size = Pt(font_size)
    p.font.bold = bold
    p.font.color.rgb = font_color
    p.alignment = PP_ALIGN.CENTER
    return shape


def _arrow(slide, x1, y1, x2, y2):
    conn = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    conn.line.color.rgb = TEAL
    conn.line.width = Pt(2)


def build():
    prs = Presentation()
    prs.slide_width = Inches(10)
    prs.slide_height = Inches(7.5)

    # --- Slide 1: Title ---
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    t1 = s.shapes.add_textbox(Inches(0.8), Inches(2.2), Inches(8.5), Inches(1.2))
    p = t1.text_frame.paragraphs[0]
    p.text = "PolicyForge"
    p.font.size = Pt(48)
    p.font.bold = True
    p.font.color.rgb = WHITE
    t2 = s.shapes.add_textbox(Inches(0.8), Inches(3.3), Inches(8.5), Inches(1))
    p2 = t2.text_frame.paragraphs[0]
    p2.text = "Written Healthcare Policy → Executable, Auditable Rules"
    p2.font.size = Pt(22)
    p2.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)
    t3 = s.shapes.add_textbox(Inches(0.8), Inches(5.5), Inches(8.5), Inches(0.8))
    p3 = t3.text_frame.paragraphs[0]
    p3.text = "Hackathon Topic 3 · Content Management in Health Care"
    p3.font.size = Pt(14)
    p3.font.color.rgb = TEAL

    # --- Slide 2: Problem ---
    s = _blank_slide(prs, "The Problem")
    _bullets(s, [
        "Payers maintain thousands of billing policies as prose in CMS/NCCI manuals and bulletins.",
        "Turning that text into testable, version-controlled logic is slow, manual, and error-prone.",
        "Integrity vendors need governed rules — not black-box AI guesses at claim time.",
        "When CMS updates an edit, teams must know what changed and which claims are affected.",
    ])

    # --- Slide 3: Solution ---
    s = _blank_slide(prs, "Our Solution", "One pipeline — LLM drafts, engine executes, humans govern")
    boxes = [
        (0.4, 2.0, 1.7, 0.9, "Written\nPolicy"),
        (2.4, 2.0, 1.7, 0.9, "Structured\nRule (JSON)"),
        (4.4, 2.0, 1.7, 0.9, "Generated\nPython"),
        (6.4, 2.0, 1.7, 0.9, "Claim\nVerdict"),
    ]
    for i, (l, t, w, h, txt) in enumerate(boxes):
        fill = TEAL if i == 3 else LIGHT
        fc = WHITE if i == 3 else NAVY
        _box(s, l, t, w, h, txt, fill=fill, font_size=12, bold=True, font_color=fc)
        if i < 3:
            _arrow(s, l + w + 0.05, t + h / 2, l + w + 0.35, t + h / 2)
    _bullets(s, [
        "DENY / FLAG / PASS with plain-language explanation",
        "Glass-box trace shows exactly which conditions fired",
    ], top=3.5, size=14)

    # --- Slide 4: Architecture ---
    s = _blank_slide(prs, "System Architecture")
    layers = [
        ("Presentation", "Streamlit UI · CLI", 1.1),
        ("Conversion", "Bedrock Sonnet · Cached rules · converter.py", 2.0),
        ("Artifacts", "JSON Rule · Python codegen · Rule pack export", 2.9),
        ("Execution", "Safe engine · Glass-box trace · No eval()", 3.8),
        ("Governance", "Linter · Policy diff · Audit · PDF reports", 4.7),
    ]
    for name, desc, top in layers:
        _box(s, 0.5, top, 1.6, 0.65, name, fill=NAVY, font_size=11, bold=True, font_color=WHITE)
        _box(s, 2.3, top, 7.0, 0.65, desc, fill=LIGHT, font_size=11)

    # --- Slide 5: Data flow diagram ---
    s = _blank_slide(prs, "End-to-End Data Flow")
    flow = [
        (0.5, 1.5, "Policy prose"),
        (2.3, 1.5, "LLM / Cache"),
        (4.1, 1.5, "Rule JSON"),
        (5.9, 1.5, "Lint + Review"),
        (7.7, 1.5, "Engine"),
        (0.5, 3.2, "Claim + history"),
        (7.7, 3.2, "Verdict"),
    ]
    for i, (l, t, txt) in enumerate(flow):
        _box(s, l, t, 1.5, 0.7, txt, font_size=10)
    for x in [2.05, 3.85, 5.65, 7.45]:
        _arrow(s, x, 1.85, x + 0.2, 1.85)
    _arrow(s, 2.0, 3.55, 7.6, 3.55)
    _box(s, 7.7, 4.5, 1.5, 0.7, "Trace", fill=RGBColor(0xEE, 0xF2, 0xFF), font_size=10)
    _arrow(s, 8.45, 3.9, 8.45, 4.45)

    # --- Slide 6: Rule model ---
    s = _blank_slide(prs, "Structured Rule Model")
    _bullets(s, [
        "Declarative JSON contract between conversion and execution",
        "rule_id · title · rule_type (PTP | MUE | FREQUENCY | ADDON | DEMOGRAPHIC)",
        "source — CMS/AMA citation for audit trail",
        "logic — condition tree; TRUE = policy VIOLATED",
        "action — DENY or FLAG",
        "message — human-readable rationale",
    ], size=15)
    code = s.shapes.add_textbox(Inches(0.5), Inches(4.8), Inches(9), Inches(2))
    cp = code.text_frame.paragraphs[0]
    cp.text = '{"all": [{"op":"codes_both_present","a":"80048","b":"80053"},'
    cp.font.name = "Courier New"
    cp.font.size = Pt(10)
    cp2 = code.text_frame.add_paragraph()
    cp2.text = '      {"not": {"op":"modifier_present_on", "code":"80048", "modifiers":["59"]}}]}'
    cp2.font.name = "Courier New"
    cp2.font.size = Pt(10)

    # --- Slide 7: Engine ---
    s = _blank_slide(prs, "Safe Execution Engine")
    _bullets(s, [
        "Walks condition tree recursively — all / any / not / leaf operators",
        "9 leaf operators: code_present, codes_both_present, modifier_present_on,",
        "  units_exceed, addon_without_primary, frequency_exceed, age, sex",
        "Never executes arbitrary code — no eval() of policy logic",
        "evaluate_explain() returns verdict + glass-box EvalTrace tree",
        "codegen.py renders equivalent Python for PR review",
    ], size=14)

    # --- Slide 8: LLM ---
    s = _blank_slide(prs, "LLM Conversion Layer")
    _box(s, 0.5, 1.3, 2.5, 1.0, "Amazon Bedrock\nClaude Sonnet 4.6", fill=TEAL, font_color=WHITE, bold=True)
    _box(s, 3.3, 1.3, 2.5, 1.0, "Anthropic API\n(direct)", fill=LIGHT)
    _box(s, 6.1, 1.3, 2.5, 1.0, "Cached rules\n(offline demo)", fill=LIGHT)
    _bullets(s, [
        "Structured system prompt enforces JSON schema + condition grammar",
        "Same Rule contract regardless of provider",
        "Demo mode: reproducible cached rules for judging without API",
    ], top=2.8, size=14)

    # --- Slide 9: Governance ---
    s = _blank_slide(prs, "Governance & Human-in-the-Loop")
    items = [
        ("lint.py", "Pre-deploy checks: missing citation, unknown operators"),
        ("diff.py", "Policy v1 vs v2 — logic diff + claim impact"),
        ("Rule pack", "Export JSON + Python + lint report"),
        ("PDF", "One-click audit & diff reports for compliance archives"),
        ("Review", "Human marks rule reviewed before promotion"),
    ]
    for i, (title, desc) in enumerate(items):
        top = 1.2 + i * 0.95
        _box(s, 0.5, top, 2.0, 0.7, title, fill=NAVY, font_color=WHITE, font_size=11, bold=True)
        _box(s, 2.7, top, 6.6, 0.7, desc, font_size=11)

    # --- Slide 10: Differentiators ---
    s = _blank_slide(prs, "Hackathon Differentiators")
    cols = [
        ["Glass-box explainability", "Interactive claim sandbox", "Coverage matrix"],
        ["Policy version diff", "Governance linter", "Rule pack export"],
        ["Live Bedrock conversion", "PDF audit trail", "24 automated tests"],
    ]
    for r, row in enumerate(cols):
        for c, txt in enumerate(row):
            _box(s, 0.5 + c * 3.1, 1.3 + r * 1.5, 2.8, 1.1, txt, font_size=12, bold=True)

    # --- Slide 11: Demo results ---
    s = _blank_slide(prs, "Demo Results", "4 policies × 5 sample claims")
    results = [
        ("C1001", "80053+80048", "DENY", "PTP — no modifier"),
        ("C1002", "80053+80048+59", "PASS", "PTP — valid override"),
        ("C1003", "G0121 + history", "DENY", "Frequency — too soon"),
        ("C1004", "11042×3", "FLAG", "MUE — units exceed"),
        ("C1005", "11045 only", "DENY", "Add-on — no primary"),
    ]
    headers = ["Claim", "Codes", "Verdict", "Rule"]
    for c, h in enumerate(headers):
        _box(s, 0.5 + c * 2.3, 1.2, 2.1, 0.45, h, fill=NAVY, font_color=WHITE, font_size=10, bold=True)
    for r, row in enumerate(results):
        for c, val in enumerate(row):
            color = LIGHT
            if c == 2:
                color = RGBColor(0xFE, 0xF2, 0xF2) if val == "DENY" else (
                    RGBColor(0xFF, 0xED, 0xD5) if val == "FLAG" else RGBColor(0xF0, 0xFD, 0xF4)
                )
            _box(s, 0.5 + c * 2.3, 1.75 + r * 0.65, 2.1, 0.55, val, fill=color, font_size=10)

    # --- Slide 12: Demo script ---
    s = _blank_slide(prs, "Live Demo Script (4 min)")
    _bullets(s, [
        "1. Policy Studio — PTP library policy → JSON + Python",
        "2. Glass-box — C1001 DENY vs C1002 PASS (explainability tree)",
        "3. Custom policy — paste MUE rule → Bedrock Sonnet converts live",
        "4. Claim Sandbox — build claim → live verdict",
        "5. Policy Diff — FREQ v1 vs v2 → claim impact changes",
        "6. Coverage Board → Download audit PDF",
    ], size=15)

    # --- Slide 13: Tech stack ---
    s = _blank_slide(prs, "Technology Stack")
    _box(s, 0.5, 1.3, 4.2, 2.5, "Core (zero deps)\nPython 3 · schema · engine\ncodegen · lint · diff · audit", font_size=13)
    _box(s, 5.0, 1.3, 4.2, 2.5, "Optional\nStreamlit · boto3/Bedrock\nfpdf2 · pytest", font_size=13)
    _box(s, 0.5, 4.2, 8.7, 1.5,
         "24 tests · CLI + Streamlit · Offline demo mode\n"
         "Amazon Bedrock Claude Sonnet 4.6 for live conversion",
         font_size=13, bold=True)

    # --- Slide 14: Roadmap ---
    s = _blank_slide(prs, "Production Roadmap")
    _bullets(s, [
        "Phase 1 (POC): Manual review queue, rule registry, sample claims ✓",
        "Phase 2: Live CMS/NCCI edit table ingestion",
        "Phase 3: EDI 837 claim pipeline integration",
        "Phase 4: Continuous diff on quarterly CMS bulletin updates",
        "Always: Human compliance sign-off before rule deployment",
    ])

    # --- Slide 15: Close ---
    s = prs.slides.add_slide(prs.slide_layouts[6])
    bg = s.shapes.add_shape(MSO_AUTO_SHAPE_TYPE.RECTANGLE, 0, 0, prs.slide_width, prs.slide_height)
    bg.fill.solid()
    bg.fill.fore_color.rgb = NAVY
    bg.line.fill.background()
    t = s.shapes.add_textbox(Inches(0.8), Inches(2.5), Inches(8.5), Inches(1.5))
    p = t.text_frame.paragraphs[0]
    p.text = "PolicyForge"
    p.font.size = Pt(40)
    p.font.bold = True
    p.font.color.rgb = WHITE
    p2 = t.text_frame.add_paragraph()
    p2.text = "LLM drafts  ·  Engine executes  ·  Humans govern"
    p2.font.size = Pt(22)
    p2.font.color.rgb = TEAL
    q = s.shapes.add_textbox(Inches(0.8), Inches(5.0), Inches(8.5), Inches(0.8))
    qp = q.text_frame.paragraphs[0]
    qp.text = "Questions?"
    qp.font.size = Pt(18)
    qp.font.color.rgb = RGBColor(0x94, 0xA3, 0xB8)

    prs.save(OUT)
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    build()
