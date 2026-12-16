"""User-level paired statistical significance testing, Holm-Bonferroni correction,
and effect sizes for I2RS 2627F Group A (v1.0 Protocol Item 10).

All tests operate on aligned per-user metric vectors (optionally averaged across
seeds per user to prevent seed-level pseudo-replication).
"""
from __future__ import annotations

from typing import Any, Mapping, Sequence

import numpy as np
from scipy import stats


def _validate_paired_arrays(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    if arr_a.ndim != 1 or arr_b.ndim != 1:
        raise ValueError(f"Expected 1D arrays, got shapes {arr_a.shape} and {arr_b.shape}")
    if arr_a.shape[0] != arr_b.shape[0]:
        raise ValueError(f"Paired arrays must have equal length: {arr_a.shape[0]} vs {arr_b.shape[0]}")
    if arr_a.shape[0] == 0:
        raise ValueError("Paired arrays must be non-empty")
    if not (np.all(np.isfinite(arr_a)) and np.all(np.isfinite(arr_b))):
        raise ValueError("Paired arrays contain NaN or Inf values")
    return arr_a, arr_b


def _cohen_d_label(abs_d: float) -> str:
    if abs_d < 0.2:
        return "negligible"
    if abs_d < 0.5:
        return "small"
    if abs_d < 0.8:
        return "medium"
    return "large"


def _rank_biserial_label(abs_r: float) -> str:
    if abs_r < 0.1:
        return "negligible"
    if abs_r < 0.3:
        return "small"
    if abs_r < 0.5:
        return "medium"
    return "large"


def paired_wilcoxon_test(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
) -> dict[str, Any]:
    """Two-sided paired Wilcoxon signed-rank test with signed effect sizes.

    Positive differences mean model A > model B.
    Returns Wilcoxon statistic, two-sided p-value, signed rank-biserial
    correlation r in [-1, 1], and paired Cohen's d_z.
    """
    arr_a, arr_b = _validate_paired_arrays(a, b)
    diff = arr_a - arr_b
    n_users = int(diff.shape[0])
    nonzero_mask = diff != 0.0
    nz_diff = diff[nonzero_mask]
    n_nonzero = int(nz_diff.shape[0])

    mean_a = float(np.mean(arr_a))
    mean_b = float(np.mean(arr_b))
    mean_diff = float(np.mean(diff))
    median_diff = float(np.median(diff))

    if n_users > 1 and not np.all(diff == diff[0]):
        sd_diff = float(np.std(diff, ddof=1))
        if sd_diff > 0.0:
            cohen_dz: float | None = float(mean_diff / sd_diff)
            cohen_dz_mag = _cohen_d_label(abs(cohen_dz))
        elif mean_diff == 0.0:
            cohen_dz = 0.0
            cohen_dz_mag = "negligible"
        else:
            cohen_dz = None
            cohen_dz_mag = "undefined_zero_variance"
    else:
        sd_diff = 0.0
        cohen_dz = 0.0 if mean_diff == 0.0 else None
        cohen_dz_mag = "negligible" if mean_diff == 0.0 else "undefined_zero_variance"

    if n_nonzero == 0:
        statistic = 0.0
        p_value = 1.0
        rank_biserial_r = 0.0
    else:
        res = stats.wilcoxon(nz_diff, zero_method="wilcox", alternative="two-sided")
        statistic = float(res.statistic)
        p_value = float(res.pvalue)
        # Signed rank-biserial correlation: r = (W+ - W-) / (W+ + W-)
        ranks = stats.rankdata(np.abs(nz_diff))
        w_plus = float(np.sum(ranks[nz_diff > 0.0]))
        w_minus = float(np.sum(ranks[nz_diff < 0.0]))
        total_w = w_plus + w_minus
        rank_biserial_r = float((w_plus - w_minus) / total_w) if total_w > 0.0 else 0.0

    return {
        "n_users": n_users,
        "n_nonzero": n_nonzero,
        "mean_a": mean_a,
        "mean_b": mean_b,
        "mean_diff": mean_diff,
        "median_diff": median_diff,
        "sd_diff": sd_diff,
        "wilcoxon_stat": statistic,
        "p_value": p_value,
        "rank_biserial_r": rank_biserial_r,
        "rank_biserial_magnitude": _rank_biserial_label(abs(rank_biserial_r)),
        "cohen_dz": cohen_dz,
        "cohen_dz_magnitude": cohen_dz_mag,
    }


def paired_bootstrap_ci(
    a: Sequence[float] | np.ndarray,
    b: Sequence[float] | np.ndarray,
    n_resamples: int = 2000,
    confidence: float = 0.95,
    seed: int = 42,
    chunk_size: int = 200,
) -> dict[str, Any]:
    """Deterministic paired percentile bootstrap CI for mean(a - b).

    Uses chunked vectorized resampling to stay memory-bounded on large
    corpora (e.g., N > 100,000 users on Music4All-Onion).
    """
    if n_resamples < 100:
        raise ValueError(f"n_resamples must be >= 100, got {n_resamples}")
    if chunk_size <= 0:
        raise ValueError(f"chunk_size must be positive, got {chunk_size}")
    if not (0.0 < confidence < 1.0):
        raise ValueError(f"confidence must be in (0, 1), got {confidence}")
    arr_a, arr_b = _validate_paired_arrays(a, b)
    diff = arr_a - arr_b
    n_users = int(diff.shape[0])
    mean_diff = float(np.mean(diff))

    if np.all(diff == diff[0]):
        return {
            "mean_diff": mean_diff,
            "ci_low": mean_diff,
            "ci_high": mean_diff,
            "boot_se": 0.0,
            "confidence": float(confidence),
            "n_resamples": int(n_resamples),
            "ci_excludes_zero": bool(mean_diff != 0.0),
        }

    rng = np.random.default_rng(int(seed))
    boot_means = np.empty(n_resamples, dtype=np.float64)
    offset = 0
    while offset < n_resamples:
        cur = min(int(chunk_size), n_resamples - offset)
        idx = rng.integers(0, n_users, size=(cur, n_users), dtype=np.int64)
        boot_means[offset : offset + cur] = diff[idx].mean(axis=1)
        offset += cur

    alpha = 1.0 - float(confidence)
    ci_low = float(np.quantile(boot_means, alpha / 2.0))
    ci_high = float(np.quantile(boot_means, 1.0 - alpha / 2.0))
    boot_se = float(np.std(boot_means, ddof=1))
    return {
        "mean_diff": mean_diff,
        "ci_low": ci_low,
        "ci_high": ci_high,
        "boot_se": boot_se,
        "confidence": float(confidence),
        "n_resamples": int(n_resamples),
        "ci_excludes_zero": bool(ci_low > 0.0 or ci_high < 0.0),
    }


def holm_bonferroni(p_values: Sequence[float]) -> list[float]:
    """Holm-Bonferroni step-down adjusted p-values (clamped to [0.0, 1.0])."""
    m = len(p_values)
    if m == 0:
        return []
    p_arr = np.asarray(p_values, dtype=np.float64)
    if not np.all(np.isfinite(p_arr)) or np.any(p_arr < 0.0) or np.any(p_arr > 1.0):
        raise ValueError("All p-values must be finite and in [0, 1]")

    order = np.argsort(p_arr, kind="mergesort")
    adjusted = np.empty(m, dtype=np.float64)
    running_max = 0.0
    for rank, orig_idx in enumerate(order):
        scaled = float(p_arr[orig_idx]) * float(m - rank)
        running_max = max(running_max, scaled)
        adjusted[orig_idx] = min(1.0, running_max)
    return [float(x) for x in adjusted]


def average_per_user_across_seeds(
    seed_per_user_list: Sequence[Mapping[str, Any]],
) -> dict[str, Any]:
    """Average per-user metric vectors across seeds for a single model.

    Requires identical sorted ``user_ids`` across all seeds.
    """
    if not seed_per_user_list:
        raise ValueError("seed_per_user_list must be non-empty")
    ref_users = np.asarray(seed_per_user_list[0]["user_ids"], dtype=np.int64)
    metric_keys = sorted(seed_per_user_list[0]["metrics"].keys())

    acc: dict[str, np.ndarray] = {
        k: np.zeros(ref_users.shape[0], dtype=np.float64) for k in metric_keys
    }
    for idx, entry in enumerate(seed_per_user_list):
        u_ids = np.asarray(entry["user_ids"], dtype=np.int64)
        if not np.array_equal(ref_users, u_ids):
            raise ValueError(f"user_ids mismatch at seed index {idx}")
        for k in metric_keys:
            if k not in entry["metrics"]:
                raise ValueError(f"Metric {k!r} missing at seed index {idx}")
            vec = np.asarray(entry["metrics"][k], dtype=np.float64)
            if vec.ndim != 1 or vec.shape[0] != ref_users.shape[0]:
                raise ValueError(
                    f"Metric {k!r} at seed index {idx} has shape {vec.shape}, expected {(ref_users.shape[0],)}"
                )
            if not np.all(np.isfinite(vec)):
                raise ValueError(f"Metric {k!r} at seed index {idx} contains non-finite values")
            acc[k] += vec

    n_seeds = float(len(seed_per_user_list))
    return {
        "user_ids": ref_users,
        "n_seeds_averaged": len(seed_per_user_list),
        "metrics": {k: acc[k] / n_seeds for k in metric_keys},
    }


def compare_model_pairs(
    per_user_by_model: Mapping[str, Mapping[str, Any]],
    pairs: Sequence[tuple[str, str]],
    metrics: Sequence[str] = ("ndcg@10", "recall@10", "avg_norm_pop@10"),
    alpha: float = 0.05,
    n_bootstrap: int = 2000,
    seed: int = 42,
) -> dict[str, Any]:
    """Run paired Wilcoxon + bootstrap CI + Holm-Bonferroni across model pairs.

    Family-wise Holm-Bonferroni correction is computed both across the entire
    comparison family (``p_holm_family``) and within each metric
    (``p_holm_per_metric``).
    """
    if not pairs:
        raise ValueError("pairs must be non-empty")
    if not metrics:
        raise ValueError("metrics must be non-empty")

    rows: list[dict[str, Any]] = []
    for pair_idx, (model_a, model_b) in enumerate(pairs):
        if model_a not in per_user_by_model:
            raise KeyError(f"Model {model_a!r} not found in per_user_by_model")
        if model_b not in per_user_by_model:
            raise KeyError(f"Model {model_b!r} not found in per_user_by_model")
        u_a = np.asarray(per_user_by_model[model_a]["user_ids"], dtype=np.int64)
        u_b = np.asarray(per_user_by_model[model_b]["user_ids"], dtype=np.int64)
        if not np.array_equal(u_a, u_b):
            raise ValueError(
                f"user_ids alignment mismatch between {model_a!r} and {model_b!r}"
            )
        for m_idx, metric in enumerate(metrics):
            if metric not in per_user_by_model[model_a]["metrics"]:
                raise KeyError(f"Metric {metric!r} missing for model {model_a!r}")
            if metric not in per_user_by_model[model_b]["metrics"]:
                raise KeyError(f"Metric {metric!r} missing for model {model_b!r}")
            vec_a = per_user_by_model[model_a]["metrics"][metric]
            vec_b = per_user_by_model[model_b]["metrics"][metric]
            w_res = paired_wilcoxon_test(vec_a, vec_b)
            b_res = paired_bootstrap_ci(
                vec_a,
                vec_b,
                n_resamples=n_bootstrap,
                confidence=1.0 - alpha,
                seed=int(seed) + pair_idx * 100 + m_idx,
            )
            rows.append(
                {
                    "model_a": model_a,
                    "model_b": model_b,
                    "metric": metric,
                    **w_res,
                    "ci_low": b_res["ci_low"],
                    "ci_high": b_res["ci_high"],
                    "boot_se": b_res["boot_se"],
                    "ci_excludes_zero": b_res["ci_excludes_zero"],
                }
            )

    # Family-wise Holm-Bonferroni across all comparisons
    family_p = holm_bonferroni([r["p_value"] for r in rows])
    for r, adj in zip(rows, family_p):
        r["p_holm_family"] = adj
        r["significant_family"] = bool(adj < alpha)

    # Per-metric Holm-Bonferroni
    for metric in metrics:
        idxs = [i for i, r in enumerate(rows) if r["metric"] == metric]
        adj_m = holm_bonferroni([rows[i]["p_value"] for i in idxs])
        for i, adj in zip(idxs, adj_m):
            rows[i]["p_holm_per_metric"] = adj
            rows[i]["significant_per_metric"] = bool(adj < alpha)

    return {
        "alpha": float(alpha),
        "n_bootstrap": int(n_bootstrap),
        "n_comparisons_family": len(rows),
        "correction_method": "holm_bonferroni",
        "comparisons": rows,
    }


def format_significance_markdown(report: Mapping[str, Any]) -> str:
    """Format significance report into a compact Markdown table."""
    lines = [
        "| Comparison (A vs B) | Metric | Mean Diff | 95% Bootstrap CI | Raw p | Holm p (family) | Rank-Biserial r | Cohen d_z | Sig |",
        "| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for r in report["comparisons"]:
        sig = "Yes" if r["significant_family"] else "No"
        dz_str = (
            f"{r['cohen_dz']:+.3f} ({r['cohen_dz_magnitude']})"
            if r["cohen_dz"] is not None
            else f"N/A ({r['cohen_dz_magnitude']})"
        )
        lines.append(
            f"| `{r['model_a']}` vs `{r['model_b']}` | `{r['metric']}` "
            f"| {r['mean_diff']:+.4f} "
            f"| [{r['ci_low']:+.4f}, {r['ci_high']:+.4f}] "
            f"| {r['p_value']:.2e} "
            f"| {r['p_holm_family']:.2e} "
            f"| {r['rank_biserial_r']:+.3f} ({r['rank_biserial_magnitude']}) "
            f"| {dz_str} "
            f"| {sig} |"
        )
    return "\n".join(lines) + "\n"
