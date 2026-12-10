"""Read-only checks for the five v2 split Parquet files."""
import argparse
from collections import Counter
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq


DATASETS = ("music4all_onion", "lfm_beyms", "yambda")
PARTITIONS = ("train", "val", "test", "trainval", "test_final")
EVENT_COLUMNS = ("user_id", "item_id", "timestamp")
FEATURES = (
    "danceability", "energy", "key", "loudness", "mode", "speechiness",
    "acousticness", "instrumentalness", "liveness", "valence", "tempo",
)
BATCH_SIZE = 250_000


def _scan_partition(parquet, dataset, use_source_ids, count_events):
    schema = parquet.schema_arrow
    item_type = (
        pa.dictionary(pa.int32(), pa.string())
        if dataset == "music4all_onion" else pa.int64()
    )
    expected = dict(zip(EVENT_COLUMNS, (pa.int64(), item_type, pa.int64())))
    for column, dtype in expected.items():
        if schema.names.count(column) != 1 or schema.field(column).type != dtype:
            raise ValueError(f"{column} must have Arrow type {dtype}")

    columns = list(EVENT_COLUMNS)
    if use_source_ids:
        columns.append("source_row_id")
    user_counts, item_counts = Counter(), Counter()
    user_codes, item_codes = {}, {}
    first, last, previous = {}, {}, {}
    pair_blocks, anomalies = [], []
    events = Counter() if count_events or use_source_ids else None
    source_ids = set()
    inversions = rows = 0

    for batch in parquet.iter_batches(batch_size=BATCH_SIZE, columns=columns):
        if not batch.num_rows:
            continue
        user, item, timestamp = (batch.column(i) for i in range(3))
        if pa.types.is_dictionary(item.type):
            item = pc.dictionary_decode(item)
        for name, values in zip(EVENT_COLUMNS, (user, item, timestamp)):
            if values.null_count:
                raise ValueError(f"{name} contains nulls")
            invalid = (
                pc.equal(pc.utf8_trim_whitespace(values), "")
                if pa.types.is_string(values.type) else pc.less(values, 0)
            )
            if pc.any(invalid).as_py():
                raise ValueError(f"{name} contains invalid values")

        users, items, times = (values.to_numpy(zero_copy_only=False)
                               for values in (user, item, timestamp))
        # A stable grouping preserves physical row order for interleaved users.
        order = np.argsort(users, kind="stable")
        ordered_users, ordered_times = users[order], times[order]
        adjacent = ordered_users[1:] == ordered_users[:-1]
        inversions += int(np.count_nonzero(
            adjacent & (ordered_times[1:] < ordered_times[:-1])
        ))
        starts = np.flatnonzero(np.r_[True, ~adjacent])
        ends = np.r_[starts[1:], len(order)] - 1
        for uid, start_time, end_time, minimum, maximum in zip(
            ordered_users[starts].tolist(), ordered_times[starts].tolist(),
            ordered_times[ends].tolist(),
            np.minimum.reduceat(ordered_times, starts).tolist(),
            np.maximum.reduceat(ordered_times, starts).tolist(),
        ):
            if uid in previous:
                inversions += int(start_time < previous[uid])
            previous[uid] = end_time
            first[uid] = min(first.get(uid, minimum), minimum)
            last[uid] = max(last.get(uid, maximum), maximum)

        # Pack dense catalogue codes into 64-bit keys without allocating a
        # users-by-items matrix or storing Python objects for every event.
        encoded = []
        for values, codes, counts in (
            (users, user_codes, user_counts), (items, item_codes, item_counts),
        ):
            distinct, inverse, frequencies = np.unique(
                values, return_inverse=True, return_counts=True,
            )
            ids = distinct.tolist()
            counts.update(dict(zip(ids, frequencies.tolist())))
            keys = np.array([codes.setdefault(value, len(codes)) for value in ids],
                            dtype=np.uint64)
            if len(codes) > 2**32:
                raise ValueError("Catalogue exceeds the 32-bit pair code capacity")
            encoded.append(keys[inverse])
        pair_blocks.append(np.unique((encoded[0] << 32) | encoded[1]))

        if dataset == "music4all_onion":
            for i in np.flatnonzero(times < 31_536_000):
                anomalies.append({
                    "row_offset": rows + int(i), "user_id": int(users[i]),
                    "item_id": str(items[i]), "timestamp": int(times[i]),
                })
        if use_source_ids:
            ids = batch.column(3).to_pylist()
            if any(type(row_id) is not int or row_id < 0 for row_id in ids):
                raise ValueError("source_row_id must contain non-negative integers")
            if len(set(ids)) != len(ids) or source_ids.intersection(ids):
                raise ValueError("duplicate source_row_id within partition")
            source_ids.update(ids)
            events.update(zip(ids, users.tolist(), items.tolist(), times.tolist()))
        elif count_events:
            events.update(zip(users.tolist(), items.tolist(), times.tolist()))
        rows += batch.num_rows

    if rows != parquet.metadata.num_rows:
        raise ValueError("read-back row count differs from Parquet footer")
    unique_pairs = 0
    if pair_blocks:
        pairs = np.concatenate(pair_blocks)
        pair_blocks.clear()
        pairs.sort()
        unique_pairs = 1 + int(np.count_nonzero(pairs[1:] != pairs[:-1]))
    possible_pairs = len(user_counts) * len(item_counts)
    density = unique_pairs / possible_pairs if possible_pairs else None
    stats = {
        "total_events": rows, "users": len(user_counts), "items": len(item_counts),
        "unique_pairs": unique_pairs, "repeat_events": rows - unique_pairs,
        "min_events_per_user": min(user_counts.values(), default=0),
        "min_events_per_item": min(item_counts.values(), default=0),
        "chronological_inversions": inversions, "density": density,
        "sparsity": 1 - density if density is not None else None,
    }
    if dataset == "music4all_onion":
        stats["pre_1971_count"] = len(anomalies)
        stats["pre_1971_rows"] = anomalies
    return stats, user_counts.keys(), item_counts.keys(), first, last, events, source_ids


