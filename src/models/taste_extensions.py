"""Fit-only item taste profiles and an entropy-modulated discovery ablation."""

import numpy as np
import scipy.sparse as sp
from scipy.special import entr
from scipy.stats import rankdata

from src.models.taste import TasteAwareReranker, _eligible_items, _minmax, _positive_counts


def compute_universal_taste_profile(
    fit_play_counts_csr, tail_quantile: float = 0.80
) -> dict[str, np.ndarray]:
    """Use raw fit play totals and average ranks divided by active catalog size."""
    if not 0.0 <= tail_quantile <= 1.0:
        raise ValueError("tail_quantile must be in [0, 1]")
    fit = fit_play_counts_csr
    if not sp.issparse(fit) or fit.format != "csr" or fit.ndim != 2:
        raise ValueError("fit_play_counts_csr must be a two-dimensional CSR")
    fit.check_format(full_check=True)
    if fit.data.dtype.kind not in "biuf" or not np.all(
        np.isfinite(fit.data) & (fit.data >= 0)
    ):
        raise ValueError("fit counts must be finite and non-negative")
    counts = _positive_counts(fit, np.float64)
    item_totals = np.asarray(counts.sum(axis=0)).ravel()
    user_totals = np.asarray(counts.sum(axis=1)).ravel()
    if not (np.isfinite(item_totals).all() and np.isfinite(user_totals).all()):
        raise ValueError("fit count totals must be finite")
    active_items = item_totals > 0
    popularity = item_totals[active_items]
    percentiles = np.zeros(counts.shape[1])
    is_tail = np.zeros(counts.shape[1], dtype=bool)
    if popularity.size:
        percentiles[active_items] = rankdata(popularity) / popularity.size
        is_tail[active_items] = popularity <= np.quantile(popularity, tail_quantile)

    unique = np.diff(counts.indptr)
    active_users = unique > 0
    denominator = np.where(active_users, user_totals, 1.0)
    repeat = np.maximum(0.0, 1.0 - unique / denominator)
    repeat[~active_users] = 0.0
    np.minimum(repeat, np.nextafter(1.0, 0.0), out=repeat)
    tail_ratio = (counts @ is_tail.astype(np.float64)) / denominator
    mean_pop_pct = (counts @ percentiles) / denominator
    # Apply entropy to each nonzero probability, then sum it by CSR row.
    counts.data = entr(counts.data / np.repeat(denominator, unique))
    entropy = np.asarray(counts.sum(axis=1)).ravel()
    entropy[unique <= 1] = 0.0
    return {
        "tail_ratio_u": np.clip(tail_ratio, 0.0, 1.0),
        "mean_pop_pct_u": np.clip(mean_pop_pct, 0.0, 1.0),
        "repeat_intensity_u": repeat,
        "item_entropy_u": entropy,
    }


class EntropyModulatedTasteReranker(TasteAwareReranker):
    """Scale entropy by the maximum across fit users (all-zero entropy stays zero)."""

    def __init__(
        self, base_cf_score_batch_fn, fit_history, tau_u, item_pop, lambda1,
        h_u=None, beta: float = 0.0,
    ) -> None:
        super().__init__(base_cf_score_batch_fn, fit_history, tau_u, item_pop, lambda1)
        if not np.isfinite(beta) or beta < 0.0:
            raise ValueError("beta must be finite and non-negative")
        if h_u is None:
            h_u = (
                compute_universal_taste_profile(fit_history)["item_entropy_u"]
                if beta else np.zeros_like(self.tau_u)
            )
        entropy = np.asarray(h_u, dtype=np.float64)
        if entropy.shape != self.tau_u.shape or not np.all(
            np.isfinite(entropy) & (entropy >= 0)
        ):
            raise ValueError("h_u must be finite, non-negative and aligned with fit users")
        maximum = entropy.max(initial=0.0)
        self.norm_h_u = entropy / maximum if maximum else np.zeros_like(entropy)
        self.beta = beta

    def score_batch(self, user_indices: np.ndarray) -> np.ndarray:
        if self.beta == 0.0:
            return super().score_batch(user_indices)
        base = np.asarray(self.base_cf_score_batch_fn(user_indices))
        output = np.full((len(user_indices), self.fit_history.shape[1]), -np.inf, np.float32)
        if base.shape != output.shape:
            raise ValueError("CF scores must align with the batch users and fit items")
        for row, user in enumerate(user_indices):
            eligible = _eligible_items(self.fit_history, user)
            normalized = _minmax(base[row, eligible].astype(np.float64))
            penalty = self.lambda1 * (1.0 - self.tau_u[user])
            penalty *= 1.0 + self.beta * self.norm_h_u[user]
            output[row, eligible] = normalized - penalty * self.item_pop[eligible]
        return output
