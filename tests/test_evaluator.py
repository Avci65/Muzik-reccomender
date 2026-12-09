"""Synthetic unit tests for src/metrics.py and src/evaluator.py (T-008)."""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pytest
import scipy.sparse as sp
import yaml

from src.evaluator import (
    BatchedFullCatalogEvaluator,
    select_top_k_deterministic,
    write_run_bundle,
)
from src.metrics import (
    aggregate_seed_metrics,
    avg_norm_pop_at_k,
    catalog_coverage_at_k,
    compute_item_popularity,
    compute_item_self_info,
    discovery_proportion_at_k,
    ndcg_at_k,
    recall_at_k,
    self_info_novelty_at_k,
)


def test_hand_verified_recall_and_ndcg() -> None:
    gt = {1, 3, 5}
    rec = [3, 2, 1, 4]  # hits at rank 1 (item 3) and rank 3 (item 1)

    assert recall_at_k(rec, gt, k=2) == pytest.approx(1.0 / 3.0)
    assert recall_at_k(rec, gt, k=4) == pytest.approx(2.0 / 3.0)

    # k=2: DCG = 1/log2(2) = 1.0; IDCG = 1/log2(2) + 1/log2(3)
    expected_idcg_2 = 1.0 / math.log2(2) + 1.0 / math.log2(3)
    assert ndcg_at_k(rec, gt, k=2) == pytest.approx(1.0 / expected_idcg_2)

    # k=4 (|G_u|=3 < k=4): IDCG sums over min(3, 4) = 3 ideal positions
    expected_dcg_4 = 1.0 / math.log2(2) + 1.0 / math.log2(4)
    expected_idcg_4 = 1.0 / math.log2(2) + 1.0 / math.log2(3) + 1.0 / math.log2(4)
    assert ndcg_at_k(rec, gt, k=4) == pytest.approx(expected_dcg_4 / expected_idcg_4)

    # Unpadded short list: rec has 1 item while k=10 and |G_u|=3
    assert ndcg_at_k([5], gt, k=10) == pytest.approx(1.0 / expected_idcg_4)
    assert recall_at_k([], gt, k=10) == 0.0
    assert ndcg_at_k([], gt, k=10) == 0.0


def test_deterministic_tie_break_int_and_string_ids() -> None:
    # Integer canonical IDs: scores tie at 0.5 -> lower canonical_item_id wins
    scores = np.array([0.5, 0.9, 0.5, 0.5, 0.2], dtype=np.float64)
    eligible = np.ones(5, dtype=bool)
    canon_int = np.array([40, 10, 20, 30, 5], dtype=np.int64)

    top3 = select_top_k_deterministic(scores, eligible, canon_int, k=3)
    # idx 1 (score 0.9, id 10), then tie at 0.5: idx 2 (id 20), idx 3 (id 30)
    assert list(top3) == [1, 2, 3]

    # String canonical IDs (Music4All-Onion track_id style)
    canon_str = np.array(["trk_z", "trk_a", "trk_b", "trk_m", "trk_0"], dtype=object)
    top3_str = select_top_k_deterministic(scores, eligible, canon_str, k=3)
    # idx 1 (score 0.9), then tie at 0.5: "trk_b" (idx 2), "trk_m" (idx 3)
    assert list(top3_str) == [1, 2, 3]