def _check_events(scans, report, raw_events, use_source_ids):
    events = {name: scan[5] for name, scan in scans.items()}
    base_fit = events["train"] + events["val"]
    base_stage = base_fit + events["test"]
    final_stage = events["trainval"] + events["test_final"]
    checks = report["event_check"]
    checks["fit_events_missing_from_trainval"] = (
        base_fit - events["trainval"]
    ).total()
    checks["test_events_missing_from_test_final"] = (
        events["test"] - events["test_final"]
    ).total()
    if use_source_ids:
        train, val, test, trainval, test_final = (scans[p][6] for p in PARTITIONS)
        checks["source_overlap_base"] = (
            len(train & val) + len(train & test) + len(val & test)
        )
        checks["source_overlap_final"] = len(trainval & test_final)
        # The final fit and base test come from different raw time partitions.
        checks["source_overlap_final_fit_base_test"] = len(trainval & test)
    if raw_events is not None:
        raw = Counter(raw_events)
        if use_source_ids:
            # Raw input always uses triples, independently of available provenance.
            base_stage = _without_source_ids(base_stage)
            final_stage = _without_source_ids(final_stage)
        checks["base_events_exceeding_raw"] = (base_stage - raw).total()
        checks["final_events_exceeding_raw"] = (final_stage - raw).total()
    for name, count in checks.items():
        if type(count) is int and count:
            report["errors"].append(f"{name}: {count}")


def _without_source_ids(events):
    triples = Counter()
    for (_, user, item, timestamp), count in events.items():
        triples[user, item, timestamp] += count
    return triples


