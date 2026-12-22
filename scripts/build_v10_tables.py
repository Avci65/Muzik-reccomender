"""Build v1.0 ablation and paired significance tables (LaTeX & Markdown)
from verified JSON summaries under ``docs/reports/v10_summaries/``.

No numbers, p-values, or citations are fabricated; any missing required value
is emitted explicitly as ``[[MISSING:<description>]]``.

Usage:
    python scripts/build_v10_tables.py
    python scripts/build_v10_tables.py --input-dir <dir> --output-dir <dir>
"""

from __future__ import annotations

import argparse
import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_INPUT_DIR = REPO_ROOT / "docs" / "reports" / "v10_summaries"
DEFAULT_OUTPUT_DIR = REPO_ROOT / "report" / "tables"

DATASETS_ORDER: tuple[tuple[str, str, str], ...] = (
    ("music4all_onion", "Music4All-Onion", "M4A"),
    ("lfm_beyms", "LFM-BeyMS", "LFM"),
    ("yambda", "Yambda-50M", "Yambda"),
)

ABLATION_VARIANT_ORDER: tuple[str, ...] = (
    "als_raw",
    "als_binary",
    "als_log",
    "item_knn",
    "ablation_base_cf_only",
    "ablation_taste_only",
    "ablation_no_entropy",
    "ablation_no_taste",
    "ablation_no_content",
    "ablation_full_hybrid",
    "full_hybrid",
)

SIGNIFICANCE_PROTOCOLS: tuple[tuple[str, str], ...] = (
    ("discovery", "significance_discovery.json"),
    ("full_warm", "significance_full_warm.json"),
)

COMPACT_SIGNIFICANCE_PAIRS: tuple[tuple[str, str, str], ...] = (
    ("discovery", "als_log", "als_raw"),
    ("discovery", "als_log", "als_binary"),
    ("discovery", "item_knn", "als_log"),
    ("discovery", "full_hybrid", "ablation_base_cf_only"),
    ("full_warm", "repeat_delta_10", "repeat_delta_0"),
)

_MAGNITUDE_SHORT = {
    "negligible": "neg.",
    "small": "small",
    "medium": "med.",
    "large": "large",
}


def missing_token(desc: str) -> str:
    """Return the standardized missing-value marker."""
    return f"[[MISSING:{desc}]]"