def test_eligible_mask_before_neg_inf_rq3_guard() -> None:
    """Fit-history items (eligible=False) must NEVER enter top-K even when
    eligible items have missing content (-inf) and fit items have lower item_ids.
    Valid-content eligible items (even score 0.0) must beat missing-content items.
    """
    # Item 0: fit-history (ineligible!), lowest canonical ID "000_fit", huge score, valid content
    # Item 1: eligible, missing content, high residual score 0.8 (or -inf)
    # Item 2: eligible, valid content, min-max score 0.0
    # Item 3: fit-history (ineligible!), score -inf
    # Item 4: eligible, missing content, score -inf, lower ID than item 1
    scores = np.array([100.0, -np.inf, 0.0, -np.inf, -np.inf], dtype=np.float64)
    eligible_mask = np.array([False, True, True, False, True], dtype=bool)
    canon_ids = np.array(["000_fit", "002_miss_b", "005_valid_zero", "001_fit_inf", "001_miss_a"], dtype=object)
    valid_content = np.array([True, False, True, False, False], dtype=bool)

    top3 = select_top_k_deterministic(
        scores=scores,
        eligible_mask=eligible_mask,
        canonical_item_ids=canon_ids,
        k=3,
        valid_content_mask=valid_content,
    )
    # Item 0 and 3 are ineligible and MUST NOT appear.
    # Eligible item 2 (valid_content=True, score=0.0) MUST rank first ahead of missing-content items.
    # Missing-content eligible items tie at -inf -> "001_miss_a" (idx 4) before "002_miss_b" (idx 1).
    assert list(top3) == [2, 4, 1]

    # Even if missing-content eligible items have different high raw scores (0.99 vs 0.5),
    # their scores MUST be ignored (-inf sentinel) so valid_content=True (score=0.0) ranks first
    # and all missing-content items tie-break strictly by canonical_item_ids ascending.
    scores_unmasked = np.array([100.0, 0.99, 0.0, 50.0, 0.5], dtype=np.float64)
    top3_tiered = select_top_k_deterministic(
        scores=scores_unmasked,
        eligible_mask=eligible_mask,
        canonical_item_ids=canon_ids,
        k=3,
        valid_content_mask=valid_content,
    )
    assert list(top3_tiered) == [2, 4, 1]


def test_short_list_handling_without_padding() -> None:
    scores = np.array([0.1, 0.4, 0.9, 0.2], dtype=np.float64)
    eligible = np.array([True, False, True, False], dtype=bool)
    canon = np.array([0, 1, 2, 3], dtype=np.int64)

    recs = select_top_k_deterministic(scores, eligible, canon, k=10)
    assert len(recs) == 2
    assert list(recs) == [2, 0]


def test_zero_denominator_popularity_and_beyond_accuracy_metrics() -> None:
    # Constant listener counts -> zero denominator -> all 0.0
    const_pop = compute_item_popularity(np.array([5, 5, 5], dtype=np.int64))
    assert np.allclose(const_pop, 0.0)
    assert np.allclose(compute_item_popularity(np.array([7])), np.array([0.0]))

    # Non-constant listener counts: log1p min-max
    counts = np.array([1, 3, 7], dtype=np.int64)
    pop = compute_item_popularity(counts)
    expected_pop = (np.log1p(counts) - np.log1p(1)) / (np.log1p(7) - np.log1p(1))
    assert np.allclose(pop, expected_pop)

    # Self-info: -log2(max(1, n_i) / n_fit_users)
    self_info = compute_item_self_info(np.array([0, 2, 8]), n_fit_users=16)
    assert np.allclose(self_info, np.array([4.0, 3.0, 1.0]))

    assert avg_norm_pop_at_k([0, 2], pop) == pytest.approx(0.5)
    assert self_info_novelty_at_k([0, 1], self_info) == pytest.approx(3.5)
    assert catalog_coverage_at_k(3, 10) == pytest.approx(0.3)
    assert discovery_proportion_at_k([0, 1, 2, 3], fit_history={0, 2}) == pytest.approx(0.5)


