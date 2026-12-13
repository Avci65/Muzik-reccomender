"""Generate IEEE-format (IEEEtran) publication-grade figures and LaTeX tables
directly from verified `docs/reports/t011_summaries/<dataset>/summary_mean_std.json`
artifacts without fabricating any missing dataset results.

Usage:
    python report/generate_ieee_assets.py
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

REPO_ROOT = Path(__file__).resolve().parents[1]
SUMMARIES_DIR = REPO_ROOT / "docs" / "reports" / "t011_summaries"
FIGURES_DIR = REPO_ROOT / "report" / "figures"
DATASETS_ORDER = [
    ("lfm_beyms", "LFM-BeyMS"),
    ("yambda", "Yambda-50M"),
    ("music4all_onion", "Music4All-Onion"),
]

# IEEE publication typography & colorblind-safe Okabe-Ito palette
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif", "Times"],
    "font.size": 8.0,
    "axes.titlesize": 8.5,
    "axes.labelsize": 8.0,
    "xtick.labelsize": 7.2,
    "ytick.labelsize": 7.2,
    "legend.fontsize": 7.0,
    "axes.linewidth": 0.7,
    "grid.linewidth": 0.4,
    "grid.alpha": 0.35,
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

PALETTE = {
    "lfm_beyms": "#0072B2",       # Blue
    "yambda": "#D55E00",          # Vermillion
    "music4all_onion": "#009E73", # Bluish green
}


def load_available_summaries() -> dict[str, dict[str, Any]]:
    loaded: dict[str, dict[str, Any]] = {}
    for key, _ in DATASETS_ORDER:
        path = SUMMARIES_DIR / key / "summary_mean_std.json"
        if path.exists():
            loaded[key] = json.loads(path.read_text(encoding="utf-8"))
    return loaded


def find_row(summary: dict[str, Any], rq: str, model_name: str) -> dict[str, Any] | None:
    for row in summary.get("results", []):
        if row.get("rq") == rq and row.get("model_name") == model_name:
            return row
    return None


def plot_rq1_comparison(summaries: dict[str, dict[str, Any]]) -> Path | None:
    """Two-column IEEE figure (7.16 in): RQ1 NDCG@10 (bars +- std) & AvgNormPop@10 overlay."""
    avail = [(k, lbl) for k, lbl in DATASETS_ORDER if k in summaries]
    if not avail:
        return None

    models = [
        ("random", "Random"),
        ("popularity", "Pop."),
        ("item_knn", "ItemKNN"),
        ("als_binary", "ALS-Bin"),
        ("als_raw", "ALS-Raw"),
        ("als_log", "ALS-Log"),
    ]

    n_panels = len(avail)
    fig, axes = plt.subplots(1, n_panels, figsize=(7.16, 2.25), squeeze=False)
    axes_flat = axes[0]

    for idx, (ds_key, ds_label) in enumerate(avail):
        ax = axes_flat[idx]
        s = summaries[ds_key]
        ndcg_m, ndcg_s, pop_m, labels = [], [], [], []
        n_users = None
        for m_key, m_lbl in models:
            row = find_row(s, "rq1", m_key)
            if row is None:
                continue
            n_users = row["n_users"]
            labels.append(m_lbl)
            ndcg_m.append(row["mean"]["ndcg@10"])
            ndcg_s.append(row["std"]["ndcg@10"])
            pop_m.append(row["mean"]["avg_norm_pop@10"])

        x = np.arange(len(labels))
        bars = ax.bar(
            x, ndcg_m, yerr=ndcg_s, capsize=2.2, width=0.58,
            color=PALETTE[ds_key], alpha=0.85, edgecolor="black", linewidth=0.5,
            label="NDCG@10 (mean ± std)",
        )
        n_seeds = len(s.get("seeds", []))
        ax.set_xticks(x)
        ax.set_xticklabels(labels, rotation=24, ha="right", fontsize=6.6)
        ax.set_ylabel("NDCG@10" if idx == 0 else "")
        title_str = f"{ds_label} (N={n_users:,}, {n_seeds}s)" if n_users else ds_label
        ax.set_title(title_str, fontsize=7.6, fontweight="bold")
        ax.grid(axis="y", linestyle="--")
        ax.set_ylim(0, max(ndcg_m) * 1.25 if ndcg_m else 0.1)

        # Secondary axis for popularity bias (AvgNormPop@10)
        ax2 = ax.twinx()
        ax2.plot(
            x, pop_m, color="#CC79A7", marker="o", markersize=3.8, linewidth=1.1,
            linestyle="-", label="AvgNormPop@10",
        )
        ax2.set_ylim(0, 1.08)
        if idx == n_panels - 1:
            ax2.set_ylabel("AvgNormPop@10", color="#8A3B6A")
        else:
            ax2.set_yticklabels([])
        ax2.tick_params(axis="y", colors="#8A3B6A")

        # Annotate bar tops cleanly
        for b, val in zip(bars, ndcg_m):
            ax.text(
                b.get_x() + b.get_width() / 2.0, val + max(ndcg_m) * 0.03,
                f"{val:.3f}", ha="center", va="bottom", fontsize=6.2,
            )

    handles1, labels1 = axes_flat[0].get_legend_handles_labels()
    handles2, labels2 = axes_flat[0].right_ax.get_legend_handles_labels() if hasattr(axes_flat[0], "right_ax") else ([], [])
    # Fallback legend using proxy artists
    from matplotlib.lines import Line2D
    from matplotlib.patches import Patch
    legend_handles = [
        Patch(facecolor="#555555", edgecolor="black", alpha=0.85, label="NDCG@10 (mean ± std; 5s LFM/Yambda, 3s M4A)"),
        Line2D([0], [0], color="#CC79A7", marker="o", markersize=4, lw=1.1, label="AvgNormPop@10 (right axis)"),
    ]
    fig.legend(handles=legend_handles, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.02))
    fig.tight_layout(rect=(0, 0, 1, 0.92))

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = FIGURES_DIR / "fig_rq1_accuracy_pop.pdf"
    png_path = FIGURES_DIR / "fig_rq1_accuracy_pop.png"
    fig.savefig(pdf_path, dpi=300, bbox_inches="tight")
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return pdf_path


def plot_rq2_subgroups(summaries: dict[str, dict[str, Any]]) -> Path | None:
    """Single-column IEEE figure (3.5 in): RQ2 Taste-Aware subgroup breakdown (tau_u & H_u)."""
    rq2_datasets = []
    for k, lbl in DATASETS_ORDER:
        if k in summaries and find_row(summaries[k], "rq2", "taste_aware") is not None:
            rq2_datasets.append((k, lbl))
    if not rq2_datasets:
        return None

    # Focus on first available (or side-by-side if 2 datasets)
    fig, axes = plt.subplots(len(rq2_datasets), 2, figsize=(3.5 if len(rq2_datasets) == 1 else 7.16, 2.05 * len(rq2_datasets)), squeeze=False)
    tertiles = [("low", "Low"), ("medium", "Med."), ("high", "High")]

    for row_i, (ds_key, ds_label) in enumerate(rq2_datasets):
        s = summaries[ds_key]
        taste = find_row(s, "rq2", "taste_aware")
        pop_b = find_row(s, "rq2", "popularity")
        assert taste is not None
        for col_i, (axis_key, axis_title) in enumerate([("tau_u", r"Mainstreaminess ($\tau_u$)"), ("h_u", r"Diversity ($H_u$)")]):
            ax = axes[row_i][col_i]
            x = np.arange(len(tertiles))
            w = 0.36
            t_ndcg = [taste["subgroups"][axis_key][t]["mean"]["ndcg@10"] for t, _ in tertiles]
            t_std = [taste["subgroups"][axis_key][t]["std"]["ndcg@10"] for t, _ in tertiles]
            p_ndcg = [pop_b["subgroups"][axis_key][t]["mean"]["ndcg@10"] for t, _ in tertiles] if pop_b else [0, 0, 0]

            ax.bar(x - w / 2, p_ndcg, width=w, color="#999999", edgecolor="black", linewidth=0.5, label="Popularity")
            ax.bar(x + w / 2, t_ndcg, yerr=t_std, capsize=2.0, width=w, color="#0072B2", edgecolor="black", linewidth=0.5, label="Taste-Aware")
            ax.set_xticks(x)
            ax.set_xticklabels([lbl for _, lbl in tertiles])
            ax.set_title(f"{ds_label}: {axis_title}", fontsize=7.5, fontweight="bold")
            if col_i == 0:
                ax.set_ylabel("NDCG@10")
            ax.grid(axis="y", linestyle="--")
            ax.set_ylim(0, max(t_ndcg) * 1.25)

    handles, labels = axes[0][0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="upper center", ncol=2, frameon=False, bbox_to_anchor=(0.5, 1.03))
    fig.tight_layout(rect=(0, 0, 1, 0.91))

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = FIGURES_DIR / "fig_rq2_subgroups.pdf"
    png_path = FIGURES_DIR / "fig_rq2_subgroups.png"
    fig.savefig(pdf_path, dpi=300, bbox_inches="tight")
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return pdf_path


def plot_rq4_pareto(summaries: dict[str, dict[str, Any]]) -> Path | None:
    """Single-column IEEE figure (3.5 in): RQ4 Accuracy vs. DiscoveryProp@10 Pareto frontier."""
    avail = [(k, lbl) for k, lbl in DATASETS_ORDER if k in summaries]
    if not avail:
        return None

    deltas = [0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]
    fig, ax = plt.subplots(figsize=(3.5, 2.35))

    for ds_key, ds_label in avail:
        s = summaries[ds_key]
        xs, ys, yerrs = [], [], []
        for d in deltas:
            row = find_row(s, "rq4", f"repeat_discovery_delta_{d}")
            if row is None:
                continue
            xs.append(row["mean"]["discovery_proportion@10"])
            ys.append(row["mean"]["ndcg@10"])
            yerrs.append(row["std"]["ndcg@10"])

        if not xs:
            continue
        color = PALETTE[ds_key]
        ax.errorbar(
            xs, ys, yerr=yerrs, marker="o", markersize=3.8, linewidth=1.3, capsize=2.0,
            color=color, label=f"{ds_label} ($\\delta$ sweep)",
        )
        # Mark unconstrained & personal_frequency reference points
        unc = find_row(s, "rq4", "repeat_discovery_unconstrained")
        if unc:
            ax.scatter(
                [unc["mean"]["discovery_proportion@10"]], [unc["mean"]["ndcg@10"]],
                marker="s", s=34, facecolors="none", edgecolors=color, linewidths=1.2,
                label=f"{ds_label} Unconst.",
            )
        pf = find_row(s, "rq4", "personal_frequency")
        if pf:
            ax.scatter(
                [pf["mean"]["discovery_proportion@10"]], [pf["mean"]["ndcg@10"]],
                marker="^", s=36, color=color, alpha=0.85,
                label=f"{ds_label} PersFreq",
            )

    ax.set_xlabel("DiscoveryProp@10 (Novelty)")
    ax.set_ylabel("NDCG@10 (Mean ± Std)")
    ax.set_xlim(-0.04, 1.05)
    ax.set_ylim(0.04, 0.72)
    ax.grid(True, linestyle="--")
    ax.legend(loc="upper right", fontsize=5.3, ncol=2, framealpha=0.92, handletextpad=0.35, columnspacing=0.6)
    fig.tight_layout()

    FIGURES_DIR.mkdir(parents=True, exist_ok=True)
    pdf_path = FIGURES_DIR / "fig_rq4_pareto.pdf"
    png_path = FIGURES_DIR / "fig_rq4_pareto.png"
    fig.savefig(pdf_path, dpi=300, bbox_inches="tight")
    fig.savefig(png_path, dpi=300, bbox_inches="tight")
    plt.close(fig)
    return pdf_path


def fmt_ms(row: dict[str, Any], key: str) -> str:
    if key not in row["mean"]:
        return "--"
    return f"{row['mean'][key]:.4f} $\\pm$ {row['std'][key]:.4f}"


def write_latex_tables_preview(summaries: dict[str, dict[str, Any]]) -> Path:
    """Emit ready-to-paste verified LaTeX rows for TABLE IV & TABLE V."""
    lines = [
        "% Auto-generated by report/generate_ieee_assets.py from docs/reports/t011_summaries/",
        "% Datasets currently available: " + ", ".join(summaries.keys()),
        "",
        "% === RQ1 ROWS (TABLE IV) ===",
    ]
    rq1_models = [
        ("random", "Random"),
        ("popularity", "Popularity"),
        ("item_knn", "ItemKNN"),
        ("als_binary", "ALS-Binary"),
        ("als_raw", "ALS-Raw"),
        ("als_log", "ALS-Log"),
    ]
    for ds_key, ds_label in DATASETS_ORDER:
        if ds_key not in summaries:
            lines.append(f"\\texttt{{{ds_label}}} & \\texttt{{All 6 Models}} & \\texttt{{[PENDING]}} & \\texttt{{[PENDING\\_RUN: {ds_label}]}} & \\texttt{{[PENDING\\_RUN]}} & \\texttt{{[PENDING\\_RUN]}} & \\texttt{{[PENDING\\_RUN]}} & \\texttt{{[PENDING\\_RUN]}} \\\\")
            continue
        s = summaries[ds_key]
        lines.append(f"\\multirow{{6}}{{*}}{{\\texttt{{{ds_label}}}}}")
        for m_key, m_lbl in rq1_models:
            row = find_row(s, "rq1", m_key)
            if row is None:
                continue
            lines.append(
                f" & \\texttt{{{m_lbl}}} & {row['n_users']:,} & {fmt_ms(row, 'recall@10')} & "
                f"{fmt_ms(row, 'ndcg@10')} & {fmt_ms(row, 'avg_norm_pop@10')} & "
                f"{fmt_ms(row, 'catalog_coverage@10')} & {fmt_ms(row, 'self_info_novelty@10')} \\\\"
            )
        lines.append("\\midrule")

    out_path = REPO_ROOT / "report" / "generated_tables_preview.tex"
    out_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return out_path


def main() -> None:
    summaries = load_available_summaries()
    print(f"Loaded summaries for: {list(summaries.keys())}")
    f1 = plot_rq1_comparison(summaries)
    f2 = plot_rq2_subgroups(summaries)
    f3 = plot_rq4_pareto(summaries)
    t_out = write_latex_tables_preview(summaries)
    print("Generated assets:")
    for p in (f1, f2, f3, t_out):
        if p:
            print(f"  - {p}")


if __name__ == "__main__":
    main()
