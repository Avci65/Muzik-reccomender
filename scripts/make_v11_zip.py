"""Build the v1.1 submission folder and zip in the layout of the assignment.

    python -m scripts.make_v11_zip --history DIR [DIR ...] [--splits-from DIR] [--song-catalog] [--draft]

Needs report/v11_IEEE_REPORT.pdf. ``--history`` names the folders with the submitted v0.1, v0.2, v0.3 and v1.0 zips.
``--splits-from`` names the folder with the split scripts of the team. ``--song-catalog`` adds the large optional demo files.
Without ``--draft`` the build stops when a field of the AI log is still open or an expected input is missing.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import zipfile
import zlib
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NAME = "I2RS_2627F_TermProject_A"
BASE = f"{NAME}_v1.1"
SUPP = "supplementary_material_v1.1"
DATASETS = ("lfm_beyms", "yambda", "music4all_onion")
VERSIONS = ("v0.1", "v0.2", "v0.3", "v1.0")
SPLIT_SCRIPTS = ("prep_m4a.py", "make_splits_v2.py")
TURKEY = timezone(timedelta(hours=3))
NOT_IN_CODE = {"scripts/make_v10_zip.py", "tests/test_make_v10_zip.py", "scripts/make_v11_zip.py", "tests/test_make_v11_zip.py", "scripts/get_data.py", "tests/test_get_data.py"}
RAW = {".parquet", ".csv", ".tsv", ".bz2", ".npz", ".npy", ".pkl", ".env", ".pyc", ".docx"}
PRIVATE = {
    "local path": re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/]+Users[\\/]|(?<![A-Za-z0-9_])/(?:Users|home)/\w"),
    "email address": re.compile(r"\b[\w.%+-]+@(?!example\.)[A-Za-z0-9-]+\.[A-Za-z]{2,}\b"),
    "secret": re.compile(r"client_secret\s*[=:]\s*['\"]?\w{16}", re.I),
}


def git(*args: str) -> str:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def tracked(*folders: str) -> list[str]:
    return [f for f in git("ls-files", *folders).splitlines() if f not in NOT_IN_CODE and not f.endswith(".gitkeep")]


def put(source: Path, target: Path) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, target)


def write(target: Path, text: str) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8", newline="\n")


def code_readme() -> str:
    """The English part of the repository README, with links that work inside the package."""
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    part = text[text.index("## Reproducing the results (v1.1)"):text.index("## Haberleşme ve Takip Dosyaları")]
    for folder in ("cards/", "demo/"):
        part = part.replace(f"]({folder}", f"](../{folder}").replace(f"`{folder}index.html`", f"`../{folder}index.html`")
    note = "The script that builds them from the raw files (`make_splits_v2.py`) is not part of this repository, so `--from-raw` in section 4 needs its folder in `--data-scripts`."
    assert note in part
    part = part.replace(note, "`--from-raw` in section 4 builds them with the scripts in `../data/`; `../data/README.md` lists the single steps.")
    assert "(in `scripts/`)" in part
    part = part.replace("(in `scripts/`)", "(in `../data/`)")
    return "# Code: Beyond Listening Counts, Group A\n\n" + part.rstrip() + "\n"


def started(manifests: list[dict]) -> datetime:
    return datetime.fromisoformat(min(m["timestamp_utc"] for m in manifests)).astimezone(TURKEY)


def build_runs(out: Path) -> list[str]:
    """One folder per stored run. No console log was kept, so run.log lists what the manifests recorded."""
    names, config = [], ROOT / "configs/experiment_v03.yaml"

    def folder(when: datetime, slug: str, note: list[str]) -> Path:
        path = out / f"{when:%y%m%d%H%M}-{slug}"
        names.append(path.name)
        write(path / "note.md", f"# {path.name}\n\n" + "\n".join(f"- {line}" for line in note) + "\n")
        put(config, path / "config.yaml")
        return path

    for dataset in DATASETS:
        slug, source = dataset.replace("_", "-"), ROOT / "docs/reports/t011_summaries" / dataset
        runs = [json.loads(p.read_text(encoding="utf-8")) for p in sorted(source.glob("per_run/*/manifest.json"))]
        runs.sort(key=lambda m: m["timestamp_utc"])
        first = runs[0]
        path = folder(started(runs), f"{slug}-five-seed", [
            f"What: RQ1 to RQ4 on {dataset}: settings chosen on validation data, then seeds 42, 123, 2026, 7 and 999 on the final test split.",
            f"Runs: {len(runs)}. Commit of the code: `{first['git_commit'][:7]}`. Python {first['python_version']}.",
            "Metrics: `metrics.json` (mean and std), `summary_table.md`, `per_run.json` (every manifest with its metrics).",
            "Log: the console output was not kept. `run.log` is built from the time stamps and durations in the manifests.",
        ])
        put(source / "summary_mean_std.json", path / "metrics.json")
        for extra in ("summary_table.md", "val_selected_params.json"):
            put(source / extra, path / extra)
        write(path / "per_run.json", json.dumps(runs, indent=1) + "\n")
        write(path / "run.log", "".join(
            f"{m['timestamp_utc'][:19]}Z  {m['run_id']}  total {m['timing_sec']['total_sec']:.0f} s\n" for m in runs))

        for version, slug_end, title in (("v10", "ablation-tests", "Leave-one-out ablation and paired user-level tests"),
                                         ("v11", "mixed-hybrid", "Mixed hybrid, five seeds, no tuning")):
            source_dir = ROOT / f"docs/reports/{version}_summaries" / dataset
            relative = source_dir.relative_to(ROOT).as_posix()
            commit, when = git("log", "--diff-filter=A", "--format=%h %cI", "--", relative).splitlines()[-1].split()
            path = folder(datetime.fromisoformat(when).astimezone(TURKEY), f"{slug}-{slug_end}", [
                f"What: {title} on {dataset}.",
                f"The start time was not recorded. The folder name uses the time of commit `{commit}`, which added the results.",
                "Log: the console output was not kept.",
            ])
            main = "ablation_summary.json" if version == "v10" else "mixed_hybrid.json"
            for file in sorted(source_dir.iterdir()):
                put(file, path / ("metrics.json" if file.name == main else file.name))
            write(path / "run.log", f"{when}  results added in commit {commit}; console output not kept\n")
    return names


def add_history(out: Path, folders: list[Path], problems: list[str]) -> None:
    for version in VERSIONS:
        file = next((f / f"{NAME}_{version}.zip" for f in folders if (f / f"{NAME}_{version}.zip").is_file()), None)
        if file is None:
            problems.append(f"history: {NAME}_{version}.zip not found")
            continue
        with zipfile.ZipFile(file) as archive:
            for info in archive.infolist():
                parts = Path(info.filename).parts[1:]  # without the outer folder of that version
                if info.is_dir() or not parts:
                    continue
                if ".." in parts:
                    raise ValueError(f"unsafe name in {file.name}: {info.filename}")
                target = out / version / Path(*parts)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(archive.read(info))
    if (out / "v0.2").is_dir():  # v0.2 was submitted without a revision log; the file says that it was written later
        put(ROOT / "report/v02_REVISION_LOG.md", out / "v0.2" / f"{NAME}_v0.2_revision-log.md")


def pdf_pages(path: Path) -> int:
    """Number of pages; LaTeX keeps the page objects in compressed streams."""
    data = path.read_bytes()
    found = len(re.findall(rb"/Type\s*/Page\b", data))
    for stream in re.finditer(rb"stream\r?\n", data):
        try:
            found += len(re.findall(rb"/Type\s*/Page\b", zlib.decompressobj().decompress(data[stream.end():])))
        except zlib.error:
            pass
    return found


def check(top: Path) -> list[str]:
    """Raw data and private details that must not be handed in. The submitted earlier versions are left as they were."""
    found = []
    for file in sorted(p for p in top.rglob("*") if p.is_file()):
        name = file.relative_to(top).as_posix()
        if "/history/" in name:
            continue
        if RAW & {s.lower() for s in file.suffixes}:
            found.append(f"{name}: raw data or private file type")
        if file.name == "playlist_data.js" or file.suffix in {".js", ".html"} and re.search(r"DEMO_DATA\.users\.\w+ = ", file.read_text(encoding="utf-8", errors="replace")):
            found.append(f"{name}: profile of a real person")
        if file.suffix in {".md", ".txt", ".py", ".tex", ".bib", ".yaml", ".json", ".js", ".html", ".log"} and "/tests/" not in name:
            text = file.read_text(encoding="utf-8", errors="replace")
            found += [f"{name}: {rule} ({m.group(0)[:40]})" for rule, pattern in PRIVATE.items() if (m := pattern.search(text))]
    return found


def build(out: Path, history: list[Path], splits: Path | None, song_catalog: bool) -> tuple[Path, list[str]]:
    top, problems = out / BASE, []
    if top.exists():
        shutil.rmtree(top)  # an earlier build of this script
    supp = top / SUPP

    report = ROOT / "report"
    for source, target in ((report / "v11_IEEE_REPORT.pdf", f"{BASE}.pdf"), (report / "I2RS_2627F_GroupA_v11_AI_LOG.md", f"{BASE}_ai-log.md"),
                           (report / "v11_REVISION_LOG.md", f"{BASE}_revision-log.md")):
        if source.is_file():
            put(source, top / target)
        else:
            problems.append(f"missing: {source.relative_to(ROOT).as_posix()}")
    log = top / f"{BASE}_ai-log.md"
    rows = [line for line in log.read_text(encoding="utf-8").splitlines() if line.startswith("|")] if log.is_file() else []
    open_fields = sum("[[TO CONFIRM" in line for line in rows)
    if open_fields:
        problems.append(f"AI log: {open_fields} rows with an open [[TO CONFIRM]] field")
    if (report / "v11_IEEE_REPORT.pdf").is_file() and (pages := pdf_pages(report / "v11_IEEE_REPORT.pdf")) != 8:
        problems.append(f"the report has {pages} pages; it must be full and at most 8")

    tex = (report / "v11_IEEE_REPORT.tex").read_text(encoding="utf-8")
    put(report / "v11_IEEE_REPORT.tex", supp / "paper_source/v11_IEEE_REPORT.tex")
    put(report / "references.bib", supp / "paper_source/references.bib")
    for used in re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}|\\input\{([^}]+)\}", tex):
        name = used[0] or used[1]
        put(report / name, supp / "paper_source" / name)

    add_history(supp / "history", history, problems)

    code = supp / "code"
    for name in tracked("configs", "src", "scripts", "tests", "docs/reports"):
        put(ROOT / name, code / name)
    put(ROOT / "requirements.txt", code / "requirements.txt")
    write(code / "README.md", code_readme())
    write(code / "COMMIT", git("rev-parse", "HEAD") + "\n")  # read by src/models/als.py outside git
    put(report / "v11_IEEE_REPORT.tex", code / "report/v11_IEEE_REPORT.tex")  # the tests compare it with the results
    # the metric tests with a hand-computed example, and their output
    done = subprocess.run([sys.executable, "-m", "pytest", "-v", "-p", "no:cacheprovider", "tests/test_evaluator.py"], cwd=ROOT, capture_output=True, encoding="utf-8")
    write(code / "tests/metric_test_output.txt", done.stdout.replace(str(ROOT), ".").replace(str(Path(sys.executable)), "python"))
    if done.returncode:
        problems.append("tests/test_evaluator.py does not pass")

    for name in tracked("report/tables"):
        put(ROOT / name, code / name)

    for name in tracked("cards"):
        put(ROOT / name, supp / name)
    if not (supp / "cards/decision_log.md").is_file():
        problems.append("missing: cards/decision_log.md is not in git yet")
    runs = build_runs(supp / "runs")

    write(supp / "data/README.md", DATA_README)
    put(ROOT / "scripts/get_data.py", supp / "data/get_data.py")
    for name in SPLIT_SCRIPTS:
        if splits and (splits / name).is_file():
            put(splits / name, supp / "data" / name)
        else:
            problems.append(f"data: {name} not given (--splits-from)")

    for name in tracked("demo"):
        put(ROOT / name, supp / name)
    # demo/playlist_data.js holds the listening data of real people: it stays on this computer.
    for name, wanted in (("catalog_data.js", song_catalog), ("turkish_data.js", song_catalog)):
        if wanted and (ROOT / "demo" / name).is_file():
            put(ROOT / "demo" / name, supp / "demo" / name)
        elif wanted:
            problems.append(f"missing: demo/{name}")

    subprocess.run([sys.executable, str(ROOT / "sunum_final_v3/build.py"), "--demo", f"{SUPP}/demo/index.html",
                    "--out", str(top / f"{NAME}_presentation.html")], cwd=ROOT, check=True, capture_output=True)
    write(supp / "README.md", SUPP_README.format(commit=git("rev-parse", "--short", "HEAD"), runs="\n".join(f"- `runs/{n}/`" for n in runs)))
    return top, problems + check(top)


DATA_README = """# Data

