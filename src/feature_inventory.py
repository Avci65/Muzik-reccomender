"""Streaming local dataset feature inventory generator matching IEEE TABLE III."""

from __future__ import annotations

import argparse
import bz2
import csv
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq

SCHEMA_VERSION = "1.0"
BATCH_SIZE = 250_000

TABLE_III_COLUMNS: tuple[str, ...] = (
    "dataset",
    "feature_group",
    "data_type_dim",
    "coverage_pct",
    "missingness",
    "target_role",
)

LFM_ACOUSTIC_FEATURES: tuple[str, ...] = (
    "danceability",
    "energy",
    "key",
    "loudness",
    "mode",
    "speechiness",
    "acousticness",
    "instrumentalness",
    "liveness",
    "valence",
    "tempo",
)

M4A_CONTENT_SPECS: tuple[tuple[str, str, str, str], ...] = (
    ("id_musicnn.tsv.bz2", "id_musicnn", "dense", "Dense content block (RQ3)"),
    ("id_mfcc_stats.tsv.bz2", "id_mfcc_stats", "dense", "Dense content block (RQ3)"),
    ("id_genres_tf-idf.tsv.bz2", "id_genres_tf-idf", "sparse_tfidf", "Sparse content (RQ3), KB genres"),
    ("id_tags_tf-idf.tsv.bz2", "id_tags_tf-idf (excluded RQ3)", "sparse_tfidf", "Excluded RQ3; optional KB tags"),
)


def _pct(num: int, denom: int) -> float | None:
    if denom <= 0:
        return None
    return round(100.0 * float(num) / float(denom), 6)


def _open_text(path: Path):
    if str(path).lower().endswith(".bz2"):
        return bz2.open(path, "rt", encoding="utf-8-sig", newline="")
    return path.open("rt", encoding="utf-8-sig", newline="")


def _detect_sep(path: Path) -> str:
    lower = path.name.lower()
    if lower.endswith((".tsv", ".tsv.bz2")):
        return "\t"
    return ","


def _scan_parquet_catalog(
    parquet_path: Path,
    dataset: str,
) -> dict[str, Any]:
    """Stream a Parquet file using row-level Arrow decoding (never global dictionary values)."""
    if not parquet_path.exists():
        raise FileNotFoundError(f"Missing Parquet file: {parquet_path}")

    pf = pq.ParquetFile(parquet_path)
    schema = pf.schema_arrow
    names = list(schema.names)
    col_types = {name: str(schema.field(name).type) for name in names}

    user_col = "user_id" if "user_id" in col_types else ("uid" if "uid" in col_types else None)
    item_col = "item_id" if "item_id" in col_types else ("track_id" if "track_id" in col_types else None)
    ts_col = "timestamp" if "timestamp" in col_types else ("ts" if "ts" in col_types else None)
    if user_col is None or item_col is None:
        raise ValueError(f"{parquet_path} must contain user and item columns; found {names}")

    read_cols = [user_col, item_col] + ([ts_col] if ts_col else [])
    null_counts = {c: 0 for c in read_cols}
    unique_users: set[int] = set()
    unique_items: set[Any] = set()
    total_rows = 0

    for batch in pf.iter_batches(batch_size=BATCH_SIZE, columns=read_cols):
        n = batch.num_rows
        if n == 0:
            continue
        total_rows += n
        u_arr = batch.column(0)
        i_arr = batch.column(1)
        null_counts[user_col] += int(u_arr.null_count)
        null_counts[item_col] += int(i_arr.null_count)
        if ts_col is not None:
            null_counts[ts_col] += int(batch.column(2).null_count)

        if pa.types.is_dictionary(i_arr.type):
            i_arr = pc.dictionary_decode(i_arr)

        u_valid = pc.drop_null(u_arr).to_numpy(zero_copy_only=False)
        if u_valid.size:
            unique_users.update(int(x) for x in np.unique(u_valid))

        i_valid = pc.drop_null(i_arr)
        if len(i_valid):
            if dataset == "music4all_onion":
                unique_items.update(str(x).strip() for x in i_valid.to_pylist() if str(x).strip())
            else:
                i_np = i_valid.to_numpy(zero_copy_only=False)
                unique_items.update(int(x) for x in np.unique(i_np))

    total_cells = total_rows * len(read_cols)
    total_nulls = sum(null_counts.values())
    return {
        "path": str(parquet_path.name),
        "columns": read_cols,
        "dtypes": {c: col_types[c] for c in read_cols},
        "total_rows": total_rows,
        "unique_users": len(unique_users),
        "unique_items": len(unique_items),
        "item_set": unique_items,
        "null_counts": null_counts,
        "null_cell_rate_pct": _pct(total_nulls, total_cells) or 0.0,
    }


