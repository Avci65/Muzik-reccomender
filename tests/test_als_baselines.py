"""Unit and protocol-verification tests for src/models/als.py and src/models/baselines.py."""

from __future__ import annotations

import json
from pathlib import Path

import implicit
import numpy as np
import pytest
import scipy.sparse as sp

from src.evaluator import BatchedFullCatalogEvaluator, write_run_bundle
from src.metrics import aggregate_seed_metrics
from src.models.als import ImplicitALSModel, build_confidence_csr
from src.models.baselines import (
    PersonalFrequencyBaseline,
    PopularityBaseline,
    RandomBaseline,
    SparseItemKNNBaseline,
)

FIVE_SEEDS = [42, 123, 2026, 7, 999]


def _closed_form_hu_als(
    c_dense: np.ndarray,
    p_dense: np.ndarray,
    factors: int,
    regularization: float,
    iterations: int,
    seed: int,
) -> np.ndarray:
    """Independent pure-NumPy closed-form Hu et al. (2008) ALS solver.

    Solves at each half-step:
      x_u = (Y^T Y + Y^T (C_u - I) Y + lambda I)^{-1} Y^T C_u p_u
      y_i = (X^T X + X^T (C_i - I) X + lambda I)^{-1} X^T C_i p_i
    starting from the same factor initialization distribution as implicit.
    """
    n_users, n_items = c_dense.shape
    rng = np.random.default_rng(seed)
    x = (rng.random((n_users, factors), dtype=np.float32) * 0.01).astype(np.float64)
    y = (rng.random((n_items, factors), dtype=np.float32) * 0.01).astype(np.float64)
    reg_eye = float(regularization) * np.eye(factors, dtype=np.float64)

    for _ in range(iterations):
        yty = y.T @ y
        for u in range(n_users):
            cu = c_dense[u]
            a_mat = yty + (y.T * (cu - 1.0)) @ y + reg_eye
            b_vec = (y.T * cu) @ p_dense[u]
            x[u] = np.linalg.solve(a_mat, b_vec)

        xtx = x.T @ x
        for i in range(n_items):
            ci = c_dense[:, i]
            a_mat = xtx + (x.T * (ci - 1.0)) @ x + reg_eye
            b_vec = (x.T * ci) @ p_dense[:, i]
            y[i] = np.linalg.solve(a_mat, b_vec)

    return x @ y.T


def _make_synthetic_dataset() -> tuple[sp.csr_matrix, sp.csr_matrix, np.ndarray, np.ndarray]:
    """Build a deterministic synthetic train/eval dataset (12 users x 16 items)."""
    rng = np.random.default_rng(12345)
    n_users, n_items = 12, 16
    train_mat = np.zeros((n_users, n_items), dtype=np.float32)
    eval_mat = np.zeros((n_users, n_items), dtype=np.float32)

    for u in range(n_users):
        # 4 distinct clusters with overlap so CF and ItemKNN learn structure
        base = (u % 4) * 3
        train_items = [(base + offset) % n_items for offset in range(5)]
        for rank, item in enumerate(train_items):
            train_mat[u, item] = float((rank % 3) + 1 + rng.integers(0, 3))
        # Eval includes 1 repeat item and 2 discovery items
        eval_mat[u, train_items[0]] = 1.0
        eval_mat[u, (base + 5) % n_items] = 1.0
        eval_mat[u, (base + 6) % n_items] = 1.0

    train_csr = sp.csr_matrix(train_mat, dtype=np.float32)
    eval_csr = sp.csr_matrix(eval_mat, dtype=np.float32)
    canon_ids = np.array([f"trk_{i:03d}" for i in range(n_items)], dtype=object)
    unique_listeners = np.asarray((train_csr > 0).sum(axis=0)).ravel().astype(np.float64)
    return train_csr, eval_csr, canon_ids, unique_listeners