**The data is not needed to check the report**: the results of all runs are in `../code/docs/reports/`, see `../README.md`. This folder is only for training the models again.

No raw data is included. Sources, licences and sizes are in `../cards/dataset_card.md`.

One command in `../code/` does everything below: `python scripts/run_all.py --from-raw <empty folder>`.

To do it step by step, copy the three scripts of this folder into an empty working folder and run them there, with the packages of `../code/requirements.txt`:

```powershell
python get_data.py --check
python get_data.py
python prep_m4a.py
python make_splits_v2.py m4a
python make_splits_v2.py lfm
python make_splits_v2.py yambda
```

1. `get_data.py` downloads the raw files (about 6 GB) from their official pages, checks them against the published checksums and puts them in place. `--check` only compares the file sizes on the servers. Sources: Music4All-Onion, Zenodo, DOI 10.5281/zenodo.15394646; LFM-BeyMS, Zenodo, DOI 10.5281/zenodo.3784765; Yambda-50M, Hugging Face `yandex/yambda`, file `flat/50m/listens.parquet`.
2. `prep_m4a.py` and `make_splits_v2.py` build the splits in `splits_v2/`.
3. The working folder is then the data root of `../code/README.md`, section 4: `python scripts/run_all.py --data-root <working folder>`.

The download script was tested with small local files, and the addresses and sizes were checked on 28 December 2026. For the reported runs the same files were downloaded by hand.
"""

SUPP_README = """# Supplementary material, v1.1, Group A