def test_batched_vs_full_sort_and_empty_gt_exclusion() -> None:
    rng = np.random.default_rng(42)
    n_users, n_items = 7, 15
    canon_ids = np.array([f"item_{i:02d}" for i in range(n_items)], dtype=object)
    scores_mat = rng.normal(size=(n_users, n_items))
    # Inject exact ties on user 0 and user 3
    scores_mat[0, [2, 4, 6]] = 1.25
    scores_mat[3, [1, 5, 9]] = -0.3

    fit_hist = [
        {0, 1},
        {2, 3, 4},
        {5},
        {0, 2, 4},
        {6, 7},
        {8, 9},
        {10, 11},
    ]
    # User 4 has empty eval GT; User 5 has eval GT consisting ONLY of fit items (excluded in discovery!)
    eval_gt = [
        {2, 10},       # active in discovery: {2, 10}
        {0, 2, 12},    # active in discovery: {0, 12} (2 is filtered)
        {6, 7},        # active in discovery: {6, 7}
        {1, 3},        # active in discovery: {1, 3}
        set(),         # empty raw GT
        {8, 9},        # raw GT non-empty, but all seen in fit -> empty in discovery!
        {14},          # active in discovery: {14}
    ]
    listeners = np.arange(1, n_items + 1, dtype=np.int64)

    def score_fn(user_idx: np.ndarray) -> np.ndarray:
        return scores_mat[user_idx]

    eval_b2 = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_ids,
        fit_history=fit_hist,
        item_unique_listeners=listeners,
        cutoffs=(3, 5),
        batch_size=2,
        mode="discovery",
    )
    eval_full = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_ids,
        fit_history=fit_hist,
        item_unique_listeners=listeners,
        cutoffs=(3, 5),
        batch_size=n_users,
        mode="discovery",
    )

    res_b2 = eval_b2.evaluate(eval_gt, score_batch_fn=score_fn)
    res_full = eval_full.evaluate(eval_gt, score_batch_fn=score_fn)

    assert res_b2["n_users"] == 5  # users 0, 1, 2, 3, 6
    assert res_b2["counts"]["fit_users"] == 7
    assert res_b2["counts"]["eval_raw_users"] == 6
    assert res_b2["counts"]["excluded_empty_gt_users"] == 2
    assert res_b2["counts"]["excluded_all_seen_in_discovery_users"] == 1
    assert res_b2["metrics"] == pytest.approx(res_full["metrics"])

    # Verify full-sort reference equivalence explicitly for user 0
    for k in (3, 5):
        elig_0 = np.ones(n_items, dtype=bool)
        elig_0[list(fit_hist[0])] = False
        full_order = sorted(
            [i for i in range(n_items) if elig_0[i]],
            key=lambda i: (-scores_mat[0, i], str(canon_ids[i])),
        )[:k]
        got = select_top_k_deterministic(scores_mat[0], elig_0, canon_ids, k)
        assert list(got) == full_order