def test_build_confidence_csr_exact_values_and_validation() -> None:
    # Duplicate (0, 1) entries (2.0 + 3.0 = 5.0) and explicit zero at (1, 2)
    rows = np.array([0, 0, 0, 1, 1, 2], dtype=np.int32)
    cols = np.array([1, 1, 3, 2, 0, 3], dtype=np.int32)
    vals = np.array([2.0, 3.0, 1.0, 0.0, 4.0, 9.0], dtype=np.float64)
    coo = sp.coo_matrix((vals, (rows, cols)), shape=(3, 4))

    alpha = 10.0

    c_bin = build_confidence_csr(coo, weighting="binary", alpha=alpha)
    assert isinstance(c_bin, sp.csr_matrix)
    assert c_bin.dtype == np.float32
    # Explicit zero at (1, 2) eliminated; duplicate (0, 1) merged -> 4 nonzeros total
    assert c_bin.nnz == 4
    assert c_bin[1, 2] == 0.0
    assert np.allclose(c_bin.data, np.full(4, 1.0 + alpha, dtype=np.float32))

    c_raw = build_confidence_csr(coo, weighting="raw", alpha=alpha)
    assert c_raw.dtype == np.float32
    assert c_raw[0, 1] == pytest.approx(1.0 + alpha * 5.0)
    assert c_raw[0, 3] == pytest.approx(1.0 + alpha * 1.0)
    assert c_raw[1, 0] == pytest.approx(1.0 + alpha * 4.0)
    assert c_raw[2, 3] == pytest.approx(1.0 + alpha * 9.0)

    c_log = build_confidence_csr(coo, weighting="log", alpha=alpha)
    assert c_log.dtype == np.float32
    assert c_log[0, 1] == pytest.approx(1.0 + alpha * np.log1p(5.0), rel=1e-6)
    assert c_log[0, 3] == pytest.approx(1.0 + alpha * np.log1p(1.0), rel=1e-6)
    assert c_log[1, 0] == pytest.approx(1.0 + alpha * np.log1p(4.0), rel=1e-6)
    assert c_log[2, 3] == pytest.approx(1.0 + alpha * np.log1p(9.0), rel=1e-6)

    # Validation errors on negative, NaN, Inf, bad weighting, bad alpha
    neg_csr = sp.csr_matrix([[1.0, -0.5]], dtype=np.float32)
    with pytest.raises(ValueError, match="negative"):
        build_confidence_csr(neg_csr, weighting="log", alpha=10.0)

    nan_csr = sp.csr_matrix([[1.0, np.nan]], dtype=np.float32)
    with pytest.raises(ValueError, match="NaN or Inf"):
        build_confidence_csr(nan_csr, weighting="log", alpha=10.0)

    inf_csr = sp.csr_matrix([[np.inf, 1.0]], dtype=np.float32)
    with pytest.raises(ValueError, match="NaN or Inf"):
        build_confidence_csr(inf_csr, weighting="raw", alpha=10.0)

    with pytest.raises(ValueError, match="weighting"):
        build_confidence_csr(coo, weighting="bm25", alpha=10.0)  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="alpha"):
        build_confidence_csr(coo, weighting="log", alpha=-1.0)


