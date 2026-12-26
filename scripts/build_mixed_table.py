"""Write the mixed-hybrid table of the report from ``docs/reports/v11_summaries/<dataset>/mixed_hybrid.json``.

    python -m scripts.build_mixed_table
"""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "report/tables/v11_mixed_hybrid.tex"
DATASETS = [("lfm_beyms", "LFM-BeyMS"), ("yambda", "Yambda-50M"), ("music4all_onion", "Music4All")]
VARIANTS = [("base_cf", "CF only"), ("mixed_no_repeat", "Mix without repeats"), ("mixed_hybrid", "Mixed hybrid"),
            ("repeat_delta_matched", "CF, same repeats"), ("personal_frequency", "PersonalFreq")]
METRICS = ["ndcg@10", "recall@10", "avg_norm_pop@10", "discovery_proportion@10"]


def table(summaries: dict[str, dict]) -> str:
    lines = [r"\begin{tabularx}{\columnwidth}{l*{4}{>{\raggedleft\arraybackslash}X}}", r"\toprule",
             r"\textbf{List} & \textbf{NDCG $\uparrow$} & \textbf{Recall $\uparrow$} & \textbf{Pop $\downarrow$} & \textbf{Disc $\uparrow$} \\"]
    for key, name in DATASETS:
        doc = summaries[key]
        slots = doc["params"]["repeat_slots_at_10"]
        lines += [r"\midrule", rf"\multicolumn{{5}}{{l}}{{\textbf{{{name}}}, {doc['n_users']:,} listeners, {slots} repeats of 10}} \\"]
        for n, (variant, label) in enumerate(VARIANTS):
            mean = doc["summary"][variant]["mean"]
            cells = [f"{mean[m]:.4f}" for m in METRICS]
            if variant == "mixed_hybrid":
                label = rf"\textbf{{{label}}}"
            lines.append((r"\zb " if n % 2 == 0 else "") + " & ".join([label, *cells]) + r" \\")
    return "\n".join([*lines, r"\bottomrule", r"\end{tabularx}"]) + "\n"


def main() -> None:
    read = lambda key: json.loads((ROOT / f"docs/reports/v11_summaries/{key}/mixed_hybrid.json").read_text(encoding="utf-8"))
    OUT.write_text(table({key: read(key) for key, _ in DATASETS}), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
