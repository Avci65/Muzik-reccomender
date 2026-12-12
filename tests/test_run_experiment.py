"""End-to-end tests for src/data_loader.py and src/run_experiment.py (T-011)."""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.data_loader import load_artist_map, load_lfm_acoustic_features, load_split_pair
from src.run_experiment import (
    REQUIRED_MANIFEST_FIELDS,
    assert_no_test_tuning,
    load_experiment_config,
    main as runner_main,
    run_val_tuning,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
CONFIG_PATH = REPO_ROOT / "configs" / "experiment_v03.yaml"


def _write_m4a_dict_parquet(
    path: Path,
    users: list[int],
    items: list[str],
    timestamps: list[int],
    dictionary_values: list[str],
) -> None:
    """Write a Music4All-style Parquet with an explicit Arrow dictionary value table."""
    code_map = {val: idx for idx, val in enumerate(dictionary_values)}
    indices = pa.array([code_map[it] for it in items], type=pa.int32())
    dic = pa.array(dictionary_values, type=pa.string())
    item_arr = pa.DictionaryArray.from_arrays(indices, dic)
    table = pa.table(
        {
            "user_id": pa.array(users, type=pa.int64()),
            "item_id": item_arr,
            "timestamp": pa.array(timestamps, type=pa.int64()),
        }
    )
    pq.write_table(table, path)


def _write_int_parquet(
    path: Path,
    users: list[int],
    items: list[int],
    timestamps: list[int],
) -> None:
    table = pa.table(
        {
            "user_id": pa.array(users, type=pa.int64()),
            "item_id": pa.array(items, type=pa.int64()),
            "timestamp": pa.array(timestamps, type=pa.int64()),
        }
    )
    pq.write_table(table, path)


def test_music4all_arrow_dictionary_no_leak_into_fit_catalogue(tmp_path: Path) -> None:
    splits_dir = tmp_path / "splits_v2"
    splits_dir.mkdir()

    # Global Arrow dictionary includes "test_only_track", which NEVER appears in train/trainval rows!
    global_dict = ["trk_b", "trk_a", "test_only_track", "trk_c"]

    _write_m4a_dict_parquet(
        splits_dir / "train_music4all_onion.parquet",
        users=[10, 10, 20, 20, 10],
        items=["trk_b", "trk_a", "trk_a", "trk_c", "trk_b"],
        timestamps=[1, 2, 1, 2, 3],
        dictionary_values=global_dict,
    )
    _write_m4a_dict_parquet(
        splits_dir / "val_music4all_onion.parquet",
        users=[10, 20],
        items=["trk_c", "test_only_track"],
        timestamps=[10, 10],
        dictionary_values=global_dict,
    )

    loaded = load_split_pair(splits_dir, dataset="music4all_onion", stage="val")
    assert "test_only_track" not in loaded.item_id_to_idx
    assert list(loaded.canonical_item_ids) == ["trk_a", "trk_b", "trk_c"]
    assert loaded.n_fit_users == 2
    assert loaded.n_fit_items == 3
    assert loaded.fit_events == 5
    # user 10 played trk_b twice -> summed count = 2.0
    u10 = loaded.user_id_to_idx[10]
    ib = loaded.item_id_to_idx["trk_b"]
    assert loaded.fit_play_counts[u10, ib] == pytest.approx(2.0)
    # "test_only_track" in val was dropped as cold item
    assert loaded.eval_dropped_cold_rows == 1
    assert loaded.eval_ground_truth[u10] == {loaded.item_id_to_idx["trk_c"]}


def _build_synthetic_lfm_fixture(tmp_path: Path) -> tuple[Path, Path, Path]:
    splits_dir = tmp_path / "splits_v2"
    splits_dir.mkdir()

    # 6 users, 8 warm tracks (100..107), plus track 999 only in val/test (cold)
    train_u, train_i, train_t = [], [], []
    val_u, val_i, val_t = [], [], []
    trainval_u, trainval_i, trainval_t = [], [], []
    test_u, test_i, test_t = [], [], []

    for u_idx, uid in enumerate([1000, 1001, 1002, 1003, 1004, 1005]):
        fit_items = [100 + (u_idx + k) % 4 for k in range(4)]
        # Add repeat plays on first fit item
        seq = fit_items + [fit_items[0], fit_items[1]]
        for step, tid in enumerate(seq):
            train_u.append(uid)
            train_i.append(tid)
            train_t.append(100 + step)
            trainval_u.append(uid)
            trainval_i.append(tid)
            trainval_t.append(100 + step)

        # Val items: 1 unseen + 1 repeat
        v_items = [100 + (u_idx + 4) % 8, fit_items[0]]
        for step, tid in enumerate(v_items):
            val_u.append(uid)
            val_i.append(tid)
            val_t.append(200 + step)
            trainval_u.append(uid)
            trainval_i.append(tid)
            trainval_t.append(200 + step)

        # Test_final items: 1 unseen + 1 repeat (track 107 included in trainval via val for user 3)
        t_items = [100 + (u_idx + 5) % 8, fit_items[0]]
        for step, tid in enumerate(t_items):
            test_u.append(uid)
            test_i.append(tid)
            test_t.append(300 + step)

    _write_int_parquet(splits_dir / "train_lfm_beyms.parquet", train_u, train_i, train_t)
    _write_int_parquet(splits_dir / "val_lfm_beyms.parquet", val_u, val_i, val_t)
    _write_int_parquet(splits_dir / "trainval_lfm_beyms.parquet", trainval_u, trainval_i, trainval_t)
    _write_int_parquet(splits_dir / "test_final_lfm_beyms.parquet", test_u, test_i, test_t)

    # Artist events.csv: fit rows have artist 10..13; held-out test row (ts=300) tries to assign artist 9999!
    events_rows = []
    for uid, tid, ts in zip(trainval_u, trainval_i, trainval_t):
        events_rows.append({"user_id": uid, "artist_id": 10 + (tid % 3), "track_id": tid, "timestamp": ts})
    # Held-out test event with bogus artist 9999 -> must be ignored by fit-only load_artist_map!
    events_rows.append({"user_id": 1000, "artist_id": 9999, "track_id": 100, "timestamp": 300})
    events_path = tmp_path / "events.csv"
    pd.DataFrame(events_rows).to_csv(events_path, index=False)

    # Acoustic features TSV: 11 columns; track 107 has >=50% NaNs (missing content!)
    cols = [
        "danceability", "energy", "key", "loudness", "mode", "speechiness",
        "acousticness", "instrumentalness", "liveness", "valence", "tempo",
    ]
    rng = np.random.default_rng(7)
    ac_rows = []
    for tid in range(100, 108):
        vals = rng.normal(size=len(cols)).tolist()
        if tid == 107:
            vals[:7] = [np.nan] * 7  # 7/11 missing >= 0.5 -> invalid content
        row = {"track_id": tid}
        row.update(dict(zip(cols, vals)))
        ac_rows.append(row)
    acoustic_path = tmp_path / "acoustic_features_lfm_id.tsv"
    pd.DataFrame(ac_rows).to_csv(acoustic_path, sep="\t", index=False)

    return splits_dir, events_path, acoustic_path


def test_forbid_test_tuning_rejected(tmp_path: Path) -> None:
    config, config_hash = load_experiment_config(CONFIG_PATH)
    splits_dir, _, _ = _build_synthetic_lfm_fixture(tmp_path)

    with pytest.raises(ValueError, match="forbid_test_tuning"):
        assert_no_test_tuning("test_final", config)
    with pytest.raises(ValueError, match="forbid_test_tuning"):
        assert_no_test_tuning("test", config)
    with pytest.raises(ValueError, match="forbid_test_tuning"):
        run_val_tuning(
            config=config,
            config_hash=config_hash,
            dataset="lfm_beyms",
            splits_dir=splits_dir,
            output_dir=tmp_path / "out_bad",
            rqs=["rq1"],
            max_trials=1,
            tuning_eval_split="test_final",
        )
    with pytest.raises(ValueError, match="forbid_test_tuning"):
        runner_main(
            [
                "--config", str(CONFIG_PATH),
                "--dataset", "lfm_beyms",
                "--splits-dir", str(splits_dir),
                "--stage", "val_tune",
                "--rqs", "rq1",
                "--output-dir", str(tmp_path / "out_cli_bad"),
                "--tuning-eval-split", "test_final",
            ]
        )


def test_fit_only_artist_map_and_end_to_end_runner(tmp_path: Path) -> None:
    splits_dir, events_path, acoustic_path = _build_synthetic_lfm_fixture(tmp_path)

    # Verify fit-only artist lookup excludes held-out test event artist 9999
    loaded_val = load_split_pair(splits_dir, "lfm_beyms", stage="val")
    artist_ids, miss_items, miss_events = load_artist_map(events_path, loaded_val)
    assert 9999 not in set(x for x in artist_ids if x is not None)
    assert miss_items == 0 and miss_events == 0

    feats, valid = load_lfm_acoustic_features(acoustic_path, loaded_val.item_id_to_idx)
    assert feats.shape == (loaded_val.n_fit_items, 11)
    assert valid.all()

    # 1) Run full pipeline across rq1,rq2,rq3,rq4 with --max-trials 2 --seeds 42,123
    out_all = tmp_path / "out_all"
    rc = runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "all",
            "--rqs", "rq1,rq2,rq3,rq4",
            "--output-dir", str(out_all),
            "--max-trials", "2",
            "--seeds", "42,123",
            "--lfm-acoustic-tsv", str(acoustic_path),
            "--artist-file", str(events_path),
        ]
    )
    assert rc == 0

    summary_json = out_all / "summary_mean_std.json"
    summary_md = out_all / "summary_table.md"
    assert summary_json.exists() and summary_md.exists()

    summary = json.loads(summary_json.read_text(encoding="utf-8"))
    rqs_seen = {row["rq"] for row in summary["results"]}
    assert rqs_seen == {"rq1", "rq2", "rq3", "rq4"}
    for row in summary["results"]:
        assert row["n_users"] > 0
        assert row["n_seeds"] == 2
        assert "ndcg@10" in row["mean"] and "ndcg@10" in row["std"]
        assert len(row["run_ids"]) == 2
        for rid in row["run_ids"]:
            rdir = out_all / "runs" / rid
            manifest = json.loads((rdir / "manifest.json").read_text(encoding="utf-8"))
            for req in REQUIRED_MANIFEST_FIELDS:
                assert req in manifest, f"Missing {req} in {rid}"
            assert manifest["counts"]["n_users"] == row["n_users"]
            assert manifest["cli_overrides"]["max_trials"] == 2
            assert manifest["cli_overrides"]["final_seeds"] == [42, 123]

    md_text = summary_md.read_text(encoding="utf-8")
    assert "N_users" in md_text
    assert "content_only" in md_text
    assert "taste_aware" in md_text
    assert "personal_frequency" in md_text

    # 2) Verify default 5-seed protocol ([42, 123, 2026, 7, 999]) writes 5 bundles even for deterministic baselines
    out_5 = tmp_path / "out_5seed"
    rc5 = runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "all",
            "--rqs", "rq1",
            "--output-dir", str(out_5),
            "--max-trials", "1",
        ]
    )
    assert rc5 == 0
    summary5 = json.loads((out_5 / "summary_mean_std.json").read_text(encoding="utf-8"))
    assert summary5["seeds"] == [42, 123, 2026, 7, 999]
    pop_row = next(r for r in summary5["results"] if r["model_name"] == "popularity")
    assert pop_row["n_seeds"] == 5
    assert len(pop_row["run_ids"]) == 5
    assert pop_row["std"]["ndcg@10"] == 0.0
    for rid in pop_row["run_ids"]:
        assert (out_5 / "runs" / rid / "config.yaml").exists()
        assert (out_5 / "runs" / rid / "manifest.json").exists()
        assert (out_5 / "runs" / rid / "metrics.json").exists()