def _coverage_block(
    present_items: set[Any],
    usable_items: set[Any],
    catalog_items: set[Any] | None,
    catalog_name: str,
) -> dict[str, Any] | None:
    if catalog_items is None:
        return None
    total = len(catalog_items)
    covered_present = len(present_items & catalog_items)
    covered_usable = len(usable_items & catalog_items)
    missing_present = total - covered_present
    missing_usable = total - covered_usable
    return {
        "catalog": catalog_name,
        "catalog_items": total,
        "present_items": covered_present,
        "usable_items": covered_usable,
        "present_coverage_pct": _pct(covered_present, total),
        "usable_coverage_pct": _pct(covered_usable, total),
        "missing_items": missing_present,
        "missing_pct": _pct(missing_present, total),
        "missing_or_unusable_items": missing_usable,
        "missing_or_unusable_pct": _pct(missing_usable, total),
    }


def _scan_tabular_feature_file(
    path: Path,
    dataset: str,
    feature_group: str,
    kind: str,
    target_role: str,
    train_items: set[Any],
    trainval_items: set[Any],
    raw_items: set[Any] | None,
    expected_columns: Iterable[str] | None = None,
) -> dict[str, Any]:
    """Stream a TSV/CSV/BZ2 feature file and compute raw/train/trainval coverage & missingness."""
    sep = _detect_sep(path)
    raw_total_rows = 0
    duplicate_item_rows = 0
    rows_with_any_missing = 0
    rows_unusable = 0
    total_feature_cells = 0
    missing_feature_cells = 0

    present_items: set[Any] = set()
    usable_items: set[Any] = set()
    raw_rows_any_missing = 0
    raw_rows_unusable = 0
    train_rows_any_missing = 0
    train_rows_unusable = 0
    trainval_rows_any_missing = 0
    trainval_rows_unusable = 0

    with _open_text(path) as handle:
        reader = csv.reader(handle, delimiter=sep)
        header = next(reader, [])
        if not header:
            raise ValueError(f"Empty feature file: {path}")
        id_col_name = header[0].strip()
        if expected_columns is not None:
            exp_list = list(expected_columns)
            col_indices = [header.index(col) for col in exp_list]
            feature_names = exp_list
        else:
            col_indices = list(range(1, len(header)))
            feature_names = [h.strip() for h in header[1:]]

        n_features = len(col_indices)
        for row in reader:
            if not row:
                continue
            raw_id = row[0].strip()
            if not raw_id:
                continue
            if dataset == "music4all_onion":
                item_id: Any = raw_id
            else:
                try:
                    item_id = int(raw_id)
                except ValueError:
                    continue

            raw_total_rows += 1
            if item_id in present_items:
                duplicate_item_rows += 1
            present_items.add(item_id)

            row_missing = 0
            row_nonzero = 0
            for idx in col_indices:
                cell = row[idx].strip() if idx < len(row) else ""
                if cell == "":
                    row_missing += 1
                    continue
                try:
                    val = float(cell)
                except ValueError:
                    row_missing += 1
                    continue
                if not math.isfinite(val):
                    row_missing += 1
                elif val != 0.0:
                    row_nonzero += 1

            total_feature_cells += n_features
            missing_feature_cells += row_missing

            any_missing = row_missing > 0
            if kind == "dense":
                # Matches frozen configs/experiment_v03.yaml: valid iff missing_ratio < 0.5
                is_usable = (n_features > 0) and (2 * row_missing < n_features)
            else:
                # Sparse TF-IDF: valid iff at least one finite non-zero entry
                is_usable = row_nonzero > 0

            if any_missing:
                rows_with_any_missing += 1
                if raw_items is not None and item_id in raw_items:
                    raw_rows_any_missing += 1
                if item_id in train_items:
                    train_rows_any_missing += 1
                if item_id in trainval_items:
                    trainval_rows_any_missing += 1

            if is_usable:
                usable_items.add(item_id)
            else:
                rows_unusable += 1
                if raw_items is not None and item_id in raw_items:
                    raw_rows_unusable += 1
                if item_id in train_items:
                    train_rows_unusable += 1
                if item_id in trainval_items:
                    trainval_rows_unusable += 1

    raw_source = "raw_parquet" if raw_items is not None else "not_provided"
    dtype_label = (
        f"Dense float ({n_features}d)" if kind == "dense" else f"Sparse TF-IDF ({n_features}d)"
    )

    raw_missingness = (
        {
            "missing_catalog_items": len(raw_items - present_items),
            "missing_catalog_pct": _pct(len(raw_items - present_items), len(raw_items)),
            "rows_with_any_missing": raw_rows_any_missing,
            "rows_unusable": raw_rows_unusable,
        }
        if raw_items is not None
        else None
    )

    return {
        "dataset": dataset,
        "feature_group": feature_group,
        "file_name": path.name,
        "id_column": id_col_name,
        "n_features": n_features,
        "sample_columns": feature_names[:15],
        "data_type_dim": dtype_label,
        "target_role": target_role,
        "raw_catalog_source": raw_source,
        "file_wide_stats": {
            "total_rows": raw_total_rows,
            "unique_items": len(present_items),
            "usable_items": len(usable_items),
            "duplicate_item_rows": duplicate_item_rows,
            "rows_with_any_missing": rows_with_any_missing,
            "rows_with_any_missing_pct": _pct(rows_with_any_missing, raw_total_rows) or 0.0,
            "rows_unusable": rows_unusable,
            "rows_unusable_pct": _pct(rows_unusable, raw_total_rows) or 0.0,
            "null_cell_rate_pct": _pct(missing_feature_cells, total_feature_cells) or 0.0,
        },
        "coverage_pct": {
            "raw": _coverage_block(present_items, usable_items, raw_items, "raw"),
            "train": _coverage_block(present_items, usable_items, train_items, "train"),
            "trainval": _coverage_block(present_items, usable_items, trainval_items, "trainval"),
        },
        "missingness": {
            "raw": raw_missingness,
            "train": {
                "missing_catalog_items": len(train_items - present_items),
                "missing_catalog_pct": _pct(len(train_items - present_items), len(train_items)),
                "rows_with_any_missing": train_rows_any_missing,
                "rows_unusable": train_rows_unusable,
            },
            "trainval": {
                "missing_catalog_items": len(trainval_items - present_items),
                "missing_catalog_pct": _pct(len(trainval_items - present_items), len(trainval_items)),
                "rows_with_any_missing": trainval_rows_any_missing,
                "rows_unusable": trainval_rows_unusable,
            },
        },
    }


