"""Build the IEEE two-column Word (.docx) version of the I2RS Group A v1.0 report
(`report/I2RS_2627F_GroupA_v10_DRAFT.docx`) with:
  1. Native Microsoft Word OMML (<m:oMath>) equations for all 10 numbered formulas (1)-(10),
  2. Clickable inline paper citations [1]-[10], clickable dataset/DOI links, and subtle
     Consolas inline code shading,
  3. High-resolution layered System Architecture Pipeline diagram and v1.0 ablation/significance
     tables dynamically populated from `docs/reports/` JSON summaries.

Mirrors `report/v10_IEEE_REPORT.tex` 1-to-1 using verified numbers from
`docs/reports/dataset_feature_inventory.json`, `docs/reports/verify_*.json`,
`docs/reports/t011_summaries/<dataset>/summary_mean_std.json`, and
`docs/reports/v10_summaries/<dataset>/{ablation_summary,significance_discovery,significance_full_warm}.json`.

Usage:
    python report/build_ieee_docx.py
    python report/build_ieee_docx.py --output /tmp/test_v10.docx
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

from lxml import etree

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.opc.constants import RELATIONSHIP_TYPE as RT
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import nsdecls, qn
from docx.shared import Inches, Pt, RGBColor

REPO_ROOT = Path(__file__).resolve().parents[1]
REPORT_DIR = REPO_ROOT / "report"
FIGURES_DIR = REPORT_DIR / "figures"
T011_DIR = REPO_ROOT / "docs" / "reports" / "t011_summaries"
V10_DIR = REPO_ROOT / "docs" / "reports" / "v10_summaries"
DOCX_PATH = REPORT_DIR / "I2RS_2627F_GroupA_v10_DRAFT.docx"

# Verified paper & dataset URLs (100% matched to EQUATION_AND_CITATION_AUDIT.md)
REF_URLS: dict[str, str] = {
    "1": "https://doi.org/10.1109/ICDM.2008.22",
    "2": "https://doi.org/10.1016/j.eswa.2016.09.019",
    "3": "https://arxiv.org/abs/2505.22238",
    "4": "https://doi.org/10.1145/2766462.2767763",
    "5": "https://doi.org/10.1140/epjds/s13688-021-00268-9",
    "6": "https://doi.org/10.1145/2911996.2912004",
    "7": "https://doi.org/10.1016/j.cosrev.2024.100618",
    "8": "https://doi.org/10.1145/3511808.3557656",
    "9": "https://doi.org/10.1145/3774935.3806178",
    "10": "https://doi.org/10.1145/3640457.3688139",
}

DATASET_URLS: dict[str, str] = {
    "m4a": "https://doi.org/10.5281/zenodo.15394646",
    "lfm_concept": "https://doi.org/10.5281/zenodo.3784764",
    "lfm_version": "https://doi.org/10.5281/zenodo.3784765",
    "yambda": "https://huggingface.co/datasets/yandex/yambda",
}


# ---------------------------------------------------------------------------
# 1. Render Fig. 1: Modern Layered Pipeline Architecture (600-DPI PNG + SVG)
# ---------------------------------------------------------------------------
def render_fig1_pipeline() -> tuple[Path, Path]:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    out_png = FIGURES_DIR / "fig_architecture_pipeline.png"
    out_svg = FIGURES_DIR / "fig_architecture_pipeline.svg"

    fig, ax = plt.subplots(figsize=(11.4, 4.35))
    ax.set_xlim(0, 11.4)
    ax.set_ylim(0, 4.35)
    ax.axis("off")

    # Subtle stage swimlane backdrops
    stages = [
        (0.06, 0.14, 1.88, 3.85, "#F8FAFC", "#CBD5E1", "STAGE 1: 3 CORPORA"),
        (2.12, 0.14, 1.92, 3.85, "#F8FAFC", "#CBD5E1", "STAGE 2: SPLIT & CSR"),
        (4.22, 0.14, 1.72, 3.85, "#F0FDFA", "#99F6E4", "STAGE 3: CORE CF"),
        (6.12, 0.14, 2.22, 3.85, "#F0FDFA", "#99F6E4", "STAGE 4: RQ2–RQ4"),
        (8.52, 0.14, 2.82, 3.85, "#FAF5FF", "#D8B4FE", "STAGE 5: KB, ENGINE & EVAL"),
    ]
    for x, y, w, h, fc, ec, title in stages:
        bg = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.10",
            facecolor=fc, edgecolor=ec, linewidth=0.9, linestyle="--", zorder=0,
        )
        ax.add_patch(bg)
        ax.text(
            x + w / 2, y + h + 0.14, title, ha="center", va="center",
            fontsize=8.2, fontweight="bold", fontfamily="sans-serif", color="#334155",
        )

    def card(x, y, w, h, title, lines, fc, ec, accent, badge=None, badge_fc="#DCFCE7", badge_tc="#166534"):
        sh = FancyBboxPatch(
            (x + 0.03, y - 0.03), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor="#94A3B8", edgecolor="none", alpha=0.20, zorder=1,
        )
        ax.add_patch(sh)
        box = FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=fc, edgecolor=ec, linewidth=1.15, zorder=2,
        )
        ax.add_patch(box)
        bar_h = 0.30
        bar = FancyBboxPatch(
            (x, y + h - bar_h), w, bar_h, boxstyle="round,pad=0.02,rounding_size=0.08",
            facecolor=accent, edgecolor=ec, linewidth=0.8, zorder=3,
        )
        ax.add_patch(bar)
        ax.text(
            x + w / 2, y + h - bar_h / 2, title,
            ha="center", va="center", fontsize=8.4, fontweight="bold",
            fontfamily="sans-serif", color="#FFFFFF", zorder=4,
        )
        body_y = y + (h - bar_h) / 2 + (0.09 if badge else 0.0)
        ax.text(
            x + w / 2, body_y, "\n".join(lines),
            ha="center", va="center", fontsize=7.4,
            fontfamily="sans-serif", color="#0F172A", linespacing=1.25, zorder=4,
        )
        if badge:
            bp = FancyBboxPatch(
                (x + 0.07, y + 0.05), w - 0.14, 0.23,
                boxstyle="round,pad=0.01,rounding_size=0.05",
                facecolor=badge_fc, edgecolor="none", zorder=4,
            )
            ax.add_patch(bp)
            ax.text(
                x + w / 2, y + 0.165, badge, ha="center", va="center",
                fontsize=6.6, fontweight="bold", fontfamily="sans-serif",
                color=badge_tc, zorder=5,
            )

    def arrow(x1, y1, x2, y2, rad=0.0, color="#475569", lw=1.35, style="-"):
        arr = FancyArrowPatch(
            (x1, y1), (x2, y2),
            arrowstyle="-|>,head_length=5.2,head_width=3.0",
            connectionstyle=f"arc3,rad={rad}",
            color=color, linewidth=lw, linestyle=style, zorder=6,
        )
        ax.add_patch(arr)

    # --- STAGE 1: 3 Dataset Cards ---
    card(0.14, 2.72, 1.72, 1.08, "Music4All-Onion",
         ["202.4M trainval", "RQ1, RQ3, RQ4, IV-D"], "#FFFFFF", "#059669", "#059669",
         badge="5 seeds (full)", badge_fc="#D1FAE5", badge_tc="#065F46")
    card(0.14, 1.48, 1.72, 1.08, "LFM-BeyMS",
         ["12.3M trainval", "RQ1–RQ4, IV-D"], "#FFFFFF", "#0284C7", "#0284C7",
         badge="5 seeds (full)", badge_fc="#E0F2FE", badge_tc="#075985")
    card(0.14, 0.24, 1.72, 1.08, "Yambda-50M",
         ["36.4M (~300.9d, 5s)", "RQ1, RQ4, IV-D"], "#FFFFFF", "#EA580C", "#EA580C",
         badge="5 seeds (full)", badge_fc="#FFEDD5", badge_tc="#9A3412")

    # --- STAGE 2: Leakage-Free Data Pipe ---
    card(2.20, 2.24, 1.76, 1.50, "Split & k=5",
         ["Per-user 72/8/20", "Train-only k=5", "verify_splits.py"], "#FFFFFF", "#334155", "#334155",
         badge="0 Cold / 0 Leakage", badge_fc="#DCFCE7", badge_tc="#166534")
    card(2.20, 0.38, 1.76, 1.50, "Fit-Only CSR",
         ["Sparse float32 CSR", "Artist & pop(i)", "data_loader.py"], "#FFFFFF", "#334155", "#475569",
         badge="Fit-stage only", badge_fc="#E2E8F0", badge_tc="#1E293B")

    # --- STAGE 3: Core CF Backbone (RQ1) ---
    card(4.30, 1.08, 1.56, 2.00, "(RQ1) ALS + Base",
         ["binary / raw / log", "solver alpha=1.0", "+ 5 Baselines", "als.py"],
         "#FFFFFF", "#0F766E", "#0F766E",
         badge="12-trial val tune", badge_fc="#CCFBF1", badge_tc="#115E59")

    # --- STAGE 4: 3 Parallel Specialized Branches ---
    card(6.20, 2.72, 2.06, 1.08, "(RQ2) Taste-Aware",
         ["LFM artist + Univ.", "Entropy mod. (β=0.5)"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="λ1*=0.2, IV-D ablat.", badge_fc="#CCFBF1", badge_tc="#115E59")
    card(6.20, 1.48, 2.06, 1.08, "(RQ3) Content CF",
         ["Dense + TF-IDF", "content.py"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="γ blend + fallback", badge_fc="#CCFBF1", badge_tc="#115E59")
    card(6.20, 0.24, 2.06, 1.08, "(RQ4) Repeat/Disc.",
         ["Per-K δ-quota", "repeat_discovery.py"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="Full-warm trade-off", badge_fc="#CCFBF1", badge_tc="#115E59")

    # --- STAGE 5: Ablation + Offline Evaluator & Paired Significance ---
    card(8.60, 2.34, 1.28, 1.46, "Ablation",
         ["UnifiedHybrid", "Leave-one-out", "ablation.py"], "#FFFFFF", "#D97706", "#D97706",
         badge="5s all 3 corpora", badge_fc="#FEF3C7", badge_tc="#92400E")
    card(9.98, 2.34, 1.28, 1.46, "Code Ext.",
         ["MusicKB", "HybridEngine", "(Not eval.)"], "#FFFFFF", "#64748B", "#64748B",
         badge="Unit-tested", badge_fc="#E2E8F0", badge_tc="#334155")
    card(8.60, 0.26, 2.66, 1.68, "Offline Eval & Paired Sig.",
         ["Full-Catalog Batched (K=10, 20)", "Wilcoxon + Holm + 95% Boot CI", "5 seeds across all 3 corpora"],
         "#FFFFFF", "#1D4ED8", "#1D4ED8",
         badge="86 core tests | v1.0", badge_fc="#DBEAFE", badge_tc="#1E40AF")

    # Arrows Stage 1 -> Stage 2
    arrow(1.84, 3.27, 2.22, 3.10, rad=-0.06, color="#059669")
    arrow(1.84, 2.03, 2.22, 2.75, rad=0.05, color="#0284C7")
    arrow(1.84, 0.79, 2.22, 2.45, rad=0.14, color="#EA580C")
    arrow(3.08, 2.26, 3.08, 1.90, color="#334155")

    # Stage 2 -> Stage 3
    arrow(3.94, 1.25, 4.32, 1.95, rad=-0.10, color="#0F766E")

    # Stage 3 -> Stage 4 (RQ1 feeds RQ2, RQ3, RQ4)
    arrow(5.84, 2.35, 6.22, 3.25, rad=-0.10, color="#0D9488")
    arrow(5.84, 2.09, 6.22, 2.03, rad=0.0, color="#0D9488")
    arrow(5.84, 1.80, 6.22, 0.79, rad=0.10, color="#0D9488")

    # Stage 4 -> Stage 5 (Demo Track: KB -> Multi-Engine)
    arrow(8.24, 3.27, 8.62, 3.25, color="#D97706")
    arrow(8.24, 2.15, 8.62, 2.95, rad=-0.08, color="#D97706")
    arrow(8.24, 1.05, 8.62, 2.60, rad=-0.12, color="#D97706", style="--")
    arrow(9.86, 3.07, 10.00, 3.07, color="#7E22CE")

    # Stage 4 -> Stage 5 (Offline Eval Track)
    arrow(8.24, 0.72, 8.62, 0.85, color="#1D4ED8")
    arrow(8.24, 1.80, 8.62, 1.25, rad=0.08, color="#1D4ED8")

    fig.tight_layout(pad=0.12)
    fig.savefig(out_png, dpi=600, bbox_inches="tight")
    fig.savefig(out_svg, bbox_inches="tight")
    plt.close(fig)
    out_svg.write_text(
        "\n".join(line.rstrip() for line in out_svg.read_text(encoding="utf-8").splitlines()) + "\n",
        encoding="utf-8",
    )
    return out_png, out_svg


# ---------------------------------------------------------------------------
# 2. Native Microsoft Word OMML (<m:oMath>) Equation Builder
# ---------------------------------------------------------------------------
M_NS = "http://schemas.openxmlformats.org/officeDocument/2006/math"
W_NS = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
M = f"{{{M_NS}}}"
W = f"{{{W_NS}}}"


def m_r(text: str, upright: bool = False, bold: bool = False, size_half_pt: int = 18) -> etree._Element:
    """Create an OMML math run (<m:r>) in Cambria Math."""
    r = etree.Element(f"{M}r")
    if upright or bold:
        rPr = etree.SubElement(r, f"{M}rPr")
        if upright:
            etree.SubElement(rPr, f"{M}nor")
        if bold:
            sty = etree.SubElement(rPr, f"{M}sty")
            sty.set(f"{M}val", "b" if upright else "bi")
    wrPr = etree.SubElement(r, f"{W}rPr")
    rFonts = etree.SubElement(wrPr, f"{W}rFonts")
    rFonts.set(f"{W}ascii", "Cambria Math")
    rFonts.set(f"{W}hAnsi", "Cambria Math")
    sz = etree.SubElement(wrPr, f"{W}sz")
    sz.set(f"{W}val", str(size_half_pt))
    t = etree.SubElement(r, f"{M}t")
    t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")
    t.text = text
    return r


def m_seq(*elems) -> list[etree._Element]:
    out = []
    for e in elems:
        if isinstance(e, list):
            out.extend(e)
        else:
            out.append(e)
    return out


def m_wrap(tag: str, children) -> etree._Element:
    el = etree.Element(f"{M}{tag}")
    for c in (children if isinstance(children, list) else [children]):
        el.append(c)
    return el


def m_sub(base, sub) -> etree._Element:
    el = etree.Element(f"{M}sSub")
    el.append(m_wrap("e", base))
    el.append(m_wrap("sub", sub))
    return el


def m_sup(base, sup) -> etree._Element:
    el = etree.Element(f"{M}sSup")
    el.append(m_wrap("e", base))
    el.append(m_wrap("sup", sup))
    return el


def m_subsup(base, sub, sup) -> etree._Element:
    el = etree.Element(f"{M}sSubSup")
    el.append(m_wrap("e", base))
    el.append(m_wrap("sub", sub))
    el.append(m_wrap("sup", sup))
    return el


def m_frac(num, den) -> etree._Element:
    el = etree.Element(f"{M}f")
    el.append(m_wrap("num", num))
    el.append(m_wrap("den", den))
    return el


def m_nary(op_char: str, sub=None, sup=None, body=None) -> etree._Element:
    el = etree.Element(f"{M}nary")
    pr = etree.SubElement(el, f"{M}naryPr")
    ch = etree.SubElement(pr, f"{M}chr")
    ch.set(f"{M}val", op_char)
    lim = etree.SubElement(pr, f"{M}limLoc")
    lim.set(f"{M}val", "subSup")
    if sub is None:
        hs = etree.SubElement(pr, f"{M}subHide")
        hs.set(f"{M}val", "1")
    if sup is None:
        hp = etree.SubElement(pr, f"{M}supHide")
        hp.set(f"{M}val", "1")
    el.append(m_wrap("sub", sub if sub is not None else []))
    el.append(m_wrap("sup", sup if sup is not None else []))
    el.append(m_wrap("e", body if body is not None else []))
    return el


def m_delim(inner, beg: str = "(", end: str = ")") -> etree._Element:
    el = etree.Element(f"{M}d")
    pr = etree.SubElement(el, f"{M}dPr")
    b = etree.SubElement(pr, f"{M}begChr")
    b.set(f"{M}val", beg)
    e = etree.SubElement(pr, f"{M}endChr")
    e.set(f"{M}val", end)
    el.append(m_wrap("e", inner))
    return el


def m_accent(base, ch: str) -> etree._Element:
    el = etree.Element(f"{M}acc")
    pr = etree.SubElement(el, f"{M}accPr")
    c = etree.SubElement(pr, f"{M}chr")
    c.set(f"{M}val", ch)
    el.append(m_wrap("e", base))
    return el


def make_omath(children) -> etree._Element:
    omath = etree.Element(f"{M}oMath")
    for c in (children if isinstance(children, list) else [children]):
        omath.append(c)
    return omath


def add_omml_equation(doc: Document, omath_lines: list[etree._Element], number: int) -> None:
    """Place native Word OMML equation(s) in a borderless 2-column IEEE equation row."""
    tbl = doc.add_table(rows=1, cols=2)
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    tblPr = tbl._tbl.tblPr
    tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="none"/><w:bottom w:val="none"/>'
        '  <w:left w:val="none"/><w:right w:val="none"/>'
        '  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))

    c_eq, c_num = tbl.rows[0].cells
    c_eq.width = Inches(3.08)
    c_num.width = Inches(0.40)
    c_eq.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    c_num.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    set_cell_margins(c_eq, top=25, bottom=25, left=10, right=15)
    set_cell_margins(c_num, top=25, bottom=25, left=5, right=0)

    for idx, om in enumerate(omath_lines):
        p = c_eq.paragraphs[0] if idx == 0 else c_eq.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(1.5 if idx < len(omath_lines) - 1 else 0)
        p._p.append(om)

    p_num = c_num.paragraphs[0]
    p_num.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    p_num.paragraph_format.space_before = Pt(0)
    p_num.paragraph_format.space_after = Pt(0)
    rn = p_num.add_run(f"({number})")
    rn.font.name = "Times New Roman"
    rn.font.size = Pt(9.0)

    # Small breathing space after equation
    sp = doc.add_paragraph()
    sp.paragraph_format.space_before = Pt(0)
    sp.paragraph_format.space_after = Pt(2)


# ---------------------------------------------------------------------------
# 3. Word XML, Hyperlink & IEEE Styling Helpers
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


def add_hyperlink(paragraph, text: str, url: str, font_size: float = 10.0,
                  bold: bool = False, italic: bool = False, mono: bool = False) -> None:
    """Insert a genuine clickable Word hyperlink (blue, subtle, opens paper/dataset URL)."""
    part = paragraph.part
    r_id = part.relate_to(url, RT.HYPERLINK, is_external=True)

    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)

    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")

    rFonts = OxmlElement("w:rFonts")
    fname = "Consolas" if mono else "Times New Roman"
    rFonts.set(qn("w:ascii"), fname)
    rFonts.set(qn("w:hAnsi"), fname)
    rPr.append(rFonts)

    sz = OxmlElement("w:sz")
    sz.set(qn("w:val"), str(int(font_size * 2)))
    rPr.append(sz)

    color = OxmlElement("w:color")
    color.set(qn("w:val"), "1D4ED8")
    rPr.append(color)

    u = OxmlElement("w:u")
    u.set(qn("w:val"), "single")
    rPr.append(u)

    if bold:
        rPr.append(OxmlElement("w:b"))
    if italic:
        rPr.append(OxmlElement("w:i"))

    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def apply_code_shading(run) -> None:
    """Apply subtle light-gray badge shading to inline Consolas code runs."""
    rPr = run._r.get_or_add_rPr()
    rPr.append(parse_xml(f'<w:shd {nsdecls("w")} w:val="clear" w:color="auto" w:fill="F1F5F9"/>'))


_MATH_TOK_RE = re.compile(
    r"\b(c|d|p|r|H|τ|x|y|v|n|q|I|A|C|G|R|D|U|L|Ĥ|score)_(ui|u|v|i|z|fit|eval|b|CF|holm|0\.80)(?:\^(\(K\)|disc|full|fit|eval|plays))?"
)


def _add_plain_with_subscripts(p, text: str, base_size: float, base_bold: bool, base_italic: bool) -> None:
    text = text.replace("<=", "≤").replace(">=", "≥")
    pos = 0
    for m in _MATH_TOK_RE.finditer(text):
        if m.start() > pos:
            r = p.add_run(text[pos:m.start()])
            r.font.name = "Times New Roman"
            r.font.size = Pt(base_size)
            r.bold = base_bold
            r.italic = base_italic
        r_base = p.add_run(m.group(1))
        r_base.font.name = "Times New Roman"
        r_base.font.size = Pt(base_size)
        r_base.bold = base_bold
        r_base.italic = base_italic
        r_sub = p.add_run(m.group(2))
        r_sub.font.name = "Times New Roman"
        r_sub.font.size = Pt(base_size)
        r_sub.font.subscript = True
        r_sub.bold = base_bold
        r_sub.italic = base_italic
        if m.group(3):
            r_sup = p.add_run(m.group(3))
            r_sup.font.name = "Times New Roman"
            r_sup.font.size = Pt(base_size)
            r_sup.font.superscript = True
            r_sup.bold = base_bold
            r_sup.italic = base_italic
        pos = m.end()
    if pos < len(text):
        r = p.add_run(text[pos:])
        r.font.name = "Times New Roman"
        r.font.size = Pt(base_size)
        r.bold = base_bold
        r.italic = base_italic


def add_rich_runs(p, text: str, base_size: float = 10.0, base_italic: bool = False,
                  base_bold: bool = False, mono_size: float | None = None,
                  enable_cite_links: bool = True) -> None:
    """Parse inline `code`, **bold** (allowing single '*' inside), <i>italic</i>, [label](url), and clickable [1]-[10] citations."""
    if mono_size is None:
        mono_size = max(base_size - 1.0, 7.0)
    pattern = re.compile(r"(\[[^\]]+\]\(https?://[^)]+\)|`[^`]+`|\*\*(?:(?!\*\*).)+\*\*|<i>.*?</i>|\[(?:10|[1-9])\])")
    for part in pattern.split(text):
        if not part:
            continue
        m_link = re.fullmatch(r"\[([^\]]+)\]\((https?://[^)]+)\)", part)
        if m_link:
            lbl, url = m_link.group(1), m_link.group(2)
            is_mono = lbl.startswith("`") and lbl.endswith("`")
            if is_mono:
                lbl = lbl[1:-1]
            add_hyperlink(p, lbl, url, font_size=mono_size if is_mono else base_size,
                          bold=base_bold, italic=base_italic, mono=is_mono)
            continue
        if enable_cite_links and re.fullmatch(r"\[(?:10|[1-9])\]", part):
            num = part[1:-1]
            add_hyperlink(p, part, REF_URLS[num], font_size=base_size, bold=base_bold, italic=base_italic)
            continue
        if part.startswith("`") and part.endswith("`"):
            r = p.add_run(part[1:-1])
            r.font.name = "Consolas"
            r.font.size = Pt(mono_size)
            r.font.color.rgb = RGBColor(0x0F, 0x17, 0x2A)
            r.bold = base_bold
            r.italic = base_italic
            apply_code_shading(r)
        elif part.startswith("**") and part.endswith("**"):
            inner = part[2:-2]
            add_rich_runs(p, inner, base_size=base_size, base_italic=base_italic,
                          base_bold=True, mono_size=mono_size, enable_cite_links=enable_cite_links)
        elif part.startswith("<i>") and part.endswith("</i>"):
            inner = part[3:-4]
            add_rich_runs(p, inner, base_size=base_size, base_italic=True,
                          base_bold=base_bold, mono_size=mono_size, enable_cite_links=enable_cite_links)
        else:
            _add_plain_with_subscripts(p, part, base_size, base_bold, base_italic)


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
    keep_together: bool = False,
    merge_cols: tuple[int, ...] = (),
    col_alignments: list[WD_ALIGN_PARAGRAPH] | None = None,
) -> None:
    p_lbl = doc.add_paragraph()
    p_lbl.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_lbl.paragraph_format.space_before = Pt(5)
    p_lbl.paragraph_format.space_after = Pt(1)
    p_lbl.paragraph_format.keep_with_next = True
    r1 = p_lbl.add_run(label.upper())
    r1.font.name = "Times New Roman"
    r1.font.size = Pt(8.0)
    r1.bold = True

    p_tit = doc.add_paragraph()
    p_tit.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_tit.paragraph_format.space_before = Pt(0)
    p_tit.paragraph_format.space_after = Pt(2.5)
    p_tit.paragraph_format.keep_with_next = True
    add_rich_runs(p_tit, title.upper(), base_size=8.0, mono_size=7.5, enable_cite_links=False)

    tbl = doc.add_table(rows=1 + len(rows), cols=len(headers))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    apply_ieee_table_borders(tbl)

    pad_v = 16 if keep_together else 25
    total_rows = 1 + len(rows)

    for c_idx, h in enumerate(headers):
        cell = tbl.rows[0].cells[c_idx]
        if col_widths_in:
            cell.width = Inches(col_widths_in[c_idx])
        set_cell_margins(cell, top=28 if keep_together else 35, bottom=28 if keep_together else 35, left=40, right=40)
        p = cell.paragraphs[0]
        p.alignment = col_alignments[c_idx] if col_alignments else (WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT)
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if keep_together:
            p.paragraph_format.keep_with_next = True
        add_rich_runs(p, f"**{h}**", base_size=font_size, mono_size=font_size - 0.5, enable_cite_links=False)
    if keep_together:
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    # Precompute vertical merge state per (data row index 1..N, col index)
    vmerge_state: dict[tuple[int, int], str] = {}
    for c_idx in merge_cols:
        r_start = 0
        while r_start < len(rows):
            key = (rows[r_start][0], rows[r_start][c_idx])
            r_end = r_start
            while r_end + 1 < len(rows) and (rows[r_end + 1][0], rows[r_end + 1][c_idx]) == key:
                r_end += 1
            if r_end > r_start:
                vmerge_state[(r_start + 1, c_idx)] = "restart"
                for rr in range(r_start + 2, r_end + 2):
                    vmerge_state[(rr, c_idx)] = "continue"
            r_start = r_end + 1

    for r_idx, row_vals in enumerate(rows, start=1):
        if keep_together:
            tbl.rows[r_idx]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        is_group_boundary = bool(merge_cols) and r_idx > 1 and rows[r_idx - 1][0] != rows[r_idx - 2][0]
        for c_idx, val in enumerate(row_vals):
            cell = tbl.rows[r_idx].cells[c_idx]
            if col_widths_in:
                cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=40, right=40)
            tcPr = cell._tc.get_or_add_tcPr()
            if is_group_boundary:
                tcPr.append(parse_xml(
                    f'<w:tcBorders {nsdecls("w")}>'
                    '  <w:top w:val="single" w:sz="4" w:space="0" w:color="CBD5E1"/>'
                    '</w:tcBorders>'
                ))
            vm = vmerge_state.get((r_idx, c_idx))
            if vm is not None:
                vMerge = OxmlElement("w:vMerge")
                if vm == "restart":
                    vMerge.set(qn("w:val"), "restart")
                tcPr.append(vMerge)
                cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
            p = cell.paragraphs[0]
            p.alignment = col_alignments[c_idx] if col_alignments else (WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.01
            if keep_together and r_idx < total_rows - 1:
                p.paragraph_format.keep_with_next = True
            if vm != "continue":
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
# 4. All 11 Native Word OMML Equations (1)-(11)
# ---------------------------------------------------------------------------
def build_eq1() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("c"), m_r("ui")), m_r(" = 1 + α ", upright=True),
            m_r("f"), m_delim(m_sub(m_r("r"), m_r("ui"))), m_r(",  ", upright=True),
            m_sub(m_r("p"), m_r("ui")), m_r(" = 𝕀", upright=True),
            m_delim(m_seq(m_sub(m_r("r"), m_r("ui")), m_r(" > 0", upright=True)), "[", "]"),
        )),
        make_omath(m_seq(
            m_r("f"), m_delim(m_r("r")), m_r(" ∈ ", upright=True),
            m_delim(m_seq(
                m_r("𝕀", upright=True), m_delim(m_r("r > 0"), "[", "]"),
                m_r(", ", upright=True), m_r("r"), m_r(", ln", upright=True),
                m_delim(m_r("1 + r")),
            ), "{", "}"),
        )),
    ]


def build_eq2() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("min", upright=True), m_r("X,Y", bold=True)), m_r(" ", upright=True),
            m_nary("∑", sub=m_r("u,i"), body=m_seq(
                m_sub(m_r("c"), m_r("ui")),
                m_sup(m_delim(m_seq(
                    m_sub(m_r("p"), m_r("ui")), m_r(" − ", upright=True),
                    m_subsup(m_r("x", bold=True), m_r("u"), m_r("⊤", upright=True)),
                    m_sub(m_r("y", bold=True), m_r("i")),
                )), m_r("2", upright=True)),
            )),
            m_r(" + λ", upright=True),
            m_delim(m_seq(
                m_nary("∑", sub=m_r("u"), body=m_subsup(m_delim(m_sub(m_r("x", bold=True), m_r("u")), "‖", "‖"), m_r("2", upright=True), m_r("2", upright=True))),
                m_r(" + ", upright=True),
                m_nary("∑", sub=m_r("i"), body=m_subsup(m_delim(m_sub(m_r("y", bold=True), m_r("i")), "‖", "‖"), m_r("2", upright=True), m_r("2", upright=True))),
            )),
        )),
        make_omath(m_seq(
            m_sub(m_r("score", upright=True), m_r("CF", upright=True)),
            m_delim(m_r("u, i")), m_r(" = ", upright=True),
            m_subsup(m_r("x", bold=True), m_r("u"), m_r("⊤", upright=True)),
            m_sub(m_r("y", bold=True), m_r("i")),
        )),
    ]


def build_eq3() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("H"), m_r("u")), m_r(" = −", upright=True),
            m_nary("∑", sub=m_seq(m_r("a ∈ "), m_sub(m_r("A"), m_r("u"))), body=m_seq(
                m_sub(m_r("p"), m_r("u,a")), m_r(" ln", upright=True),
                m_delim(m_sub(m_r("p"), m_r("u,a"))),
            )),
            m_r(",   ", upright=True),
            m_sub(m_r("p"), m_r("u,a")), m_r(" = ", upright=True),
            m_frac(
                m_sub(m_r("c"), m_r("u,a")),
                m_nary("∑", sub=m_seq(m_r("a' ∈ "), m_sub(m_r("A"), m_r("u"))), body=m_sub(m_r("c"), m_r("u,a'"))),
            ),
        )),
    ]


def build_eq4() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("CF", upright=True)), m_delim(m_r("u,i")),
            m_r(" = ", upright=True),
            m_frac(
                m_seq(m_sub(m_r("score", upright=True), m_r("CF", upright=True)), m_delim(m_r("u,i")), m_r(" − ", upright=True),
                      m_sub(m_r("min", upright=True), m_seq(m_r("j∈"), m_sub(m_r("C"), m_r("u")))),
                      m_sub(m_r("score", upright=True), m_r("CF", upright=True)), m_delim(m_r("u,j"))),
                m_seq(m_sub(m_r("max", upright=True), m_seq(m_r("j∈"), m_sub(m_r("C"), m_r("u")))),
                      m_sub(m_r("score", upright=True), m_r("CF", upright=True)), m_delim(m_r("u,j")), m_r(" − ", upright=True),
                      m_sub(m_r("min", upright=True), m_seq(m_r("j∈"), m_sub(m_r("C"), m_r("u")))),
                      m_sub(m_r("score", upright=True), m_r("CF", upright=True)), m_delim(m_r("u,j"))),
            ),
        )),
        make_omath(m_seq(
            m_r("pop", upright=True), m_delim(m_r("i")), m_r(" = ", upright=True),
            m_frac(
                m_seq(m_r("ln", upright=True), m_delim(m_seq(m_r("1 + "), m_subsup(m_r("n"), m_r("i"), m_r("users", upright=True)))),
                      m_r(" − ", upright=True), m_sub(m_r("min", upright=True), m_r("j")), m_r(" ln", upright=True),
                      m_delim(m_seq(m_r("1 + "), m_subsup(m_r("n"), m_r("j"), m_r("users", upright=True))))),
                m_seq(m_sub(m_r("max", upright=True), m_r("j")), m_r(" ln", upright=True),
                      m_delim(m_seq(m_r("1 + "), m_subsup(m_r("n"), m_r("j"), m_r("users", upright=True)))),
                      m_r(" − ", upright=True), m_sub(m_r("min", upright=True), m_r("j")), m_r(" ln", upright=True),
                      m_delim(m_seq(m_r("1 + "), m_subsup(m_r("n"), m_r("j"), m_r("users", upright=True))))),
            ),
        )),
    ]


def build_eq5() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("score", upright=True), m_r("taste", upright=True)), m_delim(m_r("u, i")),
            m_r(" = ", upright=True),
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("CF", upright=True)), m_delim(m_r("u, i")),
            m_r(" − ", upright=True), m_sub(m_r("λ"), m_r("1", upright=True)),
            m_delim(m_seq(m_r("1 − ", upright=True), m_sub(m_r("τ"), m_r("u")))),
            m_delim(m_seq(m_r("1 + β", upright=True), m_sub(m_accent(m_r("H"), "^"), m_r("u")))),
            m_r(" pop", upright=True), m_delim(m_r("i")),
        )),
    ]


def build_eq6() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("tail_ratio", upright=True), m_r("u")), m_r(" = ", upright=True),
            m_frac(
                m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True))), body=m_seq(
                    m_sub(m_r("r"), m_r("ui")), m_r(" 𝕀", upright=True),
                    m_delim(m_seq(m_subsup(m_r("n"), m_r("i"), m_r("plays", upright=True)), m_r(" ≤ ", upright=True), m_sub(m_r("q"), m_r("0.80", upright=True))), "[", "]"),
                )),
                m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True))), body=m_sub(m_r("r"), m_r("ui"))),
            ),
        )),
        make_omath(m_seq(
            m_sub(m_r("repeat_intensity", upright=True), m_r("u")), m_r(" = 1 − ", upright=True),
            m_frac(
                m_delim(m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True)), "|", "|"),
                m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True))), body=m_sub(m_r("r"), m_r("ui"))),
            ),
        )),
    ]


def build_eq7() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("p", bold=True), m_r("u")), m_r(" = ", upright=True),
            m_frac(
                m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True)), m_r(", valid", upright=True)), body=m_seq(
                    m_r("ln", upright=True), m_delim(m_seq(m_r("1 + "), m_sub(m_r("r"), m_r("ui")))), m_sub(m_r("v", bold=True), m_r("i")),
                )),
                m_sub(m_delim(m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_r("I"), m_r("u"), m_r("fit", upright=True)), m_r(", valid", upright=True)), body=m_seq(
                    m_r("ln", upright=True), m_delim(m_seq(m_r("1 + "), m_sub(m_r("r"), m_r("ui")))), m_sub(m_r("v", bold=True), m_r("i")),
                )), "‖", "‖"), m_r("2", upright=True)),
            ),
        )),
        make_omath(m_seq(
            m_sub(m_r("score", upright=True), m_r("hybrid", upright=True)), m_delim(m_r("u, i")),
            m_r(" = ", upright=True), m_delim(m_r("1 − γ")),
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("CF", upright=True)), m_delim(m_r("u, i")),
            m_r(" + γ", upright=True),
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("content", upright=True)), m_delim(m_r("u, i")),
        )),
    ]


def build_eq8() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_subsup(m_r("m"), m_r("rep", upright=True), m_delim(m_r("K"))), m_r(" = ", upright=True),
            m_delim(m_r("δ K"), "⌊", "⌋"), m_r(",   ", upright=True),
            m_subsup(m_accent(m_r("m"), "~"), m_r("rep", upright=True), m_delim(m_r("K"))), m_r(" = min", upright=True),
            m_delim(m_seq(m_subsup(m_r("m"), m_r("rep", upright=True), m_delim(m_r("K"))), m_r(", ", upright=True), m_delim(m_sub(m_r("R"), m_r("u")), "|", "|"))),
        )),
        make_omath(m_seq(
            m_subsup(m_accent(m_r("m"), "~"), m_r("disc", upright=True), m_delim(m_r("K"))), m_r(" = min", upright=True),
            m_delim(m_seq(m_r("K − "), m_subsup(m_accent(m_r("m"), "~"), m_r("rep", upright=True), m_delim(m_r("K"))), m_r(", ", upright=True), m_delim(m_sub(m_r("D"), m_r("u")), "|", "|"))),
        )),
    ]


def build_eq9() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_sub(m_r("score", upright=True), m_r("engine", upright=True)), m_delim(m_r("u,i")),
            m_r(" = ", upright=True), m_delim(m_seq(m_r("1 − "), m_sub(m_r("γ"), m_r("eff", upright=True)))),
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("CF", upright=True)), m_delim(m_r("u,i")),
            m_r(" + ", upright=True), m_sub(m_r("γ"), m_r("eff", upright=True)),
            m_sub(m_accent(m_r("score", upright=True), "~"), m_r("content", upright=True)), m_delim(m_r("u,i")),
        )),
        make_omath(m_seq(
            m_r("− ", upright=True), m_sub(m_r("λ"), m_r("1", upright=True)),
            m_delim(m_seq(m_r("1 − "), m_sub(m_accent(m_r("τ"), "~"), m_r("u")))),
            m_delim(m_seq(m_r("1 + β", upright=True), m_sub(m_accent(m_r("H"), "^"), m_r("u")))),
            m_r(" pop", upright=True), m_delim(m_r("i")),
        )),
    ]


def build_eq10() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_r("Recall@", upright=True), m_r("K"), m_delim(m_r("u")), m_r(" = ", upright=True),
            m_frac(
                m_delim(m_seq(m_subsup(m_accent(m_r("L"), "^"), m_r("u"), m_delim(m_r("K"))), m_r(" ∩ ", upright=True), m_sub(m_r("G"), m_r("u"))), "|", "|"),
                m_delim(m_sub(m_r("G"), m_r("u")), "|", "|"),
            ),
        )),
        make_omath(m_seq(
            m_r("NDCG@", upright=True), m_r("K"), m_delim(m_r("u")), m_r(" = ", upright=True),
            m_frac(
                m_nary("∑", sub=m_r("j=1"), sup=m_r("m"), body=m_frac(
                    m_seq(m_r("𝕀", upright=True), m_delim(m_seq(m_sub(m_accent(m_r("i"), "^"), m_r("j")), m_r(" ∈ ", upright=True), m_sub(m_r("G"), m_r("u"))), "[", "]")),
                    m_seq(m_sub(m_r("log", upright=True), m_r("2", upright=True)), m_delim(m_r("j + 1"))),
                )),
                m_nary("∑", sub=m_r("j=1"), sup=m_seq(m_r("min", upright=True), m_delim(m_seq(m_delim(m_sub(m_r("G"), m_r("u")), "|", "|"), m_r(", K")))), body=m_frac(
                    m_r("1", upright=True),
                    m_seq(m_sub(m_r("log", upright=True), m_r("2", upright=True)), m_delim(m_r("j + 1"))),
                )),
            ),
        )),
    ]


def build_eq11() -> list[etree._Element]:
    return [
        make_omath(m_seq(
            m_r("AvgNormPop@", upright=True), m_r("K"), m_delim(m_r("u")), m_r(" = ", upright=True),
            m_frac(m_r("1", upright=True), m_r("m")),
            m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_accent(m_r("L"), "^"), m_r("u"), m_delim(m_r("K")))), body=m_seq(m_r("pop", upright=True), m_delim(m_r("i")))),
        )),
        make_omath(m_seq(
            m_r("SelfInfo@", upright=True), m_r("K"), m_delim(m_r("u")), m_r(" = ", upright=True),
            m_frac(m_r("1", upright=True), m_r("m")),
            m_nary("∑", sub=m_seq(m_r("i ∈ "), m_subsup(m_accent(m_r("L"), "^"), m_r("u"), m_delim(m_r("K")))), body=m_seq(
                m_r("−", upright=True), m_sub(m_r("log", upright=True), m_r("2", upright=True)),
                m_frac(m_seq(m_r("max", upright=True), m_delim(m_seq(m_r("1, "), m_subsup(m_r("n"), m_r("i"), m_r("users", upright=True))))), m_delim(m_sub(m_r("U"), m_r("fit", upright=True)), "|", "|")),
            )),
        )),
        make_omath(m_seq(
            m_r("Cov@", upright=True), m_r("K"), m_r(" = ", upright=True),
            m_frac(m_delim(m_nary("⋃", sub=m_r("u"), body=m_subsup(m_accent(m_r("L"), "^"), m_r("u"), m_delim(m_r("K")))), "|", "|"), m_delim(m_sub(m_r("I"), m_r("fit", upright=True)), "|", "|")),
            m_r(",  DiscProp@", upright=True), m_r("K"), m_delim(m_r("u")), m_r(" = ", upright=True),
            m_frac(m_delim(m_seq(m_subsup(m_accent(m_r("L"), "^"), m_r("u"), m_delim(m_r("K"))), m_r(" ∩ ", upright=True), m_sub(m_r("D"), m_r("u"))), "|", "|"), m_r("m")),
        )),
    ]


# ---------------------------------------------------------------------------
# 5. Verified JSON Summary Loaders (T-011 & v1.0 Ablation / Significance)
# ---------------------------------------------------------------------------
def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Missing required report JSON: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def _fmt_ms(entry: dict[str, Any], key: str, bold_mean: bool = False) -> str:
    m = float(entry["mean"][key])
    s = float(entry["std"][key])
    m_str = f"**{m:.4f}**" if bold_mean else f"{m:.4f}"
    return f"{m_str} ± {s:.4f}"


def _fmt_p(p: float) -> str:
    if p < 0.001:
        return "<0.001"
    return f"{p:.4f}"


def _build_rq1_rows() -> list[list[str]]:
    ds_order = [
        ("lfm_beyms", "`LFM-BeyMS` (5s)"),
        ("yambda", "`Yambda-50M` (5s)"),
        ("music4all_onion", "`Music4All` (5s)"),
    ]
    model_order = [
        ("random", "`Random`"),
        ("popularity", "`Popularity`"),
        ("item_knn", "`ItemKNN`"),
        ("als_binary", "`ALS-Binary`"),
        ("als_raw", "`ALS-Raw`"),
        ("als_log", "`ALS-Log`"),
    ]
    rows: list[list[str]] = []
    for ds_key, ds_label in ds_order:
        data = _load_json(T011_DIR / ds_key / "summary_mean_std.json")
        by_model = {
            r["model_name"]: r for r in data["results"] if r["rq"] == "rq1"
        }
        best_rec = max(round(float(by_model[m]["mean"]["recall@10"]), 4) for m, _ in model_order)
        best_ndcg = max(round(float(by_model[m]["mean"]["ndcg@10"]), 4) for m, _ in model_order)
        for m_key, m_label in model_order:
            r = by_model[m_key]
            rec_b = round(float(r["mean"]["recall@10"]), 4) == best_rec
            ndcg_b = round(float(r["mean"]["ndcg@10"]), 4) == best_ndcg
            rows.append([
                ds_label,
                f"{int(r['n_users']):,}",
                m_label,
                _fmt_ms(r, "recall@10", bold_mean=rec_b),
                _fmt_ms(r, "ndcg@10", bold_mean=ndcg_b),
                _fmt_ms(r, "avg_norm_pop@10"),
                _fmt_ms(r, "catalog_coverage@10"),
                _fmt_ms(r, "self_info_novelty@10"),
            ])
    return rows


def _build_rq234_rows() -> list[list[str]]:
    def _idx(ds_key: str) -> dict[tuple[str, str], dict[str, Any]]:
        data = _load_json(T011_DIR / ds_key / "summary_mean_std.json")
        return {(r["rq"], r["model_name"]): r for r in data["results"]}

    lfm = _idx("lfm_beyms")
    yam = _idx("yambda")
    m4a = _idx("music4all_onion")

    lfm_rq2 = lfm[("rq2", "taste_aware")]
    tau_lo = lfm_rq2["subgroups"]["tau_u"]["low"]
    tau_hi = lfm_rq2["subgroups"]["tau_u"]["high"]
    lfm_ch = lfm[("rq3", "content_hybrid")]
    lfm_co = lfm[("rq3", "content_only")]
    lfm_d10 = lfm[("rq4", "repeat_discovery_delta_1.0")]
    lfm_d05 = lfm[("rq4", "repeat_discovery_delta_0.5")]
    lfm_unc = lfm[("rq4", "repeat_discovery_unconstrained")]
    lfm_pf = lfm[("rq4", "personal_frequency")]

    yam_d10 = yam[("rq4", "repeat_discovery_delta_1.0")]
    yam_d05 = yam[("rq4", "repeat_discovery_delta_0.5")]
    yam_unc = yam[("rq4", "repeat_discovery_unconstrained")]
    yam_pf = yam[("rq4", "personal_frequency")]

    m4a_ch = m4a[("rq3", "content_hybrid")]
    m4a_co = m4a[("rq3", "content_only")]
    m4a_d10 = m4a[("rq4", "repeat_discovery_delta_1.0")]
    m4a_d05 = m4a[("rq4", "repeat_discovery_delta_0.5")]
    m4a_unc = m4a[("rq4", "repeat_discovery_unconstrained")]
    m4a_pf = m4a[("rq4", "personal_frequency")]

    def _s3(a: dict[str, Any], b: dict[str, Any], c: dict[str, Any], k: str) -> str:
        return f"{a['mean'][k]:.4f} / {b['mean'][k]:.4f} / {c['mean'][k]:.4f}"

    def _ndcg3(a: dict[str, Any], b: dict[str, Any], c: dict[str, Any]) -> str:
        return (
            f"{a['mean']['ndcg@10']:.4f}±.{int(round(a['std']['ndcg@10']*10000)):04d} / "
            f"{b['mean']['ndcg@10']:.4f}±.{int(round(b['std']['ndcg@10']*10000)):04d} / "
            f"{c['mean']['ndcg@10']:.4f}±.{int(round(c['std']['ndcg@10']*10000)):04d}"
        )

    return [
        [
            "RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (λ₁*=0.2, All)", f"{int(lfm_rq2['n_users']):,}",
            _fmt_ms(lfm_rq2, "recall@10"), _fmt_ms(lfm_rq2, "ndcg@10"),
            f"{_fmt_ms(lfm_rq2, 'avg_norm_pop@10')} (Pop)", f"{lfm_rq2['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (τ_u Low / High)",
            f"{int(tau_lo['n_users']):,} / {int(tau_hi['n_users']):,}",
            f"{tau_lo['mean']['recall@10']:.4f} / {tau_hi['mean']['recall@10']:.4f}",
            f"{tau_lo['mean']['ndcg@10']:.4f} / {tau_hi['mean']['ndcg@10']:.4f}",
            f"{tau_lo['mean']['avg_norm_pop@10']:.4f} / {tau_hi['mean']['avg_norm_pop@10']:.4f} (Pop)",
            f"{tau_lo['mean']['catalog_coverage@10']:.4f} / {tau_hi['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ3", "`LFM-BeyMS` (5s)", "`ContentHybrid` (γ*=0.2) / `Only` (γ=1)", f"{int(lfm_ch['n_users']):,}",
            f"{lfm_ch['mean']['recall@10']:.4f} / {lfm_co['mean']['recall@10']:.4f}",
            f"{lfm_ch['mean']['ndcg@10']:.4f}±.{int(round(lfm_ch['std']['ndcg@10']*10000)):04d} / {lfm_co['mean']['ndcg@10']:.4f} (det.)",
            f"{lfm_ch['mean']['avg_norm_pop@10']:.4f} / {lfm_co['mean']['avg_norm_pop@10']:.4f} (Pop)",
            f"{lfm_ch['mean']['catalog_coverage@10']:.4f} / {lfm_co['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ4", "`LFM-BeyMS` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", f"{int(lfm_d10['n_users']):,}",
            _s3(lfm_d10, lfm_d05, lfm_unc, "recall@10"), _ndcg3(lfm_d10, lfm_d05, lfm_unc),
            f"{_s3(lfm_d10, lfm_d05, lfm_unc, 'discovery_proportion@10')} (Disc)",
            _s3(lfm_d10, lfm_d05, lfm_unc, "catalog_coverage@10"),
        ],
        [
            "RQ4", "`LFM-BeyMS` (5s)", "`PersonalFreq` baseline", f"{int(lfm_pf['n_users']):,}",
            _fmt_ms(lfm_pf, "recall@10", bold_mean=True), _fmt_ms(lfm_pf, "ndcg@10", bold_mean=True),
            f"{_fmt_ms(lfm_pf, 'discovery_proportion@10')} (Disc)", f"{lfm_pf['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ4", "`Yambda-50M` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", f"{int(yam_d10['n_users']):,}",
            _s3(yam_d10, yam_d05, yam_unc, "recall@10"), _ndcg3(yam_d10, yam_d05, yam_unc),
            f"{_s3(yam_d10, yam_d05, yam_unc, 'discovery_proportion@10')} (Disc)",
            _s3(yam_d10, yam_d05, yam_unc, "catalog_coverage@10"),
        ],
        [
            "RQ4", "`Yambda-50M` (5s)", "`PersonalFreq` baseline", f"{int(yam_pf['n_users']):,}",
            _fmt_ms(yam_pf, "recall@10", bold_mean=True), _fmt_ms(yam_pf, "ndcg@10", bold_mean=True),
            f"{_fmt_ms(yam_pf, 'discovery_proportion@10')} (Disc)", f"{yam_pf['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ3", "`Music4All` (5s)", "`ContentHybrid` (γ*=0.1) / `Only` (γ=1)", f"{int(m4a_ch['n_users']):,}",
            f"{m4a_ch['mean']['recall@10']:.4f} / {m4a_co['mean']['recall@10']:.4f}",
            f"{m4a_ch['mean']['ndcg@10']:.4f}±.{int(round(m4a_ch['std']['ndcg@10']*10000)):04d} / {m4a_co['mean']['ndcg@10']:.4f} (det.)",
            f"{m4a_ch['mean']['avg_norm_pop@10']:.4f} / {m4a_co['mean']['avg_norm_pop@10']:.4f} (Pop)",
            f"{m4a_ch['mean']['catalog_coverage@10']:.4f} / {m4a_co['mean']['catalog_coverage@10']:.4f}",
        ],
        [
            "RQ4", "`Music4All` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", f"{int(m4a_d10['n_users']):,}",
            _s3(m4a_d10, m4a_d05, m4a_unc, "recall@10"), _ndcg3(m4a_d10, m4a_d05, m4a_unc),
            f"{_s3(m4a_d10, m4a_d05, m4a_unc, 'discovery_proportion@10')} (Disc)",
            _s3(m4a_d10, m4a_d05, m4a_unc, "catalog_coverage@10"),
        ],
        [
            "RQ4", "`Music4All` (5s)", "`PersonalFreq` baseline", f"{int(m4a_pf['n_users']):,}",
            _fmt_ms(m4a_pf, "recall@10", bold_mean=True), _fmt_ms(m4a_pf, "ndcg@10", bold_mean=True),
            f"{_fmt_ms(m4a_pf, 'discovery_proportion@10')} (Disc)", f"{m4a_pf['mean']['catalog_coverage@10']:.4f}",
        ],
    ]


def _build_ablation_rows() -> list[list[str]]:
    ds_order = [
        ("lfm_beyms", "`LFM-BeyMS`"),
        ("yambda", "`Yambda-50M`"),
        ("music4all_onion", "`Music4All`"),
    ]
    variant_order = [
        ("full_hybrid", "**`Full Hybrid`** (λ₁,β,γ)"),
        ("ablation_no_entropy", "`-Entropy` (β=0)"),
        ("ablation_no_taste", "`-Taste` (λ₁=0)"),
        ("ablation_no_content", "`-Content` (γ=0)"),
        ("ablation_taste_only", "`Taste Only` (β=0,γ=0)"),
        ("ablation_base_cf_only", "`Base CF Only`"),
    ]
    rows: list[list[str]] = []
    for ds_key, ds_label in ds_order:
        data = _load_json(V10_DIR / ds_key / "ablation_summary.json")
        disc = data["discovery_ablation_summary"]
        for v_key, v_label in variant_order:
            if v_key not in disc:
                continue
            r = disc[v_key]
            rows.append([
                ds_label,
                v_label,
                _fmt_ms(r, "ndcg@10"),
                _fmt_ms(r, "recall@10"),
                _fmt_ms(r, "avg_norm_pop@10"),
                _fmt_ms(r, "catalog_coverage@10"),
                _fmt_ms(r, "self_info_novelty@10"),
            ])
    return rows


def _build_significance_rows() -> list[list[str]]:
    ds_order = [
        ("lfm_beyms", "`LFM-BeyMS`"),
        ("yambda", "`Yambda-50M`"),
        ("music4all_onion", "`Music4All`"),
    ]
    key_pairs = [
        ("disc", "als_log", "als_raw", "ndcg@10", "ALS-Log vs Raw"),
        ("disc", "als_log", "als_binary", "ndcg@10", "ALS-Log vs Bin"),
        ("disc", "item_knn", "als_log", "ndcg@10", "ItemKNN vs Log"),
        ("disc", "full_hybrid", "ablation_base_cf_only", "ndcg@10", "Full vs BaseCF"),
        ("disc", "full_hybrid", "ablation_base_cf_only", "avg_norm_pop@10", "Full vs BaseCF"),
        ("disc", "full_hybrid", "ablation_no_entropy", "avg_norm_pop@10", "Full vs -Entropy"),
        ("warm", "repeat_delta_10", "repeat_delta_0", "ndcg@10", "δ=1.0 vs δ=0.0"),
        ("warm", "personal_frequency", "repeat_delta_10", "ndcg@10", "PersFreq vs δ=1.0"),
    ]
    metric_short = {
        "ndcg@10": "NDCG@10",
        "recall@10": "Recall@10",
        "avg_norm_pop@10": "AvgNormPop@10",
        "discovery_proportion@10": "DiscProp@10",
    }
    rows: list[list[str]] = []
    for ds_key, ds_label in ds_order:
        disc_sig = _load_json(V10_DIR / ds_key / "significance_discovery.json")["comparisons"]
        warm_sig = _load_json(V10_DIR / ds_key / "significance_full_warm.json")["comparisons"]
        lookup = {
            ("disc", c["model_a"], c["model_b"], c["metric"]): c for c in disc_sig
        }
        lookup.update({
            ("warm", c["model_a"], c["model_b"], c["metric"]): c for c in warm_sig
        })
        for regime, ma, mb, metric, pair_lbl in key_pairs:
            c = lookup.get((regime, ma, mb, metric))
            if c is None:
                continue
            diff = float(c["mean_diff"])
            lo = float(c["ci_low"])
            hi = float(c["ci_high"])
            ph = float(c["p_holm_family"])
            r_val = float(c["rank_biserial_r"])
            r_mag = str(c["rank_biserial_magnitude"])[:4]
            dz = float(c["cohen_dz"]) if c.get("cohen_dz") is not None else 0.0
            sig_mark = "**✓**" if c["significant_family"] else "n.s."
            rows.append([
                ds_label,
                pair_lbl,
                metric_short.get(metric, metric),
                f"{diff:+.4f}",
                f"[{lo:+.4f}, {hi:+.4f}]",
                f"{_fmt_p(ph)} ({sig_mark})",
                f"{r_val:+.3f} ({r_mag}) / {dz:+.2f}",
            ])
    return rows


# ---------------------------------------------------------------------------
# 6. Main Document Assembly
# ---------------------------------------------------------------------------
def build_docx(output_path: Path | None = None, regenerate_fig1: bool = False) -> Path:
    target_path = Path(output_path) if output_path is not None else DOCX_PATH
    fig1_png = FIGURES_DIR / "fig_architecture_pipeline.png"
    if regenerate_fig1 or not fig1_png.exists():
        fig1_png, _ = render_fig1_pipeline()
    fig3_png = FIGURES_DIR / "fig_rq2_subgroups.png"
    fig4_png = FIGURES_DIR / "fig_rq4_pareto.png"
    for fp in (fig1_png, fig3_png, fig4_png):
        if not fp.exists():
            raise FileNotFoundError(f"Missing required figure: {fp}")

    rq1_rows = _build_rq1_rows()
    rq234_rows = _build_rq234_rows()
    ablation_rows = _build_ablation_rows()
    significance_rows = _build_significance_rows()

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

    # Single IEEE author block: comma-separated names on one line, shared affiliation line below
    p_auth = doc.add_paragraph()
    p_auth.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_auth.paragraph_format.space_before = Pt(0)
    p_auth.paragraph_format.space_after = Pt(2)
    r_auth = p_auth.add_run("Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman")
    r_auth.font.name = "Times New Roman"
    r_auth.font.size = Pt(11)

    p_aff = doc.add_paragraph()
    p_aff.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p_aff.paragraph_format.space_before = Pt(0)
    p_aff.paragraph_format.space_after = Pt(6)
    # PENDING-TEAM-CONFIRM: repoda universite/sehir bilgisi yok; mevcut kurum/ders bilgisi korundu, yeni bilgi eklenmedi
    r_aff = p_aff.add_run("Department of Computer Engineering, I2RS 2627F — Group A")
    r_aff.font.name = "Times New Roman"
    r_aff.font.size = Pt(9.5)
    r_aff.italic = True

    # --- Switch to 2-column IEEE body ---
    switch_columns(doc, 2)

    # Abstract & Index Terms
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.06
    add_rich_runs(
        p_abs,
        "<i>**Abstract**</i>—**Implicit music logs record play counts rather than explicit ratings, leaving open how listening "
        "frequency, user taste, audio content, and repeat consumption should be combined. We present a comparative empirical study "
        "across `Music4All-Onion`, `LFM-BeyMS`, and `Yambda-50M` under one leakage-free protocol enforcing train-only 5-core "
        "filtering, per-user temporal splits, full-catalog batched ranking, a fixed 12-trial validation budget, and 5 test seeds "
        "(`[42, 123, 2026, 7, 999]`) on all three corpora. We evaluate (i) implicit ALS frequency weighting (`binary`, `raw`, "
        "`log`), (ii) artist-based taste-aware reranking on `LFM-BeyMS`, (iii) block-normalized acoustic and genre content "
        "hybridization, and (iv) non-sequential repeat-versus-discovery quota control, complemented by a three-dataset "
        "leave-one-out hybrid ablation (using universal interaction-only taste and entropy modulation) and user-level paired "
        "statistical significance testing (Wilcoxon signed-rank, 2,000-resample 95% bootstrap CIs, Holm–Bonferroni correction). "
        "Logarithmic ALS achieves higher mean `NDCG@10` than raw-count ALS on all three datasets (0.0807 vs. 0.0785; 0.1419 vs. "
        "0.1372; 0.0933 vs. 0.0920; significant on `Yambda-50M`, p_holm < 0.001), is statistically indistinguishable from binary "
        "ALS on `LFM-BeyMS` (0.0806) and `Yambda-50M` (0.1416), and ties `ItemKNN` on `Music4All-Onion` (0.0933); `ItemKNN` leads "
        "`Recall@10` on every dataset and `NDCG@10` on `LFM-BeyMS` (0.0880, p_holm = 0.0026). On `LFM-BeyMS`, artist-based taste "
        "reranking (λ₁*=0.2) lowers popularity bias (0.7452 to 0.7273) without losing `NDCG@10` (0.0810 vs. 0.0806), content "
        "hybrids match base CF, and raising the repeat quota δ from 0.5 to 1.0 lifts `NDCG@10` from 0.2308 to 0.3170 while "
        "discovery proportion drops from 0.5002 to 0.0008. In ablation, hybrid components preserve accuracy while consistently "
        "reducing `AvgNormPop@10` across all three corpora (Δ ∈ [-0.0149, -0.0025], p_holm < 0.001, large directional "
        "rank-biserial |r| ∈ [0.671, 0.999]). All evaluations are offline.**",
        base_size=9.0, mono_size=8.0,
    )

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_after = Pt(6)
    add_rich_runs(
        p_kw,
        "<i>**Index Terms**</i>—**beyond-accuracy evaluation, collaborative filtering, content-based filtering, implicit "
        "feedback, mainstreaminess, music recommendation, popularity bias, repeat consumption.**",
        base_size=9.0,
    )

    # ==================== SECTION I ====================
    add_section_heading(doc, "I. Introduction")
    add_body_p(
        doc,
        "Music streaming services log millions of implicit plays daily, yet collaborative filtering (CF) often collapses repeats "
        "into binary presence or treats raw counts as ratings, while equating unplayed tracks with dislike (Section V-D). Unlike "
        "movie platforms with explicit ratings, Last.fm and Yandex Music rely almost exclusively on implicit logs, which prior "
        "work reports disproportionately hurts beyond-mainstream listeners [5] and overlooks deliberate re-consumption.",
    )
    add_body_p(
        doc,
        "Prior studies examine these factors separately on single corpora (Section II). We study frequency weighting, taste-aware "
        "ranking, content-enhanced CF, and repeat-versus-discovery control under one shared, leakage-free protocol across three "
        "datasets as a comparative empirical study.",
    )

    add_subsection_heading(doc, "Research Questions")
    add_bullet_p(doc, "**RQ1 (Frequency Weighting):** How does frequency weighting (`binary`, `raw`, `log`) affect Top-K recommendation quality across datasets?")
    add_bullet_p(doc, "**RQ2 (Taste-Aware Ranking):** On `LFM-BeyMS`, how does artist-based taste-aware reranking affect accuracy and popularity alignment across mainstreaminess (τ_u) and diversity (H_u) tertiles, and how does universal interaction-only taste generalize across all three corpora?")
    add_bullet_p(doc, "**RQ3 (Content Features):** What additional benefit do musical content features provide over CF on warm catalogs, and how consistent are the findings across the two datasets with content features (`LFM-BeyMS`, `Music4All-Onion`)?")
    add_bullet_p(doc, "**RQ4 (Repeat vs. Discovery):** How does retaining frequently replayed tracks via a repeat quota δ, rather than recommending exclusively novel items, affect offline Top-K accuracy and novelty?")

    add_subsection_heading(doc, "Contributions")
    add_bullet_p(
        doc,
        "**Leakage-Free 5-Seed Multi-Dataset Protocol (RQ1–RQ4):** A frozen protocol enforcing train-only `k=5` filtering, "
        "full-catalog batched ranking, equal 12-trial validation tuning, 5-seed `test_final` evaluation across all three "
        "corpora, and uniform accuracy plus beyond-accuracy metrics.",
    )
    add_bullet_p(
        doc,
        "**Artist-Based and Universal Taste Modeling (RQ2 & Ablation):** Fit-only Kendall-τ_b mainstreaminess and Shannon-entropy "
        "subgroup evaluation on `LFM-BeyMS`, plus cross-dataset leave-one-out ablation of interaction-only universal taste "
        "(`mean_pop_pct_u`) and entropy modulation (β=0.5).",
    )
    add_bullet_p(
        doc,
        "**Warm-Catalog Content Hybridization (RQ3 & Ablation):** Block-normalized dense acoustic and sparse TF-IDF hybridization "
        "with fit-only scaling and missing-feature fallback, quantified via leave-one-out ablation.",
    )
    add_bullet_p(
        doc,
        "**Repeat-vs-Discovery Control & Paired Significance (RQ4 & Section IV-E):** Non-sequential per-K δ-quota trade-off "
        "curves across all corpora, paired with user-level Wilcoxon signed-rank tests, 2,000-resample 95% bootstrap CIs, "
        "Holm–Bonferroni family-wise correction, and effect sizes (r, Cohen's d_z).",
    )
    add_body_p(
        doc,
        "The remainder of this paper is organized as follows: Section II reviews related work; Section III details the datasets, "
        "verified feature inventory, and methodology; Section IV presents the experimental setup, 5-seed RQ1–RQ4 results, "
        "leave-one-out ablation (Section IV-D), and paired statistical significance (Section IV-E); Section V discusses findings "
        "and limitations; and Section VI concludes with future work.",
    )

    # ==================== SECTION II ====================
    add_section_heading(doc, "II. Related Work")
    add_subsection_heading(doc, "A. Listening Behavior and Implicit Feedback (RQ1)")
    add_body_p(
        doc,
        "Hu et al. [1] resolve implicit-feedback ambiguity in Alternating Least Squares (ALS) matrix factorization by separating "
        "binary preference p_ui from frequency-derived confidence c_ui = 1 + α f(r_ui). Sánchez-Moreno et al. [2] introduce "
        "music-specific playing coefficients for artists and users directly from listening frequency. More recently, "
        "[`Yambda-5B`](https://arxiv.org/abs/2505.22238) [3] augments play logs with listening completion and explicit reactions; "
        "we use only its `flat/50m` `listens` split for RQ1/RQ4 and universal-taste ablation, leaving richer behavioral signals to future work.",
    )

    add_subsection_heading(doc, "B. Taste Diversity and Mainstreaminess (RQ2)")
    add_body_p(
        doc,
        "Schedl and Hauger [4] propose user-level diversity, mainstreaminess, and novelty descriptors evaluated over ~200M Last.fm "
        "events, demonstrating gains when integrated into hybrid recommenders. Kowald et al. [5] construct "
        "[`LFM-BeyMS`](https://doi.org/10.5281/zenodo.3784764) from `LFM-1b` [6] using rank correlation between user and global "
        "artist distributions, showing that standard CF algorithms perform significantly worse for beyond-mainstream users and that "
        "acoustic 'openness' differs from within-cluster diversity. Following [5], we compute artist-based Kendall's τ_b and "
        "Shannon entropy H_u strictly from training histories to prevent leakage, and further evaluate universal interaction-only "
        "taste descriptors and entropy modulation (β=0.5) across all three datasets.",
    )

    add_subsection_heading(doc, "C. Content-Based and Hybrid Recommendation (RQ3)")
    add_body_p(
        doc,
        "Deldjoo, Schedl, and Knees [7] survey 55 content-driven music recommendation studies and organize music descriptors into a "
        "five-layer 'onion model' (signal, embedded metadata, expert-generated, user-generated, derivative), highlighting the shift "
        "toward CF+content hybrids. [`Music4All-Onion`](https://doi.org/10.5281/zenodo.15394646) [8] operationalizes this taxonomy "
        "across 109,269 tracks and 253.0M listening events. Tamm et al. [9] recently evaluated artist-catalog cold-start "
        "recommendation on `Yambda-50M` and `Music4All-Onion`; unlike their cold-item setting, our RQ3 evaluates warm-item content "
        "hybridization on tracks with sufficient training history (>= 5 events), while confirming that our dataset choices align "
        "with current literature.",
    )

    add_subsection_heading(doc, "D. Repeat Consumption in Music Listening (RQ4)")
    add_body_p(
        doc,
        "Tran et al. [10] show that standard sequential recommenders under-model repetitive listening and propose PISA, a Transformer "
        "model grounded in ACT-R cognitive memory evaluated on Last.fm and Deezer sessions. Our RQ4 adopts a simplified, non-sequential "
        "alternative using aggregated training play counts and an explicit repeat-quota parameter δ, while preserving chronological "
        "train/test separation.",
    )

    add_subsection_heading(doc, "E. Comparative Positioning")
    add_body_p(
        doc,
        "Table I positions our study against prior work under one frozen 5-seed protocol across two Last.fm periods "
        "(`Music4All-Onion`, `LFM-BeyMS`) plus `Yambda-50M`, combining RQ1–RQ4 evaluation with leave-one-out ablation and paired "
        "significance testing.",
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE I",
        "Comparison of Related Music Recommendation Studies and This Study",
        ["Study", "Dataset(s)", "Freq.", "Taste/Pop.", "Content", "Repeat", "Difference in Our Study"],
        [
            ["Hu et al. [1]", "TV implicit logs", "✓", "—", "—", "—", "Compares `binary`/`raw`/`log` ALS in music (RQ1)"],
            ["Sánchez-Moreno [2]", "Last.fm", "✓", "—", "—", "—", "Full-catalog Top-K + beyond-accuracy + paired sig. (RQ1)"],
            ["Schedl & Hauger [4]", "Last.fm (~200M)", "—", "✓", "—", "—", "Fit-only τ_b, H_u tertiles + universal taste & β=0.5 ablation"],
            ["Kowald et al. [5]", "LFM-BeyMS", "—", "✓", "Acoustic", "—", "Top-K ranking, fit-only tertiles, RQ2–RQ4 + ablation"],
            ["Moscati et al. [8]", "Music4All-Onion", "—", "—", "Multi-layer", "—", "LFM-BeyMS acoustic replication + warm-item CF ablation"],
            ["Tamm et al. [9]", "Yambda-50M, M4A", "—", "—", "Artist cold", "—", "Warm-item hybrids + repeat/taste + paired sig. (RQ1–RQ4)"],
            ["Tran et al. [10]", "Last.fm, Deezer", "—", "—", "—", "Session", "Non-sequential δ-quota accuracy–novelty trade-off (RQ4)"],
            ["**Proposed**", "**M4A, LFM, Yambda**", "**✓**", "**✓**", "**✓**", "**✓**", "**5-seed protocol across all 3 corpora; RQ1–RQ4, leave-one-out hybrid ablation (IV-D), and paired significance (IV-E)**"],
        ],
        col_widths_in=[1.10, 1.10, 0.40, 0.62, 0.65, 0.50, 2.88],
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
    add_bullet_p(doc, "**Discovery Regime (RQ1–RQ3, Ablation):** Candidate pool C_u^disc = I_fit \\ I_u^fit and relevant ground truth G_u^disc = I_u^eval \\ I_u^fit.")
    add_bullet_p(doc, "**Full-Warm Regime (RQ4):** Candidate pool C_u^full = I_fit (partitioned into repeat pool R_u = I_u^fit and discovery pool D_u = I_fit \\ I_u^fit) and ground truth G_u^full = I_u^eval.")

    add_subsection_heading(doc, "B. Datasets, Split Protocol, and Unified Feature Inventory")
    add_body_p(doc, "We evaluate three public datasets with pseudonymous IDs:", indent=False)
    add_bullet_p(
        doc,
        "**[`Music4All-Onion`](https://doi.org/10.5281/zenodo.15394646)** [8] (Zenodo v2 DOI "
        "[`10.5281/zenodo.15394646`](https://doi.org/10.5281/zenodo.15394646), CC BY 4.0): evaluated on RQ1, RQ3, RQ4, and hybrid "
        "ablation (5 seeds); artist-based RQ2 subgrouping did not run because `id_information.tsv.bz2` was not linked to final "
        "runs, whereas universal interaction-only taste is evaluated in Section IV-D. Contains 109,269 tracks (56,512 interacted), "
        "119,140 users, 252,984,396 events (2005–2020); `src/verify_splits.py` confirms the single `1970-01-01` record "
        "(`timestamp=3636`) lies strictly in `train`/`trainval` (0 cold items/inversions).",
    )
    add_bullet_p(
        doc,
        "**[`LFM-BeyMS`](https://doi.org/10.5281/zenodo.3784764)** [5], [6] (Zenodo concept DOI "
        "[`10.5281/zenodo.3784764`](https://doi.org/10.5281/zenodo.3784764) / version "
        "[`3784765`](https://doi.org/10.5281/zenodo.3784765), CC BY 4.0): evaluated on RQ1–RQ4 and hybrid ablation (5 seeds); "
        "4,148 users (2,074 mainstream, 2,074 beyond-mainstream), 1,084,922 tracks, 16,687,363 events (2005–2014 UTC). "
        "Pre-assigned `beyms.csv`/`ms.csv` labels are excluded from training/ranking.",
    )
    add_bullet_p(
        doc,
        "**[`Yambda-50M`](https://huggingface.co/datasets/yandex/yambda)** [3] (Hugging Face "
        "[`yandex/yambda`](https://huggingface.co/datasets/yandex/yambda), `flat/50m/listens.parquet`, Apache-2.0): evaluated on "
        "RQ1, RQ4, and content-free universal-taste ablation (5 seeds); 9,238 users, 877,168 tracks, 46,467,212 rows with relative "
        "timestamps in seconds (5-s granularity), ~300.9 days.",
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
        "recomputed, and `test_final` is cleaned accordingly (Table II, verified via `docs/reports/verify_*.json`). All indices, "
        "Arrow dictionary decodings (`music4all_onion` fit rows only), artist maps, popularity vectors, scalers, and tertiles are "
        "recomputed from scratch per fit stage. Disclosed limitations include per-user (non-global) time cutoffs and LFM-BeyMS "
        "warm-start pruning (15.3% `val`, 18.9% `test`, 16.5% `test_final` rows removed). Table III unifies the verified feature "
        "inventory across all three datasets.",
    )

    add_ieee_table(
        doc,
        "TABLE II",
        "Verified Dataset Statistics After Train-Only `k=5` Filtering (`trainval` / `test_final`)",
        ["Dataset", "Users", "Items", "`trainval` Rows", "`test_final` Rows", "Sparsity"],
        [
            ["`Music4All-Onion`", "116,322", "56,387", "202,427,348", "50,537,415", "99.36%"],
            ["`LFM-BeyMS`", "4,148", "393,374", "12,316,779", "2,786,237", "99.77%"],
            ["`Yambda-50M`", "9,232", "311,822", "36,385,671", "8,847,758", "99.63%"],
        ],
        col_widths_in=[0.85, 0.48, 0.48, 0.65, 0.62, 0.42],
        font_size=6.8,
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE III",
        "Unified Three-Dataset Feature Inventory, Verified `trainval` Coverage, and Target RQ Roles",
        ["Dataset", "File / Feature Group", "Data Type / Dim.", "Usable Cov.", "Verified Missingness (`trainval`)", "Target Role (RQ / Ablation)"],
        [
            ["`Music4All-Onion`", "`user_id`, `item_id`, `timestamp`", "`int64`, dict-`str`, `int64`", "100.00%", "0 nulls (202.4M rows; 1 epoch-0 row in fit only)", "Core splits (RQ1, RQ3, RQ4, IV-D)"],
            ["`Music4All-Onion`", "`id_information.tsv.bz2` (`artist_id`)", "`string`", "Not linked", "Artist file not linked; universal taste used in IV-D", "Fit-only artist RQ2 (not run)"],
            ["`Music4All-Onion`", "`id_musicnn` / `id_mfcc_stats`", "Dense `float` (50d / 104d)", "99.998% / 100%", "1 / 0 missing catalog items (0 NaN rows)", "Dense content blocks (RQ3, IV-D)"],
            ["`Music4All-Onion`", "`id_genres_tf-idf`", "Sparse TF-IDF (685d)", "99.975%", "0 missing items; 14 zero-norm unusable rows", "Sparse content (RQ3, IV-D)"],
            ["`Music4All-Onion`", "`id_tags_tf-idf` (excluded RQ3)", "Sparse TF-IDF (178,108d)", "80.78%", "10,839 missing items (19.22%)", "Excluded RQ3 (high missingness)"],
            ["`LFM-BeyMS`", "`user_id`, `item_id`, `timestamp`", "`int64`, `int64`, `int64`", "100.00%", "0 nulls (12.3M rows; 0 cold items/users)", "Core splits (RQ1–RQ4, IV-D)"],
            ["`LFM-BeyMS`", "`events.csv` (`track_id`→`artist_id`)", "`int64`", "100.00%", "0 missing items (393,374/393,374)", "Fit-only τ_u, H_u (RQ2)"],
            ["`LFM-BeyMS`", "`acoustic_features_lfm_id.tsv` (11)", "Dense `float` (11d)", "99.995%", "181 partial-NaN, 18 unusable (3,595/3,471,884 [0.10%] full-file)", "Dense content (RQ3, IV-D)"],
            ["`LFM-BeyMS`", "`beyms.csv` / `ms.csv`", "Categorical (user)", "100.00%", "2,074 beyms / 2,074 ms (0 missing users)", "Descriptive only (no train/rank)"],
            ["`Yambda-50M`", "`listens.parquet` (`uid`, `item_id`, `ts`)", "`int64`, `int64`, rel. s (5-s gran.)", "100.00%", "0 nulls (36.4M rows; 311,822 items; ~300.9d)", "RQ1, RQ4, Univ. Taste Ablation (IV-D)"],
        ],
        col_widths_in=[0.95, 1.55, 1.10, 0.72, 1.63, 1.30],
        footnote="Verified verbatim from `docs/reports/dataset_feature_inventory.json` and `docs/reports/verify_*.json` (all 3 splits `passed=true`, 0 errors).",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "C. Exploratory Analysis Highlights")
    add_body_p(
        doc,
        "All three corpora exhibit strong long-tail skew: the top 1% (10%) of items capture 32.5% (74.4%) of training events in "
        "`Yambda-50M`, 14.1% (52.0%) in `Music4All-Onion`, and 16.2% (51.2%) in `LFM-BeyMS`. Pair-level play counts in "
        "`Music4All-Onion` reach 60,863 (median 2, mean 5.06) across non-stationary yearly volume (2005–2020), motivating both "
        "frequency compression (RQ1) and temporal splitting.",
    )

    add_subsection_heading(doc, "D. System Architecture and Numbered Formulations")
    add_body_p(
        doc,
        "Fig. 1 illustrates the end-to-end architecture with explicit `(RQ1)`–`(RQ4)` and ablation/significance mapping. Every "
        "numbered equation below is implemented as a native equation matching `src/` 1-to-1 (verified in "
        "`report/EQUATION_AND_CITATION_AUDIT.md`).",
    )

    switch_columns(doc, 1)
    add_ieee_figure(
        doc,
        fig1_png,
        width_in=7.20,
        caption="**Fig. 1.** End-to-end preprocessing, modeling, leave-one-out hybrid ablation (`src/ablation.py`), and paired "
                "significance (`src/significance.py`) pipeline explicitly linked to `(RQ1)`–`(RQ4)`. Unit-tested software "
                "extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are excluded from the offline benchmark.",
    )
    switch_columns(doc, 2)

    add_body_p(
        doc,
        "**(i) Implicit ALS Frequency Weighting (RQ1):** Using `src/models/als.py`, observed fit play counts r_ui > 0 are stored in "
        "a sparse `float32` CSR confidence matrix while unobserved pairs remain implicit (p_ui = 0, c_ui = 1) in Eq. (1):",
        indent=False,
    )
    add_omml_equation(doc, build_eq1(), 1)
    add_body_p(
        doc,
        "User factors x_u and item factors y_i are fitted via `implicit.cpu.als.AlternatingLeastSquares` (with solver `alpha=1.0` "
        "so Eq. (1) is preserved exactly without double-scaling), yielding CF scores in Eq. (2):",
        indent=False,
    )
    add_omml_equation(doc, build_eq2(), 2)

    add_body_p(
        doc,
        "**(ii) Artist-Based and Universal Taste-Aware Ranking (RQ2):** From active fit events only, we compute Kendall's τ_b "
        "mainstreaminess (τ_u ∈ [-1, 1], fallback 0.0 if variance is zero) over the fit artist universe A_fit and Shannon entropy "
        "diversity in Eq. (3) (`src/models/taste.py`):",
        indent=False,
    )
    add_omml_equation(doc, build_eq3(), 3)
    add_body_p(
        doc,
        "Base CF scores and fit-only log unique-listener popularity are min-max normalized via Eq. (4) (zero-denominator guard < 1e-12 → 0.0):",
        indent=False,
    )
    add_omml_equation(doc, build_eq4(), 4)
    add_body_p(
        doc,
        "The core RQ2 reranker (β=0, `TasteAwareReranker`) and entropy-modulated extension (β>0, `EntropyModulatedTasteReranker`, "
        "Ĥ_u = H_u / max_v H_v) share Eq. (5):",
        indent=False,
    )
    add_omml_equation(doc, build_eq5(), 5)
    add_body_p(
        doc,
        "In RQ2 (Section IV-C), artist-based τ_u with β=0 is evaluated on `LFM-BeyMS` (λ₁*=0.2) with H_u stratifying fit-only "
        "tertiles. For uniform cross-dataset ablation across all three corpora (Section IV-D), `src/models/taste_extensions.py` "
        "computes interaction-only universal taste descriptors from fit play counts—item-popularity percentile "
        "`mean_pop_pct_u` ∈ [0, 1] (replacing τ_u), normalized item-level Shannon entropy Ĥ_u (β=0.5), and diagnostic tail/repeat "
        "ratios in Eq. (6) (where n_i^plays is item i's total fit play count):",
        indent=False,
    )
    add_omml_equation(doc, build_eq6(), 6)

    add_body_p(
        doc,
        "**(iii) Content-Enhanced CF (RQ3):** Dense blocks (`LFM-BeyMS`: 11 acoustic features; `Music4All-Onion`: `id_musicnn` 50d, "
        "`id_mfcc_stats` 104d) use fit-only `StandardScaler` (valid iff missing ratio < 0.5, imputed by fit mean) and block L2 "
        "normalization; sparse TF-IDF (`id_genres_tf-idf` 685d) uses row/block L2 normalization without centering (`src/models/content.py`). "
        "Concatenated unit vectors v_i form log-weighted user profiles p_u and hybrid scores in Eq. (7):",
        indent=False,
    )
    add_omml_equation(doc, build_eq7(), 7)
    add_body_p(
        doc,
        "Missing content falls back to normalized CF score for 0 < γ < 1; pure content (γ = 1.0) applies a two-tier key over eligible "
        "candidates (valid content first, missing sentinel −∞). In the Section IV-D ablation (`UnifiedDiscoveryHybrid`, "
        "`src/ablation.py`), the taste-and-entropy penalty from Eq. (5) is subtracted directly from the hybrid score so setting "
        "any coefficient (λ₁, β, γ) to zero cleanly removes that component.",
        indent=False,
    )

    add_body_p(
        doc,
        "**(iv) Repeat-vs-Discovery (RQ4):** In `src/models/repeat_discovery.py`, lists for K=10 and K=20 are built independently "
        "(never sliced from Top-20) via repeat quota δ ∈ [0, 1] in Eq. (8):",
        indent=False,
    )
    add_omml_equation(doc, build_eq8(), 8)
    add_body_p(
        doc,
        "backfilling any shortfall from the complementary pool and sorting the selected K items by descending score_CF "
        "(ties broken by ascending canonical `item_id`).",
        indent=False,
    )

    add_body_p(
        doc,
        "**(v) Auxiliary Software Extensions (Not Evaluated Offline):** Two additional modules—`MusicKnowledgeBase` "
        "(`src/knowledge_base.py`, deterministic constraint relaxation over external item metadata) and "
        "`MultiDatasetHybridEngine` (`src/models/multi_engine.py`, calibrated weighted hybrid without cross-dataset user-ID "
        "merging)—are implemented and unit-tested in `src/`, but are excluded from the offline benchmark reported in Section IV "
        "because dataset-wide KB metadata loaders are outside the current scope.",
        indent=False,
    )

    add_subsection_heading(doc, "E. Baselines and Offline Evaluation Metrics")
    add_body_p(
        doc,
        "We compare against five baselines (`src/models/baselines.py`): `Random`, `Popularity` (global fit play count), `ItemKNN` "
        "(sparse batched cosine/BM25), `ALS-Binary` (shared with RQ1), and `Personal Frequency` (RQ4 only). For active users "
        "U_eval = {u ∈ U_fit : |G_u| > 0} (m = min(K, |C_u|)), `src/metrics.py` computes macro-averaged accuracy in Eq. (9):",
        indent=False,
    )
    add_omml_equation(doc, build_eq10(), 9)
    add_body_p(doc, "and three uniform beyond-accuracy metrics plus RQ4 discovery proportion in Eq. (10):", indent=False)
    add_omml_equation(doc, build_eq11(), 10)

    # ==================== SECTION IV ====================
    add_section_heading(doc, "IV. Experimental Setup and Results")
    add_subsection_heading(doc, "A. Frozen Experimental Setup")
    add_body_p(
        doc,
        "All experiments follow the frozen configuration `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, SHA-256 "
        "`16ededef...6ad2b65`) via `src/run_experiment.py` and `src/ablation.py`:",
        indent=False,
    )
    add_bullet_p(
        doc,
        "**Equal Tuning Budget (`train` → `val`):** Parametric models (`ALS`: `factors`∈{64,128}, `reg`∈{0.01,0.1}, α∈{1,10,40}, "
        "15 iters; `ItemKNN`: k∈{20,50,100}, `binary`/`log1p`, `cosine`/`bm25`) use an identical 12-trial grid (`seed=42`, "
        "selecting by `val` `NDCG@10`); rerankers sweep 1D grids (λ₁: 7 values, γ: 8 values, δ: 7 values + unconstrained). The "
        "RQ2–RQ4 base model is `base_cf = best_val_rq1_als`, selecting `ALS-Binary` on `LFM-BeyMS`/`Yambda-50M` and `ALS-Log` on "
        "`Music4All-Onion` (`val_selected_params.json`); `forbid_test_tuning: true` prohibits test tuning.",
    )
    add_bullet_p(
        doc,
        "**5-Seed Final Evaluation (`trainval` → `test_final`):** All three corpora—`LFM-BeyMS`, `Yambda-50M`, and "
        "`Music4All-Onion`—are evaluated across all 5 seeds `[42, 123, 2026, 7, 999]`. `LFM-BeyMS` and `Yambda-50M` ran on "
        "Python 3.10.11, `implicit` 0.7.3, NumPy 2.2.6, SciPy 1.15.3, pandas 2.3.3, and scikit-learn 1.7.2 (AMD Ryzen 7 5800H "
        "CPU, 16 GB RAM, Windows 11, CPU-only). To complete all 5 seeds in one consistent run, `Music4All-Onion` ran on a "
        "separate Windows 11 CPU machine (16-core Intel CPU, Python 3.14.0, `implicit` 0.7.3, NumPy 2.5.5, SciPy 1.18.1, "
        "pandas 3.1.2, scikit-learn 1.10.0), replacing the earlier 3-seed preliminary run. Because of minor environment/tie-ordering "
        "differences, active discovery users shifted by +4 (112,354 → 112,358 out of 116,322 fit users; `fit_unique_pairs` = "
        "41,706,712), altering mean metrics by at most 0.0003 (e.g., `ALS-Log` `NDCG@10` 0.0932 → 0.0933, `ItemKNN` 0.0930 → "
        "0.0933) while preserving identical validation-selected hyperparameters.",
    )
    add_bullet_p(
        doc,
        "**Reproducibility:** Batched full-catalog ranking (`eval_batch_size=256`, 512 MiB cap) writes 21-field `runs/<run_id>/` "
        "manifests (summaries in `docs/reports/t011_summaries/` and `docs/reports/v10_summaries/`); 86 core automated unit/E2E "
        "tests pass in `tests/`.",
    )

    add_subsection_heading(doc, "B. RQ1 Frequency Weighting and Baseline Results")
    add_body_p(
        doc,
        "Table IV reports verified 5-seed `test_final` results for RQ1 at K=10 (K=20 archived in `docs/reports/t011_summaries/`). "
        "Across all three datasets, `ALS-Log` achieves higher mean `NDCG@10` than `ALS-Raw` (0.0807 vs. 0.0785 on `LFM-BeyMS`; "
        "0.1419 vs. 0.1372 on `Yambda-50M`; 0.0933 vs. 0.0920 on `Music4All-Onion`), while remaining within one standard deviation "
        "of `ALS-Binary` on `LFM-BeyMS` (0.0806) and close on `Yambda-50M` (0.1416). `ItemKNN` achieves the highest `Recall@10` "
        "on every corpus (0.0113, 0.0141, 0.0405), the highest `NDCG@10` on `LFM-BeyMS` (0.0880), and ties `ALS-Log` at 0.0933 on "
        "`Music4All-Onion` (0.093259 vs. 0.093252). At K=20, `ALS-Log` remains above `ALS-Raw` in `NDCG@20` on `LFM-BeyMS`, "
        "`Yambda-50M`, and `Music4All-Onion` (0.0749/0.0732, 0.1323/0.1280, 0.0909/0.0906), while `ItemKNN` ranks highest on "
        "`LFM-BeyMS` (0.0832) and `Music4All-Onion` (0.0927).",
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE IV",
        "RQ1 Five-Seed Results on `test_final` (Full-Catalog Ranking, K=10, `mean ± std`; Seeds `[42, 123, 2026, 7, 999]`)",
        ["Dataset", "`N_users`", "Model", "Recall@10", "NDCG@10", "AvgNormPop@10", "Cov@10", "SelfInfo@10"],
        rq1_rows,
        col_widths_in=[0.98, 0.55, 0.82, 0.98, 0.98, 0.98, 0.98, 0.98],
        footnote="Note: On `Music4All-Onion` (5 seeds), `ItemKNN` (`NDCG@10` = 0.093259) and `ALS-Log` (0.093252) tie at four decimals (both bolded).",
        font_size=6.8,
        keep_together=True,
        merge_cols=(0, 1),
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
            WD_ALIGN_PARAGRAPH.CENTER,
        ],
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "C. RQ2–RQ4 Taste, Content, and Repeat-vs-Discovery Results")
    add_body_p(
        doc,
        "Table V and Figs. 2–3 summarize verified 5-seed results for RQ2 (artist-based on `LFM-BeyMS`), RQ3 (`LFM-BeyMS`, "
        "`Music4All-Onion`), and RQ4 (all three corpora). On `LFM-BeyMS`, `Taste-Aware` reranking (λ₁*=0.2) lowers "
        "`AvgNormPop@10` from 0.7452 to 0.7273 while keeping `NDCG@10` at 0.0810 (±0.0006 vs. 0.0806 for `ALS-Binary`). In RQ3, "
        "content hybrids match base CF (`NDCG@10` 0.0803 vs. 0.0806 on `LFM-BeyMS`; 0.0933 vs. 0.0933 on `Music4All-Onion`), "
        "whereas pure content (γ=1.0) scores 0.0025 and 0.0148. In RQ4, `NDCG@10` rises monotonically with δ on every corpus, "
        "while `PersonalFreq` achieves the highest pure-repeat `NDCG@10` (0.6084, 0.6267, 0.4723) at near-zero discovery "
        "(`DiscProp@10` <= 0.0179).",
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE V",
        "RQ2 (Taste-Aware), RQ3 (Content CF), and RQ4 (Repeat vs. Discovery) Five-Seed Results on `test_final` (K=10)",
        ["RQ", "Dataset", "Variant / Subgroup", "`N_users`", "Recall@10", "NDCG@10", "AvgNormPop / DiscProp", "Cov@10"],
        rq234_rows,
        col_widths_in=[0.35, 0.88, 1.48, 0.62, 0.94, 1.22, 1.06, 0.70],
        footnote="Note: All three datasets use 5 seeds `[42, 123, 2026, 7, 999]`. Recall@10 std <= 0.0001 across all RQ3/RQ4 rows; (det.) = deterministic (std=0.0000).",
        font_size=7.0,
    )
    switch_columns(doc, 2)

    add_ieee_figure(
        doc,
        fig3_png,
        width_in=3.45,
        caption="**Fig. 2.** (RQ2) Five-seed `NDCG@10` across fit-only mainstreaminess (τ_u) and diversity (H_u) tertiles on "
                "`LFM-BeyMS` (`Popularity` vs. `Taste-Aware`, λ₁*=0.2). Subgroup comparison is against `Popularity`; "
                "`ALS-Binary` subgroup results are not reported.",
    )
    add_ieee_figure(
        doc,
        fig4_png,
        width_in=3.45,
        caption="**Fig. 3.** (RQ4) Accuracy (`NDCG@10`, mean ± std) vs. Novelty (`DiscoveryProp@10`) trade-off across "
                "δ ∈ [0, 1], `Unconstrained`, and `PersonalFreq` on `LFM-BeyMS`, `Yambda-50M`, and `Music4All-Onion`.",
    )

    add_subsection_heading(doc, "D. Leave-One-Out Component Ablation")
    add_body_p(
        doc,
        "To isolate the marginal effect of each discovery-mode component under identical candidate pools and min-max "
        "normalization, we evaluate `UnifiedDiscoveryHybrid` (`src/ablation.py`) across all 5 seeds on all three datasets reusing "
        "frozen validation hyperparameters (λ₁=0.2, β=0.5; γ=0.2 on `LFM-BeyMS`, γ=0.1 on `Music4All-Onion`, γ=0.0 on "
        "`Yambda-50M`; zero test tuning). Crucially, to maintain a uniform interaction-only schema across corpora, the ablation "
        "uses the universal taste profile `universal_mean_pop_pct_u` (`ablation_hyperparams.taste_source`) together with "
        "normalized item-level Shannon entropy on all three datasets (`Music4All-Onion`, `LFM-BeyMS`, and `Yambda-50M`). Because "
        "`Yambda-50M` lacks content features (γ=0.0, `has_content=false`), the `no_content` (and content-only `no_taste`) "
        "variants do not exist on `Yambda-50M`, and `no_entropy` coincides with `taste_only`.",
    )
    add_body_p(
        doc,
        "Table VI reports the full leave-one-out ablation results. Across every dataset, removing or adding components leaves "
        "`NDCG@10` and `Recall@10` virtually flat (`full_hybrid` vs. `ablation_base_cf_only` `NDCG@10`: 0.0807 vs. 0.0806 on "
        "`LFM-BeyMS`, 0.1418 vs. 0.1416 on `Yambda-50M`, 0.0933 vs. 0.0933 on `Music4All-Onion`). In contrast, each component "
        "incrementally reduces popularity bias and expands catalog coverage: `AvgNormPop@10` drops from 0.7452 to 0.7303 on "
        "`LFM-BeyMS` (`Cov@10` 0.0170 → 0.0186), from 0.8075 to 0.8050 on `Yambda-50M` (0.0300 → 0.0307), and from 0.8408 to "
        "0.8375 on `Music4All-Onion` (0.2051 → 0.2134). Adding entropy modulation (β=0.5 vs. `no_entropy` β=0) contributes an "
        "additional popularity reduction on all three datasets (0.7324 → 0.7303, 0.8057 → 0.8050, 0.8378 → 0.8375) without harming "
        "accuracy.",
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE VI",
        "Leave-One-Out Discovery Component Ablation Across All Three Corpora (5 Seeds, K=10, `mean ± std`; Universal Taste `universal_mean_pop_pct_u`)",
        ["Dataset", "Variant", "NDCG@10", "Recall@10", "AvgNormPop@10", "Cov@10", "SelfInfo@10"],
        ablation_rows,
        col_widths_in=[0.88, 1.38, 1.00, 1.00, 1.00, 0.99, 1.00],
        footnote="Verified from `docs/reports/v10_summaries/*/ablation_summary.json` (λ₁=0.2, β=0.5; γ=0.2 LFM, 0.1 M4A, 0.0 Yambda). Yambda has no content (`-Content`/`-Taste` omitted; `-Entropy` equals `Taste Only`).",
        font_size=6.8,
        keep_together=True,
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "E. Paired User-Level Statistical Significance")
    add_body_p(
        doc,
        "Table VII summarizes user-level paired significance tests (`src/significance.py`) over per-user metrics averaged across "
        "all 5 seeds (`n_users` = 4,117/4,147 on `LFM-BeyMS`, 9,154/9,211 on `Yambda-50M`, 112,358/116,322 on `Music4All-Onion`). "
        "For each pair we compute two-sided paired Wilcoxon signed-rank tests, 2,000-resample 95% paired bootstrap CIs, "
        "Holm–Bonferroni family-wise adjusted p-values (α=0.05; 24 discovery comparisons on `LFM-BeyMS`/`Music4All-Onion`, 18 on "
        "`Yambda-50M`; 9 full-warm comparisons per corpus), rank-biserial correlation r, and paired Cohen's d_z.",
    )
    add_bullet_p(
        doc,
        "**RQ1 Accuracy Differences Are Dataset-Dependent:** `ALS-Log` significantly beats `ALS-Raw` on `NDCG@10` on `Yambda-50M` "
        "(Δ=+0.0047, p_holm<0.001, r=0.087), but the Wilcoxon test is non-significant on `LFM-BeyMS` (Δ=+0.0021, p_holm=1.000) "
        "and `Music4All-Onion` (Δ=+0.0012, p_holm=1.000). `ALS-Log` vs. `ALS-Binary` on `NDCG@10` is non-significant on "
        "`LFM-BeyMS` and `Yambda-50M` (p_holm=1.000) and statistically significant with negligible effect size on "
        "`Music4All-Onion` (Δ=+0.0006, p_holm<0.001, r=0.031). `ItemKNN` significantly beats `ALS-Log` on `LFM-BeyMS` `NDCG@10` "
        "(Δ=+0.0074, p_holm=0.0026) while trailing on `Yambda-50M` (Δ=-0.0129, p_holm<0.001).",
    )
    add_bullet_p(
        doc,
        "**Ablation Popularity Reductions Are Highly Significant:** Every hybrid ablation comparison reduces `AvgNormPop@10` at "
        "p_holm<0.001 across all three corpora (`full_hybrid` vs. `base_cf_only`: Δ=-0.0149, -0.0025, -0.0034), while `NDCG@10` "
        "and `Recall@10` changes remain negligible (|r| <= 0.071).",
    )
    add_bullet_p(
        doc,
        "**RQ4 Repeat Effects Are Uniformly Large and Significant:** Across all three corpora, both δ=1.0 vs. δ=0.0 (Δ NDCG@10 ∈ "
        "[+0.2266, +0.2722], r ∈ [0.828, 0.842]) and `PersonalFreq` vs. δ=1.0 (Δ NDCG@10 ∈ [+0.1589, +0.2914], r ∈ [0.614, 0.760]) "
        "are highly significant (p_holm<0.001), paired with near-total discovery loss (Δ DiscProp@10 ∈ [-0.9992, -0.9821], r=-1.000).",
    )

    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE VII",
        "Key User-Level Paired Statistical Significance Results (Wilcoxon Signed-Rank, Holm–Bonferroni α=0.05, 95% Bootstrap CI)",
        ["Dataset", "Comparison (A vs B)", "Metric", "Δ (A−B)", "95% Boot CI", "p_holm (Sig.)", "r (Mag.) / d_z"],
        significance_rows,
        col_widths_in=[0.82, 1.15, 0.92, 0.66, 1.38, 0.98, 1.34],
        footnote="Verified from `docs/reports/v10_summaries/*/significance_{discovery,full_warm}.json` (5-seed user averages, 2,000 bootstrap resamples).",
        font_size=6.5,
        keep_together=False,
    )
    switch_columns(doc, 2)

    # ==================== SECTION V ====================
    add_section_heading(doc, "V. Discussion")

    add_subsection_heading(doc, "A. Interpretation of Findings (RQ1–RQ4 and Hybrid Ablation)")
    add_bullet_p(
        doc,
        "**RQ1 (Frequency Weighting):** `ALS-Log` attains higher mean `NDCG@10` than `ALS-Raw` on all three datasets (Table IV), "
        "though paired testing (Table VII) shows this `NDCG@10` advantage is statistically significant under Holm-corrected "
        "Wilcoxon only on `Yambda-50M` (Δ=+0.0047, p_holm<0.001), while `ALS-Raw` achieves higher `Recall@10` on `Music4All-Onion` "
        "(0.0330 vs. 0.0314, p_holm<0.001). Because `ALS-Log` is statistically indistinguishable from `ALS-Binary` on `LFM-BeyMS` "
        "and `Yambda-50M` (p_holm=1.000) and shows only a negligible effect on `Music4All-Onion` (Δ=+0.0006, r=0.031), most "
        "collaborative signal appears to reside in <i>whether</i> a track was played rather than raw play count magnitude.",
    )
    add_bullet_p(
        doc,
        "**RQ2 (Taste-Aware Ranking):** On `LFM-BeyMS`, artist-based `Taste-Aware` reranking lowers `AvgNormPop@10` (0.7452 → "
        "0.7273) without harming `NDCG@10` (0.0810 vs. 0.0806). After reranking, Low-τ_u users exhibit lower `NDCG@10` than "
        "High-τ_u users (0.0696 vs. 0.0940, Fig. 2) but higher `Recall@10` (0.0119 vs. 0.0052); without `ALS-Binary` subgroup "
        "baselines we cannot determine whether reranking narrows this gap.",
    )
    add_bullet_p(
        doc,
        "**RQ3 (Content Features):** Pure content is weak (0.0025 and 0.0148), while hybrids match base CF. Leave-one-out ablation "
        "(`full_hybrid` vs. `ablation_no_content`) confirms that on warm catalogs content acts primarily as a subtle tie-breaker: "
        "`NDCG@10` changes are tiny (Δ=+0.000001, p_holm=1.000 on `LFM-BeyMS`; Δ=+0.00004, p_holm=0.0047, r=0.019 on "
        "`Music4All-Onion`), while `AvgNormPop@10` decreases consistently (Δ=-0.0091 and -0.0022, both p_holm<0.001).",
    )
    add_bullet_p(
        doc,
        "**RQ4 (Repeat vs. Discovery):** `NDCG@10` increases monotonically with δ on every corpus (p_holm<0.001), and "
        "`PersonalFreq` substantially exceeds δ=1.0 (0.4723–0.6267, p_holm<0.001), confirming that repeat listening dominates "
        "held-out plays. On `Music4All-Onion`, `Unconstrained` (`NDCG@10` 0.2690; `DiscProp@10` 0.3327) dominates δ=0.7 (0.2678; "
        "0.3061) on both metrics, so the δ-quota curve is best characterized as a monotonic accuracy–novelty trade-off rather than "
        "a strict Pareto frontier on every corpus.",
    )
    add_bullet_p(
        doc,
        "**Hybrid Ablation and Directional Consistency vs. Magnitude:** Across all three corpora, combining universal taste, "
        "entropy modulation (β=0.5), and content preserves accuracy (`NDCG@10` and `Recall@10`) while producing a small absolute "
        "reduction in `AvgNormPop@10`. Importantly, the 'large' rank-biserial effect sizes (|r| >= 0.5) in Table VII reflect "
        "<i>directional consistency across users</i> rather than a large absolute magnitude shift. For `full_hybrid` vs. "
        "`ablation_base_cf_only`, `AvgNormPop@10` shifts by only Δ=-0.0149 on `LFM-BeyMS` (r=-0.783, d_z=-0.673), Δ=-0.0025 on "
        "`Yambda-50M` (r=-0.999, d_z=-0.443), and Δ=-0.0034 on `Music4All-Onion` (r=-0.671, d_z=-0.545), all at p_holm<0.001; "
        "similarly, adding entropy modulation (`full_hybrid` vs. `no_entropy`) shifts `AvgNormPop@10` by Δ=-0.0021, -0.0007, and "
        "-0.0003 yet yields r=-0.998, -0.996, and -0.996 (p_holm<0.001, small d_z ∈ [-0.486, -0.299]) because the monotonic "
        "popularity penalty moves nearly every affected user in the same direction. By contrast, `NDCG@10` changes for "
        "`full_hybrid` vs. `base_cf_only` are near zero in both magnitude and direction (Δ=+0.00008, r=0.029, p_holm=1.000 on "
        "`LFM-BeyMS`; Δ=+0.00019, r=0.057, p_holm=0.0418 on `Yambda-50M`; Δ=+0.00006, r=0.014, p_holm=0.0976 on `Music4All-Onion`). "
        "Reporting absolute Δ, Cohen's d_z, and rank-biserial r together prevents mistaking uniform direction for a large practical shift.",
    )

    add_subsection_heading(doc, "B. Unexpected Results")
    add_body_p(
        doc,
        "The simple `ItemKNN` baseline achieved the highest `NDCG@10` on `LFM-BeyMS` (0.0880, p_holm=0.0026 vs. `ALS-Log`), tied "
        "`ALS-Log` on `Music4All-Onion` (0.0933 vs. 0.0933; 95% bootstrap CI includes zero), and achieved the highest `Recall@10` "
        "on all three datasets, whereas `ALS-Log` significantly led `NDCG@10` on `Yambda-50M` (0.1419 vs. 0.1289, p_holm<0.001). "
        "This suggests that item co-occurrence suits catalogs where users return to closely related tracks, and confirms that "
        "model rankings are dataset-dependent—the core motivation for our multi-dataset design.",
    )

    add_subsection_heading(doc, "C. Beyond Accuracy")
    add_body_p(
        doc,
        "On `LFM-BeyMS`, `ItemKNN` recommends far less popular tracks than `ALS-Binary` (`AvgNormPop@10` 0.4446 vs. 0.7452) and "
        "covers about four times more of the catalog (`Cov@10` 0.0677 vs. 0.0170) while also reaching higher `NDCG@10`. "
        "Artist-based `Taste-Aware` reranking (0.7273 popularity, 0.0193 coverage) and `full_hybrid` ablation (0.7303 popularity, "
        "0.0186 coverage) move ALS consistently in the same direction across all three corpora. In RQ4 on `LFM-BeyMS`, raising δ "
        "from 0.5 to 1.0 lifts `NDCG@10` (0.2308 → 0.3170) but drops `DiscProp@10` from 0.5002 to 0.0008. Optimizing offline "
        "accuracy alone in RQ4 therefore favors familiar tracks; beyond-accuracy metrics make this trade-off explicit.",
    )

    add_subsection_heading(doc, "D. Limitations and Threats to Validity")
    add_body_p(
        doc,
        "<i>Missing data and the unobserved-equals-negative assumption.</i> Our data are implicit logs in which r_ui = 0 means "
        "only that a play was not observed, not that the track was disliked. Whether a track is unplayed depends on platform "
        "exposure, catalog availability, and listener taste, so missingness is plausibly missing-not-at-random (MNAR). ALS treats "
        "every unobserved pair as a low-confidence negative (p_ui = 0, c_ui = 1), and the evaluator counts only held-out plays as "
        "relevant, so relevant but unexposed tracks are scored as misses. Our metrics therefore measure agreement with future "
        "logged plays rather than true preference; without exposure modeling, absolute scores may favor familiar and popular items.",
    )
    add_body_p(
        doc,
        "<i>Feature missingness and artist-metadata scope.</i> Feature missingness is small but non-zero. On `LFM-BeyMS`, 3,595 "
        "of the 3,471,884 rows (0.10%) in the full acoustic file contain non-finite values; in the active `trainval` catalog, "
        "181 items have partially missing values and 18 are unusable, leaving 99.995% of the 393,374 items usable. On "
        "`Music4All-Onion`, `id_information.tsv.bz2` was not linked to our final runs, so artist-based τ_u/H_u subgroup analyses "
        "(RQ2) rest solely on `LFM-BeyMS` (4,148 users split evenly into 2,074 mainstream and 2,074 beyond-mainstream listeners), "
        "while cross-dataset taste evaluation relies on the universal interaction-only proxy (`mean_pop_pct_u`) in Section IV-D; "
        "the tag TF-IDF block is missing for 19.22% of items and was excluded from RQ3.",
    )
    add_body_p(
        doc,
        "<i>Limits of offline evaluation and methodological threats.</i> Offline `NDCG@10`, `Recall@10`, and `AvgNormPop@10` do "
        "not capture listener satisfaction, listening duration (we use play events only, without completion or reactions), or "
        "long-term discovery, and we ran no user study or online test. Further threats include per-user (non-global) time cutoffs, "
        "`LFM-BeyMS` warm-start pruning (16.5% of `test_final` rows removed, restricting conclusions to warm users and items), "
        "shared Last.fm lineage between `Music4All-Onion` and `LFM-BeyMS`, and the environment shift between the preliminary "
        "3-seed and final 5-seed `Music4All-Onion` runs (112,354 → 112,358 active discovery users, max metric shift <= 0.0003). "
        "While table standard deviations reflect seed variation only, Section IV-E mitigates sampling uncertainty via user-level "
        "paired Wilcoxon tests, Holm–Bonferroni correction, and bootstrap CIs.",
    )

    # ==================== SECTION VI ====================
    add_section_heading(doc, "VI. Conclusion")
    add_body_p(
        doc,
        "This study compared frequency weighting, taste-aware reranking, content-enhanced collaborative filtering, and "
        "repeat-versus-discovery control across `LFM-BeyMS`, `Yambda-50M`, and `Music4All-Onion` under one leakage-free, 5-seed "
        "full-catalog protocol.",
    )
    add_body_p(
        doc,
        "**RQ1.** Logarithmic weighting achieved higher mean `NDCG@10` than raw counts on all three datasets (0.0807 vs. 0.0785, "
        "0.1419 vs. 0.1372, 0.0933 vs. 0.0920; significant under Holm-corrected Wilcoxon on `Yambda-50M`, p_holm<0.001), yet "
        "binary ALS is statistically indistinguishable on `LFM-BeyMS` (0.0806) and `Yambda-50M` (0.1416; both p_holm=1.000), "
        "confirming that most collaborative signal lies in whether a track was played. `ItemKNN` led `Recall@10` everywhere "
        "(0.0113, 0.0141, 0.0405), led `NDCG@10` on `LFM-BeyMS` (0.0880, p_holm=0.0026), and tied `ALS-Log` on `Music4All-Onion` "
        "(0.0933). **RQ2.** On `LFM-BeyMS`, artist-based taste-aware reranking cut `AvgNormPop@10` from 0.7452 to 0.7273 with no "
        "`NDCG@10` loss (0.0810 vs. 0.0806). **RQ3.** Content hybrids matched collaborative filtering (0.0803 vs. 0.0806 on "
        "`LFM-BeyMS`; 0.0933 vs. 0.0933 on `Music4All-Onion`), while pure content was weak (0.0025 and 0.0148), indicating that "
        "content acts mainly as a tie-breaker on warm catalogs. **RQ4.** `NDCG@10` rose monotonically with the repeat quota on "
        "every dataset (p_holm<0.001), and `PersonalFreq` reached 0.6084, 0.6267, and 0.4723, but only at near-zero discovery "
        "(`DiscProp@10` <= 0.0179); offline accuracy alone therefore favors familiarity. **Ablation & Significance.** Combining "
        "universal taste, entropy modulation (β=0.5), and content preserves accuracy while consistently lowering `AvgNormPop@10` "
        "across all three corpora (Δ=-0.0149, -0.0025, -0.0034; all p_holm<0.001, large directional |r| ∈ [0.671, 0.999]). All "
        "findings are offline, and artist-based subgroup results rest on `LFM-BeyMS` only (Section V-D).",
    )
    add_body_p(
        doc,
        "**Future work** follows directly from these findings: (i) combine `ItemKNN` and ALS, since `ItemKNN` leads `Recall@10` "
        "while `ALS-Log` leads `NDCG@10` on `Yambda-50M`; (ii) report `ALS` subgroup baselines to test whether reranking narrows "
        "the low- versus high-mainstreaminess gap; (iii) learn a per-user repeat quota, because a global accuracy-maximizing "
        "quota suppresses discovery; and (iv) extend evaluation to exposure-aware or online protocols incorporating richer "
        "signals such as listening completion.",
    )

    # ==================== CREDiT, AI USAGE, REFERENCES ====================
    add_section_heading(doc, "Author Contributions (CRediT)")
    add_body_p(
        doc,
        "**Merve Selçuk:** "
        "Conceptualization, "  # PENDING-TEAM-CONFIRM | evidence: TASKS.md (T-004 external v0.2 ref, T-006 shared lock)
        "Data curation, "  # evidence: TASKS.md (T-014), docs/V10_TEAM_PLAN.md (V10-M3), git log (fa8db10)
        "Investigation, "  # evidence: TASKS.md (T-011, V10-M2), docs/V10_TEAM_PLAN.md (V10-M1/M2), git log (3a70a2c..bb72568)
        "Validation, "  # evidence: TASKS.md (T-014), docs/V10_TEAM_PLAN.md (Sec. 5 numeric verification)
        "Writing – review & editing. "  # PENDING-TEAM-CONFIRM | evidence: docs/V10_TEAM_PLAN.md (Sec. 5 final sign-off; no report commit in git log)
        "**Abdullah Avcı:** "
        "Conceptualization, "  # PENDING-TEAM-CONFIRM | evidence: TASKS.md (T-006 shared lock)
        "Methodology, "  # evidence: TASKS.md (T-005, T-006, V10-A1), docs/V10_TEAM_PLAN.md (V10-A1), git log (90322be, fbf550d, aa79c3f)
        "Software, "  # evidence: docs/V10_TEAM_PLAN.md (V10-A1/A2), TASKS.md (T-008, T-009, V10-A1/A2), HANDOFF.md (Devir #22, #24), git log (Avci65)
        "Validation, "  # evidence: docs/V10_TEAM_PLAN.md (V10-A1/A3), HANDOFF.md (Devir #22, #24), git log (1642317, aa79c3f)
        "Formal analysis, "  # evidence: docs/V10_TEAM_PLAN.md (V10-A1/A2), HANDOFF.md (Devir #22, #24), git log (aa79c3f, b67f579, 3786660)
        "Visualization, "  # evidence: docs/V10_TEAM_PLAN.md (Sec. 1), git log (1e252d6, d6b6c6a)
        "Writing – original draft, "  # evidence: docs/V10_TEAM_PLAN.md (V10-A2), HANDOFF.md (Devir #24), git log (30e9ce3, b67f579)
        "Writing – review & editing, "  # evidence: TASKS.md (V10-A2), git log (36e462d, f976d87, ea4ecc1, 3786660)
        "Project administration. "  # evidence: docs/V10_TEAM_PLAN.md (Sec. 1, V10-A4), TASKS.md (T-001), git log (cd45d9c, merge commits)
        "**Aslıgül Tercüman:** "
        "Conceptualization, "  # PENDING-TEAM-CONFIRM | evidence: TASKS.md (T-006 shared lock)
        "Investigation, "  # evidence: TASKS.md (T-011, V10-M1, V10-M2), HANDOFF.md (Devir #23), git log (218ed75)
        "Validation, "  # evidence: docs/V10_TEAM_PLAN.md (V10-S1, V10-S4), TASKS.md (V10-S1), git log (5f658aa)
        "Writing – original draft, "  # evidence: docs/V10_TEAM_PLAN.md (V10-S1, V10-S2), TASKS.md (V10-S1, V10-S2), git log (5f658aa)
        "Writing – review & editing.",  # evidence: docs/V10_TEAM_PLAN.md (V10-S1, V10-S3, V10-S4), TASKS.md (V10-S1, V10-S2), git log (5f658aa)
        indent=False,
    )

    add_section_heading(doc, "AI Usage Statement")
    add_body_p(
        doc,
        "ChatGPT assisted with project planning, literature organization, and v0.1 drafting. Claude (Claude Code) assisted in v0.2 "
        "with dataset download/EDA, preprocessing/split implementation, and detecting a pre-split `k`-core leakage bug. For v0.3 "
        "and v1.0, AI coding assistants—Antigravity (Google Gemini models), OpenAI Codex CLI (read-only cross-auditing), and "
        "Claude Code (local experiment-run support, independent report/data consistency auditing, and writing review)—assisted "
        "with frozen protocol formalization, sparse CSR model/evaluator/ablation/significance implementation, automated test "
        "suites, programmatic table/figure generation, LaTeX/Word structuring, and drafting/refining Sections IV–VI (reviewed and "
        "revised by the authors); no experimental metrics, statistical values, or references were fabricated. Detailed records "
        "appear in `report/AI_LOG_v10.md`. The authors verify and take full responsibility for all content, references, code, and claims.",
        indent=False,
    )

    add_section_heading(doc, "References")
    refs = [
        ("[1] Y. Hu, Y. Koren, and C. Volinsky, \"Collaborative filtering for implicit feedback datasets,\" in <i>Proc. IEEE ICDM</i>, 2008, pp. 263–272, doi: [10.1109/ICDM.2008.22](https://doi.org/10.1109/ICDM.2008.22)."),
        ("[2] D. Sánchez-Moreno, A. B. Gil-González, M. D. Muñoz Vicente, V. F. López Batista, and M. N. Moreno García, \"A collaborative filtering method for music recommendation using playing coefficients for artists and users,\" <i>Expert Systems with Applications</i>, vol. 66, pp. 234–244, 2016, doi: [10.1016/j.eswa.2016.09.019](https://doi.org/10.1016/j.eswa.2016.09.019)."),
        ("[3] A. Ploshkin <i>et al.</i>, \"Yambda-5B: A large-scale multi-modal dataset for ranking and retrieval,\" arXiv preprint [arXiv:2505.22238](https://arxiv.org/abs/2505.22238), 2025."),
        ("[4] M. Schedl and D. Hauger, \"Tailoring music recommendations to users by considering diversity, mainstreaminess, and novelty,\" in <i>Proc. ACM SIGIR</i>, 2015, pp. 947–950, doi: [10.1145/2766462.2767763](https://doi.org/10.1145/2766462.2767763)."),
        ("[5] D. Kowald, P. Muellner, E. Zangerle, C. Bauer, M. Schedl, and E. Lex, \"Support the underground: Characteristics of beyond-mainstream music listeners,\" <i>EPJ Data Science</i>, vol. 10, art. 14, 2021, doi: [10.1140/epjds/s13688-021-00268-9](https://doi.org/10.1140/epjds/s13688-021-00268-9)."),
        ("[6] M. Schedl, \"The LFM-1b dataset for music retrieval and recommendation,\" in <i>Proc. ACM ICMR</i>, 2016, pp. 103–110, doi: [10.1145/2911996.2912004](https://doi.org/10.1145/2911996.2912004)."),
        ("[7] Y. Deldjoo, M. Schedl, and P. Knees, \"Content-driven music recommendation: Evolution, state of the art, and challenges,\" <i>Computer Science Review</i>, vol. 51, art. 100618, 2024, doi: [10.1016/j.cosrev.2024.100618](https://doi.org/10.1016/j.cosrev.2024.100618)."),
        ("[8] M. Moscati <i>et al.</i>, \"Music4All-Onion: A large-scale multi-faceted content-centric music recommendation dataset,\" in <i>Proc. ACM CIKM</i>, 2022, pp. 4339–4343, doi: [10.1145/3511808.3557656](https://doi.org/10.1145/3511808.3557656)."),
        ("[9] Y.-M. Tamm, G. Meehan, V. Nekl, V. Vančura, R. Alves, J. Pauwels, and A. Aljanaki, \"Leveraging artist catalogs for cold-start music recommendation,\" in <i>Proc. 34th ACM Conf. User Modeling, Adaptation and Personalization (UMAP '26)</i>, Gothenburg, Sweden, 2026, pp. 137–146, doi: [10.1145/3774935.3806178](https://doi.org/10.1145/3774935.3806178)."),
        ("[10] V.-A. Tran, G. Salha-Galvan, B. Sguerra, and R. Hennequin, \"Transformers meet ACT-R: Repeat-aware and sequential listening session recommendation,\" in <i>Proc. 18th ACM Conf. Recommender Systems (RecSys '24)</i>, Bari, Italy, 2024, pp. 486–496, doi: [10.1145/3640457.3688139](https://doi.org/10.1145/3640457.3688139)."),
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
        add_rich_runs(p, ref, base_size=8.0, mono_size=7.5, enable_cite_links=False)

    target_path.parent.mkdir(parents=True, exist_ok=True)
    doc.save(target_path)
    return target_path


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build the v1.0 IEEE two-column Word (.docx) report.")
    parser.add_argument(
        "--output",
        type=Path,
        default=DOCX_PATH,
        help=f"Output .docx path (default: {DOCX_PATH})",
    )
    parser.add_argument(
        "--regenerate-fig1",
        action="store_true",
        help="Re-render report/figures/fig_architecture_pipeline.{png,svg} before assembling the .docx.",
    )
    return parser.parse_args(argv)


if __name__ == "__main__":
    args = parse_args()
    out = build_docx(output_path=args.output, regenerate_fig1=args.regenerate_fig1)
    print(f"Built v1.0 IEEE Word report: {out} ({out.stat().st_size:,} bytes)")