def test_artist_map_quota_blocks_timestamp_tie_heldout_events(tmp_path: Path) -> None:
    splits_dir = tmp_path / "splits_v2"
    splits_dir.mkdir()

    # Two distinct fit+val Parquet collisions on track 100 at exact timestamps 100 and 105,
    # plus only ONE unambiguous fit event (user=1001, item=100, timestamp=101).
    _write_int_parquet(
        splits_dir / "train_lfm_beyms.parquet",
        users=[1000, 1002, 1001, 1001],
        items=[100, 100, 100, 101],
        timestamps=[100, 105, 101, 102],
    )
    _write_int_parquet(
        splits_dir / "val_lfm_beyms.parquet",
        users=[1000, 1002, 1001],
        items=[100, 100, 100],
        timestamps=[100, 105, 109],
    )

    loaded = load_split_pair(splits_dir, "lfm_beyms", stage="val")

    # Held-out conflicting artist 9999 appears FIRST for BOTH colliding keys!
    # Naive first-row-wins would give 9999 two votes (>1) and BEAT real artist 10;
    # order-independent neutralization gives both colliding keys 0 votes so 10 wins.
    # Chunksize=2 with mixed numeric ("10") + string ("art_str") artists also tests chunk dtype invariance.
    events_ts = tmp_path / "events_tie.csv"
    pd.DataFrame(
        [
            {"user_id": 1000, "artist_id": "9999", "track_id": 100, "timestamp": 100},
            {"user_id": 1002, "artist_id": "9999", "track_id": 100, "timestamp": 105},
            {"user_id": 1000, "artist_id": "10", "track_id": 100, "timestamp": 100},
            {"user_id": 1002, "artist_id": "10", "track_id": 100, "timestamp": 105},
            {"user_id": 1001, "artist_id": "10", "track_id": 100, "timestamp": 101},
            {"user_id": 1001, "artist_id": "art_str", "track_id": 101, "timestamp": 102},
        ]
    ).to_csv(events_ts, index=False)

    artist_ids_ts, miss_i, miss_e = load_artist_map(events_ts, loaded, chunksize=2)
    assert artist_ids_ts[loaded.item_id_to_idx[100]] == 10
    assert artist_ids_ts[loaded.item_id_to_idx[101]] == "art_str"
    assert 9999 not in set(x for x in artist_ids_ts if x is not None)
    assert miss_i == 0 and miss_e == 0

    # Also test event table WITHOUT timestamp column with 2 colliding keys for 9999 FIRST
    events_nots = tmp_path / "events_no_ts.csv"
    pd.DataFrame(
        [
            {"user_id": 1000, "artist_id": "9999", "track_id": 100},
            {"user_id": 1002, "artist_id": "9999", "track_id": 100},
            {"user_id": 1000, "artist_id": "10", "track_id": 100},
            {"user_id": 1002, "artist_id": "10", "track_id": 100},
            {"user_id": 1001, "artist_id": "10", "track_id": 100},
            {"user_id": 1001, "artist_id": "20", "track_id": 101},
        ]
    ).to_csv(events_nots, index=False)

    artist_ids_nots, _, _ = load_artist_map(events_nots, loaded, chunksize=2)
    assert artist_ids_nots[loaded.item_id_to_idx[100]] == 10
    assert 9999 not in set(x for x in artist_ids_nots if x is not None)


