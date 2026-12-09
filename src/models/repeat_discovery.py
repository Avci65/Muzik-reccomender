"""Repeat quotas for full-warm evaluation and the mixed hybrid demo."""

from __future__ import annotations

import math
from collections.abc import Callable, Iterable

import numpy as np
import scipy.sparse as sp

from src.evaluator import select_top_k_deterministic


class RepeatDiscoveryRanker:
    def __init__(
        self,
        base_cf_score_batch_fn: Callable[[np.ndarray], np.ndarray],
        fit_history: sp.csr_matrix,
        canonical_item_ids: np.ndarray,
        delta: float | None,
        merge_order: str = "score_cf",
    ) -> None:
        if delta is not None and not 0.0 <= delta <= 1.0:
            raise ValueError("delta must be None or in [0, 1]")
        if merge_order not in ("score_cf", "repeat_first"):
            raise ValueError("merge_order must be 'score_cf' or 'repeat_first'")
        self.base_cf_score_batch_fn = base_cf_score_batch_fn
        self.fit_history = fit_history.tocsr(copy=True)
        self.fit_history.sum_duplicates()
        self.fit_history.eliminate_zeros()
        self.canonical_item_ids = np.asarray(canonical_item_ids)
        if self.canonical_item_ids.shape != (self.fit_history.shape[1],):
            raise ValueError("canonical_item_ids must align with fit history columns")
        self.delta = delta
        self.merge_order = merge_order

    def recommend_batch(self, user_indices: np.ndarray, k: int) -> list[np.ndarray]:
        """Build recommendations using the quota for this cutoff."""
        if k < 0:
            raise ValueError("k must be non-negative")
        scores = np.asarray(self.base_cf_score_batch_fn(user_indices))
        n_items = self.fit_history.shape[1]
        if scores.shape != (len(user_indices), n_items):
            raise ValueError("CF scores must align with batch users and fit items")
        if not np.issubdtype(scores.dtype, np.floating):
            scores = scores.astype(np.float64)
        canonical_ids = self.canonical_item_ids
        if self.delta is None:
            eligible = np.ones(n_items, dtype=bool)
            return [select_top_k_deterministic(row, eligible, canonical_ids, k) for row in scores]

        repeat_quota = math.floor(self.delta * k)
        recommendations = []
        repeat_mask = np.zeros(n_items, dtype=bool)
        for user, row in zip(user_indices, scores):
            start, end = self.fit_history.indptr[user : user + 2]
            seen = self.fit_history.indices[start:end]
            repeat_mask[seen] = True
            n_repeat = min(len(seen), repeat_quota)
            n_discovery = min(n_items - len(seen), k - n_repeat)
            n_repeat = min(len(seen), k - n_discovery)
            repeat = select_top_k_deterministic(row, repeat_mask, canonical_ids, n_repeat)
            discovery = select_top_k_deterministic(row, ~repeat_mask, canonical_ids, n_discovery)
            repeat_mask[seen] = False

            selected = np.concatenate((repeat, discovery))
            if self.merge_order == "score_cf":
                selected = selected[np.lexsort((canonical_ids[selected], -row[selected]))]
            recommendations.append(selected)
        return recommendations


def mixed_hybrid_round_robin(
    cf_list: Iterable[int],
    taste_list: Iterable[int],
    content_list: Iterable[int],
    repeat_list: Iterable[int],
    k: int,
) -> list[int]:
    """Take the next unique item from each successive demo component."""
    if k < 0:
        raise ValueError("k must be non-negative")
    pools = [iter(items) for items in (cf_list, taste_list, content_list, repeat_list)]
    seen: set[int] = set()
    merged: list[int] = []
    while pools and len(merged) < k:
        remaining = []
        for pool in pools:
            for item in pool:
                if item in seen:
                    continue
                seen.add(item)
                merged.append(int(item))
                if len(merged) == k:
                    return merged
                remaining.append(pool)
                break
        pools = remaining
    return merged
