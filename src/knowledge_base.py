"""Local metadata, qualitative rules and factual recommendation explanations."""

from dataclasses import dataclass
from numbers import Integral, Real
from typing import Any

import numpy as np


@dataclass
class KBConstraints:
    genres: set[str] | None = None
    moods: set[str] | None = None
    tempo_range: tuple[float, float] | None = None
    energy_range: tuple[float, float] | None = None
    valence_range: tuple[float, float] | None = None
    allowed_popularity_tiers: set[str] | None = None
    exclude_artists: set[Any] | None = None
    allow_relaxation: bool = True


def _finite_number(value):
    return isinstance(value, Real) and np.isfinite(value)


def _python_scalar(value):
    return value.item() if isinstance(value, np.generic) else value


def _observed_id(value):
    value = _python_scalar(value)
    if isinstance(value, str) and value.strip():
        return value
    if isinstance(value, Integral) and not isinstance(value, bool):
        return value
    if _finite_number(value) and not isinstance(value, bool):
        return value
    return None


def _labels(values) -> set[str]:
    if isinstance(values, str):
        values = [values]
    if values is None or isinstance(values, Real):
        return set()
    return {value for value in values if isinstance(value, str) and value.strip()}


class MusicKnowledgeBase:
    """Store metadata already aligned to the internal fit catalog.

    Relax popularity tier first, then valence, energy, tempo, mood and genre.
    Artist exclusions always apply. Missing attributes fail positive filters.
    """

    _relaxation_order = (
        "allowed_popularity_tiers", "valence_range", "energy_range",
        "tempo_range", "moods", "genres",
    )
    _tiers = {"mainstream", "mid", "long_tail"}

    def __init__(self, n_items: int, item_metadata=None) -> None:
        if not isinstance(n_items, Integral) or n_items < 0:
            raise ValueError("n_items must be a non-negative integer")
        self.n_items = int(n_items)
        self._items = {}
        for idx, metadata in (item_metadata or {}).items():
            self._validate_index(idx)
            acoustic = {
                key: float(value)
                for key, value in (metadata.get("acoustic") or {}).items()
                if _finite_number(value)
            }
            tier = metadata.get("popularity_tier")
            self._items[idx] = {
                "canonical_item_id": _observed_id(metadata.get("canonical_item_id")),
                "artist_id": _observed_id(metadata.get("artist_id")),
                "genres": _labels(metadata.get("genres")),
                "tags": _labels(metadata.get("tags")),
                "acoustic": acoustic,
                "popularity_tier": tier if tier in self._tiers else None,
                "mood": self.derive_mood(acoustic.get("energy"), acoustic.get("valence")),
                "tempo_band": self.derive_tempo_band(acoustic.get("tempo")),
            }

    def _validate_index(self, idx):
        if not isinstance(idx, Integral) or not 0 <= idx < self.n_items:
            raise ValueError(f"Invalid fit item index {idx!r}")

    @staticmethod
    def derive_mood(energy, valence) -> str | None:
        if not (_finite_number(energy) and _finite_number(valence)):
            return None
        if energy >= 0.5:
            return "energetic_bright" if valence >= 0.5 else "energetic_intense"
        return "calm_bright" if valence >= 0.5 else "calm_melancholic"

    @staticmethod
    def derive_tempo_band(tempo) -> str | None:
        if not _finite_number(tempo):
            return None
        if tempo < 90:
            return "slow"
        return "mid" if tempo <= 125 else "fast"

    def canonical_item_id(self, item_idx: int):
        self._validate_index(item_idx)
        return self._items.get(item_idx, {}).get("canonical_item_id")

    def matched_constraints(self, item_idx: int, constraints: KBConstraints) -> list[str]:
        self._validate_index(item_idx)
        item = self._items.get(item_idx, {})
        acoustic = item.get("acoustic", {})
        matches = []
        for name in (*reversed(self._relaxation_order), "exclude_artists"):
            rule = getattr(constraints, name)
            if rule is None:
                continue
            if name.endswith("_range"):
                value = acoustic.get(name.removesuffix("_range"))
                matched = value is not None and rule[0] <= value <= rule[1]
            elif name == "genres":
                matched = bool(item.get("genres", set()).intersection(rule))
            elif name == "moods":
                matched = item.get("mood") is not None and item["mood"] in rule
            elif name == "allowed_popularity_tiers":
                matched = item.get("popularity_tier") is not None and item["popularity_tier"] in rule
            else:
                matched = item.get("artist_id") not in rule
            if matched:
                matches.append(name)
        return matches

    def filter_candidates(
        self, candidate_indices, constraints: KBConstraints, min_results: int = 0
    ) -> tuple[np.ndarray, list[str]]:
        if not isinstance(min_results, Integral) or min_results < 0:
            raise ValueError("min_results must be a non-negative integer")
        candidates = list(candidate_indices)
        active = {
            name for name in (*self._relaxation_order, "exclude_artists")
            if getattr(constraints, name) is not None
        }
        matches = [set(self.matched_constraints(idx, constraints)) for idx in candidates]
        steps = []
        filtered = [idx for idx, found in zip(candidates, matches) if active <= found]
        if constraints.allow_relaxation:
            for name in self._relaxation_order:
                if len(filtered) >= min_results:
                    break
                if name in active:
                    active.remove(name)
                    steps.append(name)
                    filtered = [idx for idx, found in zip(candidates, matches) if active <= found]
        return np.asarray(filtered, dtype=np.intp), steps

    def explain_recommendation(
        self, item_idx: int, component_scores, user_taste_summary=None, constraints_matched=None
    ) -> dict[str, Any]:
        """Render observed item facts, derived labels and supplied finite scores."""
        canonical_id = self.canonical_item_id(item_idx)
        attributes = {}
        for name, value in self._items.get(item_idx, {}).items():
            if name == "canonical_item_id" or value is None:
                continue
            if isinstance(value, set):
                attributes[name] = sorted(value)
            elif isinstance(value, dict):
                attributes[name] = dict(sorted(value.items()))
            else:
                attributes[name] = value
        scores = {
            name: float(value) for name, value in component_scores.items()
            if _finite_number(value)
        }
        facts = [f"{name}={value}" for name, value in attributes.items() if value or value == 0]
        facts.extend(f"{name}={value:.6g}" for name, value in scores.items())
        return {
            "item_idx": int(item_idx),
            "canonical_item_id": canonical_id,
            "attributes": attributes,
            "component_scores": scores,
            "constraints_matched": list(constraints_matched or ()),
            "summary_text": ", ".join(facts),
        }
