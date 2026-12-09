import json

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from src.knowledge_base import KBConstraints, MusicKnowledgeBase
from src.models.multi_engine import DatasetCalibrationPrior, MultiDatasetHybridEngine
from src.models.taste import TasteAwareReranker
from src.models.taste_extensions import (
    EntropyModulatedTasteReranker,
    compute_universal_taste_profile,
)


def test_universal_profile_uses_only_fit_plays_and_tied_active_item_ranks():
    fit = csr_matrix([[0, 0, 0, 0], [0, 1, 0, 0], [8, 0, 0, 0], [1, 1, 1, 0]])
    profile = compute_universal_taste_profile(fit, tail_quantile=0.5)
    np.testing.assert_allclose(profile["tail_ratio_u"], [0, 1, 0, 2 / 3])
    np.testing.assert_allclose(profile["mean_pop_pct_u"], [0, 2 / 3, 1, 2 / 3])
    np.testing.assert_allclose(profile["repeat_intensity_u"], [0, 0, 7 / 8, 0])
    np.testing.assert_allclose(profile["item_entropy_u"], [0, 0, 0, np.log(3)])
    # Artist metadata availability cannot change the interaction-only features.
    catalog_with_artists = {0: {"artist_id": "a"}, 1: {"artist_id": "b"}}
    kb = MusicKnowledgeBase(fit.shape[1], catalog_with_artists)
    without_artists = MusicKnowledgeBase(kb.n_items)
    for catalog in (kb, without_artists):
        same_fit = fit[:, :catalog.n_items]
        for feature, values in compute_universal_taste_profile(same_fit, 0.5).items():
            np.testing.assert_array_equal(values, profile[feature])


def test_universal_profile_coalesces_duplicates_and_ignores_explicit_zeros():
    counts = csr_matrix(([1, 2, 0], [0, 0, 1], [0, 3]), shape=(1, 2))
    profile = compute_universal_taste_profile(counts)
    np.testing.assert_allclose(profile["repeat_intensity_u"], [2 / 3])
    np.testing.assert_array_equal(profile["item_entropy_u"], [0])
    assert counts.nnz == 3
    for values in compute_universal_taste_profile(csr_matrix((2, 3))).values():
        np.testing.assert_array_equal(values, [0, 0])


@pytest.mark.parametrize("invalid", [-1, np.nan, np.inf])
def test_universal_profile_rejects_invalid_counts_before_coalescing(invalid):
    counts = csr_matrix(([2, invalid], [0, 0], [0, 2]), shape=(1, 1))
    with pytest.raises(ValueError, match="finite and non-negative"):
        compute_universal_taste_profile(counts)


def test_entropy_modulation_matches_base_and_preserves_discovery_mask():
    fit = csr_matrix([[1, 0, 0], [0, 1, 0]])
    tau = np.array([0.0, 0.5])
    pop = np.array([0, 0.5, 1.0])
    users = np.array([1, 0])

    def cf(batch):
        return np.array([[0, 1, 2], [2, 1, 0]])[batch]

    args = (cf, fit, tau, pop, 0.25)
    base = TasteAwareReranker(*args).score_batch(users)
    zero = EntropyModulatedTasteReranker(*args, h_u=[2, 0], beta=0).score_batch(users)
    stronger = EntropyModulatedTasteReranker(*args, h_u=[2, 0], beta=2).score_batch(users)
    np.testing.assert_array_equal(zero, base)
    np.testing.assert_array_equal(stronger[0], base[0])
    np.testing.assert_array_equal(stronger[1], [-np.inf, -0.375, 0.25])
    assert stronger.dtype == np.float32
    with pytest.raises(ValueError, match="beta"):
        EntropyModulatedTasteReranker(*args, beta=-1)


@pytest.fixture
def kb():
    return MusicKnowledgeBase(6, {
        0: {"canonical_item_id": 20, "artist_id": "a", "genres": {"jazz"}, "tags": {"live"},
            "acoustic": {"energy": 0.5, "valence": 0.5, "tempo": 90}, "popularity_tier": "mid"},
        1: {"canonical_item_id": 10, "artist_id": "b", "genres": {"jazz"},
            "acoustic": {"energy": 0.8, "valence": 0.2, "tempo": 125}},
        2: {"canonical_item_id": 30, "genres": {"rock"},
            "acoustic": {"energy": 0.4, "valence": 0.7, "tempo": 126}},
        3: {"canonical_item_id": 2, "genres": {"jazz"},
            "acoustic": {"energy": 0.1, "valence": 0.1, "tempo": 89}},
        4: {"canonical_item_id": np.nan, "acoustic": {"energy": 0.6, "tempo": np.inf}},
    })