def verify_splits(dataset, splits_dir, *, raw_events=None,
                  lfm_acoustic_tsv=None, m4a_artist_file=None):
    """Verify v2 files. Optional raw_events is an iterable of canonical triples.

    Count conservation is an upper bound because filtering can remove raw rows.
    Source row IDs, when supplied in every partition, verify event identity.
    """
    if dataset not in DATASETS:
        raise ValueError(f"unknown dataset: {dataset}")
    report = {"dataset": dataset, "partitions": {}, "errors": [], "warnings": []}
    errors = report["errors"]
    scans, files = {}, {}
    try:
        for name in PARTITIONS:
            try:
                files[name] = pq.ParquetFile(Path(splits_dir) / f"{name}_{dataset}.parquet")
            except (OSError, ValueError) as exc:
                errors.append(f"{name}: {exc}")
        missing_source = [
            name for name, file in files.items()
            if "source_row_id" not in file.schema_arrow.names
        ]
        use_source_ids = len(files) == len(PARTITIONS) and not missing_source
        report["event_check"] = {
            "source_row_id_missing_in": missing_source,
            "source_id_check_completed": False,
            "raw_multiset_check_completed": False,
        }
        if missing_source:
            report["warnings"].append(
                "source_row_id absent; event identity and stable ordering of timestamp ties "
                "cannot be verified. make_splits_v2.py writes no event_id."
            )
        for name, file in files.items():
            try:
                scan = _scan_partition(file, dataset, use_source_ids, raw_events is not None)
            except (OSError, ValueError) as exc:
                errors.append(f"{name}: {exc}")
                continue
            scans[name] = scan
            stats = report["partitions"][name] = scan[0]
            if stats["chronological_inversions"]:
                errors.append(f"{name}: per-user chronological inversion")
            if name in ("train", "trainval") and min(
                stats["min_events_per_user"], stats["min_events_per_item"],
            ) < 5:
                errors.append(f"{name}: event-based k=5 violated")
    finally:
        for file in files.values():
            file.close()

    report["warm_start"] = {}
    for fit, held_out in (("train", "val"), ("train", "test"), ("trainval", "test_final")):
        if fit in scans and held_out in scans:
            _, users, items, *_ = scans[fit]
            _, eval_users, eval_items, *_ = scans[held_out]
            cold_users, cold_items = len(eval_users - users), len(eval_items - items)
            report["warm_start"][held_out] = {
                "fit": fit, "cold_users": cold_users, "cold_items": cold_items,
            }
            if cold_users or cold_items:
                errors.append(f"{held_out}: warm-start membership violated")

    report["boundaries"] = {}
    for fit, held_out in (
        ("train", "val"), ("val", "test"), ("train", "test"), ("trainval", "test_final"),
    ):
        if fit in scans and held_out in scans:
            left, right = scans[fit][4], scans[held_out][3]
            shared = left.keys() & right.keys()
            ties = sum(left[user] == right[user] for user in shared)
            inversions = sum(left[user] > right[user] for user in shared)
            label = f"{fit}_to_{held_out}"
            report["boundaries"][label] = {
                "shared_users": len(shared), "ties": ties, "inversions": inversions,
            }
            if inversions:
                errors.append(f"{label}: chronological boundary inversion")

    if len(scans) == len(PARTITIONS):
        train, val, test, trainval, test_final = (
            scans[name][0]["total_events"] for name in PARTITIONS
        )
        report["refilter"] = {
            "train_plus_val_events": train + val,
            "trainval_extra_events": trainval - train - val,
            "test_final_extra_events": test_final - test,
        }
        if trainval < train + val:
            errors.append("trainval: fewer events than cleaned train + val")
        if test_final < test:
            errors.append("test_final: fewer events than cleaned test")
        if use_source_ids or raw_events is not None:
            _check_events(scans, report, raw_events, use_source_ids)
            report["event_check"]["source_id_check_completed"] = use_source_ids
            report["event_check"]["raw_multiset_check_completed"] = raw_events is not None

    for label, path, audit in (
        ("lfm_acoustic", lfm_acoustic_tsv, audit_lfm_acoustic_features),
        ("m4a_artist", m4a_artist_file, audit_m4a_artist_mapping),
    ):
        if path is not None:
            report[label] = {
                fit: audit(path, scans[fit][2])
                for fit in ("train", "trainval") if fit in scans
            }
            if not report[label]:
                report[label] = {"file": audit(path)}
    report["passed"] = not errors
    return report


def _metadata_frame(path, columns, separator):
    path = Path(path)
    status = {"file_exists": path.is_file(), "schema_valid": False}
    if not status["file_exists"]:
        return status, None
    try:
        frame = pd.read_csv(path, sep=separator, usecols=list(columns),
                            dtype="string", keep_default_na=False)
    except (OSError, ValueError) as exc:
        status["error"] = str(exc)
        return status, None
    status["schema_valid"] = True
    return status, frame


def _track_counts(status, track_ids):
    valid_ids = track_ids[track_ids.ne("")]
    distinct = set(valid_ids)
    status.update(
        total_rows=len(track_ids),
        unique_track_ids=len(distinct),
        duplicate_track_ids=int(valid_ids[valid_ids.duplicated()].nunique()),
        duplicate_rows=len(valid_ids) - len(distinct),
        missing_track_id_rows=len(track_ids) - len(valid_ids),
    )
    return distinct


def _coverage(active_item_ids, present, usable):
    active = {str(item) for item in active_item_ids}
    matched = len(active & present)
    eligible = len(active & usable)
    return {
        "active_items": len(active),
        "matched_items": matched,
        "unmatched_items": len(active) - matched,
        "usable_items": eligible,
        "matched_but_unusable_items": matched - eligible,
        "missing_or_unusable_items": len(active) - eligible,
        "usable_coverage": eligible / len(active) if active else None,
    }