@pytest.mark.parametrize("weighting", ["binary", "raw", "log"])
def test_hu_et_al_closed_form_confidence_equivalence(weighting: str) -> None:
    """Mandatory closed-form Hu et al. (2008) confidence verification on 5x6 synthetic matrix.

    Proves ImplicitALSModel uses c_ui = 1 + alpha * f(r_ui) on observed pairs and c_ui = 1.0
    on unobserved pairs, with NO +1 loss and NO alpha^2 double scaling.
    """
    r_dense = np.array(
        [
            [5.0, 0.0, 1.0, 0.0, 0.0, 2.0],
            [0.0, 3.0, 0.0, 1.0, 0.0, 0.0],
            [2.0, 2.0, 0.0, 0.0, 4.0, 0.0],
            [0.0, 0.0, 1.0, 5.0, 0.0, 1.0],
            [1.0, 0.0, 0.0, 0.0, 2.0, 3.0],
        ],
        dtype=np.float32,
    )
    r_csr = sp.csr_matrix(r_dense)

    alpha = 10.0
    factors = 3
    reg = 0.1
    iterations = 30
    seed = 42

    model = ImplicitALSModel(
        factors=factors,
        regularization=reg,
        alpha=alpha,
        weighting=weighting,  # type: ignore[arg-type]
        iterations=iterations,
        seed=seed,
        num_threads=1,
    )
    assert model.model.alpha == 1.0
    assert model.backend == "cpu"

    model.fit(r_csr)
    assert model.model.alpha == 1.0
    pred_als = model.score_batch(np.arange(r_dense.shape[0]))
    assert pred_als.shape == r_dense.shape
    assert pred_als.dtype == np.float32

    observed = r_dense > 0.0
    p_dense = observed.astype(np.float64)
    if weighting == "binary":
        f_mat = observed.astype(np.float64)
    elif weighting == "raw":
        f_mat = r_dense.astype(np.float64)
    else:
        f_mat = np.log1p(r_dense.astype(np.float64))

    c_exact = np.where(observed, 1.0 + alpha * f_mat, 1.0)
    pred_exact = _closed_form_hu_als(c_exact, p_dense, factors, reg, iterations, seed)

    # Exact Hu et al. predictions match implicit CPU ALS closely
    assert np.allclose(pred_als, pred_exact, atol=0.04, rtol=0.05)
    corr = float(np.corrcoef(pred_als.ravel(), pred_exact.ravel())[0, 1])
    assert corr > 0.999

    # Observed items strictly outrank unobserved items, and per-user top-1 observed & discovery match
    for u in range(r_dense.shape[0]):
        obs_mask = observed[u]
        assert float(np.min(pred_als[u, obs_mask])) > float(np.max(pred_als[u, ~obs_mask]))
        assert int(np.argmax(pred_als[u])) == int(np.argmax(pred_exact[u]))
        unobs_idx = np.flatnonzero(~obs_mask)
        top_unobs_als = int(unobs_idx[np.argmax(pred_als[u, unobs_idx])])
        top_unobs_ex = int(unobs_idx[np.argmax(pred_exact[u, unobs_idx])])
        assert top_unobs_als == top_unobs_ex

    # Contrast against double-alpha scaling (1 + alpha^2 * f(r)) to prove no alpha^2 bug
    c_double_alpha = np.where(observed, 1.0 + (alpha**2) * f_mat, 1.0)
    pred_double = _closed_form_hu_als(c_double_alpha, p_dense, factors, reg, iterations, seed)
    err_exact = float(np.max(np.abs(pred_als - pred_exact)))
    err_double = float(np.max(np.abs(pred_als - pred_double)))
    assert err_exact < err_double * 0.25

    # Contrast against missing +1 bug (c_ui = alpha * f(r_ui) on observed, 1.0 on unobserved)
    c_no_plus_one = np.where(observed, alpha * f_mat, 1.0)
    pred_no_plus_one = _closed_form_hu_als(c_no_plus_one, p_dense, factors, reg, iterations, seed)
    err_no_plus_one = float(np.max(np.abs(pred_als - pred_no_plus_one)))
    assert err_exact < err_no_plus_one

    # Also verify at alpha=1.0 that +1 is preserved for all weightings (1 + 1*1 = 2 vs 1)
    m_a1 = ImplicitALSModel(
        factors=factors,
        regularization=reg,
        alpha=1.0,
        weighting=weighting,  # type: ignore[arg-type]
        iterations=iterations,
        seed=seed,
        num_threads=1,
    ).fit(r_csr)
    pred_a1 = m_a1.score_batch(np.arange(r_dense.shape[0]))
    pred_a1_exact = _closed_form_hu_als(
        np.where(observed, 1.0 + 1.0 * f_mat, 1.0), p_dense, factors, reg, iterations, seed
    )
    pred_a1_no_plus_one = _closed_form_hu_als(
        np.where(observed, 1.0 * f_mat, 1.0), p_dense, factors, reg, iterations, seed
    )
    assert float(np.max(np.abs(pred_a1 - pred_a1_exact))) < float(
        np.max(np.abs(pred_a1 - pred_a1_no_plus_one))
    ) * 0.25


