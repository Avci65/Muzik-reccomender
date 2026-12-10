"""Unit tests for src/feature_inventory.py (TABLE III schema, Arrow safety, raw/train/trainval stats)."""

from __future__ import annotations

import bz2
import json
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.feature_inventory import (
    LFM_ACOUSTIC_FEATURES,
    SCHEMA_VERSION,
    TABLE_III_COLUMNS,
    build_feature_inventory,
    main,
)


def _write_m4a_dict_parquet(path: Path, users: list[int], items: list[str], timestamps: list[int], extra_dict: list[str]) -> None:
    vocab = sorted(set(items) | set(extra_dict))
    idx_map = {v: i for i, v in enumerate(vocab)}
    item_col = pa.DictionaryArray.from_arrays(
        pa.array([idx_map[x] for x in items], type=pa.int32()),
        pa.array(vocab, type=pa.string()),
    )
    table = pa.table(
        {
            "user_id": pa.array(users, type=pa.int64()),
            "item_id": item_col,
            "timestamp": pa.array(timestamps, type=pa.int64()),
        }
    )
    pq.write_table(table, path)


def _write_int_parquet(path: Path, users: list[int], items: list[int], timestamps: list[int]) -> None:
    table = pa.table(
        {
            "user_id": pa.array(users, type=pa.int64()),
            "item_id": pa.array(items, type=pa.int64()),
            "timestamp": pa.array(timestamps, type=pa.int64()),
        }
    )
    pq.write_table(table, path)