Repository commit: `{commit}`

| Folder | Content |
|---|---|
| `paper_source/` | LaTeX source of the report, figures, tables and `references.bib` |
| `history/` | The submitted versions v0.1, v0.2, v0.3 and v1.0. The revision log of v0.2 was written afterwards, on 28 December 2026; everything else is as submitted |
| `code/` | Source code, tests and the one-command runner; start with `code/README.md` |
| `data/` | How to get the data and build the splits |
| `runs/` | Settings, metrics and a note for each run |
| `cards/` | Dataset card, metric card and decision log |
| `demo/` | The demo; double-click `demo/index.html` |

The AI usage log is next to the report. There are no longer AI conversations to add, so there is no `AI/` folder.

## Checking the report

**No dataset and no download is needed.** In `code/`:

```powershell
python scripts/compare_with_report.py
```

This needs only Python and takes a few seconds: it compares 165 numbers printed in the report with the stored results of the runs. To rebuild the tables and figures as well (about one minute, after `pip install -r requirements.txt`):

```powershell
python scripts/run_all.py
```

Optional: `python scripts/run_all.py --from-raw <empty folder>` trains every model again from the public raw data. It downloads about 6 GB and runs for many hours; `code/README.md`, section 4, describes it.

## Runs

{runs}
"""


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--history", type=Path, nargs="+", default=[])
    parser.add_argument("--splits-from", type=Path)
    parser.add_argument("--song-catalog", action="store_true")
    parser.add_argument("--draft", action="store_true", help="write the zip even when something is still open")
    parser.add_argument("--out", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    top, problems = build(args.out, args.history, args.splits_from, args.song_catalog)
    for problem in problems:
        print("OPEN:", problem)
    if problems and not args.draft:
        print("No zip written.")
        return 1
    target = args.out / f"{BASE}{'_DRAFT' if problems else ''}.zip"
    files = sorted(p for p in top.rglob("*") if p.is_file())
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for file in files:
            archive.write(file, file.relative_to(args.out).as_posix())
    print(f"{target.name}: {len(files)} files, {target.stat().st_size / 1e6:.1f} MB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
