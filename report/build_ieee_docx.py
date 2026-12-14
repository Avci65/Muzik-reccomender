"""Build the IEEE two-column Word (.docx) version of the I2RS Group A v0.3 report
(`report/I2RS_2627F_GroupA_v03_DRAFT.docx`) with:
  1. Native Microsoft Word OMML (<m:oMath>) equations for all 11 numbered formulas (1)-(11),
  2. Clickable inline paper citations [1]-[10], clickable dataset/DOI links, and subtle
     Consolas inline code shading,
  3. High-resolution layered System Architecture Pipeline diagram (600-DPI PNG + SVG).

Mirrors `report/v03_IEEE_REPORT_DRAFT.tex` 1-to-1 using verified numbers from
`docs/reports/dataset_feature_inventory.json`, `docs/reports/verify_*.json`, and
`docs/reports/t011_summaries/<dataset>/summary_mean_std.json`.

Usage:
    python report/build_ieee_docx.py
"""

from __future__ import annotations

import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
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
DOCX_PATH = REPORT_DIR / "I2RS_2627F_GroupA_v03_DRAFT.docx"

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
         ["202.4M trainval", "RQ1, RQ3, RQ4"], "#FFFFFF", "#059669", "#059669",
         badge="3 seeds (v0.3)", badge_fc="#D1FAE5", badge_tc="#065F46")
    card(0.14, 1.48, 1.72, 1.08, "LFM-BeyMS",
         ["12.3M trainval", "RQ1–RQ4 + Acoustic"], "#FFFFFF", "#0284C7", "#0284C7",
         badge="5 seeds (full)", badge_fc="#E0F2FE", badge_tc="#075985")
    card(0.14, 0.24, 1.72, 1.08, "Yambda-50M",
         ["36.4M (~300.9d, 5s)", "RQ1, RQ4"], "#FFFFFF", "#EA580C", "#EA580C",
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
         ["LFM-BeyMS (β=0)", "Univ./β>0 (v1.0)"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="λ1*=0.2, tertiles", badge_fc="#CCFBF1", badge_tc="#115E59")
    card(6.20, 1.48, 2.06, 1.08, "(RQ3) Content CF",
         ["Dense + TF-IDF", "content.py"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="γ blend + fallback", badge_fc="#CCFBF1", badge_tc="#115E59")
    card(6.20, 0.24, 2.06, 1.08, "(RQ4) Repeat/Disc.",
         ["Per-K δ-quota", "repeat_discovery.py"], "#FFFFFF", "#0D9488", "#0D9488",
         badge="Full-warm Pareto", badge_fc="#CCFBF1", badge_tc="#115E59")

    # --- STAGE 5: Dual Track (v1.0 KB+Engine vs Offline Evaluator) ---
    card(8.60, 2.34, 1.28, 1.46, "MusicKB",
         ["External meta", "Relaxation", "(No loader)"], "#FFFFFF", "#D97706", "#D97706",
         badge="Impl. (v1.0)", badge_fc="#FEF3C7", badge_tc="#92400E")
    card(9.98, 2.34, 1.28, 1.46, "Weighted Eng.",
         ["Calib. Priors", "Weighted score", "No ID Merge"], "#FFFFFF", "#7E22CE", "#7E22CE",
         badge="Impl. (v1.0)", badge_fc="#FEE2E2", badge_tc="#991B1B")
    card(8.60, 0.26, 2.66, 1.68, "Offline Evaluator (RQ1–RQ4)",
         ["Full-Catalog Batched (K=10, 20)", "Recall, NDCG + Pop, Cov, SelfInfo", "5s LFM/Yambda | 3s M4A"],
         "#FFFFFF", "#1D4ED8", "#1D4ED8",
         badge="76/76 tests | Per-RQ eval", badge_fc="#DBEAFE", badge_tc="#1E40AF")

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
    r"\b(c|p|r|H|τ|x|y|v|n|q|I|A|C|G|R|D|U|L|Ĥ|score)_(ui|u|v|i|fit|eval|b|CF|0\.80)(?:\^(\(K\)|disc|full|fit|eval|plays))?"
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
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        if keep_together:
            p.paragraph_format.keep_with_next = True
        add_rich_runs(p, f"**{h}**", base_size=font_size, mono_size=font_size - 0.5, enable_cite_links=False)
    if keep_together:
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        tbl.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))

    for r_idx, row_vals in enumerate(rows, start=1):
        if keep_together:
            tbl.rows[r_idx]._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for c_idx, val in enumerate(row_vals):
            cell = tbl.rows[r_idx].cells[c_idx]
            if col_widths_in:
                cell.width = Inches(col_widths_in[c_idx])
            set_cell_margins(cell, top=pad_v, bottom=pad_v, left=40, right=40)
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if c_idx >= 2 else WD_ALIGN_PARAGRAPH.LEFT
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.01
            if keep_together and r_idx < total_rows - 1:
                p.paragraph_format.keep_with_next = True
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
# 5. Main Document Assembly
# ---------------------------------------------------------------------------
def build_docx() -> Path:
    fig1_png, _ = render_fig1_pipeline()
    fig2_png = FIGURES_DIR / "fig_rq1_accuracy_pop.png"
    fig3_png = FIGURES_DIR / "fig_rq2_subgroups.png"
    fig4_png = FIGURES_DIR / "fig_rq4_pareto.png"
    for fp in (fig1_png, fig2_png, fig3_png, fig4_png):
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

    # Separate IEEE author blocks (3-column borderless table)
    auth_tbl = doc.add_table(rows=1, cols=3)
    auth_tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    auth_tbl.autofit = False
    auth_tbl._tbl.tblPr.append(parse_xml(
        f'<w:tblBorders {nsdecls("w")}>'
        '  <w:top w:val="none"/><w:bottom w:val="none"/>'
        '  <w:left w:val="none"/><w:right w:val="none"/>'
        '  <w:insideH w:val="none"/><w:insideV w:val="none"/>'
        '</w:tblBorders>'
    ))
    authors_meta = [
        ("Merve Selçuk", "Student No: 152120211116", "selcukmerve392@gmail.com"),
        ("Abdullah Avcı", "Student No: 152120191104", "avci65652@gmail.com"),
        ("Aslıgül Tercüman", "Student No: 152120231104", "asligultercumann@gmail.com"),
    ]
    for c_idx, (name, aff, email) in enumerate(authors_meta):
        cell = auth_tbl.rows[0].cells[c_idx]
        cell.width = Inches(2.40)
        set_cell_margins(cell, top=20, bottom=40, left=40, right=40)
        p_n = cell.paragraphs[0]
        p_n.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_n.paragraph_format.space_before = Pt(0)
        p_n.paragraph_format.space_after = Pt(1.5)
        rn = p_n.add_run(name)
        rn.font.name = "Times New Roman"
        rn.font.size = Pt(11)
        p_a = cell.add_paragraph()
        p_a.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_a.paragraph_format.space_before = Pt(0)
        p_a.paragraph_format.space_after = Pt(1)
        ra_run = p_a.add_run(aff)
        ra_run.font.name = "Times New Roman"
        ra_run.font.size = Pt(9.0)
        ra_run.italic = True
        p_e = cell.add_paragraph()
        p_e.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p_e.paragraph_format.space_before = Pt(0)
        p_e.paragraph_format.space_after = Pt(4)
        re_run = p_e.add_run(email)
        re_run.font.name = "Times New Roman"
        re_run.font.size = Pt(8.5)

    # --- Switch to 2-column IEEE body ---
    switch_columns(doc, 2)

    # Abstract & Index Terms
    p_abs = doc.add_paragraph()
    p_abs.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_abs.paragraph_format.space_after = Pt(4)
    p_abs.paragraph_format.line_spacing = 1.06
    add_rich_runs(
        p_abs,
        "<i>**Abstract**</i>—**Implicit music logs record play counts rather than explicit ratings, making listening frequency, "
        "taste, content, and repeat consumption hard to model together. We present a comparative multi-dataset study across Music4All-Onion, LFM-BeyMS, and Yambda-50M "
        "under a leakage-free, train-only 5-core temporal split and a frozen full-catalog protocol. We evaluate (i) implicit "
        "ALS frequency weighting (binary, raw, logarithmic), (ii) taste-aware popularity reranking on LFM-BeyMS, (iii) "
        "block-normalized content-enhanced collaborative filtering, and (iv) non-sequential repeat-versus-discovery quota "
        "control; universal taste features, entropy-modulated reranking (β>0), a metadata knowledge base, and a weighted "
        "hybrid engine are implemented with evaluation deferred to v1.0. On final test splits (5 seeds LFM-BeyMS/Yambda-50M; "
        "3 seeds Music4All-Onion, NDCG@10/Recall@10 std ≤ 0.0002), logarithmic ALS outperforms raw ALS on NDCG@10 (0.0807 vs. "
        "0.0785; 0.1419 vs. 0.1372; 0.0932 vs. 0.0919), stays within one std of binary ALS on LFM-BeyMS (0.0807 vs. 0.0806), "
        "and is only marginally above it on Yambda-50M (0.1419 vs. 0.1416). On LFM-BeyMS, taste-aware reranking (λ₁*=0.2) "
        "lowers popularity bias (0.7452 to 0.7273) without loss in NDCG@10 (0.0810 vs. 0.0806, within one std), content "
        "hybridization matches CF (γ*∈{0.1,0.2}), and repeat quotas trace smooth accuracy–novelty Pareto frontiers across all three corpora.**",
        base_size=9.0, mono_size=8.0,
    )

    p_kw = doc.add_paragraph()
    p_kw.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p_kw.paragraph_format.space_after = Pt(6)
    add_rich_runs(
        p_kw,
        "<i>**Index Terms**</i>—**music recommendation, implicit feedback, listening frequency, taste diversity, mainstreaminess, "
        "knowledge base, hybrid recommender, repeat consumption.**",
        base_size=9.0,
    )

    # ==================== SECTION I ====================
    add_section_heading(doc, "I. Introduction")
    add_body_p(
        doc,
        "Music streaming services log millions of implicit plays daily, yet collaborative filtering (CF) often collapses repeats "
        "into binary presence or treats raw counts as ratings, while equating unplayed tracks with dislike. Unlike movie platforms "
        "with explicit ratings, Last.fm and Yandex Music rely almost exclusively on implicit logs, hurting beyond-mainstream "
        "listeners and overlooking deliberate re-consumption.",
    )
    add_body_p(
        doc,
        "Prior work examines these factors separately on single corpora (Section II). We study frequency weighting, taste-aware "
        "ranking, content-enhanced CF, and repeat-versus-discovery control under one shared, leakage-free protocol across three "
        "datasets as a comparative architectural study.",
    )

    add_subsection_heading(doc, "Research Questions")
    add_bullet_p(doc, "**RQ1 (Frequency Weighting):** How does frequency weighting (`binary`, `raw`, `log`) affect Top-K recommendation quality?")
    add_bullet_p(doc, "**RQ2 (Taste-Aware Ranking):** How does taste-aware ranking affect accuracy and popularity alignment across user groups defined by diversity (H_u) and mainstreaminess (τ_u)?")
    add_bullet_p(doc, "**RQ3 (Content Features):** What additional benefit do musical content features provide over CF, and how consistent are the findings across datasets?")
    add_bullet_p(doc, "**RQ4 (Repeat vs. Discovery):** How does retaining frequently replayed tracks, rather than recommending exclusively novel items, affect offline Top-K accuracy and novelty?")

    add_subsection_heading(doc, "Contributions")
    add_bullet_p(
        doc,
        "**Leakage-Free Multi-Dataset Protocol (RQ1–RQ4):** A frozen protocol enforcing train-only `k=5` filtering, full-catalog "
        "batched ranking, 12-trial validation budgets, multi-seed `test_final` evaluation (5 seeds LFM-BeyMS/Yambda-50M; 3 seeds "
        "Music4All-Onion, `[7, 999]` in v1.0), and uniform accuracy plus beyond-accuracy metrics.",
    )
    add_bullet_p(
        doc,
        "**Taste Modeling (RQ2):** Kendall-τ_b mainstreaminess and Shannon-entropy subgroup evaluation on `LFM-BeyMS`; "
        "interaction-only universal taste and entropy-modulated reranking (β>0) are implemented with evaluation deferred to v1.0.",
    )
    add_bullet_p(
        doc,
        "**Content Hybridization & KB (RQ3):** Block-normalized dense acoustic and sparse TF-IDF hybridization; a constraint-based "
        "`MusicKnowledgeBase` is implemented with evaluation deferred to v1.0.",
    )
    add_bullet_p(
        doc,
        "**Repeat-vs-Discovery & Weighted Engine (RQ4):** Non-sequential δ-quota Pareto control across all corpora; a weighted "
        "hybrid `MultiDatasetHybridEngine` (no user-ID merge) is implemented with evaluation deferred to v1.0.",
    )
    add_body_p(
        doc,
        "The remainder of this paper is organized as follows: Section II reviews related work; Section III details the datasets, "
        "verified feature inventory, and system methodology; Section IV presents the frozen experimental setup and multi-seed "
        "results across all three corpora; Section V discusses findings, threats to validity, and the v1.0 roadmap; and "
        "Section VI concludes the paper.",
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
        "we use only its `flat/50m` `listens` split for RQ1/RQ4 generalization, keeping richer behavioral signals as an optional future extension.",
    )

    add_subsection_heading(doc, "B. Taste Diversity and Mainstreaminess (RQ2)")
    add_body_p(
        doc,
        "Schedl and Hauger [4] propose user-level diversity, mainstreaminess, and novelty descriptors evaluated over ~200M Last.fm "
        "events, demonstrating gains when integrated into hybrid recommenders. Kowald et al. [5] construct "
        "[`LFM-BeyMS`](https://doi.org/10.5281/zenodo.3784764) from `LFM-1b` [6] using rank correlation between user and global "
        "artist distributions, showing that standard CF algorithms perform significantly worse for beyond-mainstream users and that "
        "acoustic 'openness' differs from within-cluster diversity. Following [5], we compute artist-based Kendall's τ_b and "
        "Shannon entropy H_u strictly from training histories to prevent leakage, and further introduce universal interaction-only "
        "taste descriptors for datasets lacking artist IDs.",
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
        "Table I positions our study against prior work under one frozen protocol across two Last.fm periods (`Music4All-Onion`, "
        "`LFM-BeyMS`) plus `Yambda-50M`. Universal taste, entropy modulation (β>0), `MusicKnowledgeBase`, and the weighted hybrid "
        "`MultiDatasetHybridEngine` are implemented; their evaluation is deferred to v1.0.",
    )

    # Full-width TABLE I (Key Metrics removed for compact 8-page budget)
    switch_columns(doc, 1)
    add_ieee_table(
        doc,
        "TABLE I",
        "Comparison of Related Music Recommendation Studies and This Study",
        ["Study", "Dataset(s)", "Freq.", "Taste/Pop.", "Content/KB", "Repeat", "Difference in Our Study"],
        [
            ["Hu et al. [1]", "TV implicit logs", "✓", "—", "—", "—", "Compares `binary`/`raw`/`log` ALS in music (RQ1)"],
            ["Sánchez-Moreno [2]", "Last.fm", "✓", "—", "—", "—", "Full-catalog Top-K + beyond-accuracy (RQ1)"],
            ["Schedl & Hauger [4]", "Last.fm (~200M)", "—", "✓", "—", "—", "Fit-only τ_b, H_u tertiles (univ./β>0 v1.0)"],
            ["Kowald et al. [5]", "LFM-BeyMS", "—", "✓", "Acoustic", "—", "Top-K ranking, fit-only tertiles, RQ2–RQ4"],
            ["Moscati et al. [8]", "Music4All-Onion", "—", "—", "Multi-layer", "—", "LFM-BeyMS acoustic replication (+KB impl., v1.0)"],
            ["Tamm et al. [9]", "Yambda-50M, M4A", "—", "—", "Artist cold", "—", "Warm-item hybrids + repeat/taste (RQ1–RQ4)"],
            ["Tran et al. [10]", "Last.fm, Deezer", "—", "—", "—", "Session", "Non-sequential δ-quota Pareto trade-off (RQ4)"],
            ["**This Study**", "**M4A, LFM, Yambda**", "**✓**", "**✓**", "**✓ (KB v1.0)**", "**✓**", "**Multi-seed protocol (5s LFM/Yambda, 3s M4A); univ. taste, β>0, KB & weighted engine impl., eval. deferred to v1.0**"],
        ],
        col_widths_in=[1.10, 1.10, 0.40, 0.62, 0.72, 0.50, 2.81],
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
        "**[`Music4All-Onion`](https://doi.org/10.5281/zenodo.15394646)** [8] (Zenodo v2 DOI "
        "[`10.5281/zenodo.15394646`](https://doi.org/10.5281/zenodo.15394646), CC BY 4.0): evaluated on RQ1, RQ3, and RQ4 (3 seeds); "
        "RQ2 did not run because `id_information.tsv.bz2` was not linked to v0.3 runs, and no demo was built. Contains 109,269 tracks "
        "(56,512 interacted), 119,140 users, 252,984,396 events (2005–2020); `src/verify_splits.py` confirms the single `1970-01-01` "
        "record (`timestamp=3636`) lies strictly in `train`/`trainval` (0 cold items/inversions).",
    )
    add_bullet_p(
        doc,
        "**[`LFM-BeyMS`](https://doi.org/10.5281/zenodo.3784764)** [5], [6] (Zenodo concept DOI "
        "[`10.5281/zenodo.3784764`](https://doi.org/10.5281/zenodo.3784764) / version "
        "[`3784765`](https://doi.org/10.5281/zenodo.3784765), CC BY 4.0): evaluated on RQ1–RQ4 (5 seeds, "
        "`datasets.lfm_beyms.rqs.rq4: true`); 4,148 users (2,074 mainstream, 2,074 beyond-mainstream), 1,084,922 tracks, "
        "16,687,363 events (2005–2014 UTC). Pre-assigned `beyms.csv`/`ms.csv` labels are excluded from training/ranking.",
    )
    add_bullet_p(
        doc,
        "**[`Yambda-50M`](https://huggingface.co/datasets/yandex/yambda)** [3] (Hugging Face "
        "[`yandex/yambda`](https://huggingface.co/datasets/yandex/yambda), `flat/50m/listens.parquet`, Apache-2.0): evaluated on "
        "RQ1 and RQ4 (5 seeds); 9,238 users, 877,168 tracks, 46,467,212 rows with relative timestamps in seconds (5-s granularity), ~300.9 days.",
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
            ["`Music4All-Onion`", "`id_information.tsv.bz2` (`artist_id`)", "`string`", "Deferred to v1.0", "Artist file not linked in v0.3 (RQ2 on M4A deferred)", "Fit-only τ_u, H_u (RQ2), KB"],
            ["`Music4All-Onion`", "`id_musicnn` / `id_mfcc_stats`", "Dense `float` (50d / 104d)", "99.998% / 100%", "1 / 0 missing catalog items (0 NaN rows)", "Dense content blocks (RQ3)"],
            ["`Music4All-Onion`", "`id_genres_tf-idf`", "Sparse TF-IDF (685d)", "99.975%", "0 missing items; 14 zero-norm unusable rows", "Sparse content (RQ3), KB genres"],
            ["`Music4All-Onion`", "`id_tags_tf-idf` (excluded RQ3)", "Sparse TF-IDF (178,108d)", "80.78%", "10,839 missing items (19.22%)", "Excluded RQ3; optional KB tags"],
            ["`LFM-BeyMS`", "`user_id`, `item_id`, `timestamp`", "`int64`, `int64`, `int64`", "100.00%", "0 nulls (12.3M rows; 0 cold items/users)", "Core splits (RQ1–RQ4)"],
            ["`LFM-BeyMS`", "`events.csv` (`track_id`→`artist_id`)", "`int64`", "100.00%", "0 missing items (393,374/393,374)", "Fit-only τ_u, H_u (RQ2), KB"],
            ["`LFM-BeyMS`", "`acoustic_features_lfm_id.tsv` (11)", "Dense `float` (11d)", "99.995%", "181 partial-NaN, 18 unusable (3,595 full-file)", "Dense content (RQ3), KB mood/tempo"],
            ["`LFM-BeyMS`", "`beyms.csv` / `ms.csv`", "Categorical (user)", "100.00%", "2,074 beyms / 2,074 ms (0 missing users)", "Descriptive only (no train/rank)"],
            ["`Yambda-50M`", "`listens.parquet` (`uid`, `item_id`, `ts`)", "`int64`, `int64`, rel. s (5-s gran.)", "100.00%", "0 nulls (36.4M rows; 311,822 items; ~300.9d)", "RQ1, RQ4 (univ. taste/engine impl., eval. v1.0)"],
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
        "Fig. 1 illustrates the five-stage layered architecture with explicit `(RQ1)`–`(RQ4)` mapping, leakage-free data pipe, "
        "`MusicKnowledgeBase`, and unified `MultiDatasetHybridEngine`. Every numbered equation below is implemented as a native "
        "equation matching `src/` 1-to-1 (verified in `report/EQUATION_AND_CITATION_AUDIT.md`).",
    )

    # Full-width Fig. 1 (600-DPI PNG; vector SVG also saved in report/figures/)
    switch_columns(doc, 1)
    add_ieee_figure(
        doc,
        fig1_png,
        width_in=7.20,
        caption="**Fig. 1.** Five-stage layered pipeline architecture linking all three corpora (`Music4All-Onion`, `LFM-BeyMS`, "
                "`Yambda-50M`) through the leakage-free temporal split & CSR pipe into `(RQ1)`–`(RQ4)` modules, `MusicKnowledgeBase`, "
                "`MultiDatasetHybridEngine` (no cross-dataset user-ID merge), and the independent multi-seed offline evaluator.",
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
        "In v0.3, only β=0 is evaluated (on `LFM-BeyMS`, λ₁*=0.2), with H_u stratifying fit-only tertiles; β>0 and "
        "interaction-only universal taste (`src/models/taste_extensions.py`, Eq. (6), where n_i^plays is item i's total fit play "
        "count) are implemented with evaluation deferred to v1.0:",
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
        "candidates (valid content first, missing sentinel −∞).",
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
        "**(v) Knowledge Base and Weighted Hybrid Engine (v1.0):** `MusicKnowledgeBase` (`src/knowledge_base.py`) accepts item "
        "metadata as an external parameter (no dataset file loader is implemented yet) and supports deterministic `KBConstraints` "
        "relaxation (artist exclusions never relaxed). `MultiDatasetHybridEngine` (`src/models/multi_engine.py`) is a weighted "
        "hybrid (distinct from `mixed_hybrid_round_robin`) whose score combines the taste (Eq. 5) and content (Eq. 7) terms in "
        "the same linear form using `DatasetCalibrationPrior` records without user-ID merging. Neither module was run on real "
        "data nor deployed as a demo in v0.3; evaluation is deferred to v1.0.",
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
    add_subsection_heading(doc, "A. Frozen v0.3 Experimental Setup")
    add_body_p(doc, "All experiments follow `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) via `src/run_experiment.py`:", indent=False)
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
        "**Multi-Seed Final Evaluation (`trainval` → `test_final`):** `LFM-BeyMS` and `Yambda-50M` run 5 seeds `[42, 123, 2026, 7, 999]`; "
        "`Music4All-Onion` runs 3 seeds `[42, 123, 2026]` (`NDCG@10`/`Recall@10` std ≤ 0.0002) due to 202.4M-event CPU/RAM cost, "
        "with `[7, 999]` and RQ2 deferred to `v1.0`. Final runs: Python 3.10.11, `implicit` 0.7.3, NumPy 2.2.6, SciPy 1.15.3, "
        "pandas 2.3.3, scikit-learn 1.7.2. All runs used an AMD Ryzen 7 5800H CPU with 16 GB RAM under Windows 11 (no GPU).",
    )
    add_bullet_p(
        doc,
        "**Reproducibility:** Batched full-catalog ranking (`eval_batch_size=256`, 512 MiB cap) writes 21-field `runs/<run_id>/` "
        "manifests (summaries in `docs/reports/t011_summaries/`); 76/76 unit/E2E tests pass.",
    )

    add_subsection_heading(doc, "B. Multi-Seed Results (All 3 Datasets Verified)")
    add_body_p(
        doc,
        "Tables IV–V and Figs. 2–3 report verified `test_final` results (K=10; K=20 archived in `docs/reports/t011_summaries/`): "
        "5 seeds on `LFM-BeyMS` (RQ1–RQ4) and `Yambda-50M` (RQ1, RQ4), and 3 seeds on `Music4All-Onion` (RQ1, RQ3, RQ4). "
        "RQ2/Taste-Aware results cover `LFM-BeyMS` only. At K=20, ALS-Log remains above ALS-Raw in NDCG@20 on LFM-BeyMS, Yambda-50M and Music4All-Onion (0.0749/0.0732, 0.1323/0.1280, 0.0908/0.0905), while ItemKNN ranks highest on LFM-BeyMS (0.0832) and Music4All-Onion (0.0925).",
    )

    # Full-width TABLE IV (keep_together=True prevents splitting across pages) + TABLE V
    switch_columns(doc, 1)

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
        font_size=6.8,
        keep_together=True,
    )

    add_ieee_table(
        doc,
        "TABLE V",
        "RQ2 (Taste-Aware), RQ3 (Content CF), and RQ4 (Repeat vs. Discovery) Multi-Seed Results on `test_final` (K=10)",
        ["RQ", "Dataset", "Variant / Subgroup", "`N_users`", "Recall@10", "NDCG@10", "AvgNormPop / DiscProp", "Cov@10"],
        [
            ["RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (λ₁*=0.2, All)", "4,117", "0.0079 ± 0.0000", "0.0810 ± 0.0006", "0.7273 ± 0.0002 (Pop)", "0.0193"],
            ["RQ2", "`LFM-BeyMS` (5s)", "`Taste-Aware` (τ_u Low / High)", "1,355 / 1,382", "0.0119 / 0.0052", "0.0696 / 0.0940", "0.7188 / 0.7338 (Pop)", "0.0111 / 0.0126"],
            ["RQ3", "`LFM-BeyMS` (5s)", "`ContentHybrid` (γ*=0.2) / `Only` (γ=1)", "4,117", "0.0077 / 0.0002", "0.0803±.0006 / 0.0025 (det.)", "0.7376 / 0.2066 (Pop)", "0.0176 / 0.0382"],
            ["RQ4", "`LFM-BeyMS` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "4,147", "0.0166 / 0.0107 / 0.0114", "0.3170±.0006 / 0.2308±.0006 / 0.2728±.0008", "0.0008 / 0.5002 / 0.2358 (Disc)", "0.0163 / 0.0138 / 0.0105"],
            ["RQ4", "`LFM-BeyMS` (5s)", "`PersonalFreq` baseline", "4,147", "**0.0332** ± 0.0000", "**0.6084** ± 0.0000", "0.0008 ± 0.0000 (Disc)", "0.0819"],
            ["RQ4", "`Yambda-50M` (5s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "9,211", "0.0200 / 0.0151 / 0.0162", "0.4128±.0001 / 0.3257±.0004 / 0.3994±.0002", "0.0025 / 0.5003 / 0.1373 (Disc)", "0.0245 / 0.0253 / 0.0189"],
            ["RQ4", "`Yambda-50M` (5s)", "`PersonalFreq` baseline", "9,211", "**0.0345** ± 0.0000", "**0.6267** ± 0.0000", "0.0025 ± 0.0000 (Disc)", "0.1150"],
            ["RQ3", "`Music4All` (3s)", "`ContentHybrid` (γ*=0.1) / `Only` (γ=1)", "112,354", "0.0314 / 0.0050", "0.0932±.0000 / 0.0148 (det.)", "0.8388 / 0.5999 (Pop)", "0.2086 / 0.5221"],
            ["RQ4", "`Music4All` (3s)", "δ*=1.0 / δ=0.5 / `Unconst.`", "116,322", "0.0878 / 0.0618 / 0.0484", "0.3133±.0001 / 0.2362±.0001 / 0.2687±.0001", "0.0179 / 0.5019 / 0.3328 (Disc)", "0.3810 / 0.2788 / 0.1211"],
            ["RQ4", "`Music4All` (3s)", "`PersonalFreq` baseline", "116,322", "**0.1168** ± 0.0000", "**0.4723** ± 0.0000", "0.0179 ± 0.0000 (Disc)", "0.7595"],
        ],
        col_widths_in=[0.35, 0.88, 1.48, 0.62, 0.94, 1.22, 1.06, 0.70],
        footnote="Note: `Music4All-Onion` uses 3 seeds `[42, 123, 2026]` (`NDCG@10`/`Recall@10` std <= 0.0002); its RQ2 and seeds `[7, 999]` are deferred to `v1.0`. Recall@10 std <= 0.0001 across all RQ3/RQ4 rows; (det.) = deterministic (std=0.0000).",
        font_size=7.0,
    )
    switch_columns(doc, 2)

    # Single-column Fig. 2 & Fig. 3
    add_ieee_figure(
        doc,
        fig3_png,
        width_in=3.45,
        caption="**Fig. 2.** (RQ2) Five-seed `NDCG@10` across fit-only mainstreaminess (τ_u) and diversity (H_u) tertiles on "
                "`LFM-BeyMS` (`Popularity` vs. `Taste-Aware`, λ₁*=0.2). Subgroup comparison is against `Popularity`; "
                "`ALS-Binary` subgroup results are not reported in v0.3.",
    )
    add_ieee_figure(
        doc,
        fig4_png,
        width_in=3.45,
        caption="**Fig. 3.** (RQ4) Accuracy (`NDCG@10`, mean ± std) vs. Novelty (`DiscoveryProp@10`) Pareto frontier across "
                "δ ∈ [0, 1], `Unconstrained`, and `PersonalFreq` on `LFM-BeyMS` (5s), `Yambda-50M` (5s), and `Music4All-Onion` (3s).",
    )

    # ==================== SECTION V ====================
    add_section_heading(doc, "V. Discussion and v1.0 Roadmap")

    add_subsection_heading(doc, "A. Interpretation of Findings (RQ1–RQ4)")
    add_bullet_p(
        doc,
        "**RQ1:** ALS-Log outperforms ALS-Raw on NDCG@10 on all three datasets (Table IV), although ALS-Raw has higher Recall@10 "
        "on Music4All-Onion (0.0329 vs. 0.0313), suggesting that raw play counts let a few heavily "
        "repeated tracks dominate the confidence matrix, whereas logarithmic compression preserves the rest of a user's history. "
        "Because ALS-Log is within one std of ALS-Binary on LFM-BeyMS and only marginally above it on Yambda-50M, much of the "
        "useful signal appears to lie in <i>whether</i> a track was played; counts add a small, dataset-dependent gain, largest "
        "on Music4All-Onion (0.0932 vs. 0.0926).",
    )
    add_bullet_p(
        doc,
        "**RQ2:** On LFM-BeyMS, Taste-Aware reranking lowers AvgNormPop@10 (0.7452 → 0.7273) at no NDCG@10 cost, so part of the "
        "popularity bias of ALS can be removed by aligning lists with each user's mainstreaminess τ_u. After reranking, Low-τ_u "
        "users have lower NDCG@10 than High-τ_u users (0.0696 vs. 0.0940, Fig. 2) but higher Recall@10 (0.0119 vs. 0.0052); "
        "without ALS subgroup results we cannot tell how reranking changes this gap.",
    )
    add_bullet_p(
        doc,
        "**RQ3:** Pure content is weak (0.0025 and 0.0148), while hybrids match base CF. On warm catalogs, content appears to "
        "act mainly as a tie-breaker, yielding a small coverage gain on Music4All-Onion (0.2051 → 0.2086) rather than an accuracy gain.",
    )
    add_bullet_p(
        doc,
        "**RQ4:** High PersonalFreq accuracy (0.4723–0.6267) indicates that repeat listening is a strong predictor of future plays; "
        "PersonalFreq clearly outperforms our δ-quota variant (e.g., 0.6084 vs. 0.3170 on LFM-BeyMS), while the quota offers a "
        "tunable accuracy–discovery trade-off (Fig. 3).",
    )

    add_subsection_heading(doc, "B. Unexpected Results")
    add_body_p(
        doc,
        "The simple ItemKNN baseline achieved the best NDCG@10 on LFM-BeyMS (0.0880, above every ALS-based variant) and the best "
        "Recall@10 on all three datasets, while ALS-Log led NDCG@10 on Yambda-50M and, marginally, on Music4All-Onion. This "
        "suggests that item co-occurrence suits catalogs where users return to closely related "
        "tracks, and that model rankings are dataset-dependent—the main justification for our multi-dataset design.",
    )

    add_subsection_heading(doc, "C. Beyond Accuracy")
    add_body_p(
        doc,
        "On LFM-BeyMS, ItemKNN recommends far less popular tracks than ALS-Binary (AvgNormPop@10 0.4446 vs. 0.7452) and covers "
        "about four times more of the catalog (Cov@10 0.0677 vs. 0.0170) while also reaching higher NDCG@10. Taste-Aware reranking "
        "moves ALS in the same direction (0.7273 popularity, 0.0193 coverage). In RQ4 on LFM-BeyMS, raising δ from 0.5 to 1.0 raises NDCG@10 "
        "(0.2308 → 0.3170) but drops DiscProp@10 from 0.5002 to 0.0008. For listeners, optimizing accuracy alone in RQ4 therefore favors "
        "familiar tracks; the beyond-accuracy metrics make this trade-off visible.",
    )

    add_subsection_heading(doc, "D. Threats to Validity and v1.0 Roadmap")
    add_body_p(
        doc,
        "Key methodological threats include per-user (non-global) temporal cutoffs, `LFM-BeyMS` warm-start pruning (16.5% of "
        "`test_final` rows), shared Last.fm lineage between `Music4All-Onion` and `LFM-BeyMS`, and the 3-seed (`[42, 123, 2026]`) "
        "budget on `Music4All-Onion` in v0.3. Reported std reflects only seed variation; no significance tests were run in v0.3; "
        "RQ2 covers `LFM-BeyMS` only; and all evaluation is offline. For the final `v1.0` milestone, we plan:",
    )
    add_bullet_p(doc, "**1) Full `Music4All-Onion` Completion:** Adding seeds `[7, 999]` and running RQ2 once `id_information.tsv.bz2` artist metadata is linked.")
    add_bullet_p(doc, "**2) Component Ablations:** Adding `id_essentia`/`id_lyrics` on `Music4All-Onion`, `EntropyModulatedTasteReranker` (β>0), and RQ4 `repeat_first` merge order.")
    add_bullet_p(doc, "**3) Real-Data Evaluation of Implemented Components:** Universal taste profiles, `MusicKnowledgeBase` (with a dataset loader), the weighted `MultiDatasetHybridEngine`, and the mixed-hybrid demo.")
    add_bullet_p(doc, "**4) Paired Statistical Significance:** User-level paired bootstrap resampling and Wilcoxon signed-rank tests with Holm–Bonferroni correction and effect sizes across all seeds.")

    # ==================== SECTION VI ====================
    add_section_heading(doc, "VI. Conclusion")
    add_body_p(
        doc,
        "This study evaluated frequency weighting, taste-aware ranking, content-enhanced collaborative filtering, and "
        "repeat-versus-discovery control across `LFM-BeyMS` (5 seeds), `Yambda-50M` (5 seeds), and `Music4All-Onion` (3 seeds in "
        "v0.3) under a shared, leakage-free full-catalog protocol. In RQ1, `ALS-Log` outperformed `ALS-Raw` on `NDCG@10` across "
        "all three datasets (0.0807, 0.1419, and 0.0932), staying within one std of `ALS-Binary` on `LFM-BeyMS` and only "
        "marginally above it on `Yambda-50M` (0.1419 vs. 0.1416), whereas `ItemKNN` led `Recall@10` across all datasets and "
        "`NDCG@10` on `LFM-BeyMS` (0.0880). In RQ2 on `LFM-BeyMS`, `Taste-Aware` reranking (λ₁*=0.2) lowered `AvgNormPop@10` from "
        "0.7452 to 0.7273 without loss in `NDCG@10` (0.0810 vs. 0.0806 for `ALS-Binary`). In RQ3, content hybridization (γ*=0.2 on "
        "`LFM-BeyMS`, γ*=0.1 on `Music4All-Onion`) matched base CF accuracy while pure content (γ=1.0) scored 0.0025 and 0.0148 "
        "`NDCG@10`. In RQ4, the δ-quota mechanism produced smooth accuracy–novelty Pareto frontiers across all three datasets, with "
        "`PersonalFreq` reaching the highest pure-repeat `NDCG@10` (0.6084, 0.6267, and 0.4723) at near-zero discovery proportion.",
    )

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
        "AI coding assistants—Antigravity (Google Gemini models), Codex/GPT, and Claude Code (experiment-run support, independent "
        "report/data consistency review, and translation)—assisted with frozen protocol formalization, sparse CSR "
        "model/evaluator/KB/weighted-engine implementation, 76 synthetic unit/E2E tests, IEEE figure/table generation, "
        "LaTeX/Word structuring, and drafting the Section V discussion (reviewed and revised by the authors); no fabricated "
        "results were generated. The authors verify and take full responsibility for all "
        "content, references, code, and claims.",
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

    doc.save(DOCX_PATH)
    return DOCX_PATH


if __name__ == "__main__":
    out = build_docx()
    print(f"Built upgraded IEEE Word report: {out} ({out.stat().st_size:,} bytes)")