def test_als_seed_reproducibility_metadata_and_5seed_evaluator(tmp_path: Path) -> None:
    train_csr, eval_csr, canon_ids, listeners = _make_synthetic_dataset()

    m1 = ImplicitALSModel(factors=8, regularization=0.1, alpha=10.0, weighting="log", iterations=10, seed=42, num_threads=1).fit(train_csr)
    m2 = ImplicitALSModel(factors=8, regularization=0.1, alpha=10.0, weighting="log", iterations=10, seed=42, num_threads=1).fit(train_csr)

    assert np.array_equal(m1.user_factors, m2.user_factors)
    assert np.array_equal(m1.item_factors, m2.item_factors)
    batch_idx = np.array([0, 3, 7], dtype=np.int64)
    s1 = m1.score_batch(batch_idx)
    s2 = m2.score_batch(batch_idx)
    assert s1.dtype == np.float32
    assert s1.shape == (3, train_csr.shape[1])
    assert np.array_equal(s1, s2)

    meta = m1.get_metadata()
    assert meta["backend"] == "cpu"
    assert meta["implicit_version"] == implicit.__version__
    assert meta["hyperparams"]["model_alpha"] == 1.0
    assert meta["fit_seconds"] is not None and meta["fit_seconds"] >= 0.0
    assert meta["counts"]["fit_users"] == train_csr.shape[0]
    assert meta["counts"]["fit_items"] == train_csr.shape[1]
    json.dumps(meta, allow_nan=False)

    # Evaluate across 5 protocol seeds on both discovery and full_warm
    for mode in ("discovery", "full_warm"):
        evaluator = BatchedFullCatalogEvaluator(
            n_fit_users=train_csr.shape[0],
            n_fit_items=train_csr.shape[1],
            canonical_item_ids=canon_ids,
            fit_history=train_csr,
            item_unique_listeners=listeners,
            cutoffs=(5, 10),
            batch_size=4,
            mode=mode,
        )
        per_seed_metrics: list[dict[str, float]] = []
        for seed in FIVE_SEEDS:
            als = ImplicitALSModel(
                factors=8,
                regularization=0.1,
                alpha=10.0,
                weighting="log",
                iterations=10,
                seed=seed,
                num_threads=1,
            ).fit(train_csr)
            res = evaluator.evaluate(eval_csr, score_batch_fn=als.score_batch)
            per_seed_metrics.append(res["metrics"])

        agg = aggregate_seed_metrics(per_seed_metrics)
        assert agg["n_seeds"] == 5
        assert all(np.isfinite(v) for v in agg["mean"].values())
        assert all(np.isfinite(v) for v in agg["std"].values())

    # Verify manifest + metrics write_run_bundle compatibility
    manifest_payload = {
        "run_id": "test_als_run",
        "dataset": "synthetic",
        "split_pair": "train->val",
        "rq": "rq1",
        "model_name": meta["model_name"],
        "git_commit": meta["git_commit"] or "unknown",
        **meta,
    }
    bundle_dir = write_run_bundle(tmp_path / "run_001", {"seed": 42}, manifest_payload, per_seed_metrics[0])
    assert (bundle_dir / "manifest.json").exists()
    assert (bundle_dir / "metrics.json").exists()