def test_full_warm_independent_per_k_and_subgroups() -> None:
    # 3 users, 6 items; CSR input format
    n_users, n_items = 3, 6
    fit_csr = sp.csr_matrix(
        ([1.0, 2.0, 1.0, 3.0, 1.0], ([0, 0, 1, 1, 2], [0, 1, 2, 3, 4])),
        shape=(n_users, n_items),
    )
    eval_csr = sp.csr_matrix(
        ([1.0, 1.0, 1.0, 1.0], ([0, 0, 1, 2], [0, 5, 2, 4])),
        shape=(n_users, n_items),
    )
    canon_ids = np.arange(n_items, dtype=np.int64)
    listeners = np.array([2, 1, 1, 1, 1, 3], dtype=np.int64)

    seen_ks: list[int] = []

    def rq4_independent_recommend(batch_users: np.ndarray, k: int) -> list[np.ndarray]:
        """Simulates RQ4 independent per-K construction where K=2 is NOT prefix of K=4."""
        seen_ks.append(k)
        out = []
        for u in batch_users:
            if int(u) == 0:
                # At k=2: [0, 5] (1 repeat, 1 disc); at k=4: [0, 1, 5, 4] (2 repeats, 2 disc)
                out.append(np.array([0, 5] if k == 2 else [0, 1, 5, 4], dtype=np.int64))
            elif int(u) == 1:
                out.append(np.array([2, 0] if k == 2 else [2, 3, 0, 1], dtype=np.int64))
            else:
                out.append(np.array([4, 0] if k == 2 else [4, 0, 1, 2], dtype=np.int64))
        return out

    evaluator = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_ids,
        fit_history=fit_csr,
        item_unique_listeners=listeners,
        cutoffs=(2, 4),
        batch_size=2,
        mode="full_warm",
    )
    subgroups = {
        "h_u": ["low", "high", "low"],
        "tau_u": ["medium", None, "high"],
    }
    res = evaluator.evaluate(
        eval_csr,
        recommend_batch_fn=rq4_independent_recommend,
        subgroups=subgroups,
    )

    assert sorted(set(seen_ks)) == [2, 4]
    assert res["n_users"] == 3
    # User 0: gt={0,5}, rec@2=[0,5] -> recall=1.0, disc=0.5
    # User 1: gt={2}, rec@2=[2,0] -> recall=1.0, disc=0.5 (item 2 in fit, item 0 not in fit)
    # User 2: gt={4}, rec@2=[4,0] -> recall=1.0, disc=0.5
    assert res["metrics"]["recall@2"] == pytest.approx(1.0)
    assert res["metrics"]["discovery_proportion@2"] == pytest.approx(0.5)
    # At k=4, user 0 has 2 repeats {0,1} and 2 disc {5,4} -> 0.5; user 1 has {2,3} rep, {0,1} disc -> 0.5; user 2 has {4} rep, {0,1,2} disc -> 0.75
    assert res["metrics"]["discovery_proportion@4"] == pytest.approx((0.5 + 0.5 + 0.75) / 3.0)
    assert res["subgroups"]["h_u"]["low"]["n_users"] == 2
    assert res["subgroups"]["h_u"]["high"]["n_users"] == 1
    assert "tau_u" in res["subgroups"] and res["subgroups"]["tau_u"]["medium"]["n_users"] == 1


def test_discovery_mode_rejects_fit_history_leak_from_callback() -> None:
    evaluator = BatchedFullCatalogEvaluator(
        n_fit_users=1,
        n_fit_items=4,
        canonical_item_ids=np.arange(4),
        fit_history=[{0}],
        item_unique_listeners=np.array([1, 1, 1, 1]),
        cutoffs=(2,),
        mode="discovery",
    )

    def leaky_fn(batch_users: np.ndarray, k: int) -> list[np.ndarray]:
        return [np.array([0, 1], dtype=np.int64)]

    with pytest.raises(ValueError, match="fit-history leak"):
        evaluator.evaluate([{2}], recommend_batch_fn=leaky_fn)


def test_aggregate_seed_metrics_5_seeds_and_write_run_bundle(tmp_path: Path) -> None:
    per_seed = [
        {"ndcg@10": 0.10, "recall@10": 0.20},
        {"ndcg@10": 0.12, "recall@10": 0.22},
        {"ndcg@10": 0.14, "recall@10": 0.24},
        {"ndcg@10": 0.11, "recall@10": 0.21},
        {"ndcg@10": 0.13, "recall@10": 0.23},
    ]
    agg = aggregate_seed_metrics(per_seed)
    assert agg["n_seeds"] == 5
    assert agg["mean"]["ndcg@10"] == pytest.approx(0.12)
    assert agg["std"]["ndcg@10"] == pytest.approx(float(np.std([0.10, 0.12, 0.14, 0.11, 0.13], ddof=1)))

    single = aggregate_seed_metrics([{"ndcg@10": 0.25}])
    assert single["n_seeds"] == 1
    assert single["std"]["ndcg@10"] == 0.0

    with pytest.raises(ValueError, match="mismatch"):
        aggregate_seed_metrics([{"a": 1.0}, {"b": 2.0}])

    run_dir = tmp_path / "runs" / "pilot_als_001"
    cfg = {"status": "FROZEN_T006_20261209", "seed": 42}
    manifest = {"run_id": "pilot_als_001", "n_users": 5}
    written = write_run_bundle(run_dir, cfg, manifest, agg)

    assert written == run_dir
    assert yaml.safe_load((run_dir / "config.yaml").read_text(encoding="utf-8")) == cfg
    assert json.loads((run_dir / "manifest.json").read_text(encoding="utf-8")) == manifest
    assert json.loads((run_dir / "metrics.json").read_text(encoding="utf-8")) == agg


