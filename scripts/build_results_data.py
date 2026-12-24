"""Build demo/results_data.js for the evidence screen (demo/results.html).

    python -m scripts.build_results_data

Reads only the light JSON summaries under docs/reports/ (t011_summaries, v10_summaries and, when
present, v11_summaries). Every number on the evidence screen comes from these files. The output is a
plain script file so the page also works when opened by double click, without a server.
"""

from __future__ import annotations

import json
from pathlib import Path

DATASETS = {
    "lfm_beyms": "LFM-BeyMS",
    "yambda": "Yambda-50M",
    "music4all_onion": "Music4All-Onion",
}
RQ1_MODELS = ["random", "popularity", "item_knn", "als_binary", "als_raw", "als_log"]
DELTAS = ["0.0", "0.1", "0.2", "0.3", "0.5", "0.7", "1.0"]
METRICS = ["ndcg@10", "recall@10", "avg_norm_pop@10", "discovery_proportion@10"]
REPORTS = Path("docs/reports")
OUT = Path("demo/results_data.js")


def _cell(entry: dict) -> dict:
    return {
        m: {"mean": entry["mean"][m], "std": entry.get("std", {}).get(m, 0.0)}
        for m in METRICS
        if m in entry["mean"]
    }


def _popularity_taste(key: str) -> dict:
    """Popularity-profile taste (universal mean_pop_pct_u), the method the demo's Taste list uses.

    Source: docs/reports/v10_summaries/<dataset>/ablation_summary.json, variants
    ablation_taste_only and ablation_base_cf_only (same base ALS, taste step off).
    """
    doc = json.loads((REPORTS / "v10_summaries" / key / "ablation_summary.json").read_text("utf-8"))
    summary = doc["discovery_ablation_summary"]
    return {
        "taste": _cell(summary["ablation_taste_only"]),
        "base": _cell(summary["ablation_base_cf_only"]),
        "base_weighting": doc["ablation_hyperparams"]["base_cf"],
        "n_seeds": summary["ablation_taste_only"]["n_seeds"],
    }


def _params(key: str) -> dict:
    """Validation-selected settings, plus the taste weight used in the three-dataset ablation."""
    sel = json.loads((REPORTS / "t011_summaries" / key / "val_selected_params.json").read_text("utf-8"))
    abl = json.loads((REPORTS / "v10_summaries" / key / "ablation_summary.json").read_text("utf-8"))
    return {
        "als": {w: sel["als"][w]["hyperparams"] for w in ("binary", "raw", "log")},
        "taste_lambda1": sel.get("rq2", {}).get("lambda1"),
        "content_gamma": sel.get("rq3", {}).get("gamma"),
        "ablation": abl["ablation_hyperparams"],
    }


MIXED_VARIANTS = ["base_cf", "mixed_no_repeat", "mixed_hybrid", "repeat_delta_matched"]
MIXED_PAIRS = [("mixed_hybrid", "base_cf"), ("mixed_hybrid", "repeat_delta_matched")]


def _mixed(doc: dict) -> dict:
    """Mixed-hybrid summary from docs/reports/v11_summaries/<dataset>/mixed_hybrid.json."""
    out: dict = {
        "n_users": doc["n_users"],
        "merge_order": doc["merge_order"],
        "repeat_slots_at_10": doc["params"]["repeat_slots_at_10"],
        "variants": {v: _cell(doc["summary"][v]) for v in MIXED_VARIANTS},
        "tests": [],
    }
    for c in doc["significance"]["comparisons"]:
        if c["metric"] == "ndcg@10" and (c["model_a"], c["model_b"]) in MIXED_PAIRS:
            out["tests"].append(
                {
                    "a": c["model_a"],
                    "b": c["model_b"],
                    "mean_diff": c["mean_diff"],
                    "p_holm": c["p_holm_family"],
                    "significant": c["significant_family"],
                }
            )
    return out


def build() -> dict:
    data: dict = {"order": list(DATASETS), "datasets": {}, "source": "docs/reports/t011_summaries/*/summary_mean_std.json"}
    for key, label in DATASETS.items():
        summary = json.loads(
            (REPORTS / "t011_summaries" / key / "summary_mean_std.json").read_text("utf-8")
        )
        by_name = {(r["rq"], r["model_name"]): r for r in summary["results"]}
        entry: dict = {
            "label": label,
            "seeds": summary["seeds"],
            "params": _params(key),
            "n_users": by_name[("rq1", "als_log")]["n_users"],
            "rq1": {m: _cell(by_name[("rq1", m)]) for m in RQ1_MODELS},
            "rq4": {
                "delta": {d: _cell(by_name[("rq4", f"repeat_discovery_delta_{d}")]) for d in DELTAS},
                "unconstrained": _cell(by_name[("rq4", "repeat_discovery_unconstrained")]),
                "personal_frequency": _cell(by_name[("rq4", "personal_frequency")]),
            },
            "components": {},
        }
        for rq, name, tag in (
            ("rq2", "taste_aware", "taste"),
            ("rq3", "content_hybrid", "content"),
        ):
            if (rq, name) in by_name:
                entry["components"][tag] = _cell(by_name[(rq, name)])
                weighting = by_name[(rq, name)]["hyperparams"]["base_als_weighting"]
                entry["base_weighting"] = weighting  # the base ALS used by RQ2/RQ3 in this dataset
                entry["base"] = _cell(by_name[("rq1", f"als_{weighting}")])
        entry["popularity_taste"] = _popularity_taste(key)
        mixed_path = REPORTS / "v11_summaries" / key / "mixed_hybrid.json"
        entry["mixed_hybrid_available"] = mixed_path.exists()
        if mixed_path.exists():
            entry["mixed"] = _mixed(json.loads(mixed_path.read_text("utf-8")))
        data["datasets"][key] = entry
    return data


def main() -> None:
    OUT.write_text(
        "// Built by scripts/build_results_data.py from docs/reports JSON summaries.\n"
        "window.RESULTS_DATA = " + json.dumps(build(), indent=1, sort_keys=True) + ";\n",
        encoding="utf-8",
    )
    print(f"Wrote {OUT}")


if __name__ == "__main__":
    main()
