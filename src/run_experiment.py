"""Experiment runner enforcing I2RS v0.3 protocol, tuning isolation, and 5-seed bundles."""

from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import itertools
import json
import os
from pathlib import Path
import time
from typing import Any, Sequence

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import scipy.sparse as sp
import yaml

from src.data_loader import (
    LoadedSplitPair,
    load_artist_map,
    load_lfm_acoustic_features,
    load_music4all_dense_tsv_bz2,
    load_split_pair,
)
from src.evaluator import BatchedFullCatalogEvaluator, write_run_bundle
from src.metrics import aggregate_seed_metrics, compute_item_popularity
from src.models.als import ImplicitALSModel, collect_runtime_metadata, get_peak_rss_mb
from src.models.baselines import (
    PersonalFrequencyBaseline,
    PopularityBaseline,
    RandomBaseline,
    SparseItemKNNBaseline,
)
from src.models.content import (
    ContentHybridModel,
    load_music4all_tfidf_tsv_bz2,
    preprocess_content_features,
)
from src.models.repeat_discovery import RepeatDiscoveryRanker
from src.models.taste import (
    TasteAwareReranker,
    assign_fit_tertiles,
    compute_user_taste_profiles,
)

REQUIRED_MANIFEST_FIELDS: tuple[str, ...] = (
    "run_id",
    "timestamp_utc",
    "git_commit",
    "git_dirty",
    "config_hash_sha256",
    "dataset",
    "split_pair",
    "rq",
    "model_name",
    "backend",
    "hyperparams",
    "search_space",
    "trial_count",
    "seed",
    "python_version",
    "package_versions",
    "hardware",
    "counts",
    "timing_sec",
    "peak_rss_mb",
    "metrics",
)


def load_experiment_config(config_path: str | Path) -> tuple[dict[str, Any], str]:
    """Load YAML config and return (parsed_dict, sha256_hex)."""
    path = Path(config_path)
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")
    raw_bytes = path.read_bytes()
    config_hash = hashlib.sha256(raw_bytes).hexdigest()
    config = yaml.safe_load(raw_bytes.decode("utf-8"))
    if not isinstance(config, dict):
        raise ValueError(f"Invalid YAML root in {path}")
    return config, config_hash


def assert_no_test_tuning(eval_split_name: str, config: dict[str, Any]) -> None:
    """Reject any attempt to run hyperparameter tuning on test or test_final."""
    forbid = bool(config.get("reproducibility", {}).get("forbid_test_tuning", True))
    if not forbid:
        raise ValueError("Protocol requires reproducibility.forbid_test_tuning=true")
    normalized = eval_split_name.strip().lower()
    if normalized in ("test", "test_final") or normalized != "val":
        raise ValueError(
            f"Hyperparameter tuning is strictly forbidden on split {eval_split_name!r}; "
            "only 'val' is permitted (forbid_test_tuning=true)."
        )
    cfg_eval = str(config.get("splits_protocol", {}).get("tuning_eval", "")).strip().lower()
    if cfg_eval in ("test", "test_final"):
        raise ValueError(
            f"Config splits_protocol.tuning_eval={cfg_eval!r} violates forbid_test_tuning."
        )


def _collect_full_package_versions(base_versions: dict[str, str]) -> dict[str, str]:
    versions = dict(base_versions)
    versions["pandas"] = str(pd.__version__)
    versions["pyarrow"] = str(pa.__version__)
    versions["pyyaml"] = str(yaml.__version__)
    try:
        import sklearn

        versions["scikit_learn"] = str(sklearn.__version__)
    except Exception:
        pass
    return versions


def _build_manifest(
    *,
    run_id: str,
    config_hash_sha256: str,
    loaded: LoadedSplitPair,
    rq: str,
    model_name: str,
    backend: str,
    hyperparams: dict[str, Any],
    search_space: dict[str, Any],
    trial_count: int,
    seed: int,
    eval_result: dict[str, Any],
    load_sec: float,
    train_sec: float,
    eval_sec: float,
    missing_content_items: int = 0,
    missing_artist_items: int = 0,
    missing_artist_events: int = 0,
    cli_overrides: dict[str, Any] | None = None,
) -> dict[str, Any]:
    runtime = collect_runtime_metadata()
    pkg_versions = _collect_full_package_versions(runtime["package_versions"])
    git_commit = runtime.get("git_commit") or "unknown"
    git_dirty = bool(runtime.get("git_dirty")) if runtime.get("git_dirty") is not None else False
    peak_rss = get_peak_rss_mb()
    counts = dict(eval_result["counts"])
    counts.update(
        {
            "fit_events": loaded.fit_events,
            "fit_unique_pairs": loaded.fit_unique_pairs,
            "eval_raw_events": loaded.eval_raw_events,
            "eval_dropped_cold_rows": loaded.eval_dropped_cold_rows,
            "missing_content_items": int(missing_content_items),
            "missing_artist_items": int(missing_artist_items),
            "missing_artist_events": int(missing_artist_events),
        }
    )
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "git_commit": git_commit,
        "git_dirty": git_dirty,
        "config_hash_sha256": config_hash_sha256,
        "dataset": loaded.dataset,
        "split_pair": f"{loaded.fit_split_name}->{loaded.eval_split_name}",
        "rq": rq,
        "model_name": model_name,
        "backend": backend,
        "hyperparams": hyperparams,
        "search_space": search_space,
        "trial_count": int(trial_count),
        "seed": int(seed),
        "python_version": runtime["python_version"],
        "package_versions": pkg_versions,
        "hardware": runtime["hardware"],
        "counts": counts,
        "timing_sec": {
            "load_sec": round(float(load_sec), 6),
            "train_sec": round(float(train_sec), 6),
            "eval_sec": round(float(eval_sec), 6),
            "total_sec": round(float(load_sec + train_sec + eval_sec), 6),
        },
        "peak_rss_mb": float(peak_rss if peak_rss is not None else 0.0),
        "metrics": eval_result["metrics"],
    }
    if cli_overrides:
        manifest["cli_overrides"] = cli_overrides
    for req_key in REQUIRED_MANIFEST_FIELDS:
        if req_key not in manifest:
            raise KeyError(f"Missing required manifest field: {req_key}")
    return manifest


def _is_rq_enabled(dataset_cfg: dict[str, Any], rq: str) -> bool:
    val = dataset_cfg.get("rqs", {}).get(rq, False)
    if isinstance(val, bool):
        return val
    return bool(val)


