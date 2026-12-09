"""Single-catalog demo ranking with cross-dataset calibration provenance."""

from collections.abc import Mapping
from dataclasses import dataclass
from math import floor
from numbers import Integral, Real
from typing import Any

import numpy as np
import scipy.sparse as sp

from src.knowledge_base import KBConstraints, MusicKnowledgeBase
from src.models.taste import _minmax


@dataclass(frozen=True)
class DatasetCalibrationPrior:
    dataset_name: str
    role: str
    calibrated_params: Mapping[str, Any]
    source_metric_note: str

    def __post_init__(self):
        if self.dataset_name not in {"music4all_onion", "lfm_beyms", "yambda"}:
            raise ValueError(f"Unknown calibration dataset {self.dataset_name!r}")


def _bounded(value, name, low, high):
    value = float(value)
    if not np.isfinite(value) or not low <= value <= high:
        raise ValueError(f"{name} must be finite and in [{low}, {high}]")
    return value


class MultiDatasetHybridEngine:
    """Use provided calibration coefficients with one locally aligned catalog.

    Explicit coefficients override priors. Conflicting prior values require an
    explicit override. Other prior parameters are retained as provenance.
    """

    def __init__(
        self, knowledge_base: MusicKnowledgeBase, calibration_priors=(), *,
        lambda1=None, gamma=None, delta=None, beta=None,
    ) -> None:
        self.knowledge_base = knowledge_base
        self.calibration_priors = tuple(calibration_priors)
        self.lambda1 = self._coefficient("lambda1", lambda1, np.inf)
        self.gamma = self._coefficient("gamma", gamma, 1.0)
        self.delta = self._coefficient("delta", delta, 1.0)
        self.beta = self._coefficient("beta", beta, np.inf)

    def _coefficient(self, name, override, high):
        if override is not None:
            return _bounded(override, name, 0.0, high)
        values = {
            _bounded(prior.calibrated_params[name], name, 0.0, high)
            for prior in self.calibration_priors if name in prior.calibrated_params
        }
        if len(values) > 1:
            raise ValueError(f"Conflicting calibration values for {name}")
        return values.pop() if values else 0.0

    def _row(self, values, name):
        row = np.asarray(values, dtype=np.float64)
        if row.shape != (self.knowledge_base.n_items,):
            raise ValueError(f"{name} must align with the fit catalog")
        return row

    def _repeat_mask(self, fit_history_row):
        """Accept a CSR count row, a boolean mask or a collection of item indices."""
        mask = np.zeros(self.knowledge_base.n_items, dtype=bool)
        if fit_history_row is None:
            return mask
        if sp.issparse(fit_history_row):
            history = fit_history_row.tocsr(copy=True)
            if history.shape != (1, mask.size):
                raise ValueError("fit_history_row must align with the fit catalog")
            history.sum_duplicates()
            indices = history.indices[history.data > 0]
        else:
            indices = np.asarray(list(fit_history_row))
            if indices.dtype.kind == "b":
                if indices.shape != mask.shape:
                    raise ValueError("fit_history_row mask must align with the fit catalog")
                return indices
            if indices.ndim != 1 or (indices.size and indices.dtype.kind not in "iu"):
                raise ValueError("fit_history_row must contain fit item indices")
        if np.any(indices < 0) or np.any(indices >= mask.size):
            raise ValueError("fit_history_row contains an out-of-range fit item index")
        mask[indices.astype(np.intp)] = True
        return mask

    def recommend_with_explanations(
        self, user_idx, cf_scores_row, k=10, content_scores_row=None, tau_u=0.0,
        norm_h_u=0.0, item_pop=None, fit_history_row=None, constraints=None,
        min_kb_results=0, *, tail_ratio_u=None,
    ) -> dict[str, Any]:
        """Rank supplied rows for one local user. Non-finite CF scores are ineligible.

        Content uses a convex blend with CF where finite, with CF fallback
        elsewhere. With tail_ratio_u, use it in place of tau_u.
        """
        if not isinstance(k, Integral) or k < 0:
            raise ValueError("k must be a non-negative integer")
        tau = _bounded(tau_u, "tau_u", -1.0, 1.0)
        if tail_ratio_u is not None:
            tau = _bounded(tail_ratio_u, "tail_ratio_u", 0.0, 1.0)
        entropy = _bounded(norm_h_u, "norm_h_u", 0.0, 1.0)
        cf = self._row(cf_scores_row, "cf_scores_row")
        eligible = np.isfinite(cf)
        norm_cf = np.zeros_like(cf)
        norm_cf[eligible] = _minmax(cf[eligible])
        weighted_cf = norm_cf.copy()
        content = np.zeros_like(cf)
        content_used = np.zeros(cf.shape, dtype=bool)
        if content_scores_row is not None:
            raw_content = self._row(content_scores_row, "content_scores_row")
            content_used = eligible & np.isfinite(raw_content) & (self.gamma > 0)
            weighted_cf[content_used] *= 1.0 - self.gamma
            content[content_used] = self.gamma * _minmax(raw_content[content_used])

        penalty = np.zeros_like(cf)
        if item_pop is not None:
            popularity = self._row(item_pop, "item_pop")
            if not np.all(np.isfinite(popularity) & (popularity >= 0.0) & (popularity <= 1.0)):
                raise ValueError("item_pop must contain finite normalized popularity in [0, 1]")
            penalty = self.lambda1 * (1.0 - tau) * (1.0 + self.beta * entropy) * popularity
        scores = weighted_cf + content - penalty

        kb = self.knowledge_base
        candidates = np.flatnonzero(eligible)
        steps = []
        if constraints is not None:
            candidates, steps = kb.filter_candidates(candidates, constraints, min_kb_results)

        def ranking_key(idx):
            canonical_id = kb.canonical_item_id(idx)
            # Numeric IDs sort numerically, strings lexically, absent IDs by index.
            if isinstance(canonical_id, Real):
                id_key = (0, canonical_id)
            elif canonical_id is not None:
                id_key = (1, canonical_id)
            else:
                id_key = (2, idx)
            return (-scores[idx], id_key, idx)

        ranked = np.asarray(sorted(candidates, key=ranking_key), dtype=np.intp)
        repeats = self._repeat_mask(fit_history_row)
        ranked_repeats = repeats[ranked]
        repeat_quota = floor(self.delta * k)
        n_repeat = min(int(ranked_repeats.sum()), repeat_quota)
        n_discovery = min(int((~ranked_repeats).sum()), k - n_repeat)
        n_repeat = min(int(ranked_repeats.sum()), k - n_discovery)
        selected = np.zeros(cf.shape, dtype=bool)
        selected[ranked[ranked_repeats][:n_repeat]] = True
        selected[ranked[~ranked_repeats][:n_discovery]] = True

        recommendations = []
        for idx in ranked[selected[ranked]]:
            components = {
                "norm_cf": float(norm_cf[idx]),
                "weighted_cf": float(weighted_cf[idx]),
                "taste_penalty": float(penalty[idx]),
                "score": float(scores[idx]),
            }
            if content_used[idx]:
                components["content_contribution"] = float(content[idx])
            matched = [] if constraints is None else [
                name for name in kb.matched_constraints(idx, constraints) if name not in steps
            ]
            explanation = kb.explain_recommendation(idx, components, constraints_matched=matched)
            recommendations.append({
                "item_idx": int(idx),
                "canonical_item_id": explanation["canonical_item_id"],
                "score": float(scores[idx]),
                "component_scores": components,
                "is_repeat": bool(repeats[idx]),
                "explanation": explanation,
                "kb_attributes": explanation["attributes"],
            })
        return {
            "recommendations": recommendations,
            "relaxation_steps": steps,
            "sources_used": [
                {
                    "dataset_name": prior.dataset_name,
                    "role": prior.role,
                    "calibrated_params": dict(prior.calibrated_params),
                    "source_metric_note": prior.source_metric_note,
                }
                for prior in self.calibration_priors
            ],
            "repeat_count": n_repeat,
            "discovery_count": n_discovery,
        }