def test_evaluator_valid_content_batch_fn_and_all_empty_gt_and_full_warm_scores() -> None:
    # Test valid_content_batch_fn end-to-end inside BatchedFullCatalogEvaluator
    n_users, n_items = 2, 5
    canon_unicode = np.array(["a", "b", "c", "d", "e"])  # <U1 dtype
    fit_hist = [{0}, {1}]
    eval_gt = [{2}, {3}]
    listeners = np.array([1, 2, 3, 4, 5], dtype=np.int64)

    def score_fn(users: np.ndarray) -> np.ndarray:
        # Item 0 is fit history for user 0 (huge score 99.0, valid=True)
        # Item 2 is eligible for user 0 (score 0.0, valid=True) -> MUST beat missing items 1,3,4
        return np.tile(np.array([99.0, 0.9, 0.0, -np.inf, 0.5]), (len(users), 1))

    def valid_fn(users: np.ndarray) -> np.ndarray:
        return np.tile(np.array([True, False, True, False, False]), (len(users), 1))

    ev_disc = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_unicode,
        fit_history=fit_hist,
        item_unique_listeners=listeners,
        cutoffs=(1, 2),
        batch_size=1,
        mode="discovery",
    )
    res_rq3 = ev_disc.evaluate(eval_gt, score_batch_fn=score_fn, valid_content_batch_fn=valid_fn)
    # User 0: top-1 MUST be item 2 (gt={2}) -> recall@1 == 1.0
    # User 1: item 1 is masked; item 0 & 2 are valid_content -> top-2 are [0, 2], gt={3} -> recall@1 == 0.0
    assert res_rq3["metrics"]["recall@1"] == pytest.approx(0.5)

    # All-empty GT users -> safe n_users == 0 without ZeroDivisionError
    res_empty = ev_disc.evaluate([set(), set()], score_batch_fn=score_fn)
    assert res_empty["n_users"] == 0
    assert res_empty["counts"]["excluded_empty_gt_users"] == 2
    assert res_empty["metrics"]["ndcg@1"] == 0.0

    # full_warm with score_batch_fn
    ev_warm = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_unicode,
        fit_history=fit_hist,
        item_unique_listeners=listeners,
        cutoffs=(1,),
        batch_size=2,
        mode="full_warm",
    )
    res_warm = ev_warm.evaluate([{0}, {0}], score_batch_fn=score_fn)
    # Item 0 has score 99.0 and is eligible in full_warm -> recommended [0] for both users
    assert res_warm["metrics"]["recall@1"] == pytest.approx(1.0)
    # User 0 had 0 in fit_history (0% discovery), User 1 had only 1 in fit_history (100% discovery)
    assert res_warm["metrics"]["discovery_proportion@1"] == pytest.approx(0.5)