def _scan_artist_file(
    path: Path,
    dataset: str,
    feature_group: str,
    target_role: str,
    train_items: set[Any],
    trainval_items: set[Any],
    raw_items: set[Any] | None,
    chunksize: int = 500_000,
) -> dict[str, Any]:
    """Stream a track->artist table or events.csv to measure artist coverage across catalogs."""
    sep = _detect_sep(path)
    header_df = pd.read_csv(path, sep=sep, nrows=0)
    cols = list(header_df.columns)
    item_col = "item_id" if "item_id" in cols else ("track_id" if "track_id" in cols else ("id" if "id" in cols else None))
    artist_col = "artist_id" if "artist_id" in cols else ("artist" if "artist" in cols else None)
    if item_col is None or artist_col is None:
        raise ValueError(f"Artist file {path} must contain item/track ID and artist columns; found {cols}")

    present_items: set[Any] = set()
    usable_items: set[Any] = set()
    total_rows = 0
    missing_artist_rows = 0

    for chunk in pd.read_csv(
        path,
        sep=sep,
        usecols=[item_col, artist_col],
        dtype={item_col: str, artist_col: str},
        chunksize=chunksize,
    ):
        total_rows += len(chunk)
        raw_ids = chunk[item_col].fillna("").str.strip()
        artists = chunk[artist_col].fillna("").str.strip()
        valid_id_mask = raw_ids.ne("")
        if not valid_id_mask.any():
            continue
        raw_ids = raw_ids[valid_id_mask]
        artists = artists[valid_id_mask]
        missing_artist_rows += int(artists.eq("").sum())

        if dataset == "music4all_onion":
            id_vals = raw_ids.tolist()
        else:
            parsed = pd.to_numeric(raw_ids, errors="coerce")
            ok = parsed.notna()
            id_vals = parsed[ok].astype(np.int64).tolist()
            artists = artists[ok]

        art_list = artists.tolist()
        for iid, aid in zip(id_vals, art_list):
            present_items.add(iid)
            if aid != "":
                usable_items.add(iid)

    raw_source = "raw_parquet" if raw_items is not None else "not_provided"
    dtype_label = "string" if dataset == "music4all_onion" else "int64"
    is_event_table = "user_id" in cols
    measurement_scope = (
        "full_file_metadata_availability (runtime fit-event quota enforced by src/data_loader.py::load_artist_map)"
        if is_event_table
        else "static_track_artist_metadata"
    )
    raw_missingness = (
        {
            "missing_catalog_items": len(raw_items - usable_items),
            "missing_catalog_pct": _pct(len(raw_items - usable_items), len(raw_items)),
        }
        if raw_items is not None
        else None
    )
    return {
        "dataset": dataset,
        "feature_group": feature_group,
        "file_name": path.name,
        "id_column": item_col,
        "n_features": 1,
        "sample_columns": [artist_col],
        "data_type_dim": dtype_label,
        "target_role": target_role,
        "measurement_scope": measurement_scope,
        "raw_catalog_source": raw_source,
        "file_wide_stats": {
            "total_rows": total_rows,
            "unique_items": len(present_items),
            "usable_items": len(usable_items),
            "missing_artist_rows": missing_artist_rows,
            "missing_artist_rows_pct": _pct(missing_artist_rows, total_rows) or 0.0,
        },
        "coverage_pct": {
            "raw": _coverage_block(present_items, usable_items, raw_items, "raw"),
            "train": _coverage_block(present_items, usable_items, train_items, "train"),
            "trainval": _coverage_block(present_items, usable_items, trainval_items, "trainval"),
        },
        "missingness": {
            "raw": raw_missingness,
            "train": {
                "missing_catalog_items": len(train_items - usable_items),
                "missing_catalog_pct": _pct(len(train_items - usable_items), len(train_items)),
            },
            "trainval": {
                "missing_catalog_items": len(trainval_items - usable_items),
                "missing_catalog_pct": _pct(len(trainval_items - usable_items), len(trainval_items)),
            },
        },
    }


