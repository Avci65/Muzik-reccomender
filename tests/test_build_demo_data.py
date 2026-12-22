"""Tests for the demo data builder."""
import numpy as np
import scipy.sparse as sp

from scripts.build_demo_data import fold_in_user, pick_profile_users, recommend, slot_sources
from src.models.als import ImplicitALSModel


def test_fold_in_matches_implicit_user_step():
    rng = np.random.default_rng(0)
    plays = sp.csr_matrix(rng.integers(0, 4, (30, 20)).astype(np.float32))
    model = ImplicitALSModel(factors=4, regularization=0.1, alpha=1.0, weighting="log", iterations=3).fit(plays)
    row = plays[5]
    confidence = 1.0 + np.log1p(row.data)
    conf_row = sp.csr_matrix((confidence.astype(np.float32), row.indices, row.indptr), row.shape)
    expected = model.model.recalculate_user(0, conf_row)
    actual = fold_in_user(model.item_factors, row.indices, confidence, 0.1)
    np.testing.assert_allclose(actual, np.ravel(expected), rtol=1e-2, atol=1e-3)


def test_mood_filter_applies_to_every_list_and_repeat_uses_history():
    scores = {s: np.arange(12, 0, -1, dtype=float) for s in ("cf", "taste", "content")}
    seen = np.zeros(12, bool)
    seen[[0, 1, 2]] = True
    mood = np.zeros(12, bool)
    mood[[1, 4, 5, 6]] = True
    lists = recommend(scores, seen, mood, np.arange(12), k=4)
    assert lists["repeat"] == [1]
    assert lists["cf"] == [4, 5, 6]
    assert lists["mixed"] == [4, 5, 6, 1]
    assert slot_sources(lists) == ["cf", "taste", "content", "repeat"]


def test_profile_users_follow_the_rule():
    n = 100
    values = np.linspace(0.0, 1.0, n)
    profile = {"mean_pop_pct_u": values, "repeat_intensity_u": values[::-1]}
    tracks = np.full(n, 60)
    tracks[-1] = 10
    picked = pick_profile_users(profile, tracks)
    assert picked["niche"] < 10 and picked["mainstream"] >= 88 and picked["repeat_heavy"] < 11
    assert tracks[picked["mainstream"]] >= 50
