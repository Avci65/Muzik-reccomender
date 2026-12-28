"""Unit tests for scripts/run_all.py."""

from __future__ import annotations

import json
from pathlib import Path
import re
import subprocess
import sys
from typing import Any

import pytest

from scripts import run_all


def _make_mock_data_root(base: Path) -> Path:
    """Create a minimal mock data root with splits and optional metadata files."""
    data_root = base / "mock_data"
    splits_dir = data_root / "splits_v2"
    splits_dir.mkdir(parents=True)
    for ds in run_all.ALL_DATASETS:
        (splits_dir / f"train_{ds}.parquet").write_bytes(b"")

    lfm_acoustic = (
        data_root / "lfm_beyms" / "extracted" / "LFM-BeyMS" / "creation" / "acoustic_features_lfm_id.tsv"
    )
    lfm_acoustic.parent.mkdir(parents=True)
    lfm_acoustic.write_text("track_id\tdanceability\n", encoding="utf-8")

    lfm_events = (
        data_root / "lfm_beyms" / "extracted" / "LFM-BeyMS" / "dataset" / "events.csv"
    )
    lfm_events.parent.mkdir(parents=True)
    lfm_events.write_text("track_id,artist_id\n", encoding="utf-8")

    m4a_dir = data_root / "music4all_onion"
    m4a_dir.mkdir(parents=True)
    for fname in (*run_all.M4A_REQUIRED_CONTENT_FILES, "id_information.tsv.bz2"):
        (m4a_dir / fname).write_bytes(b"")

    return data_root


def _single_run_dir(out_root: Path) -> Path:
    dirs = [p for p in out_root.iterdir() if p.is_dir()]
    assert len(dirs) == 1
    run_dir = dirs[0]
    assert re.fullmatch(r"\d{10}-[a-z0-9-]+", run_dir.name)
    return run_dir