def test_provenance_validation_and_single_shot_overwrite_protection(tmp_path: Path) -> None:
    splits_dir, _, _ = _build_synthetic_lfm_fixture(tmp_path)
    out_dir = tmp_path / "out_prov"

    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "all",
            "--rqs", "rq1",
            "--output-dir", str(out_dir),
            "--max-trials", "1",
            "--seeds", "42",
        ]
    ) == 0

    # val_tune must refuse to overwrite existing validation bundles without --overwrite
    with pytest.raises(FileExistsError, match="overwrite"):
        runner_main(
            [
                "--config", str(CONFIG_PATH),
                "--dataset", "lfm_beyms",
                "--splits-dir", str(splits_dir),
                "--stage", "val_tune",
                "--rqs", "rq1",
                "--output-dir", str(out_dir),
                "--max-trials", "1",
            ]
        )

    # Re-running val_tune with --overwrite succeeds
    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "val_tune",
            "--rqs", "rq1",
            "--output-dir", str(out_dir),
            "--max-trials", "1",
            "--overwrite",
        ]
    ) == 0

    # Re-running final_5seed without --overwrite must fail (single_shot_test_final)
    with pytest.raises(FileExistsError, match="overwrite"):
        runner_main(
            [
                "--config", str(CONFIG_PATH),
                "--dataset", "lfm_beyms",
                "--splits-dir", str(splits_dir),
                "--stage", "final_5seed",
                "--rqs", "rq1",
                "--output-dir", str(out_dir),
                "--seeds", "42",
            ]
        )

    # Re-running with --overwrite succeeds
    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "final_5seed",
            "--rqs", "rq1",
            "--output-dir", str(out_dir),
            "--seeds", "42",
            "--overwrite",
        ]
    ) == 0

    # Tampered dataset / split_pair / config_hash_sha256 in val_selected_params.json must raise ValueError
    sel_path = out_dir / "val_selected_params.json"
    orig = json.loads(sel_path.read_text(encoding="utf-8"))

    for field, bad_val, match_msg in (
        ("dataset", "yambda", "dataset mismatch"),
        ("split_pair", "trainval->test_final", "split_pair mismatch"),
        ("config_hash_sha256", "0" * 64, "config_hash_sha256 mismatch"),
    ):
        tampered = dict(orig)
        tampered[field] = bad_val
        sel_path.write_text(json.dumps(tampered), encoding="utf-8")
        with pytest.raises(ValueError, match=match_msg):
            runner_main(
                [
                    "--config", str(CONFIG_PATH),
                    "--dataset", "lfm_beyms",
                    "--splits-dir", str(splits_dir),
                    "--stage", "final_5seed",
                    "--rqs", "rq1",
                    "--output-dir", str(out_dir),
                    "--seeds", "42",
                    "--overwrite",
                ]
            )


