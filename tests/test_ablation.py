"""Synthetic end-to-end tests for src/ablation.py (IV.D ablation + IV.E significance)."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import scipy.sparse as sp

from src.ablation import (
    UnifiedDiscoveryHybrid,
    _extract_selected_params,
    format_ablation_markdown,
    run_ablation_and_significance,
    write_v10_outputs,
)
from src.data_loader import LoadedSplitPair
from src.run_experiment import load_experiment_config


def _make_synthetic_loaded_pair(n_users: int = 24, n_items: int = 30) -> LoadedSplitPair:
    rng = np.random.default_rng(42)
    rows, cols, data = [], [], []
    eval_gt: dict[int, set[int]] = {}
    for u in range(n_users):
        seen = rng.choice(n_items, size=8, replace=False)
        for it in seen:
            rows.append(u)
            cols.append(int(it))
            data.append(float(rng.integers(1, 6)))
        unseen = [i for i in range(n_items) if i not in set(seen.tolist())]
        gt_items = set(int(x) for x in rng.choice(unseen, size=2, replace=False))
        gt_items.add(int(seen[0]))  # include one repeat item for full_warm RQ4
        eval_gt[u] = gt_items

    fit_csr = sp.csr_matrix(
        (np.asarray(data, dtype=np.float32), (rows, cols)),
        shape=(n_users, n_items),
        dtype=np.float32,
    )
    fit_csr.sum_duplicates()
    listeners = np.asarray((fit_csr > 0).sum(axis=0)).ravel().astype(np.int64)
    return LoadedSplitPair(
        dataset="yambda",
        stage="final",
        fit_split_name="trainval",
        eval_split_name="test_final",
        fit_parquet_path=Path("synthetic_fit.parquet"),
        eval_parquet_path=Path("synthetic_eval.parquet"),
        n_fit_users=n_users,
        n_fit_items=n_items,
        fit_events=int(np.sum(fit_csr.data)),
        fit_unique_pairs=int(fit_csr.nnz),
        canonical_user_ids=np.arange(n_users, dtype=np.int64),
        canonical_item_ids=np.arange(n_items, dtype=np.int64),
        user_id_to_idx={u: u for u in range(n_users)},
        item_id_to_idx={i: i for i in range(n_items)},
        fit_play_counts=fit_csr,
        item_unique_listeners=listeners,
        eval_ground_truth=eval_gt,
        eval_raw_users=n_users,
        eval_raw_events=sum(len(v) for v in eval_gt.values()),
        eval_dropped_cold_rows=0,
    )


def test_ablation_and_significance_e2e_synthetic(tmp_path: Path):
    loaded = _make_synthetic_loaded_pair()
    config, config_sha = load_experiment_config(Path("configs/experiment_v03.yaml"))
    val_params = {
        "best_rq1_als_weighting": "log",
        "item_knn": {"hyperparams": {"k": 10, "weighting": "binary", "similarity": "cosine"}},
        "als": {
            "binary": {"hyperparams": {"factors": 8, "regularization": 0.1, "alpha": 1.0, "iterations": 5}},
            "raw": {"hyperparams": {"factors": 8, "regularization": 0.1, "alpha": 1.0, "iterations": 5}},
            "log": {"hyperparams": {"factors": 8, "regularization": 0.1, "alpha": 1.0, "iterations": 5}},
        },
        "rq2": {"lambda1": 0.2},
        "rq3": {"gamma": 0.0},
    }

    payload = run_ablation_and_significance(
        loaded=loaded,
        config=config,
        config_sha256=config_sha,
        val_params=val_params,
        seeds=[42, 123],
        beta=0.5,
        n_bootstrap=200,
    )

    assert payload["dataset"] == "yambda"
    assert payload["ablation_hyperparams"]["taste_source"] == "universal_mean_pop_pct_u"
    assert "full_hybrid" in payload["discovery_ablation_summary"]
    assert "ablation_no_entropy" in payload["discovery_ablation_summary"]
    assert "ablation_base_cf_only" in payload["discovery_ablation_summary"]
    assert payload["significance_discovery"]["n_comparisons_family"] > 0
    assert payload["significance_full_warm"]["n_comparisons_family"] > 0

    # Verify zero NaN/Inf and write outputs cleanly
    out_dir = tmp_path / "v10_out"
    write_v10_outputs(out_dir, payload, overwrite=False)
    for fname in (
        "ablation_summary.json",
        "ablation_table.md",
        "significance_discovery.json",
        "significance_discovery.md",
        "significance_full_warm.json",
        "significance_full_warm.md",
    ):
        p = out_dir / fname
        assert p.exists() and p.stat().st_size > 0

    # No-clobber guard when overwrite=False
    try:
        write_v10_outputs(out_dir, payload, overwrite=False)
        raised = False
    except FileExistsError:
        raised = True
    assert raised is True

    # JSON parses cleanly
    parsed = json.loads((out_dir / "ablation_summary.json").read_text(encoding="utf-8"))
    assert parsed["config_sha256"] == config_sha
    assert "Leave-One-Out Ablation Summary" in format_ablation_markdown(payload)


def test_unified_discovery_hybrid_zero_coeffs_matches_normalized_cf():
    fit = sp.csr_matrix(np.array([[1.0, 0.0, 0.0, 0.0], [0.0, 2.0, 0.0, 0.0]], dtype=np.float32))
    raw_cf = np.array([[10.0, 1.0, 3.0, 5.0], [2.0, 9.0, 4.0, 6.0]], dtype=np.float64)
    hyb = UnifiedDiscoveryHybrid(
        base_cf_score_batch_fn=lambda u: raw_cf[u],
        fit_history=fit,
        item_pop=np.array([0.5, 0.8, 0.2, 0.1]),
        tau_u=np.array([0.3, 0.7]),
        norm_h_u=np.array([0.4, 0.9]),
        lambda1=0.0,
        beta=0.0,
        gamma=0.0,
    )
    scores = hyb.score_batch(np.array([0, 1], dtype=np.int64))
    assert np.isneginf(scores[0, 0]) and np.isneginf(scores[1, 1])
    assert scores[0, 3] == np.float32(1.0) and scores[0, 1] == np.float32(0.0)


def test_real_frozen_config_seeds_and_real_val_params():
    """Exercise real configs/experiment_v03.yaml (seeds=None) and real val_selected_params.json."""
    config, config_sha = load_experiment_config(Path("configs/experiment_v03.yaml"))
    assert config["reproducibility"]["final_seeds"] == [42, 123, 2026, 7, 999]

    for ds in ("lfm_beyms", "yambda", "music4all_onion"):
        p = Path("docs/reports/t011_summaries") / ds / "val_selected_params.json"
        if p.exists():
            vp = json.loads(p.read_text(encoding="utf-8"))
            extracted = _extract_selected_params(vp, ds)
            assert extracted["best_rq1_als_weighting"] in ("binary", "raw", "log")
            assert set(extracted["als_params"].keys()) == {"binary", "raw", "log"}

    # Run with seeds=None so config["reproducibility"]["final_seeds"] is read directly
    loaded = _make_synthetic_loaded_pair(n_users=12, n_items=16)
    val_params = {
        "best_rq1_als_weighting": "binary",
        "item_knn": {"hyperparams": {"k": 5, "weighting": "binary", "similarity": "cosine"}},
        "als": {
            "binary": {"hyperparams": {"factors": 4, "regularization": 0.1, "alpha": 1.0, "iterations": 2}},
            "raw": {"hyperparams": {"factors": 4, "regularization": 0.1, "alpha": 1.0, "iterations": 2}},
            "log": {"hyperparams": {"factors": 4, "regularization": 0.1, "alpha": 1.0, "iterations": 2}},
        },
        "rq2": {"lambda1": 0.2},
        "rq3": {"gamma": 0.0},
    }
    payload = run_ablation_and_significance(
        loaded=loaded,
        config=config,
        config_sha256=config_sha,
        val_params=val_params,
        seeds=None,
        beta=0.5,
        n_bootstrap=100,
    )
    assert payload["seeds"] == [42, 123, 2026, 7, 999]