def test_dry_run_command_construction(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    data_root = _make_mock_data_root(tmp_path)
    out_root = tmp_path / "runs"

    def _forbid_subprocess(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("subprocess.run must not be called during --dry-run")

    monkeypatch.setattr(subprocess, "run", _forbid_subprocess)

    rc = run_all.main(
        ["--data-root", str(data_root), "--out", str(out_root), "--dry-run"]
    )
    captured = capsys.readouterr()

    assert rc == 0
    assert "src.verify_splits" in captured.out
    assert "src.run_experiment" in captured.out
    assert "src.ablation" in captured.out
    assert "build_v10_tables.py" in captured.out
    assert "build_v10_figures.py" in captured.out

    run_dir = _single_run_dir(out_root)
    for expected in ("config.yaml", "commands.json", "run.log", "note.md"):
        assert (run_dir / expected).is_file()

    assert (run_dir / "config.yaml").read_bytes() == (
        run_all.REPO_ROOT / "configs" / "experiment_v03.yaml"
    ).read_bytes()

    payload = json.loads((run_dir / "commands.json").read_text(encoding="utf-8"))
    assert payload["status"] == "dry_run"
    assert payload["dry_run"] is True
    assert payload["tables_only"] is False
    assert payload["skipped_steps"] == []

    steps = payload["steps"]
    assert len(steps) == 16
    assert [(s["stage"], s["dataset"]) for s in steps] == [
        ("verify_splits", "lfm_beyms"),
        ("run_experiment", "lfm_beyms"),
        ("ablation", "lfm_beyms"),
        ("mixed_hybrid", "lfm_beyms"),
        ("verify_splits", "yambda"),
        ("run_experiment", "yambda"),
        ("ablation", "yambda"),
        ("mixed_hybrid", "yambda"),
        ("verify_splits", "music4all_onion"),
        ("run_experiment", "music4all_onion"),
        ("ablation", "music4all_onion"),
        ("mixed_hybrid", "music4all_onion"),
        ("build_tables", None),
        ("build_figures", None),
        ("build_mixed_table", None),
        ("compare_with_report", None),
    ]

    docs_reports = str((run_all.REPO_ROOT / "docs" / "reports").resolve())
    for step in steps:
        argv = step["argv"]
        assert argv[0] == sys.executable
        assert step["status"] == "dry_run"
        assert docs_reports not in argv

    # Verify real CLI flags on representative commands
    lfm_verify = steps[0]["argv"]
    assert lfm_verify[1:3] == ["-m", "src.verify_splits"]
    assert "--dataset" in lfm_verify and "lfm_beyms" in lfm_verify
    assert "--splits-dir" in lfm_verify
    assert "--output-json" in lfm_verify
    assert "--lfm-acoustic-tsv" in lfm_verify

    lfm_exp = steps[1]["argv"]
    assert lfm_exp[1:3] == ["-m", "src.run_experiment"]
    assert "--stage" in lfm_exp and "all" in lfm_exp
    assert "--rqs" in lfm_exp and "rq1,rq2,rq3,rq4" in lfm_exp
    assert "--artist-file" in lfm_exp
    assert "--lfm-acoustic-tsv" in lfm_exp

    lfm_abl = steps[2]["argv"]
    assert lfm_abl[1:3] == ["-m", "src.ablation"]
    assert "--val-params-json" in lfm_abl
    assert "--beta" in lfm_abl and "--n-bootstrap" in lfm_abl
    # The reported ablation used the universal taste profile, not artist metadata.
    assert "--artist-file" not in lfm_abl

    lfm_mixed = steps[3]["argv"]
    assert lfm_mixed[1:3] == ["-m", "src.mixed_hybrid_eval"]
    assert Path(lfm_mixed[lfm_mixed.index("--reports-dir") + 1]) == run_dir / "reports"
    assert "--artist-file" not in lfm_mixed

    yambda_exp = steps[5]["argv"]
    assert yambda_exp[yambda_exp.index("--rqs") + 1] == "rq1,rq4"
    assert "--artist-file" not in yambda_exp
    assert "--lfm-acoustic-tsv" not in yambda_exp

    m4a_verify = steps[8]["argv"]
    assert "--m4a-artist-file" in m4a_verify

    m4a_exp = steps[9]["argv"]
    assert "--m4a-content-dir" in m4a_exp
    assert "--artist-file" in m4a_exp

    tables_argv = steps[12]["argv"]
    assert tables_argv[1].endswith("build_v10_tables.py")
    assert Path(tables_argv[tables_argv.index("--input-dir") + 1]).resolve() == (run_dir / "reports" / "v10_summaries").resolve()
    assert Path(tables_argv[tables_argv.index("--output-dir") + 1]).resolve() == (run_dir / "tables").resolve()

    figures_argv = steps[13]["argv"]
    assert figures_argv[1].endswith("build_v10_figures.py")
    assert Path(figures_argv[figures_argv.index("--reports-dir") + 1]).resolve() == (run_dir / "reports").resolve()
    assert Path(figures_argv[figures_argv.index("--summaries-dir") + 1]).resolve() == (run_dir / "reports" / "t011_summaries").resolve()
    assert Path(figures_argv[figures_argv.index("--output-dir") + 1]).resolve() == (run_dir / "figures").resolve()


def test_dry_run_dataset_subset_skips_figures(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    data_root = _make_mock_data_root(tmp_path)
    out_root = tmp_path / "runs"
    monkeypatch.setattr(
        subprocess,
        "run",
        lambda *a, **kw: (_ for _ in ()).throw(AssertionError("unexpected subprocess call")),
    )

    rc = run_all.main(
        [
            "--data-root",
            str(data_root),
            "--datasets",
            "lfm_beyms",
            "--out",
            str(out_root),
            "--dry-run",
        ]
    )
    assert rc == 0
    run_dir = _single_run_dir(out_root)
    payload = json.loads((run_dir / "commands.json").read_text(encoding="utf-8"))
    assert [(s["stage"], s["dataset"]) for s in payload["steps"]] == [
        ("verify_splits", "lfm_beyms"),
        ("run_experiment", "lfm_beyms"),
        ("ablation", "lfm_beyms"),
        ("mixed_hybrid", "lfm_beyms"),
        ("build_tables", None),
        ("compare_with_report", None),
    ]
    assert len(payload["skipped_steps"]) == 1
    assert payload["skipped_steps"][0]["stage"] == "build_figures"


def test_tables_only_skips_data_stages(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    out_root = tmp_path / "runs"
    calls: list[tuple[list[str], dict[str, Any]]] = []

    def _fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        calls.append((list(cmd), dict(kwargs)))
        return subprocess.CompletedProcess(cmd, 0, stdout="ok\n", stderr="")

    monkeypatch.setattr(subprocess, "run", _fake_run)

    rc = run_all.main(["--tables-only", "--out", str(out_root)])
    assert rc == 0
    assert len(calls) == 4

    run_dir = _single_run_dir(out_root)
    docs_reports = (run_all.REPO_ROOT / "docs" / "reports").resolve()

    tables_cmd, tables_kw = calls[0]
    figures_cmd, figures_kw = calls[1]
    assert tables_kw["shell"] is False
    assert figures_kw["shell"] is False
    assert tables_cmd[0] == sys.executable
    assert figures_cmd[0] == sys.executable
    assert tables_cmd[1].endswith("build_v10_tables.py")
    assert figures_cmd[1].endswith("build_v10_figures.py")

    # Reads from committed docs/reports, writes only inside run_dir
    assert Path(tables_cmd[tables_cmd.index("--input-dir") + 1]).resolve() == docs_reports / "v10_summaries"
    assert Path(tables_cmd[tables_cmd.index("--output-dir") + 1]).resolve() == (run_dir / "tables").resolve()
    assert Path(figures_cmd[figures_cmd.index("--reports-dir") + 1]).resolve() == docs_reports
    assert Path(figures_cmd[figures_cmd.index("--summaries-dir") + 1]).resolve() == docs_reports / "t011_summaries"
    assert Path(figures_cmd[figures_cmd.index("--output-dir") + 1]).resolve() == (run_dir / "figures").resolve()

    payload = json.loads((run_dir / "commands.json").read_text(encoding="utf-8"))
    assert payload["status"] == "completed"
    assert payload["tables_only"] is True
    assert payload["data_root"] is None
    assert [s["stage"] for s in payload["steps"]] == ["build_tables", "build_figures", "build_mixed_table", "compare_with_report"]
    assert all(s["status"] == "ok" for s in payload["steps"])
    assert (run_dir / "note.md").is_file()
    assert (run_dir / "run.log").is_file()


def test_missing_data_root_gives_clear_error(
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    out_root = tmp_path / "runs"

    # Case 1: --data-root omitted without --tables-only
    rc_omitted = run_all.main(["--out", str(out_root)])
    err_omitted = capsys.readouterr().err
    assert rc_omitted != 0
    assert "--data-root" in err_omitted
    assert "--tables-only" in err_omitted
    assert not out_root.exists()

    # Case 2: --data-root points to a non-existent directory
    missing_dir = tmp_path / "no_such_data_dir"
    rc_missing = run_all.main(["--data-root", str(missing_dir), "--out", str(out_root)])
    err_missing = capsys.readouterr().err
    assert rc_missing != 0
    assert "does not exist" in err_missing
    assert str(missing_dir) in err_missing
    assert not out_root.exists()

    # Case 3: refusing to write into docs/reports
    rc_readonly = run_all.main(
        ["--tables-only", "--out", str(run_all.REPO_ROOT / "docs" / "reports")]
    )
    err_readonly = capsys.readouterr().err
    assert rc_readonly != 0
    assert "docs" in err_readonly and "reports" in err_readonly


def test_stop_on_first_failure(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    data_root = _make_mock_data_root(tmp_path)
    out_root = tmp_path / "runs"
    invoked: list[list[str]] = []

    def _fake_run(cmd: list[str], **kwargs: Any) -> subprocess.CompletedProcess[str]:
        assert kwargs["shell"] is False
        invoked.append(list(cmd))
        if len(invoked) == 1:
            return subprocess.CompletedProcess(cmd, 0, stdout="verified\n", stderr="")
        return subprocess.CompletedProcess(cmd, 7, stdout="", stderr="synthetic crash\n")

    monkeypatch.setattr(subprocess, "run", _fake_run)

    rc = run_all.main(
        [
            "--data-root",
            str(data_root),
            "--datasets",
            "lfm_beyms",
            "--out",
            str(out_root),
        ]
    )
    err = capsys.readouterr().err

    assert rc == 7
    assert len(invoked) == 2  # Stopped after failure; ablation and tables did not run
    assert "run_experiment" in err
    assert "lfm_beyms" in err
    assert "7" in err

    run_dir = _single_run_dir(out_root)
    payload = json.loads((run_dir / "commands.json").read_text(encoding="utf-8"))
    assert payload["status"] == "failed"
    assert [s["status"] for s in payload["steps"]] == ["ok", "failed", "not_run", "not_run", "not_run", "not_run"]
    assert payload["steps"][1]["returncode"] == 7

    run_log = (run_dir / "run.log").read_text(encoding="utf-8")
    assert "synthetic crash" in run_log
    note_md = (run_dir / "note.md").read_text(encoding="utf-8")
    assert "failed" in note_md.lower()
    assert "exit code 7" in note_md


def test_from_raw_plans_download_and_splits_first(tmp_path: Path) -> None:
    scripts = tmp_path / "data_scripts"
    scripts.mkdir()
    for name in run_all.DATA_SCRIPTS:
        (scripts / name).write_text("", encoding="utf-8")
    work = tmp_path / "work"
    options = ["--from-raw", str(work), "--data-scripts", str(scripts), "--dry-run"]

    assert run_all.main([*options, "--out", str(tmp_path / "runs")]) == 0
    steps = json.loads((_single_run_dir(tmp_path / "runs") / "commands.json").read_text(encoding="utf-8"))["steps"]
    assert [(s["stage"], s["dataset"]) for s in steps[:7]] == [
        ("download", "lfm_beyms"), ("build_splits", "lfm_beyms"),
        ("download", "yambda"), ("build_splits", "yambda"),
        ("download", "music4all_onion"), ("prepare_events", "music4all_onion"), ("build_splits", "music4all_onion"),
    ]
    assert steps[-1]["stage"] == "compare_with_report"
    lfm = next(s["argv"] for s in steps if s["stage"] == "run_experiment")
    assert Path(lfm[lfm.index("--artist-file") + 1]) == work.resolve() / "lfm_beyms/dataset/events.csv"

    # Finished splits are kept.
    (work / "splits_v2").mkdir()
    for part in run_all.PARTITIONS:
        (work / f"splits_v2/{part}_yambda.parquet").write_bytes(b"")
    (work / "results_v2_yambda.json").write_text("{}", encoding="utf-8")
    again = run_all.raw_data_steps(work, scripts, ["yambda"])
    assert [s.stage for s in again] == ["download"]


def test_from_raw_needs_the_data_scripts(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert run_all.main(["--from-raw", str(tmp_path / "w"), "--data-scripts", str(tmp_path), "--out", str(tmp_path / "r")]) == 2
    assert "make_splits_v2.py" in capsys.readouterr().err
    assert run_all.main(["--from-raw", "w", "--tables-only", "--out", str(tmp_path / "r")]) == 2
