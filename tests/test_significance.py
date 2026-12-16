"""Unit tests for src/significance.py and per-user export in src/evaluator.py."""
from __future__ import annotations

import numpy as np
import pytest
import scipy.sparse as sp

from src.evaluator import BatchedFullCatalogEvaluator
from src.significance import (
    average_per_user_across_seeds,
    compare_model_pairs,
    format_significance_markdown,
    holm_bonferroni,
    paired_bootstrap_ci,
    paired_wilcoxon_test,
)


def test_paired_wilcoxon_and_effect_sizes_directional():
    rng = np.random.default_rng(7)
    b = rng.uniform(0.0, 0.2, size=200)
    a = b + 0.05  # strictly better for every user
    res = paired_wilcoxon_test(a, b)
    assert res["n_users"] == 200
    assert res["n_nonzero"] == 200
    assert res["mean_diff"] == pytest.approx(0.05, abs=1e-12)
    assert res["p_value"] < 1e-10
    assert res["rank_biserial_r"] == pytest.approx(1.0, abs=1e-12)
    assert res["rank_biserial_magnitude"] == "large"

    # Reversing order flips sign
    rev = paired_wilcoxon_test(b, a)
    assert rev["rank_biserial_r"] == pytest.approx(-1.0, abs=1e-12)


def test_paired_wilcoxon_identical_arrays_no_crash():
    x = np.array([0.1, 0.2, 0.0, 0.3], dtype=np.float64)
    res = paired_wilcoxon_test(x, x)
    assert res["n_nonzero"] == 0
    assert res["p_value"] == 1.0
    assert res["rank_biserial_r"] == 0.0
    assert res["cohen_dz"] == 0.0


def test_paired_bootstrap_ci_deterministic_and_excludes_zero():
    rng = np.random.default_rng(123)
    b = rng.uniform(0.0, 0.1, size=300)
    a = b + rng.normal(0.03, 0.01, size=300)
    r1 = paired_bootstrap_ci(a, b, n_resamples=500, seed=42)
    r2 = paired_bootstrap_ci(a, b, n_resamples=500, seed=42)
    assert r1 == r2
    assert r1["ci_low"] > 0.0
    assert r1["ci_excludes_zero"] is True


def test_holm_bonferroni_exact_values():
    raw = [0.01, 0.04, 0.03, 0.005]
    # sorted: 0.005 (*4=0.02), 0.01 (*3=0.03), 0.03 (*2=0.06), 0.04 (*1=0.04 -> max 0.06)
    adj = holm_bonferroni(raw)
    assert adj == pytest.approx([0.03, 0.06, 0.06, 0.02], abs=1e-12)
    assert holm_bonferroni([]) == []


def test_compare_model_pairs_and_alignment_guard():
    u_ids = np.arange(50, dtype=np.int64)
    rng = np.random.default_rng(1)
    base = rng.uniform(0.0, 0.3, size=50)
    better = base + 0.04
    per_user = {
        "m_base": {"user_ids": u_ids, "metrics": {"ndcg@10": base, "recall@10": base}},
        "m_better": {"user_ids": u_ids, "metrics": {"ndcg@10": better, "recall@10": better}},
    }
    rep = compare_model_pairs(
        per_user,
        pairs=[("m_better", "m_base")],
        metrics=("ndcg@10", "recall@10"),
        n_bootstrap=300,
        seed=42,
    )
    assert rep["n_comparisons_family"] == 2
    assert all(r["significant_family"] for r in rep["comparisons"])
    md = format_significance_markdown(rep)
    assert "m_better" in md and "Holm p (family)" in md

    # Misaligned user IDs must raise
    bad = {
        "m_base": {"user_ids": u_ids, "metrics": {"ndcg@10": base}},
        "m_bad": {"user_ids": u_ids[::-1], "metrics": {"ndcg@10": better}},
    }
    with pytest.raises(ValueError, match="alignment mismatch"):
        compare_model_pairs(bad, pairs=[("m_bad", "m_base")], metrics=("ndcg@10",))


def test_average_per_user_across_seeds_and_evaluator_return_per_user():
    fit = sp.csr_matrix(
        np.array(
            [
                [1.0, 0.0, 0.0, 2.0, 0.0],
                [0.0, 1.0, 0.0, 0.0, 1.0],
                [0.0, 0.0, 3.0, 0.0, 0.0],
            ],
            dtype=np.float32,
        )
    )
    gt = {0: {1, 2}, 1: {0, 2}, 2: {1}}
    ev = BatchedFullCatalogEvaluator(
        n_fit_users=3,
        n_fit_items=5,
        fit_history=fit,
        canonical_item_ids=np.arange(5, dtype=np.int64),
        item_unique_listeners=np.array([1, 1, 1, 1, 1], dtype=np.int64),
        cutoffs=(2,),
        mode="discovery",
    )

    def score_fn(users):
        out = np.zeros((len(users), 5), dtype=np.float32)
        out[:, 1] = 1.0
        out[:, 2] = 0.8
        return out

    res_default = ev.evaluate(gt, score_batch_fn=score_fn)
    assert "per_user" not in res_default

    res_pu = ev.evaluate(gt, score_batch_fn=score_fn, return_per_user=True)
    assert "per_user" in res_pu
    pu = res_pu["per_user"]
    assert np.array_equal(pu["user_ids"], np.array([0, 1, 2], dtype=np.int64))
    assert float(np.mean(pu["metrics"]["ndcg@2"])) == pytest.approx(
        res_pu["metrics"]["ndcg@2"], abs=1e-12
    )
    avg = average_per_user_across_seeds([pu, pu])
    assert avg["n_seeds_averaged"] == 2
    assert np.allclose(avg["metrics"]["ndcg@2"], pu["metrics"]["ndcg@2"])


def test_significance_edge_case_guards():
    for a_const, b_const in (
        (np.full(10, 0.5), np.full(10, 0.25)),
        ([0.1, 0.1, 0.1], [0.0, 0.0, 0.0]),
    ):
        const_res = paired_wilcoxon_test(a_const, b_const)
        assert const_res["cohen_dz"] is None
        assert const_res["cohen_dz_magnitude"] == "undefined_zero_variance"
    with pytest.raises(ValueError, match="chunk_size"):
        paired_bootstrap_ci([0.1, 0.2], [0.0, 0.1], n_resamples=100, chunk_size=0)
    with pytest.raises(ValueError, match="shape"):
        average_per_user_across_seeds(
            [{"user_ids": np.array([0, 1]), "metrics": {"ndcg@10": np.array(0.5)}}]
        )
