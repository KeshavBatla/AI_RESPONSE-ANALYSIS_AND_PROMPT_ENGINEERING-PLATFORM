"""Generate all 12 publication-grade vector PDF and PNG diagrams for ResponseLens.

Outputs:
- Vector PDFs -> ../assets/diagrams/*.pdf (for LaTeX inclusion)
- High-DPI PNGs -> ../../docs/assets/diagrams/*.png (for MkDocs documentation)
"""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Ellipse, FancyArrowPatch, FancyBboxPatch, Polygon

ROOT = Path(__file__).resolve().parents[2]
PDF_OUT = ROOT / "project-report-final" / "assets" / "diagrams"
PNG_OUT = ROOT / "docs" / "assets" / "diagrams"
PDF_OUT.mkdir(parents=True, exist_ok=True)
PNG_OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#172b3a"
TEAL = "#087e82"
TEAL_DARK = "#066366"
TEAL_SOFT = "#eaf6f6"
SLATE_SOFT = "#eef4f6"
AMBER_SOFT = "#fff7e4"
AMBER_EDGE = "#c58723"
GREEN_SOFT = "#eaf6ef"
GREEN_EDGE = "#1c7c54"
ROSE_SOFT = "#fdeeed"
ROSE_EDGE = "#b13a34"
GREY = "#4b5f69"


def new_canvas(title: str, subtitle: str = "", w: float = 13.0, h: float = 7.4):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, w)
    ax.set_ylim(0, h)
    ax.axis("off")
    ax.text(
        w / 2,
        h - 0.32,
        title,
        ha="center",
        va="center",
        fontsize=15,
        fontweight="bold",
        color=NAVY,
    )
    if subtitle:
        ax.text(
            w / 2,
            h - 0.65,
            subtitle,
            ha="center",
            va="center",
            fontsize=9.5,
            color=GREY,
        )
    return fig, ax


def save_both(fig, stem: str) -> None:
    fig.tight_layout(pad=0.35)
    fig.savefig(PDF_OUT / f"{stem}.pdf", bbox_inches="tight")
    fig.savefig(PNG_OUT / f"{stem}.png", dpi=200, bbox_inches="tight")
    plt.close(fig)


def box(
    ax,
    x: float,
    y: float,
    w: float,
    h: float,
    text: str,
    *,
    fill: str = SLATE_SOFT,
    edge: str = NAVY,
    lw: float = 1.6,
    fontsize: float = 9.5,
    bold_first: bool = True,
    dashed: bool = False,
    rounded: bool = True,
):
    ls = "--" if dashed else "-"
    if rounded:
        patch = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="round,pad=0.04,rounding_size=0.12",
            facecolor=fill,
            edgecolor=edge,
            linewidth=lw,
            linestyle=ls,
        )
    else:
        patch = FancyBboxPatch(
            (x, y),
            w,
            h,
            boxstyle="square,pad=0.02",
            facecolor=fill,
            edgecolor=edge,
            linewidth=lw,
            linestyle=ls,
        )
    ax.add_patch(patch)
    lines = text.split("\n")
    if bold_first and len(lines) > 1:
        top_y = y + h * 0.5 + (len(lines) - 1) * 0.105
        ax.text(
            x + w / 2,
            top_y,
            lines[0],
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold",
            color=NAVY,
        )
        rest = "\n".join(lines[1:])
        ax.text(
            x + w / 2,
            y + h * 0.42,
            rest,
            ha="center",
            va="center",
            fontsize=fontsize - 0.8,
            color="#293d47",
            linespacing=1.32,
        )
    else:
        ax.text(
            x + w / 2,
            y + h / 2,
            text,
            ha="center",
            va="center",
            fontsize=fontsize,
            fontweight="bold" if bold_first else "normal",
            color=NAVY,
            linespacing=1.35,
        )


def oval(ax, x: float, y: float, w: float, h: float, text: str, *, fill=TEAL_SOFT, edge=TEAL, fontsize=9.2):
    patch = Ellipse((x + w / 2, y + h / 2), w, h, facecolor=fill, edgecolor=edge, linewidth=1.6)
    ax.add_patch(patch)
    ax.text(
        x + w / 2,
        y + h / 2,
        text,
        ha="center",
        va="center",
        fontsize=fontsize,
        color=NAVY,
        fontweight="bold",
        linespacing=1.3,
    )


def datastore(ax, x: float, y: float, w: float, h: float, label: str, *, fill=AMBER_SOFT, edge=AMBER_EDGE):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="square,pad=0", facecolor=fill, edgecolor="none"))
    ax.plot([x, x + w], [y + h, y + h], color=edge, lw=1.8)
    ax.plot([x, x + w], [y, y], color=edge, lw=1.8)
    ax.plot([x, x], [y, y + h], color=edge, lw=1.8)
    ax.text(x + w / 2, y + h / 2, label, ha="center", va="center", fontsize=9.0, color=NAVY, fontweight="bold")


