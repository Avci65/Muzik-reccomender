"""Build the IEEE two-column Word (.docx) version of the I2RS Group A v0.3 report
(`report/I2RS_2627F_GroupA_v03_DRAFT.docx`) and render Fig. 1 (`fig_architecture_pipeline.png`)
at 300 DPI.

Mirrors `report/v03_IEEE_REPORT_DRAFT.tex` 1-to-1 using verified numbers from
`docs/reports/dataset_feature_inventory.json`, `docs/reports/verify_*.json`, and
`docs/reports/t011_summaries/<dataset>/summary_mean_std.json`.

Usage:
    python report/build_ieee_docx.py
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Iterable

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = REPO_ROOT / "report"
FIGURES_DIR = REPORT_DIR / "figures"
DOCX_PATH = REPORT_DIR / "I2RS_2627F_GroupA_v03_DRAFT.docx"


# ---------------------------------------------------------------------------
# 1. Render Fig. 1: RQ-Linked Pipeline & Multi-Dataset Hybrid Engine (300 DPI)
# ---------------------------------------------------------------------------
def render_fig1_pipeline() -> Path:
    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_png = FIGURES_DIR / "fig_architecture_pipeline.png"

    fig, ax = plt.subplots(figsize=(10.5, 3.6))
    ax.set_xlim(0, 10.5)
    ax.set_ylim(0, 3.6)
    ax.axis("off")

    def draw_box(x, y, w, h, title, lines, fc, ec, title_color="#111111"):
        box = FancyBboxPatch(
            (x, y), w, h,
            boxstyle="round,pad=0.05,rounding_size=0.08",
            facecolor=fc, edgecolor=ec, linewidth=1.2,
        )
        ax.add_patch(box)
        text_y = y + h - 0.22
        ax.text(
            x + w / 2, text_y, title,
            ha="center", va="center", fontsize=7.6, fontweight="bold",
            fontfamily="serif", color=title_color,
        )
        body = "\n".join(lines)
        ax.text(
            x + w / 2, y + (h - 0.28) / 2, body,
            ha="center", va="center", fontsize=6.4,
            fontfamily="monospace", color="#222222", linespacing=1.25,
        )

    def arrow(x1, y1, x2, y2, rad=0.0):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>,head_length=4.5,head_width=2.6",
            connectionstyle=f"arc3,rad={rad}",
            color="#333333", linewidth=1.05,
        )
        ax.add_patch(arr)

    # Column 1: Datasets
    draw_box(0.10, 1.30, 1.45, 1.10, "3 Datasets",
             ["Music4All-Onion", "LFM-BeyMS", "Yambda-50M"], "#EEF4FB", "#2C5282")
    # Column 2: Split & Loader
    draw_box(1.82, 1.25, 1.55, 1.20, "Temporal Split & k=5",
             ["src/verify_splits.py", "src/data_loader.py", "Fit-only catalog"], "#EEF4FB", "#2C5282")
    # Column 3: RQ1
    draw_box(3.64, 1.25, 1.55, 1.20, "(RQ1) Implicit ALS",
             ["binary / raw / log", "+ 5 Baselines", "src/models/als.py"], "#E6F4F1", "#0F766E")

    # Column 4: RQ2, RQ3, RQ4
    draw_box(5.52, 2.48, 1.72, 1.00, "(RQ2) Taste-Aware",
             ["tau_u, H_u + Universal", "+ Entropy Mod (beta)", "taste.py, taste_ext.py"], "#E6F4F1", "#0F766E")
    draw_box(5.52, 1.32, 1.72, 1.00, "(RQ3) Content CF",
             ["Dense + TF-IDF (gamma)", "Fit-only StandardScaler", "src/models/content.py"], "#E6F4F1", "#0F766E")
    draw_box(5.52, 0.16, 1.72, 1.00, "(RQ4) Repeat vs. Disc.",
             ["Per-K delta-quota", "Full-warm Pareto", "repeat_discovery.py"], "#E6F4F1", "#0F766E")

    # Column 5: KB & Multi-Engine + Evaluator
    draw_box(7.55, 2.28, 1.38, 1.15, "MusicKB",
             ["Genres, Mood", "Tempo, Tiers", "Relaxation", "knowledge_base.py"], "#FFF4E6", "#C05621")
    draw_box(9.12, 2.28, 1.30, 1.15, "Multi-Engine",
             ["Calib. Priors", "(No ID Merge)", "multi_engine.py"], "#F3E8FF", "#6B21A8")
    draw_box(7.55, 0.22, 2.87, 1.10, "Offline Evaluator (RQ1-RQ4)",
             ["Full-Catalog Multi-Seed (5s LFM/Yambda, 3s M4A)", "src/evaluator.py  |  runs/<run_id>/"], "#EEF4FB", "#2C5282")

    # Arrows
    arrow(1.55, 1.85, 1.82, 1.85)
    arrow(3.37, 1.85, 3.64, 1.85)
    arrow(5.19, 1.98, 5.52, 2.95)
    arrow(5.19, 1.85, 5.52, 1.82)
    arrow(5.19, 1.72, 5.52, 0.68)

    arrow(7.24, 2.95, 7.55, 2.95)
    arrow(7.24, 1.82, 7.55, 2.75)
    arrow(7.24, 0.68, 7.55, 2.50)
    arrow(8.93, 2.85, 9.12, 2.85)

    # Eval arrows (RQ1-RQ4 evaluated independently)
    arrow(7.24, 0.55, 7.55, 0.65)
    arrow(7.24, 1.55, 7.55, 0.95)

    fig.tight_layout(pad=0.15)
    fig.savefig(out_png, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return out_png


# ---------------------------------------------------------------------------
# 2. Word XML / IEEE Styling Helpers
# ---------------------------------------------------------------------------
def set_section_columns(section, num_cols: int, space_in: float = 0.25) -> None:
    sectPr = section._sectPr
    cols = sectPr.find(qn("w:cols"))
    if cols is None:
        cols = OxmlElement("w:cols")
        sectPr.append(cols)
    cols.set(qn("w:num"), str(num_cols))
    cols.set(qn("w:space"), str(int(space_in * 1440)))
    cols.set(qn("w:equalWidth"), "1")


def configure_margins(section) -> None:
    section.page_width = Inches(8.5)
    section.page_height = Inches(11.0)
    section.top_margin = Inches(0.75)
    section.bottom_margin = Inches(0.75)
    section.left_margin = Inches(0.625)
    section.right_margin = Inches(0.625)


def switch_columns(doc: Document, num_cols: int):
    sec = doc.add_section(WD_SECTION_START.CONTINUOUS)
    configure_margins(sec)
    set_section_columns(sec, num_cols, space_in=0.25)
    return sec


def add_rich_runs(p, text: str, base_size: float = 10.0, base_italic: bool = False,
                  base_bold: bool = False, mono_size: float | None = None) -> None:
    """Parse inline `code`, **bold**, and *italic* tokens cleanly into IEEE runs."""
    if mono_size is None:
        mono_size = max(base_size - 1.0, 7.0)
    pattern = re.compile(r"(`[^`]+`|\*\*[^*]+\*\*|\*[^*]+\*)")
    for part in pattern.split(text):
        if not part:
            continue
        if part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(mono_size)
            r.bold = base_bold
            r.italic = base_italic
        elif part.startswith("**") and part.endswith("**"):
            r = p.add_run(part[2:-2])
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.bold = True
            r.italic = base_italic
        elif part.startswith("*") and part.endswith("*"):
            r = p.add_run(part[1:-1])
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.bold = base_bold
            r.italic = True
        else:
            r = p.add_run(part)
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.bold = base_bold
            r.italic = base_italic


def add_body_p(doc: Document, text: str, indent: bool = True, space_after: float = 4.0) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.space_before = Pt(0)
    pf.space_after = Pt(space_after)
    pf.line_spacing = 1.08
    if indent:
        pf.first_line_indent = Inches(0.18)
    add_rich_runs(p, text, base_size=10.0)


def add_bullet_p(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    pf = p.paragraph_format
    pf.left_indent = Inches(0.18)
    pf.first_line_indent = Inches(-0.12)
    pf.space_before = Pt(0)
    pf.space_after = Pt(2.5)
    pf.line_spacing = 1.06
    r = p.add_run("•  ")
    r.font.name = "Times New Roman"
    r.font.size = Pt(9.5)
    add_rich_runs(p, text, base_size=9.5, mono_size=8.5)


def add_section_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    pf = p.paragraph_format
    pf.space_before = Pt(8)
    pf.space_after = Pt(4)
    pf.keep_with_next = True
    r = p.add_run(text.upper())
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.0)
    r.bold = True


def add_subsection_heading(doc: Document, text: str) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    pf = p.paragraph_format
    pf.space_before = Pt(6)
    pf.space_after = Pt(2.5)
    pf.keep_with_next = True
    r = p.add_run(text)
    r.font.name = "Times New Roman"
    r.font.size = Pt(10.0)
    r.italic = True
    r.bold = True


def add_equation(doc: Document, eq_lines: list[str], number: int) -> None:
    """Add an IEEE numbered equation with right-aligned equation number at 3.45 in."""
    for idx, line in enumerate(eq_lines):
        p = doc.add_paragraph()
        pf = p.paragraph_format
        pf.space_before = Pt(2.5 if idx == 0 else 0)
        pf.space_after = Pt(2.5 if idx == len(eq_lines) - 1 else 0)
        pf.line_spacing = 1.05
        pf.tab_stops.add_tab_stop(Inches(1.65), WD_TAB_ALIGNMENT.CENTER)
        pf.tab_stops.add_tab_stop(Inches(3.48), WD_TAB_ALIGNMENT.RIGHT)
        r_tab = p.add_run("\t")
        r_tab.font.name = "Cambria Math"
        r_tab.font.size = Pt(8.5)
        r_eq = p.add_run(line)
        r_eq.font.name = "Cambria Math"
        r_eq.font.size = Pt(8.5)
        if idx == len(eq_lines) - 1:
            r_num = p.add_run(f"\t({number})")
            r_num.font.name = "Times New Roman"
            r_num.font.size = Pt(9.0)


def set_cell_margins(cell, top=40, bottom=40, left=60, right=60):
    tcPr = cell._tc.get_or_add_tcPr()
    tcMar = OxmlElement("w:tcMar")
    for m, val in (("top", top), ("bottom", bottom), ("left", left), ("right", right)):
        node = OxmlElement(f"w:{m}")
        node.set(qn("w:w"), str(val))
        node.set(qn("w:type"), "dxa")
        tcMar.append(node)
    tcPr.append(tcMar)


def apply_ieee_table_borders(table) -> None:
    tblPr = table._tbl.tblPr
    borders = parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '  <w:bottom w:val="single" w:sz="8" w:space="0" w:color="000000"/>'
        '  <w:insideH w:val="none"/>'
        '  <w:left w:val="none"/>'
        '  <w:right w:val="none"/>'
        '  <w:insideV w:val="none"/>'
        '</w:tblBorders>'
    )
    tblPr.append(borders)
    # Add midrule under header row
    for cell in table.rows[0].cells:
        tcPr = cell._tc.get_or_add_tcPr()
        tcBorders = parse_xml(
            f'<w:tcBorders {nsdecls("w")}>'
            '  <w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
            '</w:tcBorders>'
        )
        tcPr.append(tcBorders)


def add_ieee_table(
    doc: Document,
    label: str,
    title: str,
    headers: list[str],
    rows: list[list[str]],
    col_widths_in: list[float] | None = None,
    footnote: str | None = None,
    font_size: float = 7.5,
) -> None:
    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_before = Pt(6)
    p_lbl.paragraph_format.space_after = Pt(1)
    p_lbl.paragraph_format.keep_with_next = True
    r1 = p_lbl.add_run(label.upper())
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(8.0)
    r1.bold = True

    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tit.paragraph_format.space_before = Pt(0)
    p_tit.paragraph_format.space_after = Pt(3)
    p_tit.paragraph_format.keep_with_next = True
    add_rich_runs(p_tit, title.upper(), base_size=8.0, mono_size=7.5)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    apply_ieee_table_borders(tbl)

    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        if col_widths_in:
            cell.width = Inches(col_widths_in[c_idx])
        set_cell_margins(cell, top=35, bottom=35, left=45, right=45)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        add_rich_runs(p, f"**{h}**", base_size=font_size, mono_size=font_size - 0.5)

    for r_idx, row_vals in enumerate(rows, start=1):
        for c_idx, val in enumerate(row_vals):
            cell = tbl.rows[r_idx].cells[c_idx]
            if col_widths_in:
                cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=25, bottom=25, left=45, right=45)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.02
            add_rich_runs(p, val, base_size=font_size, mono_size=font_size - 0.5)

    if footnote:
        p_fn = doc.add_paragraph()
        p_fn.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p_fn.paragraph_format.space_before = Pt(2)
        p_fn.paragraph_format.space_after = Pt(5)
        add_rich_runs(p_fn, footnote, base_size=7.2, base_italic=True, mono_size=6.8)
    else:
        p_sp = doc.add_paragraph()
        p_sp.paragraph_format.space_before = Pt(0)
        p_sp.paragraph_format.space_after = Pt(4)


def add_ieee_figure(doc: Document, img_path: Path, width_in: float, caption: str) -> None:
    p_img = doc.add_paragraph()
    p_img.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_img.paragraph_format.space_before = Pt(5)
    p_img.paragraph_format.space_after = Pt(2)
    p_img.paragraph_format.keep_with_next = True
    p_img.add_run().add_picture(str(img_path), width=Inches(width_in))

    p_cap = doc.add_paragraph()
    p_cap.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p_cap.paragraph_format.space_before = Pt(0)
    p_cap.paragraph_format.space_after = Pt(6)
    p_cap.paragraph_format.line_spacing = 1.04
    add_rich_runs(p_cap, caption, base_size=8.0, mono_size=7.5)


def add_callout_box(doc: Document, text: str) -> None:
    tbl = doc.add_table(rows=1, cols=1)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    cell = tbl.rows[0].cells[0]
    cell.width = Inches(3.45)
    tcPr = cell._tc.get_or_add_tcPr()
    tcPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:fill="FFF8E1"/>'))
    tcPr.append(parse_xml(
        f'<w:tcBorders {nsdecls("w")}>'
        '  <w:top w:val="single" w:sz="6" w:color="D97706"/>'
        '  <w:bottom w:val="single" w:sz="6" w:color="D97706"/>'
        '  <w:left w:val="single" w:sz="16" w:color="D97706"/>'
        '  <w:right w:val="single" w:sz="6" w:color="D97706"/>'
        '</w:tcBorders>'
    ))
    set_cell_margins(cell, top=60, bottom=60, left=90, right=80)
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    add_rich_runs(p, text, base_size=8.5, base_italic=True, mono_size=8.0)


# ---------------------------------------------------------------------------
# 3. Main Document Assembly
# ---------------------------------------------------------------------------
def build_docx() -> Path:
    fig1_path = render_fig1_pipeline()
    fig2_path = FIGURES_DIR / "fig_rq1_accuracy_pop.png"
    fig3_path = FIGURES_DIR / "fig_rq2_subgroups.png"
    fig4_path = FIGURES_DIR / "fig_rq4_pareto.png"
    for fp in (fig1_path, fig2_path, fig3_path, fig4_path):
        if not fp.exists():
            raise FileNotFoundError(f"Missing required figure: {fp}")

    doc = Document()
    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10)

    # --- Section 0: Single-column IEEE Title & Author Block ---
    s0 = doc.sections[0]
    configure_margins(s0)
    set_section_columns(s0, 1)

    p_title = doc.add_paragraph()
    p_title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_title.paragraph_format.space_before = Pt(0)
    p_title.paragraph_format.space_after = Pt(6)
    rt = p_title.add_run("Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation")
    rt.font.name = "Times New Roman"
    rt.font.size = Pt(24)
    rt.bold = True

    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(2)
    ra = p_auth.add_run("Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman")
    ra.font.name = "Times New Roman"
    ra.font.size = Pt(11)

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(8)
    raff = p_aff.add_run("I2RS 2627F — Group A")
    raff.font.name = "Times New Roman"
    raff.font.size = Pt(10)
    raff.italic = True

    # --- Switch to 2-column IEEE body ---
    switch_columns(doc, 2)

    # Abstract & Index Terms
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.06
    add_rich_runs(
        p_abs,
        "***Abstract***—**Implicit music streaming logs consist predominantly of play counts rather than explicit ratings, "
        "making listening frequency, listener taste, content signals, and deliberate repeat consumption difficult to model "
        "within a single framework. We present a comparative multi-dataset study across `Music4All-Onion`, `LFM-BeyMS`, and "
        "`Yambda-50M` under a leakage-free, train-only `k=5` per-user temporal split and a frozen full-catalog evaluation "
        "protocol (`FROZEN_T006_20261209`). Our framework systematically evaluates (i) implicit ALS frequency weighting "
        "(`binary`, `raw`, `log`), (ii) artist-based and universal taste-aware popularity reranking with an entropy-modulated "
        "ablation, (iii) block-normalized content-enhanced collaborative filtering, and (iv) non-sequential repeat-versus-discovery "
        "quota control, unified for demonstration via a metadata-driven `MusicKnowledgeBase` and `MultiDatasetHybridEngine` "
        "without cross-dataset user-ID merging. Across `test_final` (5 seeds on `LFM-BeyMS`/`Yambda-50M`; 3 seeds on "
        "`Music4All-Onion` with `NDCG@10`/`Recall@10` std <= 0.0002), `ALS-Log` consistently outperforms `ALS-Raw` on "
        "`NDCG@10` (0.0807, 0.1419, and 0.0932), `Taste-Aware` (λ₁*=0.2) reduces popularity bias on `LFM-BeyMS` (0.7452 to "
        "0.7273) while slightly raising `NDCG@10` (0.0810), content hybridization yields near-parity with CF (γ*∈{0.1,0.2}), "
        "and repeat quotas trace smooth accuracy–novelty Pareto frontiers across all three corpora.**",
        base_size=9.0, mono_size=8.0,
    )

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_after = Pt(6)
    add_rich_runs(
        p_kw,
        "***Index Terms***—**music recommendation, implicit feedback, listening frequency, taste diversity, mainstreaminess, "
        "knowledge base, hybrid recommender, repeat consumption.**",
        base_size=9.0,
    )

    # ==================== SECTION I ====================
    add_section_heading(doc, "I. Introduction")
    add_body_p(
        doc,
        "Music streaming platforms record millions of implicit listening events daily, yet standard collaborative filtering "
        "(CF) often treats play counts superficially—either collapsing repeated listens into binary presence or treating raw "
        "counts as direct preference ratings, while equating unplayed tracks with dislike rather than unfamiliarity. Unlike "
        "movie platforms with strong explicit-rating cultures, music services such as Last.fm and Yandex Music rely almost "
        "exclusively on implicit logs. Ignoring listening intensity, listener mainstreaminess and diversity, musical content, "
        "and deliberate re-consumption degrades recommendation quality, particularly for beyond-mainstream listeners.",
    )
    add_body_p(
        doc,
        "Prior work typically examines these factors in isolation on a single corpus (Section II). This study investigates how "
        "frequency weighting, taste-aware ranking, content-enhanced CF, and repeat-versus-discovery control behave under one "
        "shared, leakage-free experimental protocol across multiple datasets. Rather than claiming a brand-new black-box "
        "algorithm, we frame our work as a rigorous comparative and architectural study.",
    )

    add_subsection_heading(doc, "Research Questions")
    add_bullet_p(doc, "**RQ1 (Frequency Weighting):** How does frequency weighting (`binary`, `raw`, `log`) affect Top-K recommendation quality?")
    add_bullet_p(doc, "**RQ2 (Taste-Aware Ranking):** How does taste-aware ranking affect accuracy and popularity alignment across user groups defined by diversity (H_u) and mainstreaminess (τ_u)?")
    add_bullet_p(doc, "**RQ3 (Content Features):** What additional benefit do musical content features provide over CF, and how consistent are the findings across datasets?")
    add_bullet_p(doc, "**RQ4 (Repeat vs. Discovery):** How does retaining frequently replayed tracks, rather than recommending exclusively novel items, affect offline Top-K accuracy and novelty?")

    add_subsection_heading(doc, "Contributions")
    add_bullet_p(
        doc,
        "**Leakage-Free Multi-Dataset Protocol (RQ1–RQ4):** A frozen, reproducible experimental protocol (`configs/experiment_v03.yaml`) "
        "enforcing train-only `k=5` filtering, full-catalog batched ranking, equal 12-trial validation budgets, multi-seed "
        "`test_final` evaluation (5 seeds `[42, 123, 2026, 7, 999]` on `LFM-BeyMS`/`Yambda-50M`; 3 seeds `[42, 123, 2026]` on "
        "`Music4All-Onion` in v0.3 with `[7, 999]` deferred to `v1.0`), and uniform accuracy plus beyond-accuracy metrics across all three corpora.",
    )
    add_bullet_p(
        doc,
        "**Artist-Based and Universal Taste Modeling (RQ2):** Systematic evaluation of Kendall-τ_b mainstreaminess and "
        "Shannon-entropy diversity subgroups, extended with interaction-only universal taste features (`src/models/taste_extensions.py`) "
        "and an entropy-modulated reranking ablation.",
    )
    add_bullet_p(
        doc,
        "**Content Hybridization and Local Knowledge Base (RQ3):** Block-normalized dense acoustic and sparse TF-IDF hybridization "
        "(`src/models/content.py`) paired with a rule- and constraint-based `MusicKnowledgeBase` (`src/knowledge_base.py`) derived "
        "strictly from local CC BY 4.0 metadata.",
    )
    add_bullet_p(
        doc,
        "**Repeat-vs-Discovery Control and Unified Demo Engine (RQ4):** A non-sequential δ-quota mechanism (`src/models/repeat_discovery.py`) "
        "and a single `MultiDatasetHybridEngine` (`src/models/multi_engine.py`) that combines per-dataset calibration priors "
        "(`DatasetCalibrationPrior`) without cross-dataset user-ID merging.",
    )
    add_body_p(
        doc,
        "The remainder of this paper is organized as follows: Section II reviews related work; Section III details the datasets, "
        "feature inventory, and methodology; Section IV presents the experimental setup and multi-seed results; Section V provides "
        "the discussion scaffold and `v1.0` roadmap.",
    )

    # ==================== SECTION II ====================
    add_section_heading(doc, "II. Related Work")
    add_subsection_heading(doc, "A. Listening Behavior and Implicit Feedback (RQ1)")
    add_body_p(
        doc,
        "Hu et al. [1] resolve implicit-feedback ambiguity in Alternating Least Squares (ALS) matrix factorization by separating "
        "binary preference p_ui from frequency-derived confidence c_ui = 1 + α f(r_ui). Sánchez-Moreno et al. [2] introduce "
        "music-specific playing coefficients for artists and users directly from listening frequency. More recently, `Yambda-5B` [3] "
        "augments play logs with listening completion and explicit reactions; we use only its `flat/50m` `listens` split for "
        "RQ1/RQ4 generalization, keeping richer behavioral signals as an optional future extension.",
    )

    add_subsection_heading(doc, "B. Taste Diversity and Mainstreaminess (RQ2)")
    add_body_p(
        doc,
        "Schedl and Hauger [4] propose user-level diversity, mainstreaminess, and novelty descriptors evaluated over ~200M Last.fm "
        "events, demonstrating gains when integrated into hybrid recommenders. Kowald et al. [5] construct `LFM-BeyMS` from `LFM-1b` [10] "
        "using rank correlation between user and global artist distributions, showing that standard CF algorithms perform significantly "
        "worse for beyond-mainstream users and that acoustic 'openness' differs from within-cluster diversity. Following [5], we compute "
        "artist-based Kendall's τ_b and Shannon entropy H_u strictly from training histories to prevent leakage, and further introduce "
        "universal interaction-only taste descriptors for datasets lacking artist IDs.",
    )

    add_subsection_heading(doc, "C. Content-Based and Hybrid Recommendation (RQ3)")
    add_body_p(
        doc,
        "Deldjoo, Schedl, and Knees [6] survey 55 content-driven music recommendation studies and organize music descriptors into a "
        "five-layer 'onion model' (signal, embedded metadata, expert-generated, user-generated, derivative), highlighting the shift "
        "toward CF+content hybrids. `Music4All-Onion` [7] operationalizes this taxonomy across 109,269 tracks and 252.9M listening "
        "events. Tamm et al. [8] recently evaluated artist-catalog cold-start recommendation on `Yambda-50M` and `Music4All-Onion`; "
        "unlike their cold-item setting, our RQ3 evaluates warm-item content hybridization on tracks with sufficient training history "
        "(>= 5 events), while confirming that our dataset choices align with current literature.",
    )

    add_subsection_heading(doc, "D. Repeat Consumption in Music Listening (RQ4)")
    add_body_p(
        doc,
        "Tran et al. [9] show that standard sequential recommenders under-model repetitive listening and propose PISA, a Transformer "
        "model grounded in ACT-R cognitive memory evaluated on Last.fm and Deezer sessions. Our RQ4 adopts a simplified, non-sequential "
        "alternative using aggregated training play counts and an explicit repeat-quota parameter δ, while preserving chronological "
        "train/test separation.",
    )

    add_subsection_heading(doc, "E. Comparative Positioning")
    add_body_p(
        doc,
        "Table I summarizes prior studies against our unified comparative framework. Unlike single-aspect or single-dataset studies, "
        "we evaluate RQ1–RQ4 under one frozen protocol across two Last.fm sampling periods (`Music4All-Onion`, `LFM-BeyMS`) plus "
        "`Yambda-50M` (RQ1, RQ4), pairing offline component evaluation with a constraint-aware `MusicKnowledgeBase` and "
        "`MultiDatasetHybridEngine`.",
    )

    # Full-width TABLE I
    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE I",
        "Comparison of Related Music Recommendation Studies and This Study",
        ["Study", "Dataset(s)", "Freq.", "Taste/Pop.", "Content/KB", "Repeat", "Key Metrics", "Difference in Our Study"],
        [
            ["Hu et al. [1]", "TV implicit logs", "✓", "—", "—", "—", "MPR", "Compares `binary`/`raw`/`log` ALS in music (RQ1)"],
            ["Sánchez-Moreno [2]", "Last.fm", "✓", "—", "—", "—", "RMSE, Prec.", "Full-catalog Top-K ranking + beyond-accuracy (RQ1)"],
            ["Schedl & Hauger [4]", "Last.fm (~200M)", "—", "✓", "—", "—", "Prec., Recall", "Adds fit-only τ_b, H_u modulation & universal taste (RQ2)"],
            ["Kowald et al. [5]", "LFM-BeyMS (LFM-1b)", "—", "✓", "Acoustic", "—", "MAE, RMSE", "Top-K ranking, fit-only tertiles, multi-dataset RQ2–RQ4"],
            ["Moscati et al. [7]", "Music4All-Onion", "—", "—", "Multi-layer", "—", "NDCG, Nov.", "Adds LFM-BeyMS acoustic replication + local KB (RQ3)"],
            ["Tamm et al. [8]", "Yambda-50M, M4A", "—", "—", "Artist cold", "—", "NDCG, Recall", "Focuses on warm-item hybrids + repeat/taste (RQ1–RQ4)"],
            ["Tran et al. [9]", "Last.fm, Deezer", "—", "—", "—", "Session", "Recall, NDCG", "Non-sequential δ-quota Pareto trade-off (RQ4)"],
            ["**This Study**", "**M4A, LFM-BeyMS, Yambda-50M**", "**✓**", "**✓**", "**✓ (+KB)**", "**✓**", "**Rec., NDCG, Pop., Cov., Nov.**", "**Unified multi-seed frozen protocol (5s LFM/Yambda, 3s M4A in v0.3), universal taste, local KB & Multi-Engine**"],
        ],
        col_widths_in=[1.05, 1.05, 0.35, 0.55, 0.65, 0.45, 0.85, 2.30],
    )
    switch_columns(doc, 2)

    # ==================== SECTION III ====================
    add_section_heading(doc, "III. Data and Methodology")
    add_subsection_heading(doc, "A. Problem Formulation (RQ1–RQ4)")
    add_body_p(
        doc,
        "Let U denote users and I denote tracks. For each pair (u, i), we observe play count r_ui >= 0, where r_ui = 0 denotes an "
        "unobserved (not necessarily disliked) pair. For each user u, the system produces a Top-K list L_u^(K) (K ∈ {10, 20}) via "
        "full-catalog batched ranking.",
    )
    add_bullet_p(doc, "**Discovery Regime (RQ1–RQ3):** Candidate pool C_u^disc = I_fit \\ I_u^fit and relevant ground truth G_u^disc = I_u^eval \\ I_u^fit.")
    add_bullet_p(doc, "**Full-Warm Regime (RQ4):** Candidate pool C_u^full = I_fit (partitioned into repeat pool R_u = I_u^fit and discovery pool D_u = I_fit \\ I_u^fit) and ground truth G_u^full = I_u^eval.")

    add_subsection_heading(doc, "B. Datasets, Split Protocol, and Unified Feature Inventory")
    add_body_p(doc, "We evaluate three public datasets with pseudonymous IDs:", indent=False)
    add_bullet_p(
        doc,
        "**`Music4All-Onion`** [7] (Zenodo v2 DOI `10.5281/zenodo.15394646`, CC BY 4.0): primary dataset for RQ1–RQ4 and demo; "
        "109,269 catalog tracks (56,512 with interactions), 119,140 users, 252,984,396 events (2005-02-14 to 2020-03-20). Split "
        "verification (`src/verify_splits.py`) confirms the single `1970-01-01` anomaly (`timestamp=3636`) occurs strictly in "
        "`train`/`trainval` (0 in `val`/`test`/`test_final`) with 0 cold users/items and 0 chronological inversions.",
    )
    add_bullet_p(
        doc,
        "**`LFM-BeyMS`** [5], [10] (Zenodo concept DOI `10.5281/zenodo.3784764` / version DOI `10.5281/zenodo.3784765`, CC BY 4.0): "
        "primary dataset for RQ1–RQ4 (`datasets.lfm_beyms.rqs.rq4: true` per `FROZEN_T006_20261209`); 4,148 users (2,074 mainstream, "
        "2,074 beyond-mainstream), 1,084,922 tracks, 16,687,363 events (2005-02-14 to 2014-09-01 UTC). Pre-assigned "
        "`beyms.csv`/`ms.csv` labels are excluded from training/ranking to prevent leakage.",
    )
    add_bullet_p(
        doc,
        "**`Yambda-50M`** [3] (Hugging Face `yandex/yambda`, `flat/50m/listens.parquet`, Apache-2.0): supplementary generalization "
        "corpus for RQ1 and RQ4; 9,238 users, 877,168 tracks, 46,467,212 rows with relative 5-second timestamps (~1,504.6 days).",
    )
    add_body_p(
        doc,
        "Because `Music4All-Onion` and `LFM-BeyMS` derive from Last.fm crawls (`LFM-2b` and `LFM-1b`), cross-dataset comparisons "
        "between them represent sampling-period replication rather than fully independent platforms; user IDs are never merged across datasets.",
    )
    add_body_p(
        doc,
        "**Four-Step Per-User Temporal Split:** Each user's events are sorted chronologically without deduplication: (1) last ~20% "
        "assigned to `test`, (2) last ~10% of remainder to `val`, (3) iterative event-based `k=5` filtering computed strictly on `train`, "
        "(4) cold users/items removed from `val`/`test`. For final evaluation, raw `train+val` are merged (`trainval`), `k=5` is "
        "recomputed, and `test_final` is cleaned accordingly (Table II). All indices, Arrow dictionary decodings (`music4all_onion` "
        "fit rows only), artist maps, popularity vectors, scalers, and tertiles are recomputed from scratch per fit stage. Disclosed "
        "limitations include per-user (non-global) time cutoffs and LFM-BeyMS warm-start pruning (15.3% `val`, 18.9% `test`, 16.5% "
        "`test_final` rows removed). Table III unifies the verified feature inventory across all three datasets.",
    )

    # Single-column TABLE II
    add_ieee_table(
        doc,
        "TABLE II",
        "Dataset Statistics After Train-Only `k=5` Filtering",
        ["Dataset", "Users", "Items", "`trainval` Rows", "`test_final` Rows", "Sparsity"],
        [
            ["`Music4All-Onion`", "116,322", "56,387", "202,427,348", "50,537,415", "99.36%"],
            ["`LFM-BeyMS`", "4,148", "393,374", "12,316,779", "2,786,237", "99.77%"],
            ["`Yambda-50M`", "9,232", "311,822", "36,385,671", "8,847,758", "99.63%"],
        ],
        col_widths_in=[0.85, 0.48, 0.48, 0.65, 0.62, 0.42],
        font_size=6.8,
    )

    # Full-width TABLE III
    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE III",
        "Unified Three-Dataset Feature Inventory, Verified `trainval` Coverage, and Target RQ / Knowledge Base Roles",
        ["Dataset", "File / Feature Group", "Data Type / Dim.", "Usable Cov.", "Verified Missingness (`trainval`)", "Target Role (RQ / KB)"],
        [
            ["`Music4All-Onion`", "`user_id`, `item_id`, `timestamp`", "`int64`, dict-`str`, `int64`", "100.00%", "0 nulls (202.4M rows; 1 epoch-0 row in fit only)", "Core splits (RQ1–RQ4)"],
            ["`Music4All-Onion`", "`id_information.tsv.bz2` (`artist_id`)", "`string`", "`[PENDING_M4A]`", "`[PENDING_M4A_ARTIST_FILE]`", "Fit-only τ_u, H_u (RQ2), KB"],
            ["`Music4All-Onion`", "`id_musicnn` / `id_mfcc_stats`", "Dense `float` (50d / 104d)", "99.998% / 100%", "1 / 0 missing catalog items (0 NaN rows)", "Dense content blocks (RQ3)"],
            ["`Music4All-Onion`", "`id_genres_tf-idf`", "Sparse TF-IDF (685d)", "99.975%", "0 missing items; 14 zero-norm unusable rows", "Sparse content (RQ3), KB genres"],
            ["`Music4All-Onion`", "`id_tags_tf-idf` (excluded RQ3)", "Sparse TF-IDF (178,108d)", "80.78%", "10,839 missing items (19.22%)", "Excluded RQ3; optional KB tags"],
            ["`LFM-BeyMS`", "`user_id`, `item_id`, `timestamp`", "`int64`, `int64`, `int64`", "100.00%", "0 nulls (12.3M rows; 0 cold items/users)", "Core splits (RQ1–RQ4)"],
            ["`LFM-BeyMS`", "`events.csv` (`track_id`→`artist_id`)", "`int64`", "100.00%", "0 missing items (393,374/393,374)", "Fit-only τ_u, H_u (RQ2), KB"],
            ["`LFM-BeyMS`", "`acoustic_features_lfm_id.tsv` (11)", "Dense `float` (11d)", "99.995%", "181 partial-NaN, 18 unusable (3,595 full-file)", "Dense content (RQ3), KB mood/tempo"],
            ["`LFM-BeyMS`", "`beyms.csv` / `ms.csv`", "Categorical (user)", "100.00%", "2,074 beyms / 2,074 ms (0 missing users)", "Descriptive only (no train/rank)"],
            ["`Yambda-50M`", "`listens.parquet` (`uid`, `item_id`, `ts`)", "`int64`, `int64`, 5s ticks", "100.00%", "0 nulls (36.4M rows; 311,822 items)", "RQ1, RQ4, Universal Taste, Multi-Engine"],
        ],
        col_widths_in=[0.95, 1.55, 1.10, 0.72, 1.63, 1.30],
        footnote="Verified verbatim from `docs/reports/dataset_feature_inventory.json` and `docs/reports/verify_*.json` (all 3 splits `passed=true`, 0 errors).",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "C. Exploratory Analysis Highlights")
    add_body_p(
        doc,
        "All three corpora exhibit severe long-tail skew: the top 1% (10%) of items capture 32.5% (74.4%) of training events in "
        "`Yambda-50M`, 14.1% (52.0%) in `Music4All-Onion`, and 16.2% (51.2%) in `LFM-BeyMS`. Pair-level play counts in "
        "`Music4All-Onion` range up to 60,863 (median 2, mean 5.06), directly motivating frequency compression in RQ1, while "
        "non-stationary yearly volume (2005–2020) motivates temporal splitting.",
    )

    add_subsection_heading(doc, "D. System Architecture and Numbered Formulations")
    add_body_p(
        doc,
        "Fig. 1 illustrates the end-to-end architecture with explicit `(RQ1)`–`(RQ4)` mapping. Every numbered equation below maps "
        "1-to-1 to implemented code in `src/` (verified in `report/EQUATION_AND_CITATION_AUDIT.md`).",
    )

    # Full-width Fig. 1
    switch_columns(doc, 1)
    add_ieee_figure(
        doc,
        fig1_path,
        width_in=7.15,
        caption="**Fig. 1.** End-to-end preprocessing, modeling, Knowledge Base, and unified `MultiDatasetHybridEngine` pipeline "
                "explicitly linked to `(RQ1)`–`(RQ4)`. Offline evaluation scores each RQ component independently; the unified "
                "engine combines calibrated priors without cross-dataset user-ID merging.",
    )
    switch_columns(doc, 2)

    add_body_p(
        doc,
        "**(i) Implicit ALS Frequency Weighting (RQ1):** Using `src/models/als.py`, observed fit play counts r_ui > 0 are stored in "
        "a sparse `float32` CSR confidence matrix while unobserved pairs remain implicit (p_ui = 0, c_ui = 1):",
        indent=False,
    )
    add_equation(doc, ["c_ui = 1 + α f(r_ui),  p_ui = I[r_ui > 0],  f(r) ∈ {I[r>0], r, ln(1+r)}"], 1)
    add_body_p(
        doc,
        "User factors x_u and item factors y_i are fitted via `implicit.cpu.als.AlternatingLeastSquares` (with solver `alpha=1.0` "
        "so Eq. (1) is preserved exactly without double-scaling), yielding CF scores in Eq. (2):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "min_{X,Y} Σ_{u,i} c_ui (p_ui − x_u^T y_i)² + λ (Σ_u ‖x_u‖₂² + Σ_i ‖y_i‖₂²)",
            "score_CF(u, i) = x_u^T y_i",
        ],
        2,
    )

    add_body_p(
        doc,
        "**(ii) Artist-Based and Universal Taste-Aware Ranking (RQ2):** From active fit events only, we compute Kendall's τ_b "
        "mainstreaminess (τ_u ∈ [-1, 1], fallback 0.0 if variance is zero) over the fit artist universe A_fit and Shannon entropy "
        "diversity in Eq. (3) (`src/models/taste.py`):",
        indent=False,
    )
    add_equation(doc, ["H_u = − Σ_{a ∈ A_u} p_{u,a} ln(p_{u,a}),   p_{u,a} = c_{u,a} / Σ_{a' ∈ A_u} c_{u,a'}"], 3)
    add_body_p(
        doc,
        "Base CF scores and fit-only log unique-listener popularity are min-max normalized via Eq. (4) (zero-denominator guard < 1e-12 -> 0.0):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "scorẽ_CF(u,i) = (score_CF(u,i) − min_j score_CF(u,j)) / (max_j − min_j)",
            "pop(i) = (ln(1 + n_i^users) − min_j ln(1 + n_j^users)) / (max_j − min_j)",
        ],
        4,
    )
    add_body_p(
        doc,
        "The core RQ2 reranker (β=0, `TasteAwareReranker`) and entropy-modulated ablation (β>0, `EntropyModulatedTasteReranker` "
        "with Ĥ_u = H_u / max_v H_v) share Eq. (5):",
        indent=False,
    )
    add_equation(doc, ["score_taste(u, i) = scorẽ_CF(u, i) − λ₁ (1 − τ_u)(1 + β Ĥ_u) pop(i)"], 5)
    add_body_p(
        doc,
        "In core v0.3 (β=0), H_u stratifies users into fit-only tertiles (`Low`/`Medium`/`High`); setting β>0 tests direct entropy "
        "modulation. For datasets without artist IDs (e.g., `Yambda-50M`), `compute_universal_taste_profile` (`src/models/taste_extensions.py`) "
        "computes interaction-only descriptors including item entropy, mean popularity percentile, tail ratio (below quantile q_0.80), "
        "and repeat intensity as in Eq. (6):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "tail_ratio_u = (Σ_{i ∈ I_u^fit} r_ui I[n_i ≤ q_0.80]) / (Σ_{i ∈ I_u^fit} r_ui)",
            "repeat_intensity_u = 1 − |I_u^fit| / (Σ_{i ∈ I_u^fit} r_ui)",
        ],
        6,
    )

    add_body_p(
        doc,
        "**(iii) Content-Enhanced CF (RQ3):** Dense blocks (`LFM-BeyMS`: 11 acoustic features; `Music4All-Onion`: `id_musicnn` 50d, "
        "`id_mfcc_stats` 104d) use fit-only `StandardScaler` (valid iff missing ratio < 0.5, imputed by fit mean) and block L2 "
        "normalization; sparse TF-IDF (`id_genres_tf-idf` 685d) uses row/block L2 normalization without centering (`src/models/content.py`). "
        "Concatenated unit vectors v_i form log-weighted user profiles p_u and hybrid scores in Eq. (7):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "p_u = (Σ_{i ∈ I_u^fit, valid(i)} ln(1 + r_ui) v_i) / ‖Σ ln(1 + r_ui) v_i‖₂",
            "score_hybrid(u, i) = (1 − γ) scorẽ_CF(u, i) + γ scorẽ_content(u, i)",
        ],
        7,
    )
    add_body_p(
        doc,
        "Missing content falls back to scorẽ_CF for 0 < γ < 1; pure content (γ = 1.0) applies a two-tier key over eligible "
        "candidates (valid content first, missing sentinel −∞).",
        indent=False,
    )

    add_body_p(
        doc,
        "**(iv) Repeat-vs-Discovery (RQ4):** In `src/models/repeat_discovery.py`, lists for K=10 and K=20 are built independently "
        "(never sliced from Top-20) via repeat quota δ ∈ [0, 1] in Eq. (8):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "m_rep^(K) = ⌊δ K⌋,   m̃_rep^(K) = min(m_rep^(K), |R_u|)",
            "m̃_disc^(K) = min(K − m̃_rep^(K), |D_u|)",
        ],
        8,
    )
    add_body_p(
        doc,
        "backfilling any shortfall from the complementary pool and sorting the selected K items by descending score_CF "
        "(ties broken by ascending canonical `item_id`).",
        indent=False,
    )

    add_body_p(
        doc,
        "**(v) Knowledge Base and Unified Multi-Dataset Demo Engine:** To replace separate per-dataset demos, `MusicKnowledgeBase` "
        "(`src/knowledge_base.py`) indexes local CC BY 4.0 metadata (genres, tags, artist ID, popularity tier, and acoustic-derived "
        "mood/tempo bands) and enforces `KBConstraints` with deterministic constraint relaxation (`allowed_popularity_tiers` -> "
        "`valence_range` -> `energy_range` -> `tempo_range` -> `moods` -> `genres`; `exclude_artists` is never relaxed). "
        "`MultiDatasetHybridEngine` (`src/models/multi_engine.py`) combines calibrated coefficients (λ₁, γ, δ, β) supplied via "
        "`DatasetCalibrationPrior` objects from all three datasets on a single local catalog without merging user IDs using Eq. (9):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "score_engine(u,i) = (1 − γ_eff) scorẽ_CF(u,i) + γ_eff scorẽ_content(u,i)",
            "− λ₁ (1 − τ̃_u)(1 + β Ĥ_u) pop(i)",
        ],
        9,
    )
    add_body_p(
        doc,
        "followed by KB filtering, δ-quota selection, and factual explanations. As in v0.2, demo hybrids (`mixed_hybrid_round_robin` "
        "and `MultiDatasetHybridEngine`) are excluded from offline component metrics.",
        indent=False,
    )

    add_subsection_heading(doc, "E. Baselines and Offline Evaluation Metrics")
    add_body_p(
        doc,
        "We compare against five baselines (`src/models/baselines.py`): `Random`, `Popularity` (global fit play count), `ItemKNN` "
        "(sparse batched cosine/BM25), `ALS-Binary` (shared with RQ1), and `Personal Frequency` (RQ4 only). For active users "
        "U_eval = {u ∈ U_fit : |G_u| > 0} (m = min(K, |C_u|)), `src/metrics.py` computes macro-averaged accuracy in Eq. (10):",
        indent=False,
    )
    add_equation(
        doc,
        [
            "Recall@K(u) = |L_u^(K) ∩ G_u| / |G_u|",
            "NDCG@K(u) = [Σ_{j=1}^m I[i_j ∈ G_u]/log₂(j+1)] / [Σ_{j=1}^{min(|G_u|,K)} 1/log₂(j+1)]",
        ],
        10,
    )
    add_body_p(doc, "and three uniform beyond-accuracy metrics plus RQ4 discovery proportion in Eq. (11):", indent=False)
    add_equation(
        doc,
        [
            "AvgNormPop@K(u) = (1/m) Σ pop(i),   SelfInfo@K(u) = (1/m) Σ −log₂(max(1, n_i^users)/|U_fit|)",
            "Cov@K = |⋃_u L_u^(K)| / |I_fit|,   DiscProp@K(u) = |L_u^(K) ∩ D_u| / m",
        ],
        11,
    )

    # ==================== SECTION IV ====================
    add_section_heading(doc, "IV. Experimental Setup and Preliminary Results")
    add_subsection_heading(doc, "A. Frozen v0.3 Experimental Setup")
    add_body_p(doc, "All experiments are governed by `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) and executed via `src/run_experiment.py`:", indent=False)
    add_bullet_p(
        doc,
        "**Equal Tuning Budget (`train` -> `val`):** Parametric models (`ALS-Binary/Raw/Log`: `factors`∈{64,128}, `reg`∈{0.01,0.1}, "
        "α∈{1,10,40}, 15 iterations; `ItemKNN`: k∈{20,50,100}, `binary`/`log1p`, `cosine`/`bm25`) receive an identical 12-trial grid "
        "search at `tuning_seed=42`, selecting by `val` `NDCG@10`. Rerankers sweep 1D grids (λ₁∈{0,0.05,0.1,0.2,0.5,1,2}; "
        "γ∈{0,0.1,0.2,0.3,0.5,0.7,0.9,1}; δ∈{0,0.1,0.2,0.3,0.5,0.7,1}+`unconstrained`). `forbid_test_tuning: true` strictly "
        "prohibits tuning on `test_final`.",
    )
    add_bullet_p(
        doc,
        "**Multi-Seed Final Evaluation (`trainval` -> `test_final`):** `LFM-BeyMS` and `Yambda-50M` execute all 5 fixed seeds "
        "`[42, 123, 2026, 7, 999]`. Due to CPU/RAM budget on `Music4All-Onion`'s 202.4M `trainval` events, v0.3 evaluates 3 seeds "
        "`[42, 123, 2026]` (`NDCG@10`/`Recall@10` std <= 0.0002), with seeds `[7, 999]` and RQ2 artist-file evaluation scheduled for "
        "`v1.0`. All models report `mean ± std`, exact `N_users` (|U_eval|), and full-catalog batched ranking (`eval_batch_size=256`, 512 MiB buffer cap).",
    )
    add_bullet_p(
        doc,
        "**Reproducibility Artifacts:** Each run emits `runs/<run_id>/{config.yaml, manifest.json, metrics.json}` with 21 mandatory "
        "provenance fields (archived summaries in `docs/reports/t011_summaries/`). Prior to real-data execution, the entire pipeline "
        "passed 76/76 synthetic unit and end-to-end tests (`pytest -q tests/`).",
    )

    add_subsection_heading(doc, "B. Preliminary Multi-Seed Results (All 3 Datasets Verified)")
    add_body_p(
        doc,
        "Tables IV–V and Figs. 2–4 report verified `test_final` results (K=10; full K=20 metrics archived in "
        "`docs/reports/t011_summaries/`) across all three corpora: 5 seeds on `LFM-BeyMS` (RQ1–RQ4) and `Yambda-50M` (RQ1, RQ4), "
        "and 3 seeds on `Music4All-Onion` (RQ1, RQ3, RQ4). All figures and LaTeX rows are generated directly from verified JSON via "
        "`report/generate_ieee_assets.py`.",
    )

    # Full-width Fig. 2 + TABLE IV + TABLE V
    switch_columns(doc, 1)
    add_ieee_figure(
        doc,
        fig2_path,
        width_in=7.15,
        caption="**Fig. 2.** (RQ1) `test_final` `NDCG@10` (bars, mean ± std) overlaid with popularity bias `AvgNormPop@10` (right axis) "
                "across `LFM-BeyMS` (N=4,117, 5 seeds), `Yambda-50M` (N=9,154, 5 seeds), and `Music4All-Onion` (N=112,354, 3 seeds). "
                "Generated from `docs/reports/t011_summaries/`.",
    )

    add_ieee_table(
        doc,
        "TABLE IV",
        "RQ1 Multi-Seed Results on `test_final` (Full-Catalog Ranking, K=10, `mean ± std`; 5 Seeds LFM/Yambda, 3 Seeds M4A)",
        ["Dataset", "Model", "`N_users`", "Recall@10", "NDCG@10", "AvgNormPop@10", "Cov@10", "SelfInfo@10"],
        [
            ["`LFM-BeyMS` (5s)", "`Random`", "4,117", "0.0000 ± 0.0000", "0.0005 ± 0.0001", "0.2025 ± 0.0004", "0.0994 ± 0.0001", "9.6917 ± 0.0038"],
            ["`LFM-BeyMS` (5s)", "`Popularity`", "4,117", "0.0019 ± 0.0000", "0.0181 ± 0.0000", "0.8356 ± 0.0000", "0.0001 ± 0.0000", "4.0639 ± 0.0000"],
            ["`LFM-BeyMS` (5s)", "`ItemKNN`", "4,117", "**0.0113** ± 0.0000", "**0.0880** ± 0.0000", "0.4446 ± 0.0000", "0.0677 ± 0.0000", "7.4209 ± 0.0000"],
            ["`LFM-BeyMS` (5s)", "`ALS-Binary`", "4,117", "0.0078 ± 0.0001", "0.0806 ± 0.0006", "0.7452 ± 0.0004", "0.0170 ± 0.0001", "4.8177 ± 0.0030"],
            ["`LFM-BeyMS` (5s)", "`ALS-Raw`", "4,117", "0.0080 ± 0.0001", "0.0785 ± 0.0007", "0.7014 ± 0.0010", "0.0229 ± 0.0002", "5.1896 ± 0.0085"],
            ["`LFM-BeyMS` (5s)", "`ALS-Log`", "4,117", "0.0080 ± 0.0002", "0.0807 ± 0.0008", "0.7347 ± 0.0005", "0.0183 ± 0.0001", "4.9061 ± 0.0044"],
            ["`Yambda-50M` (5s)", "`Random`", "9,154", "0.0000 ± 0.0000", "0.0006 ± 0.0001", "0.2094 ± 0.0005", "0.2546 ± 0.0002", "10.1072 ± 0.0058"],
            ["`Yambda-50M` (5s)", "`Popularity`", "9,154", "0.0070 ± 0.0000", "0.0775 ± 0.0000", "0.9613 ± 0.0000", "0.0006 ± 0.0000", "1.3406 ± 0.0000"],
            ["`Yambda-50M` (5s)", "`ItemKNN`", "9,154", "**0.0141** ± 0.0000", "0.1289 ± 0.0000", "0.7270 ± 0.0000", "0.0612 ± 0.0000", "3.9977 ± 0.0000"],
            ["`Yambda-50M` (5s)", "`ALS-Binary`", "9,154", "0.0129 ± 0.0001", "0.1416 ± 0.0002", "0.8075 ± 0.0001", "0.0299 ± 0.0001", "3.0758 ± 0.0015"],
            ["`Yambda-50M` (5s)", "`ALS-Raw`", "9,154", "0.0128 ± 0.0001", "0.1372 ± 0.0002", "0.7925 ± 0.0001", "0.0382 ± 0.0001", "3.2454 ± 0.0017"],
            ["`Yambda-50M` (5s)", "`ALS-Log`", "9,154", "0.0128 ± 0.0001", "**0.1419** ± 0.0003", "0.8045 ± 0.0001", "0.0319 ± 0.0001", "3.1094 ± 0.0015"],
            ["`Music4All` (3s)", "`Random`", "112,354", "0.0002 ± 0.0000", "0.0013 ± 0.0001", "0.5265 ± 0.0003", "1.0000 ± 0.0000", "8.7684 ± 0.0042"],
            ["`Music4All` (3s)", "`Popularity`", "112,354", "0.0069 ± 0.0000", "0.0335 ± 0.0000", "0.9604 ± 0.0000", "0.0020 ± 0.0000", "2.9137 ± 0.0000"],
            ["`Music4All` (3s)", "`ItemKNN`", "112,354", "**0.0404** ± 0.0000", "0.0930 ± 0.0000", "0.7635 ± 0.0000", "0.5432 ± 0.0000", "5.5627 ± 0.0000"],
            ["`Music4All` (3s)", "`ALS-Binary`", "112,354", "0.0308 ± 0.0000", "0.0926 ± 0.0001", "0.8436 ± 0.0001", "0.1857 ± 0.0005", "4.4846 ± 0.0009"],
            ["`Music4All` (3s)", "`ALS-Raw`", "112,354", "0.0329 ± 0.0001", "0.0919 ± 0.0002", "0.8288 ± 0.0001", "0.2939 ± 0.0009", "4.6835 ± 0.0019"],
            ["`Music4All` (3s)", "`ALS-Log`", "112,354", "0.0313 ± 0.0000", "**0.0932** ± 0.0001", "0.8409 ± 0.0001", "0.2051 ± 0.0005", "4.5216 ± 0.0019"],
        ],
        col_widths_in=[0.98, 0.82, 0.55, 0.98, 0.98, 0.98, 0.98, 0.98],
        font_size=7.2,
    )

    add_ieee_table(
        doc,
        "TABLE V",
        "RQ2 (Taste-Aware), RQ3 (Content CF), and RQ4 (Repeat vs. Discovery) Multi-Seed Results on `test_final` (K=10)",
        ["RQ", "Dataset", "Variant / Subgroup", "`N_users`", "Recall@10", "NDCG@10", "AvgNormPop / DiscProp", "Cov@10"],
        [
            ["RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (λ₁*=0.2, All)", "4,117", "0.0079 ± 0.0000", "0.0810 ± 0.0006", "0.7273 ± 0.0002 (Pop)", "0.0193"],
            ["RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (τ_u Low / High)", "1,355 / 1,382", "0.0119 / 0.0052", "0.0696 / 0.0940", "0.7188 / 0.7338 (Pop)", "0.0111 / 0.0126"],
            ["RQ3", "`LFM-BeyMS` (5s)", "`ContentHybrid` (γ*=0.2) / `Only` (γ=1)", "4,117", "0.0077 / 0.0002", "0.0803 / 0.0025", "0.7376 / 0.2066 (Pop)", "0.0176 / 0.0382"],
            ["RQ4", "`LFM-BeyMS` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "4,147", "0.0166 / 0.0107 / 0.0114", "0.3170 / 0.2308 / 0.2728", "0.0008 / 0.5002 / 0.2358 (Disc)", "0.0163 / 0.0138 / 0.0105"],
            ["RQ4", "`LFM-BeyMS` (5s)", "`PersonalFreq` baseline", "4,147", "**0.0332** ± 0.0000", "**0.6084** ± 0.0000", "0.0008 ± 0.0000 (Disc)", "0.0819"],
            ["RQ4", "`Yambda-50M` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "9,211", "0.0200 / 0.0151 / 0.0162", "0.4128 / 0.3257 / 0.3994", "0.0025 / 0.5003 / 0.1373 (Disc)", "0.0245 / 0.0253 / 0.0189"],
            ["RQ4", "`Yambda-50M` (5s)", "`PersonalFreq` baseline", "9,211", "**0.0345** ± 0.0000", "**0.6267** ± 0.0000", "0.0025 ± 0.0000 (Disc)", "0.1150"],
            ["RQ3", "`Music4All` (3s)", "`ContentHybrid` (γ*=0.1) / `Only` (γ=1)", "112,354", "0.0314 / 0.0050", "0.0932 / 0.0148", "0.8388 / 0.5999 (Pop)", "0.2086 / 0.5221"],
            ["RQ4", "`Music4All` (3s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "116,322", "0.0878 / 0.0618 / 0.0484", "0.3133 / 0.2362 / 0.2687", "0.0179 / 0.5019 / 0.3328 (Disc)", "0.3810 / 0.2788 / 0.1211"],
            ["RQ4", "`Music4All` (3s)", "`PersonalFreq` baseline", "116,322", "**0.1168** ± 0.0000", "**0.4723** ± 0.0000", "0.0179 ± 0.0000 (Disc)", "0.7595"],
        ],
        col_widths_in=[0.35, 0.90, 1.55, 0.65, 0.98, 0.98, 1.12, 0.72],
        footnote="Note: `Music4All-Onion` uses 3 seeds `[42, 123, 2026]` (`NDCG@10`/`Recall@10` std <= 0.0002); its RQ2 artist-file evaluation and seeds `[7, 999]` are scheduled for `v1.0`.",
        font_size=7.0,
    )
    switch_columns(doc, 2)

    # Single-column Fig. 3 & Fig. 4
    add_ieee_figure(
        doc,
        fig3_path,
        width_in=3.45,
        caption="**Fig. 3.** (RQ2) Five-seed `NDCG@10` across fit-only mainstreaminess (τ_u) and diversity (H_u) tertiles on "
                "`LFM-BeyMS` (`Popularity` vs. `Taste-Aware`, λ₁*=0.2).",
    )
    add_ieee_figure(
        doc,
        fig4_path,
        width_in=3.45,
        caption="**Fig. 4.** (RQ4) Accuracy (`NDCG@10`, mean ± std) vs. Novelty (`DiscoveryProp@10`) Pareto frontier across "
                "δ ∈ [0, 1], `Unconstrained`, and `PersonalFreq` on `LFM-BeyMS` (5s), `Yambda-50M` (5s), and `Music4All-Onion` (3s).",
    )

    # ==================== SECTION V ====================
    add_section_heading(doc, "V. Discussion and v1.0 Roadmap")
    add_callout_box(
        doc,
        "[STUDENT_INTERPRETATION_PENDING] All three dataset summaries are now verified in `docs/reports/t011_summaries/`. "
        "Please replace the scaffold bullets below with the team's own scientific interpretation referencing the exact verified metrics.",
    )

    add_subsection_heading(doc, "A. Structured Interpretation Scaffold (RQ1–RQ4)")
    add_bullet_p(
        doc,
        "**RQ1 (Frequency Compression):** Discuss why `ALS-Log` consistently outperforms `ALS-Raw` on `NDCG@10` across all 3 "
        "corpora (0.0807 vs. 0.0785 on `LFM-BeyMS`; 0.1419 vs. 0.1372 on `Yambda-50M`; 0.0932 vs. 0.0919 on `Music4All-Onion`), "
        "while `ItemKNN` leads `Recall@10` and `CatalogCoverage@10` with lower `AvgNormPop@10`.",
    )
    add_bullet_p(
        doc,
        "**RQ2 (Popularity Alignment vs. Accuracy):** Interpret why `Taste-Aware` (λ₁*=0.2) lowers `AvgNormPop@10` on `LFM-BeyMS` "
        "(0.7452 -> 0.7273) while raising overall `NDCG@10` (0.0806 -> 0.0810), and why `Low`-τ_u users still trail `High`-τ_u users (0.0696 vs. 0.0940).",
    )
    add_bullet_p(
        doc,
        "**RQ3 (Cross-Dataset Content Gain):** Contrast `Music4All-Onion` multi-layer content (γ*=0.1, `NDCG@10`=0.0932, `Cov@10` "
        "0.2051 -> 0.2086) with `LFM-BeyMS` 11-feature acoustic content (γ*=0.2, `NDCG@10`=0.0803) and the low pure-content (γ=1.0) accuracy on warm catalogs.",
    )
    add_bullet_p(
        doc,
        "**RQ4 (Repeat–Discovery Pareto Frontier):** Analyze why `LFM-BeyMS` and `Music4All-Onion` trace nearly overlapping Pareto "
        "frontiers in Fig. 4 (δ*=1.0: 0.3170 vs. 0.3133) below `Yambda-50M` (0.4128), and why `PersonalFreq` dominates pure repeat "
        "accuracy (0.4723–0.6267) at near-zero novelty.",
    )

    add_subsection_heading(doc, "B. Threats to Validity and v1.0 Roadmap")
    add_body_p(
        doc,
        "Key methodological threats include per-user (non-global) temporal cutoffs, `LFM-BeyMS` warm-start pruning (16.5% of "
        "`test_final` rows), shared Last.fm lineage between `Music4All-Onion` and `LFM-BeyMS`, and the 3-seed (`[42, 123, 2026]`) "
        "budget on `Music4All-Onion` in v0.3. For the final `v1.0` milestone, we plan:",
    )
    add_bullet_p(doc, "**1) Full `Music4All-Onion` Completion:** Adding seeds `[7, 999]` and running RQ2 once `id_information.tsv.bz2` artist metadata is linked.")
    add_bullet_p(doc, "**2) Component Ablations:** Adding `id_essentia`/`id_lyrics` on `Music4All-Onion`, `EntropyModulatedTasteReranker` (β>0), RQ4 `repeat_first` merge order, and `MusicKnowledgeBase` relaxation audits.")
    add_bullet_p(doc, "**3) Paired Statistical Significance:** User-level paired bootstrap resampling and Wilcoxon signed-rank tests with Holm–Bonferroni correction across all 5 seeds.")

    # ==================== CREDiT, AI USAGE, REFERENCES ====================
    add_section_heading(doc, "Author Contributions (CRediT)")
    add_body_p(
        doc,
        "M. Selçuk: Conceptualization, Writing – original draft, Visualization. A. Avcı: Methodology, Data curation, Formal analysis. "
        "A. Tercüman: Investigation, Validation, Writing – review & editing.",
        indent=False,
    )

    add_section_heading(doc, "AI Usage Statement")
    add_body_p(
        doc,
        "ChatGPT assisted with project planning, literature organization, and v0.1 drafting. Claude (Claude Code) assisted in v0.2 "
        "with dataset download/EDA, preprocessing/split implementation, and detecting a pre-split `k`-core leakage bug. For v0.3, "
        "AI coding assistants (Antigravity and Codex/GPT) assisted with frozen protocol formalization, sparse CSR model/evaluator/KB/multi-engine "
        "implementation, 76 synthetic unit/E2E tests, automated IEEE figure/table generation, and LaTeX/Word structuring; no fabricated "
        "results were generated. The authors verify and take full responsibility for all content, references, code, and claims.",
        indent=False,
    )

    add_section_heading(doc, "References")
    refs = [
        "[1] Y. Hu, Y. Koren, and C. Volinsky, \"Collaborative filtering for implicit feedback datasets,\" in *Proc. IEEE ICDM*, 2008, doi: 10.1109/ICDM.2008.22.",
        "[2] D. Sánchez-Moreno, A. B. Gil-González, M. D. Muñoz Vicente, V. F. López Batista, and M. N. Moreno García, \"A collaborative filtering method for music recommendation using playing coefficients for artists and users,\" *Expert Systems with Applications*, vol. 66, pp. 234–244, 2016, doi: 10.1016/j.eswa.2016.09.019.",
        "[3] A. Ploshkin *et al.*, \"Yambda-5B: A large-scale multi-modal dataset for ranking and retrieval,\" arXiv:2505.22238, 2025.",
        "[4] M. Schedl and D. Hauger, \"Tailoring music recommendations to users by considering diversity, mainstreaminess, and novelty,\" in *Proc. ACM SIGIR*, 2015, pp. 947–950, doi: 10.1145/2766462.2767763.",
        "[5] D. Kowald, P. Muellner, E. Zangerle, C. Bauer, M. Schedl, and E. Lex, \"Support the underground: Characteristics of beyond-mainstream music listeners,\" *EPJ Data Science*, vol. 10, art. 14, 2021, doi: 10.1140/epjds/s13688-021-00268-9.",
        "[6] Y. Deldjoo, M. Schedl, and P. Knees, \"Content-driven music recommendation: Evolution, state of the art, and challenges,\" *Computer Science Review*, vol. 51, art. 100618, 2024, doi: 10.1016/j.cosrev.2024.100618.",
        "[7] M. Moscati *et al.*, \"Music4All-Onion: A large-scale multi-faceted content-centric music recommendation dataset,\" in *Proc. ACM CIKM*, 2022, doi: 10.1145/3511808.3557656.",
        "[8] Y.-M. Tamm, G. Meehan, V. Nekl, V. Vančura, R. Alves, J. Pauwels, and A. Aljanaki, \"Leveraging artist catalogs for cold-start music recommendation,\" in *Proc. 34th ACM Conf. User Modeling, Adaptation and Personalization (UMAP '26)*, Gothenburg, Sweden, 2026, doi: 10.1145/3774935.3806178.",
        "[9] V.-A. Tran, G. Salha-Galvan, B. Sguerra, and R. Hennequin, \"Transformers meet ACT-R: Repeat-aware and sequential listening session recommendation,\" in *Proc. 18th ACM Conf. Recommender Systems (RecSys '24)*, Bari, Italy, 2024, doi: 10.1145/3640457.3688139.",
        "[10] M. Schedl, \"The LFM-1b dataset for music retrieval and recommendation,\" in *Proc. ACM ICMR*, 2016, doi: 10.1145/2911996.2912004.",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        pf = p.paragraph_format
        pf.left_indent = Inches(0.22)
        pf.first_line_indent = Inches(-0.22)
        pf.space_before = Pt(0)
        pf.space_after = Pt(2.0)
        pf.line_spacing = 1.03
        add_rich_runs(p, ref, base_size=8.0, mono_size=7.5)

    doc.save(DOCX_PATH)
    return DOCX_PATH


if __name__ == "__main__":
    out = build_docx()
    print(f"Built IEEE Word report: {out} ({out.stat().st_size:,} bytes)")