def test_partial_rqs_rq2_rq4_includes_baselines_and_requires_best_als(tmp_path: Path) -> None:
    splits_dir, events_path, _ = _build_synthetic_lfm_fixture(tmp_path)
    out_dir = tmp_path / "out_partial"

    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "all",
            "--rqs", "rq2,rq4",
            "--output-dir", str(out_dir),
            "--max-trials", "2",
            "--seeds", "42,123",
            "--artist-file", str(events_path),
        ]
    ) == 0

    # (a) Verify val_tune actually ran RQ1 ALS trials and selected best val ndcg@10
    for w in ("binary", "raw", "log"):
        assert (out_dir / "runs" / f"lfm_beyms_val_rq1_als_{w}_seed42" / "manifest.json").exists()
    sel = json.loads((out_dir / "val_selected_params.json").read_text(encoding="utf-8"))
    assert "als" in sel and set(sel["als"].keys()) == {"binary", "raw", "log"}
    best_w = sel["best_rq1_als_weighting"]
    assert sel["als"][best_w]["val_ndcg@10"] == max(v["val_ndcg@10"] for v in sel["als"].values())

    summary = json.loads((out_dir / "summary_mean_std.json").read_text(encoding="utf-8"))
    by_rq = {}
    for row in summary["results"]:
        by_rq.setdefault(row["rq"], set()).add(row["model_name"])

    assert by_rq["rq2"] == {"popularity", "taste_aware"}
    assert {"random", "popularity", "personal_frequency", "repeat_discovery_unconstrained"}.issubset(
        by_rq["rq4"]
    )

    # (b) Override selected ALS in val_selected_params.json to non-default ('raw', factors=128, alpha=40.0)
    # and assert it propagates into final RQ2/RQ4 manifest.json hyperparams
    modified = dict(sel)
    modified["best_rq1_als_weighting"] = "raw"
    modified["best_rq1_als_hyperparams"] = {
        "factors": 128,
        "regularization": 0.01,
        "alpha": 40.0,
        "weighting": "raw",
        "iterations": 15,
    }
    (out_dir / "val_selected_params.json").write_text(json.dumps(modified), encoding="utf-8")
    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "final_5seed",
            "--rqs", "rq2,rq4",
            "--output-dir", str(out_dir),
            "--seeds", "42",
            "--overwrite",
            "--artist-file", str(events_path),
        ]
    ) == 0

    for rid in (
        "lfm_beyms_final_rq2_taste_aware_seed42",
        "lfm_beyms_final_rq4_repeat_discovery_unconstrained_seed42",
    ):
        mf = json.loads((out_dir / "runs" / rid / "manifest.json").read_text(encoding="utf-8"))
        assert mf["hyperparams"]["base_als_weighting"] == "raw"
        assert mf["hyperparams"]["base_als_hyperparams"]["factors"] == 128
        assert mf["hyperparams"]["base_als_hyperparams"]["alpha"] == 40.0

    # Removing best_rq1_als_* from val_selected_params.json must raise ValueError in final_5seed
    del modified["best_rq1_als_weighting"]
    (out_dir / "val_selected_params.json").write_text(json.dumps(modified), encoding="utf-8")
    with pytest.raises(ValueError, match="best_rq1_als_weighting"):
        runner_main(
            [
                "--config", str(CONFIG_PATH),
                "--dataset", "lfm_beyms",
                "--splits-dir", str(splits_dir),
                "--stage", "final_5seed",
                "--rqs", "rq2,rq4",
                "--output-dir", str(out_dir),
                "--seeds", "42",
                "--overwrite",
                "--artist-file", str(events_path),
            ]
        )


