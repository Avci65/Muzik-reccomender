"""Memory-safe Parquet split loader and fit-only content/artist loaders for I2RS v0.3."""

from __future__ import annotations

import bz2
import csv
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Sequence

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
import scipy.sparse as sp

from src.models.taste import build_fit_item_artist_map

DATASET_SUFFIXES: dict[str, str] = {
    "music4all_onion": "music4all_onion",
    "lfm_beyms": "lfm_beyms",
    "yambda": "yambda",
}

LFM_ACOUSTIC_COLUMNS: tuple[str, ...] = (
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


@dataclass
class LoadedSplitPair:
    """Container for a fit/eval split pair with fit-only canonical indices."""

    dataset: str
    stage: str
    fit_split_name: str
    eval_split_name: str
    fit_parquet_path: Path
    eval_parquet_path: Path
    n_fit_users: int
    n_fit_items: int
    fit_events: int
    fit_unique_pairs: int
    canonical_user_ids: np.ndarray
    canonical_item_ids: np.ndarray
    user_id_to_idx: dict[int, int]
    item_id_to_idx: dict[Any, int]
    fit_play_counts: sp.csr_matrix
    item_unique_listeners: np.ndarray
    eval_ground_truth: dict[int, set[int]]
    eval_raw_users: int
    eval_raw_events: int
    eval_dropped_cold_rows: int


def _decode_item_column(col: pa.Array | pa.ChunkedArray, is_string_item: bool) -> np.ndarray:
    """Decode item_id values strictly from the given row slice (never global Arrow dictionary)."""
    if pa.types.is_dictionary(col.type):
        col = pc.dictionary_decode(col)
    if col.null_count:
        raise ValueError("item_id column contains null values")
    if is_string_item:
        return np.asarray(col.to_pylist(), dtype=object)
    return col.to_numpy(zero_copy_only=False).astype(np.int64, copy=False)


def _decode_user_column(col: pa.Array | pa.ChunkedArray) -> np.ndarray:
    if col.null_count:
        raise ValueError("user_id column contains null values")
    return col.to_numpy(zero_copy_only=False).astype(np.int64, copy=False)


def _map_sorted_int64(values: np.ndarray, sorted_keys: np.ndarray) -> np.ndarray:
    """Map int64 values to indices in sorted_keys, or -1 if absent."""
    if values.size == 0:
        return np.empty(0, dtype=np.int64)
    if sorted_keys.size == 0:
        return np.full(values.shape, -1, dtype=np.int64)
    pos = np.searchsorted(sorted_keys, values)
    in_bounds = pos < sorted_keys.size
    safe_pos = np.where(in_bounds, pos, 0)
    matched = in_bounds & (sorted_keys[safe_pos] == values)
    return np.where(matched, pos, -1).astype(np.int64, copy=False)


def load_split_pair(
    splits_dir: str | Path,
    dataset: str,
    stage: str,
    batch_size: int = 250_000,
) -> LoadedSplitPair:
    """Load a v2 split pair ('val' -> train/val, 'final' -> trainval/test_final).

    Canonical user/item catalogues are built strictly from decoded fit rows ONLY
    (never from Arrow dictionary value tables).
    """
    if dataset not in DATASET_SUFFIXES:
        raise ValueError(f"Unsupported dataset {dataset!r}; expected one of {tuple(DATASET_SUFFIXES)}")
    if stage not in ("val", "final"):
        raise ValueError(f"stage must be 'val' or 'final', got {stage!r}")
    if batch_size <= 0:
        raise ValueError(f"batch_size must be positive, got {batch_size}")

    suffix = DATASET_SUFFIXES[dataset]
    fit_split_name, eval_split_name = ("train", "val") if stage == "val" else ("trainval", "test_final")
    base_dir = Path(splits_dir)
    fit_path = base_dir / f"{fit_split_name}_{suffix}.parquet"
    eval_path = base_dir / f"{eval_split_name}_{suffix}.parquet"
    if not fit_path.exists():
        raise FileNotFoundError(f"Missing fit split parquet: {fit_path}")
    if not eval_path.exists():
        raise FileNotFoundError(f"Missing eval split parquet: {eval_path}")

    is_string_item = dataset == "music4all_onion"

    # Pass 1: discover fit users and fit items strictly from decoded fit rows.
    fit_pf = pq.ParquetFile(fit_path)
    fit_user_set: set[int] = set()
    fit_item_set: set[Any] = set()
    fit_events = 0

    for batch in fit_pf.iter_batches(batch_size=batch_size, columns=["user_id", "item_id"]):
        if not batch.num_rows:
            continue
        fit_events += int(batch.num_rows)
        u_arr = _decode_user_column(batch.column(0))
        i_arr = _decode_item_column(batch.column(1), is_string_item=is_string_item)
        fit_user_set.update(np.unique(u_arr).tolist())
        fit_item_set.update(np.unique(i_arr).tolist())

    if not fit_user_set or not fit_item_set:
        raise ValueError(f"Fit split {fit_path} is empty")

    canonical_user_ids = np.array(sorted(fit_user_set), dtype=np.int64)
    user_id_to_idx = {int(u): idx for idx, u in enumerate(canonical_user_ids.tolist())}

    if is_string_item:
        canonical_item_ids = np.array(sorted(str(x) for x in fit_item_set), dtype=object)
        item_index = pd.Index(canonical_item_ids, dtype=object)
        item_id_to_idx: dict[Any, int] = {
            str(item): idx for idx, item in enumerate(canonical_item_ids.tolist())
        }
    else:
        canonical_item_ids = np.array(sorted(int(x) for x in fit_item_set), dtype=np.int64)
        item_index = None
        item_id_to_idx = {int(item): idx for idx, item in enumerate(canonical_item_ids.tolist())}

    n_fit_users = int(canonical_user_ids.size)
    n_fit_items = int(canonical_item_ids.size)
    if n_fit_users >= 2**32 or n_fit_items >= 2**32:
        raise ValueError("Catalogue exceeds 32-bit pair-packing bounds")

    # Pass 2: stream fit rows into a summed float32 CSR matrix without materializing dense U x I.
    fit_csr = sp.csr_matrix((n_fit_users, n_fit_items), dtype=np.float32)
    chunk_keys: list[np.ndarray] = []
    chunk_counts: list[np.ndarray] = []
    buffered_pairs = 0

    def _flush_fit_chunks(current_csr: sp.csr_matrix) -> sp.csr_matrix:
        if not chunk_keys:
            return current_csr
        all_keys = np.concatenate(chunk_keys)
        all_counts = np.concatenate(chunk_counts)
        chunk_keys.clear()
        chunk_counts.clear()
        u_idx = (all_keys >> 32).astype(np.int64, copy=False)
        i_idx = (all_keys & 0xFFFFFFFF).astype(np.int64, copy=False)
        part = sp.csr_matrix(
            (all_counts.astype(np.float32, copy=False), (u_idx, i_idx)),
            shape=(n_fit_users, n_fit_items),
            dtype=np.float32,
        )
        part.sum_duplicates()
        merged = (current_csr + part).tocsr()
        merged.sum_duplicates()
        return merged

    for batch in fit_pf.iter_batches(batch_size=batch_size, columns=["user_id", "item_id"]):
        if not batch.num_rows:
            continue
        u_arr = _decode_user_column(batch.column(0))
        i_arr = _decode_item_column(batch.column(1), is_string_item=is_string_item)
        u_idx = _map_sorted_int64(u_arr, canonical_user_ids)
        if is_string_item:
            assert item_index is not None
            i_idx = item_index.get_indexer(i_arr).astype(np.int64, copy=False)
        else:
            i_idx = _map_sorted_int64(i_arr, canonical_item_ids)
        if np.any(u_idx < 0) or np.any(i_idx < 0):
            raise RuntimeError("Internal fit mapping failure")
        packed = (u_idx.astype(np.uint64) << 32) | i_idx.astype(np.uint64)
        uniq_k, uniq_c = np.unique(packed, return_counts=True)
        chunk_keys.append(uniq_k)
        chunk_counts.append(uniq_c)
        buffered_pairs += int(uniq_k.size)
        if buffered_pairs >= 4_000_000:
            fit_csr = _flush_fit_chunks(fit_csr)
            buffered_pairs = 0

    fit_csr = _flush_fit_chunks(fit_csr)
    fit_csr.eliminate_zeros()
    fit_csr.sort_indices()
    item_unique_listeners = np.diff(fit_csr.tocsc().indptr).astype(np.int64, copy=False)

    # Pass 3: stream eval rows and filter to fit users & fit items only.
    eval_pf = pq.ParquetFile(eval_path)
    eval_ground_truth: dict[int, set[int]] = {}
    raw_eval_users_set: set[int] = set()
    eval_raw_events = 0
    eval_dropped_cold_rows = 0

    for batch in eval_pf.iter_batches(batch_size=batch_size, columns=["user_id", "item_id"]):
        if not batch.num_rows:
            continue
        eval_raw_events += int(batch.num_rows)
        u_arr = _decode_user_column(batch.column(0))
        i_arr = _decode_item_column(batch.column(1), is_string_item=is_string_item)
        raw_eval_users_set.update(np.unique(u_arr).tolist())

        u_idx = _map_sorted_int64(u_arr, canonical_user_ids)
        if is_string_item:
            assert item_index is not None
            i_idx = item_index.get_indexer(i_arr).astype(np.int64, copy=False)
        else:
            i_idx = _map_sorted_int64(i_arr, canonical_item_ids)

        warm_mask = (u_idx >= 0) & (i_idx >= 0)
        eval_dropped_cold_rows += int(batch.num_rows - np.count_nonzero(warm_mask))
        if not np.any(warm_mask):
            continue

        warm_pairs = np.unique(
            (u_idx[warm_mask].astype(np.uint64) << 32) | i_idx[warm_mask].astype(np.uint64)
        )
        wu = (warm_pairs >> 32).astype(np.int64, copy=False)
        wi = (warm_pairs & 0xFFFFFFFF).astype(np.int64, copy=False)
        splits = np.flatnonzero(np.r_[True, wu[1:] != wu[:-1], True])
        for s_pos, e_pos in zip(splits[:-1], splits[1:]):
            uid = int(wu[s_pos])
            items_u = wi[s_pos:e_pos].tolist()
            bucket = eval_ground_truth.get(uid)
            if bucket is None:
                eval_ground_truth[uid] = set(items_u)
            else:
                bucket.update(items_u)

    return LoadedSplitPair(
        dataset=dataset,
        stage=stage,
        fit_split_name=fit_split_name,
        eval_split_name=eval_split_name,
        fit_parquet_path=fit_path,
        eval_parquet_path=eval_path,
        n_fit_users=n_fit_users,
        n_fit_items=n_fit_items,
        fit_events=fit_events,
        fit_unique_pairs=int(fit_csr.nnz),
        canonical_user_ids=canonical_user_ids,
        canonical_item_ids=canonical_item_ids,
        user_id_to_idx=user_id_to_idx,
        item_id_to_idx=item_id_to_idx,
        fit_play_counts=fit_csr,
        item_unique_listeners=item_unique_listeners,
        eval_ground_truth=eval_ground_truth,
        eval_raw_users=len(raw_eval_users_set),
        eval_raw_events=eval_raw_events,
        eval_dropped_cold_rows=eval_dropped_cold_rows,
    )


def load_lfm_acoustic_features(
    tsv_path: str | Path,
    item_id_to_idx: dict[int, int],
    feature_cols: Sequence[str] = LFM_ACOUSTIC_COLUMNS,
    chunksize: int = 200_000,
) -> tuple[np.ndarray, np.ndarray]:
    """Load 11 Spotify acoustic features aligned strictly to fit item indices."""
    path = Path(tsv_path)
    if not path.exists():
        raise FileNotFoundError(f"Missing LFM acoustic features TSV: {path}")

    n_items = len(item_id_to_idx)
    cols = list(feature_cols)
    features = np.full((n_items, len(cols)), np.nan, dtype=np.float64)
    present = np.zeros(n_items, dtype=bool)
    usecols = ["track_id", *cols]

    for chunk in pd.read_csv(path, sep="\t", usecols=usecols, chunksize=chunksize):
        mapped = chunk["track_id"].map(item_id_to_idx)
        keep = mapped.notna()
        if not keep.any():
            continue
        sub = chunk.loc[keep, cols].apply(pd.to_numeric, errors="coerce").to_numpy(dtype=np.float64)
        idx = mapped.loc[keep].to_numpy(dtype=np.int64)
        # Keep deterministic first occurrence if file ever repeats a track_id.
        unseen = ~present[idx]
        if np.any(unseen):
            u_idx = idx[unseen]
            features[u_idx] = sub[unseen]
            present[u_idx] = True

    return features, present


def load_music4all_dense_tsv_bz2(
    path: str | Path,
    item_id_to_idx: dict[str, int],
) -> tuple[np.ndarray, np.ndarray]:
    """Stream a Music4All dense feature .tsv.bz2 file aligned to fit item indices."""
    src = Path(path)
    if not src.exists():
        raise FileNotFoundError(f"Missing Music4All feature file: {src}")

    n_items = len(item_id_to_idx)
    present = np.zeros(n_items, dtype=bool)
    features: np.ndarray | None = None
    n_features = 0

    with bz2.open(src, "rt", encoding="utf-8-sig", newline="") as fh:
        reader = csv.reader(fh, delimiter="\t")
        header = next(reader, [])
        if not header or header[0] != "id":
            raise ValueError(f"Music4All feature file {src} must have an 'id' first column")
        n_features = len(header) - 1
        features = np.full((n_items, n_features), np.nan, dtype=np.float64)
        for fields in reader:
            if not fields or fields[0] not in item_id_to_idx:
                continue
            item_idx = item_id_to_idx[fields[0]]
            if present[item_idx]:
                raise ValueError(f"Duplicate Music4All feature item ID: {fields[0]!r}")
            if len(fields) != n_features + 1:
                raise ValueError(f"Wrong column count on line {reader.line_num} in {src}")
            vals = np.fromiter(
                (float(cell) if cell else np.nan for cell in fields[1:]),
                dtype=np.float64,
                count=n_features,
            )
            features[item_idx] = vals
            present[item_idx] = True

    assert features is not None
    return features, present


_FIT_EVENT_DTYPE = np.dtype([("u", np.uint32), ("i", np.uint32), ("t", np.int64)])


def build_fit_event_quotas(
    loaded: LoadedSplitPair,
    with_timestamp: bool,
    batch_size: int = 250_000,
) -> tuple[np.ndarray, np.ndarray]:
    """Build sorted fit-event keys and exact multiplicity quotas from the active fit split."""
    if not with_timestamp:
        coo = loaded.fit_play_counts.tocoo()
        keys = (coo.row.astype(np.uint64) << 32) | coo.col.astype(np.uint64)
        order = np.argsort(keys)
        return keys[order], np.rint(coo.data[order]).astype(np.int64)

    pf = pq.ParquetFile(loaded.fit_parquet_path)
    if "timestamp" not in pf.schema_arrow.names:
        return build_fit_event_quotas(loaded, with_timestamp=False, batch_size=batch_size)

    is_string_item = loaded.dataset == "music4all_onion"
    item_index = pd.Index(loaded.canonical_item_ids, dtype=object) if is_string_item else None
    chunks: list[np.ndarray] = []

    for batch in pf.iter_batches(batch_size=batch_size, columns=["user_id", "item_id", "timestamp"]):
        if not batch.num_rows:
            continue
        u_arr = _decode_user_column(batch.column(0))
        i_arr = _decode_item_column(batch.column(1), is_string_item=is_string_item)
        t_arr = batch.column(2).to_numpy(zero_copy_only=False).astype(np.int64, copy=False)
        u_idx = _map_sorted_int64(u_arr, loaded.canonical_user_ids)
        if is_string_item:
            assert item_index is not None
            i_idx = item_index.get_indexer(i_arr).astype(np.int64, copy=False)
        else:
            i_idx = _map_sorted_int64(i_arr, loaded.canonical_item_ids)
        rec = np.empty(batch.num_rows, dtype=_FIT_EVENT_DTYPE)
        rec["u"] = u_idx.astype(np.uint32, copy=False)
        rec["i"] = i_idx.astype(np.uint32, copy=False)
        rec["t"] = t_arr
        chunks.append(rec)

    if not chunks:
        return np.empty(0, dtype=_FIT_EVENT_DTYPE), np.empty(0, dtype=np.int64)
    all_rec = np.concatenate(chunks) if len(chunks) > 1 else chunks[0]
    unique_events, counts = np.unique(all_rec, return_counts=True)
    return unique_events, counts.astype(np.int64, copy=False)


def _load_fit_source_row_ids(fit_parquet_path: Path, batch_size: int = 250_000) -> set[int]:
    pf = pq.ParquetFile(fit_parquet_path)
    out: set[int] = set()
    for batch in pf.iter_batches(batch_size=batch_size, columns=["source_row_id"]):
        if not batch.num_rows:
            continue
        arr = batch.column(0).to_numpy(zero_copy_only=False).astype(np.int64, copy=False)
        out.update(arr.tolist())
    return out


_INT_ARTIST_RE = re.compile(r"^-?\d+$")


def _normalize_artist_value(val: Any) -> Any:
    if pd.isna(val):
        return None
    if isinstance(val, (bool, np.bool_)):
        return str(val)
    if isinstance(val, (int, np.integer)):
        return int(val)
    if isinstance(val, (float, np.floating)):
        fval = float(val)
        return int(fval) if fval.is_integer() else fval
    if isinstance(val, str):
        stripped = val.strip()
        if not stripped:
            return None
        if _INT_ARTIST_RE.match(stripped):
            return int(stripped)
        return stripped
    return val


def load_artist_map(
    artist_file: str | Path,
    loaded: LoadedSplitPair,
    sep: str | None = None,
    chunksize: int = 500_000,
) -> tuple[np.ndarray, int, int]:
    """Load track->artist mapping strictly respecting fit-only boundaries.

    Precedence for event tables (when 'user_id' is present):
      1. If 'source_row_id' exists in both the fit Parquet schema and CSV header,
         filter strictly to exact fit source_row_id values.
      2. Otherwise, aggregate matched fit keys ((u, i, ts) or (u, i)) across the
         entire file in an order-independent pass:
           - Unambiguous single artist on a key: contribute min(valid_rows, fit_quota).
           - Ambiguous (>1 distinct artist) AND csv_count > fit_quota: exclude key (0 votes)
             so held-out rows colliding on a key/timestamp can never steal the fit vote.
           - Ambiguous AND csv_count <= fit_quota: contribute observed counts.
    Static metadata tables (no 'user_id' column) are filtered strictly to fit items.
    """
    path = Path(artist_file)
    if not path.exists():
        raise FileNotFoundError(f"Missing artist source file: {path}")

    if sep is None:
        sep = "\t" if str(path).endswith((".tsv", ".tsv.bz2")) else ","

    header_df = pd.read_csv(path, sep=sep, nrows=0)
    cols = set(header_df.columns)
    item_col = next((c for c in ("item_id", "track_id", "id") if c in cols), None)
    artist_col = next((c for c in ("artist_id", "artist") if c in cols), None)
    if item_col is None or artist_col is None:
        raise ValueError(
            f"Artist file {path} must contain item column in ('item_id', 'track_id', 'id') "
            f"and artist column in ('artist_id', 'artist'); found {sorted(cols)}"
        )

    fit_schema_cols = set(pq.ParquetFile(loaded.fit_parquet_path).schema_arrow.names)
    use_source_row_id = ("source_row_id" in cols) and ("source_row_id" in fit_schema_cols)
    has_user_events = "user_id" in cols
    has_ts = "timestamp" in cols

    usecols = [item_col, artist_col]
    if use_source_row_id:
        usecols.append("source_row_id")
    elif has_user_events:
        usecols.append("user_id")
        if has_ts:
            usecols.append("timestamp")

    # Mode 1: Exact source_row_id join OR static metadata (no user_id)
    if use_source_row_id or not has_user_events:
        fit_source_ids = (
            _load_fit_source_row_ids(loaded.fit_parquet_path) if use_source_row_id else None
        )
        filtered_frames: list[pd.DataFrame] = []
        for chunk in pd.read_csv(
            path, sep=sep, usecols=usecols, dtype={artist_col: str}, chunksize=chunksize
        ):
            chunk = chunk.dropna(subset=[item_col, artist_col])
            if chunk.empty:
                continue
            if fit_source_ids is not None:
                sids = pd.to_numeric(chunk["source_row_id"], errors="coerce")
                chunk = chunk.loc[sids.notna() & sids.isin(fit_source_ids)]
                if chunk.empty:
                    continue
            if loaded.dataset == "music4all_onion":
                item_keys = chunk[item_col].astype(str)
            else:
                item_keys = pd.to_numeric(chunk[item_col], errors="coerce")
                chunk = chunk.loc[item_keys.notna()].copy()
                item_keys = item_keys.loc[item_keys.notna()].astype(np.int64)
            item_idx_series = item_keys.map(loaded.item_id_to_idx)
            keep = item_idx_series.notna()
            if not keep.any():
                continue
            sub = chunk.loc[keep].copy()
            sub["item_id"] = item_keys.loc[keep]
            sub["artist_id"] = sub[artist_col].map(_normalize_artist_value)
            sub = sub.dropna(subset=["artist_id"])
            if not sub.empty:
                filtered_frames.append(sub[["item_id", "artist_id"]])

        if filtered_frames:
            fit_events_df = pd.concat(filtered_frames, ignore_index=True)
            idx_to_artist = build_fit_item_artist_map(fit_events_df, loaded.item_id_to_idx)
        else:
            idx_to_artist = {}
    else:
        # Mode 2: Order-independent matched-fit-key aggregation
        fit_keys, fit_quotas = build_fit_event_quotas(loaded, with_timestamp=has_ts)
        use_ts_quotas = fit_keys.dtype == _FIT_EVENT_DTYPE
        n_fit_keys = len(fit_keys)

        csv_count = np.zeros(n_fit_keys, dtype=np.int64)
        first_artist = np.full(n_fit_keys, None, dtype=object)
        first_count = np.zeros(n_fit_keys, dtype=np.int64)
        ambiguous_keys: dict[int, dict[Any, int]] = {}

        if n_fit_keys > 0:
            key_item_indices = (
                fit_keys["i"].astype(np.int64, copy=False)
                if use_ts_quotas
                else (fit_keys & 0xFFFFFFFF).astype(np.int64, copy=False)
            )
            for chunk in pd.read_csv(
                path, sep=sep, usecols=usecols, dtype={artist_col: str}, chunksize=chunksize
            ):
                chunk = chunk.dropna(subset=[item_col, "user_id"])
                if chunk.empty:
                    continue
                if loaded.dataset == "music4all_onion":
                    item_keys = chunk[item_col].astype(str)
                else:
                    item_keys = pd.to_numeric(chunk[item_col], errors="coerce")
                    chunk = chunk.loc[item_keys.notna()].copy()
                    item_keys = item_keys.loc[item_keys.notna()].astype(np.int64)
                item_idx_series = item_keys.map(loaded.item_id_to_idx)
                u_vals = pd.to_numeric(chunk["user_id"], errors="coerce")
                u_idx_series = u_vals.map(loaded.user_id_to_idx)
                keep_ui = item_idx_series.notna() & u_idx_series.notna()
                if not keep_ui.any():
                    continue

                sub = chunk.loc[keep_ui].copy()
                u_arr = u_idx_series.loc[keep_ui].to_numpy(dtype=np.int64)
                i_arr = item_idx_series.loc[keep_ui].to_numpy(dtype=np.int64)

                if use_ts_quotas:
                    ts_vals = pd.to_numeric(sub["timestamp"], errors="coerce")
                    ts_keep = ts_vals.notna()
                    if not ts_keep.any():
                        continue
                    sub = sub.loc[ts_keep]
                    u_arr = u_arr[ts_keep.to_numpy()]
                    i_arr = i_arr[ts_keep.to_numpy()]
                    t_arr = ts_vals.loc[ts_keep].to_numpy(dtype=np.int64)
                    q_keys = np.empty(len(sub), dtype=_FIT_EVENT_DTYPE)
                    q_keys["u"] = u_arr.astype(np.uint32, copy=False)
                    q_keys["i"] = i_arr.astype(np.uint32, copy=False)
                    q_keys["t"] = t_arr
                else:
                    q_keys = (u_arr.astype(np.uint64) << 32) | i_arr.astype(np.uint64)

                pos = np.searchsorted(fit_keys, q_keys)
                in_bounds = pos < n_fit_keys
                safe_pos = np.where(in_bounds, pos, 0)
                matched = in_bounds & (fit_keys[safe_pos] == q_keys)
                if not np.any(matched):
                    continue

                matched_pos = pos[matched]
                csv_count += np.bincount(matched_pos, minlength=n_fit_keys)

                raw_artists = sub[artist_col].to_numpy()[matched]
                for p_int, raw_art in zip(matched_pos.tolist(), raw_artists.tolist()):
                    if pd.isna(raw_art):
                        continue
                    art = _normalize_artist_value(raw_art)
                    if art is None:
                        continue
                    if p_int in ambiguous_keys:
                        ambiguous_keys[p_int][art] = ambiguous_keys[p_int].get(art, 0) + 1
                    elif first_artist[p_int] is None:
                        first_artist[p_int] = art
                        first_count[p_int] = 1
                    elif first_artist[p_int] == art:
                        first_count[p_int] += 1
                    else:
                        ambiguous_keys[p_int] = {
                            first_artist[p_int]: int(first_count[p_int]),
                            art: 1,
                        }

        item_artist_votes: dict[int, dict[Any, int]] = {}
        for p_int in np.flatnonzero(csv_count > 0).tolist():
            quota = int(fit_quotas[p_int])
            item_idx = int(key_item_indices[p_int])
            if p_int in ambiguous_keys:
                if int(csv_count[p_int]) > quota:
                    # Colliding held-out + fit rows with conflicting artists: exclude key completely.
                    continue
                bucket = item_artist_votes.setdefault(item_idx, {})
                for art, cnt in ambiguous_keys[p_int].items():
                    bucket[art] = bucket.get(art, 0) + int(cnt)
            elif first_artist[p_int] is not None:
                votes = min(int(first_count[p_int]), quota)
                if votes > 0:
                    art = first_artist[p_int]
                    bucket = item_artist_votes.setdefault(item_idx, {})
                    bucket[art] = bucket.get(art, 0) + votes

        idx_to_artist = {
            item_idx: min(
                counts.items(),
                key=lambda kv: (-kv[1], isinstance(kv[0], str), kv[0]),
            )[0]
            for item_idx, counts in item_artist_votes.items()
            if counts
        }

    item_artist_ids = np.full(loaded.n_fit_items, None, dtype=object)
    for item_idx, artist_id in idx_to_artist.items():
        item_artist_ids[int(item_idx)] = artist_id

    missing_mask = pd.isna(item_artist_ids)
    missing_artist_items = int(np.count_nonzero(missing_mask))
    if missing_artist_items > 0:
        item_event_totals = np.asarray(loaded.fit_play_counts.sum(axis=0)).ravel()
        missing_artist_events = int(np.sum(item_event_totals[missing_mask]))
    else:
        missing_artist_events = 0

    return item_artist_ids, missing_artist_items, missing_artist_events
