import bz2
import math

import numpy as np
import pandas as pd
import pytest
import scipy.sparse as sp
from scipy.stats import kendalltau

from src.evaluator import BatchedFullCatalogEvaluator
from src.metrics import compute_item_popularity
from src.models.content import (
    ContentHybridModel,
    load_music4all_tfidf_tsv_bz2,
    preprocess_content_features,
)
from src.models.repeat_discovery import RepeatDiscoveryRanker, mixed_hybrid_round_robin
from src.models.taste import (
    TasteAwareReranker,
    assign_fit_tertiles,
    build_fit_item_artist_map,
    compute_user_taste_profiles,
)


def make_evaluator(history, canonical_ids, cutoffs, mode="discovery"):
    return BatchedFullCatalogEvaluator(
        *history.shape,
        np.asarray(canonical_ids),
        history,
        np.asarray(history.getnnz(axis=0)),
        cutoffs=cutoffs,
        mode=mode,
    )


@pytest.mark.parametrize("grouped", [True, False])
def test_fit_taste_profiles_against_scipy(grouped):
    counts = np.array([[2, 1, 0, 1, 0], [0, 0, 2, 0, 2], [0, 0, 0, 0, 0]])
    group_ids = np.array([10, 10, 20, 30, 40]) if grouped else None
    expected = np.column_stack((counts[:, :2].sum(axis=1), counts[:, 2:])) if grouped else counts
    global_counts = expected.sum(axis=0)
    expected_tau = [kendalltau(row, global_counts, variant="b").statistic for row in expected]
    tau, entropy = compute_user_taste_profiles(sp.csr_matrix(counts), group_ids)
    np.testing.assert_allclose(tau, np.nan_to_num(expected_tau))
    p = expected[0, expected[0] > 0] / expected[0].sum()
    np.testing.assert_allclose(entropy, [-(p * np.log(p)).sum(), math.log(2), 0.0])
    assert tau.dtype == entropy.dtype == np.float64
    labels, thresholds = assign_fit_tertiles(entropy, np.array([True, True, False]))
    assert labels.tolist() == (["low", "high", None] if grouped else ["high", "low", None])
    np.testing.assert_allclose(
        [thresholds["q33"], thresholds["q67"]], np.quantile(entropy[:2], [1 / 3, 2 / 3])
    )


def test_artist_map_fit_mode_and_tie_break():
    events = pd.DataFrame(
        {"track_id": ["a", "a", "a", "b", "b", "cold"], "artist_id": [8, 7, 8, 10, 2, 1]}
    )
    assert build_fit_item_artist_map(events, {"b": 0, "a": 1, "unmapped": 2}) == {0: 2, 1: 8}


def test_taste_scores_and_discovery_evaluation():
    history = sp.csr_matrix([[1, 0, 0, 0], [0, 1, 0, 0], [0, 1, 1, 1]])
    cf = np.array([[500, 2, 2.5, 3], [5, -500, 5, 5], [0, 0, 0, 0]])
    pop = compute_item_popularity(history.getnnz(axis=0))
    tau = np.array([-0.5, 0.0, 1.0])
    model = TasteAwareReranker(lambda users: cf[users], history, tau, pop, 0.4)
    scores = model.score_batch(np.array([0, 1]))
    assert scores.dtype == np.float32
    np.testing.assert_allclose(scores[0, 1:], [0, 0.5, 1] - 0.4 * 1.5 * pop[1:])
    np.testing.assert_allclose(scores[1, [0, 2, 3]], -0.4 * pop[[0, 2, 3]])
    evaluator = make_evaluator(history, np.arange(4), (1,))
    result = evaluator.evaluate({0: {0, 3}}, score_batch_fn=model.score_batch)
    assert result["metrics"]["recall@1"] == 1.0


