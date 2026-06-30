#!/usr/bin/env python3
"""Generate one-page PolicyForge architecture PNG for slides and handouts."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

OUT = Path(__file__).parent / "architecture_one_page.png"

NAVY = "#1e3a5f"
TEAL = "#0d9488"
SLATE = "#475569"
LIGHT = "#f1f5f9"
WHITE = "#ffffff"


def _box(ax, x, y, w, h, text, face=LIGHT, edge=NAVY, fontsize=9, bold=False):
    patch = FancyBboxPatch(
        (x, y), w, h,
        boxstyle="round,pad=0.02,rounding_size=0.08",
        linewidth=1.5, edgecolor=edge, facecolor=face,
    )
    ax.add_patch(patch)
    weight = "bold" if bold else "normal"
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fontsize, color=NAVY, weight=weight, wrap=True)


def _arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch(
        (x1, y1), (x2, y2),
        arrowstyle="-|>", mutation_scale=12,
        linewidth=1.8, color=TEAL,
    ))


def build(path: Path | None = None) -> Path:
    path = path or OUT
    fig, ax = plt.subplots(figsize=(16, 10), dpi=150)
    ax.set_xlim(0, 16)
    ax.set_ylim(0, 10)
    ax.axis("off")
    fig.patch.set_facecolor(WHITE)

    # Title bar
    ax.add_patch(FancyBboxPatch(
        (0.3, 9.0), 15.4, 0.75,
        boxstyle="round,pad=0.01", facecolor=NAVY, edgecolor=NAVY,
    ))
    ax.text(8, 9.38, "PolicyForge — System Architecture (One Page)",
            ha="center", va="center", fontsize=16, color=WHITE, weight="bold")
    ax.text(8, 8.75, "Written policy → structured rule → safe execution → auditable verdict",
            ha="center", va="center", fontsize=10, color=SLATE)

    # Layer labels
    layers = [
        (8.2, "INPUT"),
        (6.8, "CONVERSION"),
        (5.4, "ARTIFACTS"),
        (4.0, "EXECUTION"),
        (2.6, "GOVERNANCE"),
        (1.2, "UI"),
    ]
    for y, label in layers:
        ax.text(0.45, y + 0.35, label, fontsize=8, color=TEAL, weight="bold", rotation=90, va="center")

    # INPUT row
    _box(ax, 1.2, 8.0, 2.4, 0.9, "Written Policy\n(CMS / NCCI prose)", fontsize=8)
    _box(ax, 4.0, 8.0, 2.4, 0.9, "Policy Revisions\n(v1 → v2)", fontsize=8)
    _box(ax, 6.8, 8.0, 2.4, 0.9, "Claims +\nHistory", fontsize=8)

    # CONVERSION
    _box(ax, 1.2, 6.6, 2.8, 1.0, "Amazon Bedrock\nClaude Sonnet 4.6", face="#ccfbf1", fontsize=8, bold=True)
    _box(ax, 4.2, 6.6, 2.2, 1.0, "Cached Rules\n(offline demo)", fontsize=8)
    _box(ax, 6.6, 6.6, 2.6, 1.0, "converter.py\nstructured prompt", fontsize=8)
    _box(ax, 9.6, 6.6, 2.8, 1.0, "Rule JSON\nschema.py", face="#e0e7ff", fontsize=8, bold=True)

    _arrow(ax, 4.0, 8.45, 2.6, 7.7)
    _arrow(ax, 5.2, 8.45, 5.3, 7.7)
    _arrow(ax, 3.0, 7.1, 4.2, 7.1)
    _arrow(ax, 6.4, 7.1, 6.6, 7.1)
    _arrow(ax, 9.2, 7.1, 9.6, 7.1)

    # ARTIFACTS
    _box(ax, 1.2, 5.2, 2.4, 0.9, "Generated Python\ncodegen.py", fontsize=8)
    _box(ax, 4.0, 5.2, 2.4, 0.9, "Governance Lint\nlint.py", fontsize=8)
    _box(ax, 6.8, 5.2, 2.4, 0.9, "Rule Pack Export\nJSON + Python", fontsize=8)
    _arrow(ax, 11.0, 7.1, 2.4, 6.15)
    _arrow(ax, 11.0, 7.0, 5.2, 6.15)
    _arrow(ax, 11.0, 6.9, 8.0, 6.15)

    # EXECUTION
    _box(ax, 1.2, 3.8, 3.0, 1.0, "Rule Engine\nengine.py (no eval)", face="#fef3c7", fontsize=8, bold=True)
    _box(ax, 4.5, 3.8, 2.6, 1.0, "Glass-box Trace\nevaluate_explain()", fontsize=8)
    _box(ax, 7.4, 3.8, 2.8, 1.0, "Verdict\nDENY / FLAG / PASS", face="#dcfce7", fontsize=8, bold=True)

    _arrow(ax, 11.0, 6.5, 2.7, 4.85)
    _arrow(ax, 8.0, 8.45, 2.7, 4.85)
    _arrow(ax, 4.2, 4.3, 4.5, 4.3)
    _arrow(ax, 7.1, 4.3, 7.4, 4.3)

    # GOVERNANCE
    _box(ax, 1.2, 2.4, 2.4, 0.9, "Policy Diff\ndiff.py", fontsize=8)
    _box(ax, 4.0, 2.4, 2.4, 0.9, "Coverage Audit\naudit.py", fontsize=8)
    _box(ax, 6.8, 2.4, 2.4, 0.9, "PDF Reports\nreport.py", fontsize=8)
    _box(ax, 9.6, 2.4, 2.8, 0.9, "Human Review\ncompliance sign-off", face="#fee2e2", fontsize=8, bold=True)

    _arrow(ax, 5.2, 8.2, 2.4, 3.35)
    _arrow(ax, 11.0, 6.3, 5.2, 3.35)
    _arrow(ax, 6.4, 3.35, 6.8, 3.35)
    _arrow(ax, 9.2, 3.35, 9.6, 3.35)

    # UI
    _box(ax, 1.2, 1.0, 3.5, 0.9, "Streamlit App\nPolicy Studio · Sandbox · Diff", fontsize=8, bold=True)
    _box(ax, 5.0, 1.0, 2.5, 0.9, "CLI Demo\ncli.py", fontsize=8)
    _box(ax, 7.8, 1.0, 4.6, 0.9, "github.com/yashassuresh775/policyforge", face=LIGHT, fontsize=7)

    # Principle callout
    ax.add_patch(FancyBboxPatch(
        (10.8, 5.0), 4.6, 3.8,
        boxstyle="round,pad=0.03", facecolor=LIGHT, edgecolor=TEAL, linewidth=2,
    ))
    ax.text(13.1, 8.4, "Design principles", ha="center", fontsize=10, weight="bold", color=NAVY)
    principles = [
        "• LLM drafts — Sonnet converts prose",
        "• Engine executes — deterministic",
        "• Humans govern — lint + review",
        "• Every verdict has a reason",
        "• Policy diff tracks CMS updates",
        "• 24 automated tests",
    ]
    for i, line in enumerate(principles):
        ax.text(11.0, 7.9 - i * 0.45, line, fontsize=8.5, color=SLATE)

    # Legend
    legend = [
        mpatches.Patch(facecolor="#ccfbf1", edgecolor=NAVY, label="LLM / AI"),
        mpatches.Patch(facecolor="#e0e7ff", edgecolor=NAVY, label="Rule contract"),
        mpatches.Patch(facecolor="#fef3c7", edgecolor=NAVY, label="Execution"),
        mpatches.Patch(facecolor="#dcfce7", edgecolor=NAVY, label="Output"),
    ]
    ax.legend(handles=legend, loc="lower right", fontsize=8, frameon=True)

    fig.tight_layout(pad=0.5)
    fig.savefig(path, dpi=150, bbox_inches="tight", facecolor=WHITE)
    plt.close(fig)
    print(f"Wrote {path}")
    return path


if __name__ == "__main__":
    build()