def _prepare_content_features(
    *,
    dataset: str,
    loaded: LoadedSplitPair,
    config: dict[str, Any],
    lfm_acoustic_tsv: str | Path | None = None,
    m4a_content_dir: str | Path | None = None,
) -> tuple[sp.csr_matrix, np.ndarray, int] | tuple[None, None, int]:
    """Load and fit-only preprocess content features; return (None, None, 0) if unavailable."""
    fit_item_mask = np.ones(loaded.n_fit_items, dtype=bool)

    if dataset == "lfm_beyms":
        explicit = lfm_acoustic_tsv is not None
        tsv_path = Path(
            lfm_acoustic_tsv
            if lfm_acoustic_tsv is not None
            else config["datasets"]["lfm_beyms"]["content_source"]["file"]
        )
        if not tsv_path.exists():
            if explicit:
                raise FileNotFoundError(f"Explicit --lfm-acoustic-tsv not found: {tsv_path}")
            return None, None, 0
        dense_cols = tuple(config["datasets"]["lfm_beyms"]["content_source"]["dense_features"])
        feats, valid = load_lfm_acoustic_features(tsv_path, loaded.item_id_to_idx, feature_cols=dense_cols)
        item_features, item_has_content = preprocess_content_features(
            dense_blocks=[(feats, valid)],
            sparse_tfidf_blocks=None,
            fit_item_mask=fit_item_mask,
        )
        missing_count = int(loaded.n_fit_items - np.count_nonzero(item_has_content))
        return item_features, item_has_content, missing_count

    if dataset == "music4all_onion":
        explicit = m4a_content_dir is not None
        cdir = Path(
            m4a_content_dir
            if m4a_content_dir is not None
            else config["datasets"]["music4all_onion"]["content_source"]["dir"]
        )
        c_cfg = config["datasets"]["music4all_onion"]["content_source"]
        dense_files = [cdir / name for name in c_cfg.get("dense_blocks", [])]
        sparse_files = [cdir / name for name in c_cfg.get("sparse_tfidf_blocks", [])]
        missing_files = [p for p in (*dense_files, *sparse_files) if not p.exists()]
        if missing_files:
            if explicit:
                raise FileNotFoundError(f"Missing Music4All content file(s): {missing_files}")
            return None, None, 0

        dense_blocks = [load_music4all_dense_tsv_bz2(p, loaded.item_id_to_idx) for p in dense_files]
        sparse_blocks = [load_music4all_tfidf_tsv_bz2(p, loaded.item_id_to_idx) for p in sparse_files]
        item_features, item_has_content = preprocess_content_features(
            dense_blocks=dense_blocks or None,
            sparse_tfidf_blocks=sparse_blocks or None,
            fit_item_mask=fit_item_mask,
        )
        missing_count = int(loaded.n_fit_items - np.count_nonzero(item_has_content))
        return item_features, item_has_content, missing_count

    return None, None, 0


def _prepare_artist_subgroups(
    *,
    dataset: str,
    loaded: LoadedSplitPair,
    config: dict[str, Any],
    artist_file: str | Path | None = None,
) -> tuple[np.ndarray, np.ndarray, dict[str, np.ndarray], int, int] | None:
    """Load fit-only artist map and compute tau_u, h_u, and active-fit tertiles."""
    explicit = artist_file is not None
    default_file = config["datasets"][dataset].get("artist_source", {}).get("file")
    chosen = artist_file if artist_file is not None else default_file
    if chosen is None:
        return None
    path = Path(chosen)
    if not path.exists():
        if explicit:
            raise FileNotFoundError(f"Explicit --artist-file not found: {path}")
        return None

    item_artist_ids, missing_items, missing_events = load_artist_map(path, loaded)
    tau_u, h_u = compute_user_taste_profiles(loaded.fit_play_counts, item_group_ids=item_artist_ids)
    active_fit_mask = np.diff(loaded.fit_play_counts.indptr) > 0
    tau_labels, _ = assign_fit_tertiles(tau_u, active_mask=active_fit_mask)
    h_labels, _ = assign_fit_tertiles(h_u, active_mask=active_fit_mask)
    subgroups = {"h_u": h_labels, "tau_u": tau_labels}
    return tau_u, h_u, subgroups, missing_items, missing_events


def _make_evaluator(loaded: LoadedSplitPair, config: dict[str, Any], mode: str) -> BatchedFullCatalogEvaluator:
    eval_cfg = config["evaluation"]
    comp_cfg = config["compute"]
    return BatchedFullCatalogEvaluator(
        n_fit_users=loaded.n_fit_users,
        n_fit_items=loaded.n_fit_items,
        canonical_item_ids=loaded.canonical_item_ids,
        fit_history=loaded.fit_play_counts,
        item_unique_listeners=loaded.item_unique_listeners,
        cutoffs=tuple(int(k) for k in eval_cfg["cutoffs"]),
        batch_size=int(comp_cfg["eval_batch_size_default"]),
        mode=mode,
        max_score_buffer_bytes=int(comp_cfg["max_score_buffer_bytes"]),
        score_dtype=np.float32,
    )


def _als_grid(config: dict[str, Any], max_trials: int) -> list[dict[str, Any]]:
    g = config["models"]["rq1_implicit_als"]["grid"]
    trials = [
        {"factors": int(f), "regularization": float(r), "alpha": float(a)}
        for f, r, a in itertools.product(g["factors"], g["regularization"], g["alpha"])
    ]
    return trials[:max_trials]


def _knn_grid(config: dict[str, Any], max_trials: int) -> list[dict[str, Any]]:
    g = config["models"]["baselines"]["item_knn"]["grid"]
    trials = [
        {"k": int(k), "weighting": str(w), "similarity": str(s)}
        for k, w, s in itertools.product(g["k"], g["weighting"], g["similarity"])
    ]
    return trials[:max_trials]


def _write_guarded_bundle(
    run_dir: Path,
    config_snapshot: dict[str, Any],
    manifest: dict[str, Any],
    eval_result: dict[str, Any],
    overwrite: bool,
) -> Path:
    if run_dir.exists() and not overwrite:
        raise FileExistsError(
            f"Refusing to overwrite existing run directory {run_dir}; pass --overwrite to replace."
        )
    return write_run_bundle(run_dir, config_snapshot, manifest, eval_result)


