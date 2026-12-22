"""Build IEEE-style vector PDF and preview PNG figures (v1.0) from verified
JSON outputs under ``docs/reports/``.

All plotted values, percentages, error bars, and model highlights are read
directly from JSON files; no numbers are hardcoded.

Usage:
    .venv/Scripts/python scripts/build_v10_figures.py
    .venv/Scripts/python scripts/build_v10_figures.py --output-dir report/figures
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.gridspec as gridspec  # noqa: E402
import matplotlib.patches as mpatches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
import numpy as np  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_REPORTS_DIR = REPO_ROOT / "docs" / "reports"
DEFAULT_SUMMARIES_DIR = DEFAULT_REPORTS_DIR / "t011_summaries"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "report" / "figures"

IEEE_SINGLE_COL_WIDTH = 3.5
IEEE_DOUBLE_COL_WIDTH = 7.16
PNG_DPI = 200
FONT_SIZE_PT = 8

# Colorblind-friendly palette specified for IEEE figures
PALETTE: dict[str, str] = {
    "blue": "#2E6FDB",
    "orange": "#F39C12",
    "green": "#1FAA74",
    "gray": "#8A8F98",
}

DATASETS_ORDER: tuple[tuple[str, str, str], ...] = (
    ("lfm_beyms", "LFM-BeyMS", "LFM"),
    ("yambda", "Yambda-50M", "Yambda"),
    ("music4all_onion", "Music4All-Onion", "M4A"),
)

RQ1_MODELS: tuple[tuple[str, str], ...] = (
    ("random", "Random"),
    ("popularity", "Pop."),
    ("item_knn", "ItemKNN"),
    ("als_binary", "ALS-Bin"),
    ("als_raw", "ALS-Raw"),
    ("als_log", "ALS-Log"),
)

RQ4_SEQUENCE: tuple[tuple[str, str], ...] = (
    ("repeat_discovery_delta_0.0", r"$\delta=0$"),
    ("repeat_discovery_delta_0.5", r"$\delta=0.5$"),
    ("repeat_discovery_delta_1.0", r"$\delta=1.0$"),
    ("personal_frequency", "Pers.Freq"),
)


def configure_ieee_style() -> None:
    """Apply IEEE publication rcParams (8 pt font, vector text, clean axes)."""
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["DejaVu Sans", "Arial", "Helvetica"],
            "font.size": FONT_SIZE_PT,
            "axes.titlesize": FONT_SIZE_PT,
            "axes.labelsize": FONT_SIZE_PT,
            "xtick.labelsize": 7.0,
            "ytick.labelsize": 7.0,
            "legend.fontsize": 7.0,
            "axes.linewidth": 0.6,
            "xtick.major.width": 0.6,
            "ytick.major.width": 0.6,
            "xtick.major.size": 2.5,
            "ytick.major.size": 2.5,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.03,
        }
    )


def _load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(f"Required JSON file not found: {path}")
    return json.loads(path.read_text(encoding="utf-8"))


def load_verify_reports(
    reports_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> dict[str, dict[str, Any]]:
    """Load ``verify_<dataset>.json`` files for all configured datasets."""
    loaded: dict[str, dict[str, Any]] = {}
    for ds_key, _, _ in datasets:
        loaded[ds_key] = _load_json(reports_dir / f"verify_{ds_key}.json")
    return loaded


def load_summary_reports(
    summaries_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> dict[str, dict[str, Any]]:
    """Load ``<dataset>/summary_mean_std.json`` files for all datasets."""
    loaded: dict[str, dict[str, Any]] = {}
    for ds_key, _, _ in datasets:
        loaded[ds_key] = _load_json(summaries_dir / ds_key / "summary_mean_std.json")
    return loaded


def _format_event_count(total_events: int | float) -> str:
    val = float(total_events)
    if val >= 1_000_000.0:
        return f"{val / 1_000_000.0:.1f}M"
    if val >= 1_000.0:
        return f"{val / 1_000.0:.1f}K"
    return f"{int(round(val))}"


def _index_results(summary_json: dict[str, Any]) -> dict[tuple[str, str], dict[str, Any]]:
    indexed: dict[tuple[str, str], dict[str, Any]] = {}
    for entry in summary_json.get("results", []):
        rq = str(entry.get("rq", ""))
        model = str(entry.get("model_name", ""))
        if rq and model:
            indexed[(rq, model)] = entry
    return indexed


def _resolve_base_als_key(
    indexed: dict[tuple[str, str], dict[str, Any]], selection_path: Path | None = None
) -> str:
    """Resolve base ALS model name from RQ2/RQ3/RQ4 hyperparams or validation selection."""
    candidate_keys = (
        ("rq2", "taste_aware"),
        ("rq3", "content_hybrid"),
        ("rq4", "repeat_discovery_delta_0.0"),
        ("rq4", "repeat_discovery_delta_1.0"),
    )
    for rq, model in candidate_keys:
        entry = indexed.get((rq, model))
        if entry is not None:
            weighting = entry.get("hyperparams", {}).get("base_als_weighting")
            if isinstance(weighting, str) and weighting:
                als_key = f"als_{weighting}"
                if ("rq1", als_key) in indexed:
                    return als_key

    if selection_path is None:
        raise FileNotFoundError("Missing base ALS weighting and val_selected_params.json")
    selected = _load_json(selection_path)
    als_key = f"als_{selected['best_rq1_als_weighting']}"
    if ("rq1", als_key) not in indexed:
        raise ValueError(f"{selection_path}: missing RQ1 result for {als_key}")
    return als_key


def _save_figure(fig: plt.Figure, output_dir: Path, stem: str) -> tuple[Path, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    pdf_path = output_dir / f"{stem}.pdf"
    png_path = output_dir / f"{stem}.png"
    fig.savefig(pdf_path, format="pdf", bbox_inches="tight", pad_inches=0.03)
    fig.savefig(png_path, format="png", dpi=PNG_DPI, bbox_inches="tight", pad_inches=0.03)
    plt.close(fig)
    return pdf_path, png_path


SCHEMATIC_USERS: tuple[tuple[str, tuple[float, ...], int, int, int], ...] = (
    (
        "User A",
        (
            0.04, 0.08, 0.13, 0.19, 0.24, 0.30, 0.35, 0.41,
            0.46, 0.51, 0.55, 0.60, 0.65, 0.70, 0.74,
        ),
        11,  # ~73% train
        1,   # ~7% val
        3,   # 20% test
    ),
    (
        "User B",
        (
            0.18, 0.22, 0.26, 0.30, 0.35, 0.39, 0.44, 0.48, 0.52, 0.56,
            0.60, 0.64, 0.68, 0.72, 0.76, 0.80, 0.84, 0.88, 0.92, 0.96,
        ),
        14,  # 70% train
        2,   # 10% val
        4,   # 20% test
    ),
    (
        "User C",
        (0.06, 0.11, 0.16, 0.21, 0.26, 0.31, 0.36, 0.41, 0.46, 0.50),
        7,   # 70% train
        1,   # 10% val
        2,   # 20% test
    ),
)


def compute_split_ratios(
    verify_data: dict[str, dict[str, Any]],
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> list[dict[str, Any]]:
    """Compute exact tuning and final split percentages from verify JSONs."""
    summary: list[dict[str, Any]] = []
    for ds_key, ds_name, _ in datasets:
        parts = verify_data[ds_key]["partitions"]
        tune_counts = (
            float(parts["train"]["total_events"]),
            float(parts["val"]["total_events"]),
            float(parts["test"]["total_events"]),
        )
        tune_total = sum(tune_counts)
        tune_pcts = tuple(
            (c / tune_total * 100.0) if tune_total > 0 else 0.0 for c in tune_counts
        )

        final_counts = (
            float(parts["trainval"]["total_events"]),
            float(parts["test_final"]["total_events"]),
        )
        final_total = sum(final_counts)
        final_pcts = tuple(
            (c / final_total * 100.0) if final_total > 0 else 0.0 for c in final_counts
        )

        summary.append(
            {
                "key": ds_key,
                "name": ds_name,
                "tune_total": tune_total,
                "train_pct": tune_pcts[0],
                "val_pct": tune_pcts[1],
                "test_pct": tune_pcts[2],
                "final_total": final_total,
                "trainval_pct": final_pcts[0],
                "test_final_pct": final_pcts[1],
            }
        )
    return summary


def format_split_caption_lines(
    verify_data: dict[str, dict[str, Any]],
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> list[str]:
    """Format exact tuning and final split ratios for figure captioning."""
    lines: list[str] = []
    for row in compute_split_ratios(verify_data, datasets=datasets):
        lines.append(
            f"{row['name']}: "
            f"tune train={row['train_pct']:.2f}% val={row['val_pct']:.2f}% "
            f"test={row['test_pct']:.2f}% ({_format_event_count(row['tune_total'])} events) | "
            f"final trainval={row['trainval_pct']:.2f}% "
            f"test_final={row['test_final_pct']:.2f}% ({_format_event_count(row['final_total'])} events)"
        )
    return lines


def build_fig_split_ratios(
    verify_data: dict[str, dict[str, Any]],
    output_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> tuple[Path, Path]:
    """FIG 1: Per-user chronological split schematic + actual tuning proportions."""
    configure_ieee_style()
    fig = plt.figure(figsize=(3.42, 2.06))
    gs = gridspec.GridSpec(2, 1, height_ratios=[1.18, 0.92], hspace=0.36)
    ax_top = fig.add_subplot(gs[0, 0])
    ax_bot = fig.add_subplot(gs[1, 0])

    # ------------------------------------------------------------------
    # Top panel: schematic per-user chronological timelines
    # ------------------------------------------------------------------
    for row_idx, (user_lbl, events, n_train, n_val, n_test) in enumerate(SCHEMATIC_USERS):
        assert len(events) == n_train + n_val + n_test
        y = float(row_idx)
        # Faint shared timeline axis + user's active listening span
        ax_top.plot([0.0, 1.0], [y, y], color="#E6E9EF", linewidth=0.75, zorder=1)
        ax_top.plot(
            [events[0], events[-1]],
            [y, y],
            color="#B5BDC9",
            linewidth=0.95,
            zorder=2,
        )

        train_ev = events[:n_train]
        val_ev = events[n_train : n_train + n_val]
        test_ev = events[n_train + n_val :]

        cut_tv = 0.5 * (train_ev[-1] + val_ev[0])
        cut_vt = 0.5 * (val_ev[-1] + test_ev[0])
        for cut_x in (cut_tv, cut_vt):
            ax_top.plot(
                [cut_x, cut_x],
                [y - 0.34, y + 0.34],
                color="#4A5568",
                linestyle="--",
                linewidth=0.75,
                zorder=3,
            )

        for seg_ev, color in (
            (train_ev, PALETTE["blue"]),
            (val_ev, PALETTE["orange"]),
            (test_ev, PALETTE["green"]),
        ):
            ax_top.scatter(
                seg_ev,
                [y] * len(seg_ev),
                s=13.5,
                color=color,
                edgecolors="white",
                linewidths=0.35,
                zorder=4,
            )

        ax_top.text(
            -0.03,
            y,
            user_lbl,
            ha="right",
            va="center",
            fontsize=FONT_SIZE_PT,
            color="#1A1A1A",
        )

    ax_top.text(
        1.0,
        2.50,
        "time \u2192",
        ha="right",
        va="top",
        fontsize=7.5,
        color="#333333",
    )
    ax_top.text(
        0.0,
        -0.58,
        "(a) Per-user split (schematic)",
        ha="left",
        va="bottom",
        fontsize=FONT_SIZE_PT,
        fontweight="bold",
        color="#111111",
    )
    ax_top.set_xlim(0.0, 1.02)
    ax_top.set_ylim(2.75, -0.68)
    ax_top.axis("off")

    # ------------------------------------------------------------------
    # Bottom panel: actual tuning-phase event proportions (train/val/test)
    # ------------------------------------------------------------------
    ratio_rows = compute_split_ratios(verify_data, datasets=datasets)
    strip_h = 0.52
    for idx, row in enumerate(ratio_rows):
        y = float(idx)
        pcts = (row["train_pct"], row["val_pct"], row["test_pct"])
        colors = (PALETTE["blue"], PALETTE["orange"], PALETTE["green"])

        left = 0.0
        for pct, color in zip(pcts, colors):
            ax_bot.barh(
                y,
                pct,
                left=left,
                height=strip_h,
                color=color,
                edgecolor="white",
                linewidth=0.7,
            )
            if pct >= 12.0:
                ax_bot.text(
                    left + pct / 2.0,
                    y,
                    f"{pct:.1f}%",
                    ha="center",
                    va="center",
                    color="white",
                    fontsize=6.5,
                    fontweight="bold",
                )
            left += pct

        ax_bot.text(
            -2.0,
            y,
            row["name"],
            ha="right",
            va="center",
            fontsize=7.5,
            color="#1A1A1A",
        )
        ax_bot.text(
            102.0,
            y,
            f"{_format_event_count(row['tune_total'])} events",
            ha="left",
            va="center",
            fontsize=6.8,
            color="#222222",
        )

    ax_bot.text(
        0.0,
        -0.55,
        "(b) Tuning split (actual events)",
        ha="left",
        va="bottom",
        fontsize=FONT_SIZE_PT,
        fontweight="bold",
        color="#111111",
    )
    ax_bot.set_xlim(0.0, 100.0)
    ax_bot.set_ylim(len(ratio_rows) - 0.55, -0.65)
    ax_bot.axis("off")

    # ------------------------------------------------------------------
    # Single shared legend with circle markers
    # ------------------------------------------------------------------
    legend_handles = [
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="None",
            markersize=5.2,
            markerfacecolor=PALETTE["blue"],
            markeredgecolor="none",
            label="Training",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="None",
            markersize=5.2,
            markerfacecolor=PALETTE["orange"],
            markeredgecolor="none",
            label="Validation",
        ),
        Line2D(
            [0],
            [0],
            marker="o",
            linestyle="None",
            markersize=5.2,
            markerfacecolor=PALETTE["green"],
            markeredgecolor="none",
            label="Test",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="upper center",
        bbox_to_anchor=(0.50, 1.005),
        ncol=3,
        frameon=False,
        fontsize=FONT_SIZE_PT,
        handletextpad=0.3,
        columnspacing=1.1,
    )
    fig.subplots_adjust(left=0.275, right=0.80, top=0.84, bottom=0.03)
    return _save_figure(fig, output_dir, "fig_split_ratios")


def build_fig_split_ratios_bars(
    verify_data: dict[str, dict[str, Any]],
    output_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> tuple[Path, Path]:
    """Legacy horizontal stacked bar chart of per-user chronological splits."""
    configure_ieee_style()
    fig, ax = plt.subplots(figsize=(IEEE_SINGLE_COL_WIDTH, 2.65))

    y_positions: list[float] = []
    y_labels: list[str] = []
    group_headers: list[tuple[float, str]] = []

    bar_h = 0.42
    pair_gap = 0.48
    group_step = 1.38

    for idx, (ds_key, ds_name, _) in enumerate(datasets):
        parts = verify_data[ds_key]["partitions"]
        y_tune = idx * group_step
        y_final = y_tune + pair_gap
        group_headers.append((y_tune - 0.30, ds_name))

        # (a) Tuning phase: train / val / test
        tune_counts = [
            float(parts["train"]["total_events"]),
            float(parts["val"]["total_events"]),
            float(parts["test"]["total_events"]),
        ]
        tune_total = sum(tune_counts)
        tune_pcts = [(c / tune_total * 100.0) if tune_total > 0 else 0.0 for c in tune_counts]
        tune_colors = [PALETTE["blue"], PALETTE["orange"], PALETTE["green"]]
        tune_txt_colors = ["white", "#1A1A1A", "white"]

        left = 0.0
        for seg_idx, (pct, color, txt_c) in enumerate(
            zip(tune_pcts, tune_colors, tune_txt_colors)
        ):
            ax.barh(
                y_tune,
                pct,
                left=left,
                height=bar_h,
                color=color,
                edgecolor="white",
                linewidth=0.6,
            )
            if pct >= 11.0:
                ax.text(
                    left + pct / 2.0,
                    y_tune,
                    f"{pct:.1f}%",
                    ha="center",
                    va="center",
                    color=txt_c,
                    fontsize=6.5,
                    fontweight="bold",
                )
            elif pct > 0.0:
                ax.text(
                    left + pct / 2.0,
                    y_tune,
                    f"{pct:.1f}%",
                    ha="center",
                    va="center",
                    color=txt_c,
                    fontsize=5.3,
                    fontweight="bold",
                    rotation=90,
                )
            left += pct

        ax.text(
            101.5,
            y_tune,
            _format_event_count(tune_total),
            ha="left",
            va="center",
            fontsize=6.8,
            color="#222222",
        )
        y_positions.append(y_tune)
        y_labels.append("Tune")

        # (b) Final phase: trainval / test_final
        final_counts = [
            float(parts["trainval"]["total_events"]),
            float(parts["test_final"]["total_events"]),
        ]
        final_total = sum(final_counts)
        final_pcts = [(c / final_total * 100.0) if final_total > 0 else 0.0 for c in final_counts]
        final_colors = [PALETTE["blue"], PALETTE["green"]]
        final_txt_colors = ["white", "white"]

        left = 0.0
        for pct, color, txt_c in zip(final_pcts, final_colors, final_txt_colors):
            ax.barh(
                y_final,
                pct,
                left=left,
                height=bar_h,
                color=color,
                edgecolor="white",
                linewidth=0.6,
            )
            if pct >= 11.0:
                ax.text(
                    left + pct / 2.0,
                    y_final,
                    f"{pct:.1f}%",
                    ha="center",
                    va="center",
                    color=txt_c,
                    fontsize=6.5,
                    fontweight="bold",
                )
            elif pct > 0.0:
                ax.text(
                    left + pct / 2.0,
                    y_final,
                    f"{pct:.1f}%",
                    ha="center",
                    va="center",
                    color=txt_c,
                    fontsize=5.5,
                    fontweight="bold",
                    rotation=90,
                )
            left += pct

        ax.text(
            101.5,
            y_final,
            _format_event_count(final_total),
            ha="left",
            va="center",
            fontsize=6.8,
            color="#222222",
        )
        y_positions.append(y_final)
        y_labels.append("Final")

    for y_hdr, ds_name in group_headers:
        ax.text(
            0.0,
            y_hdr,
            ds_name,
            ha="left",
            va="bottom",
            fontsize=7.5,
            fontweight="bold",
            color="#111111",
        )

    ax.set_yticks(y_positions)
    ax.set_yticklabels(y_labels)
    ax.set_xlim(0.0, 118.0)
    ax.set_xticks([0, 20, 40, 60, 80, 100])
    ax.set_xticklabels(["0%", "20%", "40%", "60%", "80%", "100%"])
    ax.set_xlabel("Share of Events (%)")
    ax.set_ylim(-0.55, (len(datasets) - 1) * group_step + pair_gap + 0.35)
    ax.invert_yaxis()
    ax.spines["left"].set_visible(False)
    ax.spines["bottom"].set_bounds(0.0, 100.0)
    ax.tick_params(axis="y", length=0, pad=3)
    ax.grid(axis="x", linestyle="--", linewidth=0.45, alpha=0.3, color=PALETTE["gray"])
    ax.set_axisbelow(True)

    handles = [
        mpatches.Patch(color=PALETTE["blue"], label="Training"),
        mpatches.Patch(color=PALETTE["orange"], label="Validation"),
        mpatches.Patch(color=PALETTE["green"], label="Test"),
    ]
    ax.legend(
        handles=handles,
        loc="lower center",
        bbox_to_anchor=(0.45, 1.01),
        ncol=3,
        frameon=False,
        handlelength=1.2,
        columnspacing=1.2,
    )
    fig.subplots_adjust(left=0.14, right=0.98, top=0.88, bottom=0.18)
    return _save_figure(fig, output_dir, "fig_split_ratios_bars")


def _row_heading(fig: plt.Figure, axes, text: str, offset: float) -> None:
    """Center a lettered heading above one row of panels."""
    top = max(ax.get_position().y1 for ax in axes)
    left = min(ax.get_position().x0 for ax in axes)
    right = max(ax.get_position().x1 for ax in axes)
    fig.text((left + right) / 2, top + offset, text, ha="center", va="bottom",
             fontsize=9, fontweight="bold")


def build_fig_rq1_results(
    summary_data: dict[str, dict[str, Any]],
    output_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> tuple[Path, Path]:
    """FIG 2: 1x3 dataset panel (2 stacked rows: NDCG@10 bars + AvgNormPop@10 dots)."""
    configure_ieee_style()
    plt.rcParams.update({key: 8.5 for key in ("axes.titlesize", "axes.labelsize", "xtick.labelsize", "ytick.labelsize", "legend.fontsize")})
    n_ds = len(datasets)
    fig = plt.figure(figsize=(IEEE_DOUBLE_COL_WIDTH, 3.55))
    outer_gs = gridspec.GridSpec(
        2,
        n_ds,
        height_ratios=[1.35, 0.95],
        hspace=0.36,
        wspace=0.14,
    )

    all_ndcg_max = 0.0
    for ds_key, _, _ in datasets:
        idx_map = _index_results(summary_data[ds_key])
        for model_key, _ in RQ1_MODELS:
            entry = idx_map.get(("rq1", model_key))
            if entry is not None:
                val = float(entry.get("mean", {}).get("ndcg@10", 0.0))
                std = float(entry.get("std", {}).get("ndcg@10", 0.0))
                all_ndcg_max = max(all_ndcg_max, val + std)
    ndcg_ylim = max(all_ndcg_max * 1.88, 0.05)

    top_axes, bottom_axes = [], []
    for col, (ds_key, ds_name, _) in enumerate(datasets):
        idx_map = _index_results(summary_data[ds_key])
        ax_top = fig.add_subplot(outer_gs[0, col])
        ax_bot = fig.add_subplot(outer_gs[1, col], sharex=ax_top)
        top_axes.append(ax_top)
        bottom_axes.append(ax_bot)

        x = np.arange(len(RQ1_MODELS))
        ndcg_means: list[float] = []
        ndcg_stds: list[float] = []
        pop_means: list[float] = []
        present_mask: list[bool] = []

        for model_key, _ in RQ1_MODELS:
            entry = idx_map.get(("rq1", model_key))
            if entry is None:
                ndcg_means.append(0.0)
                ndcg_stds.append(0.0)
                pop_means.append(np.nan)
                present_mask.append(False)
            else:
                ndcg_means.append(float(entry.get("mean", {}).get("ndcg@10", 0.0)))
                ndcg_stds.append(float(entry.get("std", {}).get("ndcg@10", 0.0)))
                pop_means.append(float(entry.get("mean", {}).get("avg_norm_pop@10", np.nan)))
                present_mask.append(True)

        valid_ndcgs = [v for v, ok in zip(ndcg_means, present_mask) if ok]
        max_ndcg = max(valid_ndcgs) if valid_ndcgs else None
        bar_colors = [
            PALETTE["green"]
            if (ok and val == max_ndcg)
            else PALETTE["blue"]
            for val, ok in zip(ndcg_means, present_mask)
        ]

        ax_top.bar(
            x,
            ndcg_means,
            width=0.62,
            yerr=ndcg_stds,
            color=bar_colors,
            edgecolor="none",
            capsize=1.8,
            error_kw={"elinewidth": 0.7, "ecolor": "#222222", "capthick": 0.7},
            zorder=3,
        )

        for xi, val, std, ok in zip(x, ndcg_means, ndcg_stds, present_mask):
            if not ok:
                ax_top.text(
                    xi,
                    ndcg_ylim * 0.06,
                    "n/a",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color=PALETTE["gray"],
                )
            else:
                is_best = val == max_ndcg
                ax_top.text(
                    xi,
                    val + std + ndcg_ylim * 0.025,
                    f"{val:.4f}",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    fontweight="bold" if is_best else "normal",
                    color="#111111",
                )

        ax_top.set_ylim(0.0, ndcg_ylim)
        ax_top.grid(axis="y", linestyle="--", linewidth=0.45, alpha=0.35, color=PALETTE["gray"])
        ax_top.set_axisbelow(True)
        ax_top.tick_params(axis="x", labelbottom=False, length=0)
        ax_top.set_title(ds_name, pad=4)
        if col == 0:
            ax_top.set_ylabel("NDCG@10")
        else:
            ax_top.tick_params(axis="y", labelleft=False)

        # Bottom row: AvgNormPop@10 dot-and-stem row
        for xi, pval, ok in zip(x, pop_means, present_mask):
            if ok and not np.isnan(pval):
                ax_bot.vlines(
                    xi,
                    0.0,
                    pval,
                    color=PALETTE["orange"],
                    linewidth=1.1,
                    alpha=0.65,
                    zorder=2,
                )
                ax_bot.scatter(
                    [xi],
                    [pval],
                    color=PALETTE["orange"],
                    edgecolors="white",
                    linewidths=0.6,
                    s=26,
                    zorder=4,
                )
                ax_bot.text(
                    xi,
                    min(pval + 0.06, 1.07),
                    f"{pval:.2f}",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color="#222222",
                )
            else:
                ax_bot.text(
                    xi,
                    0.12,
                    "n/a",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color=PALETTE["gray"],
                )

        ax_bot.set_ylim(0.0, 1.50)
        ax_bot.set_yticks([0.0, 0.5, 1.0])
        ax_bot.grid(axis="y", linestyle="--", linewidth=0.45, alpha=0.35, color=PALETTE["gray"])
        ax_bot.set_axisbelow(True)
        ax_bot.set_xticks(x)
        ax_bot.set_xticklabels([lbl for _, lbl in RQ1_MODELS], rotation=48, ha="right")
        if col == 0:
            ax_bot.set_ylabel("AvgNormPop@10")
        else:
            ax_bot.tick_params(axis="y", labelleft=False)

    legend_handles = [
        mpatches.Patch(color=PALETTE["green"], label="Best NDCG@10"),
        mpatches.Patch(color=PALETTE["blue"], label="Other Models (NDCG@10)"),
        Line2D(
            [0],
            [0],
            marker="o",
            color="none",
            markerfacecolor=PALETTE["orange"],
            markeredgecolor="white",
            markersize=5.5,
            label="AvgNormPop@10",
        ),
    ]
    fig.legend(
        handles=legend_handles,
        loc="lower center",
        bbox_to_anchor=(0.52, 0.97),
        ncol=3,
        frameon=False,
        handlelength=1.4,
        columnspacing=1.5,
    )
    fig.subplots_adjust(left=0.075, right=0.99, top=0.86, bottom=0.19)
    _row_heading(fig, top_axes, "(a) Accuracy: NDCG@10", .055)
    _row_heading(fig, bottom_axes, "(b) Popularity: AvgNormPop@10 (lower is less popular)", .015)
    return _save_figure(fig, output_dir, "fig_rq1_results")


def build_fig_rq2_rq4(
    summary_data: dict[str, dict[str, Any]],
    output_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
    *, summaries_dir: Path = DEFAULT_SUMMARIES_DIR,
) -> tuple[Path, Path]:
    """FIG 3: Panel (a) RQ4 accuracy vs discovery; Panel (b) RQ2/RQ3 comparison."""
    configure_ieee_style()
    plt.rcParams.update({key: 8.5 for key in ("axes.titlesize", "axes.labelsize", "xtick.labelsize", "ytick.labelsize", "legend.fontsize")})
    fig = plt.figure(figsize=(IEEE_DOUBLE_COL_WIDTH, 3.20), layout="constrained")
    outer = gridspec.GridSpec(1, 2, figure=fig, width_ratios=[1.0, 1.18], wspace=0.06)

    # ------------------------------------------------------------------
    # Panel (a): RQ4 delta in {0, 0.5, 1.0} and PersonalFreq
    # ------------------------------------------------------------------
    ax_a = fig.add_subplot(outer[0, 0])
    ax_a_r = ax_a.twinx()
    ax_a_r.spines["top"].set_visible(False)
    ax_a_r.spines["left"].set_visible(False)
    ax_a_r.spines["right"].set_visible(True)
    ax_a_r.spines["right"].set_linewidth(0.6)

    ds_colors = [PALETTE["blue"], PALETTE["orange"], PALETTE["green"]]
    ds_markers = ["o", "s", "^"]
    x_a = np.arange(len(RQ4_SEQUENCE))
    delta_indices = [
        i for i, (model_key, _) in enumerate(RQ4_SEQUENCE) if model_key != "personal_frequency"
    ]
    pf_indices = [
        i for i, (model_key, _) in enumerate(RQ4_SEQUENCE) if model_key == "personal_frequency"
    ]

    max_rq4_ndcg = 0.0
    any_rq4_data = False
    for idx, (ds_key, ds_name, _) in enumerate(datasets):
        idx_map = _index_results(summary_data[ds_key])
        ndcg_vals: list[float] = []
        ndcg_errs: list[float] = []
        disc_vals: list[float] = []
        for model_key, _ in RQ4_SEQUENCE:
            entry = idx_map.get(("rq4", model_key))
            if entry is None:
                ndcg_vals.append(np.nan)
                ndcg_errs.append(0.0)
                disc_vals.append(np.nan)
            else:
                any_rq4_data = True
                mean_d = entry.get("mean", {})
                std_d = entry.get("std", {})
                val = float(mean_d.get("ndcg@10", np.nan))
                err = float(std_d.get("ndcg@10", 0.0))
                disc = float(mean_d.get("discovery_proportion@10", np.nan))
                ndcg_vals.append(val)
                ndcg_errs.append(err)
                disc_vals.append(disc)
                if not np.isnan(val):
                    max_rq4_ndcg = max(max_rq4_ndcg, val + err)

        color = ds_colors[idx % len(ds_colors)]
        marker = ds_markers[idx % len(ds_markers)]
        if delta_indices:
            ax_a.errorbar(
                x_a[delta_indices],
                [ndcg_vals[i] for i in delta_indices],
                yerr=[ndcg_errs[i] for i in delta_indices],
                color=color,
                marker=marker,
                markersize=4.0,
                markerfacecolor=color,
                linewidth=1.3,
                capsize=1.5,
                elinewidth=0.6,
                label=ds_name,
                zorder=4,
            )
            ax_a_r.plot(
                x_a[delta_indices],
                [disc_vals[i] for i in delta_indices],
                color=color,
                linestyle="--",
                marker=marker,
                markersize=3.2,
                markerfacecolor="white",
                markeredgewidth=0.8,
                linewidth=1.0,
                alpha=0.9,
                zorder=3,
            )

        pf_ndcg_valid = [i for i in pf_indices if not np.isnan(ndcg_vals[i])]
        if pf_ndcg_valid:
            ax_a.errorbar(
                x_a[pf_ndcg_valid],
                [ndcg_vals[i] for i in pf_ndcg_valid],
                yerr=[ndcg_errs[i] for i in pf_ndcg_valid],
                color=color,
                linestyle="none",
                marker=marker,
                markersize=4.0,
                markerfacecolor=color,
                capsize=1.5,
                elinewidth=0.6,
                zorder=4,
            )

        pf_disc_valid = [i for i in pf_indices if not np.isnan(disc_vals[i])]
        if pf_disc_valid:
            ax_a_r.plot(
                x_a[pf_disc_valid],
                [disc_vals[i] for i in pf_disc_valid],
                color=color,
                linestyle="none",
                marker=marker,
                markersize=3.2,
                markerfacecolor="white",
                markeredgewidth=0.8,
                alpha=0.9,
                zorder=3,
            )

    if not any_rq4_data:
        ax_a.text(
            0.5,
            0.5,
            "n/a",
            transform=ax_a.transAxes,
            ha="center",
            va="center",
            fontsize=8.5,
            color=PALETTE["gray"],
        )

    if delta_indices and pf_indices:
        sep_x = 0.5 * (delta_indices[-1] + pf_indices[0])
        ax_a.axvline(sep_x, color=PALETTE["gray"], linestyle=":", linewidth=0.7, alpha=0.65)
    ax_a.set_xticks(x_a)
    ax_a.set_xticklabels([lbl for _, lbl in RQ4_SEQUENCE])
    ax_a.set_xlim(-0.25, len(RQ4_SEQUENCE) - 0.75)
    ax_a.set_ylim(0.0, max(max_rq4_ndcg * 1.15, 0.1))
    ax_a_r.set_ylim(-0.04, 1.08)
    ax_a.set_ylabel("NDCG@10 (solid)")
    ax_a_r.set_ylabel("Discovery Prop.@10 (dashed)", labelpad=4)
    ax_a.set_xlabel("Repeat Quota / Baseline")
    ax_a.grid(axis="y", linestyle="--", linewidth=0.45, alpha=0.3, color=PALETTE["gray"])
    ax_a.set_axisbelow(True)
    ax_a.set_title("(a) RQ4: repeat vs. discovery", pad=6, fontweight="bold")

    # ------------------------------------------------------------------
    # Panel (b): RQ2/RQ3 grouped bars per dataset (NDCG@10 & AvgNormPop@10)
    # ------------------------------------------------------------------
    sub_gs = gridspec.GridSpecFromSubplotSpec(
        2, 1, subplot_spec=outer[0, 1], height_ratios=[1.05, 1.0], hspace=0.14
    )
    ax_b_top = fig.add_subplot(sub_gs[0, 0])
    ax_b_bot = fig.add_subplot(sub_gs[1, 0], sharex=ax_b_top)

    variants: tuple[tuple[str, str, str], ...] = (
        ("base_als", "Base ALS", PALETTE["gray"]),
        ("taste_aware", "Taste-Aware", PALETTE["blue"]),
        ("content_hybrid", "ContentHybrid", PALETTE["green"]),
    )

    n_ds = len(datasets)
    n_var = len(variants)
    bar_w = 0.24
    x_groups = np.arange(n_ds)
    offsets = (np.arange(n_var) - (n_var - 1) / 2.0) * (bar_w + 0.02)

    ndcg_matrix = np.full((n_ds, n_var), np.nan)
    ndcg_std_matrix = np.zeros((n_ds, n_var))
    pop_matrix = np.full((n_ds, n_var), np.nan)
    pop_std_matrix = np.zeros((n_ds, n_var))

    for d_idx, (ds_key, _, _) in enumerate(datasets):
        idx_map = _index_results(summary_data[ds_key])
        base_als_key = _resolve_base_als_key(
            idx_map, summaries_dir / ds_key / "val_selected_params.json"
        )
        lookup_keys = {
            "base_als": ("rq1", base_als_key) if base_als_key else None,
            "taste_aware": ("rq2", "taste_aware"),
            "content_hybrid": ("rq3", "content_hybrid"),
        }
        for v_idx, (v_key, _, _) in enumerate(variants):
            lk = lookup_keys[v_key]
            entry = idx_map.get(lk) if lk is not None else None
            if entry is not None:
                ndcg_matrix[d_idx, v_idx] = float(entry.get("mean", {}).get("ndcg@10", np.nan))
                ndcg_std_matrix[d_idx, v_idx] = float(entry.get("std", {}).get("ndcg@10", 0.0))
                pop_matrix[d_idx, v_idx] = float(
                    entry.get("mean", {}).get("avg_norm_pop@10", np.nan)
                )
                pop_std_matrix[d_idx, v_idx] = float(
                    entry.get("std", {}).get("avg_norm_pop@10", 0.0)
                )

    valid_top = ndcg_matrix[~np.isnan(ndcg_matrix)]
    top_ymax = max(float(np.max(valid_top + ndcg_std_matrix[~np.isnan(ndcg_matrix)])) * 1.65, 0.05) if valid_top.size else 0.15

    valid_bot = pop_matrix[~np.isnan(pop_matrix)]
    bot_ymax = max(float(np.max(valid_bot + pop_std_matrix[~np.isnan(pop_matrix)])) * 1.60, 0.5) if valid_bot.size else 1.05

    for v_idx, (_, _, color) in enumerate(variants):
        xs = x_groups + offsets[v_idx]
        vals_t = np.where(np.isnan(ndcg_matrix[:, v_idx]), 0.0, ndcg_matrix[:, v_idx])
        errs_t = np.where(np.isnan(ndcg_matrix[:, v_idx]), 0.0, ndcg_std_matrix[:, v_idx])
        ax_b_top.bar(
            xs,
            vals_t,
            width=bar_w,
            yerr=errs_t,
            color=color,
            edgecolor="none",
            capsize=1.5,
            error_kw={"elinewidth": 0.6, "ecolor": "#222222", "capthick": 0.6},
            zorder=3,
        )

        vals_b = np.where(np.isnan(pop_matrix[:, v_idx]), 0.0, pop_matrix[:, v_idx])
        errs_b = np.where(np.isnan(pop_matrix[:, v_idx]), 0.0, pop_std_matrix[:, v_idx])
        ax_b_bot.bar(
            xs,
            vals_b,
            width=bar_w,
            yerr=errs_b,
            color=color,
            edgecolor="none",
            capsize=1.5,
            error_kw={"elinewidth": 0.6, "ecolor": "#222222", "capthick": 0.6},
            zorder=3,
        )

        for d_idx, xi in enumerate(xs):
            vt = ndcg_matrix[d_idx, v_idx]
            if np.isnan(vt):
                ax_b_top.text(
                    xi,
                    top_ymax * 0.06,
                    "n/a",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color=PALETTE["gray"],
                    fontstyle="italic",
                )
            else:
                ax_b_top.text(
                    xi,
                    vt + ndcg_std_matrix[d_idx, v_idx] + top_ymax * 0.025,
                    f"{vt:.4f}",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color="#111111",
                )

            vb = pop_matrix[d_idx, v_idx]
            if np.isnan(vb):
                ax_b_bot.text(
                    xi,
                    bot_ymax * 0.06,
                    "n/a",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color=PALETTE["gray"],
                    fontstyle="italic",
                )
            else:
                ax_b_bot.text(
                    xi,
                    vb + pop_std_matrix[d_idx, v_idx] + bot_ymax * 0.025,
                    f"{vb:.4f}",
                    ha="center",
                    va="bottom", rotation=90,
                    fontsize=8.5,
                    color="#111111",
                )

    ax_b_top.set_ylim(0.0, top_ymax)
    ax_b_top.set_ylabel("NDCG@10")
    ax_b_top.grid(axis="y", linestyle="--", linewidth=0.45, alpha=0.3, color=PALETTE["gray"])
    ax_b_top.set_axisbelow(True)
    ax_b_top.tick_params(axis="x", labelbottom=False, length=0)
    ax_b_top.set_title("(b) RQ2 and RQ3: accuracy", pad=6, fontweight="bold")
    ax_b_bot.set_title("(c) RQ2 and RQ3: popularity", pad=6, fontweight="bold")

    ax_b_bot.set_ylim(0.0, bot_ymax)
    ax_b_bot.set_ylabel("AvgNormPop@10")
    ax_b_bot.grid(axis="y", linestyle="--", linewidth=0.45, alpha=0.3, color=PALETTE["gray"])
    ax_b_bot.set_axisbelow(True)
    ax_b_bot.set_xticks(x_groups)
    ax_b_bot.set_xticklabels([ds_short for _, _, ds_short in datasets])

    # Single-row shared legend above both panels, below nothing (titles sit below legend)
    shared_handles = [
        Line2D(
            [0],
            [0],
            color=ds_colors[i % len(ds_colors)],
            marker=ds_markers[i % len(ds_markers)],
            markersize=3.8,
            linewidth=1.2,
            label=ds_short,
        )
        for i, (_, _, ds_short) in enumerate(datasets)
    ] + [
        mpatches.Patch(color=color, label=label)
        for _, label, color in variants
    ]
    fig.legend(
        handles=shared_handles,
        loc="outside upper center",
        ncol=len(shared_handles),
        frameon=False,
        handlelength=1.3,
        handletextpad=0.45,
        columnspacing=1.1,
        fontsize=8.5,
    )

    return _save_figure(fig, output_dir, "fig_rq2_rq4")



VARIANTS = ("full_hybrid", "no_taste", "no_entropy", "no_content", "taste_only", "base_cf_only")
VARIANT_LABELS = ("Full hybrid", "No taste", "No entropy", "No content", "Taste only", "Base CF only")
CONTRASTS = (
    ("discovery", "als_log", "als_raw", "ndcg@10", "(a) ALS log − raw   ·   NDCG@10"),
    ("discovery", "full_hybrid", "ablation_base_cf_only", "avg_norm_pop@10",
     "(b) Full hybrid − base CF   ·   AvgNormPop@10"),
    ("full_warm", "repeat_delta_10", "repeat_delta_0", "ndcg@10", "(c) δ=1 − δ=0   ·   NDCG@10"),
    ("full_warm", "repeat_delta_10", "repeat_delta_0", "discovery_proportion@10",
     "(d) δ=1 − δ=0   ·   DiscoveryProp@10"),
)


def _difference_axis(ax, labels):
    ax.axvline(0, color=PALETTE["gray"], lw=0.8, zorder=0)
    ax.set_yticks(range(len(labels)), labels, fontsize=8.5)
    ax.set_ylim(len(labels) - 0.5, -0.5)
    ax.tick_params(axis="y", length=0)
    ax.tick_params(axis="x", labelsize=8.5, length=2)
    ax.locator_params(axis="x", nbins=4)
    ax.spines[["top", "left", "right"]].set_visible(False)
    ax.grid(False)


def build_fig_ablation(root: Path, output_dir: Path, datasets=DATASETS_ORDER):
    configure_ieee_style()
    plt.rcParams.update({key: 8.5 for key in ("axes.titlesize", "axes.labelsize", "xtick.labelsize", "ytick.labelsize", "legend.fontsize")})
    fig, axes = plt.subplots(2, len(datasets), squeeze=False, sharex="row",
                             figsize=(IEEE_DOUBLE_COL_WIDTH, 3.65))
    fig.subplots_adjust(left=.14, right=.98, top=.87, bottom=.11, hspace=.85, wspace=.18)
    for col, (key, name, _) in enumerate(datasets):
        data = _load_json(root / key / "ablation_summary.json")["discovery_ablation_summary"]
        for row, (metric, label, color) in enumerate((
            ("ndcg@10", "ΔNDCG@10", "blue"), ("avg_norm_pop@10", "ΔAvgNormPop@10", "orange")
        )):
            ax = axes[row, col]
            ax.set_title(name, fontsize=8.5, pad=4)
            _difference_axis(ax, VARIANT_LABELS)
            ax.tick_params(labelleft=col == 0)
            ax.locator_params(axis="x", nbins=3)
            ax.set_xlabel(label, fontsize=8.5, labelpad=1)
            ref = data["full_hybrid"]["mean"][metric]
            for i, variant in enumerate(VARIANTS):
                entry = data.get("ablation_" + variant if i else variant)
                if entry is None:
                    ax.text(.95, i, "n/a", transform=ax.get_yaxis_transform(),
                            ha="right", va="center", fontsize=8.5)
                    continue
                ax.errorbar(entry["mean"][metric] - ref, i, xerr=entry["std"][metric],
                            fmt="o", ms=4, lw=1, capsize=2, color=PALETTE[color if i else "green"])
    _row_heading(fig, axes[0], "(a) Accuracy: change in NDCG@10 against the full hybrid", .055)
    _row_heading(fig, axes[1], "(b) Popularity: change in AvgNormPop@10 against the full hybrid", .055)
    return _save_figure(fig, output_dir, "fig_ablation")


def build_fig_significance(root: Path, output_dir: Path, datasets=DATASETS_ORDER):
    configure_ieee_style()
    plt.rcParams.update({key: 8.5 for key in ("axes.titlesize", "axes.labelsize", "xtick.labelsize", "ytick.labelsize", "legend.fontsize")})
    fig, axes = plt.subplots(len(CONTRASTS), figsize=(IEEE_DOUBLE_COL_WIDTH, 3.97))
    fig.subplots_adjust(left=.15, right=.79, top=.94, bottom=.06, hspace=1.08)
    lookup = {}
    for key, _, _ in datasets:
        for regime in ("discovery", "full_warm"):
            for c in _load_json(root / key / f"significance_{regime}.json")["comparisons"]:
                lookup[key, regime, c["model_a"], c["model_b"], c["metric"]] = c
    for ax, (regime, a, b, metric, title) in zip(axes, CONTRASTS):
        _difference_axis(ax, [name for _, name, _ in datasets])
        ax.set_title(title, loc="left", fontsize=8.5, weight="bold", pad=3)
        for i, (key, _, _) in enumerate(datasets):
            c = lookup[key, regime, a, b, metric]
            color = PALETTE[("blue", "orange", "green")[i]]
            ax.hlines(i, c["ci_low"], c["ci_high"], color=color, lw=1.6)
            ax.plot(c["mean_diff"], i, "o", color=color, ms=4)
            p = c["p_holm_family"]
            mark = "†" if c["significant_family"] != c["ci_excludes_zero"] else ""
            for x, header, value in ((1.15, "p_Holm", "<0.001" if p < .001 else f"{p:.3f}"),
                                     (1.29, "r", f"{c['rank_biserial_r']:.3f}")):
                if i == 0:
                    ax.text(x, 1.08, header, transform=ax.transAxes, ha="right", fontsize=8.5)
                ax.text(x, i, value, transform=ax.get_yaxis_transform(), ha="right",
                        va="center", fontsize=8.5)
            ax.text(1.16, i, mark, transform=ax.get_yaxis_transform(), va="center", fontsize=8.5)
    return _save_figure(fig, output_dir, "fig_significance")


def build_all_figures(
    reports_dir: Path = DEFAULT_REPORTS_DIR,
    summaries_dir: Path = DEFAULT_SUMMARIES_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> list[Path]:
    """Generate all IEEE figures (PDF + PNG) and return created paths."""
    verify_data = load_verify_reports(reports_dir, datasets=datasets)
    summary_data = load_summary_reports(summaries_dir, datasets=datasets)

    outputs: list[Path] = []
    outputs.extend(build_fig_split_ratios(verify_data, output_dir, datasets=datasets))
    outputs.extend(build_fig_split_ratios_bars(verify_data, output_dir, datasets=datasets))
    outputs.extend(build_fig_rq1_results(summary_data, output_dir, datasets=datasets))
    outputs.extend(build_fig_rq2_rq4(summary_data, output_dir, datasets=datasets, summaries_dir=summaries_dir))
    root = reports_dir / "v10_summaries"
    outputs.extend(build_fig_ablation(root, output_dir, datasets))
    outputs.extend(build_fig_significance(root, output_dir, datasets))
    return outputs


def _parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate IEEE PDF and PNG figures from verified v1.0 JSON reports."
    )
    parser.add_argument(
        "--reports-dir",
        type=Path,
        default=DEFAULT_REPORTS_DIR,
        help="Directory containing verify_<dataset>.json files.",
    )
    parser.add_argument(
        "--summaries-dir",
        type=Path,
        default=DEFAULT_SUMMARIES_DIR,
        help="Directory containing <dataset>/summary_mean_std.json files.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory for PDF and PNG figures.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv)
    outputs = build_all_figures(
        reports_dir=args.reports_dir,
        summaries_dir=args.summaries_dir,
        output_dir=args.output_dir,
    )
    for path in outputs:
        print(path)
    verify_data = load_verify_reports(args.reports_dir)
    for line in format_split_caption_lines(verify_data):
        print(line)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