def arrow(
    ax,
    start: tuple[float, float],
    end: tuple[float, float],
    label: str = "",
    *,
    curve: float = 0.0,
    dashed: bool = False,
    color: str = GREY,
    label_pos: tuple[float, float] | None = None,
    fontsize: float = 8.2,
):
    ls = "--" if dashed else "-"
    ax.add_patch(
        FancyArrowPatch(
            start,
            end,
            arrowstyle="-|>",
            mutation_scale=13,
            linewidth=1.4,
            linestyle=ls,
            color=color,
            connectionstyle=f"arc3,rad={curve}",
        )
    )
    if label:
        mx, my = label_pos if label_pos else ((start[0] + end[0]) / 2, (start[1] + end[1]) / 2)
        ax.text(
            mx,
            my,
            label,
            ha="center",
            va="center",
            fontsize=fontsize,
            color="#2c3e50",
            bbox={"facecolor": "white", "edgecolor": "none", "pad": 1.8},
        )


def stick_actor(ax, cx: float, cy: float, label: str):
    ax.add_patch(Circle((cx, cy + 0.45), 0.16, facecolor="white", edgecolor=NAVY, lw=1.6))
    ax.plot([cx, cx], [cy + 0.29, cy - 0.12], color=NAVY, lw=1.6)
    ax.plot([cx - 0.22, cx + 0.22], [cy + 0.15, cy + 0.15], color=NAVY, lw=1.6)
    ax.plot([cx, cx - 0.18], [cy - 0.12, cy - 0.44], color=NAVY, lw=1.6)
    ax.plot([cx, cx + 0.18], [cy - 0.12, cy - 0.44], color=NAVY, lw=1.6)
    ax.text(cx, cy - 0.65, label, ha="center", va="center", fontsize=9.2, fontweight="bold", color=NAVY)


def diamond(ax, cx: float, cy: float, w: float = 0.65, h: float = 0.48, label: str = ""):
    pts = [(cx, cy + h / 2), (cx + w / 2, cy), (cx, cy - h / 2), (cx - w / 2, cy)]
    ax.add_patch(Polygon(pts, facecolor=AMBER_SOFT, edgecolor=AMBER_EDGE, lw=1.5))
    if label:
        ax.text(cx, cy, label, ha="center", va="center", fontsize=7.8, fontweight="bold", color=NAVY)


# ---------------------------------------------------------------------------
# 1. System Architecture
# ---------------------------------------------------------------------------
def diag_01_architecture():
    fig, ax = new_canvas(
        "ResponseLens — Production System Architecture",
        "React/Vite Frontend (Vercel) | FastAPI Backend (Render) | Gemini SDK | Heuristic Engine | SQLAlchemy ORM",
    )
    box(ax, 0.4, 3.0, 2.75, 2.4,
        "React 18 + Vite Frontend\n(Diviyansh/)\n• 4-Panel Workspace\n• Staged Loader & Retry\n• SVG Grouped Bar Chart\n• Safe Markdown + History Tab",
        fill=TEAL_SOFT, edge=TEAL)
    box(ax, 4.15, 2.6, 3.5, 3.1,
        "FastAPI REST Backend\n(KeshavBatla/backend_main.py)\n• GET /api/health\n• POST /api/generate\n• POST /api/optimize\n• POST /api/analyze & /compare\n• GET /api/history\n• IP Rate Limit & Privacy Guard",
        fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 8.75, 4.75, 3.7, 1.55,
        "Prompt Optimizer & Gemini SDK\n(prompt_optimizer.py + google-genai)\n• models.generate_content\n• <original_prompt> data delimiters\n• Structured JSON schema + 503 retry",
        fill=AMBER_SOFT, edge=AMBER_EDGE)
    box(ax, 8.75, 2.65, 3.7, 1.6,
        "Heuristic Evaluation Engine\n(Gurshant/database_analysis.py)\n• 5 metrics (0-100) + requirements\n• Fair scoring vs original prompt\n• Equal weights; signed deltas",
        fill=SLATE_SOFT, edge=NAVY)
    box(ax, 8.75, 0.65, 3.7, 1.45,
        "SQLAlchemy Persistence Layer\n• Local: SQLite (responselens.db)\n• Prod: PostgreSQL (psycopg)\n• Disabled anonymously in public mode",
        fill=ROSE_SOFT, edge=ROSE_EDGE)

    arrow(ax, (3.2, 4.55), (4.1, 4.55), "HTTPS JSON", label_pos=(3.65, 4.8))
    arrow(ax, (4.1, 3.85), (3.2, 3.85), "staged results", label_pos=(3.65, 3.58))
    arrow(ax, (7.7, 5.1), (8.7, 5.45), "3 LLM calls\n(server key)", label_pos=(8.2, 5.55))
    arrow(ax, (8.7, 4.95), (7.7, 4.55), "text / JSON", label_pos=(8.2, 4.55))
    arrow(ax, (7.7, 3.65), (8.7, 3.65), "orig & enh\nresponses", label_pos=(8.2, 3.92))
    arrow(ax, (8.7, 3.15), (7.7, 3.15), "scores + deltas", label_pos=(8.2, 2.88))
    arrow(ax, (7.7, 2.8), (8.7, 1.55), "save/list\n(if allowed)", label_pos=(8.0, 1.95))
    save_both(fig, "01_system_architecture")