def test_dense_missing_cutoff_and_fit_only_scaling():
    audio = np.array([[0, 2, np.nan, 0], [2, 6, 1, 2], [4, 10, 3, 10],
                      [np.nan, np.nan, 12, 12], [3000, 3000, 3000, 3000]])
    valid = np.ones(5, dtype=bool)
    fit = np.array([True, True, True, True, False])
    features, has_content = preprocess_content_features([(audio, valid)], None, fit)
    expected_fit = audio[:3].copy()
    expected_fit[0, 2] = 2
    expected = (expected_fit - expected_fit.mean(axis=0)) / expected_fit.std(axis=0)
    expected /= np.linalg.norm(expected, axis=1, keepdims=True)
    np.testing.assert_allclose(features[:3].toarray(), expected, atol=1e-7)
    assert has_content[:4].tolist() == [True, True, True, False]
    assert features.getrow(3).nnz == 0
    audio[4] = -1e6
    changed, _ = preprocess_content_features([(audio, valid)], None, fit)
    np.testing.assert_allclose(changed[:3].toarray(), expected, atol=1e-7)


def test_wide_sparse_blocks_stay_sparse(monkeypatch):
    def forbid_dense(*args, **kwargs):
        pytest.fail("TF-IDF preprocessing must stay sparse")

    monkeypatch.setattr(sp.csr_matrix, "toarray", forbid_dense)
    tfidf = sp.csr_matrix(([3.0, 4.0, 8.0], ([0, 0, 1], [5, 177999, 7])), shape=(3, 178000))
    tags = sp.csr_matrix(([2.0], ([0], [1])), shape=(3, 2))
    features, has_content = preprocess_content_features(
        None,
        [(tfidf, np.array([True, False, True])), (tags, np.ones(3, dtype=bool))],
    )
    assert sp.isspmatrix_csr(features)
    assert features.shape == (3, 178002)
    assert has_content.tolist() == [True, False, False]
    assert features.nnz == 3
    np.testing.assert_allclose(features.data, np.array([0.6, 0.8, 1]) / math.sqrt(2))


def test_music4all_tfidf_id_header(tmp_path):
    path = tmp_path / "id_tags_tf-idf.tsv.bz2"
    with bz2.open(path, "wt", encoding="utf-8") as stream:
        stream.write("id\ttag-a\ttag-b\ttag-c\nfoo\t0\t3.5\t0\nunused\t9\t8\t7\nbar\t0\t0\t0\n")
    features, present = load_music4all_tfidf_tsv_bz2(path, {"foo": 2, "bar": 0, "absent": 1})
    assert sp.isspmatrix_csr(features)
    assert features.dtype == np.float32
    np.testing.assert_array_equal(features.toarray(), [[0, 0, 0], [0, 0, 0], [0, 3.5, 0]])
    assert present[[2, 1]].tolist() == [True, False]


def test_content_hybrid_normalization_and_fallback():
    history = sp.csr_matrix([[1, 3, 0, 0, 0, 0], [0, 0, 1, 0, 0, 0]])
    features = sp.csr_matrix([[1.0, 0], [0, 1], [0, 0], [0, 1], [1, 0], [0, -1]])
    valid = np.array([True, True, False, True, True, True])
    cf = np.array([[100, -100, 4, 3, 2, 1], [1, 2, 500, 3, 4, 5]])
    model = ContentHybridModel(lambda users: cf[users], history, features, valid, gamma=0.5)
    scores = model.score_batch(np.array([0, 1]))
    assert scores.dtype == np.float32
    # The two history items have log weights in a 1:2 ratio.
    np.testing.assert_allclose(scores[0, 2:], [1, (2 / 3 + 1) / 2, (1 / 3 + 0.75) / 2, 0])
    np.testing.assert_allclose(scores[1, [0, 1, 3, 4, 5]], [0, 0.25, 0.5, 0.75, 1])