def _scan_lfm_user_subgroup_files(
    beyms_csv: Path | None,
    ms_csv: Path | None,
    train_users: int,
    trainval_users: int,
) -> dict[str, Any]:
    """Summarize descriptive-only LFM-BeyMS user subgroup files (beyms.csv / ms.csv)."""
    counts: dict[str, int] = {}
    files: list[str] = []
    for label, path in (("beyms", beyms_csv), ("ms", ms_csv)):
        if path is not None:
            if not path.exists():
                raise FileNotFoundError(f"Missing LFM subgroup file: {path}")
            files.append(path.name)
            df = pd.read_csv(path, usecols=[0])
            counts[label] = int(df.iloc[:, 0].dropna().nunique())
    total_labeled = sum(counts.values())
    return {
        "dataset": "lfm_beyms",
        "feature_group": "beyms.csv / ms.csv (descriptive user labels)",
        "file_name": ", ".join(files),
        "n_features": 1,
        "sample_columns": list(counts.keys()),
        "data_type_dim": "Categorical (user-level)",
        "target_role": "Descriptive subgroup analysis only (excluded from training/ranking)",
        "measurement_scope": "user_level_descriptive_labels",
        "file_wide_stats": {"labeled_users_by_group": counts, "total_labeled_users": total_labeled},
        "coverage_pct": {
            "raw": None,
            "train": {"catalog": "train_users", "catalog_users": train_users, "labeled_users_file_total": total_labeled},
            "trainval": {"catalog": "trainval_users", "catalog_users": trainval_users, "labeled_users_file_total": total_labeled},
        },
        "missingness": {"raw": None, "train": None, "trainval": None},
    }