# ---------------------------------------------------------------------------
# 2. Use Case Diagram
# ---------------------------------------------------------------------------
def diag_02_use_cases():
    fig, ax = new_canvas("UML Use Case Diagram — ResponseLens Platform", "Actors, System Boundary, and Implemented Capabilities", h=7.8)
    stick_actor(ax, 1.0, 4.2, "End User")
    stick_actor(ax, 11.8, 2.2, "Admin /\nDeveloper")
    box(ax, 10.6, 5.0, 2.1, 1.15, "Google Gemini API\n<<external system>>\nmodels.generate_content", fill=AMBER_SOFT, edge=AMBER_EDGE)

    # System boundary
    box(ax, 2.4, 0.55, 7.6, 6.2, "", fill="white", edge=NAVY, lw=1.8, rounded=False)
    ax.text(6.2, 6.52, "ResponseLens Platform (Final System)", ha="center", va="center", fontsize=11, fontweight="bold", color=NAVY)

    oval(ax, 2.8, 5.4, 2.5, 0.75, "Load Sample Prompt")
    oval(ax, 2.8, 4.35, 2.5, 0.75, "Enter Original Prompt")
    oval(ax, 2.8, 3.2, 2.75, 0.85, "Run 4-Panel Evaluation")
    oval(ax, 6.45, 5.2, 2.9, 0.75, "Generate Original &\nEnhanced Responses")
    oval(ax, 6.45, 4.1, 2.9, 0.75, "Optimize Prompt\n(Structured Instruction)")
    oval(ax, 6.45, 3.0, 2.9, 0.75, "Compare Metrics &\nView Grouped Chart")
    oval(ax, 2.8, 2.05, 2.5, 0.75, "Copy Output / Retry Stage")
    oval(ax, 6.45, 1.85, 2.9, 0.8, "View Evaluation History\n(Local / Token-Authorized)")
    oval(ax, 6.45, 0.8, 2.9, 0.75, "Check /api/health &\nConfigure Env / CORS")

    # Associations
    for uy in (5.77, 4.72, 3.62, 2.42):
        arrow(ax, (1.35, 4.2), (2.75, uy), "")
    arrow(ax, (1.35, 4.0), (6.4, 2.25), "")
    arrow(ax, (9.4, 5.55), (10.55, 5.55), "")
    arrow(ax, (9.4, 4.5), (10.55, 5.25), "")
    arrow(ax, (11.4, 2.2), (9.4, 2.2), "")
    arrow(ax, (11.4, 1.9), (9.4, 1.18), "")

    # Include / extend
    arrow(ax, (5.58, 3.85), (6.42, 5.4), "<<include>>", dashed=True, label_pos=(5.9, 4.95))
    arrow(ax, (5.58, 3.65), (6.42, 4.45), "<<include>>", dashed=True, label_pos=(5.95, 4.15))
    arrow(ax, (5.58, 3.45), (6.42, 3.35), "<<include>>", dashed=True, label_pos=(5.98, 3.22))
    arrow(ax, (4.05, 2.83), (4.05, 3.17), "<<extend>>", dashed=True, label_pos=(4.75, 2.98))
    save_both(fig, "02_use_case_diagram")


# ---------------------------------------------------------------------------
# 3. DFD Level 0
# ---------------------------------------------------------------------------
def diag_03_dfd_level0():
    fig, ax = new_canvas("DFD Level 0 — System Context Diagram", "External Entities and Top-Level Data Flows", h=6.4)
    box(ax, 0.5, 2.6, 2.2, 1.3, "User\n(Browser Client)", fill=AMBER_SOFT, edge=AMBER_EDGE)
    oval(ax, 4.4, 2.2, 4.0, 2.1, "0.0\nResponseLens\nPlatform\n(4-Panel Workflow &\nHeuristic Evaluation)", fill=TEAL_SOFT, edge=TEAL, fontsize=10.5)
    box(ax, 10.1, 3.6, 2.4, 1.2, "Google Gemini API\n(External LLM)", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 10.1, 1.4, 2.4, 1.2, "Evaluation Store\n(SQLite / PostgreSQL)", fill=SLATE_SOFT, edge=NAVY)

    arrow(ax, (2.75, 3.55), (4.35, 3.55), "Original prompt", label_pos=(3.55, 3.82))
    arrow(ax, (4.35, 2.85), (2.75, 2.85), "Responses, enhanced prompt,\nscores & chart", label_pos=(3.55, 2.45))
    arrow(ax, (8.45, 3.85), (10.05, 4.35), "3 prompts + system rules", label_pos=(9.25, 4.38))
    arrow(ax, (10.05, 3.85), (8.45, 3.4), "Answers + JSON opt.", label_pos=(9.25, 3.4))
    arrow(ax, (8.45, 2.55), (10.05, 2.15), "Session record\n(local / authorized)", label_pos=(9.25, 2.6))
    arrow(ax, (10.05, 1.65), (8.45, 2.2), "Saved history", label_pos=(9.25, 1.65))
    save_both(fig, "03_dfd_level0")


