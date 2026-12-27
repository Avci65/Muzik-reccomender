"""Tests for the demo data builder."""
import json

import numpy as np
import pandas as pd
import scipy.sparse as sp

from scripts.build_demo_data import (
    LAMBDA1,
    LAMBDAS,
    deep_ranking,
    fold_in_user,
    history_weights,
    match_history,
    match_playlist,
    pick_profile_users,
    play_histogram,
    recommend,
    shannon_entropy,
    slot_sources,
    sound_match,
    sound_neighbours,
    sound_space,
    taste_scores,
    usual_range,
)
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


def test_history_parts_add_up_to_the_score():
    rng = np.random.default_rng(1)
    factors = rng.normal(size=(15, 4)).astype(np.float32)
    items, confidence = np.array([2, 5, 9]), np.array([1.5, 3.0, 2.0])
    parts = factors[7].astype(np.float64) @ history_weights(factors, items, confidence, 0.1)
    assert parts.shape == (3,)
    np.testing.assert_allclose(parts.sum(), factors[7] @ fold_in_user(factors, items, confidence, 0.1))


def test_profile_numbers():
    np.testing.assert_allclose(shannon_entropy(np.array([1, 1, 1, 1])), np.log(4))
    assert shannon_entropy(np.array([7])) == 0.0
    bins = play_histogram(np.array([1, 1, 2, 4, 10, 11, 300]))
    assert [b["tracks"] for b in bins] == [2, 1, 1, 1, 1, 1]
    assert [b["label"] for b in bins][-1] == "21+"


def test_usual_range_skips_missing_values():
    assert usual_range(np.array([1.0, 2.0, 3.0, 4.0, 5.0, np.nan])) == [2.0, 3.0, 4.0]
    assert usual_range(np.array([np.nan])) is None


def test_sound_match_moves_similar_tracks_up_and_is_neutral_at_zero():
    rng = np.random.default_rng(2)
    space = sound_space(rng.normal(size=(40, 13)), rng.uniform(60, 180, 40), rng.random(40), rng.random(40))
    items = np.array([0, 1, 2, 3])
    distance, nearest = sound_neighbours(space, items, k=2)
    full = np.linalg.norm(space[10] - space[items], axis=1)
    np.testing.assert_allclose(distance[10], np.sort(full)[:2].mean())
    assert nearest[10].tolist() == items[np.argsort(full)[:2]].tolist()
    scores, eligible, ids = np.linspace(1, 0, 40, dtype=np.float32), np.ones(40, bool), np.arange(40)
    eligible[items] = False
    assert sound_match(scores, distance, eligible, ids, 0.0, k=5) == [(4, 1), (5, 2), (6, 3), (7, 4), (8, 5)]
    by_sound = [i for i, _ in sound_match(scores, distance, eligible, ids, 1.0, k=5)]
    assert by_sound == (np.argsort(distance[4:], kind="stable")[:5] + 4).tolist()


def test_sound_space_treats_missing_tempo_as_average():
    space = sound_space(np.ones((3, 13)), np.array([100.0, np.nan, 120.0]), np.full(3, 0.5), np.full(3, 0.5))
    assert np.isfinite(space).all() and space[1, 13] == 0.0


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


def test_taste_weight_axis_moves_popular_tracks_down():
    n = 20
    cf = np.linspace(1.0, 0.0, n, dtype=np.float32)  # most popular tracks score highest
    popularity = np.linspace(1.0, 0.0, n)
    history = sp.csr_matrix((np.ones(1, np.float32), ([0], [n - 1])), (1, n))
    seen = np.zeros(n, bool)
    seen[n - 1] = True
    ids = np.arange(n)

    def top(mean_pop, weight):
        row = taste_scores(cf, history, popularity, mean_pop, weight)
        return recommend({"cf": cf, "taste": row, "content": cf}, seen, np.ones(n, bool), ids)["taste"]

    assert LAMBDA1 == 0.2 and LAMBDA1 in LAMBDAS and list(LAMBDAS) == sorted(LAMBDAS)
    assert top(0.0, 0.0) == list(range(10))
    # The penalty is lambda1 * (1 - mean_pop) * popularity on min-max scaled scores.
    for mean_pop in (0.1, 0.9):
        base = taste_scores(cf, history, popularity, mean_pop, 0.0)
        for weight in LAMBDAS:
            row = taste_scores(cf, history, popularity, mean_pop, weight)
            expected = base[:-1] - weight * (1 - mean_pop) * popularity[:-1]
            np.testing.assert_allclose(row[:-1], expected, atol=1e-6)
    # Strong enough for a niche listener to reverse the order, too weak for a mainstream one.
    cf[:] = np.linspace(1.0, 0.5, n)
    cf[n - 2] = 0.0  # keeps the min-max range wide
    popularity[n - 2] = 0.0
    assert popularity[top(0.0, 0.8)].mean() < popularity[top(0.95, 0.8)].mean()


def test_deep_ranking_can_fill_every_list_with_and_without_the_artist_limit():
    # One artist holds the first 40 places, then come tracks of 20 other artists.
    artists = np.array(["a"] * 40 + [f"b{i // 2}" for i in range(40)])
    kept = deep_ranking(list(range(80)), artists, k=10)
    assert [rank for _, rank in kept] == [item + 1 for item, _ in kept]
    assert [item for item, _ in kept][:30] == list(range(30))
    left = [item for item, _ in kept]
    for _ in range(3):
        used, one = {}, []
        for item in left:
            if len(one) < 10 and used.get(artists[item], 0) < 2:
                used[artists[item]] = used.get(artists[item], 0) + 1
                one.append(item)
        assert len(one) == 10
        left = [item for item in left if item not in one]
    assert deep_ranking([3, 1], artists) == [(3, 1), (1, 2)]


def test_match_history_counts_plays_and_leaves_skips_out(tmp_path):
    meta = pd.DataFrame({"artist": ["Alpha", "Béta,Gamma", "Delta"], "song": ["One", "Two (Live)", "Three"]})
    row = lambda artist, track, ms: {"endTime": "2026-01-01 10:00", "artistName": artist, "trackName": track, "msPlayed": ms}
    first = [row("Alpha", "One", 40_000), row("Alpha", "One - Remastered", 30_000), row("Alpha", "One", 29_999)]
    second = [row("Beta", "Two", 90_000), row("Unknown", "Four", 90_000), row("Delta", "Three", 10)]
    for n, rows in enumerate((first, second)):
        (tmp_path / f"StreamingHistory_music_{n}.json").write_text(json.dumps(rows), encoding="utf-8")
    found = match_history(tmp_path, meta)
    assert found["items"].tolist() == [0, 1]
    assert found["plays"].tolist() == [2, 1]
    assert (found["all_tracks"], found["all_plays"]) == (4, 4)


def test_match_playlist_uses_an_id_only_when_the_titles_agree(tmp_path):
    meta = pd.DataFrame({"artist": ["Alpha", "Alpha", "Beta feat. Gamma"], "song": ["Album", "Hit", "Three"], "spotify_id": ["a", "b", "c"]})
    path = tmp_path / "list.tsv"
    # "Album" carries the id of "Hit"; "Other" has the same wrong id and no row of its own; "Three" has another artist text.
    path.write_text("a\tHit\tAlpha\na\tOther\tAlpha\nc\tThree\tBeta\n", encoding="utf-8")
    n, items = match_playlist(path, meta)
    assert (n, items.tolist()) == (3, [1, 2])