def test_content_only_valid_zero_score_precedes_missing_in_evaluator():
    history = sp.csr_matrix([[1, 0, 0, 0]])
    features = sp.csr_matrix([[1, 0], [0, 0], [0, 1], [0, 0]])
    valid = np.array([True, False, True, False])

    def forbid_cf(users):
        pytest.fail("gamma=1 must score from content only")

    model = ContentHybridModel(forbid_cf, history, features, valid, gamma=1.0)
    users = np.array([0])
    np.testing.assert_array_equal(model.valid_content_batch(users), [valid])
    assert model.score_batch(users)[0, 2] == 0.0
    evaluator = make_evaluator(history, [0, 1, 9, 2], (1, 2))
    for target, hit_at_one in [(2, 1.0), (1, 0.0), (3, 0.0)]:
        result = evaluator.evaluate(
            {0: {target}},
            score_batch_fn=model.score_batch,
            valid_content_batch_fn=model.valid_content_batch,
        )
        assert result["metrics"]["recall@1"] == hit_at_one
        assert result["metrics"]["recall@2"] == float(target in (1, 2))


def test_repeat_cutoffs_are_independent_and_evaluate_full_warm():
    history = sp.csr_matrix([([1] * 8 + [0] * 16)])
    cf = np.arange(24, 0, -1)[None, :]
    users = np.array([0])
    canonical_ids = np.arange(24)
    ranker = RepeatDiscoveryRanker(lambda batch: cf[batch], history, canonical_ids, 0.25)
    top10, = ranker.recommend_batch(users, 10)
    top20, = ranker.recommend_batch(users, 20)
    np.testing.assert_array_equal(top10, [0, 1, *range(8, 16)])
    np.testing.assert_array_equal(top20, [*range(5), *range(8, 23)])
    evaluator = make_evaluator(history, canonical_ids, (10, 20), "full_warm")
    result = evaluator.evaluate({0: {0, 2}}, recommend_batch_fn=ranker.recommend_batch)
    assert result["metrics"]["recall@10"] == 0.5
    assert result["metrics"]["recall@20"] == 1.0
    assert result["metrics"]["discovery_proportion@10"] == 0.8
    assert result["metrics"]["discovery_proportion@20"] == 0.75


def test_repeat_backfill_both_directions_and_merge_order():
    history = sp.csr_matrix([[1, 0, 0, 0], [1, 1, 0, 1]])
    scores = np.array([[1, 1, 7, 9], [1, 2, 9, 1]])
    ids = np.array([5, 2, 8, 1])
    users = np.array([0, 1])
    ranker = RepeatDiscoveryRanker(lambda batch: scores[batch], history, ids, 0.5)
    repeat_short = ranker.recommend_batch(users[:1], 4)[0]
    discovery_short = ranker.recommend_batch(users[1:], 3)[0]
    np.testing.assert_array_equal(repeat_short, [3, 2, 1, 0])
    np.testing.assert_array_equal(discovery_short, [2, 1, 3])
    assert len(ranker.recommend_batch(users[:1], 10)[0]) == 4
    repeat_first = RepeatDiscoveryRanker(lambda batch: scores[batch], history, ids, 1.0, "repeat_first")
    np.testing.assert_array_equal(repeat_first.recommend_batch(users[:1], 4)[0], [0, 3, 2, 1])
    unconstrained = RepeatDiscoveryRanker(lambda batch: scores[batch], history, ids, None)
    np.testing.assert_array_equal(unconstrained.recommend_batch(users[:1], 4)[0], [3, 2, 1, 0])


def test_demo_round_robin_skips_duplicates_within_each_turn():
    inputs = ([1, 2, 3], [1, 4, 4, 5], [4, 6], [6, 1, 7, 8])
    assert mixed_hybrid_round_robin(*inputs, 6) == [1, 4, 6, 7, 2, 5]
    assert mixed_hybrid_round_robin(*inputs, 10) == [1, 4, 6, 7, 2, 5, 8, 3]
    assert mixed_hybrid_round_robin(*inputs, 0) == []