def audit_lfm_acoustic_features(tsv_path, active_item_ids=None):
    """Audit the 11 features and optional raw-interaction or fit catalogue."""
    status, frame = _metadata_frame(tsv_path, ("track_id", *FEATURES), "\t")
    if frame is None:
        return status
    tracks = frame["track_id"].str.strip()
    present = _track_counts(status, tracks)
    missing = np.zeros(len(frame), dtype=np.uint8)
    for feature in FEATURES:
        numeric = pd.to_numeric(frame[feature], errors="coerce").to_numpy(
            dtype=np.float64, na_value=np.nan,
        )
        missing += ~np.isfinite(numeric)
    any_missing = missing > 0
    fails = 2 * missing >= len(FEATURES)
    usable = set(tracks[~fails]) & present
    affected = set(tracks[any_missing]) & present
    status.update(
        rows_with_any_non_finite=int(any_missing.sum()),
        items_with_any_non_finite=len(affected),
        rows_failing_missing_ratio_cutoff=int(fails.sum()),
        items_with_failing_feature_rows=len(set(tracks[fails]) & present),
        items_failing_missing_ratio_cutoff=len(present - usable),
    )
    if active_item_ids is not None:
        active = {str(item) for item in active_item_ids}
        status["coverage"] = _coverage(active, present, usable)
        status["coverage"].update(
            items_with_any_non_finite=len(active & affected),
            rows_with_any_non_finite=int((tracks.isin(active) & any_missing).sum()),
        )
    return status


def audit_m4a_artist_mapping(artist_path, active_item_ids=None):
    """Check static track/artist metadata, including ambiguous artist mappings."""
    path = Path(artist_path)
    if not path.is_file():
        return {"file_exists": False, "schema_valid": False}
    suffixes = {s.lower() for s in path.suffixes}
    separator = "," if ".csv" in suffixes else "\t"
    try:
        header_cols = list(pd.read_csv(path, sep=separator, nrows=0).columns)
    except (OSError, ValueError) as exc:
        return {"file_exists": True, "schema_valid": False, "error": str(exc)}

    col_set = set(header_cols)
    item_col = next((c for c in ("item_id", "track_id", "id") if c in col_set), None)
    artist_col = next((c for c in ("artist_id", "artist") if c in col_set), None)
    if item_col is None or artist_col is None:
        return {
            "file_exists": True,
            "schema_valid": False,
            "error": (
                "Expected item column in ('item_id', 'track_id', 'id') and "
                f"artist column in ('artist_id', 'artist'); found {header_cols}"
            ),
        }

    status, frame = _metadata_frame(path, (item_col, artist_col), separator)
    if frame is None:
        return status
    status["resolved_item_col"] = item_col
    status["resolved_artist_col"] = artist_col
    tracks = frame[item_col].str.strip()
    artists = frame[artist_col].str.strip()
    present = _track_counts(status, tracks)
    mapped = tracks.ne("") & artists.ne("")
    usable = set(tracks[mapped])
    # Compare normalized artist IDs so whitespace cannot introduce conflicts.
    distinct = artists[mapped].groupby(tracks[mapped]).nunique()
    status["missing_artist_id_rows"] = int(artists.eq("").sum())
    status["tracks_with_conflicting_artists"] = int((distinct > 1).sum())
    if active_item_ids is not None:
        status["coverage"] = _coverage(active_item_ids, present, usable)
    return status


def _raw_triples(path):
    """Read normalized raw events in canonical column order."""
    with pq.ParquetFile(path) as parquet:
        for batch in parquet.iter_batches(batch_size=BATCH_SIZE, columns=EVENT_COLUMNS):
            yield from zip(*(batch[name].to_pylist() for name in EVENT_COLUMNS))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dataset", choices=DATASETS, required=True)
    parser.add_argument("--splits-dir", type=Path, required=True)
    parser.add_argument("--output-json", type=Path, help="Create a new report file")
    parser.add_argument("--lfm-acoustic-tsv", type=Path)
    parser.add_argument("--m4a-artist-file", type=Path)
    parser.add_argument("--raw-events-parquet", type=Path,
                        help="Optional raw Parquet with user_id, item_id and timestamp")
    args = parser.parse_args(argv)
    try:
        report = verify_splits(
            args.dataset, args.splits_dir,
            raw_events=_raw_triples(args.raw_events_parquet) if args.raw_events_parquet else None,
            lfm_acoustic_tsv=args.lfm_acoustic_tsv, m4a_artist_file=args.m4a_artist_file,
        )
    except (OSError, ValueError, KeyError) as exc:
        report = {"dataset": args.dataset, "passed": False, "errors": [str(exc)]}

    if args.output_json:
        try:
            with args.output_json.open("x", encoding="utf-8") as output:
                json.dump(report, output, indent=2, allow_nan=False)
                output.write("\n")
        except OSError as exc:
            report["passed"] = False
            report["errors"].append(f"output_json: {exc}")
            print(json.dumps(report, indent=2, allow_nan=False))
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
