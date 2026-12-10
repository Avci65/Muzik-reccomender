from collections import Counter
import json

import pyarrow as pa
import pyarrow.parquet as pq
import pytest

from src.verify_splits import (
    FEATURES,
    audit_lfm_acoustic_features,
    audit_m4a_artist_mapping,
    main,
    verify_splits,
)


M4A = "music4all_onion"
LFM = "lfm_beyms"
NORMAL = 1_200_000_000


def write_partition(folder, name, rows, dataset=M4A, source_ids=None):
    users, items, times = zip(*rows) if rows else ([], [], [])
    if dataset == M4A:
        # Each file advertises an unused item and can encode shared items with
        # a different dictionary layout.
        dictionary = list(dict.fromkeys([*items, "unused"]))
        if name in ("val", "trainval"):
            dictionary.reverse()
        indices = pa.array(
            [dictionary.index(item) if item is not None else None for item in items],
            type=pa.int32(),
        )
        item_array = pa.DictionaryArray.from_arrays(indices, pa.array(dictionary))
    else:
        item_array = pa.array(items, type=pa.int64())
    columns = {
        "user_id": pa.array(users, type=pa.int64()),
        "item_id": item_array,
        "timestamp": pa.array(times, type=pa.int64()),
    }
    if source_ids is not None:
        columns["source_row_id"] = pa.array(source_ids, type=pa.int64())
    pq.write_table(pa.table(columns), folder / f"{name}_{dataset}.parquet",
                   row_group_size=3)


def valid_rows(item="track"):
    train = [(1, item, NORMAL + offset) for offset in range(5)]
    val = [(1, item, NORMAL + 4)]
    test = [(1, item, NORMAL + 5)]
    return dict(train=train, val=val, test=test,
                trainval=train + val, test_final=test.copy())


def write_all(folder, rows, dataset=M4A):
    for name, events in rows.items():
        write_partition(folder, name, events, dataset)


def test_passing_splits_ties_repeats_and_anomaly(tmp_path):
    rows = valid_rows()
    rows["train"][0] = rows["trainval"][0] = (1, "track", 3636)
    rows["test"][0] = rows["test_final"][0] = rows["val"][0]
    write_all(tmp_path, rows)
    report = verify_splits(M4A, tmp_path)
    assert report["passed"], report["errors"]
    assert report["warm_start"]["val"]["cold_items"] == 0
    assert report["boundaries"]["train_to_val"]["ties"] == 1
    assert report["boundaries"]["val_to_test"]["ties"] == 1
    assert report["boundaries"]["trainval_to_test_final"]["ties"] == 1
    assert set(report["event_check"]["source_row_id_missing_in"]) == set(rows)
    assert report["partitions"]["trainval"]["items"] == 1
    assert report["partitions"]["trainval"]["unique_pairs"] == 1
    assert report["partitions"]["trainval"]["total_events"] == 6
    assert report["partitions"]["trainval"]["repeat_events"] == 5
    for name, partition in report["partitions"].items():
        expected = [{"row_offset": 0, "user_id": 1, "item_id": "track", "timestamp": 3636}]
        assert partition["pre_1971_rows"] == (expected if name in ("train", "trainval") else [])
        assert partition["pre_1971_count"] == len(partition["pre_1971_rows"])


@pytest.mark.parametrize(
    ("split", "event", "field"),
    [("val", (2, "track", NORMAL + 5), "cold_users"),
     ("test", (1, "unused", NORMAL + 5), "cold_items"),
     ("test_final", (1, "unused", NORMAL + 5), "cold_items")],
)
def test_cold_membership(tmp_path, split, event, field):
    rows = valid_rows()
    rows[split] = [event]
    write_all(tmp_path, rows)
    report = verify_splits(M4A, tmp_path)
    assert not report["passed"]
    assert report["warm_start"][split][field] == 1


def test_k5_event_counts_for_users_and_items(tmp_path):
    rows = valid_rows(9)
    rows["train"] = rows["train"][1:]
    rows["trainval"] += [(1, 10, NORMAL + 4)]
    write_all(tmp_path, rows, LFM)
    report = verify_splits(LFM, tmp_path)
    assert not report["passed"]
    assert report["partitions"]["train"]["min_events_per_user"] == 4
    assert report["partitions"]["trainval"]["min_events_per_item"] == 1
    assert sum("event-based k=5" in error for error in report["errors"]) == 2