# ---------------------------------------------------------------------------
# 4. DFD Level 1
# ---------------------------------------------------------------------------
def diag_04_dfd_level1():
    fig, ax = new_canvas("DFD Level 1 — Core Evaluation & Persistence Pipeline", "Detailed Processing Steps and Conditional Data Store Access", h=8.0)
    box(ax, 0.35, 5.3, 1.65, 1.0, "User", fill=AMBER_SOFT, edge=AMBER_EDGE)
    oval(ax, 2.55, 5.2, 2.1, 1.2, "1.0\nValidate &\nRate-Limit")
    oval(ax, 5.3, 5.2, 2.2, 1.2, "2.0\nGenerate Orig.\nResponse", fill=GREEN_SOFT, edge=GREEN_EDGE)
    oval(ax, 8.1, 5.2, 2.2, 1.2, "3.0\nOptimize\nPrompt", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 10.9, 5.3, 1.75, 1.0, "Google\nGemini API", fill=AMBER_SOFT, edge=AMBER_EDGE)

    oval(ax, 8.1, 2.75, 2.2, 1.2, "4.0\nGenerate Enh.\nResponse", fill=GREEN_SOFT, edge=GREEN_EDGE)
    oval(ax, 4.7, 2.75, 2.5, 1.2, "5.0\nHeuristic Eval\n& Compare", fill=TEAL_SOFT, edge=TEAL)
    oval(ax, 4.7, 0.95, 2.5, 1.15, "6.0\nAccess-Controlled\nHistory", fill=SLATE_SOFT, edge=NAVY)
    datastore(ax, 8.4, 1.05, 3.3, 0.95, "D1 | evaluation_sessions\n(SQLite / PostgreSQL)")

    arrow(ax, (2.05, 5.8), (2.5, 5.8), "prompt", label_pos=(2.27, 6.08))
    arrow(ax, (4.7, 5.8), (5.25, 5.8), "clean prompt", label_pos=(4.98, 6.08))
    arrow(ax, (7.55, 5.8), (8.05, 5.8), "orig. prompt", label_pos=(7.8, 6.08))
    arrow(ax, (10.35, 5.8), (10.85, 5.8), "API calls", label_pos=(10.6, 6.08))
    arrow(ax, (6.4, 6.42), (11.75, 6.35), "Call #1 (orig. prompt)", curve=-0.16, label_pos=(9.1, 6.72))
    arrow(ax, (9.2, 5.15), (9.2, 4.0), "enhanced prompt", label_pos=(9.95, 4.58))
    arrow(ax, (11.75, 5.25), (10.35, 3.45), "enh. answer", curve=-0.18, label_pos=(11.45, 4.15))
    arrow(ax, (8.05, 3.35), (7.25, 3.35), "enh. resp", label_pos=(7.65, 3.6))
    arrow(ax, (6.1, 5.15), (6.1, 4.0), "orig. resp + prompt", label_pos=(6.95, 4.58))
    arrow(ax, (5.95, 2.7), (5.95, 2.15), "session (if allowed)", label_pos=(6.85, 2.42))
    arrow(ax, (7.25, 1.52), (8.35, 1.52), "insert / query", label_pos=(7.8, 1.75))
    arrow(ax, (4.65, 3.35), (1.15, 5.25), "4-panel outputs + comparison dashboard", curve=-0.15, label_pos=(2.45, 3.85))
    ax.text(6.5, 0.35, "Privacy Guard: When PUBLIC_DEPLOYMENT=true and ALLOW_PUBLIC_PERSISTENCE=false, D1 writes & unauthenticated reads are disabled.",
            ha="center", va="center", fontsize=8.4, color=ROSE_EDGE, bbox={"facecolor": ROSE_SOFT, "edgecolor": ROSE_EDGE, "pad": 4})
    save_both(fig, "04_dfd_level1")


# ---------------------------------------------------------------------------
# 5. Detailed Pipeline DFD (Level 2)
# ---------------------------------------------------------------------------
def diag_05_dfd_level2():
    fig, ax = new_canvas("Detailed Pipeline DFD — Prompt Optimization & Heuristic Scoring", "Data-Delimited Optimization, Transient Retry, and Requirement-Aware Scoring", h=7.4)
    box(ax, 0.4, 5.0, 2.2, 1.1, "Input Prompt\n(<= 12,000 chars)", fill=SLATE_SOFT, edge=NAVY)
    oval(ax, 3.2, 4.95, 2.3, 1.2, "3.1 Wrap in\n<original_prompt>\nData Tags", fill=TEAL_SOFT, edge=TEAL)
    oval(ax, 6.2, 4.95, 2.6, 1.2, "3.2 Gemini JSON\nSchema Call\n(+503 Retry x2)", fill=AMBER_SOFT, edge=AMBER_EDGE)
    oval(ax, 9.5, 4.95, 2.8, 1.2, "3.3 Parse & Validate\nOptimizedPromptSchema\n(+ Plain Fallback)", fill=GREEN_SOFT, edge=GREEN_EDGE)

    oval(ax, 0.5, 1.6, 2.6, 1.4, "5.1 Extract Explicit\nRequirements\n(bullets, words, code)", fill=TEAL_SOFT, edge=TEAL)
    oval(ax, 3.8, 1.6, 2.7, 1.4, "5.2 Score Original &\nEnhanced Answers\n(Same Original Prompt)", fill=SLATE_SOFT, edge=NAVY)
    oval(ax, 7.2, 1.6, 2.6, 1.4, "5.3 Compute Equal-\nWeight Means & Deltas\n(+, -, 0 Supported)", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 10.4, 1.7, 2.1, 1.2, "CompareResponse\n+ Heuristic\nDisclaimer", fill=AMBER_SOFT, edge=AMBER_EDGE)

    arrow(ax, (2.65, 5.55), (3.15, 5.55), "")
    arrow(ax, (5.55, 5.55), (6.15, 5.55), "system instr.")
    arrow(ax, (8.85, 5.55), (9.45, 5.55), "raw JSON")
    arrow(ax, (10.9, 4.9), (5.15, 3.05), "generate enhanced answer -> pass both responses", curve=-0.12, label_pos=(8.4, 4.0))
    arrow(ax, (1.5, 4.95), (1.8, 3.05), "original prompt", label_pos=(1.1, 4.0))
    arrow(ax, (3.15, 2.3), (3.75, 2.3), "reqs")
    arrow(ax, (6.55, 2.3), (7.15, 2.3), "2x5 scores")
    arrow(ax, (9.85, 2.3), (10.35, 2.3), "summary")
    save_both(fig, "05_dfd_level2_pipeline")


