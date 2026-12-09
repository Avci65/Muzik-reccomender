"""Offline accuracy, beyond-accuracy, and seed-aggregation metrics for I2RS v0.3."""

from __future__ import annotations

import math
from typing import Any, Sequence

import numpy as np


def _to_gt_set(ground_truth: set[int] | np.ndarray) -> set[int]:
    if isinstance(ground_truth, set):
        return ground_truth
    arr = np.asarray(ground_truth)
    return {int(x) for x in arr.ravel()}


def recall_at_k(
    recommended: Sequence[int] | np.ndarray,
    ground_truth: set[int] | np.ndarray,
    k: int,
) -> float:
    """Compute Recall@K with binary relevance over unique recommended items."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    gt_set = _to_gt_set(ground_truth)
    if not gt_set:
        return 0.0
    rec_k = list(dict.fromkeys(int(x) for x in recommended[:k]))
    if not rec_k:
        return 0.0
    hits = sum(1 for item in rec_k if item in gt_set)
    return float(hits) / float(len(gt_set))


def ndcg_at_k(
    recommended: Sequence[int] | np.ndarray,
    ground_truth: set[int] | np.ndarray,
    k: int,
) -> float:
    """Compute binary NDCG@K with IDCG@K over min(|G_u|, K) and unpadded short lists."""
    if k <= 0:
        raise ValueError(f"k must be positive, got {k}")
    gt_set = _to_gt_set(ground_truth)
    if not gt_set:
        return 0.0
    rec_k = list(dict.fromkeys(int(x) for x in recommended[:k]))
    if not rec_k:
        return 0.0

    dcg = 0.0
    for rank, item in enumerate(rec_k, start=1):
        if item in gt_set:
            dcg += 1.0 / math.log2(rank + 1)

    ideal_len = min(len(gt_set), k)
    idcg = sum(1.0 / math.log2(rank + 1) for rank in range(1, ideal_len + 1))
    if idcg <= 0.0:
        return 0.0
    return float(dcg / idcg)


def compute_item_popularity(n_unique_listeners: np.ndarray) -> np.ndarray:
    """Compute global log1p(unique_listeners) min-max popularity in [0, 1].

    Returns 0.0 for all items when there is <= 1 item or max - min < 1e-12.
    """
    counts = np.asarray(n_unique_listeners, dtype=np.float64)
    if counts.ndim != 1:
        raise ValueError(f"n_unique_listeners must be 1D, got shape {counts.shape}")
    if counts.size == 0:
        return np.empty(0, dtype=np.float64)

    logged = np.log1p(np.maximum(0.0, counts))
    lo = float(np.min(logged))
    hi = float(np.max(logged))
    denom = hi - lo
    if counts.size <= 1 or denom < 1e-12:
        return np.zeros_like(logged, dtype=np.float64)
    return (logged - lo) / denom


def compute_item_self_info(n_unique_listeners: np.ndarray, n_fit_users: int) -> np.ndarray:
    """Compute per-item self-information -log2(max(1, n_i) / n_fit_users)."""
    if n_fit_users <= 0:
        raise ValueError(f"n_fit_users must be positive, got {n_fit_users}")
    counts = np.asarray(n_unique_listeners, dtype=np.float64)
    if counts.ndim != 1:
        raise ValueError(f"n_unique_listeners must be 1D, got shape {counts.shape}")
    if counts.size == 0:
        return np.empty(0, dtype=np.float64)

    probs = np.maximum(1.0, counts) / float(n_fit_users)
    return -np.log2(probs)


def avg_norm_pop_at_k(
    recommended: Sequence[int] | np.ndarray,
    item_pop: np.ndarray,
) -> float:
    """Compute mean normalized popularity across recommended items for a single user."""
    if len(recommended) == 0:
        return 0.0
    idx = np.asarray(recommended, dtype=np.int64)
    return float(np.mean(item_pop[idx]))


def self_info_novelty_at_k(
    recommended: Sequence[int] | np.ndarray,
    item_self_info: np.ndarray,
) -> float:
    """Compute mean self-information novelty across recommended items for a single user."""
    if len(recommended) == 0:
        return 0.0
    idx = np.asarray(recommended, dtype=np.int64)
    return float(np.mean(item_self_info[idx]))


def catalog_coverage_at_k(recommended_union_count: int, n_fit_items: int) -> float:
    """Compute fraction of the fit catalogue covered across evaluated users."""
    if n_fit_items <= 0:
        raise ValueError(f"n_fit_items must be positive, got {n_fit_items}")
    if recommended_union_count < 0:
        raise ValueError(
            f"recommended_union_count must be non-negative, got {recommended_union_count}"
        )
    return float(recommended_union_count) / float(n_fit_items)


def discovery_proportion_at_k(
    recommended: Sequence[int] | np.ndarray,
    fit_history: set[int],
) -> float:
    """Compute fraction of recommended items not present in the user's fit history."""
    if len(recommended) == 0:
        return 0.0
    n_disc = sum(1 for item in recommended if int(item) not in fit_history)
    return float(n_disc) / float(len(recommended))


def aggregate_seed_metrics(
    per_seed_metrics: Sequence[dict[str, float]],
) -> dict[str, Any]:
    """Aggregate metric dictionaries across seeds into mean, std (ddof=1), and n_seeds.

    Uses sample standard deviation (ddof=1) when n_seeds > 1, and 0.0 when n_seeds == 1.
    """
    n_seeds = len(per_seed_metrics)
    if n_seeds == 0:
        raise ValueError("per_seed_metrics must contain at least one seed dictionary")

    keys = list(per_seed_metrics[0].keys())
    expected_key_set = set(keys)
    for idx, entry in enumerate(per_seed_metrics[1:], start=1):
        if set(entry.keys()) != expected_key_set:
            raise ValueError(
                f"Metric keys mismatch at seed index {idx}: "
                f"expected {sorted(expected_key_set)}, got {sorted(entry.keys())}"
            )

    means: dict[str, float] = {}
    stds: dict[str, float] = {}
    for key in keys:
        vals = np.asarray([float(entry[key]) for entry in per_seed_metrics], dtype=np.float64)
        means[key] = float(np.mean(vals))
        if n_seeds == 1 or (np.all(np.isfinite(vals)) and np.all(vals == vals[0])):
            stds[key] = 0.0
        else:
            stds[key] = float(np.std(vals, ddof=1))

    return {
        "mean": means,
        "std": stds,
        "n_seeds": n_seeds,
    }