def test_chronology_across_batches_and_without_validation(tmp_path, monkeypatch):
    monkeypatch.setattr("src.verify_splits.BATCH_SIZE", 2)
    rows = valid_rows(9)
    rows["train"][1], rows["train"][2] = rows["train"][2], rows["train"][1]
    rows["val"] = []
    rows["test"] = [(1, 9, NORMAL)]
    write_all(tmp_path, rows, LFM)
    report = verify_splits(LFM, tmp_path)
    assert not report["passed"]
    assert report["partitions"]["train"]["chronological_inversions"] == 1
    assert report["boundaries"]["train_to_test"]["inversions"] == 1


@pytest.mark.parametrize("bad_row", [(None, 9, 4), (-1, 9, 4), (1, -1, 4), (1, 9, None)])
def test_invalid_values(tmp_path, bad_row):
    rows = valid_rows(9)
    rows["val"] = [bad_row]
    write_all(tmp_path, rows, LFM)
    report = verify_splits(LFM, tmp_path)
    assert not report["passed"]
    assert any(error.startswith("val:") for error in report["errors"])


def test_refilter_and_density(tmp_path):
    rows = valid_rows(9)
    # An item/user can survive the larger final fit while absent in base fit.
    rows["trainval"] += [(2, 10, NORMAL + offset) for offset in range(5)]
    rows["test_final"] += [(2, 10, NORMAL + 5)]
    write_all(tmp_path, rows, LFM)
    report = verify_splits(LFM, tmp_path)
    assert report["passed"], report["errors"]
    assert report["refilter"]["trainval_extra_events"] == 5
    for name in ("trainval", "test_final"):
        assert report["partitions"][name]["unique_pairs"] == 2
        assert report["partitions"][name]["density"] == 0.5
        assert report["partitions"][name]["sparsity"] == 0.5
    write_partition(tmp_path, "trainval", rows["train"][:4], LFM)
    assert any("fewer events" in error for error in verify_splits(LFM, tmp_path)["errors"])


def test_raw_multiset_preserves_identical_events(tmp_path):
    rows = valid_rows(9)
    write_all(tmp_path, rows, LFM)
    raw = Counter(rows["train"] + rows["val"] + rows["test"])
    raw[(2, 99, NORMAL)] += 1  # Unretained event.
    assert verify_splits(LFM, tmp_path, raw_events=raw)["passed"]
    raw[rows["val"][0]] -= 1
    report = verify_splits(LFM, tmp_path, raw_events=raw)
    assert not report["passed"]
    assert report["event_check"]["base_events_exceeding_raw"] == 1
    assert report["event_check"]["final_events_exceeding_raw"] == 1


def test_source_identity_disjointness(tmp_path):
    rows = valid_rows(9)
    ids = {"train": range(5), "val": [5], "test": [6],
           "trainval": range(6), "test_final": [6]}
    for name, events in rows.items():
        write_partition(tmp_path, name, events, LFM, list(ids[name]))
    report = verify_splits(LFM, tmp_path)
    assert report["passed"], report["errors"]
    assert report["event_check"]["source_id_check_completed"]
    write_partition(tmp_path, "test_final", rows["test_final"], LFM, [4])
    report = verify_splits(LFM, tmp_path)
    assert report["event_check"]["source_overlap_final"] == 1
    assert not report["passed"]


def test_lfm_acoustic_audit(tmp_path):
    path = tmp_path / "acoustic.tsv"
    records = [
        ["track_id", *FEATURES],
        ["10", "NaN", *(["1"] * 10)],
        ["10", "inf", *(["1"] * 10)],
        ["20", *([""] * 6), *(["1"] * 5)],
        ["30", *(["1"] * 11)],
    ]
    path.write_text("\n".join("\t".join(record) for record in records), encoding="utf-8")
    report = audit_lfm_acoustic_features(path, [10, 20, 99])
    assert report["schema_valid"]
    assert report["total_rows"] == 4
    assert report["unique_track_ids"] == 3
    assert report["duplicate_track_ids"] == report["duplicate_rows"] == 1
    assert report["rows_with_any_non_finite"] == 3
    assert report["items_failing_missing_ratio_cutoff"] == 1
    assert report["coverage"]["unmatched_items"] == 1
    assert report["coverage"]["matched_but_unusable_items"] == 1
    assert report["coverage"]["usable_items"] == 1
    assert report["coverage"]["rows_with_any_non_finite"] == 3