# ---------------------------------------------------------------------------
# 6. UML Sequence Diagram
# ---------------------------------------------------------------------------
def diag_06_sequence():
    fig, ax = new_canvas("UML Sequence Diagram — Four-Panel Evaluation Workflow", "Sequential Three-Call Gemini Pipeline with Staged UI Updates", w=13.4, h=8.7)
    lifelines = [
        (0.9, "User"),
        (2.8, "React\nDashboard"),
        (5.0, "FastAPI\nBackend"),
        (7.2, "Prompt\nOptimizer"),
        (9.4, "Gemini API\n(generate_content)"),
        (11.8, "Analyzer &\nSQLAlchemy DB"),
    ]
    top_y = 7.3
    bot_y = 0.65
    for lx, name in lifelines:
        box(ax, lx - 0.72, top_y - 0.35, 1.44, 0.7, name, fill=TEAL_SOFT if "React" in name or "Prompt" in name else SLATE_SOFT, fontsize=8.5)
        ax.plot([lx, lx], [top_y - 0.35, bot_y], color="#92a4ad", lw=1.2, ls="--")

    msgs = [
        (6.4, 0.9, 2.8, "1. Submit original prompt", False),
        (5.95, 2.8, 5.0, "2. POST /api/generate {prompt}", False),
        (5.5, 5.0, 9.4, "3. Call #1: models.generate_content(prompt)", False),
        (5.05, 9.4, 5.0, "4. Original answer text", True),
        (4.65, 5.0, 2.8, "5. 200 OK -> Render Panel 2 immediately", True),
        (4.2, 2.8, 5.0, "6. POST /api/optimize {prompt}", False),
        (3.75, 5.0, 7.2, "7. Wrap <original_prompt> + system instruction", False),
        (3.3, 7.2, 9.4, "8. Call #2: structured JSON schema request", False),
        (2.85, 9.4, 7.2, "9. {optimized_prompt, improvements}", True),
        (2.45, 5.0, 2.8, "10. 200 OK -> Render Panel 3 (Instruction)", True),
        (2.0, 2.8, 5.0, "11. POST /api/generate {optimized_prompt}", False),
        (1.6, 5.0, 9.4, "12. Call #3: generate_content(same model)", False),
        (1.2, 9.4, 5.0, "13. Enhanced answer -> Render Panel 4", True),
        (0.82, 2.8, 11.8, "14. POST /api/compare -> score vs orig. prompt + conditional DB save", False),
    ]
    for y, x1, x2, lbl, is_dashed in msgs:
        arrow(ax, (x1, y), (x2, y), lbl, dashed=is_dashed, label_pos=((x1 + x2) / 2, y + 0.14), fontsize=7.9)
    save_both(fig, "06_sequence_diagram")


# ---------------------------------------------------------------------------
# 7. UML Activity Diagram
# ---------------------------------------------------------------------------
def diag_07_activity():
    fig, ax = new_canvas("UML Activity Diagram — Staged Execution & Error Recovery", "Control Flow Across Four Workflow Stages with Retry Branching", h=8.0)
    ax.add_patch(Circle((0.9, 6.0), 0.18, facecolor=NAVY, edgecolor=NAVY))
    box(ax, 1.45, 5.6, 2.0, 0.8, "Enter / Load\nOriginal Prompt", fill=TEAL_SOFT, edge=TEAL)
    diamond(ax, 4.25, 6.0, 0.9, 0.65, "Valid?")
    box(ax, 3.25, 4.3, 2.0, 0.72, "Show Inline\nValidation Alert", fill=ROSE_SOFT, edge=ROSE_EDGE)
    box(ax, 5.4, 5.6, 2.2, 0.8, "Stage 1: Generate\nOriginal Response", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 8.2, 5.6, 2.2, 0.8, "Stage 2: Optimize\nPrompt Instruction", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 10.85, 5.6, 1.8, 0.8, "Stage 3: Generate\nEnhanced Resp.", fill=GREEN_SOFT, edge=GREEN_EDGE)

    diamond(ax, 11.75, 3.6, 0.95, 0.7, "All OK?")
    box(ax, 7.9, 3.2, 2.6, 0.85, "Stage 4: Compare Both\nvs Original Prompt", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 4.35, 3.2, 2.8, 0.85, "Display KPIs, Bar Chart,\nTable & Observations", fill=AMBER_SOFT, edge=AMBER_EDGE)
    box(ax, 1.1, 3.2, 2.5, 0.85, "Save History (if local\nor authorized token)", fill=SLATE_SOFT, edge=NAVY)

    box(ax, 7.6, 1.0, 3.5, 0.9, "Show Error Banner &\n'Retry stage' (keeps prior panels)", fill=ROSE_SOFT, edge=ROSE_EDGE)
    ax.add_patch(Circle((0.55, 3.62), 0.22, facecolor="white", edgecolor=NAVY, lw=1.6))
    ax.add_patch(Circle((0.55, 3.62), 0.13, facecolor=NAVY, edgecolor=NAVY))

    arrow(ax, (1.08, 6.0), (1.4, 6.0), "")
    arrow(ax, (3.5, 6.0), (3.77, 6.0), "")
    arrow(ax, (4.25, 5.65), (4.25, 5.07), "No", label_pos=(4.52, 5.36))
    arrow(ax, (3.2, 4.66), (2.45, 5.55), "Edit", label_pos=(2.58, 5.05))
    arrow(ax, (4.73, 6.0), (5.35, 6.0), "Yes")
    arrow(ax, (7.65, 6.0), (8.15, 6.0), "")
    arrow(ax, (10.45, 6.0), (10.8, 6.0), "")
    arrow(ax, (11.75, 5.55), (11.75, 4.0), "")
    arrow(ax, (11.25, 3.6), (10.55, 3.6), "Yes")
    arrow(ax, (7.85, 3.62), (7.2, 3.62), "")
    arrow(ax, (4.3, 3.62), (3.65, 3.62), "")
    arrow(ax, (1.05, 3.62), (0.8, 3.62), "")
    arrow(ax, (11.75, 3.22), (11.15, 1.45), "Error", label_pos=(11.9, 2.3))
    arrow(ax, (7.55, 1.45), (6.5, 5.55), "Retry from failed stage", curve=0.28, label_pos=(7.45, 4.75))
    save_both(fig, "07_activity_diagram")


