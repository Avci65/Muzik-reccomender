"""Batched full-catalog evaluation engine and run-bundle writer for I2RS v0.3."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable, Mapping, Sequence

import numpy as np
import scipy.sparse as sp
import yaml

from src.metrics import (
    avg_norm_pop_at_k,
    catalog_coverage_at_k,
    compute_item_popularity,
    compute_item_self_info,
    discovery_proportion_at_k,
    ndcg_at_k,
    recall_at_k,
    self_info_novelty_at_k,
)


def _top_k_ids_ascending(
    tier_positions: np.ndarray,
    elig_ids: np.ndarray,
    k_tier: int,
) -> np.ndarray:
    """Select top-k_tier positions purely by canonical_item_ids ascending (all tied)."""
    n_tier = len(tier_positions)
    if k_tier <= 0 or n_tier == 0:
        return np.empty(0, dtype=np.int64)
    tier_ids = elig_ids[tier_positions]
    if n_tier <= k_tier:
        return tier_positions[np.argsort(tier_ids, kind="mergesort")]
    cand = np.argpartition(tier_ids, k_tier - 1)[:k_tier]
    return tier_positions[cand[np.argsort(tier_ids[cand], kind="mergesort")]]


def _top_k_within_tier(
    tier_positions: np.ndarray,
    elig_scores: np.ndarray,
    elig_ids: np.ndarray,
    k_tier: int,
) -> np.ndarray:
    """Select top-k_tier positions within a single tier by (-score, canonical_id)."""
    n_tier = len(tier_positions)
    if k_tier <= 0 or n_tier == 0:
        return np.empty(0, dtype=np.int64)

    tier_scores = elig_scores[tier_positions]
    tier_ids = elig_ids[tier_positions]

    if n_tier <= k_tier:
        order = np.lexsort((tier_ids, -tier_scores))
        return tier_positions[order]

    nth = n_tier - k_tier
    kth_score = float(np.partition(tier_scores, nth)[nth])

    above_local = np.flatnonzero(tier_scores > kth_score)
    if len(above_local) > 0:
        above_order = np.lexsort((tier_ids[above_local], -tier_scores[above_local]))
        above_sorted = above_local[above_order]
    else:
        above_sorted = np.empty(0, dtype=np.int64)

    rem = k_tier - len(above_sorted)
    if rem == 0:
        return tier_positions[above_sorted]

    tie_local = np.flatnonzero(tier_scores == kth_score)
    if len(tie_local) > rem:
        tie_part = np.argpartition(tier_ids[tie_local], rem - 1)[:rem]
        tie_cand = tie_local[tie_part]
    else:
        tie_cand = tie_local

    tie_sorted = tie_cand[np.argsort(tier_ids[tie_cand], kind="mergesort")]
    selected_local = np.concatenate([above_sorted, tie_sorted])
    return tier_positions[selected_local]


def select_top_k_deterministic(
    scores: np.ndarray,
    eligible_mask: np.ndarray,
    canonical_item_ids: np.ndarray,
    k: int,
    valid_content_mask: np.ndarray | None = None,
) -> np.ndarray:
    """Select top-K item indices deterministically with strict eligibility filtering.

    Ineligible items (eligible_mask == False) are filtered out FIRST before any
    -inf sentinel or tie-breaking is evaluated, ensuring masked fit-history items
    never compete with eligible missing-content items or leak into top-K.

    When valid_content_mask is provided, eligible items are ordered in two tiers:
    valid_content_mask == True strictly precedes valid_content_mask == False;
    within the valid tier items are ordered by score descending then canonical_item_ids
    ascending, while all missing-content eligible items have their score ignored
    (equivalent to -np.inf) and tie-break strictly by canonical_item_ids ascending.
    Short lists (n_eligible < k) are returned without padding.
    """
    scores_arr = np.asarray(scores)
    if not np.issubdtype(scores_arr.dtype, np.floating):
        scores_arr = scores_arr.astype(np.float64)
    elig_mask_arr = np.asarray(eligible_mask, dtype=bool)
    canon_arr = np.asarray(canonical_item_ids)

    if scores_arr.ndim != 1:
        raise ValueError(f"scores must be 1D, got shape {scores_arr.shape}")
    if elig_mask_arr.shape != scores_arr.shape:
        raise ValueError(
            f"eligible_mask shape {elig_mask_arr.shape} != scores shape {scores_arr.shape}"
        )
    if canon_arr.shape != scores_arr.shape:
        raise ValueError(
            f"canonical_item_ids shape {canon_arr.shape} != scores shape {scores_arr.shape}"
        )
    if valid_content_mask is not None:
        valid_arr = np.asarray(valid_content_mask, dtype=bool)
        if valid_arr.shape != scores_arr.shape:
            raise ValueError(
                f"valid_content_mask shape {valid_arr.shape} != scores shape {scores_arr.shape}"
            )
    else:
        valid_arr = None

    if k < 0:
        raise ValueError(f"k must be non-negative, got {k}")
    if k == 0:
        return np.empty(0, dtype=np.int64)

    eligible_indices = np.flatnonzero(elig_mask_arr)
    n_eligible = len(eligible_indices)
    if n_eligible == 0:
        return np.empty(0, dtype=np.int64)

    elig_scores = scores_arr[eligible_indices]
    elig_ids = canon_arr[eligible_indices]
    effective_k = min(k, n_eligible)

    if valid_arr is None:
        if np.isnan(elig_scores).any():
            raise ValueError("Eligible scores contain NaN values")
        all_pos = np.arange(n_eligible, dtype=np.int64)
        chosen_pos = _top_k_within_tier(all_pos, elig_scores, elig_ids, effective_k)
        return eligible_indices[chosen_pos].astype(np.int64, copy=False)

    elig_valid = valid_arr[eligible_indices]
    valid_pos = np.flatnonzero(elig_valid)
    invalid_pos = np.flatnonzero(~elig_valid)

    if len(valid_pos) > 0 and np.isnan(elig_scores[valid_pos]).any():
        raise ValueError("Eligible valid-content scores contain NaN values")

    if len(valid_pos) >= effective_k:
        chosen_pos = _top_k_within_tier(valid_pos, elig_scores, elig_ids, effective_k)
    else:
        top_valid = _top_k_within_tier(valid_pos, elig_scores, elig_ids, len(valid_pos))
        rem = effective_k - len(valid_pos)
        # Missing-content eligible items have scores ignored (-inf sentinel) -> canonical ID ascending
        top_invalid = _top_k_ids_ascending(invalid_pos, elig_ids, rem)
        chosen_pos = np.concatenate([top_valid, top_invalid])

    return eligible_indices[chosen_pos].astype(np.int64, copy=False)


def _normalize_user_item_collection(
    data: sp.spmatrix | Mapping[int, Sequence[int] | set[int]] | Sequence[Sequence[int] | set[int]],
    n_users: int,
    n_items: int,
    name: str,
) -> tuple[np.ndarray, np.ndarray]:
    """Convert CSR matrix, mapping, or sequence of per-user items into CSR (indptr, indices)."""
    if sp.issparse(data):
        csr = data.tocsr(copy=True)
        if csr.shape != (n_users, n_items):
            raise ValueError(f"{name} shape {csr.shape} != ({n_users}, {n_items})")
        csr.sum_duplicates()
        csr.eliminate_zeros()
        csr.sort_indices()
        return csr.indptr.astype(np.int64, copy=False), csr.indices.astype(np.int64, copy=False)

    indptr = np.zeros(n_users + 1, dtype=np.int64)
    chunks: list[np.ndarray] = []

    if isinstance(data, Mapping):
        for u in range(n_users):
            raw = data.get(u, ())
            items = np.unique(np.asarray(list(raw), dtype=np.int64)) if len(raw) else np.empty(0, dtype=np.int64)
            if items.size and (items.min() < 0 or items.max() >= n_items):
                raise ValueError(f"{name} contains out-of-range item index for user {u}")
            chunks.append(items)
            indptr[u + 1] = indptr[u] + len(items)
    else:
        if len(data) != n_users:
            raise ValueError(f"{name} length {len(data)} != n_users {n_users}")
        for u, raw in enumerate(data):
            items = np.unique(np.asarray(list(raw), dtype=np.int64)) if len(raw) else np.empty(0, dtype=np.int64)
            if items.size and (items.min() < 0 or items.max() >= n_items):
                raise ValueError(f"{name} contains out-of-range item index for user {u}")
            chunks.append(items)
            indptr[u + 1] = indptr[u] + len(items)

    indices = np.concatenate(chunks) if chunks else np.empty(0, dtype=np.int64)
    return indptr, indices


class BatchedFullCatalogEvaluator:
    """Memory-safe batched full-catalog evaluator for discovery (RQ1-RQ3) and full_warm (RQ4)."""

    def __init__(
        self,
        n_fit_users: int,
        n_fit_items: int,
        canonical_item_ids: np.ndarray,
        fit_history: sp.spmatrix | Mapping[int, Sequence[int] | set[int]] | Sequence[Sequence[int] | set[int]],
        item_unique_listeners: np.ndarray,
        cutoffs: Sequence[int] = (10, 20),
        batch_size: int = 256,
        mode: str = "discovery",
        max_score_buffer_bytes: int = 536_870_912,
        score_dtype: np.dtype | type = np.float32,
    ) -> None:
        if n_fit_users <= 0:
            raise ValueError(f"n_fit_users must be positive, got {n_fit_users}")
        if n_fit_items <= 0:
            raise ValueError(f"n_fit_items must be positive, got {n_fit_items}")
        if batch_size <= 0:
            raise ValueError(f"batch_size must be positive, got {batch_size}")
        if max_score_buffer_bytes <= 0:
            raise ValueError(
                f"max_score_buffer_bytes must be positive, got {max_score_buffer_bytes}"
            )
        if mode not in ("discovery", "full_warm"):
            raise ValueError(f"mode must be 'discovery' or 'full_warm', got {mode!r}")

        cutoffs_tuple = tuple(int(k) for k in cutoffs)
        if not cutoffs_tuple or any(k <= 0 for k in cutoffs_tuple):
            raise ValueError(f"cutoffs must contain positive integers, got {cutoffs}")

        canon_arr = np.asarray(canonical_item_ids)
        if canon_arr.shape != (n_fit_items,):
            raise ValueError(
                f"canonical_item_ids shape {canon_arr.shape} != ({n_fit_items},)"
            )
        listeners_arr = np.asarray(item_unique_listeners, dtype=np.float64)
        if listeners_arr.shape != (n_fit_items,):
            raise ValueError(
                f"item_unique_listeners shape {listeners_arr.shape} != ({n_fit_items},)"
            )

        self.n_fit_users = int(n_fit_users)
        self.n_fit_items = int(n_fit_items)
        self.canonical_item_ids = canon_arr
        self.cutoffs = cutoffs_tuple
        self.batch_size = int(batch_size)
        self.max_score_buffer_bytes = int(max_score_buffer_bytes)
        self.score_dtype = np.dtype(score_dtype)
        bytes_per_row = self.n_fit_items * self.score_dtype.itemsize
        if bytes_per_row > self.max_score_buffer_bytes:
            raise ValueError(
                f"Single score row ({bytes_per_row} bytes) exceeds max_score_buffer_bytes "
                f"({self.max_score_buffer_bytes})"
            )
        self.effective_batch_size = min(
            self.batch_size,
            self.max_score_buffer_bytes // bytes_per_row,
        )
        self.mode = mode

        self._fit_indptr, self._fit_indices = _normalize_user_item_collection(
            fit_history, self.n_fit_users, self.n_fit_items, "fit_history"
        )
        self.item_pop = compute_item_popularity(listeners_arr)
        self.item_self_info = compute_item_self_info(listeners_arr, self.n_fit_users)

    def _fit_items_arr(self, user_idx: int) -> np.ndarray:
        start = self._fit_indptr[user_idx]
        end = self._fit_indptr[user_idx + 1]
        return self._fit_indices[start:end]

    def _build_metric_acc(self) -> dict[str, Any]:
        acc: dict[str, Any] = {
            "n_users": 0,
            "per_k": {},
        }
        for k in self.cutoffs:
            entry: dict[str, Any] = {
                "recall": 0.0,
                "ndcg": 0.0,
                "avg_norm_pop": 0.0,
                "self_info_novelty": 0.0,
                "union_mask": np.zeros(self.n_fit_items, dtype=bool),
            }
            if self.mode == "full_warm":
                entry["discovery_proportion"] = 0.0
            acc["per_k"][k] = entry
        return acc

    def _accumulate_user_k(
        self,
        acc: dict[str, Any],
        k: int,
        recs_k: np.ndarray,
        gt_set: set[int],
        fit_set: set[int],
    ) -> dict[str, float]:
        entry = acc["per_k"][k]
        rec_val = float(recall_at_k(recs_k, gt_set, k))
        ndcg_val = float(ndcg_at_k(recs_k, gt_set, k))
        pop_val = float(avg_norm_pop_at_k(recs_k, self.item_pop))
        nov_val = float(self_info_novelty_at_k(recs_k, self.item_self_info))
        entry["recall"] += rec_val
        entry["ndcg"] += ndcg_val
        entry["avg_norm_pop"] += pop_val
        entry["self_info_novelty"] += nov_val
        if recs_k.size > 0:
            entry["union_mask"][recs_k] = True
        vals: dict[str, float] = {
            f"recall@{k}": rec_val,
            f"ndcg@{k}": ndcg_val,
            f"avg_norm_pop@{k}": pop_val,
            f"self_info_novelty@{k}": nov_val,
        }
        if self.mode == "full_warm":
            disc_val = float(discovery_proportion_at_k(recs_k, fit_set))
            entry["discovery_proportion"] += disc_val
            vals[f"discovery_proportion@{k}"] = disc_val
        return vals

    def _finalize_acc(self, acc: dict[str, Any]) -> dict[str, float]:
        n_u = acc["n_users"]
        out: dict[str, float] = {}
        for k in self.cutoffs:
            entry = acc["per_k"][k]
            denom = float(n_u) if n_u > 0 else 1.0
            out[f"recall@{k}"] = float(entry["recall"] / denom) if n_u > 0 else 0.0
            out[f"ndcg@{k}"] = float(entry["ndcg"] / denom) if n_u > 0 else 0.0
            out[f"avg_norm_pop@{k}"] = float(entry["avg_norm_pop"] / denom) if n_u > 0 else 0.0
            out[f"catalog_coverage@{k}"] = (
                catalog_coverage_at_k(int(np.sum(entry["union_mask"])), self.n_fit_items)
                if n_u > 0
                else 0.0
            )
            out[f"self_info_novelty@{k}"] = (
                float(entry["self_info_novelty"] / denom) if n_u > 0 else 0.0
            )
            if self.mode == "full_warm":
                out[f"discovery_proportion@{k}"] = (
                    float(entry["discovery_proportion"] / denom) if n_u > 0 else 0.0
                )
        return out

    def evaluate(
        self,
        eval_ground_truth: sp.spmatrix | Mapping[int, Sequence[int] | set[int]] | Sequence[Sequence[int] | set[int]],
        score_batch_fn: Callable[[np.ndarray], np.ndarray] | None = None,
        recommend_batch_fn: Callable[[np.ndarray, int], Sequence[np.ndarray] | np.ndarray] | None = None,
        valid_content_batch_fn: Callable[[np.ndarray], np.ndarray] | None = None,
        subgroups: Mapping[str, Sequence[str | None] | np.ndarray] | None = None,
        return_per_user: bool = False,
    ) -> dict[str, Any]:
        """Evaluate full-catalog recommendations in memory-bounded user batches."""
        if (score_batch_fn is None) == (recommend_batch_fn is None):
            raise ValueError(
                "Provide exactly one of score_batch_fn or recommend_batch_fn"
            )
        if recommend_batch_fn is not None and valid_content_batch_fn is not None:
            raise ValueError(
                "valid_content_batch_fn is only supported with score_batch_fn"
            )

        gt_indptr, gt_indices = _normalize_user_item_collection(
            eval_ground_truth, self.n_fit_users, self.n_fit_items, "eval_ground_truth"
        )

        validated_subgroups: dict[str, list[str | None]] = {}
        subgroup_accs: dict[str, dict[str, dict[str, Any]]] = {}
        if subgroups is not None:
            for axis, labels in subgroups.items():
                if len(labels) != self.n_fit_users:
                    raise ValueError(
                        f"Subgroup axis {axis!r} length {len(labels)} != n_fit_users {self.n_fit_users}"
                    )
                label_list = [None if lbl is None else str(lbl) for lbl in labels]
                validated_subgroups[axis] = label_list
                subgroup_accs[axis] = {}
                for lbl in sorted({x for x in label_list if x is not None}):
                    subgroup_accs[axis][lbl] = self._build_metric_acc()

        active_users: list[int] = []
        gt_sets: dict[int, set[int]] = {}
        fit_sets: dict[int, set[int]] = {}
        eval_raw_users = 0
        excluded_all_seen_in_discovery = 0

        for u in range(self.n_fit_users):
            raw_gt_arr = gt_indices[gt_indptr[u] : gt_indptr[u + 1]]
            if raw_gt_arr.size > 0:
                eval_raw_users += 1
            raw_gt_set = {int(x) for x in raw_gt_arr}
            fit_set = {int(x) for x in self._fit_items_arr(u)}

            if self.mode == "discovery":
                gt_u = raw_gt_set - fit_set
                if raw_gt_set and not gt_u:
                    excluded_all_seen_in_discovery += 1
            else:
                gt_u = raw_gt_set

            if gt_u:
                active_users.append(u)
                gt_sets[u] = gt_u
                fit_sets[u] = fit_set

        overall_acc = self._build_metric_acc()
        overall_acc["n_users"] = len(active_users)
        for u in active_users:
            for axis, label_list in validated_subgroups.items():
                lbl = label_list[u]
                if lbl is not None:
                    subgroup_accs[axis][lbl]["n_users"] += 1

        active_arr = np.asarray(active_users, dtype=np.int64)
        per_user_arrays: dict[str, np.ndarray] | None = None
        if return_per_user:
            n_act = len(active_arr)
            per_user_arrays = {}
            for k in self.cutoffs:
                per_user_arrays[f"recall@{k}"] = np.zeros(n_act, dtype=np.float64)
                per_user_arrays[f"ndcg@{k}"] = np.zeros(n_act, dtype=np.float64)
                per_user_arrays[f"avg_norm_pop@{k}"] = np.zeros(n_act, dtype=np.float64)
                per_user_arrays[f"self_info_novelty@{k}"] = np.zeros(n_act, dtype=np.float64)
                if self.mode == "full_warm":
                    per_user_arrays[f"discovery_proportion@{k}"] = np.zeros(n_act, dtype=np.float64)
        eligible_mask = np.ones(self.n_fit_items, dtype=bool)

        for start in range(0, len(active_arr), self.effective_batch_size):
            batch_users = active_arr[start : start + self.effective_batch_size]
            if score_batch_fn is not None:
                batch_scores = np.asarray(score_batch_fn(batch_users))
                if not np.issubdtype(batch_scores.dtype, np.floating):
                    batch_scores = batch_scores.astype(np.float64)
                expected_shape = (len(batch_users), self.n_fit_items)
                if batch_scores.shape != expected_shape:
                    raise ValueError(
                        f"score_batch_fn returned shape {batch_scores.shape}, expected {expected_shape}"
                    )
                if batch_scores.nbytes > self.max_score_buffer_bytes:
                    raise ValueError(
                        f"score_batch_fn returned buffer of {batch_scores.nbytes} bytes exceeding "
                        f"max_score_buffer_bytes ({self.max_score_buffer_bytes})"
                    )
                if valid_content_batch_fn is not None:
                    batch_valid = np.asarray(valid_content_batch_fn(batch_users), dtype=bool)
                    if batch_valid.shape != expected_shape:
                        raise ValueError(
                            f"valid_content_batch_fn returned shape {batch_valid.shape}, expected {expected_shape}"
                        )
                else:
                    batch_valid = None

                for row_idx, u_np in enumerate(batch_users):
                    u = int(u_np)
                    hist_arr = self._fit_items_arr(u)
                    if self.mode == "discovery":
                        eligible_mask[hist_arr] = False
                    try:
                        valid_row = None if batch_valid is None else batch_valid[row_idx]
                        for k in self.cutoffs:
                            recs_k = select_top_k_deterministic(
                                scores=batch_scores[row_idx],
                                eligible_mask=eligible_mask,
                                canonical_item_ids=self.canonical_item_ids,
                                k=k,
                                valid_content_mask=valid_row,
                            )
                            user_vals = self._accumulate_user_k(overall_acc, k, recs_k, gt_sets[u], fit_sets[u])
                            if per_user_arrays is not None:
                                active_pos = start + row_idx
                                for mk, mv in user_vals.items():
                                    per_user_arrays[mk][active_pos] = mv
                            for axis, label_list in validated_subgroups.items():
                                lbl = label_list[u]
                                if lbl is not None:
                                    self._accumulate_user_k(
                                        subgroup_accs[axis][lbl], k, recs_k, gt_sets[u], fit_sets[u]
                                    )
                    finally:
                        if self.mode == "discovery":
                            eligible_mask[hist_arr] = True
            else:
                assert recommend_batch_fn is not None
                for k in self.cutoffs:
                    batch_recs = recommend_batch_fn(batch_users, k)
                    if len(batch_recs) != len(batch_users):
                        raise ValueError(
                            f"recommend_batch_fn returned {len(batch_recs)} lists, expected {len(batch_users)}"
                        )
                    for row_idx, u_np in enumerate(batch_users):
                        u = int(u_np)
                        raw_recs = batch_recs[row_idx]
                        if isinstance(raw_recs, np.ndarray):
                            if raw_recs.ndim != 1:
                                raise ValueError(
                                    f"Invalid recommendation list for user {u} at k={k}: shape {raw_recs.shape}"
                                )
                            if raw_recs.size > 0 and raw_recs.dtype.kind not in ("i", "u"):
                                if raw_recs.dtype == object:
                                    if not all(
                                        isinstance(x, (int, np.integer))
                                        and not isinstance(x, (bool, np.bool_, np.timedelta64, np.datetime64))
                                        for x in raw_recs
                                    ):
                                        raise ValueError(
                                            f"Non-integer item index in recommendation list for user {u} at k={k}"
                                        )
                                else:
                                    raise ValueError(
                                        f"Non-integer dtype {raw_recs.dtype} in recommendation list for user {u} at k={k}"
                                    )
                            if raw_recs.size > 0 and raw_recs.dtype.kind == "u" and np.any(raw_recs >= self.n_fit_items):
                                raise ValueError(
                                    f"Out-of-bounds recommendation index in list for user {u} at k={k}"
                                )
                            recs_k = raw_recs.astype(np.int64, copy=False)
                        else:
                            raw_list = list(raw_recs)
                            if not all(
                                isinstance(x, (int, np.integer))
                                and not isinstance(x, (bool, np.bool_, np.timedelta64, np.datetime64))
                                for x in raw_list
                            ):
                                raise ValueError(
                                    f"Non-integer item index in recommendation list for user {u} at k={k}"
                                )
                            recs_k = np.asarray(raw_list, dtype=np.int64)

                        if recs_k.ndim != 1 or len(recs_k) > k:
                            raise ValueError(
                                f"Invalid recommendation list for user {u} at k={k}: shape {recs_k.shape}"
                            )
                        if recs_k.size > 0:
                            if np.any(recs_k < 0) or np.any(recs_k >= self.n_fit_items):
                                raise ValueError(
                                    f"Out-of-range item index in recommendation list for user {u} at k={k}"
                                )
                            if len(np.unique(recs_k)) != len(recs_k):
                                raise ValueError(
                                    f"Duplicate item index in recommendation list for user {u} at k={k}"
                                )
                        if self.mode == "discovery":
                            leaked = [int(x) for x in recs_k if int(x) in fit_sets[u]]
                            if leaked:
                                raise ValueError(
                                    f"Discovery mode fit-history leak for user {u}: {leaked}"
                                )
                        user_vals = self._accumulate_user_k(overall_acc, k, recs_k, gt_sets[u], fit_sets[u])
                        if per_user_arrays is not None:
                            active_pos = start + row_idx
                            for mk, mv in user_vals.items():
                                per_user_arrays[mk][active_pos] = mv
                        for axis, label_list in validated_subgroups.items():
                            lbl = label_list[u]
                            if lbl is not None:
                                self._accumulate_user_k(
                                    subgroup_accs[axis][lbl], k, recs_k, gt_sets[u], fit_sets[u]
                                )

        subgroup_results: dict[str, dict[str, Any]] = {}
        for axis, by_label in subgroup_accs.items():
            subgroup_results[axis] = {
                lbl: {
                    "n_users": acc["n_users"],
                    "metrics": self._finalize_acc(acc),
                }
                for lbl, acc in by_label.items()
            }

        n_active = len(active_users)
        result: dict[str, Any] = {
            "mode": self.mode,
            "cutoffs": list(self.cutoffs),
            "ranking_mode": "full_catalog_batched",
            "averaging": "macro_average_over_active_eval_users",
            "n_users": n_active,
            "counts": {
                "fit_users": self.n_fit_users,
                "fit_items": self.n_fit_items,
                "eval_raw_users": eval_raw_users,
                "n_users": n_active,
                "active_eval_users": n_active,
                "excluded_empty_gt_users": self.n_fit_users - n_active,
                "excluded_all_seen_in_discovery_users": excluded_all_seen_in_discovery,
            },
            "metrics": self._finalize_acc(overall_acc),
            "subgroups": subgroup_results,
        }
        if per_user_arrays is not None:
            result["per_user"] = {
                "user_ids": active_arr,
                "metrics": per_user_arrays,
            }
        return result


def write_run_bundle(
    run_dir: Path | str,
    config: dict[str, Any],
    manifest: dict[str, Any],
    metrics: dict[str, Any],
) -> Path:
    """Write supplementary run artifacts {config.yaml, manifest.json, metrics.json}."""
    if not manifest:
        raise ValueError("manifest must be non-empty")
    for key in ("run_id", "dataset", "split_pair", "rq", "model_name", "git_commit"):
        if key in manifest:
            val = manifest[key]
            if val is None or (isinstance(val, str) and not val.strip()):
                raise ValueError(f"manifest field {key!r} must be non-empty")

    target = Path(run_dir)
    target.mkdir(parents=True, exist_ok=True)

    with (target / "config.yaml").open("w", encoding="utf-8") as fh:
        yaml.safe_dump(config, fh, sort_keys=False, allow_unicode=True)

    with (target / "manifest.json").open("w", encoding="utf-8") as fh:
        json.dump(manifest, fh, indent=2, ensure_ascii=False, allow_nan=False)

    with (target / "metrics.json").open("w", encoding="utf-8") as fh:
        json.dump(metrics, fh, indent=2, ensure_ascii=False, allow_nan=False)

    return target