def test_m4a_load_artist_map_supports_id_and_artist_header(tmp_path: Path) -> None:
    import bz2

    splits_dir = tmp_path / "splits_v2"
    splits_dir.mkdir()
    _write_m4a_dict_parquet(
        splits_dir / "train_music4all_onion.parquet",
        users=[1, 1, 2],
        items=["trk_a", "trk_b", "trk_c"],
        timestamps=[10, 20, 30],
        dictionary_values=["trk_a", "trk_b", "trk_c", "unused_test_track"],
    )
    _write_m4a_dict_parquet(
        splits_dir / "val_music4all_onion.parquet",
        users=[1],
        items=["trk_c"],
        timestamps=[40],
        dictionary_values=["trk_a", "trk_b", "trk_c", "unused_test_track"],
    )

    info_path = tmp_path / "id_information.tsv.bz2"
    with bz2.open(info_path, "wt", encoding="utf-8") as fh:
        fh.write("id\tartist\tsong\talbum_name\n")
        fh.write("trk_a\tRadiohead\tCreep\tPablo Honey\n")
        fh.write("trk_b\t  Muse  \tStarlight\tBHAR\n")
        fh.write("trk_c\t\tNoArtist\tSingle\n")

    loaded = load_split_pair(splits_dir, "music4all_onion", stage="val")
    artist_ids, miss_items, miss_events = load_artist_map(info_path, loaded)
    assert artist_ids[loaded.item_id_to_idx["trk_a"]] == "Radiohead"
    assert artist_ids[loaded.item_id_to_idx["trk_b"]] == "Muse"
    assert artist_ids[loaded.item_id_to_idx["trk_c"]] is None
    assert miss_items == 1
    assert miss_events == 1


