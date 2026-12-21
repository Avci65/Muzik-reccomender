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
         badge="103 tests | v1.0", badge_fc="#DBEAFE", badge_tc="#1E40AF")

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
    group_rules_only: bool = False,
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
    if group_rules_only:
        for column, width in zip(tbl.columns, col_widths_in or []):
            column.width = Inches(width)
    else:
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
    return f"{p:.3f}"


def _fmt_delta(val: float) -> str:
    if 0 < abs(val) < 1e-4:
        return f"{val:+.1e}".replace("e-0", "e-")
    return f"{val:+.4f}"


def _build_rq1_rows() -> list[list[str]]:
    ds_order = [
        ("lfm_beyms", "LFM-BeyMS"),
        ("yambda", "Yambda-50M"),
        ("music4all_onion", "Music4All"),
    ]
    model_order = [
        ("random", "Random"),
        ("popularity", "Popularity"),
        ("item_knn", "ItemKNN"),
        ("als_binary", "ALS-Binary"),
        ("als_raw", "ALS-Raw"),
        ("als_log", "ALS-Log"),
    ]
    rows: list[list[str]] = []
    for ds_key, ds_label in ds_order:
        data = _load_json(T011_DIR / ds_key / "summary_mean_std.json")
        by_model = {
            r["model_name"]: r for r in data["results"] if r["rq"] == "rq1"
        }
        metrics = ("ndcg@10", "recall@10", "avg_norm_pop@10", "catalog_coverage@10")
        best = {
            key: (min if key == "avg_norm_pop@10" else max)(
                by_model[m]["mean"][key] for m, _ in model_order
            )
            for key in metrics
        }
        for model, label in model_order:
            result = by_model[model]
            row = [ds_label, f"{int(result['n_users']):,}", label]
            for key in metrics:
                value = result["mean"][key]
                row.append(f"**{value:.4f}**" if value == best[key] else f"{value:.4f}")
            rows.append(row)
    return rows