def test_memory_cap_batch_capping_float32_and_callback_sparse_json_guards(tmp_path: Path) -> None:
    n_users, n_items = 5, 10
    observed_batch_sizes: list[int] = []
    observed_dtypes: list[np.dtype] = []

    # 10 items * 4 bytes (float32) = 40 bytes/row; cap=80 bytes -> effective_batch_size == 2
    def float32_score_fn(users: np.ndarray) -> np.ndarray:
        observed_batch_sizes.append(len(users))
        out = np.arange(n_items, dtype=np.float32)[None, :] + users[:, None].astype(np.float32)
        observed_dtypes.append(out.dtype)
        return out

    # Include explicit zero in CSR fit & eval matrices; eliminate_zeros must drop explicit 0.0 entries
    fit_csr = sp.csr_matrix(
        ([1.0, 0.0, 1.0, 1.0, 1.0, 1.0], ([0, 0, 1, 2, 3, 4], [0, 9, 1, 2, 3, 4])),
        shape=(n_users, n_items),
    )
    eval_csr = sp.csr_matrix(
        ([1.0, 0.0, 1.0, 1.0, 1.0, 1.0], ([0, 0, 1, 2, 3, 4], [9, 8, 8, 8, 8, 8])),
        shape=(n_users, n_items),
    )
    ev = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=np.arange(n_items, dtype=np.int64),
        fit_history=fit_csr,
        item_unique_listeners=np.ones(n_items, dtype=np.int64),
        cutoffs=(2,),
        batch_size=100,
        mode="discovery",
        max_score_buffer_bytes=80,
    )
    assert ev.effective_batch_size == 2
    res = ev.evaluate(eval_csr, score_batch_fn=float32_score_fn)
    assert observed_batch_sizes == [2, 2, 1]
    assert all(dt == np.float32 for dt in observed_dtypes)
    # Item 9 had explicit 0.0 in fit_csr for user 0, so it was eliminated and remains eligible & recommended
    assert res["metrics"]["recall@2"] == pytest.approx(1.0)

    # recommend_batch_fn guards: negative, out-of-range, and duplicate indices must raise ValueError
    for bad_rec in ([-1, 2], [2, 10], [2, 2]):
        with pytest.raises(ValueError):
            ev.evaluate([{2}, set(), set(), set(), set()], recommend_batch_fn=lambda u, k, b=bad_rec: [np.array(b)])

    # Exact zero-std guard on identical floating-point values across 5 seeds
    identical = [{"ndcg@10": 0.1234567890123456} for _ in range(5)]
    agg = aggregate_seed_metrics(identical)
    assert agg["std"]["ndcg@10"] == 0.0

    # write_run_bundle rejects NaN and empty manifest fields
    with pytest.raises(ValueError):
        write_run_bundle(tmp_path / "bad_nan", {}, {"run_id": "x"}, {"ndcg@10": float("nan")})
    with pytest.raises(ValueError):
        write_run_bundle(tmp_path / "bad_empty", {}, {"run_id": "  "}, {"ndcg@10": 0.1})


def test_strict_byte_cap_and_integer_only_callback_validation() -> None:
    n_users, n_items = 3, 10
    canon = np.arange(n_items, dtype=np.int64)
    fit_hist = [{0}, {1}, {2}]
    listeners = np.ones(n_items, dtype=np.int64)

    # (a) Single row exceeds max_score_buffer_bytes (10 * 4 = 40 > 32) -> ValueError in __init__
    with pytest.raises(ValueError, match="max_score_buffer_bytes"):
        BatchedFullCatalogEvaluator(
            n_fit_users=n_users,
            n_fit_items=n_items,
            canonical_item_ids=canon,
            fit_history=fit_hist,
            item_unique_listeners=listeners,
            cutoffs=(2,),
            batch_size=4,
            max_score_buffer_bytes=32,
        )

    # Wider dtype (float64) returned by score_batch_fn blows past cap (2 * 10 * 8 = 160 > 80) -> ValueError
    ev = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon,
        fit_history=fit_hist,
        item_unique_listeners=listeners,
        cutoffs=(2,),
        batch_size=2,
        max_score_buffer_bytes=80,
    )
    with pytest.raises(ValueError, match="max_score_buffer_bytes"):
        ev.evaluate(
            [{3}, {4}, {5}],
            score_batch_fn=lambda u: np.zeros((len(u), n_items), dtype=np.float64),
        )

    # (b) Float, boolean, and timedelta64 indices in recommend_batch_fn must raise ValueError (never truncate/cast)
    for bad_rec in (
        np.array([-0.5, 3.0]),
        np.array([True, False]),
        np.array([3], dtype="timedelta64[D]"),
        np.array([2**63 + 1], dtype=np.uint64),
        [-0.5, 3],
        [True, 3],
    ):
        with pytest.raises(ValueError):
            ev.evaluate(
                [{3}, set(), set()],
                recommend_batch_fn=lambda u, k, b=bad_rec: [b for _ in u],
            )