def test_deterministic_baselines_reused_across_seeds_identically(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Deterministic baselines fit/eval once in final_5seed and reuse identically across seeds."""
    import src.run_experiment as runner_mod

    splits_dir, artist_csv, acoustic_tsv = _build_synthetic_lfm_fixture(tmp_path)
    out_dir = tmp_path / "out_det_cache"

    # Run val_tune first without monkeypatching
    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "val_tune",
            "--rqs", "rq1,rq2,rq4",
            "--output-dir", str(out_dir),
            "--max-trials", "1",
            "--artist-file", str(artist_csv),
            "--lfm-acoustic-tsv", str(acoustic_tsv),
        ]
    ) == 0

    fit_counts = {"pop": 0, "knn": 0, "pf": 0, "rnd": 0, "als": 0}
    orig_pop_fit = runner_mod.PopularityBaseline.fit
    orig_knn_fit = runner_mod.SparseItemKNNBaseline.fit
    orig_pf_fit = runner_mod.PersonalFrequencyBaseline.fit
    orig_rnd_fit = runner_mod.RandomBaseline.fit
    orig_als_fit = runner_mod.ImplicitALSModel.fit

    def _wrap(key: str, orig_fn):
        def _inner(self, *args, **kwargs):
            fit_counts[key] += 1
            return orig_fn(self, *args, **kwargs)
        return _inner

    monkeypatch.setattr(runner_mod.PopularityBaseline, "fit", _wrap("pop", orig_pop_fit))
    monkeypatch.setattr(runner_mod.SparseItemKNNBaseline, "fit", _wrap("knn", orig_knn_fit))
    monkeypatch.setattr(runner_mod.PersonalFrequencyBaseline, "fit", _wrap("pf", orig_pf_fit))
    monkeypatch.setattr(runner_mod.RandomBaseline, "fit", _wrap("rnd", orig_rnd_fit))
    monkeypatch.setattr(runner_mod.ImplicitALSModel, "fit", _wrap("als", orig_als_fit))

    assert runner_main(
        [
            "--config", str(CONFIG_PATH),
            "--dataset", "lfm_beyms",
            "--splits-dir", str(splits_dir),
            "--stage", "final_5seed",
            "--rqs", "rq1,rq2,rq4",
            "--output-dir", str(out_dir),
            "--seeds", "42,123,2026",
            "--artist-file", str(artist_csv),
            "--lfm-acoustic-tsv", str(acoustic_tsv),
        ]
    ) == 0

    # Deterministic models fit once total; stochastic models fit every seed
    assert fit_counts["pop"] == 1
    assert fit_counts["knn"] == 1
    assert fit_counts["pf"] == 1
    assert fit_counts["rnd"] == 6   # 3 seeds * (rq1 + rq4)
    assert fit_counts["als"] == 9   # 3 seeds * (binary + raw + log)

    # All 3 per-seed manifests exist; seeds 123 & 2026 record deterministic reuse
    runs_root = out_dir / "runs"
    m42 = json.loads((runs_root / "lfm_beyms_final_rq1_item_knn_seed42" / "manifest.json").read_text(encoding="utf-8"))
    m123 = json.loads((runs_root / "lfm_beyms_final_rq1_item_knn_seed123" / "manifest.json").read_text(encoding="utf-8"))
    assert "deterministic_seed_reuse" not in m42
    assert m123["deterministic_seed_reuse"] is True
    assert m123["cached_from_seed"] == 42

    summary = json.loads((out_dir / "summary_mean_std.json").read_text(encoding="utf-8"))
    by_key = {(entry["rq"], entry["model_name"]): entry for entry in summary["results"]}
    for key in (
        ("rq1", "item_knn"),
        ("rq1", "popularity"),
        ("rq2", "popularity"),
        ("rq4", "popularity"),
        ("rq4", "personal_frequency"),
    ):
        assert by_key[key]["n_seeds"] == 3
        assert len(by_key[key]["run_ids"]) == 3
        assert by_key[key]["std"]["ndcg@10"] == 0.0