def build_docx(output_path: Path | None = None, regenerate_fig1: bool = False) -> Path:
    target_path = Path(output_path) if output_path is not None else DOCX_PATH
    fig1_png = FIGURES_DIR / "fig_architecture_pipeline.png"
    if regenerate_fig1 or not fig1_png.exists():
        fig1_png, _ = render_fig1_pipeline()
    fig2_png = FIGURES_DIR / "fig_split_ratios.png"
    fig3_png = FIGURES_DIR / "fig_rq1_results.png"
    fig4_png = FIGURES_DIR / "fig_rq2_rq4.png"
    for fp in (fig1_png, fig2_png, fig3_png, fig4_png):
        if not fp.exists():
            raise FileNotFoundError(f"Missing required figure: {fp}")

    rq1_rows = _build_rq1_rows()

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
    rt = p_title.add_run("Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation")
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
    r_aff = p_aff.add_run("Department of Computer Engineering, Eskişehir Osmangazi University, Eskişehir, Türkiye")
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
        "across Music4All-Onion, LFM-BeyMS, and Yambda-50M under one leakage-free protocol enforcing train-only 5-core "
        "filtering, per-user temporal splits, full-catalog batched ranking, a 12-trial validation budget, and 5 test seeds "
        "(`[42, 123, 2026, 7, 999]`). We evaluate implicit ALS frequency weighting (`binary`, `raw`, `log`), artist-based "
        "taste-aware reranking on LFM-BeyMS, block-normalized content hybridization, and repeat-versus-discovery quota control, "
        "plus a three-dataset leave-one-out hybrid ablation (universal taste and entropy modulation) and paired user-level "
        "significance testing (Wilcoxon signed-rank, 2,000-resample 95% bootstrap CIs, Holm–Bonferroni). Logarithmic ALS attains "
        "higher mean `NDCG@10` than raw-count ALS on all three datasets (0.0807 vs. 0.0785; 0.1419 vs. 0.1372; 0.0933 vs. 0.0920; "
        "significant on Yambda-50M, p_holm < 0.001), matches binary ALS on LFM-BeyMS (0.0806) and Yambda-50M (0.1416), and "
        "matches ItemKNN on Music4All-Onion only at four decimal places (0.0933); ItemKNN leads `Recall@10` everywhere and `NDCG@10` on LFM-BeyMS "
        "(0.0880, p_holm = 0.003). On LFM-BeyMS, taste reranking (λ₁*=0.2) lowers popularity bias (0.7452 to 0.7273) without "
        "losing `NDCG@10` (0.0810 vs. 0.0806), content hybrids match base CF, and raising repeat quota δ from 0.5 to 1.0 lifts "
        "`NDCG@10` (0.2308 to 0.3170) as discovery drops (0.5002 to 0.0008). In ablation, hybrid components preserve accuracy while "
        "significantly—though modestly—reducing `AvgNormPop@10` across all three corpora (Δ ∈ [-0.0149, -0.0025], p_holm < 0.001, "
        "|r| ∈ [0.671, 0.999]). Overall, play presence and repeat consumption dominate offline accuracy while hybrid reranking "
        "gently curbs popularity bias; all evaluations are offline.**",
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
        "work reports disproportionately hurts beyond-mainstream listeners [5] and overlooks deliberate re-consumption. Prior "
        "studies examine these factors separately on single corpora (Section II). We evaluate frequency weighting, taste-aware "
        "ranking, content-enhanced CF, and repeat-versus-discovery control under one shared, leakage-free 5-seed protocol across "
        "three datasets as a comparative empirical study.",
    )

    add_subsection_heading(doc, "Research Questions")
    add_bullet_p(doc, "**RQ1 (Frequency Weighting):** How does frequency weighting (`binary`, `raw`, `log`) affect Top-K quality across datasets?")
    add_bullet_p(doc, "**RQ2 (Taste-Aware Ranking):** On LFM-BeyMS, how does artist-based taste reranking affect accuracy and popularity across τ_u mainstreaminess tertiles, and how do universal interaction-only taste and entropy modulation (β=0.5) generalize across all three corpora?")
    add_bullet_p(doc, "**RQ3 (Content Features):** What benefit do musical content features add over CF on warm catalogs across the two content-bearing corpora (LFM-BeyMS, Music4All-Onion)?")
    add_bullet_p(doc, "**RQ4 (Repeat vs. Discovery):** How does retaining frequently replayed tracks via a repeat quota δ affect offline Top-K accuracy and novelty?")

    add_subsection_heading(doc, "Contributions")
    add_bullet_p(doc, "**Leakage-Free 5-Seed Protocol:** Train-only `k=5` filtering, full-catalog ranking, 12-trial validation tuning, 5-seed `test_final` evaluation, and uniform accuracy/beyond-accuracy metrics on all three corpora.")
    add_bullet_p(doc, "**Artist & Universal Taste (RQ2, IV-D):** Fit-only τ_u mainstreaminess subgroup evaluation on LFM-BeyMS, plus cross-dataset ablation of universal taste (`mean_pop_pct_u`) and entropy modulation (β=0.5).")
    add_bullet_p(doc, "**Warm-Catalog Content CF (RQ3, IV-D):** Block-normalized dense acoustic and sparse TF-IDF hybridization with fit-only scaling and missing-feature fallback.")
    add_bullet_p(doc, "**Repeat Control & Paired Significance (RQ4, IV-E):** Per-K δ-quota curves paired with user-level Wilcoxon tests, 95% bootstrap CIs, Holm–Bonferroni correction, and effect sizes (r, d_z).")
    add_body_p(
        doc,
        "Section II reviews related work; Section III describes datasets and methodology; Section IV details the evaluation "
        "protocol, 5-seed RQ1–RQ4 results, ablation (IV-D), and paired significance (IV-E); Section V discusses findings and "
        "limitations; Section VI concludes.",
    )

    # ==================== SECTION II ====================
    add_section_heading(doc, "II. Related Work")
    add_body_p(
        doc,
        "**Implicit Feedback (RQ1).** Hu et al. [1] separate binary preference p_ui from frequency confidence c_ui = 1 + α f(r_ui) "
        "in ALS, while Sánchez-Moreno et al. [2] derive music playing coefficients from listening counts. "
        "[Yambda-5B](https://arxiv.org/abs/2505.22238) [3] adds completion and reactions; we use its `flat/50m` `listens` "
        "split for RQ1/RQ4 and universal-taste ablation.",
    )
    add_body_p(
        doc,
        "**Taste Diversity and Mainstreaminess (RQ2).** Schedl and Hauger [4] integrate user diversity, mainstreaminess, and "
        "novelty over ~200M Last.fm events. Kowald et al. [5] build [LFM-BeyMS](https://doi.org/10.5281/zenodo.3784764) from "
        "LFM-1b [6] via artist rank correlation, finding standard CF underperforms for beyond-mainstream listeners. Following "
        "[5], we compute fit-only τ_b and H_u to prevent leakage and test universal interaction-only taste and entropy modulation "
        "(β=0.5) across all three corpora.",
    )
    add_body_p(
        doc,
        "**Content Hybrids (RQ3) and Repeat Listening (RQ4).** Deldjoo et al. [7] organize music descriptors into a five-layer "
        "'onion model' operationalized by [Music4All-Onion](https://doi.org/10.5281/zenodo.15394646) [8]. Unlike Tamm et al.'s "
        "[9] artist cold-start study on Yambda-50M and Music4All-Onion, our RQ3 evaluates warm-item content hybridization "
        "(>= 5 training events). For repeat consumption, Tran et al. [10] propose sequential ACT-R Transformers (PISA); our RQ4 "
        "evaluates a non-sequential δ-quota controller using aggregated training counts under chronological splitting. Table I "
        "positions our unified 5-seed benchmark against prior work.",
    )

    add_body_p(doc, "**Comparative design.** Within the confidence framework of Hu et al., we hold binary preference fixed and vary how much each additional play contributes to confidence. We also separate the subgroup analysis motivated by Kowald et al. from the ranking intervention. The former asks how accuracy varies across listeners, while the latter asks whether the same listener receives less popular tracks when we adjust the collaborative scores.")
    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE I",
        "Comparison of Related Music Recommendation Studies and the Proposed Approach",
        ["Study", "Dataset(s)", "Freq.", "Taste/Pop.", "Content", "Repeat", "Difference in Our Study"],
        [
            ["Hu et al. [1]", "TV implicit logs", "✓", "—", "—", "—", "Compares `binary`/`raw`/`log` ALS in music (RQ1)"],
            ["Sánchez-Moreno [2]", "Last.fm", "✓", "—", "—", "—", "Full-catalog Top-K + beyond-accuracy + paired sig. (RQ1)"],
            ["Schedl & Hauger [4]", "Last.fm (~200M)", "—", "✓", "—", "—", "Fit-only τ_b tertiles + universal taste & β=0.5 ablation"],
            ["Kowald et al. [5]", "LFM-BeyMS", "—", "✓", "Acoustic", "—", "Top-K ranking, fit-only tertiles, RQ2–RQ4 + ablation"],
            ["Moscati et al. [8]", "Music4All-Onion", "—", "—", "Multi-layer", "—", "LFM-BeyMS acoustic replication + warm-item CF ablation"],
            ["Tamm et al. [9]", "Yambda-50M, M4A", "—", "—", "Artist cold", "—", "Warm-item hybrids + repeat/taste + paired sig. (RQ1–RQ4)"],
            ["Tran et al. [10]", "Last.fm, Deezer", "—", "—", "—", "Session", "Non-sequential δ-quota accuracy–novelty trade-off (RQ4)"],
            ["**Proposed**", "**M4A, LFM, Yambda**", "**✓**", "**✓**", "**✓**", "**✓**", "**5-seed unified protocol (RQ1–RQ4), ablation (IV-D), paired sig. (IV-E)**"],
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
        "**[Music4All-Onion](https://doi.org/10.5281/zenodo.15394646)** [8] (Zenodo v2 DOI "
        "[`10.5281/zenodo.15394646`](https://doi.org/10.5281/zenodo.15394646), CC BY 4.0): evaluated on RQ1, RQ3, RQ4, and hybrid "
        "ablation (5 seeds); artist-based RQ2 subgrouping did not run because `id_information.tsv.bz2` was not linked to final "
        "runs, whereas universal interaction-only taste is evaluated in Section IV-D. Contains 109,269 tracks (56,512 interacted), "
        "119,140 users, 252,984,396 events (2005–2020); `src/verify_splits.py` confirms the single `1970-01-01` record "
        "(`timestamp=3636`) lies strictly in `train`/`trainval` (0 cold items/inversions).",
    )
    add_bullet_p(
        doc,
        "**[LFM-BeyMS](https://doi.org/10.5281/zenodo.3784764)** [5], [6] (Zenodo concept DOI "
        "[`10.5281/zenodo.3784764`](https://doi.org/10.5281/zenodo.3784764) / version "
        "[`3784765`](https://doi.org/10.5281/zenodo.3784765), CC BY 4.0): evaluated on RQ1–RQ4 and hybrid ablation (5 seeds); "
        "4,148 users (2,074 mainstream, 2,074 beyond-mainstream), 1,084,922 tracks, 16,687,363 events (2005–2014 UTC). "
        "Pre-assigned `beyms.csv`/`ms.csv` labels are excluded from training/ranking.",
    )
    add_bullet_p(
        doc,
        "**[Yambda-50M](https://huggingface.co/datasets/yandex/yambda)** [3] (Hugging Face "
        "[`yandex/yambda`](https://huggingface.co/datasets/yandex/yambda), `flat/50m/listens.parquet`, Apache-2.0): evaluated on "
        "RQ1, RQ4, and content-free universal-taste ablation (5 seeds); 9,238 users, 877,168 tracks, 46,467,212 rows with relative "
        "timestamps in seconds (5-s granularity), ~300.9 days.",
    )
    add_body_p(
        doc,
        "Because Music4All-Onion and LFM-BeyMS derive from Last.fm crawls (LFM-2b, LFM-1b), comparing them represents "
        "sampling-period replication rather than independent platforms; user IDs are never merged. All three corpora exhibit "
        "strong long-tail skew: the top 1% (10%) of items capture 32.5% (74.4%) of training events in Yambda-50M, 14.1% "
        "(52.0%) in Music4All-Onion, and 16.2% (51.2%) in LFM-BeyMS, with pair counts reaching 60,863 in Music4All-Onion "
        "(median 2, mean 5.06), motivating frequency compression (RQ1) and temporal splits.",
    )
    add_body_p(
        doc,
        "**Four-Step Per-User Temporal Split:** Each user's events are sorted chronologically without deduplication: (1) last ~20% "
        "to `test`, (2) last ~10% of remainder to `val`, (3) iterative event-based `k=5` filtering strictly on `train`, (4) cold "
        "users/items removed from `val`/`test`. For final evaluation, raw `train+val` are merged (`trainval`), `k=5` is recomputed, "
        "and `test_final` is cleaned (Table II; verified in `docs/reports/verify_*.json`, 0 cold items/inversions; Fig. 2). All "
        "indices, artist maps, popularity vectors, scalers, and tertiles are fitted strictly per fit stage. Warm-start pruning "
        "removes 15.3% `val`, 18.9% `test`, and 16.5% `test_final` rows on LFM-BeyMS. Table III unifies the verified feature "
        "inventory across all three datasets.",
    )

    add_body_p(doc, "**Why split before filtering?** Each cutoff places the prediction target after the history available for that listener. Keeping repeated events preserves both the counts used to fit ALS and the overlap needed to evaluate replay. A track heard on both sides of the cutoff contributes to the repeat task but drops out of the discovery targets. The chronological constraint applies within each history, so listeners need not share a calendar cutoff.")
    add_body_p(doc, "The k=5 rule requires support in the history available at fitting time. Filtering the complete log first would let later plays determine which users and tracks survive in training. Removing an infrequent track can leave a listener below the threshold, and removing that listener can in turn reduce support for other tracks. We therefore repeat both checks until membership stabilizes. Repeating this procedure after adding validation events lets newly supported tracks enter the final catalog without consulting test plays.")
    add_ieee_table(
        doc,
        "TABLE II",
        "Verified Dataset Statistics After Train-Only `k=5` Filtering (`trainval` / `test_final`)",
        ["Dataset", "Users", "Items", "`trainval` Rows", "`test_final` Rows", "Sparsity"],
        [
            ["Music4All-Onion", "116,322", "56,387", "202,427,348", "50,537,415", "99.36%"],
            ["LFM-BeyMS", "4,148", "393,374", "12,316,779", "2,786,237", "99.77%"],
            ["Yambda-50M", "9,232", "311,822", "36,385,671", "8,847,758", "99.63%"],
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
            ["Music4All-Onion", "`user_id`, item_id, `timestamp`", "`int64`, dict-`str`, `int64`", "100.00%", "0 nulls (202.4M rows; 1 epoch-0 row in fit only)", "Core splits (RQ1, RQ3, RQ4, IV-D)"],
            ["Music4All-Onion", "`id_information.tsv.bz2` (`artist_id`)", "`string`", "Not linked", "Artist file not linked; universal taste used in IV-D", "Fit-only artist RQ2 (not run)"],
            ["Music4All-Onion", "`id_musicnn` / `id_mfcc_stats`", "Dense `float` (50d / 104d)", "99.998% / 100%", "1 / 0 missing catalog items (0 NaN rows)", "Dense content blocks (RQ3, IV-D)"],
            ["Music4All-Onion", "`id_genres_tf-idf`", "Sparse TF-IDF (685d)", "99.975%", "0 missing items; 14 zero-norm unusable rows", "Sparse content (RQ3, IV-D)"],
            ["Music4All-Onion", "`id_tags_tf-idf` (excluded RQ3)", "Sparse TF-IDF (178,108d)", "80.78%", "10,839 missing items (19.22%)", "Excluded RQ3 (high missingness)"],
            ["LFM-BeyMS", "`user_id`, item_id, `timestamp`", "`int64`, `int64`, `int64`", "100.00%", "0 nulls (12.3M rows; 0 cold items/users)", "Core splits (RQ1–RQ4, IV-D)"],
            ["LFM-BeyMS", "`events.csv` (`track_id`→`artist_id`)", "`int64`", "100.00%", "0 missing items (393,374/393,374)", "Fit-only τ_u, H_u (RQ2)"],
            ["LFM-BeyMS", "`acoustic_features_lfm_id.tsv` (11)", "Dense `float` (11d)", "99.995%", "181 partial-NaN, 18 unusable (3,595/3,471,884 [0.10%] full-file)", "Dense content (RQ3, IV-D)"],
            ["LFM-BeyMS", "`beyms.csv` / `ms.csv`", "Categorical (user)", "100.00%", "2,074 beyms / 2,074 ms (0 missing users)", "Descriptive only (no train/rank)"],
            ["Yambda-50M", "`listens.parquet` (`uid`, item_id, `ts`)", "`int64`, `int64`, rel. s (5-s gran.)", "100.00%", "0 nulls (36.4M rows; 311,822 items; ~300.9d)", "RQ1, RQ4, Univ. Taste Ablation (IV-D)"],
        ],
        col_widths_in=[0.95, 1.55, 1.10, 0.72, 1.63, 1.30],
        footnote="Verified verbatim from `docs/reports/dataset_feature_inventory.json` and `docs/reports/verify_*.json` (all 3 splits `passed=true`, 0 errors).",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "C. System Architecture and Numbered Formulations")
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
                "extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are excluded from the offline benchmark (future work).",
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
        "In RQ2 (Section IV-C), artist-based τ_u with β=0 is evaluated across fit-only τ_u tertiles on LFM-BeyMS (λ₁*=0.2). "
        "For uniform cross-dataset ablation across all three corpora (Section IV-D), `src/models/taste_extensions.py` "
        "computes interaction-only universal taste descriptors from fit play counts—item-popularity percentile "
        "`mean_pop_pct_u` ∈ [0, 1] (replacing τ_u), normalized item-level Shannon entropy Ĥ_u (β=0.5), and diagnostic tail/repeat "
        "ratios in Eq. (6) (where n_i^plays is item i's total fit play count):",
        indent=False,
    )
    add_omml_equation(doc, build_eq6(), 6)

    add_body_p(
        doc,
        "**(iii) Content-Enhanced CF (RQ3):** Dense blocks (LFM-BeyMS: 11 acoustic features; Music4All-Onion: `id_musicnn` 50d, "
        "`id_mfcc_stats` 104d) use fit-only `StandardScaler` (valid iff missing ratio < 0.5, imputed by fit mean) and block L2 "
        "normalization; sparse TF-IDF (`id_genres_tf-idf` 685d) uses row/block L2 normalization without centering (`src/models/content.py`). "
        "Concatenated unit vectors v_i form log-weighted user profiles p_u and hybrid scores in Eq. (7):",
        indent=False,
    )
    add_omml_equation(doc, build_eq7(), 7)
    add_body_p(
        doc,
        "Missing content falls back to normalized CF score for 0 < γ < 1; pure content (γ = 1.0) applies a two-tier key over eligible "
        "candidates (valid content first, missing sentinel −∞). In the Section IV-D ablation (UnifiedDiscoveryHybrid, "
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
        "backfilling shortfalls from the complementary pool and sorting by descending score_CF (ascending item_id tie-break). "
        "Two auxiliary software extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are unit-tested in `src/` but "
        "excluded from Section IV's offline benchmark (reserved for future work).",
        indent=False,
    )

    add_body_p(doc, "**Component contrasts.** The discovery ablation keeps the eligible tracks fixed so that each comparison concerns their order. In the artist model, ?_u measures agreement between personal and global artist rankings, while H_u measures how evenly the listener distributes plays across artists. Lower agreement increases the penalty on popular tracks. The interaction-only version uses the play-weighted mean popularity percentile of the tracks in the history, allowing the same calculation across catalogs with different artist metadata.")
    add_body_p(doc, "Two listeners can have similar mean popularity percentiles even when one concentrates plays on a few tracks and the other spreads them widely. Entropy modulation increases the penalty for the latter listener. Disabling modulation retains the underlying popularity adjustment, whereas disabling taste removes the entire penalty. This distinction separates the contribution of listening diversity from that of popularity preference.")
    add_body_p(doc, "The content weight ? controls how much the similarity between a track and the listener?s content profile contributes to the score. Setting it to zero leaves the collaborative ranking subject to the same taste adjustment. This comparison tests whether descriptors add information for tracks that already have interaction histories.")
    add_body_p(doc, "**Separate replay experiment.** Changing ? alters which tracks can occupy the list. A previously heard track can take a reserved slot even when it would be excluded from every discovery variant. We therefore vary the quota separately and evaluate against a target set that includes repeats. Comparing accuracy alongside the discovery share shows how many positions remain available for unfamiliar tracks.")
    add_subsection_heading(doc, "D. Baselines and Offline Evaluation Metrics")
    add_body_p(
        doc,
        "We compare against five baselines (`src/models/baselines.py`): Random, Popularity (global fit play count), ItemKNN "
        "(sparse batched cosine/BM25), ALS-Binary (shared with RQ1), and `Personal Frequency` (RQ4 only). For active users "
        "U_eval = {u ∈ U_fit : |G_u| > 0} (m = min(K, |C_u|)), `src/metrics.py` computes macro-averaged accuracy in Eq. (9):",
        indent=False,
    )
    add_omml_equation(doc, build_eq10(), 9)
    add_body_p(doc, "and three uniform beyond-accuracy metrics plus RQ4 discovery proportion in Eq. (10):", indent=False)
    add_omml_equation(doc, build_eq11(), 10)

    # ==================== SECTION IV ====================
    add_section_heading(doc, "IV. Experimental Setup and Results")
    add_subsection_heading(doc, "A. Evaluation Protocol and Frozen Experimental Setup")
    add_body_p(doc, "Following Section III (Fig. 2), we tuned on validation only and evaluated five seeds on test_final under the frozen protocol (103 automated tests passed locally).")
    add_ieee_figure(
        doc,
        fig2_png,
        width_in=3.45,
        caption="**Fig. 2.** Per-user chronological split protocol: (a) schematic illustration (not real data) of per-user "
                "temporal train/validation/test partitioning; (b) actual post-filtering tuning-split event ratios from "
                "`docs/reports/verify_*.json`.",
    )

    add_subsection_heading(doc, "B. RQ1 Frequency Weighting and Baseline Results")
    add_body_p(doc, "ItemKNN led Recall@10 everywhere and narrowly led NDCG@10 on Music4All-Onion before rounding (Table IV, Fig. 3). ALS-Log also exceeded ALS-Raw in mean NDCG@20 across corpora.")
    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE IV",
        "RQ1 Five-Seed Means on test_final (Full-Catalog Ranking, K=10, Seeds [42, 123, 2026, 7, 999], ↓ lower is better)",
        ["Dataset", "N_users", "Model", "NDCG@10 ↑", "Recall@10 ↑", "AvgNormPop@10 ↓", "Cov@10 ↑"],
        rq1_rows,
        col_widths_in=[1.05, 0.65, 1.00, 1.05, 1.05, 1.50, 0.95],
        footnote="Bold marks the best unrounded mean per dataset. Only ItemKNN wins NDCG@10 on Music4All. Max std: NDCG 0.0008, Recall 0.0002, AvgNormPop 0.0010, Cov 0.0007. Full results: supplementary_material_v1.0/results/.",
        font_size=8.0,
        group_rules_only=True,
        keep_together=True,
        merge_cols=(0, 1),
        col_alignments=[
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.LEFT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
            WD_ALIGN_PARAGRAPH.RIGHT,
        ],
    )
    add_ieee_figure(
        doc,
        fig3_png,
        width_in=7.20,
        caption="**Fig. 3.** (RQ1) Five-seed `NDCG@10` (top, best highlighted in green) and `AvgNormPop@10` (bottom) across "
                "LFM-BeyMS, Yambda-50M, and Music4All-Onion.",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "C. RQ2–RQ4 Taste, Content, and Repeat-vs-Discovery Results")
    add_body_p(doc, "Fig. 4 shows small accuracy changes from taste and content reranking. Increasing the repeat quota raised NDCG@10 as discovery fell.")
    switch_columns(doc, 1)
    add_ieee_figure(
        doc,
        fig4_png,
        width_in=7.20,
        caption="**Fig. 4.** (a) RQ4 repeat-vs-discovery trade-off (`NDCG@10` solid, `DiscoveryProp@10` dashed) across δ quotas "
                "and PersonalFreq; (b) RQ2 (Taste-Aware) and RQ3 (ContentHybrid) vs. base ALS (`NDCG@10` and "
                "`AvgNormPop@10`) across all three corpora (5 seeds).",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "D. Leave-One-Out Component Ablation")
    add_body_p(doc, "Fig. 5 holds candidates and validation settings fixed and uses interaction-based taste throughout. Yambda-50M lacks content, so removing entropy leaves taste alone. Entropy further reduced popularity on every corpus.")
    switch_columns(doc, 1)
    add_ieee_figure(
        doc, FIGURES_DIR / "fig_ablation.png", width_in=7.16,
        caption="**Fig. 5.** Discovery ablation. Points show variant means minus the full hybrid mean. Bars show each variant’s across-seed standard deviation. Missing variants are marked n/a. Full numerical tables are in supplementary_material_v1.0/results/.",
    )
    switch_columns(doc, 2)

    add_subsection_heading(doc, "E. Paired User-Level Statistical Significance")
    add_body_p(doc, "Fig. 6 reports paired tests on five-seed user means. Across all corpora, δ=1.0 versus δ=0 nearly eliminated discovery (r = −1.000). PersonalFreq further improved NDCG@10 over δ=1.0 with identical discovery (Δ = 0, r = 0, Holm p = 1).")
    switch_columns(doc, 1)
    add_ieee_figure(
        doc, FIGURES_DIR / "fig_significance.png", width_in=7.16,
        caption="**Fig. 6.** Paired mean differences with 95% bootstrap intervals. † marks disagreement between the interval and the Holm-adjusted Wilcoxon test. The last column gives rank-biserial r. Full numerical tables are in supplementary_material_v1.0/results/.",
    )
    switch_columns(doc, 2)

    # ==================== SECTION V ====================
    add_section_heading(doc, "V. Discussion")

    add_subsection_heading(doc, "A. Interpretation of Findings (RQ1–RQ4 and Ablation)")
    add_bullet_p(doc, "**RQ1.** ALS-Log outscored ALS-Raw on mean NDCG@10 but stayed close to ALS-Binary. On Music4All-Onion, ALS-Raw beat ALS-Log on recall.")
    add_bullet_p(doc, "**RQ2.** Artist-based reranking reduced popularity on LFM-BeyMS at stable NDCG. Low-τ_u users had lower NDCG and higher recall than high-τ_u users. Missing subgroup baselines preclude claims of gap reduction.")
    add_bullet_p(doc, "**RQ3.** Pure content performed poorly. Adding content to CF modestly reduced popularity with negligible ranking gains in the warm catalog.")
    add_bullet_p(doc, "**RQ4.** PersonalFreq ranked held-out plays best. On Music4All-Onion, unconstrained ranking beat δ=0.7 on both accuracy and discovery, ruling out a strict Pareto frontier.")
    add_bullet_p(doc, "**Ablation.** Retain the hybrid for modest popularity reductions and coverage gains only. Large |r| reflects consistent direction across users even when absolute shifts are tiny.")
    add_subsection_heading(doc, "B. Preliminary (v0.3) vs. Final (v1.0) Reading")
    add_body_p(doc, "The final five-seed Music4All-Onion runs put ItemKNN just ahead of ALS-Log. Holm correction narrowed the v0.3 claim of an ALS-Log advantage over ALS-Raw to Yambda-50M for NDCG@10. Ablation removed the basis for claiming a hybrid accuracy gain.")
    add_subsection_heading(doc, "C. Unexpected Results and Beyond Accuracy")
    add_body_p(doc, "Which effects were large enough to matter? Repeat gains came at the cost of discovery. On LFM-BeyMS, ItemKNN substantially reduced popularity while improving coverage and NDCG over ALS-Binary. Hybrid popularity reductions were significant but small.")
    add_subsection_heading(doc, "D. Limitations and Threats to Validity")
    add_bullet_p(doc, "**Exposure.** Missing plays may reflect non-exposure (MNAR). ALS treats them as low-confidence negatives. Offline metrics measure agreement with logged plays. RQ4 ignores sequence.")
    add_bullet_p(doc, "**Data.** Acoustic imputation and CF fallback, missing tags, and shared Last.fm origins limit generalization. Unlinked Music4All-Onion artists restrict artist subgroups to LFM-BeyMS.")
    add_bullet_p(doc, "**Protocol.** Per-user cutoffs, warm-start pruning and separate Music4All-Onion hardware limit comparability. Standard deviations capture seed variation only.")
    add_bullet_p(doc, "**Taste coverage.** The universal_mean_pop_pct_u profile omits artist identity. Yambda-50M supports this ablation but lacks the artist-based taste and content conditions.")
    add_bullet_p(doc, "**Offline scope.** Without online tests or user studies, repeat gains cannot establish better completion, satisfaction or perceived diversity.")
    # ==================== SECTION VI ====================
    add_section_heading(doc, "VI. Conclusion")
    add_body_p(
        doc,
        "Under one leakage-free 5-seed full-catalog protocol across LFM-BeyMS, Yambda-50M, and Music4All-Onion: "
        "**(RQ1)** ALS-Log attains higher mean `NDCG@10` than ALS-Raw across all three corpora (0.0807 vs. 0.0785, 0.1419 "
        "vs. 0.1372, 0.0933 vs. 0.0920; Holm-significant only on Yambda-50M, p_holm < 0.001), matches ALS-Binary on two "
        "corpora, and matches ItemKNN on Music4All-Onion only at four decimal places. ItemKNN leads by 0.000007 (p_holm < 0.001) and also leads `Recall@10` everywhere and `NDCG@10` on "
        "LFM-BeyMS (0.0880, p_holm = 0.003). **(RQ2)** Artist-based taste reranking on LFM-BeyMS lowers `AvgNormPop@10` "
        "(0.7452 → 0.7273) without `NDCG@10` loss (0.0810 vs. 0.0806), and three-dataset ablation of universal taste and entropy "
        "modulation (β=0.5) preserves accuracy while significantly—though modestly—reducing popularity (Δ ∈ [-0.0149, -0.0025], "
        "p_holm < 0.001). **(RQ3)** Warm-catalog content hybrids match base CF (0.0803 vs. 0.0806 on LFM-BeyMS; 0.0933 vs. "
        "0.0933 on Music4All-Onion) whereas pure content is weak (0.0025–0.0148), indicating content acts mainly as a mild "
        "popularity-reducing tie-breaker. **(RQ4)** Raising repeat quota δ monotonically lifts offline `NDCG@10` (p_holm < 0.001) "
        "and PersonalFreq reaches 0.4723–0.6267, but only at near-zero discovery (`DiscProp@10` <= 0.0179). All findings are "
        "offline, and artist subgroups cover LFM-BeyMS only. **Future work** follows from these findings: hybridize ItemKNN "
        "with ALS given their Recall/NDCG split, evaluate ALS subgroup baselines for RQ2, learn per-user repeat quotas to "
        "balance accuracy and discovery, and adopt exposure-aware or online evaluation with play-completion signals.",
    )

    # ==================== CREDiT, AI USAGE, REFERENCES ====================
    add_section_heading(doc, "Author Contributions (CRediT)")
    add_body_p(
        doc,
        "**Merve Selçuk:** Conceptualization, Data curation, Investigation, Validation, Writing – review & editing. "
        "**Abdullah Avcı:** Conceptualization, Methodology, Software, Validation, Formal analysis, Visualization, "
        "Writing – original draft, Writing – review & editing, Project administration. "
        "**Aslıgül Tercüman:** Conceptualization, Investigation, Validation, Writing – original draft, "
        "Writing – review & editing.",
        indent=False,
    )

    add_section_heading(doc, "AI Usage Statement")
    add_body_p(
        doc,
        "Following ChatGPT (v0.1) and Claude Code (v0.2), Claude Code (Claude Opus 5.5) coordinated v1.0 on Avcı's computer and integrated team branches. Selçuk ran LFM-BeyMS and Yambda-50M with Claude Code. Tercüman ran Music4All-Onion experiments and reviewed writing with her own AI assistant. Antigravity used Gemini 4 Carbon for coordination, Gemini 4 Hydrogen for tables and figures, and Gemini 4 Neon for text and layout. OpenAI Codex CLI (GPT-6.3 Astra) verified JSON-derived numbers and edited the report. The authors reviewed interpretations and conclusions and take full responsibility for all content.",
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
