"""Compare results with the numbers printed in the report, and write one line for every number.

Needs only Python: no packages, no dataset, no download.

    python scripts/compare_with_report.py                          # the results in docs/reports
    python scripts/compare_with_report.py --reports-dir runs/<run>/reports --tolerance 0.002

The printed numbers are read from the LaTeX source of the report (Tables II, IV and V, and the RQ2-RQ4 numbers of
Section VI), so nothing is typed twice. The means of Table IV and Section VI are calculated here from the result
file of each of the five seeds (``per_run/``). A result is

    same       it rounds to the printed number
    close      it differs from the printed number by at most --tolerance (new training only)
    DIFFERENT  anything else

Exit code: 0 when nothing is DIFFERENT, 1 otherwise. ``run_all.py`` calls this script as its last step.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Callable, NamedTuple

ROOT = Path(__file__).resolve().parents[1]
NAMES = {"lfm_beyms": "LFM-BeyMS", "yambda": "Yambda-50M", "music4all_onion": "Music4All"}
MODELS = {"Random": "random", "Popularity": "popularity", "ItemKNN": "item_knn", "ALS-Binary": "als_binary", "ALS-Raw": "als_raw", "ALS-Log": "als_log"}
LISTS = {"CF only": "base_cf", "Mix without repeats": "mixed_no_repeat", "Mixed hybrid": "mixed_hybrid", "CF, same quota": "repeat_delta_matched", "PersonalFreq": "personal_frequency"}


class Check(NamedTuple):
    place: str
    dataset: str
    what: str
    printed: str
    found: float

    def verdict(self, tolerance: float) -> str:
        number = self.printed.replace(",", "")
        digits = len(number.partition(".")[2])
        if f"{self.found:.{digits}f}" == number:
            return "same"
        return "close" if digits and abs(self.found - float(number)) <= tolerance else "DIFFERENT"


def five_seed_mean(read: Callable, key: str, rq: str, model: str) -> dict[str, float]:
    """Mean over the result files of the single runs; the stored mean when those files are not there."""
    folder = f"t011_summaries/{key}"
    result = next(r for r in read(f"{folder}/summary_mean_std.json")["results"] if r["rq"] == rq and r["model_name"] == model)
    try:
        runs = [read(f"{folder}/per_run/{run}/metrics.json")["metrics"] for run in result["run_ids"]]
    except FileNotFoundError:
        return result["mean"]
    return {metric: sum(run[metric] for run in runs) / len(runs) for metric in runs[0]}


def cells(line: str) -> list[str]:
    """The cells of one LaTeX table row without their formatting."""
    line = line.replace(r"\zb", "").replace(r"\\", "").replace(r"\%", "")
    line = re.sub(r"\\multirow\{[^}]*\}\{\*\}\{([^}]*)\}", r"\1", line)
    line = re.sub(r"\\textbf\{([^}]*)\}", r"\1", line)
    return [cell.strip() for cell in line.split("&")]


def between(text: str, start: str, end: str) -> str:
    begin = text.index(start)
    return text[begin:text.index(end, begin)]


def table_ii(tex: str, read: Callable, datasets: list[str]) -> list[Check]:
    out = []
    for line in between(tex, r"\label{tab:dataset_stats}", r"\end{table}").splitlines():
        row = cells(line)
        key = next((k for k, name in NAMES.items() if len(row) == 6 and row[0].startswith(name)), None)
        if key not in datasets:
            continue
        parts = read(f"verify_{key}.json")["partitions"]
        fit, test = parts["trainval"], parts["test_final"]
        found = [fit["users"], fit["items"], fit["total_events"], test["total_events"], 100 * fit["sparsity"]]
        out += [Check("Table II", key, what, *pair) for what, *pair in zip(("users", "items", "trainval rows", "test_final rows", "sparsity %"), row[1:], found)]
    return out


def table_iv(tex: str, read: Callable, datasets: list[str]) -> list[Check]:
    out, block = [], []
    for line in between(tex, r"\label{tab:rq1_results}", r"\end{table*}").splitlines():
        row = cells(line)
        if len(row) != 7 or row[2] not in MODELS:
            continue
        block.append(row)
        key = next((k for k, name in NAMES.items() if row[0] == name), None)
        if key is None:  # the name of the dataset stands in the last row of its block
            continue
        if key in datasets:
            results = {r["model_name"]: r for r in read(f"t011_summaries/{key}/summary_mean_std.json")["results"] if r["rq"] == "rq1"}
            out.append(Check("Table IV", key, "listeners", row[1], results["als_log"]["n_users"]))
            for name, printed in ((r[2], r[3:]) for r in block):
                mean = five_seed_mean(read, key, "rq1", MODELS[name])
                for metric, value in zip(("ndcg@10", "recall@10", "avg_norm_pop@10", "catalog_coverage@10"), printed):
                    out.append(Check("Table IV", key, f"{name} {metric}", value, mean[metric]))
        block = []
    return out


def table_v(tex: str, read: Callable, datasets: list[str]) -> list[Check]:
    out, key, data = [], None, {}
    for line in tex.splitlines():
        heading = re.search(r"\\multicolumn\{5\}\{l\}\{\\textbf\{([^}]*)\}, ([\d,]+) listeners", line)
        if heading:
            key = next(k for k, name in NAMES.items() if name == heading[1])
            if key in datasets:
                data = read(f"v11_summaries/{key}/mixed_hybrid.json")
                out.append(Check("Table V", key, "listeners", heading[2], data["n_users"]))
        row = cells(line)
        if key in datasets and len(row) == 5 and row[0] in LISTS:
            mean = data["summary"][LISTS[row[0]]]["mean"]
            for metric, value in zip(("ndcg@10", "recall@10", "avg_norm_pop@10", "discovery_proportion@10"), row[1:]):
                out.append(Check("Table V", key, f"{row[0]} {metric}", value, mean[metric]))
    return out


def section_vi(tex: str, read: Callable, datasets: list[str]) -> list[Check]:
    """The RQ2, RQ3 and RQ4 numbers of the conclusion. The sentence must be in the report as written here."""
    number = r"([\d.]+)"
    claims = [
        (rf"\({number}\$\\to\${number}\) without", [("lfm_beyms", "rq1", "als_binary", "avg_norm_pop@10"), ("lfm_beyms", "rq2", "taste_aware", "avg_norm_pop@10")]),
        (rf"loss \({number} vs\.\\ {number}\)", [("lfm_beyms", "rq2", "taste_aware", "ndcg@10"), ("lfm_beyms", "rq1", "als_binary", "ndcg@10")]),
        (rf"match base CF \({number} vs\.\\ {number} on LFM-BeyMS; {number} vs\.\\ {number} on", [
            ("lfm_beyms", "rq3", "content_hybrid", "ndcg@10"), ("lfm_beyms", "rq1", "als_binary", "ndcg@10"),
            ("music4all_onion", "rq3", "content_hybrid", "ndcg@10"), ("music4all_onion", "rq1", "als_log", "ndcg@10")]),
        (rf"pure content is weak \({number}--{number}\)", [("lfm_beyms", "rq3", "content_only", "ndcg@10"), ("music4all_onion", "rq3", "content_only", "ndcg@10")]),
        (rf"PersonalFreq reaches {number}--{number},", [("music4all_onion", "rq4", "personal_frequency", "ndcg@10"), ("yambda", "rq4", "personal_frequency", "ndcg@10")]),
    ]
    out, conclusion = [], tex[tex.index(r"\section{Conclusion}"):]
    for pattern, sources in claims:
        match = re.search(pattern, conclusion)
        if not match:
            raise SystemExit(f"Sentence not found in Section VI: {pattern}")
        for printed, (key, rq, model, metric) in zip(match.groups(), sources):
            if key in datasets:
                mean = five_seed_mean(read, key, rq, model)
                out.append(Check("Section VI", key, f"{rq.upper()} {model} {metric}", printed, mean[metric]))
    return out


def find_report() -> Path:
    places = [ROOT / "report/v11_IEEE_REPORT.tex", ROOT.parent / "paper_source/v11_IEEE_REPORT.tex"]
    return next((p for p in places if p.is_file()), places[0])


def collect(reports: Path, report: Path, datasets: list[str]) -> list[Check]:
    tex = report.read_text(encoding="utf-8")
    mixed = (report.parent / "tables/v11_mixed_hybrid.tex").read_text(encoding="utf-8")

    def read(name: str) -> dict:
        return json.loads((reports / name).read_text(encoding="utf-8"))

    return [*table_ii(tex, read, datasets), *table_iv(tex, read, datasets), *table_v(mixed, read, datasets), *section_vi(tex, read, datasets)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--reports-dir", type=Path, default=ROOT / "docs/reports")
    parser.add_argument("--report", type=Path, default=find_report(), help="LaTeX source of the report")
    parser.add_argument("--datasets", nargs="+", choices=list(NAMES), default=list(NAMES))
    parser.add_argument("--tolerance", type=float, default=0.0, help="largest difference that counts as close (default: 0)")
    parser.add_argument("--output", type=Path, help="write every number to this Markdown file")
    args = parser.parse_args(argv)

    checks = collect(args.reports_dir, args.report, args.datasets)
    verdicts = [check.verdict(args.tolerance) for check in checks]
    lines = ["Numbers printed in the report against the results", ""]
    for place in dict.fromkeys(check.place for check in checks):
        here = [v for check, v in zip(checks, verdicts) if check.place == place]
        lines.append(f"- {place}: {len(here)} numbers, {here.count('same')} same, {here.count('close')} close, {here.count('DIFFERENT')} different")
    wrong = verdicts.count("DIFFERENT")
    lines += ["", f"Result: {'all ' + str(len(checks)) + ' numbers agree with the report' if not wrong else str(wrong) + ' of ' + str(len(checks)) + ' numbers differ from the report'} (tolerance {args.tolerance:g})."]
    print("\n".join(lines))
    rows = [f"| {c.place} | {NAMES[c.dataset]} | {c.what} | {c.printed} | {c.found:.6g} | {v} |" for c, v in zip(checks, verdicts)]
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        head = ["", "| Place | Dataset | Number | Report | Result | |", "|---|---|---|---:|---:|---|"]
        args.output.write_text("# " + "\n".join(lines + head + rows) + "\n", encoding="utf-8")
    for row, verdict in zip(rows, verdicts):
        if verdict == "DIFFERENT":
            print(row)
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