def test_random_popularity_and_personal_frequency_baselines() -> None:
    train_csr, eval_csr, canon_ids, listeners = _make_synthetic_dataset()
    n_users, n_items = train_csr.shape

    # RandomBaseline: exact per-user RNG semantics & batch-order invariance
    rb1 = RandomBaseline(n_items=n_items, seed=42).fit(train_csr)
    rb2 = RandomBaseline(n_items=n_items, seed=42).fit(train_csr)
    rb_other = RandomBaseline(n_items=n_items, seed=99).fit(train_csr)

    scores_a = rb1.score_batch(np.array([5, 0, 11]))
    scores_b = rb2.score_batch(np.array([0, 5]))
    assert scores_a.dtype == np.float32
    assert scores_a.shape == (3, n_items)
    assert np.array_equal(scores_a[0], scores_b[1])
    assert np.array_equal(scores_a[1], scores_b[0])
    expected_u5 = np.random.default_rng([42, 5]).random(n_items, dtype=np.float32)
    assert np.array_equal(scores_a[0], expected_u5)
    assert not np.array_equal(scores_a[0], rb_other.score_batch(np.array([5]))[0])
    json.dumps(rb1.get_metadata(), allow_nan=False)

    # PopularityBaseline: exact global play-count broadcast & 0.0 std over 5 seeds
    pop = PopularityBaseline().fit(train_csr)
    pop_scores = pop.score_batch(np.array([1, 4, 9]))
    assert pop_scores.dtype == np.float32
    assert pop_scores.shape == (3, n_items)
    expected_counts = np.asarray(train_csr.sum(axis=0)).ravel().astype(np.float32)
    for row in pop_scores:
        assert np.array_equal(row, expected_counts)
    json.dumps(pop.get_metadata(), allow_nan=False)

    disc_eval = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_ids,
        fit_history=train_csr,
        item_unique_listeners=listeners,
        cutoffs=(5, 10),
        batch_size=4,
        mode="discovery",
    )
    pop_agg = aggregate_seed_metrics(
        [disc_eval.evaluate(eval_csr, score_batch_fn=pop.score_batch)["metrics"] for _ in FIVE_SEEDS]
    )
    assert all(std_val == 0.0 for std_val in pop_agg["std"].values())

    rand_agg = aggregate_seed_metrics(
        [
            disc_eval.evaluate(
                eval_csr,
                score_batch_fn=RandomBaseline(n_items=n_items, seed=s).fit(train_csr).score_batch,
            )["metrics"]
            for s in FIVE_SEEDS
        ]
    )
    assert rand_agg["std"]["ndcg@10"] > 0.0

    # PersonalFrequencyBaseline: exact fit play counts in full_warm mode
    pf = PersonalFrequencyBaseline().fit(train_csr)
    pf_scores = pf.score_batch(np.array([0, 2, 7]))
    assert pf_scores.dtype == np.float32
    assert pf_scores.shape == (3, n_items)
    assert np.array_equal(pf_scores, train_csr[[0, 2, 7]].toarray().astype(np.float32))
    json.dumps(pf.get_metadata(), allow_nan=False)

    warm_eval = BatchedFullCatalogEvaluator(
        n_fit_users=n_users,
        n_fit_items=n_items,
        canonical_item_ids=canon_ids,
        fit_history=train_csr,
        item_unique_listeners=listeners,
        cutoffs=(5, 10),
        batch_size=4,
        mode="full_warm",
    )
    warm_res = warm_eval.evaluate(eval_csr, score_batch_fn=pf.score_batch)
    assert warm_res["metrics"]["discovery_proportion@5"] < 1.0


def _dense_reference_item_knn_scores(
    r_csr: sp.csr_matrix,
    k: int,
    weighting: str,
    similarity: str,
    k1: float,
    b: float,
) -> tuple[np.ndarray, np.ndarray]:
    """Independent dense reference implementation for ItemKNN verification."""
    r_dense = r_csr.toarray().astype(np.float64)
    if weighting == "binary":
        x_ui = (r_dense > 0.0).astype(np.float64)
    else:
        x_ui = np.log1p(r_dense)

    x_iu = x_ui.T
    n_items, n_users = x_iu.shape
    if similarity == "cosine":
        norms = np.linalg.norm(x_iu, axis=1, keepdims=True)
        w_iu = np.divide(x_iu, np.where(norms > 0, norms, 1.0))
    else:
        df_u = np.sum(x_iu > 0.0, axis=0)
        idf_u = np.log1p((float(n_items) - df_u + 0.5) / (df_u + 0.5))
        row_sums = np.sum(x_iu, axis=1, keepdims=True)
        avg_len = float(np.mean(row_sums))
        length_norm = (1.0 - b) + b * (row_sums / avg_len)
        tf_bm25 = x_iu * (k1 + 1.0) / np.maximum(k1 * length_norm + x_iu, 1e-12)
        w_iu = np.where(x_iu > 0.0, tf_bm25 * idf_u[None, :], 0.0)

    sim_full = w_iu @ w_iu.T
    s_ref = np.zeros((n_items, n_items), dtype=np.float64)
    for target in range(n_items):
        row = sim_full[target].copy()
        row[target] = 0.0
        pos_idx = np.flatnonzero(row > 0.0)
        if pos_idx.size > 0:
            order = np.lexsort((pos_idx, -row[pos_idx]))
            top = pos_idx[order[:k]]
            s_ref[top, target] = row[top]

    scores_ref = x_ui @ s_ref
    return s_ref.astype(np.float32), scores_ref.astype(np.float32)


