"""The mixed-hybrid numbers in the report come from the committed summaries."""

import json
from pathlib import Path

import pytest

from scripts.build_mixed_table import DATASETS, OUT, ROOT, table

DOCS = {key: json.loads((ROOT / f"docs/reports/v11_summaries/{key}/mixed_hybrid.json").read_text(encoding="utf-8")) for key, _ in DATASETS}
TEX = (ROOT / "report/v11_IEEE_REPORT.tex").read_text(encoding="utf-8")


def test_committed_table_matches_the_summaries():
    assert OUT.read_text(encoding="utf-8") == table(DOCS)


@pytest.mark.parametrize("key", DOCS)
def test_numbers_in_the_text(key):
    mean = {name: v["mean"] for name, v in DOCS[key]["summary"].items()}
    abstract = TEX[TEX.index(r"\begin{abstract}"):TEX.index(r"\end{abstract}")]
    for name in ("base_cf", "mixed_hybrid", "repeat_delta_matched"):
        assert f"{mean[name]['ndcg@10']:.4f}" in abstract
    assert 0.515 <= mean["mixed_hybrid"]["ndcg@10"] / mean["base_cf"]["ndcg@10"] - 1 < 0.565
    assert abs(mean["mixed_no_repeat"]["ndcg@10"] - mean["base_cf"]["ndcg@10"]) < 0.00015
    section = TEX[TEX.index(r"\subsection{Mixed Hybrid}"):TEX.index(r"\subsection{Example Outputs")]
    for other in ("base_cf", "repeat_delta_matched"):
        row = next(r for r in DOCS[key]["significance"]["comparisons"]
                   if (r["model_a"], r["model_b"], r["metric"]) == ("mixed_hybrid", other, "ndcg@10"))
        assert f"{abs(row['mean_diff']):.4f}" in section and row["p_holm_family"] < 0.001
