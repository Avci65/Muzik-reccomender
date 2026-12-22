"""Synthetic tests for the v1.1 mixed hybrid evaluation."""
from pathlib import Path

import numpy as np
import pytest
import scipy.sparse as sp

from src.ablation import run_ablation_and_significance
from src.mixed_hybrid_eval import (
    VARIANTS,
    MixedHybridRecommender,
    format_markdown,
    run_mixed_hybrid_evaluation,
)
from src.models.repeat_discovery import RepeatDiscoveryRanker
from src.run_experiment import load_experiment_config
from tests.test_ablation import _make_synthetic_loaded_pair

HP = {"factors": 8, "regularization": 0.1, "alpha": 1.0, "iterations": 5}
VAL_PARAMS = {
    "best_rq1_als_weighting": "log",
    "item_knn": {"hyperparams": {"k": 10, "weighting": "binary", "similarity": "cosine"}},
    "als": {w: {"hyperparams": HP} for w in ("binary", "raw", "log")},
    "rq2": {"lambda1": 0.2},
    "rq3": {"gamma": 0.0},
}


def test_round_robin_order_and_repeat_only_from_history():
    fit = sp.csr_matrix(np.array([[1, 1, 0, 0, 0, 0, 0]], dtype=np.float32))
    ids = np.arange(7)
    cf = lambda users: np.array([[9.0, 8, 7, 6, 5, 4, 3]])
    taste = lambda users: np.array([[9.0, 8, 3, 7, 6, 5, 4]])
    content = lambda users: np.array([[9.0, 8, 1, 2, 7, 6, 5]])
    repeat = RepeatDiscoveryRanker(cf, fit, ids, delta=1.0)
    rec = MixedHybridRecommender({"cf": cf, "taste": taste, "content": content}, repeat, fit, ids)
    assert rec.recommend_batch(np.array([0]), 5)[0].tolist() == [2, 3, 4, 0, 5]
    no_repeat = MixedHybridRecommender({"cf": cf, "taste": taste}, None, fit, ids)
    assert not {0, 1} & set(no_repeat.recommend_batch(np.array([0]), 5)[0].tolist())


def test_end_to_end_reproduces_v10_baselines():
    loaded = _make_synthetic_loaded_pair()
    config, sha = load_experiment_config(Path("configs/experiment_v03.yaml"))
    reference = run_ablation_and_significance(
        loaded, config, sha, VAL_PARAMS, seeds=[42, 123], n_bootstrap=100
    )
    payload = run_mixed_hybrid_evaluation(
        loaded, config, sha, VAL_PARAMS, seeds=[42, 123], n_bootstrap=100, reference=reference
    )
    for diffs in payload["difference_from_v10"].values():
        assert max(abs(v) for v in diffs.values()) < 1e-6
    assert payload["merge_order"] == ["cf", "taste", "repeat"]
    disc = {v: payload["summary"][v]["mean"]["discovery_proportion@10"] for v in VARIANTS}
    assert disc["base_cf"] == disc["mixed_no_repeat"] == 1.0
    assert disc["mixed_hybrid"] == pytest.approx(0.7)
    assert disc["repeat_delta_matched"] == pytest.approx(0.7)
    assert "mixed_hybrid" in format_markdown(payload)


def test_rejects_inputs_that_differ_from_v10():
    loaded = _make_synthetic_loaded_pair()
    config, sha = load_experiment_config(Path("configs/experiment_v03.yaml"))
    reference = {"ablation_hyperparams": {"taste_source": "artist_mainstreaminess_tau_u", "has_content": True}}
    with pytest.raises(ValueError, match="differ from the v1.0 run"):
        run_mixed_hybrid_evaluation(loaded, config, sha, VAL_PARAMS, seeds=[42], reference=reference)