def run_val_tuning(
    *,
    config: dict[str, Any],
    config_hash: str,
    dataset: str,
    splits_dir: str | Path,
    output_dir: str | Path,
    rqs: Sequence[str],
    max_trials: int | None = None,
    tuning_eval_split: str = "val",
    overwrite: bool = False,
    lfm_acoustic_tsv: str | Path | None = None,
    m4a_content_dir: str | Path | None = None,
    artist_file: str | Path | None = None,
) -> dict[str, Any]:
    """Run train -> val hyperparameter selection under equal budget and save selection JSON."""
    assert_no_test_tuning(tuning_eval_split, config)

    out_root = Path(output_dir)
    out_root.mkdir(parents=True, exist_ok=True)
    runs_root = out_root / "runs"

    t_load0 = time.perf_counter()
    loaded = load_split_pair(splits_dir, dataset, stage="val")
    load_sec = time.perf_counter() - t_load0

    budget_default = int(config["models"]["equal_tuning_budget"]["max_trials_per_parametric_family"])
    effective_max_trials = int(max_trials if max_trials is not None else budget_default)
    if effective_max_trials <= 0:
        raise ValueError(f"max_trials must be positive, got {effective_max_trials}")

    seed = int(config["reproducibility"]["tuning_seed"])
    sel_metric = str(config["splits_protocol"]["selection_metric"])
    ds_cfg = config["datasets"][dataset]
    iterations = int(config["models"]["rq1_implicit_als"]["iterations"])
    cli_overrides: dict[str, Any] = {}
    if max_trials is not None and max_trials != budget_default:
        cli_overrides["max_trials"] = effective_max_trials
    if overwrite:
        cli_overrides["overwrite"] = True

    config_snapshot = dict(config)
    if cli_overrides:
        config_snapshot["cli_overrides"] = cli_overrides

    eval_disc = _make_evaluator(loaded, config, mode="discovery")
    eval_warm = _make_evaluator(loaded, config, mode="full_warm")

    selected: dict[str, Any] = {
        "dataset": dataset,
        "split_pair": "train->val",
        "config_hash_sha256": config_hash,
        "selection_metric": sel_metric,
        "tuning_seed": seed,
        "max_trials": effective_max_trials,
        "cli_overrides": cli_overrides,
        "skipped_rqs": {},
    }

    best_als_model: ImplicitALSModel | None = None
    best_als_weighting: str | None = None
    best_als_score = -1.0

    def _fit_and_eval_als(weighting: str, hp: dict[str, Any]) -> tuple[ImplicitALSModel, dict[str, Any], float, float]:
        t_tr = time.perf_counter()
        model = ImplicitALSModel(
            factors=hp["factors"],
            regularization=hp["regularization"],
            alpha=hp["alpha"],
            weighting=weighting,  # type: ignore[arg-type]
            iterations=iterations,
            seed=seed,
        ).fit(loaded.fit_play_counts)
        tr_sec = time.perf_counter() - t_tr
        t_ev = time.perf_counter()
        res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=model.score_batch)
        ev_sec = time.perf_counter() - t_ev
        return model, res, tr_sec, ev_sec

    def _tune_als_variants() -> tuple[ImplicitALSModel, str]:
        nonlocal best_als_model, best_als_weighting, best_als_score
        als_space = dict(config["models"]["rq1_implicit_als"]["grid"])
        als_trials = _als_grid(config, effective_max_trials)
        selected["als"] = {}
        for weighting in ("binary", "raw", "log"):
            best_w_hp: dict[str, Any] | None = None
            best_w_model: ImplicitALSModel | None = None
            best_w_res: dict[str, Any] | None = None
            best_w_score = -1.0
            best_w_times = (0.0, 0.0)
            for hp in als_trials:
                model, res, tr_sec, ev_sec = _fit_and_eval_als(weighting, hp)
                sc = float(res["metrics"][sel_metric])
                if best_w_hp is None or sc > best_w_score:
                    best_w_score = sc
                    best_w_hp = hp
                    best_w_model = model
                    best_w_res = res
                    best_w_times = (tr_sec, ev_sec)
            assert best_w_hp is not None and best_w_model is not None and best_w_res is not None
            selected["als"][weighting] = {
                "hyperparams": {**best_w_hp, "weighting": weighting, "iterations": iterations},
                "val_ndcg@10": best_w_score,
                "trial_count": len(als_trials),
            }
            run_id = f"{dataset}_val_rq1_als_{weighting}_seed{seed}"
            manifest = _build_manifest(
                run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq1",
                model_name=f"als_{weighting}", backend="cpu",
                hyperparams=selected["als"][weighting]["hyperparams"], search_space=als_space,
                trial_count=len(als_trials), seed=seed, eval_result=best_w_res, load_sec=load_sec,
                train_sec=best_w_times[0], eval_sec=best_w_times[1], cli_overrides=cli_overrides,
            )
            _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, best_w_res, overwrite)

            if best_als_model is None or best_w_score > best_als_score:
                best_als_score = best_w_score
                best_als_model = best_w_model
                best_als_weighting = weighting

        assert best_als_model is not None and best_als_weighting is not None
        selected["best_rq1_als_weighting"] = best_als_weighting
        selected["best_rq1_als_hyperparams"] = selected["als"][best_als_weighting]["hyperparams"]
        return best_als_model, best_als_weighting

    if "rq1" in rqs and _is_rq_enabled(ds_cfg, "rq1"):
        # Baselines (0 tuning trials)
        for b_name, b_cls in (("random", RandomBaseline), ("popularity", PopularityBaseline)):
            t_tr = time.perf_counter()
            if b_name == "random":
                b_model = b_cls(loaded.n_fit_items, seed=seed).fit(loaded.fit_play_counts)
            else:
                b_model = b_cls().fit(loaded.fit_play_counts)
            tr_sec = time.perf_counter() - t_tr
            t_ev = time.perf_counter()
            res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=b_model.score_batch)
            ev_sec = time.perf_counter() - t_ev
            run_id = f"{dataset}_val_rq1_{b_name}_seed{seed}"
            manifest = _build_manifest(
                run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq1",
                model_name=b_name, backend="cpu", hyperparams={}, search_space={}, trial_count=0,
                seed=seed, eval_result=res, load_sec=load_sec, train_sec=tr_sec, eval_sec=ev_sec,
                cli_overrides=cli_overrides,
            )
            _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, res, overwrite)

        # ItemKNN tuning
        knn_space = dict(config["models"]["baselines"]["item_knn"]["grid"])
        knn_trials = _knn_grid(config, effective_max_trials)
        best_knn_hp: dict[str, Any] | None = None
        best_knn_res: dict[str, Any] | None = None
        best_knn_score = -1.0
        best_knn_times = (0.0, 0.0)
        for hp in knn_trials:
            t_tr = time.perf_counter()
            knn = SparseItemKNNBaseline(
                k=hp["k"], weighting=hp["weighting"], similarity=hp["similarity"]
            ).fit(loaded.fit_play_counts)
            tr_sec = time.perf_counter() - t_tr
            t_ev = time.perf_counter()
            res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=knn.score_batch)
            ev_sec = time.perf_counter() - t_ev
            sc = float(res["metrics"][sel_metric])
            if best_knn_hp is None or sc > best_knn_score:
                best_knn_score = sc
                best_knn_hp = hp
                best_knn_res = res
                best_knn_times = (tr_sec, ev_sec)
        assert best_knn_hp is not None and best_knn_res is not None
        selected["item_knn"] = {"hyperparams": best_knn_hp, "val_ndcg@10": best_knn_score, "trial_count": len(knn_trials)}
        run_id = f"{dataset}_val_rq1_item_knn_seed{seed}"
        manifest = _build_manifest(
            run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq1",
            model_name="item_knn", backend="cpu", hyperparams=best_knn_hp, search_space=knn_space,
            trial_count=len(knn_trials), seed=seed, eval_result=best_knn_res, load_sec=load_sec,
            train_sec=best_knn_times[0], eval_sec=best_knn_times[1], cli_overrides=cli_overrides,
        )
        _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, best_knn_res, overwrite)

        _tune_als_variants()

    # If RQ2/RQ3/RQ4 are requested without RQ1, run RQ1 ALS selection on val so base CF is tuned cleanly.
    if best_als_model is None and any(r in rqs and _is_rq_enabled(ds_cfg, r) for r in ("rq2", "rq3", "rq4")):
        _tune_als_variants()

    # RQ2 tuning
    if "rq2" in rqs:
        if not _is_rq_enabled(ds_cfg, "rq2"):
            selected["skipped_rqs"]["rq2"] = "disabled_in_dataset_rqs_scope"
        else:
            artist_info = _prepare_artist_subgroups(
                dataset=dataset, loaded=loaded, config=config, artist_file=artist_file
            )
            if artist_info is None:
                selected["skipped_rqs"]["rq2"] = "SKIPPED_MISSING_ARTIST_METADATA"
            else:
                assert best_als_model is not None
                tau_u, _, subgroups, miss_art_items, miss_art_events = artist_info
                item_pop = compute_item_popularity(loaded.item_unique_listeners)
                lam_grid = [float(x) for x in config["models"]["rq2_taste_aware"]["grid"]["lambda1"]]
                best_lam = lam_grid[0]
                best_rq2_res: dict[str, Any] | None = None
                best_rq2_score = -1.0
                best_rq2_ev = 0.0
                for lam in lam_grid:
                    reranker = TasteAwareReranker(
                        base_cf_score_batch_fn=best_als_model.score_batch,
                        fit_history=loaded.fit_play_counts,
                        tau_u=tau_u,
                        item_pop=item_pop,
                        lambda1=lam,
                    )
                    t_ev = time.perf_counter()
                    res = eval_disc.evaluate(
                        loaded.eval_ground_truth,
                        score_batch_fn=reranker.score_batch,
                        subgroups=subgroups,
                    )
                    ev_sec = time.perf_counter() - t_ev
                    sc = float(res["metrics"][sel_metric])
                    if best_rq2_res is None or sc > best_rq2_score:
                        best_rq2_score = sc
                        best_lam = lam
                        best_rq2_res = res
                        best_rq2_ev = ev_sec
                assert best_rq2_res is not None
                selected["rq2"] = {"lambda1": best_lam, "val_ndcg@10": best_rq2_score, "trial_count": len(lam_grid)}
                run_id = f"{dataset}_val_rq2_taste_aware_seed{seed}"
                assert best_als_weighting is not None
                manifest = _build_manifest(
                    run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq2",
                    model_name="taste_aware", backend="cpu",
                    hyperparams={
                        "lambda1": best_lam,
                        "base_als_weighting": best_als_weighting,
                        "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                    },
                    search_space={"lambda1": lam_grid}, trial_count=len(lam_grid), seed=seed,
                    eval_result=best_rq2_res, load_sec=load_sec, train_sec=0.0, eval_sec=best_rq2_ev,
                    missing_artist_items=miss_art_items, missing_artist_events=miss_art_events,
                    cli_overrides=cli_overrides,
                )
                _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, best_rq2_res, overwrite)

    # RQ3 tuning
    if "rq3" in rqs:
        if not _is_rq_enabled(ds_cfg, "rq3"):
            selected["skipped_rqs"]["rq3"] = "disabled_in_dataset_rqs_scope"
        else:
            item_features, item_has_content, miss_content = _prepare_content_features(
                dataset=dataset,
                loaded=loaded,
                config=config,
                lfm_acoustic_tsv=lfm_acoustic_tsv,
                m4a_content_dir=m4a_content_dir,
            )
            if item_features is None or item_has_content is None:
                selected["skipped_rqs"]["rq3"] = "SKIPPED_MISSING_CONTENT_FILES"
            else:
                assert best_als_model is not None
                gamma_grid = [float(g) for g in config["models"]["rq3_content_cf"]["grid"]["gamma"]]
                best_gamma = gamma_grid[0]
                best_rq3_res: dict[str, Any] | None = None
                best_rq3_score = -1.0
                best_rq3_times = (0.0, 0.0)
                for gamma in gamma_grid:
                    t_tr = time.perf_counter()
                    c_model = ContentHybridModel(
                        base_cf_score_batch_fn=best_als_model.score_batch,
                        fit_history=loaded.fit_play_counts,
                        item_features=item_features,
                        item_has_content=item_has_content,
                        gamma=gamma,
                    )
                    tr_sec = time.perf_counter() - t_tr
                    valid_fn = c_model.valid_content_batch if gamma == 1.0 else None
                    t_ev = time.perf_counter()
                    res = eval_disc.evaluate(
                        loaded.eval_ground_truth,
                        score_batch_fn=c_model.score_batch,
                        valid_content_batch_fn=valid_fn,
                    )
                    ev_sec = time.perf_counter() - t_ev
                    sc = float(res["metrics"][sel_metric])
                    if best_rq3_res is None or sc > best_rq3_score:
                        best_rq3_score = sc
                        best_gamma = gamma
                        best_rq3_res = res
                        best_rq3_times = (tr_sec, ev_sec)
                assert best_rq3_res is not None
                selected["rq3"] = {"gamma": best_gamma, "val_ndcg@10": best_rq3_score, "trial_count": len(gamma_grid)}
                run_id = f"{dataset}_val_rq3_content_hybrid_seed{seed}"
                assert best_als_weighting is not None
                manifest = _build_manifest(
                    run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq3",
                    model_name="content_hybrid", backend="cpu",
                    hyperparams={
                        "gamma": best_gamma,
                        "base_als_weighting": best_als_weighting,
                        "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                    },
                    search_space={"gamma": gamma_grid}, trial_count=len(gamma_grid), seed=seed,
                    eval_result=best_rq3_res, load_sec=load_sec, train_sec=best_rq3_times[0],
                    eval_sec=best_rq3_times[1], missing_content_items=miss_content, cli_overrides=cli_overrides,
                )
                _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, best_rq3_res, overwrite)

    # RQ4 tuning (full_warm, tie-break lowest delta)
    if "rq4" in rqs:
        if not _is_rq_enabled(ds_cfg, "rq4"):
            selected["skipped_rqs"]["rq4"] = "disabled_in_dataset_rqs_scope"
        else:
            assert best_als_model is not None
            delta_grid = sorted(float(d) for d in config["models"]["rq4_repeat_vs_discovery"]["grid"]["delta"])
            best_delta = delta_grid[0]
            best_rq4_res: dict[str, Any] | None = None
            best_rq4_score = -1.0
            best_rq4_ev = 0.0
            val_pareto: list[dict[str, Any]] = []
            for delta in delta_grid:
                ranker = RepeatDiscoveryRanker(
                    base_cf_score_batch_fn=best_als_model.score_batch,
                    fit_history=loaded.fit_play_counts,
                    canonical_item_ids=loaded.canonical_item_ids,
                    delta=delta,
                    merge_order="score_cf",
                )
                t_ev = time.perf_counter()
                res = eval_warm.evaluate(loaded.eval_ground_truth, recommend_batch_fn=ranker.recommend_batch)
                ev_sec = time.perf_counter() - t_ev
                sc = float(res["metrics"][sel_metric])
                val_pareto.append({"delta": delta, "metrics": res["metrics"]})
                # delta_grid is sorted ascending -> strict '>' breaks exact ties in favor of lowest delta.
                if best_rq4_res is None or sc > best_rq4_score:
                    best_rq4_score = sc
                    best_delta = delta
                    best_rq4_res = res
                    best_rq4_ev = ev_sec

            assert best_rq4_res is not None
            selected["rq4"] = {
                "delta_star": best_delta,
                "val_ndcg@10": best_rq4_score,
                "trial_count": len(delta_grid),
                "val_pareto": val_pareto,
            }
            run_id = f"{dataset}_val_rq4_repeat_discovery_seed{seed}"
            assert best_als_weighting is not None
            manifest = _build_manifest(
                run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq="rq4",
                model_name="repeat_discovery", backend="cpu",
                hyperparams={
                    "delta": best_delta,
                    "base_als_weighting": best_als_weighting,
                    "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                },
                search_space={"delta": delta_grid}, trial_count=len(delta_grid), seed=seed,
                eval_result=best_rq4_res, load_sec=load_sec, train_sec=0.0, eval_sec=best_rq4_ev,
                cli_overrides=cli_overrides,
            )
            _write_guarded_bundle(runs_root / run_id, config_snapshot, manifest, best_rq4_res, overwrite)

    sel_path = out_root / "val_selected_params.json"
    with sel_path.open("w", encoding="utf-8") as fh:
        json.dump(selected, fh, indent=2, ensure_ascii=False, allow_nan=False)
    return selected


def run_final_5seed(
    *,
    config: dict[str, Any],
    config_hash: str,
    dataset: str,
    splits_dir: str | Path,
    output_dir: str | Path,
    rqs: Sequence[str],
    seeds: Sequence[int] | None = None,
    overwrite: bool = False,
    lfm_acoustic_tsv: str | Path | None = None,
    m4a_content_dir: str | Path | None = None,
    artist_file: str | Path | None = None,
) -> dict[str, Any]:
    """Run single-shot final evaluation on trainval -> test_final across >=5 seeds."""
    out_root = Path(output_dir)
    sel_path = out_root / "val_selected_params.json"
    if not sel_path.exists():
        raise FileNotFoundError(
            f"Missing validation selection file {sel_path}; run val_tune first (forbid_test_tuning=true)."
        )
    selected = json.loads(sel_path.read_text(encoding="utf-8"))

    if selected.get("dataset") != dataset:
        raise ValueError(
            f"val_selected_params.json dataset mismatch: expected {dataset!r}, got {selected.get('dataset')!r}"
        )
    if selected.get("split_pair") != "train->val":
        raise ValueError(
            f"val_selected_params.json split_pair mismatch: expected 'train->val', got {selected.get('split_pair')!r}"
        )
    if selected.get("config_hash_sha256") != config_hash:
        raise ValueError(
            f"val_selected_params.json config_hash_sha256 mismatch: expected {config_hash!r}, "
            f"got {selected.get('config_hash_sha256')!r}"
        )

    default_seeds = [int(s) for s in config["reproducibility"]["final_seeds"]]
    eval_seeds = [int(s) for s in seeds] if seeds is not None else default_seeds
    cli_overrides: dict[str, Any] = dict(selected.get("cli_overrides") or {})
    if seeds is not None and eval_seeds != default_seeds:
        cli_overrides["final_seeds"] = eval_seeds
    if selected.get("max_trials") != config["models"]["equal_tuning_budget"]["max_trials_per_parametric_family"]:
        cli_overrides["max_trials"] = selected.get("max_trials")
    if overwrite:
        cli_overrides["overwrite"] = True

    config_snapshot = dict(config)
    if cli_overrides:
        config_snapshot["cli_overrides"] = cli_overrides

    ds_cfg = config["datasets"][dataset]
    needs_base_als = any(r in rqs and _is_rq_enabled(ds_cfg, r) for r in ("rq2", "rq3", "rq4"))
    if needs_base_als and (
        "best_rq1_als_weighting" not in selected or "best_rq1_als_hyperparams" not in selected
    ):
        raise ValueError(
            "val_selected_params.json is missing required 'best_rq1_als_weighting'/'best_rq1_als_hyperparams' "
            "for RQ2/RQ3/RQ4 evaluation."
        )

    t_load0 = time.perf_counter()
    loaded = load_split_pair(splits_dir, dataset, stage="final")
    load_sec = time.perf_counter() - t_load0

    eval_disc = _make_evaluator(loaded, config, mode="discovery")
    eval_warm = _make_evaluator(loaded, config, mode="full_warm")
    runs_root = out_root / "runs"

    # Recompute fit-only RQ2/RQ3 artifacts strictly from trainval!
    artist_info = None
    if "rq2" in rqs and _is_rq_enabled(ds_cfg, "rq2") and "rq2" in selected:
        artist_info = _prepare_artist_subgroups(
            dataset=dataset, loaded=loaded, config=config, artist_file=artist_file
        )
    item_pop = compute_item_popularity(loaded.item_unique_listeners)

    content_tuple = (None, None, 0)
    if "rq3" in rqs and _is_rq_enabled(ds_cfg, "rq3") and "rq3" in selected:
        content_tuple = _prepare_content_features(
            dataset=dataset,
            loaded=loaded,
            config=config,
            lfm_acoustic_tsv=lfm_acoustic_tsv,
            m4a_content_dir=m4a_content_dir,
        )

    grouped_seed_metrics: dict[tuple[str, str], list[dict[str, float]]] = {}
    grouped_run_ids: dict[tuple[str, str], list[str]] = {}
    grouped_n_users: dict[tuple[str, str], int] = {}
    grouped_hyperparams: dict[tuple[str, str], dict[str, Any]] = {}
    grouped_subgroup_seeds: dict[tuple[str, str], list[dict[str, Any]]] = {}

    def _record(
        rq: str,
        model_label: str,
        seed: int,
        res: dict[str, Any],
        hyperparams: dict[str, Any],
        search_space: dict[str, Any],
        trial_count: int,
        train_sec: float,
        eval_sec: float,
        missing_content_items: int = 0,
        missing_artist_items: int = 0,
        missing_artist_events: int = 0,
        deterministic_cached_from_seed: int | None = None,
    ) -> None:
        run_id = f"{dataset}_final_{rq}_{model_label}_seed{seed}"
        run_dir = runs_root / run_id
        manifest = _build_manifest(
            run_id=run_id, config_hash_sha256=config_hash, loaded=loaded, rq=rq,
            model_name=model_label, backend="cpu", hyperparams=hyperparams,
            search_space=search_space, trial_count=trial_count, seed=seed, eval_result=res,
            load_sec=load_sec, train_sec=train_sec, eval_sec=eval_sec,
            missing_content_items=missing_content_items,
            missing_artist_items=missing_artist_items,
            missing_artist_events=missing_artist_events,
            cli_overrides=cli_overrides,
        )
        if deterministic_cached_from_seed is not None:
            manifest["deterministic_seed_reuse"] = True
            manifest["cached_from_seed"] = int(deterministic_cached_from_seed)
        _write_guarded_bundle(run_dir, config_snapshot, manifest, res, overwrite)
        key = (rq, model_label)
        grouped_seed_metrics.setdefault(key, []).append(res["metrics"])
        grouped_run_ids.setdefault(key, []).append(run_id)
        grouped_n_users[key] = int(res["n_users"])
        grouped_hyperparams[key] = hyperparams
        if res.get("subgroups"):
            grouped_subgroup_seeds.setdefault(key, []).append(res["subgroups"])

    best_als_w = selected.get("best_rq1_als_weighting")
    als_space = dict(config["models"]["rq1_implicit_als"]["grid"])
    knn_space = dict(config["models"]["baselines"]["item_knn"]["grid"])

    # Strictly deterministic baselines (seed-invariant fit & scoring) are computed
    # once on the first seed and reused identically across remaining seeds while
    # preserving all per-seed manifests and 5-seed summary aggregation.
    det_cache: dict[tuple[str, str], tuple[int, dict[str, Any]]] = {}
    fitted_pop_model: PopularityBaseline | None = None

    for seed in eval_seeds:
        seed_als_models: dict[str, ImplicitALSModel] = {}

        if "rq1" in rqs and _is_rq_enabled(ds_cfg, "rq1"):
            # Random
            t_tr = time.perf_counter()
            rnd = RandomBaseline(loaded.n_fit_items, seed=seed).fit(loaded.fit_play_counts)
            tr_sec = time.perf_counter() - t_tr
            t_ev = time.perf_counter()
            res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=rnd.score_batch)
            ev_sec = time.perf_counter() - t_ev
            _record("rq1", "random", seed, res, {}, {}, 0, tr_sec, ev_sec)

            # Popularity (deterministic -> fit/eval once, reuse identically across seeds)
            pop_rq1_key = ("rq1", "popularity")
            if pop_rq1_key in det_cache:
                src_seed, cached_res = det_cache[pop_rq1_key]
                _record(
                    "rq1", "popularity", seed, cached_res, {}, {}, 0, 0.0, 0.0,
                    deterministic_cached_from_seed=src_seed,
                )
            else:
                t_tr = time.perf_counter()
                if fitted_pop_model is None:
                    fitted_pop_model = PopularityBaseline().fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=fitted_pop_model.score_batch)
                ev_sec = time.perf_counter() - t_ev
                det_cache[pop_rq1_key] = (seed, res)
                _record("rq1", "popularity", seed, res, {}, {}, 0, tr_sec, ev_sec)

            # ItemKNN (deterministic -> fit/eval once, reuse identically across seeds)
            knn_info = selected["item_knn"]
            knn_hp = knn_info["hyperparams"]
            knn_key = ("rq1", "item_knn")
            if knn_key in det_cache:
                src_seed, cached_res = det_cache[knn_key]
                _record(
                    "rq1", "item_knn", seed, cached_res, knn_hp, knn_space, int(knn_info["trial_count"]),
                    0.0, 0.0, deterministic_cached_from_seed=src_seed,
                )
            else:
                t_tr = time.perf_counter()
                knn = SparseItemKNNBaseline(
                    k=knn_hp["k"], weighting=knn_hp["weighting"], similarity=knn_hp["similarity"]
                ).fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=knn.score_batch)
                ev_sec = time.perf_counter() - t_ev
                det_cache[knn_key] = (seed, res)
                _record("rq1", "item_knn", seed, res, knn_hp, knn_space, int(knn_info["trial_count"]), tr_sec, ev_sec)

            # ALS binary/raw/log
            for weighting in ("binary", "raw", "log"):
                als_info = selected["als"][weighting]
                hp = als_info["hyperparams"]
                t_tr = time.perf_counter()
                als_m = ImplicitALSModel(
                    factors=hp["factors"],
                    regularization=hp["regularization"],
                    alpha=hp["alpha"],
                    weighting=weighting,  # type: ignore[arg-type]
                    iterations=hp["iterations"],
                    seed=seed,
                ).fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res = eval_disc.evaluate(loaded.eval_ground_truth, score_batch_fn=als_m.score_batch)
                ev_sec = time.perf_counter() - t_ev
                _record("rq1", f"als_{weighting}", seed, res, hp, als_space, int(als_info["trial_count"]), tr_sec, ev_sec)
                seed_als_models[weighting] = als_m

        if needs_base_als and best_als_w not in seed_als_models:
            assert best_als_w is not None
            hp = selected["best_rq1_als_hyperparams"]
            seed_als_models[best_als_w] = ImplicitALSModel(
                factors=hp["factors"],
                regularization=hp["regularization"],
                alpha=hp["alpha"],
                weighting=best_als_w,
                iterations=hp["iterations"],
                seed=seed,
            ).fit(loaded.fit_play_counts)

        base_als = seed_als_models.get(best_als_w) if best_als_w is not None else None

        # RQ2 final (includes popularity baseline per scope: ["rq1", "rq2", "rq4"])
        if "rq2" in rqs and artist_info is not None and "rq2" in selected:
            assert base_als is not None
            tau_u, _, subgroups, miss_art_items, miss_art_events = artist_info

            pop_rq2_key = ("rq2", "popularity")
            if pop_rq2_key in det_cache:
                src_seed, cached_res = det_cache[pop_rq2_key]
                _record(
                    "rq2", "popularity", seed, cached_res, {}, {}, 0, 0.0, 0.0,
                    missing_artist_items=miss_art_items, missing_artist_events=miss_art_events,
                    deterministic_cached_from_seed=src_seed,
                )
            else:
                t_tr = time.perf_counter()
                if fitted_pop_model is None:
                    fitted_pop_model = PopularityBaseline().fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res_pop_rq2 = eval_disc.evaluate(
                    loaded.eval_ground_truth, score_batch_fn=fitted_pop_model.score_batch, subgroups=subgroups
                )
                ev_sec = time.perf_counter() - t_ev
                det_cache[pop_rq2_key] = (seed, res_pop_rq2)
                _record(
                    "rq2", "popularity", seed, res_pop_rq2, {}, {}, 0, tr_sec, ev_sec,
                    missing_artist_items=miss_art_items, missing_artist_events=miss_art_events,
                )

            lam_star = float(selected["rq2"]["lambda1"])
            lam_grid = [float(x) for x in config["models"]["rq2_taste_aware"]["grid"]["lambda1"]]
            reranker = TasteAwareReranker(
                base_cf_score_batch_fn=base_als.score_batch,
                fit_history=loaded.fit_play_counts,
                tau_u=tau_u,
                item_pop=item_pop,
                lambda1=lam_star,
            )
            t_ev = time.perf_counter()
            res = eval_disc.evaluate(
                loaded.eval_ground_truth, score_batch_fn=reranker.score_batch, subgroups=subgroups
            )
            ev_sec = time.perf_counter() - t_ev
            assert best_als_w is not None
            _record(
                "rq2", "taste_aware", seed, res,
                {
                    "lambda1": lam_star,
                    "base_als_weighting": best_als_w,
                    "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                },
                {"lambda1": lam_grid}, int(selected["rq2"]["trial_count"]), 0.0, ev_sec,
                missing_artist_items=miss_art_items, missing_artist_events=miss_art_events,
            )

        # RQ3 final (best hybrid + explicit content_only gamma=1.0 baseline)
        if "rq3" in rqs and content_tuple[0] is not None and content_tuple[1] is not None and "rq3" in selected:
            assert base_als is not None
            item_features, item_has_content, miss_content = content_tuple
            gamma_star = float(selected["rq3"]["gamma"])
            gamma_grid = [float(g) for g in config["models"]["rq3_content_cf"]["grid"]["gamma"]]

            for label, g_val, tc in (
                ("content_hybrid", gamma_star, int(selected["rq3"]["trial_count"])),
                ("content_only", 1.0, 0),
            ):
                t_tr = time.perf_counter()
                c_mod = ContentHybridModel(
                    base_cf_score_batch_fn=base_als.score_batch,
                    fit_history=loaded.fit_play_counts,
                    item_features=item_features,
                    item_has_content=item_has_content,
                    gamma=g_val,
                )
                tr_sec = time.perf_counter() - t_tr
                valid_fn = c_mod.valid_content_batch if g_val == 1.0 else None
                t_ev = time.perf_counter()
                res = eval_disc.evaluate(
                    loaded.eval_ground_truth, score_batch_fn=c_mod.score_batch, valid_content_batch_fn=valid_fn
                )
                ev_sec = time.perf_counter() - t_ev
                assert best_als_w is not None
                _record(
                    "rq3", label, seed, res,
                    {
                        "gamma": g_val,
                        "base_als_weighting": best_als_w,
                        "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                    },
                    {"gamma": gamma_grid} if label == "content_hybrid" else {}, tc,
                    tr_sec, ev_sec, missing_content_items=miss_content,
                )

        # RQ4 final (full_warm; includes random & popularity baselines per scope alongside personal_frequency)
        if "rq4" in rqs and _is_rq_enabled(ds_cfg, "rq4") and "rq4" in selected:
            assert base_als is not None
            t_tr = time.perf_counter()
            rnd_rq4 = RandomBaseline(loaded.n_fit_items, seed=seed).fit(loaded.fit_play_counts)
            tr_sec = time.perf_counter() - t_tr
            t_ev = time.perf_counter()
            res_rnd_rq4 = eval_warm.evaluate(loaded.eval_ground_truth, score_batch_fn=rnd_rq4.score_batch)
            ev_sec = time.perf_counter() - t_ev
            _record("rq4", "random", seed, res_rnd_rq4, {}, {}, 0, tr_sec, ev_sec)

            pop_rq4_key = ("rq4", "popularity")
            if pop_rq4_key in det_cache:
                src_seed, cached_res = det_cache[pop_rq4_key]
                _record(
                    "rq4", "popularity", seed, cached_res, {}, {}, 0, 0.0, 0.0,
                    deterministic_cached_from_seed=src_seed,
                )
            else:
                t_tr = time.perf_counter()
                if fitted_pop_model is None:
                    fitted_pop_model = PopularityBaseline().fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res_pop_rq4 = eval_warm.evaluate(
                    loaded.eval_ground_truth, score_batch_fn=fitted_pop_model.score_batch
                )
                ev_sec = time.perf_counter() - t_ev
                det_cache[pop_rq4_key] = (seed, res_pop_rq4)
                _record("rq4", "popularity", seed, res_pop_rq4, {}, {}, 0, tr_sec, ev_sec)

            pf_key = ("rq4", "personal_frequency")
            if pf_key in det_cache:
                src_seed, cached_res = det_cache[pf_key]
                _record(
                    "rq4", "personal_frequency", seed, cached_res, {}, {}, 0, 0.0, 0.0,
                    deterministic_cached_from_seed=src_seed,
                )
            else:
                t_tr = time.perf_counter()
                pf = PersonalFrequencyBaseline().fit(loaded.fit_play_counts)
                tr_sec = time.perf_counter() - t_tr
                t_ev = time.perf_counter()
                res_pf = eval_warm.evaluate(loaded.eval_ground_truth, score_batch_fn=pf.score_batch)
                ev_sec = time.perf_counter() - t_ev
                det_cache[pf_key] = (seed, res_pf)
                _record("rq4", "personal_frequency", seed, res_pf, {}, {}, 0, tr_sec, ev_sec)

            delta_star = float(selected["rq4"]["delta_star"])
            delta_grid = [float(d) for d in config["models"]["rq4_repeat_vs_discovery"]["grid"]["delta"]]
            pareto_points: list[tuple[str, float | None]] = [
                (f"repeat_discovery_delta_{d:.1f}", d) for d in delta_grid
            ]
            pareto_points.append(("repeat_discovery_unconstrained", None))

            for label, d_val in pareto_points:
                ranker = RepeatDiscoveryRanker(
                    base_cf_score_batch_fn=base_als.score_batch,
                    fit_history=loaded.fit_play_counts,
                    canonical_item_ids=loaded.canonical_item_ids,
                    delta=d_val,
                    merge_order="score_cf",
                )
                t_ev = time.perf_counter()
                res_rq4 = eval_warm.evaluate(loaded.eval_ground_truth, recommend_batch_fn=ranker.recommend_batch)
                ev_sec = time.perf_counter() - t_ev
                is_star = d_val is not None and abs(d_val - delta_star) < 1e-12
                assert best_als_w is not None
                _record(
                    "rq4", label, seed, res_rq4,
                    {
                        "delta": d_val,
                        "is_val_selected_delta_star": is_star,
                        "base_als_weighting": best_als_w,
                        "base_als_hyperparams": selected["best_rq1_als_hyperparams"],
                    },
                    {"delta": delta_grid}, int(selected["rq4"]["trial_count"]), 0.0, ev_sec,
                )

    summary_entries: list[dict[str, Any]] = []
    for (rq, model_label), seed_list in grouped_seed_metrics.items():
        agg = aggregate_seed_metrics(seed_list)
        subgroups_agg: dict[str, Any] = {}
        if (rq, model_label) in grouped_subgroup_seeds:
            sg_runs = grouped_subgroup_seeds[(rq, model_label)]
            for axis in sg_runs[0]:
                subgroups_agg[axis] = {}
                for lbl in sg_runs[0][axis]:
                    per_seed_sg = [r[axis][lbl]["metrics"] for r in sg_runs]
                    sg_agg = aggregate_seed_metrics(per_seed_sg)
                    subgroups_agg[axis][lbl] = {
                        "n_users": int(sg_runs[0][axis][lbl]["n_users"]),
                        **sg_agg,
                    }

        summary_entries.append(
            {
                "rq": rq,
                "model_name": model_label,
                "dataset": dataset,
                "split_pair": f"{loaded.fit_split_name}->{loaded.eval_split_name}",
                "cutoffs": list(eval_disc.cutoffs),
                "ranking_mode": "full_catalog_batched",
                "averaging": "macro_average_over_active_eval_users",
                "n_users": grouped_n_users[(rq, model_label)],
                "seeds": eval_seeds,
                "hyperparams": grouped_hyperparams[(rq, model_label)],
                "run_ids": grouped_run_ids[(rq, model_label)],
                **agg,
                "subgroups": subgroups_agg,
            }
        )

    summary_payload = {
        "dataset": dataset,
        "split_pair": f"{loaded.fit_split_name}->{loaded.eval_split_name}",
        "seeds": eval_seeds,
        "config_hash_sha256": config_hash,
        "skipped_rqs": selected.get("skipped_rqs", {}),
        "results": summary_entries,
    }
    with (out_root / "summary_mean_std.json").open("w", encoding="utf-8") as fh:
        json.dump(summary_payload, fh, indent=2, ensure_ascii=False, allow_nan=False)

    _write_summary_markdown(out_root / "summary_table.md", summary_payload)
    return summary_payload


def _fmt_mean_std(agg: dict[str, Any], metric_key: str) -> str:
    if metric_key not in agg["mean"]:
        return "-"
    return f"{agg['mean'][metric_key]:.4f} ± {agg['std'][metric_key]:.4f}"


def _write_summary_markdown(path: Path, payload: dict[str, Any]) -> None:
    lines = [
        f"# Summary Results — {payload['dataset']} ({payload['split_pair']})",
        "",
        f"- **Seeds (`n={len(payload['seeds'])}`):** `{payload['seeds']}`",
        f"- **Config SHA-256:** `{payload['config_hash_sha256']}`",
        "- **Protocol:** `full_catalog_batched`, `macro_average_over_active_eval_users`",
        "",
        "| RQ | Model | N_users | Seeds | Recall@10 | Recall@20 | NDCG@10 | NDCG@20 | AvgNormPop@10 | CatalogCoverage@10 | SelfInfoNovelty@10 | DiscoveryProp@10 |",
        "| :--- | :--- | ---: | ---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |",
    ]
    for row in payload["results"]:
        lines.append(
            f"| {row['rq']} | {row['model_name']} | {row['n_users']} | {row['n_seeds']} | "
            f"{_fmt_mean_std(row, 'recall@10')} | {_fmt_mean_std(row, 'recall@20')} | "
            f"{_fmt_mean_std(row, 'ndcg@10')} | {_fmt_mean_std(row, 'ndcg@20')} | "
            f"{_fmt_mean_std(row, 'avg_norm_pop@10')} | {_fmt_mean_std(row, 'catalog_coverage@10')} | "
            f"{_fmt_mean_std(row, 'self_info_novelty@10')} | {_fmt_mean_std(row, 'discovery_proportion@10')} |"
        )
    if payload.get("skipped_rqs"):
        lines.extend(["", "## Skipped RQs", ""])
        for rq, reason in payload["skipped_rqs"].items():
            lines.append(f"- **{rq}:** `{reason}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="I2RS v0.3 experiment runner")
    parser.add_argument("--config", default="configs/experiment_v03.yaml")
    parser.add_argument("--dataset", required=True, choices=("music4all_onion", "lfm_beyms", "yambda"))
    parser.add_argument("--splits-dir", required=True)
    parser.add_argument("--stage", required=True, choices=("val_tune", "final_5seed", "all"))
    parser.add_argument("--rqs", default="rq1,rq2,rq3,rq4")
    parser.add_argument("--output-dir", required=True)
    parser.add_argument("--max-trials", type=int, default=None)
    parser.add_argument("--seeds", default=None, help="Comma-separated final seeds override")
    parser.add_argument("--tuning-eval-split", default="val", help="Must be 'val'; test/test_final rejected")
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting existing final run directories")
    parser.add_argument("--lfm-acoustic-tsv", default=None)
    parser.add_argument("--m4a-content-dir", default=None)
    parser.add_argument("--artist-file", default=None)
    args = parser.parse_args(argv)

    config, config_hash = load_experiment_config(args.config)
    rqs = [part.strip().lower() for part in args.rqs.split(",") if part.strip()]
    seeds = [int(s.strip()) for s in args.seeds.split(",") if s.strip()] if args.seeds else None

    if args.stage in ("val_tune", "all"):
        run_val_tuning(
            config=config,
            config_hash=config_hash,
            dataset=args.dataset,
            splits_dir=args.splits_dir,
            output_dir=args.output_dir,
            rqs=rqs,
            max_trials=args.max_trials,
            tuning_eval_split=args.tuning_eval_split,
            overwrite=args.overwrite,
            lfm_acoustic_tsv=args.lfm_acoustic_tsv,
            m4a_content_dir=args.m4a_content_dir,
            artist_file=args.artist_file,
        )
    if args.stage in ("final_5seed", "all"):
        run_final_5seed(
            config=config,
            config_hash=config_hash,
            dataset=args.dataset,
            splits_dir=args.splits_dir,
            output_dir=args.output_dir,
            rqs=rqs,
            seeds=seeds,
            overwrite=args.overwrite,
            lfm_acoustic_tsv=args.lfm_acoustic_tsv,
            m4a_content_dir=args.m4a_content_dir,
            artist_file=args.artist_file,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