def _core_splits_row(
    dataset: str,
    train_cat: dict[str, Any],
    trainval_cat: dict[str, Any],
    raw_cat: dict[str, Any] | None,
    target_role: str,
) -> dict[str, Any]:
    dtype_str = ", ".join(train_cat["dtypes"][c] for c in train_cat["columns"])
    raw_cov = (
        {
            "catalog": "raw",
            "catalog_items": raw_cat["unique_items"],
            "present_items": raw_cat["unique_items"],
            "usable_items": raw_cat["unique_items"],
            "present_coverage_pct": 100.0 if raw_cat["unique_items"] > 0 else None,
            "usable_coverage_pct": 100.0 if raw_cat["unique_items"] > 0 else None,
            "missing_items": 0,
            "missing_pct": 0.0,
        }
        if raw_cat is not None
        else None
    )
    return {
        "dataset": dataset,
        "feature_group": ", ".join(train_cat["columns"]),
        "file_name": f"train_{dataset}.parquet / trainval_{dataset}.parquet",
        "n_features": len(train_cat["columns"]),
        "sample_columns": train_cat["columns"],
        "data_type_dim": dtype_str,
        "target_role": target_role,
        "coverage_pct": {
            "raw": raw_cov,
            "train": {
                "catalog": "train",
                "catalog_items": train_cat["unique_items"],
                "present_items": train_cat["unique_items"],
                "usable_items": train_cat["unique_items"],
                "present_coverage_pct": 100.0 if train_cat["unique_items"] > 0 else None,
                "usable_coverage_pct": 100.0 if train_cat["unique_items"] > 0 else None,
                "missing_items": 0,
                "missing_pct": 0.0,
            },
            "trainval": {
                "catalog": "trainval",
                "catalog_items": trainval_cat["unique_items"],
                "present_items": trainval_cat["unique_items"],
                "usable_items": trainval_cat["unique_items"],
                "present_coverage_pct": 100.0 if trainval_cat["unique_items"] > 0 else None,
                "usable_coverage_pct": 100.0 if trainval_cat["unique_items"] > 0 else None,
                "missing_items": 0,
                "missing_pct": 0.0,
            },
        },
        "missingness": {
            "raw": (
                {
                    "total_rows": raw_cat["total_rows"],
                    "null_counts": raw_cat["null_counts"],
                    "null_cell_rate_pct": raw_cat["null_cell_rate_pct"],
                }
                if raw_cat is not None
                else None
            ),
            "train": {
                "total_rows": train_cat["total_rows"],
                "unique_users": train_cat["unique_users"],
                "unique_items": train_cat["unique_items"],
                "null_counts": train_cat["null_counts"],
                "null_cell_rate_pct": train_cat["null_cell_rate_pct"],
            },
            "trainval": {
                "total_rows": trainval_cat["total_rows"],
                "unique_users": trainval_cat["unique_users"],
                "unique_items": trainval_cat["unique_items"],
                "null_counts": trainval_cat["null_counts"],
                "null_cell_rate_pct": trainval_cat["null_cell_rate_pct"],
            },
        },
    }