def test_feature_inventory_all_three_datasets_and_arrow_leak_protection(tmp_path: Path) -> None:
    splits = tmp_path / "splits_v2"
    splits.mkdir()

    # 1. Music4All-Onion with unused Arrow dictionary entry "ghost_test_only"
    _write_m4a_dict_parquet(
        splits / "train_music4all_onion.parquet",
        users=[1, 1, 2],
        items=["t1", "t2", "t2"],
        timestamps=[10, 20, 30],
        extra_dict=["ghost_test_only"],
    )
    _write_m4a_dict_parquet(
        splits / "trainval_music4all_onion.parquet",
        users=[1, 1, 2, 2],
        items=["t1", "t2", "t2", "t3"],
        timestamps=[10, 20, 30, 40],
        extra_dict=["ghost_test_only"],
    )
    m4a_dir = tmp_path / "m4a"
    m4a_dir.mkdir()
    m4a_artist = m4a_dir / "id_information.tsv.bz2"
    with bz2.open(m4a_artist, "wt", encoding="utf-8") as fh:
        fh.write("track_id\tartist_id\n")
        fh.write("t1\ta1\n")
        fh.write("t2\t\n")  # missing artist
        fh.write("t3\ta2\n")
    with bz2.open(m4a_dir / "id_musicnn.tsv.bz2", "wt", encoding="utf-8") as fh:
        fh.write("id\tf0\tf1\tf2\tf3\n")
        fh.write("t1\t0.1\t0.2\t0.3\t0.4\n")
        fh.write("t2\t0.1\tNaN\t0.3\t0.4\n")  # 1/4 (25%) NaN -> usable (< 0.5)
        fh.write("t3\tNaN\tNaN\t0.3\t0.4\n")  # 2/4 (exact 50%) NaN -> unusable (strict < 0.5)
    with bz2.open(m4a_dir / "id_genres_tf-idf.tsv.bz2", "wt", encoding="utf-8") as fh:
        fh.write("id\trock\tjazz\n")
        fh.write("t1\t0.5\t0.0\n")
        fh.write("t2\t0.0\t0.0\n")  # all-zero sparse -> unusable

    # Optional raw parquet for Yambda (with an extra raw-only item 11)
    yambda_raw = tmp_path / "yambda_raw.parquet"
    _write_int_parquet(yambda_raw, users=[1, 2, 3], items=[9, 10, 11], timestamps=[5, 10, 15])

    # 2. LFM-BeyMS
    _write_int_parquet(splits / "train_lfm_beyms.parquet", users=[10, 10], items=[100, 101], timestamps=[1, 2])
    _write_int_parquet(splits / "trainval_lfm_beyms.parquet", users=[10, 10, 11], items=[100, 101, 102], timestamps=[1, 2, 3])
    lfm_acoustic = tmp_path / "acoustic_features_lfm_id.tsv"
    header = "\t".join(["track_id", *LFM_ACOUSTIC_FEATURES])
    good_vals = "\t".join(["0.5"] * 11)
    bad_vals = "\t".join(["NaN"] * 6 + ["0.5"] * 5)  # 6/11 >= 0.5 -> unusable
    lfm_acoustic.write_text(
        f"{header}\n100\t{good_vals}\n101\t{bad_vals}\n",
        encoding="utf-8",
    )
    lfm_events = tmp_path / "events.csv"
    pd.DataFrame(
        [
            {"user_id": 10, "track_id": 100, "artist_id": 500},
            {"user_id": 10, "track_id": 101, "artist_id": 501},
        ]
    ).to_csv(lfm_events, index=False)
    lfm_beyms_csv = tmp_path / "beyms.csv"
    pd.DataFrame([{"user_id": 10}]).to_csv(lfm_beyms_csv, index=False)

    # 3. Yambda-50M
    _write_int_parquet(splits / "train_yambda.parquet", users=[1, 2], items=[9, 10], timestamps=[5, 10])
    _write_int_parquet(splits / "trainval_yambda.parquet", users=[1, 2], items=[9, 10], timestamps=[5, 10])

    inv = build_feature_inventory(
        m4a_splits_dir=splits,
        m4a_content_dir=m4a_dir,
        m4a_artist_file=m4a_artist,
        lfm_splits_dir=splits,
        lfm_acoustic_tsv=lfm_acoustic,
        lfm_events_csv=lfm_events,
        lfm_beyms_csv=lfm_beyms_csv,
        yambda_splits_dir=splits,
        yambda_raw_parquet=yambda_raw,
    )

    assert inv["schema_version"] == SCHEMA_VERSION
    assert inv["table_iii_columns"] == list(TABLE_III_COLUMNS)
    assert inv["datasets_included"] == ["music4all_onion", "lfm_beyms", "yambda"]
    for row in inv["rows"]:
        for col in TABLE_III_COLUMNS:
            assert col in row

    # Arrow dictionary leak check: ghost_test_only must NEVER inflate train (2) or trainval (3) catalog
    m4a_core = next(r for r in inv["rows"] if r["dataset"] == "music4all_onion" and "user_id" in r["feature_group"])
    assert m4a_core["coverage_pct"]["raw"] is None
    assert m4a_core["coverage_pct"]["train"]["catalog_items"] == 2
    assert m4a_core["coverage_pct"]["trainval"]["catalog_items"] == 3

    # Music4All musicnn: raw parquet omitted => coverage_pct["raw"] is None (never artificially 100%)
    # Exact 50% NaN boundary: t2 (1/4 NaN) usable, t3 (2/4 == 50% NaN) unusable
    m4a_musicnn = next(r for r in inv["rows"] if r["feature_group"] == "id_musicnn")
    assert m4a_musicnn["coverage_pct"]["raw"] is None
    assert m4a_musicnn["raw_catalog_source"] == "not_provided"
    assert m4a_musicnn["coverage_pct"]["train"]["usable_items"] == 2
    assert m4a_musicnn["coverage_pct"]["trainval"]["present_items"] == 3
    assert m4a_musicnn["coverage_pct"]["trainval"]["usable_items"] == 2
    assert m4a_musicnn["missingness"]["trainval"]["rows_unusable"] == 1

    # Sparse TF-IDF usability: t1 nonzero usable, t2 all-zero unusable
    m4a_genres = next(r for r in inv["rows"] if r["feature_group"] == "id_genres_tf-idf")
    assert m4a_genres["coverage_pct"]["train"]["present_items"] == 2
    assert m4a_genres["coverage_pct"]["train"]["usable_items"] == 1
    assert m4a_genres["missingness"]["train"]["rows_unusable"] == 1

    # Music4All artist: t1 & t3 usable, t2 blank => train 1/2 (50%), trainval 2/3
    m4a_art = next(r for r in inv["rows"] if r["dataset"] == "music4all_onion" and "artist_id" in r["feature_group"])
    assert m4a_art["coverage_pct"]["train"]["usable_coverage_pct"] == 50.0
    assert m4a_art["missingness"]["train"]["missing_catalog_items"] == 1

    # LFM events artist explicitly labeled full_file_metadata_availability
    lfm_art = next(r for r in inv["rows"] if r["dataset"] == "lfm_beyms" and "events.csv" in r["feature_group"])
    assert "full_file_metadata_availability" in lfm_art["measurement_scope"]

    # LFM beyms descriptive subgroup row present
    lfm_sub = next(r for r in inv["rows"] if r["dataset"] == "lfm_beyms" and "beyms.csv" in r["feature_group"])
    assert lfm_sub["file_wide_stats"]["total_labeled_users"] == 1

    # Yambda raw parquet supplied => raw catalog has 3 items vs 2 in train
    yambda_core = next(r for r in inv["rows"] if r["dataset"] == "yambda")
    assert yambda_core["coverage_pct"]["raw"]["catalog_items"] == 3
    assert yambda_core["coverage_pct"]["train"]["catalog_items"] == 2

    # LFM acoustic: 100 usable, 101 unusable (6/11 NaN), 102 missing in trainval
    lfm_ac = next(r for r in inv["rows"] if r["dataset"] == "lfm_beyms" and "acoustic_features" in r["feature_group"])
    assert lfm_ac["n_features"] == 11
    assert lfm_ac["coverage_pct"]["train"]["present_items"] == 2
    assert lfm_ac["coverage_pct"]["train"]["usable_items"] == 1
    assert lfm_ac["missingness"]["trainval"]["missing_catalog_items"] == 1
    assert lfm_ac["missingness"]["trainval"]["rows_unusable"] == 1


def test_cli_exclusive_create_and_overwrite_and_empty_args(tmp_path: Path) -> None:
    splits = tmp_path / "splits_v2"
    splits.mkdir()
    _write_int_parquet(splits / "train_yambda.parquet", users=[1], items=[10], timestamps=[5])
    _write_int_parquet(splits / "trainval_yambda.parquet", users=[1], items=[10], timestamps=[5])

    out_path = tmp_path / "docs" / "reports" / "dataset_feature_inventory.json"
    rc = main(["--yambda-splits-dir", str(splits), "--output-json", str(out_path)])
    assert rc == 0
    payload = json.loads(out_path.read_text(encoding="utf-8"))
    assert payload["datasets_included"] == ["yambda"]

    # Exclusive create ("x") refuses silent overwrite
    with pytest.raises(FileExistsError):
        main(["--yambda-splits-dir", str(splits), "--output-json", str(out_path)])

    # Explicit --overwrite succeeds
    rc2 = main(["--yambda-splits-dir", str(splits), "--output-json", str(out_path), "--overwrite"])
    assert rc2 == 0

    # No dataset directories raises ValueError
    with pytest.raises(ValueError, match="at least one dataset"):
        main([])