@pytest.mark.parametrize("weighting", ["binary", "log1p"])
@pytest.mark.parametrize("similarity", ["cosine", "bm25"])
def test_sparse_item_knn_variants_sparsity_and_dense_equivalence(
    weighting: str,
    similarity: str,
) -> None:
    train_csr, eval_csr, canon_ids, listeners = _make_synthetic_dataset()
    k = 3

    knn_small_batch = SparseItemKNNBaseline(
        k=k,
        weighting=weighting,  # type: ignore[arg-type]
        similarity=similarity,  # type: ignore[arg-type]
        k1=1.2,
        b=0.75,
        item_batch_size=3,
    ).fit(train_csr)

    knn_large_batch = SparseItemKNNBaseline(
        k=k,
        weighting=weighting,  # type: ignore[arg-type]
        similarity=similarity,  # type: ignore[arg-type]
        k1=1.2,
        b=0.75,
        item_batch_size=64,
    ).fit(train_csr)

    s_mat = knn_small_batch.similarity_matrix
    assert s_mat.dtype == np.float32
    assert np.all(s_mat.diagonal() == 0.0)

    # Top-k sparsity per target item (columns of S)
    col_nnz = np.diff(s_mat.tocsc().indptr)
    assert np.all(col_nnz <= k)

    # Batch-size invariance
    assert np.allclose(s_mat.toarray(), knn_large_batch.similarity_matrix.toarray(), atol=1e-7)

    # Equivalence against dense reference
    s_ref, scores_ref = _dense_reference_item_knn_scores(
        train_csr,
        k=k,
        weighting=weighting,
        similarity=similarity,
        k1=1.2,
        b=0.75,
    )
    assert np.allclose(s_mat.toarray(), s_ref, atol=1e-5, rtol=1e-5)

    users = np.arange(train_csr.shape[0], dtype=np.int64)
    scores_sparse = knn_small_batch.score_batch(users)
    assert scores_sparse.dtype == np.float32
    assert scores_sparse.shape == train_csr.shape
    assert np.allclose(scores_sparse, scores_ref, atol=1e-4, rtol=1e-4)

    # Evaluator compatibility
    evaluator = BatchedFullCatalogEvaluator(
        n_fit_users=train_csr.shape[0],
        n_fit_items=train_csr.shape[1],
        canonical_item_ids=canon_ids,
        fit_history=train_csr,
        item_unique_listeners=listeners,
        cutoffs=(5, 10),
        batch_size=4,
        mode="discovery",
    )
    res = evaluator.evaluate(eval_csr, score_batch_fn=knn_small_batch.score_batch)
    assert 0.0 <= res["metrics"]["ndcg@10"] <= 1.0
    json.dumps(knn_small_batch.get_metadata(), allow_nan=False)


def test_sparse_item_knn_deterministic_tie_breaking() -> None:
    # Items 1, 2, 3 are identical co-occurrence clones with item 0 -> equal cosine sim 1.0 to item 0
    r_csr = sp.csr_matrix(
        [
            [1.0, 1.0, 1.0, 1.0],
            [1.0, 1.0, 1.0, 1.0],
        ],
        dtype=np.float32,
    )
    knn = SparseItemKNNBaseline(k=2, weighting="binary", similarity="cosine", item_batch_size=2).fit(r_csr)
    s_csc = knn.similarity_matrix.tocsc()
    # Target item 0 has tied neighbors [1, 2, 3] at sim=1.0 -> top-2 must pick [1, 2]
    col0_nbrs = s_csc.indices[s_csc.indptr[0] : s_csc.indptr[1]]
    assert list(col0_nbrs) == [1, 2]
    # Target item 3 has tied neighbors [0, 1, 2] at sim=1.0 -> top-2 must pick [0, 1]
    col3_nbrs = s_csc.indices[s_csc.indptr[3] : s_csc.indptr[4]]
    assert list(col3_nbrs) == [0, 1]


