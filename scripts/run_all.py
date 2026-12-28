"""Single-command reproducibility runner for I2RS Group A.

Without options it needs no dataset and no download: it rebuilds the tables and figures from the stored
results of every run and compares them with the report (about one minute):

    python scripts/run_all.py

Optional, for a new training: reproduces split verification, 5-seed experiments, leave-one-out ablation with
paired significance tests, the mixed hybrid evaluation, and paper tables/figures from a clean environment:

    python scripts/run_all.py --from-raw <empty dir>    # downloads the public raw data and builds the splits first
    python scripts/run_all.py --data-root <dir>         # the splits are already there

The last step of every mode compares the results with the numbers printed in the report
(``compare_with_report.py``) and writes ``comparison.md``.

All outputs are written under ``<out>/<YYMMDDHHMM>-<slug>/``; ``docs/reports/``
is strictly read-only and is never overwritten.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import sys
import time
from typing import Sequence

REPO_ROOT = Path(__file__).resolve().parents[1]
ALL_DATASETS: tuple[str, ...] = ("lfm_beyms", "yambda", "music4all_onion")
DATASET_RQS: dict[str, str] = {
    "lfm_beyms": "rq1,rq2,rq3,rq4",
    "yambda": "rq1,rq4",
    "music4all_onion": "rq1,rq3,rq4",
}
M4A_REQUIRED_CONTENT_FILES: tuple[str, ...] = (
    "id_musicnn.tsv.bz2",
    "id_mfcc_stats.tsv.bz2",
    "id_genres_tf-idf.tsv.bz2",
)
DEFAULT_CONFIG = Path("configs/experiment_v03.yaml")
DEFAULT_OUT = Path("runs")
SPLIT_NAMES: dict[str, str] = {"lfm_beyms": "lfm", "yambda": "yambda", "music4all_onion": "m4a"}  # names used by make_splits_v2.py
PARTITIONS: tuple[str, ...] = ("train", "val", "test", "trainval", "test_final")
DATA_SCRIPTS: tuple[str, ...] = ("get_data.py", "prep_m4a.py", "make_splits_v2.py")
# A new training on another computer does not give bit-identical factors. Twice the largest standard deviation
# over seeds in the report (0.001) is accepted as close; compare_with_report.py lists every difference.
RERUN_TOLERANCE = "0.002"


@dataclass(frozen=True)
class DatasetPaths:
    """Resolved input paths for one dataset under ``--data-root``."""

    splits_dir: Path
    lfm_acoustic_tsv: Path | None = None
    lfm_artist_file: Path | None = None
    m4a_content_dir: Path | None = None
    m4a_artist_file: Path | None = None


@dataclass
class StageCommand:
    """One subprocess step in the reproduction pipeline."""

    stage: str
    dataset: str | None
    argv: list[str]
    status: str = "pending"
    returncode: int | None = None
    duration_sec: float | None = None
    cwd: Path | None = None
    on_screen: bool = False

    def label(self) -> str:
        return f"{self.stage} ({self.dataset})" if self.dataset else self.stage

    def to_dict(self, index: int) -> dict[str, object]:
        return {
            "index": index,
            "stage": self.stage,
            "dataset": self.dataset,
            "argv": list(self.argv),
            "command": shlex.join(self.argv),
            "status": self.status,
            "returncode": self.returncode,
            "duration_sec": (
                round(self.duration_sec, 4) if self.duration_sec is not None else None
            ),
        }


def parse_datasets(raw: Sequence[str] | None) -> list[str]:
    """Parse space- or comma-separated dataset names in deterministic order."""
    if raw is None:
        return list(ALL_DATASETS)

    parsed: list[str] = []
    for token in raw:
        for part in token.split(","):
            name = part.strip()
            if not name:
                continue
            if name not in ALL_DATASETS:
                allowed = ", ".join(ALL_DATASETS)
                raise ValueError(
                    f"Unsupported dataset {name!r}; expected a subset of: {allowed}"
                )
            if name not in parsed:
                parsed.append(name)

    if not parsed:
        allowed = ", ".join(ALL_DATASETS)
        raise ValueError(f"--datasets must specify at least one of: {allowed}")
    return parsed


def _first_existing_file(candidates: Sequence[Path]) -> Path | None:
    return next((path for path in candidates if path.is_file()), None)


def resolve_dataset_paths(data_root: Path, dataset: str) -> DatasetPaths:
    """Locate split directory and optional metadata files under ``data_root``."""
    root = data_root.resolve()
    split_candidates = (
        root / "splits_v2",
        root / "splits_v2" / dataset,
        root / dataset / "splits_v2",
        root / dataset,
        root,
    )
    marker = f"train_{dataset}.parquet"
    splits_dir = next((c for c in split_candidates if (c / marker).is_file()), None)
    if splits_dir is None:
        splits_dir = next((c for c in split_candidates[:-1] if c.is_dir()), root / "splits_v2")

    if dataset == "lfm_beyms":
        acoustic = _first_existing_file(
            (
                root / "lfm_beyms" / "extracted" / "LFM-BeyMS" / "creation" / "acoustic_features_lfm_id.tsv",
                root / "lfm_beyms" / "creation" / "acoustic_features_lfm_id.tsv",
                root / "LFM-BeyMS" / "creation" / "acoustic_features_lfm_id.tsv",
                root / "lfm_beyms" / "acoustic_features_lfm_id.tsv",
                root / "acoustic_features_lfm_id.tsv",
            )
        )
        artist = _first_existing_file(
            (
                root / "lfm_beyms" / "extracted" / "LFM-BeyMS" / "dataset" / "events.csv",
                root / "lfm_beyms" / "dataset" / "events.csv",
                root / "LFM-BeyMS" / "dataset" / "events.csv",
                root / "lfm_beyms" / "events.csv",
                root / "events.csv",
            )
        )
        return DatasetPaths(
            splits_dir=splits_dir,
            lfm_acoustic_tsv=acoustic,
            lfm_artist_file=artist,
        )

    if dataset == "music4all_onion":
        content_dir = next(
            (
                cand
                for cand in (root / "music4all_onion", root / "Music4All-Onion", root)
                if cand.is_dir()
                and all((cand / f).is_file() for f in M4A_REQUIRED_CONTENT_FILES)
            ),
            None,
        )
        artist = _first_existing_file(
            (
                root / "music4all_onion" / "id_information.tsv.bz2",
                root / "Music4All-Onion" / "id_information.tsv.bz2",
                root / "id_information.tsv.bz2",
            )
        )
        return DatasetPaths(
            splits_dir=splits_dir,
            m4a_content_dir=content_dir,
            m4a_artist_file=artist,
        )

    return DatasetPaths(splits_dir=splits_dir)


def downloaded_paths(work_dir: Path, dataset: str) -> DatasetPaths:
    """Where get_data.py and make_splits_v2.py put the files (they may not exist yet)."""
    root = work_dir.resolve()
    lfm, m4a = dataset == "lfm_beyms", dataset == "music4all_onion"
    return DatasetPaths(
        splits_dir=root / "splits_v2",
        lfm_acoustic_tsv=root / "lfm_beyms/creation/acoustic_features_lfm_id.tsv" if lfm else None,
        lfm_artist_file=root / "lfm_beyms/dataset/events.csv" if lfm else None,
        m4a_content_dir=root / "music4all_onion" if m4a else None,
    )


def _content_flags(dataset: str, paths: DatasetPaths) -> list[str]:
    """Content inputs only. The reported ablation used the universal taste profile, so
    passing an artist file to it would change the reported numbers."""
    if dataset == "lfm_beyms" and paths.lfm_acoustic_tsv is not None:
        return ["--lfm-acoustic-tsv", str(paths.lfm_acoustic_tsv)]
    if dataset == "music4all_onion" and paths.m4a_content_dir is not None:
        return ["--m4a-content-dir", str(paths.m4a_content_dir)]
    return []


def _metadata_flags(dataset: str, paths: DatasetPaths) -> list[str]:
    """Metadata flags for run_experiment (RQ2 needs the LFM artist file)."""
    flags: list[str] = []
    if dataset == "lfm_beyms":
        if paths.lfm_acoustic_tsv is not None:
            flags.extend(["--lfm-acoustic-tsv", str(paths.lfm_acoustic_tsv)])
        if paths.lfm_artist_file is not None:
            flags.extend(["--artist-file", str(paths.lfm_artist_file)])
    elif dataset == "music4all_onion":
        if paths.m4a_content_dir is not None:
            flags.extend(["--m4a-content-dir", str(paths.m4a_content_dir)])
        if paths.m4a_artist_file is not None:
            flags.extend(["--artist-file", str(paths.m4a_artist_file)])
    return flags


def _resolve_config_path(config_arg: Path, repo_root: Path) -> Path:
    if config_arg.is_file():
        return config_arg.resolve()
    repo_candidate = repo_root / config_arg
    return repo_candidate.resolve() if repo_candidate.is_file() else config_arg


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
        return True
    except ValueError:
        return False


def _make_slug(datasets: Sequence[str], *, tables_only: bool, dry_run: bool) -> str:
    if tables_only:
        base = "tables-only"
    elif len(datasets) == len(ALL_DATASETS) and set(datasets) == set(ALL_DATASETS):
        base = "all"
    else:
        base = "-".join(ds.replace("_", "-") for ds in datasets)
    return f"{base}-dry-run" if dry_run else base


def create_run_dir(
    out_root: Path,
    slug: str,
    *,
    now: datetime | None = None,
) -> Path:
    """Create a unique ``<out>/<YYMMDDHHMM>-<slug>/`` directory."""
    out_root.mkdir(parents=True, exist_ok=True)
    stem = f"{(now or datetime.now()).strftime('%y%m%d%H%M')}-{slug}"
    candidate = out_root / stem
    suffix = 2
    while candidate.exists():
        candidate = out_root / f"{stem}-{suffix}"
        suffix += 1
    candidate.mkdir(parents=True, exist_ok=False)
    return candidate


def raw_data_steps(
    work_dir: Path,
    data_scripts: Path,
    datasets: Sequence[str],
    python_executable: str = sys.executable,
) -> list[StageCommand]:
    """Download the raw files and build the splits in ``work_dir``; finished splits are not built again."""
    steps: list[StageCommand] = []
    for ds in datasets:
        splits = [work_dir / "splits_v2" / f"{part}_{ds}.parquet" for part in PARTITIONS]
        done = (work_dir / f"results_v2_{ds}.json").is_file() and all(p.is_file() for p in splits)
        steps.append(StageCommand(
            stage="download", dataset=ds, cwd=work_dir, on_screen=True,
            argv=[python_executable, str(data_scripts / "get_data.py"), "--only", ds],
        ))
        if done:  # make_splits_v2.py writes the results file last
            continue
        if ds == "music4all_onion":
            steps.append(StageCommand(stage="prepare_events", dataset=ds, cwd=work_dir, argv=[python_executable, str(data_scripts / "prep_m4a.py")]))
        steps.append(StageCommand(stage="build_splits", dataset=ds, cwd=work_dir, argv=[python_executable, str(data_scripts / "make_splits_v2.py"), SPLIT_NAMES[ds]]))
    return steps


def compare_step(run_dir: Path, reports_dir: Path, datasets: Sequence[str], tolerance: str, repo_root: Path, python_executable: str) -> StageCommand:
    return StageCommand(
        stage="compare_with_report",
        dataset=None,
        on_screen=False,
        argv=[python_executable, str(repo_root / "scripts" / "compare_with_report.py"), "--reports-dir", str(reports_dir),
              "--datasets", *datasets, "--tolerance", tolerance, "--output", str(run_dir / "comparison.md")],
    )


def build_plan(
    *,
    config_path: Path,
    run_dir: Path,
    datasets: Sequence[str],
    data_root: Path | None,
    tables_only: bool,
    repo_root: Path = REPO_ROOT,
    python_executable: str = sys.executable,
    expect_files: bool = False,
) -> tuple[list[StageCommand], list[dict[str, str]]]:
    """Build the ordered list of subprocess commands using real repository CLIs."""
    steps: list[StageCommand] = []
    skipped: list[dict[str, str]] = []
    tables_script = repo_root / "scripts" / "build_v10_tables.py"
    figures_script = repo_root / "scripts" / "build_v10_figures.py"
    mixed_script = repo_root / "scripts" / "build_mixed_table.py"
    tables_out = run_dir / "tables"
    figures_out = run_dir / "figures"

    if tables_only:
        docs_reports = repo_root / "docs" / "reports"
        steps.append(
            StageCommand(
                stage="build_tables",
                dataset=None,
                argv=[
                    python_executable,
                    str(tables_script),
                    "--input-dir",
                    str(docs_reports / "v10_summaries"),
                    "--output-dir",
                    str(tables_out),
                ],
            )
        )
        steps.append(
            StageCommand(
                stage="build_figures",
                dataset=None,
                argv=[
                    python_executable,
                    str(figures_script),
                    "--reports-dir",
                    str(docs_reports),
                    "--summaries-dir",
                    str(docs_reports / "t011_summaries"),
                    "--output-dir",
                    str(figures_out),
                ],
            )
        )
        steps.append(StageCommand(
            stage="build_mixed_table",
            dataset=None,
            argv=[python_executable, str(mixed_script), "--input-dir", str(docs_reports / "v11_summaries"),
                  "--output", str(tables_out / "v11_mixed_hybrid.tex")],
        ))
        steps.append(compare_step(run_dir, docs_reports, ALL_DATASETS, "0", repo_root, python_executable))
        return steps, skipped

    assert data_root is not None
    reports_dir = run_dir / "reports"
    t011_root = reports_dir / "t011_summaries"
    v10_root = reports_dir / "v10_summaries"

    for ds in datasets:
        paths = downloaded_paths(data_root, ds) if expect_files else resolve_dataset_paths(data_root, ds)
        exp_dir = t011_root / ds
        abl_dir = v10_root / ds
        meta_flags = _metadata_flags(ds, paths)

        verify_cmd = [
            python_executable,
            "-m",
            "src.verify_splits",
            "--dataset",
            ds,
            "--splits-dir",
            str(paths.splits_dir),
            "--output-json",
            str(reports_dir / f"verify_{ds}.json"),
        ]
        if ds == "lfm_beyms" and paths.lfm_acoustic_tsv is not None:
            verify_cmd.extend(["--lfm-acoustic-tsv", str(paths.lfm_acoustic_tsv)])
        if ds == "music4all_onion" and paths.m4a_artist_file is not None:
            verify_cmd.extend(["--m4a-artist-file", str(paths.m4a_artist_file)])
        steps.append(StageCommand(stage="verify_splits", dataset=ds, argv=verify_cmd))

        exp_cmd = [
            python_executable,
            "-m",
            "src.run_experiment",
            "--config",
            str(config_path),
            "--dataset",
            ds,
            "--splits-dir",
            str(paths.splits_dir),
            "--stage",
            "all",
            "--rqs",
            DATASET_RQS[ds],
            "--output-dir",
            str(exp_dir),
            *meta_flags,
        ]
        steps.append(StageCommand(stage="run_experiment", dataset=ds, argv=exp_cmd))

        abl_cmd = [
            python_executable,
            "-m",
            "src.ablation",
            "--config",
            str(config_path),
            "--dataset",
            ds,
            "--splits-dir",
            str(paths.splits_dir),
            "--val-params-json",
            str(exp_dir / "val_selected_params.json"),
            "--output-dir",
            str(abl_dir),
            "--beta",
            "0.5",
            "--n-bootstrap",
            "2000",
            *_content_flags(ds, paths),
        ]
        steps.append(StageCommand(stage="ablation", dataset=ds, argv=abl_cmd))

        mixed_cmd = [
            python_executable,
            "-m",
            "src.mixed_hybrid_eval",
            "--config",
            str(config_path),
            "--dataset",
            ds,
            "--splits-dir",
            str(paths.splits_dir),
            "--reports-dir",
            str(reports_dir),
            *_content_flags(ds, paths),
        ]
        steps.append(StageCommand(stage="mixed_hybrid", dataset=ds, argv=mixed_cmd))

    steps.append(
        StageCommand(
            stage="build_tables",
            dataset=None,
            argv=[
                python_executable,
                str(tables_script),
                "--input-dir",
                str(v10_root),
                "--output-dir",
                str(tables_out),
            ],
        )
    )

    if set(datasets) == set(ALL_DATASETS):
        steps.append(
            StageCommand(
                stage="build_figures",
                dataset=None,
                argv=[
                    python_executable,
                    str(figures_script),
                    "--reports-dir",
                    str(reports_dir),
                    "--summaries-dir",
                    str(t011_root),
                    "--output-dir",
                    str(figures_out),
                ],
            )
        )
        steps.append(StageCommand(
            stage="build_mixed_table",
            dataset=None,
            argv=[python_executable, str(mixed_script), "--input-dir", str(reports_dir / "v11_summaries"),
                  "--output", str(tables_out / "v11_mixed_hybrid.tex")],
        ))
    else:
        skipped.append(
            {
                "stage": "build_figures",
                "reason": (
                    "scripts/build_v10_figures.py requires all three datasets "
                    f"({', '.join(ALL_DATASETS)}); selected: {', '.join(datasets)}."
                ),
            }
        )

    steps.append(compare_step(run_dir, reports_dir, datasets, RERUN_TOLERANCE, repo_root, python_executable))
    return steps, skipped


def _write_run_artifacts(
    *,
    run_dir: Path,
    created_at_utc: str,
    config_path: Path,
    config_sha256: str,
    data_root: Path | None,
    datasets: Sequence[str],
    dry_run: bool,
    tables_only: bool,
    status: str,
    steps: Sequence[StageCommand],
    skipped: Sequence[dict[str, str]],
    log_lines: Sequence[str],
    failure_message: str | None = None,
) -> None:
    (run_dir / "run.log").write_text("\n".join(log_lines) + "\n", encoding="utf-8")

    commands_payload = {
        "created_at_utc": created_at_utc,
        "repo_root": str(REPO_ROOT),
        "run_dir": str(run_dir),
        "config_path": str(config_path),
        "config_sha256": config_sha256,
        "data_root": str(data_root) if data_root is not None else None,
        "datasets": list(datasets),
        "dry_run": dry_run,
        "tables_only": tables_only,
        "python_executable": sys.executable,
        "status": status,
        "steps": [step.to_dict(i) for i, step in enumerate(steps, start=1)],
        "skipped_steps": list(skipped),
    }
    (run_dir / "commands.json").write_text(
        json.dumps(commands_payload, indent=2) + "\n", encoding="utf-8"
    )

    mode = f"{'tables-only' if tables_only else 'full'}{' (dry-run)' if dry_run else ''}"
    note_lines = [
        f"# Reproduction Run — `{run_dir.name}`",
        "",
        f"- **Created (UTC):** `{created_at_utc}`",
        f"- **Mode:** `{mode}`",
        f"- **Status:** `{status}`",
        f"- **Config:** `{config_path}` (`sha256: {config_sha256[:12]}...`)",
        "- **Numbers against the report:** `comparison.md`",
        f"- **Data root:** `{data_root}`" if data_root is not None else "- **Data root:** `none (tables-only)`",
        (
            "- **Datasets:** `committed docs/reports summaries`"
            if tables_only
            else f"- **Datasets:** `{', '.join(datasets)}`"
        ),
        "- **Read-only guarantee:** `docs/reports/` was not modified; all outputs stay in this run directory.",
        "",
        "## Stages",
        "",
        "| # | Stage | Dataset | Status | Exit Code | Duration (s) |",
        "| ---: | :--- | :--- | :---: | ---: | ---: |",
    ]
    for i, step in enumerate(steps, start=1):
        rc_cell = "-" if step.returncode is None else str(step.returncode)
        dur_cell = "-" if step.duration_sec is None else f"{step.duration_sec:.2f}"
        note_lines.append(
            f"| {i} | `{step.stage}` | `{step.dataset or '-'}` | `{step.status}` | {rc_cell} | {dur_cell} |"
        )
    if skipped:
        note_lines.extend(["", "## Skipped Stages", ""])
        for item in skipped:
            note_lines.append(f"- **`{item['stage']}`:** {item['reason']}")
    if failure_message:
        note_lines.extend(["", "## Failure", "", f"```text\n{failure_message}\n```"])
    (run_dir / "note.md").write_text("\n".join(note_lines) + "\n", encoding="utf-8")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=(
            "Reproduce I2RS split verification, 5-seed experiments, ablation + "
            "significance tests, and paper tables/figures."
        )
    )
    parser.add_argument(
        "--data-root",
        type=Path,
        default=None,
        help="Root directory containing dataset splits_v2 and metadata files.",
    )
    parser.add_argument(
        "--from-raw",
        type=Path,
        default=None,
        metavar="DIR",
        help="Start from nothing: download the public raw data into DIR, build the splits there and run everything.",
    )
    parser.add_argument(
        "--data-scripts",
        type=Path,
        default=REPO_ROOT.parent / "data",
        help="Folder with get_data.py, prep_m4a.py and make_splits_v2.py (default: ../data, as in the package).",
    )
    parser.add_argument(
        "--datasets",
        nargs="+",
        default=None,
        help=(
            "Subset of datasets to run (lfm_beyms, yambda, music4all_onion); "
            "accepts space- or comma-separated names. Default: all."
        ),
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=DEFAULT_OUT,
        help="Output root directory for timestamped run folders (default: runs/).",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG,
        help="Path to frozen experiment YAML config (default: configs/experiment_v03.yaml).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print planned commands and write run metadata without executing subprocesses.",
    )
    parser.add_argument(
        "--tables-only",
        action="store_true",
        help="The default: rebuild tables and figures from the JSON files in docs/reports and compare them with the report (needs no dataset).",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        datasets = parse_datasets(args.datasets)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 2

    config_path = _resolve_config_path(args.config, REPO_ROOT)
    if not config_path.is_file():
        print(f"Error: config file not found: {args.config}", file=sys.stderr)
        return 2

    docs_reports_dir = (REPO_ROOT / "docs" / "reports").resolve()
    out_root = args.out.resolve()
    if _is_within(out_root, docs_reports_dir):
        print(
            f"Error: --out ({out_root}) must not point inside read-only {docs_reports_dir}.",
            file=sys.stderr,
        )
        return 2

    if sum((args.tables_only, args.from_raw is not None, args.data_root is not None)) > 1:
        print("Error: use only one of --tables-only, --from-raw and --data-root.", file=sys.stderr)
        return 2

    if args.from_raw is None and args.data_root is None:
        if args.datasets is not None:
            print("Error: --datasets needs --data-root or --from-raw; the check without data always covers all datasets.", file=sys.stderr)
            return 2
        args.tables_only = True

    data_root: Path | None = None
    raw_steps: list[StageCommand] = []
    if args.from_raw is not None:
        data_scripts = args.data_scripts.resolve()
        missing = [name for name in DATA_SCRIPTS if not (data_scripts / name).is_file()]
        if missing:
            print(f"Error: not found in {data_scripts}: {', '.join(missing)} (see --data-scripts).", file=sys.stderr)
            return 2
        data_root = args.from_raw.resolve()
        data_root.mkdir(parents=True, exist_ok=True)
        # The plan below looks for files that the first steps will create, so their places are fixed here.
        raw_steps = raw_data_steps(data_root, data_scripts, datasets)
    elif args.tables_only:
        missing_dirs = [
            p
            for p in (docs_reports_dir / "v10_summaries", docs_reports_dir / "t011_summaries")
            if not p.is_dir()
        ]
        if missing_dirs:
            missing_str = ", ".join(str(p) for p in missing_dirs)
            print(
                f"Error: --tables-only requires committed JSON directories: {missing_str}",
                file=sys.stderr,
            )
            return 2
    else:
        if not args.data_root.exists() or not args.data_root.is_dir():
            print(
                f"Error: --data-root does not exist or is not a directory: {args.data_root}",
                file=sys.stderr,
            )
            return 2
        data_root = args.data_root.resolve()

    created_at_utc = datetime.now(timezone.utc).isoformat()
    slug = _make_slug(datasets, tables_only=args.tables_only, dry_run=args.dry_run)
    run_dir = create_run_dir(out_root, slug)

    config_copy = run_dir / "config.yaml"
    shutil.copy2(config_path, config_copy)
    config_sha256 = hashlib.sha256(config_path.read_bytes()).hexdigest()

    steps, skipped = build_plan(
        config_path=config_copy,
        run_dir=run_dir,
        datasets=datasets,
        data_root=data_root,
        tables_only=args.tables_only,
        repo_root=REPO_ROOT,
        python_executable=sys.executable,
        expect_files=args.from_raw is not None,
    )
    steps = raw_steps + steps

    log_lines: list[str] = [
        f"Run directory: {run_dir}",
        f"Created (UTC): {created_at_utc}",
        f"Config: {config_path} (sha256={config_sha256})",
        f"Mode: {'tables-only' if args.tables_only else 'full'}{' (dry-run)' if args.dry_run else ''}",
    ]
    total = len(steps)

    if args.dry_run:
        for i, step in enumerate(steps, start=1):
            step.status = "dry_run"
            line = f"[{i}/{total}] {step.label()}: {shlex.join(step.argv)}"
            print(line)
            log_lines.append(line)
        for item in skipped:
            msg = f"[skip] {item['stage']}: {item['reason']}"
            print(msg)
            log_lines.append(msg)
        _write_run_artifacts(
            run_dir=run_dir,
            created_at_utc=created_at_utc,
            config_path=config_path,
            config_sha256=config_sha256,
            data_root=data_root,
            datasets=datasets,
            dry_run=True,
            tables_only=args.tables_only,
            status="dry_run",
            steps=steps,
            skipped=skipped,
            log_lines=log_lines,
        )
        return 0

    if not args.tables_only:
        (run_dir / "reports").mkdir(parents=True, exist_ok=True)

    failure_message: str | None = None
    exit_code = 0
    # One thread for the linear algebra library, as `implicit` asks; its own threads do the work.
    environment = {"OPENBLAS_NUM_THREADS": "1", "MKL_NUM_THREADS": "1", **os.environ, "PYTHONIOENCODING": "utf-8"}

    for i, step in enumerate(steps, start=1):
        cmd_str = shlex.join(step.argv)
        header = f"[{i}/{total}] Running {step.label()}: {cmd_str}"
        print(header, flush=True)
        log_lines.extend(["", header])

        t0 = time.monotonic()
        try:
            proc = subprocess.run(
                step.argv,
                cwd=str(step.cwd or REPO_ROOT),
                shell=False,
                capture_output=not step.on_screen,
                env=environment,
                text=True,
                encoding="utf-8",
                errors="replace",
                check=False,
            )
            step.duration_sec = time.monotonic() - t0
            step.returncode = int(proc.returncode)
            stdout_text = proc.stdout or ""
            stderr_text = proc.stderr or ""
        except OSError as exc:
            step.duration_sec = time.monotonic() - t0
            step.returncode = 1
            stdout_text = ""
            stderr_text = f"OSError executing command: {exc}\n"

        if stdout_text:
            log_lines.extend(["--- stdout ---", stdout_text.rstrip("\n")])
            if step.stage == "compare_with_report":
                print(stdout_text.rstrip("\n"))
        if stderr_text:
            log_lines.extend(["--- stderr ---", stderr_text.rstrip("\n")])

        if step.returncode != 0:
            step.status = "failed"
            for remaining in steps[i:]:
                remaining.status = "not_run"
            failure_message = (
                f"Stage {step.label()} failed with exit code {step.returncode}.\n"
                f"Command: {cmd_str}\n"
                f"See log: {run_dir / 'run.log'}"
            )
            log_lines.append(f"FAILED: {failure_message}")
            print(f"Error: {failure_message}", file=sys.stderr)
            exit_code = step.returncode
            break

        step.status = "ok"
        log_lines.append(f"OK (exit=0, duration={step.duration_sec:.2f}s)")

    if exit_code == 0:
        for item in skipped:
            msg = f"[skip] {item['stage']}: {item['reason']}"
            print(msg)
            log_lines.append(msg)

    _write_run_artifacts(
        run_dir=run_dir,
        created_at_utc=created_at_utc,
        config_path=config_path,
        config_sha256=config_sha256,
        data_root=data_root,
        datasets=datasets,
        dry_run=False,
        tables_only=args.tables_only,
        status="completed" if exit_code == 0 else "failed",
        steps=steps,
        skipped=skipped,
        log_lines=log_lines,
        failure_message=failure_message,
    )
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