def test_m4a_artist_audit(tmp_path):
    path = tmp_path / "artists.tsv"
    assert not audit_m4a_artist_mapping(path)["file_exists"]
    path.write_text("track_id\twrong\ntrack\tartist\n", encoding="utf-8")
    assert not audit_m4a_artist_mapping(path)["schema_valid"]
    path.write_text("track_id\tartist_id\ntrack\ta\ntrack\tb\nmissing\t\n", encoding="utf-8")
    report = audit_m4a_artist_mapping(path, ["track", "missing", "unmatched"])
    assert report["schema_valid"]
    assert report["duplicate_track_ids"] == 1
    assert report["tracks_with_conflicting_artists"] == 1
    assert report["coverage"]["usable_coverage"] == pytest.approx(1 / 3)
    assert report["coverage"]["unmatched_items"] == 1
    write_all(tmp_path, valid_rows())
    report = verify_splits(M4A, tmp_path, m4a_artist_file=path)
    assert report["m4a_artist"]["train"]["coverage"]["active_items"] == 1
    assert report["m4a_artist"]["trainval"]["coverage"]["usable_items"] == 1


def test_cli_json_exit_and_read_only_output(tmp_path, capsys):
    write_all(tmp_path, valid_rows())
    args = ["--dataset", M4A, "--splits-dir", str(tmp_path)]
    output = tmp_path / "report.json"
    rows = valid_rows()
    write_partition(tmp_path, "raw", rows["trainval"] + rows["test_final"])
    raw = tmp_path / f"raw_{M4A}.parquet"
    assert main([*args, "--output-json", str(output), "--raw-events-parquet", str(raw)]) == 0
    report = json.loads(output.read_text(encoding="utf-8"))
    assert report["passed"]
    assert report["event_check"]["raw_multiset_check_completed"]
    split = tmp_path / f"val_{M4A}.parquet"
    before = split.read_bytes()
    assert main([*args, "--output-json", str(split)]) == 1
    assert not json.loads(capsys.readouterr().out)["passed"]
    assert split.read_bytes() == before
    write_partition(tmp_path, "val", [(1, "unused", NORMAL)])
    assert main(args) == 1
    assert not json.loads(capsys.readouterr().out)["passed"]


def test_missing_partition_and_wrong_schema(tmp_path):
    write_all(tmp_path, valid_rows())
    (tmp_path / f"test_{M4A}.parquet").unlink()
    pq.write_table(pa.table({
        "user_id": [1], "item_id": ["track"], "timestamp": [NORMAL],
    }), tmp_path / f"val_{M4A}.parquet")
    report = verify_splits(M4A, tmp_path)
    assert not report["passed"]
    assert any(error.startswith("test:") for error in report["errors"])
    assert any(error.startswith("val: item_id must have Arrow type") for error in report["errors"])


def test_m4a_artist_mapping_supports_id_and_artist_header(tmp_path):
    import bz2

    artist_bz2 = tmp_path / "id_information.tsv.bz2"
    with bz2.open(artist_bz2, "wt", encoding="utf-8") as fh:
        fh.write("id\tartist\tsong\talbum_name\n")
        fh.write("t1\tRadiohead\tCreep\tPablo Honey\n")
        fh.write("t2\t\tUnknown\tSingle\n")
        fh.write("t3\tArtistA\tTrack3\tAlbum3\n")
        fh.write("t3\tArtistB\tTrack3\tAlbum3\n")

    status = audit_m4a_artist_mapping(artist_bz2, active_item_ids={"t1", "t2", "t3"})
    assert status["file_exists"] and status["schema_valid"]
    assert status["resolved_item_col"] == "id"
    assert status["resolved_artist_col"] == "artist"
    assert status["missing_artist_id_rows"] == 1
    assert status["tracks_with_conflicting_artists"] == 1
    assert status["coverage"]["usable_items"] == 2

    bad_file = tmp_path / "bad_artist.tsv"
    bad_file.write_text("id\tsong\n1\tfoo\n", encoding="utf-8")
    bad_status = audit_m4a_artist_mapping(bad_file)
    assert bad_status["file_exists"] and not bad_status["schema_valid"]