# ---------------------------------------------------------------------------
# 8. UML Class Diagram
# ---------------------------------------------------------------------------
def diag_08_class_diagram():
    fig, ax = new_canvas("UML Class Diagram — Backend Schemas, Optimizer & ORM Models", "Implemented Python Classes across KeshavBatla/ and Gurshant/", h=7.8)
    box(ax, 0.4, 4.2, 3.7, 2.6,
        "backend_main.py (Schemas)\n+ GenerateRequest / Response\n+ OptimizeRequest / Response\n+ AnalyzeRequest / Response\n+ CompareRequest / Response\n+ MetricDeltas(5 ints)\n+ HistoryListResponse",
        fill=GREEN_SOFT, edge=GREEN_EDGE, rounded=False, fontsize=8.8)
    box(ax, 4.65, 4.6, 3.8, 2.2,
        "prompt_optimizer.py\n+ OptimizedPromptSchema(BaseModel)\n+ OptimizationResult(dataclass)\n+ build_optimizer_user_message()\n+ parse_optimizer_output()\n+ optimize_prompt_demo()",
        fill=TEAL_SOFT, edge=TEAL, rounded=False, fontsize=8.8)
    box(ax, 9.0, 4.4, 3.6, 2.4,
        "AIProviderError & SDK Adapter\n+ status_code: int\n+ user_detail: str\n+ call_ai_provider()\n+ _generate_gemini_text()\n+ _map_api_error()",
        fill=AMBER_SOFT, edge=AMBER_EDGE, rounded=False, fontsize=8.8)

    box(ax, 0.5, 0.7, 4.0, 2.5,
        "AnalysisResult & Evaluator\n+ relevance, clarity, conciseness: int\n+ completeness, structure: int\n+ explanations: list[str]\n+ analyze_response(prompt, resp)\n+ compare_responses(orig_p, o, e)",
        fill=SLATE_SOFT, edge=NAVY, rounded=False, fontsize=8.8)
    box(ax, 5.0, 0.7, 4.1, 2.6,
        "EvaluationSession (SQLAlchemy)\n+ id: Integer PK\n+ original_prompt / response: Text\n+ enhanced_prompt / response: Text\n+ original_scores_json / enhanced\n+ original_overall, enhanced_overall\n+ overall_delta, model, mode, created_at",
        fill=ROSE_SOFT, edge=ROSE_EDGE, rounded=False, fontsize=8.6)
    box(ax, 9.5, 0.85, 3.1, 2.25,
        "Legacy ORM Definitions\n+ PromptRecord\n+ ResponseRecord\n+ AnalysisRecord\n(retained in module;\nnot used at runtime)",
        fill="#f6f8f9", edge="#7a8b93", rounded=False, dashed=True, fontsize=8.6)

    arrow(ax, (4.15, 5.65), (4.6, 5.65), "uses")
    arrow(ax, (8.5, 5.65), (8.95, 5.65), "calls")
    arrow(ax, (2.3, 4.15), (2.3, 3.25), "delegates")
    arrow(ax, (4.55, 2.0), (4.95, 2.0), "persists")
    save_both(fig, "08_class_diagram")