def test_pre_coalesce_negative_coo_rejection_and_float32_overflow() -> None:
    # Cancelling duplicates (+2.0 and -1.0 at (0, 1)) coalesce to +1.0 if not checked first.
    cancelling_coo = sp.coo_matrix(
        (
            np.array([2.0, -1.0, 3.0], dtype=np.float64),
            (np.array([0, 0, 1], dtype=np.int32), np.array([1, 1, 0], dtype=np.int32)),
        ),
        shape=(2, 2),
    )
    with pytest.raises(ValueError, match="negative"):
        build_confidence_csr(cancelling_coo, weighting="log", alpha=10.0)
    with pytest.raises(ValueError, match="negative"):
        ImplicitALSModel(factors=2, iterations=2).fit(cancelling_coo)
    with pytest.raises(ValueError, match="negative"):
        PopularityBaseline().fit(cancelling_coo)
    with pytest.raises(ValueError, match="negative"):
        PersonalFrequencyBaseline().fit(cancelling_coo)
    with pytest.raises(ValueError, match="negative"):
        SparseItemKNNBaseline(k=1).fit(cancelling_coo)

    # Raw count 1e40 is finite in float64 but overflows float32 to Inf
    huge_f64 = sp.csr_matrix([[1e40, 1.0], [1.0, 2.0]], dtype=np.float64)
    with pytest.raises(ValueError, match="NaN or Inf"):
        build_confidence_csr(huge_f64, weighting="raw", alpha=1.0)

    # Raw count 1e38 fits in float32, but 1 + alpha * r_ui overflows float32 to Inf
    overflow_conf = sp.csr_matrix([[1e38, 1.0], [1.0, 2.0]], dtype=np.float32)
    with pytest.raises(ValueError, match="overflowed float32"):
        build_confidence_csr(overflow_conf, weighting="raw", alpha=10.0)

    # Valid scipy.sparse.lil_array and dok_array must validate cleanly without TypeError
    lil_arr = sp.lil_array((2, 3), dtype=np.float64)
    lil_arr[0, 0] = 2.0
    lil_arr[1, 2] = 4.0
    assert build_confidence_csr(lil_arr, weighting="binary", alpha=5.0)[0, 0] == pytest.approx(6.0)
    dok_arr = sp.dok_array((2, 3), dtype=np.float64)
    dok_arr[0, 1] = 3.0
    assert build_confidence_csr(dok_arr, weighting="raw", alpha=2.0)[0, 1] == pytest.approx(7.0)


def test_sparse_item_knn_max_intermediate_bytes_capping() -> None:
    train_csr, _, _, _ = _make_synthetic_dataset()
    n_items = train_csr.shape[1]

    # Budget allows 2 rows per batch (n_items=16 -> 136 bytes/row; 2*136 + 8 = 280 bytes)
    knn_capped = SparseItemKNNBaseline(
        k=3,
        weighting="log1p",
        similarity="cosine",
        item_batch_size=512,
        max_intermediate_bytes=300,
    ).fit(train_csr)
    assert knn_capped.effective_item_batch_size == 2
    assert knn_capped.get_metadata()["hyperparams"]["effective_item_batch_size"] == 2

    # Tiny dense overlap at 80 bytes cap (n_items=3 -> worst_case=32/row -> batch=2) must succeed
    tiny = sp.csr_matrix([[1.0, 1.0, 1.0]])
    knn_tiny = SparseItemKNNBaseline(k=2, item_batch_size=512, max_intermediate_bytes=80).fit(tiny)
    assert knn_tiny.effective_item_batch_size == 2

    knn_uncapped = SparseItemKNNBaseline(
        k=3,
        weighting="log1p",
        similarity="cosine",
        item_batch_size=512,
    ).fit(train_csr)
    assert np.allclose(
        knn_capped.similarity_matrix.toarray(),
        knn_uncapped.similarity_matrix.toarray(),
        atol=1e-7,
    )

    # Budget smaller than a single worst-case row (n_items * 8 + 16) must fail loudly
    with pytest.raises(ValueError, match="max_intermediate_bytes"):
        SparseItemKNNBaseline(
            k=3,
            item_batch_size=512,
            max_intermediate_bytes=n_items * 8 + 8,
        ).fit(train_csr)
