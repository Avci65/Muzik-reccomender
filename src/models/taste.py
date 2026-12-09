"""Taste profiles and discovery reranking derived from fit data."""

from collections.abc import Callable, Mapping

import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import kendalltau


def build_fit_item_artist_map(
    fit_events_df: pd.DataFrame, item_id_to_idx: Mapping
) -> dict:
    """Choose the most frequent fit artist per item, breaking ties by artist ID."""
    item_col = "item_id" if "item_id" in fit_events_df else "track_id"
    columns = [item_col, "artist_id"]
    weighted = "play_count" in fit_events_df
    if weighted:
        columns.append("play_count")
    events = fit_events_df[columns].copy()
    events["item_idx"] = events[item_col].map(item_id_to_idx)
    events = events.dropna(subset=["item_idx", "artist_id"])
    groups = events.groupby(["item_idx", "artist_id"], observed=True, sort=False)
    if weighted:
        counts = groups["play_count"].sum()
    else:
        counts = groups.size()
    winners = (
        counts.rename("plays")
        .reset_index()
        .sort_values(["plays", "artist_id"], ascending=[False, True])
        .drop_duplicates("item_idx")
    )
    return dict(zip(winners["item_idx"].astype(int), winners["artist_id"]))


def _positive_counts(history: sp.csr_matrix, dtype=None) -> sp.csr_matrix:
    counts = sp.csr_matrix(history, dtype=dtype, copy=True)
    counts.sum_duplicates()
    counts.eliminate_zeros()
    return counts


def _unequal_pairs(size: int, multiplicities: np.ndarray) -> int:
    return (size * size - int(multiplicities @ multiplicities)) // 2


def compute_user_taste_profiles(
    play_counts_csr: sp.csr_matrix, item_group_ids: np.ndarray | None = None
) -> tuple[np.ndarray, np.ndarray]:
    """Compute tau-b over active fit groups and entropy over listened groups."""
    counts = _positive_counts(play_counts_csr, np.float64)
    n_users, n_items = counts.shape
    if item_group_ids is not None:
        if np.shape(item_group_ids) != (n_items,):
            raise ValueError("item_group_ids must align with the fit item columns")
        group_ids = np.asarray(item_group_ids, dtype=object)
        codes, groups = pd.factorize(group_ids)
        mapped = np.flatnonzero(codes >= 0)
        item_to_group = sp.csr_matrix(
            (np.ones(mapped.size), (mapped, codes[mapped])),
            shape=(n_items, len(groups)),
        )
        counts = (counts @ item_to_group).tocsr()

    totals = np.asarray(counts.sum(axis=0)).ravel()
    active = totals > 0
    global_totals = totals[active]
    n_groups = len(global_totals)
    global_rank = np.full(totals.shape, -1, dtype=np.intp)
    _, ranks, multiplicities = np.unique(
        global_totals, return_inverse=True, return_counts=True
    )
    global_rank[active] = ranks
    below = multiplicities.cumsum() - multiplicities
    global_balance = 2 * below + multiplicities - n_groups
    global_pairs = _unequal_pairs(n_groups, multiplicities)

    tau = np.zeros(n_users, dtype=np.float64)
    entropy = np.zeros(n_users, dtype=np.float64)
    for user in range(n_users):
        start, stop = counts.indptr[user : user + 2]
        plays = counts.data[start:stop]
        n_listened = plays.size
        if n_listened == 0:
            continue
        probabilities = plays / plays.sum()
        entropy[user] = -np.dot(probabilities, np.log(probabilities))
        if global_pairs == 0:
            continue

        listened_ranks = global_rank[counts.indices[start:stop]]
        _, local_ranks, local_multiplicities = np.unique(
            listened_ranks, return_inverse=True, return_counts=True
        )
        local_below = local_multiplicities.cumsum() - local_multiplicities
        local_balance = 2 * local_below + local_multiplicities - n_listened
        # Compare every positive count with the entire unseen zero-count group.
        cross_balance = np.sum(
            global_balance[listened_ranks] - local_balance[local_ranks]
        )

        _, play_multiplicities = np.unique(plays, return_counts=True)
        user_positive_pairs = _unequal_pairs(n_listened, play_multiplicities)
        global_positive_pairs = _unequal_pairs(n_listened, local_multiplicities)
        within_balance = 0.0
        if user_positive_pairs and global_positive_pairs:
            within_tau = kendalltau(plays, listened_ranks, variant="b").statistic
            within_balance = np.rint(
                within_tau * np.sqrt(float(user_positive_pairs) * global_positive_pairs)
            )
        user_pairs = user_positive_pairs + n_listened * (n_groups - n_listened)
        if user_pairs:
            tau[user] = (cross_balance + within_balance) / np.sqrt(
                float(user_pairs) * global_pairs
            )
    return np.clip(tau, -1.0, 1.0), entropy