# ---------------------------------------------------------------------------
# 9. Entity Relationship Diagram
# ---------------------------------------------------------------------------
def diag_09_erd():
    fig, ax = new_canvas("Entity Relationship Diagram — Implemented SQLAlchemy Schema", "Active Runtime Table (evaluation_sessions) & Legacy Week-1 Tables", h=7.4)
    box(ax, 0.5, 1.0, 5.2, 5.3,
        "evaluation_sessions  [ACTIVE RUNTIME TABLE]\n"
        "PK  id : INTEGER (autoincrement)\n"
        "    original_prompt : TEXT NOT NULL\n"
        "    original_response : TEXT NOT NULL\n"
        "    enhanced_prompt : TEXT NOT NULL\n"
        "    enhanced_response : TEXT NOT NULL\n"
        "    prompt_improvements_json : TEXT\n"
        "    original_scores_json : TEXT NOT NULL\n"
        "    enhanced_scores_json : TEXT NOT NULL\n"
        "    original_overall : FLOAT NOT NULL\n"
        "    enhanced_overall : FLOAT NOT NULL\n"
        "    overall_delta : FLOAT NOT NULL\n"
        "    model : VARCHAR(120) NOT NULL\n"
        "    mode : VARCHAR(20) NOT NULL\n"
        "    created_at : DATETIME(tz) NOT NULL",
        fill=TEAL_SOFT, edge=TEAL, rounded=False, fontsize=8.7)

    box(ax, 6.9, 4.5, 2.5, 1.7,
        "prompts [LEGACY]\nPK id : INTEGER\n   text : TEXT\n   task_type : VARCHAR\n   created_at : DATETIME",
        fill="#f6f8f9", edge="#7a8b93", rounded=False, dashed=True, fontsize=8.4)
    box(ax, 10.0, 4.5, 2.6, 1.7,
        "responses [LEGACY]\nPK id : INTEGER\nFK prompt_id -> prompts\n   text : TEXT\n   model : VARCHAR",
        fill="#f6f8f9", edge="#7a8b93", rounded=False, dashed=True, fontsize=8.4)
    box(ax, 8.4, 1.6, 3.2, 1.9,
        "analysis_results [LEGACY]\nPK id : INTEGER\nFK response_id -> responses\n   relevance, clarity : FLOAT\n   conciseness, completeness\n   structure : FLOAT",
        fill="#f6f8f9", edge="#7a8b93", rounded=False, dashed=True, fontsize=8.4)

    arrow(ax, (9.45, 5.35), (9.95, 5.35), "1 : N", dashed=True)
    arrow(ax, (11.2, 4.45), (10.3, 3.55), "1 : 1", dashed=True)
    ax.text(9.5, 0.8, "Note: evaluation_sessions powers /api/compare & /api/history on SQLite (local) and PostgreSQL (prod).",
            ha="center", va="center", fontsize=8.8, color=NAVY, fontweight="bold")
    save_both(fig, "09_erd_diagram")


# ---------------------------------------------------------------------------
# 10. Component Diagram
# ---------------------------------------------------------------------------
def diag_10_component():
    fig, ax = new_canvas("Component Diagram — Module Boundaries & Interfaces", "Workspace Directory Preservation and Library Dependencies", h=7.2)
    box(ax, 0.45, 2.2, 3.2, 3.8,
        "<<component>> Diviyansh/\n• frontend_App.jsx\n• frontend.css / index.html\n• react-markdown + remark-gfm\n• GroupedBarChart (SVG)\n• History Tab View",
        fill=TEAL_SOFT, edge=TEAL, rounded=False)
    box(ax, 4.65, 3.7, 3.4, 2.3,
        "<<component>> KeshavBatla/\n• backend_main.py (FastAPI)\n• prompt_optimizer.py\n• Pydantic v2 validation\n• Rate limiter & CORS",
        fill=GREEN_SOFT, edge=GREEN_EDGE, rounded=False)
    box(ax, 4.65, 1.0, 3.4, 2.1,
        "<<component>> Gurshant/\n• database_analysis.py\n• Heuristic Analyzer (5 metrics)\n• compare_responses()\n• SQLAlchemy ORM + NullPool",
        fill=SLATE_SOFT, edge=NAVY, rounded=False)
    box(ax, 9.1, 4.1, 3.35, 1.7,
        "<<external>> google-genai SDK\n• >=2.0.0 (tested 3.6.1)\n• models.generate_content\n• Gemini API",
        fill=AMBER_SOFT, edge=AMBER_EDGE, rounded=False)
    box(ax, 9.1, 1.2, 3.35, 1.7,
        "<<storage>> Database Drivers\n• SQLite (stdlib, local)\n• psycopg[binary] (PostgreSQL)",
        fill=ROSE_SOFT, edge=ROSE_EDGE, rounded=False)

    arrow(ax, (3.7, 4.7), (4.6, 4.7), "REST JSON\n(VITE_API_BASE_URL)", label_pos=(4.15, 5.2))
    arrow(ax, (6.35, 3.65), (6.35, 3.15), "Python import")
    arrow(ax, (8.1, 4.9), (9.05, 4.9), "HTTPS")
    arrow(ax, (8.1, 2.0), (9.05, 2.0), "SQLAlchemy")
    save_both(fig, "10_component_diagram")