def test_kb_rules_and_explanations_are_factual(kb):
    expected = [
        ("energetic_bright", "mid"), ("energetic_intense", "mid"),
        ("calm_bright", "fast"), ("calm_melancholic", "slow"), (None, None), (None, None),
    ]
    for idx, (mood, tempo) in enumerate(expected):
        explanation = kb.explain_recommendation(idx, {"score": 0.25})
        assert explanation["attributes"].get("mood") == mood
        assert explanation["attributes"].get("tempo_band") == tempo
        assert "score=0.25" in explanation["summary_text"]
        json.dumps(explanation, allow_nan=False)
    item = kb.explain_recommendation(0, {})
    assert item["canonical_item_id"] == 20
    assert "artist_id=a" in item["summary_text"]
    assert "live" in item["summary_text"]
    missing = kb.explain_recommendation(4, {"score": np.nan}, {"claim": "invented"})
    assert missing["canonical_item_id"] is None
    assert missing["attributes"]["acoustic"] == {"energy": 0.6}
    assert "invented" not in missing["summary_text"]


def test_kb_strict_and_relaxed_filters_keep_input_order_and_artist_exclusions(kb):
    constraints = KBConstraints(
        genres={"jazz"}, tempo_range=(90, 125), allowed_popularity_tiers={"mid"},
        exclude_artists={"a"}, allow_relaxation=False,
    )
    candidates = [4, 3, 1, 0, 5, 2]
    filtered, steps = kb.filter_candidates(candidates, constraints, min_results=2)
    assert filtered.tolist() == []
    assert steps == []
    constraints.allow_relaxation = True
    filtered, steps = kb.filter_candidates(candidates, constraints, min_results=2)
    assert filtered.tolist() == [3, 1]
    assert steps == ["allowed_popularity_tiers", "tempo_range"]


def test_engine_uses_three_priors_and_quota_after_kb_relaxation(kb):
    priors = [
        DatasetCalibrationPrior("music4all_onion", "CF and metadata", {}, "test fixture"),
        DatasetCalibrationPrior("lfm_beyms", "acoustic calibration", {"gamma": 0.5}, "fixture"),
        DatasetCalibrationPrior("yambda", "repeat calibration", {"delta": 0.5}, "fixture"),
    ]
    engine = MultiDatasetHybridEngine(kb, priors)
    result = engine.recommend_with_explanations(
        21, [1, 1, 1, 1, np.nan, -np.inf], k=3,
        fit_history_row=csr_matrix([[1, 1, 0, 0, 0, 0]]),
        constraints=KBConstraints(genres={"jazz"}, tempo_range=(90, 125)),
        min_kb_results=3,
    )
    assert [source["dataset_name"] for source in result["sources_used"]] == [
        prior.dataset_name for prior in priors
    ]
    assert result["sources_used"][1]["calibrated_params"] == {"gamma": 0.5}
    assert result["relaxation_steps"] == ["tempo_range"]
    # The filtered discovery pool has one item, so the remaining slot is a repeat.
    assert (result["repeat_count"], result["discovery_count"]) == (2, 1)
    assert [item["item_idx"] for item in result["recommendations"]] == [3, 1, 0]
    assert result["recommendations"][0]["explanation"]["constraints_matched"] == ["genres"]
    assert result["recommendations"][1]["is_repeat"]


def test_engine_enforces_quota_and_backfills_repeat_shortfall(kb):
    engine = MultiDatasetHybridEngine(kb, delta=0.5)
    scores = [0, 0, 1, 1, 1, -np.inf]
    result = engine.recommend_with_explanations(0, scores, k=3, fit_history_row={0, 1})
    assert (result["repeat_count"], result["discovery_count"]) == (1, 2)
    assert [item["item_idx"] for item in result["recommendations"]] == [3, 2, 1]
    result = engine.recommend_with_explanations(0, scores, k=4, fit_history_row={0})
    assert (result["repeat_count"], result["discovery_count"]) == (1, 3)


def test_engine_combines_content_and_taste_with_missing_content_fallback(kb):
    engine = MultiDatasetHybridEngine(kb, lambda1=0.2, gamma=0.5, beta=1)
    result = engine.recommend_with_explanations(
        0, [0, 1, 0.5, -np.inf, -np.inf, -np.inf], k=3,
        content_scores_row=[1, 0, np.nan, 0, 0, 0],
        item_pop=[0.5, 1, 0, 0, 0, 0], norm_h_u=1, tail_ratio_u=0.5,
    )
    recs = result["recommendations"]
    assert [rec["item_idx"] for rec in recs] == [2, 0, 1]
    np.testing.assert_allclose([rec["score"] for rec in recs], [0.5, 0.4, 0.3])
    assert "content_contribution" not in recs[0]["component_scores"]
    assert recs[1]["component_scores"]["content_contribution"] == 0.5