def assign_fit_tertiles(
    values: np.ndarray, active_mask: np.ndarray | None = None
) -> tuple[np.ndarray, dict[str, float]]:
    """Fit tertile cutoffs on active users and label them for subgroup evaluation."""
    values = np.asarray(values, dtype=np.float64)
    active = np.ones(values.shape, dtype=bool) if active_mask is None else np.asarray(
        active_mask, dtype=bool
    )
    if values.ndim != 1 or active.shape != values.shape:
        raise ValueError("values and active_mask must be aligned user vectors")
    labels = np.full(values.shape, None, dtype=object)
    q33, q67 = np.quantile(values[active], [1 / 3, 2 / 3]) if active.any() else (0.0, 0.0)
    buckets = np.searchsorted([q33, q67], values[active], side="left")
    labels[active] = np.asarray(["low", "medium", "high"])[buckets]
    return labels, {"q33": float(q33), "q67": float(q67)}


def _minmax(scores: np.ndarray) -> np.ndarray:
    """Scale a row of already eligible scores."""
    if scores.size > 1:
        low = float(scores.min())
        span = float(scores.max()) - low
        if span >= 1e-12:
            return (scores - low) / span
    return np.zeros_like(scores)


def _eligible_items(history: sp.csr_matrix, user: int) -> np.ndarray:
    eligible = np.ones(history.shape[1], dtype=bool)
    start, stop = history.indptr[user : user + 2]
    eligible[history.indices[start:stop]] = False
    return eligible


class TasteAwareReranker:
    """Apply the fit-popularity penalty to normalized discovery CF scores."""

    def __init__(
        self,
        base_cf_score_batch_fn: Callable[[np.ndarray], np.ndarray],
        fit_history: sp.csr_matrix,
        tau_u: np.ndarray,
        item_pop: np.ndarray,
        lambda1: float,
    ) -> None:
        self.base_cf_score_batch_fn = base_cf_score_batch_fn
        self.fit_history = _positive_counts(fit_history)
        self.tau_u = np.asarray(tau_u, dtype=np.float64)
        self.item_pop = np.asarray(item_pop, dtype=np.float64)
        self.lambda1 = lambda1
        n_users, n_items = self.fit_history.shape
        if self.tau_u.shape != (n_users,) or self.item_pop.shape != (n_items,):
            raise ValueError("tau_u and item_pop must align with the fit history")

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        base = np.asarray(self.base_cf_score_batch_fn(user_indices))
        output = np.full((len(user_indices), self.fit_history.shape[1]), -np.inf, np.float32)
        if base.shape != output.shape:
            raise ValueError("CF scores must align with the batch users and fit items")
        for row, user in enumerate(user_indices):
            eligible = _eligible_items(self.fit_history, user)
            normalized = _minmax(base[row, eligible].astype(np.float64))
            penalty = self.lambda1 * (1.0 - self.tau_u[user])
            output[row, eligible] = normalized - penalty * self.item_pop[eligible]
        return output