# ---------------------------------------------------------------------------
# 11. Deployment Diagram
# ---------------------------------------------------------------------------
def diag_11_deployment():
    fig, ax = new_canvas("Deployment Diagram — Local Development & Production Hosting", "Dual-Target Runtime: Local Windows/Linux vs Vercel + Render + PostgreSQL", h=7.5)
    # Local environment box
    box(ax, 0.4, 3.9, 12.2, 2.55, "", fill="#f8fbfc", edge="#7a8b93", dashed=True, rounded=False)
    ax.text(2.1, 6.22, "Local Development (Windows CMD / Linux)", ha="center", va="center", fontsize=9.8, fontweight="bold", color=NAVY)
    box(ax, 0.7, 4.25, 2.7, 1.5, "Vite Dev Server\n127.0.0.1:5173\nnpm run dev", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 4.2, 4.25, 3.3, 1.5, "Uvicorn FastAPI\n127.0.0.1:8000\nPUBLIC_DEPLOYMENT=false", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 8.4, 4.25, 3.8, 1.5, "Local SQLite + .env\nresponselens.db + GEMINI_API_KEY", fill=SLATE_SOFT, edge=NAVY)
    arrow(ax, (3.45, 5.0), (4.15, 5.0), "CORS")
    arrow(ax, (7.55, 5.0), (8.35, 5.0), "R/W")

    # Production environment box
    box(ax, 0.4, 0.55, 12.2, 2.9, "", fill="#f9fdfd", edge=TEAL, rounded=False)
    ax.text(2.3, 3.22, "Production Deployment (Vercel + Render)", ha="center", va="center", fontsize=9.8, fontweight="bold", color=TEAL_DARK)
    box(ax, 0.7, 0.95, 2.5, 1.8, "Vercel CDN\nDiviyansh/dist\nVITE_API_BASE_URL\n(No localhost / secrets)", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 4.0, 0.95, 3.7, 1.8, "Render Web Service (render.yaml)\nuvicorn --host 0.0.0.0 --port $PORT\nPUBLIC_DEPLOYMENT=true\nALLOW_PUBLIC_PERSISTENCE=false", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 8.5, 1.95, 3.7, 1.05, "Managed PostgreSQL\nDATABASE_URL (psycopg)", fill=ROSE_SOFT, edge=ROSE_EDGE)
    box(ax, 8.5, 0.75, 3.7, 1.0, "Google Gemini API\nGEMINI_API_KEY (Render secret)", fill=AMBER_SOFT, edge=AMBER_EDGE)
    arrow(ax, (3.25, 1.85), (3.95, 1.85), "HTTPS")
    arrow(ax, (7.75, 2.2), (8.45, 2.45), "ORM")
    arrow(ax, (7.75, 1.5), (8.45, 1.25), "3 calls")
    save_both(fig, "11_deployment_diagram")


# ---------------------------------------------------------------------------
# 12. End-to-End User Workflow Diagram
# ---------------------------------------------------------------------------
def diag_12_e2e_workflow():
    fig, ax = new_canvas("End-to-End Four-Panel & Comparison Workflow", "User Journey from Raw Prompt to Fair Heuristic Comparison", h=7.0)
    box(ax, 0.35, 3.7, 2.5, 2.0, "Panel 1\nOriginal Prompt\n• Editable textarea\n• Sample prompt\n• 12k char limit", fill=SLATE_SOFT, edge=NAVY)
    box(ax, 3.45, 3.7, 2.6, 2.0, "Panel 2\nOriginal AI Response\n• Gemini Call #1\n• Safe Markdown\n• Model tag + Copy", fill=GREEN_SOFT, edge=GREEN_EDGE)
    box(ax, 6.65, 3.7, 2.75, 2.0, "Panel 3\nAI-Enhanced Prompt\n• Gemini Call #2 (JSON)\n• Marked INSTRUCTION\n• Improvement notes", fill=TEAL_SOFT, edge=TEAL)
    box(ax, 10.0, 3.7, 2.6, 2.0, "Panel 4\nEnhanced AI Response\n• Gemini Call #3\n• Same model used\n• Safe Markdown", fill=GREEN_SOFT, edge=GREEN_EDGE)

    box(ax, 1.8, 0.8, 9.4, 1.85,
        "Full-Width Heuristic Comparison Dashboard (/api/compare)\n"
        "• Evaluates BOTH Panel 2 and Panel 4 against the SAME Panel 1 Original Prompt\n"
        "• Equal-weighted Overall Scores (0-100) + Signed Deltas (+, -, 0) + SVG Grouped Bar Chart + Observations\n"
        "• Explicit Heuristic Disclaimer (not factuality) | Separate History Tab (disabled anonymously in public mode)",
        fill=AMBER_SOFT, edge=AMBER_EDGE)

    arrow(ax, (2.9, 4.7), (3.4, 4.7), "1")
    arrow(ax, (6.1, 4.7), (6.6, 4.7), "2")
    arrow(ax, (9.45, 4.7), (9.95, 4.7), "3")
    arrow(ax, (4.75, 3.65), (4.75, 2.7), "Original Answer", label_pos=(3.85, 3.15))
    arrow(ax, (11.3, 3.65), (9.5, 2.7), "Enhanced Answer", label_pos=(10.95, 3.15))
    arrow(ax, (1.6, 3.65), (3.2, 2.7), "Same Original Prompt", label_pos=(1.9, 3.05))
    save_both(fig, "12_end_to_end_workflow")


if __name__ == "__main__":
    diag_01_architecture()
    diag_02_use_cases()
    diag_03_dfd_level0()
    diag_04_dfd_level1()
    diag_05_dfd_level2()
    diag_06_sequence()
    diag_07_activity()
    diag_08_class_diagram()
    diag_09_erd()
    diag_10_component()
    diag_11_deployment()
    diag_12_e2e_workflow()
    print(f"Generated 12 PDFs in {PDF_OUT} and 12 PNGs in {PNG_OUT}")