def escape_latex(text: str) -> str:
    """Escape special LaTeX characters in plain text."""
    replacements = (
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("$", r"\$"),
        ("#", r"\#"),
        ("_", r"\_"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\textasciitilde{}"),
        ("^", r"\textasciicircum{}"),
    )
    out = text
    for old, new in replacements:
        out = out.replace(old, new)
    return out


def format_float_4(val: Any, desc: str) -> str:
    """Format a scalar to 4 decimal places or return a MISSING marker."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return missing_token(desc)
    return f"{float(val):.4f}"


def format_mean_std(
    mean_val: Any,
    std_val: Any,
    desc: str,
    *,
    require_std: bool = True,
    latex: bool = False,
) -> str:
    """Format ``mean ± std`` (or ``mean`` when std is optional and absent)."""
    if mean_val is None or (isinstance(mean_val, float) and math.isnan(mean_val)):
        return missing_token(f"{desc}_mean")
    mean_str = f"{float(mean_val):.4f}"
    if std_val is None or (isinstance(std_val, float) and math.isnan(std_val)):
        if require_std:
            return f"{mean_str} {missing_token(f'{desc}_std')}"
        return mean_str
    sep = r" $\pm$ " if latex else " ± "
    return f"{mean_str}{sep}{float(std_val):.4f}"


def format_signed_metric(val: Any, desc: str) -> str:
    """Format small signed deltas/CI bounds without misleading -0.0000."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        return missing_token(desc)
    fval = float(val)
    if fval == 0.0:
        return "+0.0000"
    if abs(fval) < 1e-4:
        return f"{fval:+.1e}"
    return f"{fval:+.4f}"


def format_p_value(val: Any, desc: str, *, latex: bool = False) -> str:
    """Format Holm-adjusted p-value: ``<0.001`` below 0.001, else 3 decimals."""
    if val is None or (isinstance(val, float) and math.isnan(val)):
        tok = missing_token(desc)
        return escape_latex(tok) if latex else tok
    fval = float(val)
    if fval < 0.001:
        return "$<0.001$" if latex else "<0.001"
    return f"{fval:.3f}"


def format_rank_biserial(r_val: Any, mag: Any, desc: str, *, short_mag: bool = False) -> str:
    """Format rank-biserial correlation to 4 decimals with optional magnitude tag."""
    if r_val is None or (isinstance(r_val, float) and math.isnan(r_val)):
        return missing_token(desc)
    fval = float(r_val)
    if fval == 0.0:
        r_str = "+0.0000"
    else:
        r_str = f"{fval:+.4f}"
        if r_str == "-0.0000":
            r_str = "+0.0000"
    if isinstance(mag, str) and mag:
        label = _MAGNITUDE_SHORT.get(mag, mag) if short_mag else mag
        return f"{r_str} ({label})"
    return r_str


def _load_json(path: Path) -> dict[str, Any] | None:
    if not path.exists():
        return None
    return json.loads(path.read_text(encoding="utf-8"))


@dataclass
class DatasetBundle:
    """Loaded JSON summaries and metadata for one dataset."""

    key: str
    display_name: str
    short_name: str
    ablation: dict[str, Any] | None
    significance: dict[str, dict[str, Any] | None]


def load_dataset_bundles(
    input_dir: Path,
    datasets: tuple[tuple[str, str, str], ...] = DATASETS_ORDER,
) -> list[DatasetBundle]:
    """Load available dataset JSON bundles from ``input_dir``."""
    bundles: list[DatasetBundle] = []
    for ds_key, display_name, short_name in datasets:
        ds_dir = input_dir / ds_key
        if not ds_dir.exists():
            continue
        ablation = _load_json(ds_dir / "ablation_summary.json")
        sig_map: dict[str, dict[str, Any] | None] = {}
        for proto_key, filename in SIGNIFICANCE_PROTOCOLS:
            sig_map[proto_key] = _load_json(ds_dir / filename)
        bundles.append(
            DatasetBundle(
                key=ds_key,
                display_name=display_name,
                short_name=short_name,
                ablation=ablation,
                significance=sig_map,
            )
        )
    if not bundles:
        raise FileNotFoundError(
            f"No dataset directories found under {input_dir}"
        )
    return bundles


def _resolve_n_users(
    bundle: DatasetBundle,
    protocol: str,
) -> int | str:
    """Resolve n_users from ablation_summary or significance JSON."""
    if bundle.ablation is not None:
        key = f"n_users_{protocol}"
        val = bundle.ablation.get(key)
        if isinstance(val, int) and val > 0:
            return val
    sig = bundle.significance.get(protocol)
    if sig is not None:
        comps = sig.get("comparisons", [])
        vals = {c.get("n_users") for c in comps if isinstance(c.get("n_users"), int)}
        if len(vals) == 1:
            return next(iter(vals))
    return missing_token(f"{bundle.key}_n_users_{protocol}")


def _resolve_config_sha8(bundle: DatasetBundle) -> str:
    if bundle.ablation is not None:
        sha = bundle.ablation.get("config_sha256")
        if isinstance(sha, str) and len(sha) >= 8:
            return sha[:8]
    return missing_token(f"{bundle.key}_config_sha256")


def _resolve_seeds(bundle: DatasetBundle) -> list[int] | str:
    if bundle.ablation is not None:
        seeds = bundle.ablation.get("seeds")
        if isinstance(seeds, list) and seeds:
            return [int(s) for s in seeds]
    return missing_token(f"{bundle.key}_seeds")


def _ordered_ablation_variants(summary_dict: dict[str, Any]) -> list[str]:
    ordered = [v for v in ABLATION_VARIANT_ORDER if v in summary_dict]
    extras = sorted(k for k in summary_dict if k not in ordered)
    return ordered + extras


def _variants_equal(
    summary_dict: dict[str, Any],
    var_a: str,
    var_b: str,
    metrics: tuple[str, ...] = (
        "ndcg@10",
        "recall@10",
        "avg_norm_pop@10",
        "catalog_coverage@10",
    ),
) -> bool:
    if var_a not in summary_dict or var_b not in summary_dict:
        return False
    a_mean = summary_dict[var_a].get("mean", {})
    b_mean = summary_dict[var_b].get("mean", {})
    a_std = summary_dict[var_a].get("std", {})
    b_std = summary_dict[var_b].get("std", {})
    for m in metrics:
        if a_mean.get(m) != b_mean.get(m) or a_std.get(m) != b_std.get(m):
            return False
    return True


def build_ablation_rows(
    bundles: list[DatasetBundle],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract ablation table rows and per-dataset metadata notes."""
    rows: list[dict[str, Any]] = []
    meta_notes: list[dict[str, Any]] = []

    for bundle in bundles:
        abl = bundle.ablation
        n_users = _resolve_n_users(bundle, "discovery")
        sha8 = _resolve_config_sha8(bundle)
        seeds = _resolve_seeds(bundle)

        if abl is None:
            meta_notes.append(
                {
                    "dataset": bundle.display_name,
                    "dataset_key": bundle.key,
                    "n_users": n_users,
                    "seeds": seeds,
                    "config_sha8": sha8,
                    "taste_source": missing_token(f"{bundle.key}_taste_source"),
                    "hyperparams": {},
                    "missing_no_content": False,
                    "taste_eq_no_entropy": False,
                    "base_cf_eq_variant": None,
                }
            )
            rows.append(
                {
                    "dataset": bundle.display_name,
                    "dataset_key": bundle.key,
                    "variant": missing_token(f"{bundle.key}_ablation_summary"),
                    "ndcg_mean": None,
                    "ndcg_std": None,
                    "recall_mean": None,
                    "recall_std": None,
                    "pop_mean": None,
                    "pop_std": None,
                    "cov_mean": None,
                    "cov_std": None,
                    "note_marks": [],
                }
            )
            continue

        hyper = abl.get("ablation_hyperparams", {})
        disc_summary = abl.get("discovery_ablation_summary", {})
        taste_source = hyper.get(
            "taste_source", missing_token(f"{bundle.key}_taste_source")
        )
        has_content = hyper.get("has_content")
        gamma = hyper.get("gamma")
        missing_no_content = (
            ("ablation_no_content" not in disc_summary)
            and (has_content is False or gamma == 0 or gamma == 0.0)
        )
        taste_eq_no_entropy = _variants_equal(
            disc_summary, "ablation_taste_only", "ablation_no_entropy"
        )
        base_cf_name = hyper.get("base_cf")
        base_cf_key = f"als_{base_cf_name}" if isinstance(base_cf_name, str) else None
        base_cf_eq = (
            base_cf_key
            if base_cf_key
            and _variants_equal(disc_summary, "ablation_base_cf_only", base_cf_key)
            else None
        )

        meta_notes.append(
            {
                "dataset": bundle.display_name,
                "dataset_key": bundle.key,
                "n_users": n_users,
                "seeds": seeds,
                "config_sha8": sha8,
                "taste_source": taste_source,
                "hyperparams": hyper,
                "missing_no_content": missing_no_content,
                "taste_eq_no_entropy": taste_eq_no_entropy,
                "base_cf_eq_variant": base_cf_eq,
            }
        )

        for variant in _ordered_ablation_variants(disc_summary):
            entry = disc_summary[variant]
            mean_d = entry.get("mean", {})
            std_d = entry.get("std", {})
            marks: list[str] = []
            if taste_eq_no_entropy and variant in (
                "ablation_taste_only",
                "ablation_no_entropy",
            ):
                marks.append("*")
            rows.append(
                {
                    "dataset": bundle.display_name,
                    "dataset_key": bundle.key,
                    "variant": variant,
                    "ndcg_mean": mean_d.get("ndcg@10"),
                    "ndcg_std": std_d.get("ndcg@10"),
                    "recall_mean": mean_d.get("recall@10"),
                    "recall_std": std_d.get("recall@10"),
                    "pop_mean": mean_d.get("avg_norm_pop@10"),
                    "pop_std": std_d.get("avg_norm_pop@10"),
                    "cov_mean": mean_d.get("catalog_coverage@10"),
                    "cov_std": std_d.get("catalog_coverage@10"),
                    "note_marks": marks,
                }
            )

    return rows, meta_notes


def _format_ablation_notes(meta_notes: list[dict[str, Any]], *, latex: bool) -> list[str]:
    lines: list[str] = []
    ds_parts: list[str] = []
    extra_parts: list[str] = []

    for m in meta_notes:
        n_u = (
            f"{m['n_users']:,}"
            if isinstance(m["n_users"], int)
            else str(m["n_users"])
        )
        seeds_str = (
            "[" + ", ".join(str(s) for s in m["seeds"]) + "]"
            if isinstance(m["seeds"], list)
            else str(m["seeds"])
        )
        hp = m["hyperparams"]
        base_cf = hp.get("base_cf", missing_token(f"{m['dataset_key']}_base_cf"))
        lam = hp.get("lambda1", missing_token(f"{m['dataset_key']}_lambda1"))
        beta = hp.get("beta", missing_token(f"{m['dataset_key']}_beta"))
        gamma = hp.get("gamma", missing_token(f"{m['dataset_key']}_gamma"))
        taste = m["taste_source"]
        sha8 = m["config_sha8"]

        if latex:
            ds_parts.append(
                rf"\textbf{{{escape_latex(m['dataset'])}}}: $N_{{\text{{users}}}}={escape_latex(n_u)}$, "
                rf"seeds \texttt{{{escape_latex(seeds_str)}}}, "
                rf"\texttt{{config\_sha256[:8]={escape_latex(str(sha8))}}}, "
                rf"base\_cf=\texttt{{{escape_latex(str(base_cf))}}}, "
                rf"$\lambda_1={escape_latex(str(lam))}$, $\beta={escape_latex(str(beta))}$, $\gamma={escape_latex(str(gamma))}$, "
                rf"taste\_source=\texttt{{{escape_latex(str(taste))}}}"
            )
        else:
            ds_parts.append(
                f"**{m['dataset']}**: n_users={n_u}, seeds={seeds_str}, "
                f"config_sha256[:8]={sha8}, base_cf={base_cf}, "
                f"lambda1={lam}, beta={beta}, gamma={gamma}, taste_source={taste}"
            )

        if m["missing_no_content"]:
            if latex:
                extra_parts.append(
                    rf"On {escape_latex(m['dataset'])}, $\gamma=0$ (\texttt{{has\_content=false}}), "
                    r"so \texttt{ablation\_no\_content} (and \texttt{ablation\_no\_taste}) are omitted."
                )
            else:
                extra_parts.append(
                    f"On {m['dataset']}, gamma=0 (has_content=false), so `ablation_no_content` (and `ablation_no_taste`) are omitted."
                )
        if m["taste_eq_no_entropy"]:
            if latex:
                extra_parts.append(
                    rf"$^*$On {escape_latex(m['dataset'])}, \texttt{{ablation\_taste\_only}} and "
                    r"\texttt{ablation\_no\_entropy} yield identical values because $\gamma=0$ (and $\beta=0$ in both variants)."
                )
            else:
                extra_parts.append(
                    f"*On {m['dataset']}, `ablation_taste_only` == `ablation_no_entropy` because gamma=0 (and beta=0 in both variants)."
                )
        if m["base_cf_eq_variant"]:
            if latex:
                extra_parts.append(
                    rf"On {escape_latex(m['dataset'])}, \texttt{{ablation\_base\_cf\_only}} matches \texttt{{{escape_latex(m['base_cf_eq_variant'])}}}."
                )
            else:
                extra_parts.append(
                    f"On {m['dataset']}, `ablation_base_cf_only` == `{m['base_cf_eq_variant']}`."
                )

    lines.append("; ".join(ds_parts) + ".")
    if extra_parts:
        lines.append(" ".join(extra_parts))
    return lines


def render_ablation_markdown(
    rows: list[dict[str, Any]],
    meta_notes: list[dict[str, Any]],
) -> str:
    """Render ablation summary as GitHub-flavored Markdown."""
    lines = [
        "# v1.0 Leave-One-Out Discovery Ablation Summary",
        "",
        "| Dataset | Variant | NDCG@10 (mean ± std) | Recall@10 (mean ± std) | AvgNormPop@10 (mean ± std) | Cov@10 (mean ± std) |",
        "| :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        mark = "".join(r["note_marks"])
        variant_disp = f"`{r['variant']}`{mark}"
        ndcg = format_mean_std(r["ndcg_mean"], r["ndcg_std"], "ndcg@10", require_std=True)
        recall = format_mean_std(r["recall_mean"], r["recall_std"], "recall@10", require_std=True)
        pop = format_mean_std(r["pop_mean"], r["pop_std"], "avg_norm_pop@10", require_std=False)
        cov = format_mean_std(r["cov_mean"], r["cov_std"], "catalog_coverage@10", require_std=False)
        lines.append(
            f"| {r['dataset']} | {variant_disp} | {ndcg} | {recall} | {pop} | {cov} |"
        )
    lines.append("")
    lines.append("**Notes:**")
    for note in _format_ablation_notes(meta_notes, latex=False):
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def render_ablation_latex(
    rows: list[dict[str, Any]],
    meta_notes: list[dict[str, Any]],
) -> str:
    """Render ablation summary as a complete IEEEtran ``table*`` block."""
    # Group consecutive rows by dataset for clean \multirow formatting
    grouped: list[tuple[str, list[dict[str, Any]]]] = []
    for r in rows:
        if grouped and grouped[-1][0] == r["dataset"]:
            grouped[-1][1].append(r)
        else:
            grouped.append((r["dataset"], [r]))

    out: list[str] = [
        r"\begin{table*}[t]",
        r"\centering",
        r"\caption{Leave-One-Out Discovery Ablation Results on \texttt{test\_final} ($K=10$, \texttt{mean $\pm$ std})}",
        r"\label{tab:v10_ablation}",
        r"\scriptsize",
        r"\setlength{\tabcolsep}{3.5pt}",
        r"\begin{tabularx}{\textwidth}{@{}l >{\raggedright\arraybackslash}X c c c c@{}}",
        r"\toprule",
        r"\textbf{Dataset} & \textbf{Variant} & \textbf{NDCG@10} & \textbf{Recall@10} & \textbf{AvgNormPop@10} & \textbf{Cov@10} \\",
        r"\midrule",
    ]

    for g_idx, (ds_name, ds_rows) in enumerate(grouped):
        n_rows = len(ds_rows)
        for i, r in enumerate(ds_rows):
            ds_cell = (
                rf"\multirow{{{n_rows}}}{{*}}{{\texttt{{{escape_latex(ds_name)}}}}}"
                if i == 0
                else ""
            )
            mark = "".join(r["note_marks"])
            mark_tex = r"$^*$" if "*" in mark else ""
            var_cell = rf"\texttt{{{escape_latex(r['variant'])}}}{mark_tex}"
            ndcg = format_mean_std(r["ndcg_mean"], r["ndcg_std"], "ndcg@10", require_std=True, latex=True)
            recall = format_mean_std(r["recall_mean"], r["recall_std"], "recall@10", require_std=True, latex=True)
            pop = format_mean_std(r["pop_mean"], r["pop_std"], "avg_norm_pop@10", require_std=False, latex=True)
            cov = format_mean_std(r["cov_mean"], r["cov_std"], "catalog_coverage@10", require_std=False, latex=True)
            out.append(
                f"{ds_cell} & {var_cell} & {ndcg} & {recall} & {pop} & {cov} \\\\"
            )
        if g_idx < len(grouped) - 1:
            out.append(r"\midrule")

    notes_text = " ".join(_format_ablation_notes(meta_notes, latex=True))
    out.extend(
        [
            r"\bottomrule",
            rf"\multicolumn{{6}}{{@{{}}p{{\textwidth}}@{{}}}}{{\scriptsize \textbf{{Note:}} {notes_text}}}",
            r"\end{tabularx}",
            r"\end{table*}",
        ]
    )
    return "\n".join(out) + "\n"


def build_significance_rows(
    bundles: list[DatasetBundle],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Extract paired significance rows (discovery & full_warm) and metadata."""
    rows: list[dict[str, Any]] = []
    meta_notes: list[dict[str, Any]] = []

    for bundle in bundles:
        sha8 = _resolve_config_sha8(bundle)
        seeds = _resolve_seeds(bundle)
        n_disc = _resolve_n_users(bundle, "discovery")
        n_fw = _resolve_n_users(bundle, "full_warm")

        family_sizes: dict[str, Any] = {}
        n_boot: int | str = missing_token(f"{bundle.key}_n_bootstrap")
        alpha_val: float | str = missing_token(f"{bundle.key}_alpha")

        for proto_key, _ in SIGNIFICANCE_PROTOCOLS:
            sig = bundle.significance.get(proto_key)
            if sig is None:
                family_sizes[proto_key] = missing_token(f"{bundle.key}_{proto_key}_family")
                continue
            family_sizes[proto_key] = sig.get(
                "n_comparisons_family", len(sig.get("comparisons", []))
            )
            if isinstance(sig.get("n_bootstrap"), int):
                n_boot = sig["n_bootstrap"]
            if isinstance(sig.get("alpha"), (int, float)):
                alpha_val = sig["alpha"]

            for comp in sig.get("comparisons", []):
                ci_sig = comp.get("ci_excludes_zero")
                fam_sig = comp.get("significant_family")
                pm_sig = comp.get("significant_per_metric")
                ci_vs_wilcoxon_conflict = (
                    isinstance(ci_sig, bool)
                    and isinstance(fam_sig, bool)
                    and (ci_sig != fam_sig)
                )
                per_metric_diff = (
                    isinstance(fam_sig, bool)
                    and isinstance(pm_sig, bool)
                    and (fam_sig != pm_sig)
                )
                rows.append(
                    {
                        "dataset": bundle.display_name,
                        "dataset_short": bundle.short_name,
                        "dataset_key": bundle.key,
                        "protocol": proto_key,
                        "model_a": comp.get("model_a", missing_token("model_a")),
                        "model_b": comp.get("model_b", missing_token("model_b")),
                        "metric": comp.get("metric", missing_token("metric")),
                        "mean_diff": comp.get("mean_diff"),
                        "ci_low": comp.get("ci_low"),
                        "ci_high": comp.get("ci_high"),
                        "p_holm_family": comp.get("p_holm_family"),
                        "p_holm_per_metric": comp.get("p_holm_per_metric"),
                        "rank_biserial_r": comp.get("rank_biserial_r"),
                        "rank_biserial_magnitude": comp.get("rank_biserial_magnitude"),
                        "ci_excludes_zero": ci_sig,
                        "significant_family": fam_sig,
                        "significant_per_metric": pm_sig,
                        "ci_conflict": ci_vs_wilcoxon_conflict,
                        "per_metric_diff": per_metric_diff,
                    }
                )

        meta_notes.append(
            {
                "dataset": bundle.display_name,
                "dataset_key": bundle.key,
                "n_users_discovery": n_disc,
                "n_users_full_warm": n_fw,
                "seeds": seeds,
                "config_sha8": sha8,
                "family_sizes": family_sizes,
                "n_bootstrap": n_boot,
                "alpha": alpha_val,
            }
        )

    return rows, meta_notes


def filter_compact_significance_rows(
    rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """Return the compact subset of significance rows for the main IEEE text."""
    allowed = set(COMPACT_SIGNIFICANCE_PAIRS)
    return [
        r
        for r in rows
        if (r["protocol"], r["model_a"], r["model_b"]) in allowed
    ]


def _format_significance_notes(
    rows: list[dict[str, Any]],
    meta_notes: list[dict[str, Any]],
    *,
    latex: bool,
    total_rows: int | None = None,
) -> list[str]:
    ds_parts: list[str] = []
    for m in meta_notes:
        n_d = (
            f"{m['n_users_discovery']:,}"
            if isinstance(m["n_users_discovery"], int)
            else str(m["n_users_discovery"])
        )
        n_f = (
            f"{m['n_users_full_warm']:,}"
            if isinstance(m["n_users_full_warm"], int)
            else str(m["n_users_full_warm"])
        )
        seeds_str = (
            "[" + ", ".join(str(s) for s in m["seeds"]) + "]"
            if isinstance(m["seeds"], list)
            else str(m["seeds"])
        )
        fam_d = m["family_sizes"].get("discovery", "?")
        fam_f = m["family_sizes"].get("full_warm", "?")
        sha8 = m["config_sha8"]

        if latex:
            ds_parts.append(
                rf"\textbf{{{escape_latex(m['dataset'])}}}: "
                rf"$N_{{\text{{disc}}}}={escape_latex(n_d)}$, $N_{{\text{{warm}}}}={escape_latex(n_f)}$, "
                rf"seeds \texttt{{{escape_latex(seeds_str)}}}, "
                rf"\texttt{{config\_sha256[:8]={escape_latex(str(sha8))}}}, "
                rf"Holm families $m_{{\text{{disc}}}}={fam_d}$, $m_{{\text{{warm}}}}={fam_f}$"
            )
        else:
            ds_parts.append(
                f"**{m['dataset']}**: n_users_discovery={n_d}, n_users_full_warm={n_f}, "
                f"seeds={seeds_str}, config_sha256[:8]={sha8}, "
                f"Holm families: discovery={fam_d}, full_warm={fam_f}"
            )

    n_boot = meta_notes[0]["n_bootstrap"] if meta_notes else 2000
    alpha = meta_notes[0]["alpha"] if meta_notes else 0.05
    n_conflicts = sum(1 for r in rows if r["ci_conflict"])
    n_pm_diff = sum(1 for r in rows if r["per_metric_diff"])

    lines = ["; ".join(ds_parts) + "."]
    if total_rows is not None and total_rows != len(rows):
        if latex:
            lines.append(
                rf"Compact subset ({len(rows)} of {total_rows} rows: RQ1 base comparisons, "
                r"\texttt{full\_hybrid} vs.\ \texttt{ablation\_base\_cf\_only}, and "
                r"\texttt{repeat\_delta\_10} vs.\ \texttt{repeat\_delta\_0}); "
                rf"full {total_rows}-row table in \texttt{{report/tables/v10\_significance.tex}}."
            )
        else:
            lines.append(
                f"Compact subset ({len(rows)} of {total_rows} rows: RQ1 base comparisons, "
                "`full_hybrid` vs `ablation_base_cf_only`, and `repeat_delta_10` vs `repeat_delta_0`); "
                f"full {total_rows}-row table in `report/tables/v10_significance.tex`."
            )
    if latex:
        lines.append(
            rf"Paired user-level tests across seed-averaged scores ($\alpha={alpha}$, {n_boot} bootstrap resamples, Holm--Bonferroni family correction; \texttt{{M4A}}=Music4All-Onion, \texttt{{LFM}}=LFM-BeyMS, \texttt{{Yambda}}=Yambda-50M). "
            r"Values are rounded ($p_{\text{holm}} < 0.001$ shown as $<0.001$, otherwise 3 decimals; $r$ to 4 decimals; $\Delta$ and CI to 4 decimals, or scientific notation for $0 < |x| < 10^{-4}$); exact values are in \texttt{docs/reports/v10\_summaries/*/significance\_*.json}. "
            rf"$^\dagger$95\% bootstrap CI (\texttt{{ci\_excludes\_zero}}) and Holm-adjusted Wilcoxon (\texttt{{significant\_family}}) decisions diverge ({n_conflicts} rows); Wilcoxon is sensitive to ranks/median, whereas bootstrap is sensitive to the mean difference. "
            rf"$^\ddagger$Marks rows where \texttt{{significant\_per\_metric}} differs from \texttt{{significant\_family}} ({n_pm_diff} rows)."
        )
    else:
        lines.append(
            f"Paired user-level tests across seed-averaged scores (alpha={alpha}, {n_boot} bootstrap resamples, Holm-Bonferroni family correction). "
            "Values are rounded (`p_holm < 0.001` shown as `<0.001`, otherwise 3 decimals; `r` to 4 decimals; `Δ` and CI to 4 decimals, or scientific notation for `0 < |x| < 1e-4`); exact values are in `docs/reports/v10_summaries/*/significance_*.json`. "
            f"`†` 95% bootstrap CI (`ci_excludes_zero`) and Holm-adjusted Wilcoxon (`significant_family`) decisions diverge ({n_conflicts} rows); Wilcoxon is sensitive to ranks/median, whereas bootstrap is sensitive to the mean difference. "
            f"`‡` marks rows where `significant_per_metric` differs from `significant_family` ({n_pm_diff} rows)."
        )
    return lines


def render_significance_markdown(
    rows: list[dict[str, Any]],
    meta_notes: list[dict[str, Any]],
) -> str:
    """Render paired significance table as GitHub-flavored Markdown."""
    lines = [
        "# v1.0 Paired Statistical Significance Summary (Discovery & Full-Warm)",
        "",
        "| Dataset | Eval Set | Comparison (Model A vs Model B) | Metric | Δ | 95% Bootstrap CI | Holm-adjusted p | Rank-biserial r |",
        "| :--- | :--- | :--- | :--- | :---: | :---: | :---: | :---: |",
    ]
    for r in rows:
        flags = ""
        if r["ci_conflict"]:
            flags += "†"
        if r["per_metric_diff"]:
            flags += "‡"
        comp_disp = f"`{r['model_a']}` vs `{r['model_b']}`"
        delta = format_signed_metric(r["mean_diff"], "mean_diff") + flags
        ci_low = format_signed_metric(r["ci_low"], "ci_low")
        ci_high = format_signed_metric(r["ci_high"], "ci_high")
        ci_disp = f"[{ci_low}, {ci_high}]"
        p_holm = format_p_value(r["p_holm_family"], "p_holm_family")
        r_rb = format_rank_biserial(
            r["rank_biserial_r"], r["rank_biserial_magnitude"], "rank_biserial_r", short_mag=False
        )
        lines.append(
            f"| {r['dataset']} | `{r['protocol']}` | {comp_disp} | `{r['metric']}` | {delta} | {ci_disp} | {p_holm} | {r_rb} |"
        )
    lines.append("")
    lines.append("**Notes:**")
    for note in _format_significance_notes(rows, meta_notes, latex=False):
        lines.append(f"- {note}")
    return "\n".join(lines) + "\n"


def render_significance_latex(
    rows: list[dict[str, Any]],
    meta_notes: list[dict[str, Any]],
    *,
    compact: bool = False,
) -> str:
    """Render paired significance table as a complete IEEEtran ``table*`` block."""
    target_rows = filter_compact_significance_rows(rows) if compact else rows
    # Group consecutive rows by (dataset, protocol) for \multirow
    grouped: list[tuple[str, str, list[dict[str, Any]]]] = []
    for r in target_rows:
        key = (r["dataset_short"], r["protocol"])
        if grouped and (grouped[-1][0], grouped[-1][1]) == key:
            grouped[-1][2].append(r)
        else:
            grouped.append((r["dataset_short"], r["protocol"], [r]))

    caption = (
        r"\caption{Compact Paired User-Level Statistical Significance Across \texttt{discovery} and \texttt{full\_warm} Protocols ($K=10$, Holm--Bonferroni)}"
        if compact
        else r"\caption{Paired User-Level Statistical Significance Across \texttt{discovery} and \texttt{full\_warm} Protocols ($K=10$, Holm--Bonferroni)}"
    )
    label = (
        r"\label{tab:v10_significance_compact}"
        if compact
        else r"\label{tab:v10_significance}"
    )

    out: list[str] = [
        r"\begin{table*}[t]",
        r"\centering",
        caption,
        label,
        r"\fontsize{6}{7}\selectfont",
        r"\renewcommand{\arraystretch}{0.88}",
        r"\setlength{\tabcolsep}{2.2pt}",
        r"\begin{tabularx}{\textwidth}{@{}l l >{\raggedright\arraybackslash}X l c c c c@{}}",
        r"\toprule",
        r"\textbf{Dataset} & \textbf{Eval Set} & \textbf{Comparison (Model A vs Model B)} & \textbf{Metric} & \textbf{$\Delta$} & \textbf{95\% Bootstrap CI} & \textbf{Holm $p$} & \textbf{Rank-biserial $r$} \\",
        r"\midrule",
    ]

    for g_idx, (ds_short, proto, g_rows) in enumerate(grouped):
        n_rows = len(g_rows)
        for i, r in enumerate(g_rows):
            ds_cell = (
                rf"\multirow{{{n_rows}}}{{*}}{{\texttt{{{escape_latex(ds_short)}}}}}"
                if i == 0
                else ""
            )
            proto_cell = (
                rf"\multirow{{{n_rows}}}{{*}}{{\texttt{{{escape_latex(proto)}}}}}"
                if i == 0
                else ""
            )
            comp_cell = rf"\texttt{{{escape_latex(r['model_a'])}}} vs \texttt{{{escape_latex(r['model_b'])}}}"
            metric_cell = rf"\texttt{{{escape_latex(r['metric'])}}}"

            flags = ""
            if r["ci_conflict"] and r["per_metric_diff"]:
                flags = r"$^{\dagger\ddagger}$"
            elif r["ci_conflict"]:
                flags = r"$^\dagger$"
            elif r["per_metric_diff"]:
                flags = r"$^\ddagger$"

            delta_cell = f"{escape_latex(format_signed_metric(r['mean_diff'], 'mean_diff'))}{flags}"
            ci_low = escape_latex(format_signed_metric(r["ci_low"], "ci_low"))
            ci_high = escape_latex(format_signed_metric(r["ci_high"], "ci_high"))
            ci_cell = f"[{ci_low}, {ci_high}]"
            p_cell = format_p_value(r["p_holm_family"], "p_holm_family", latex=True)
            r_cell = escape_latex(
                format_rank_biserial(
                    r["rank_biserial_r"],
                    r["rank_biserial_magnitude"],
                    "rank_biserial_r",
                    short_mag=True,
                )
            )
            out.append(
                f"{ds_cell} & {proto_cell} & {comp_cell} & {metric_cell} & {delta_cell} & {ci_cell} & {p_cell} & {r_cell} \\\\"
            )
        if g_idx < len(grouped) - 1:
            out.append(r"\midrule")

    notes_text = " ".join(
        _format_significance_notes(
            target_rows,
            meta_notes,
            latex=True,
            total_rows=len(rows) if compact else None,
        )
    )
    out.extend(
        [
            r"\bottomrule",
            rf"\multicolumn{{8}}{{@{{}}p{{\textwidth}}@{{}}}}{{\fontsize{{6}}{{7}}\selectfont \textbf{{Note:}} {notes_text}}}",
            r"\end{tabularx}",
            r"\end{table*}",
        ]
    )
    return "\n".join(out) + "\n"


def generate_tables(
    input_dir: Path = DEFAULT_INPUT_DIR,
    output_dir: Path = DEFAULT_OUTPUT_DIR,
) -> dict[str, Path]:
    """Load JSON summaries from ``input_dir`` and write all 5 table files."""
    bundles = load_dataset_bundles(input_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    abl_rows, abl_meta = build_ablation_rows(bundles)
    sig_rows, sig_meta = build_significance_rows(bundles)

    outputs = {
        "ablation_md": output_dir / "v10_ablation.md",
        "ablation_tex": output_dir / "v10_ablation.tex",
        "significance_md": output_dir / "v10_significance.md",
        "significance_tex": output_dir / "v10_significance.tex",
        "significance_compact_tex": output_dir / "v10_significance_compact.tex",
    }

    outputs["ablation_md"].write_text(
        render_ablation_markdown(abl_rows, abl_meta), encoding="utf-8"
    )
    outputs["ablation_tex"].write_text(
        render_ablation_latex(abl_rows, abl_meta), encoding="utf-8"
    )
    outputs["significance_md"].write_text(
        render_significance_markdown(sig_rows, sig_meta), encoding="utf-8"
    )
    outputs["significance_tex"].write_text(
        render_significance_latex(sig_rows, sig_meta, compact=False), encoding="utf-8"
    )
    outputs["significance_compact_tex"].write_text(
        render_significance_latex(sig_rows, sig_meta, compact=True), encoding="utf-8"
    )
    return outputs


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate v1.0 ablation and significance tables from JSON summaries."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_INPUT_DIR,
        help="Root directory containing dataset summary subdirectories.",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Output directory for generated .tex and .md tables.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    outputs = generate_tables(input_dir=args.input_dir, output_dir=args.output_dir)
    for key, path in outputs.items():
        print(f"Wrote {key}: {path.name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