def build_feature_inventory(
    *,
    m4a_splits_dir: Path | None = None,
    m4a_content_dir: Path | None = None,
    m4a_artist_file: Path | None = None,
    m4a_raw_parquet: Path | None = None,
    lfm_splits_dir: Path | None = None,
    lfm_acoustic_tsv: Path | None = None,
    lfm_events_csv: Path | None = None,
    lfm_beyms_csv: Path | None = None,
    lfm_ms_csv: Path | None = None,
    lfm_raw_parquet: Path | None = None,
    yambda_splits_dir: Path | None = None,
    yambda_raw_parquet: Path | None = None,
) -> dict[str, Any]:
    """Build the unified three-dataset feature inventory matching IEEE TABLE III."""
    rows: list[dict[str, Any]] = []
    datasets_included: list[str] = []

    if m4a_splits_dir is not None:
        datasets_included.append("music4all_onion")
        train_cat = _scan_parquet_catalog(m4a_splits_dir / "train_music4all_onion.parquet", "music4all_onion")
        trainval_cat = _scan_parquet_catalog(m4a_splits_dir / "trainval_music4all_onion.parquet", "music4all_onion")
        raw_cat = _scan_parquet_catalog(m4a_raw_parquet, "music4all_onion") if m4a_raw_parquet else None
        raw_items = raw_cat["item_set"] if raw_cat else None

        rows.append(_core_splits_row("music4all_onion", train_cat, trainval_cat, raw_cat, "Core splits (RQ1--RQ4)"))
        if m4a_artist_file is not None:
            rows.append(
                _scan_artist_file(
                    m4a_artist_file,
                    "music4all_onion",
                    f"{m4a_artist_file.name} (artist_id)",
                    "Fit-only tau_u, H_u (RQ2), KB",
                    train_cat["item_set"],
                    trainval_cat["item_set"],
                    raw_items,
                )
            )
        if m4a_content_dir is not None:
            for fname, label, kind, role in M4A_CONTENT_SPECS:
                fpath = m4a_content_dir / fname
                if fpath.exists():
                    rows.append(
                        _scan_tabular_feature_file(
                            fpath,
                            "music4all_onion",
                            label,
                            kind,
                            role,
                            train_cat["item_set"],
                            trainval_cat["item_set"],
                            raw_items,
                        )
                    )

    if lfm_splits_dir is not None:
        datasets_included.append("lfm_beyms")
        train_cat = _scan_parquet_catalog(lfm_splits_dir / "train_lfm_beyms.parquet", "lfm_beyms")
        trainval_cat = _scan_parquet_catalog(lfm_splits_dir / "trainval_lfm_beyms.parquet", "lfm_beyms")
        raw_cat = _scan_parquet_catalog(lfm_raw_parquet, "lfm_beyms") if lfm_raw_parquet else None
        raw_items = raw_cat["item_set"] if raw_cat else None

        rows.append(_core_splits_row("lfm_beyms", train_cat, trainval_cat, raw_cat, "Core splits (RQ1--RQ4)"))
        if lfm_events_csv is not None:
            rows.append(
                _scan_artist_file(
                    lfm_events_csv,
                    "lfm_beyms",
                    f"{lfm_events_csv.name} (track_id->artist_id)",
                    "Fit-only tau_u, H_u (RQ2), KB",
                    train_cat["item_set"],
                    trainval_cat["item_set"],
                    raw_items,
                )
            )
        if lfm_acoustic_tsv is not None:
            rows.append(
                _scan_tabular_feature_file(
                    lfm_acoustic_tsv,
                    "lfm_beyms",
                    f"{lfm_acoustic_tsv.name} (11)",
                    "dense",
                    "Dense content (RQ3), KB mood/tempo",
                    train_cat["item_set"],
                    trainval_cat["item_set"],
                    raw_items,
                    expected_columns=LFM_ACOUSTIC_FEATURES,
                )
            )
        if lfm_beyms_csv is not None or lfm_ms_csv is not None:
            rows.append(
                _scan_lfm_user_subgroup_files(
                    lfm_beyms_csv,
                    lfm_ms_csv,
                    train_cat["unique_users"],
                    trainval_cat["unique_users"],
                )
            )

    if yambda_splits_dir is not None:
        datasets_included.append("yambda")
        train_cat = _scan_parquet_catalog(yambda_splits_dir / "train_yambda.parquet", "yambda")
        trainval_cat = _scan_parquet_catalog(yambda_splits_dir / "trainval_yambda.parquet", "yambda")
        raw_cat = _scan_parquet_catalog(yambda_raw_parquet, "yambda") if yambda_raw_parquet else None
        rows.append(
            _core_splits_row(
                "yambda",
                train_cat,
                trainval_cat,
                raw_cat,
                "RQ1, RQ4, Universal Taste, Multi-Engine",
            )
        )

    if not datasets_included:
        raise ValueError("Provide at least one dataset splits directory (--m4a-splits-dir, --lfm-splits-dir, or --yambda-splits-dir)")

    return {
        "schema_version": SCHEMA_VERSION,
        "generated_at_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "table_iii_columns": list(TABLE_III_COLUMNS),
        "datasets_included": datasets_included,
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--m4a-splits-dir", type=Path)
    parser.add_argument("--m4a-content-dir", type=Path)
    parser.add_argument("--m4a-artist-file", type=Path)
    parser.add_argument("--m4a-raw-parquet", type=Path)
    parser.add_argument("--lfm-splits-dir", type=Path)
    parser.add_argument("--lfm-acoustic-tsv", type=Path)
    parser.add_argument("--lfm-events-csv", type=Path)
    parser.add_argument("--lfm-beyms-csv", type=Path)
    parser.add_argument("--lfm-ms-csv", type=Path)
    parser.add_argument("--lfm-raw-parquet", type=Path)
    parser.add_argument("--yambda-splits-dir", type=Path)
    parser.add_argument("--yambda-raw-parquet", type=Path)
    parser.add_argument("--output-json", type=Path, help="Destination JSON path (exclusive create unless --overwrite)")
    parser.add_argument("--overwrite", action="store_true", help="Allow overwriting an existing --output-json file")
    args = parser.parse_args(argv)

    inventory = build_feature_inventory(
        m4a_splits_dir=args.m4a_splits_dir,
        m4a_content_dir=args.m4a_content_dir,
        m4a_artist_file=args.m4a_artist_file,
        m4a_raw_parquet=args.m4a_raw_parquet,
        lfm_splits_dir=args.lfm_splits_dir,
        lfm_acoustic_tsv=args.lfm_acoustic_tsv,
        lfm_events_csv=args.lfm_events_csv,
        lfm_beyms_csv=args.lfm_beyms_csv,
        lfm_ms_csv=args.lfm_ms_csv,
        lfm_raw_parquet=args.lfm_raw_parquet,
        yambda_splits_dir=args.yambda_splits_dir,
        yambda_raw_parquet=args.yambda_raw_parquet,
    )

    if args.output_json is not None:
        args.output_json.parent.mkdir(parents=True, exist_ok=True)
        mode = "w" if args.overwrite else "x"
        with args.output_json.open(mode, encoding="utf-8") as fh:
            json.dump(inventory, fh, indent=2, ensure_ascii=False, allow_nan=False)
            fh.write("\n")
    else:
        print(json.dumps(inventory, indent=2, ensure_ascii=False, allow_nan=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
