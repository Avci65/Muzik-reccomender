"""Unit and CLI tests for scripts/build_v10_tables.py."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from scripts.build_v10_tables import (
    build_ablation_rows,
    build_significance_rows,
    filter_compact_significance_rows,
    generate_tables,
    load_dataset_bundles,
    main,
)


def _make_ablation_json(
    dataset: str,
    *,
    base_cf: str = "binary",
    gamma: float = 0.2,
    has_content: bool = True,
    n_users_disc: int | None = 100,
    n_users_warm: int | None = 110,
    include_no_content: bool = True,
    taste_eq_no_entropy: bool = False,
) -> dict[str, Any]:
    base_metrics = {
        "ndcg@10": 0.0800,
        "recall@10": 0.0100,
        "avg_norm_pop@10": 0.7500,
        "catalog_coverage@10": 0.0200,
    }
    base_std = {
        "ndcg@10": 0.0005,
        "recall@10": 0.0001,
        "avg_norm_pop@10": 0.0003,
        "catalog_coverage@10": 0.0001,
    }
    taste_metrics = {
        "ndcg@10": 0.0804,
        "recall@10": 0.0102,
        "avg_norm_pop@10": 0.7400,
        "catalog_coverage@10": 0.0210,
    }
    summary: dict[str, Any] = {
        "als_raw": {"n_seeds": 5, "mean": dict(base_metrics), "std": dict(base_std)},
        "als_binary": {"n_seeds": 5, "mean": dict(base_metrics), "std": dict(base_std)},
        "als_log": {"n_seeds": 5, "mean": dict(base_metrics), "std": dict(base_std)},
        "item_knn": {
            "n_seeds": 5,
            "mean": {
                "ndcg@10": 0.0850,
                "recall@10": 0.0120,
                "avg_norm_pop@10": 0.5000,
                "catalog_coverage@10": 0.0600,
            },
            "std": {k: 0.0 for k in base_std},
        },
        "ablation_base_cf_only": {
            "n_seeds": 5,
            "mean": dict(base_metrics),
            "std": dict(base_std),
        },
        "ablation_taste_only": {
            "n_seeds": 5,
            "mean": dict(taste_metrics),
            "std": dict(base_std),
        },
        "ablation_no_entropy": {
            "n_seeds": 5,
            "mean": dict(taste_metrics)
            if taste_eq_no_entropy
            else {
                "ndcg@10": 0.0806,
                "recall@10": 0.0103,
                "avg_norm_pop@10": 0.7350,
                "catalog_coverage@10": 0.0220,
            },
            "std": dict(base_std),
        },
        "full_hybrid": {
            "n_seeds": 5,
            "mean": {
                "ndcg@10": 0.0810,
                "recall@10": 0.0105,
                "avg_norm_pop@10": 0.7300,
                "catalog_coverage@10": 0.0230,
            },
            "std": dict(base_std),
        },
    }
    if include_no_content:
        summary["ablation_no_taste"] = {
            "n_seeds": 5,
            "mean": dict(base_metrics),
            "std": dict(base_std),
        }
        summary["ablation_no_content"] = {
            "n_seeds": 5,
            "mean": dict(taste_metrics),
            "std": dict(base_std),
        }

    payload: dict[str, Any] = {
        "dataset": dataset,
        "config_sha256": "abcdef1234567890fedcba9876543210abcdef1234567890fedcba9876543210",
        "seeds": [42, 123, 2026, 7, 999],
        "ablation_hyperparams": {
            "base_cf": base_cf,
            "lambda1": 0.2,
            "beta": 0.5,
            "gamma": gamma,
            "has_content": has_content,
            "taste_source": "universal_mean_pop_pct_u",
        },
        "discovery_ablation_summary": summary,
    }
    if n_users_disc is not None:
        payload["n_users_discovery"] = n_users_disc
    if n_users_warm is not None:
        payload["n_users_full_warm"] = n_users_warm
    return payload


def _make_significance_json(
    n_users: int,
    *,
    with_conflict: bool,
    with_per_metric_diff: bool = False,
) -> dict[str, Any]:
    comparisons = [
        {
            "model_a": "full_hybrid",
            "model_b": "ablation_base_cf_only",
            "metric": "ndcg@10",
            "n_users": n_users,
            "mean_diff": 0.0010,
            "ci_low": 0.0002,
            "ci_high": 0.0018,
            "ci_excludes_zero": True,
            "p_value": 0.001,
            "p_holm_family": 0.002 if not with_conflict else 0.25,
            "p_holm_per_metric": 0.002 if not with_per_metric_diff else 0.02,
            "significant_family": not with_conflict,
            "significant_per_metric": (not with_conflict) if not with_per_metric_diff else True,
            "rank_biserial_r": 0.120,
            "rank_biserial_magnitude": "small",
        },
        {
            "model_a": "full_hybrid",
            "model_b": "ablation_base_cf_only",
            "metric": "avg_norm_pop@10",
            "n_users": n_users,
            "mean_diff": -0.0200,
            "ci_low": -0.0250,
            "ci_high": -0.0150,
            "ci_excludes_zero": True,
            "p_value": 0.0,
            "p_holm_family": 0.0,
            "p_holm_per_metric": 0.0,
            "significant_family": True,
            "significant_per_metric": True,
            "rank_biserial_r": -0.850,
            "rank_biserial_magnitude": "large",
        },
    ]
    return {
        "alpha": 0.05,
        "n_bootstrap": 2000,
        "n_comparisons_family": len(comparisons),
        "correction_method": "holm_bonferroni",
        "comparisons": comparisons,
    }


def _write_synthetic_dataset(
    root: Path,
    ds_key: str,
    ablation: dict[str, Any],
    sig_disc: dict[str, Any],
    sig_warm: dict[str, Any],
) -> None:
    ds_dir = root / ds_key
    ds_dir.mkdir(parents=True, exist_ok=True)
    (ds_dir / "ablation_summary.json").write_text(
        json.dumps(ablation, indent=2), encoding="utf-8"
    )
    (ds_dir / "significance_discovery.json").write_text(
        json.dumps(sig_disc, indent=2), encoding="utf-8"
    )
    (ds_dir / "significance_full_warm.json").write_text(
        json.dumps(sig_warm, indent=2), encoding="utf-8"
    )


def test_cli_generates_all_four_tables_and_checks_formatting(tmp_path: Path) -> None:
    in_dir = tmp_path / "summaries"
    out_dir = tmp_path / "tables"

    _write_synthetic_dataset(
        in_dir,
        "music4all_onion",
        _make_ablation_json("music4all_onion", base_cf="log", gamma=0.1, n_users_disc=500, n_users_warm=550),
        _make_significance_json(500, with_conflict=True, with_per_metric_diff=True),
        _make_significance_json(550, with_conflict=False),
    )
    _write_synthetic_dataset(
        in_dir,
        "lfm_beyms",
        _make_ablation_json("lfm_beyms", base_cf="binary", gamma=0.2, n_users_disc=200, n_users_warm=220),
        _make_significance_json(200, with_conflict=False),
        _make_significance_json(220, with_conflict=False),
    )
    _write_synthetic_dataset(
        in_dir,
        "yambda",
        _make_ablation_json(
            "yambda",
            base_cf="binary",
            gamma=0.0,
            has_content=False,
            n_users_disc=300,
            n_users_warm=320,
            include_no_content=False,
            taste_eq_no_entropy=True,
        ),
        _make_significance_json(300, with_conflict=False),
        _make_significance_json(320, with_conflict=False),
    )

    rc = main(["--input-dir", str(in_dir), "--output-dir", str(out_dir)])
    assert rc == 0

    abl_md = (out_dir / "v10_ablation.md").read_text(encoding="utf-8")
    abl_tex = (out_dir / "v10_ablation.tex").read_text(encoding="utf-8")
    sig_md = (out_dir / "v10_significance.md").read_text(encoding="utf-8")
    sig_tex = (out_dir / "v10_significance.tex").read_text(encoding="utf-8")
    sig_compact_tex = (out_dir / "v10_significance_compact.tex").read_text(encoding="utf-8")

    # Ablation formatting & columns
    assert "NDCG@10 (mean ± std)" in abl_md
    assert "Recall@10 (mean ± std)" in abl_md
    assert "AvgNormPop@10" in abl_md
    assert "Cov@10" in abl_md
    assert "0.0810 ± 0.0005" in abl_md
    assert r"0.0810 $\pm$ 0.0005" in abl_tex

    # LaTeX table contract
    assert r"\begin{table*}[t]" in abl_tex
    assert r"\label{tab:v10_ablation}" in abl_tex
    assert r"\end{table*}" in abl_tex
    assert r"\begin{table*}[t]" in sig_tex
    assert r"\label{tab:v10_significance}" in sig_tex
    assert r"\end{table*}" in sig_tex
    assert r"\begin{table*}[t]" in sig_compact_tex
    assert r"\label{tab:v10_significance_compact}" in sig_compact_tex
    assert r"\end{table*}" in sig_compact_tex

    # Yambda gamma=0 / no_content & taste_only == no_entropy notes
    assert "gamma=0" in abl_md
    assert "ablation_no_content" in abl_md
    assert r"\gamma=0" in abl_tex
    assert r"has\_content=false" in abl_tex
    assert "ablation_taste_only` == `ablation_no_entropy" in abl_md
    assert r"\texttt{ablation\_taste\_only} and \texttt{ablation\_no\_entropy} yield identical values" in abl_tex

    # Seed list, 8-char config SHA, n_users, taste_source in notes
    for text in (abl_md, abl_tex, sig_md, sig_tex, sig_compact_tex):
        assert "[42, 123, 2026, 7, 999]" in text
        assert "abcdef12" in text
    assert "500" in abl_md and "200" in abl_md and "300" in abl_md
    assert "universal_mean_pop_pct_u" in abl_md
    assert r"universal\_mean\_pop\_pct\_u" in abl_tex

    # Significance columns & both protocols
    assert "95% Bootstrap CI" in sig_md
    assert "Holm-adjusted p" in sig_md
    assert "Rank-biserial r" in sig_md
    assert "discovery" in sig_md and "full_warm" in sig_md
    assert r"95\% Bootstrap CI" in sig_tex
    assert r"Holm $p$" in sig_tex
    assert r"Rank-biserial $r$" in sig_tex

    # p_holm (<0.001 / 3 decimals), r (4 decimals), rounding + JSON path note, clarified † note
    assert "| <0.001 |" in sig_md
    assert "| 0.250 |" in sig_md
    assert "| 0.002 |" in sig_md
    assert "$<0.001$" in sig_tex
    assert " & 0.250 & " in sig_tex
    assert " & 0.002 & " in sig_tex
    assert "+0.1200 (small)" in sig_md
    assert "-0.8500 (large)" in sig_md
    assert "+0.1200 (small)" in sig_tex
    assert "-0.8500 (large)" in sig_tex
    assert "docs/reports/v10_summaries/*/significance_*.json" in sig_md
    assert r"docs/reports/v10\_summaries/*/significance\_*.json" in sig_tex
    assert r"docs/reports/v10\_summaries/*/significance\_*.json" in sig_compact_tex
    for text in (sig_md, sig_tex, sig_compact_tex):
        assert "Values are rounded" in text
        assert "ranks/median" in text
        assert "mean difference" in text

    # Conflict dagger appears on conflicting row (1 conflict row)
    assert "†" in sig_md
    assert "(1 rows)" in sig_md
    assert r"\dagger" in sig_tex
    assert "(1 rows)" in sig_tex
    assert "‡" in sig_md
    assert r"\ddagger" in sig_tex


def test_no_dagger_when_bootstrap_and_wilcoxon_agree(tmp_path: Path) -> None:
    in_dir = tmp_path / "summaries"
    out_dir = tmp_path / "tables"

    _write_synthetic_dataset(
        in_dir,
        "lfm_beyms",
        _make_ablation_json("lfm_beyms", n_users_disc=150, n_users_warm=160),
        _make_significance_json(150, with_conflict=False),
        _make_significance_json(160, with_conflict=False),
    )

    outputs = generate_tables(input_dir=in_dir, output_dir=out_dir)
    sig_md = outputs["significance_md"].read_text(encoding="utf-8")
    sig_tex = outputs["significance_tex"].read_text(encoding="utf-8")

    # Data rows should NOT contain † / \dagger when there is no conflict
    md_data_rows = [ln for ln in sig_md.splitlines() if ln.startswith("| LFM-BeyMS")]
    assert len(md_data_rows) == 4
    assert all("†" not in ln for ln in md_data_rows)
    assert "(0 rows)" in sig_md

    tex_data_rows = [
        ln for ln in sig_tex.splitlines() if r"\texttt{ndcg@10}" in ln or r"\texttt{avg\_norm\_pop@10}" in ln
    ]
    assert len(tex_data_rows) == 4
    assert all(r"\dagger" not in ln for ln in tex_data_rows)


def test_missing_n_users_falls_back_to_significance_then_missing_marker(tmp_path: Path) -> None:
    in_dir = tmp_path / "summaries"
    out_dir = tmp_path / "tables"

    # Case 1: n_users_discovery omitted in ablation_summary.json -> falls back to significance_discovery.json
    _write_synthetic_dataset(
        in_dir,
        "lfm_beyms",
        _make_ablation_json("lfm_beyms", n_users_disc=None, n_users_warm=None),
        _make_significance_json(4321, with_conflict=False),
        _make_significance_json(4399, with_conflict=False),
    )
    # Case 2: yambda has no significance files and no n_users_discovery -> [[MISSING:...]]
    yambda_dir = in_dir / "yambda"
    yambda_dir.mkdir(parents=True)
    (yambda_dir / "ablation_summary.json").write_text(
        json.dumps(
            _make_ablation_json(
                "yambda",
                gamma=0.0,
                has_content=False,
                n_users_disc=None,
                n_users_warm=None,
                include_no_content=False,
            )
        ),
        encoding="utf-8",
    )

    outputs = generate_tables(input_dir=in_dir, output_dir=out_dir)
    abl_md = outputs["ablation_md"].read_text(encoding="utf-8")
    assert "4,321" in abl_md
    assert "[[MISSING:yambda_n_users_discovery]]" in abl_md


def test_latex_has_no_unescaped_underscores_or_percents() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    real_in = repo_root / "docs" / "reports" / "v10_summaries"
    if not real_in.exists():
        pytest.skip("v10_summaries not present")

    bundles = load_dataset_bundles(real_in)
    abl_rows, abl_meta = build_ablation_rows(bundles)
    sig_rows, sig_meta = build_significance_rows(bundles)

    assert len(abl_rows) == 28  # 10 + 10 + 8
    assert len(sig_rows) == 93  # (24+9) + (24+9) + (18+9)
    compact_rows = filter_compact_significance_rows(sig_rows)
    assert len(compact_rows) == 45  # (12+3) * 3 datasets
    assert sum(1 for r in sig_rows if r["ci_conflict"]) == 13
    assert sum(1 for r in sig_rows if r["per_metric_diff"]) == 4

    for m in abl_meta:
        assert m["config_sha8"] == "16ededef"
        assert m["seeds"] == [42, 123, 2026, 7, 999]
    assert [m["n_users"] for m in abl_meta] == [112358, 4117, 9154]
    assert [m["n_users_full_warm"] for m in sig_meta] == [116322, 4147, 9211]

    for tex_name in ("v10_ablation.tex", "v10_significance.tex", "v10_significance_compact.tex"):
        tex_path = repo_root / "report" / "tables" / tex_name
        assert tex_path.exists()
        content = tex_path.read_text(encoding="utf-8")
        # Strip valid \label{...}, math-mode subscripts, and escaped \_ / \% before checking
        cleaned = re.sub(r"\\label\{[^}]*\}", "", content)
        cleaned = re.sub(r"\\_", "", cleaned)
        cleaned = re.sub(r"\\%", "", cleaned)
        cleaned = re.sub(r"\$[^$]*\$", "", cleaned)
        assert "_" not in cleaned, f"Unescaped underscore found in {tex_name}"
        assert "%" not in cleaned, f"Unescaped percent found in {tex_name}"

    full_tex = (repo_root / "report" / "tables" / "v10_significance.tex").read_text(encoding="utf-8")
    compact_tex = (repo_root / "report" / "tables" / "v10_significance_compact.tex").read_text(encoding="utf-8")
    assert "+0.0054 (neg.)" in full_tex
    assert "+0.0054 (neg.)" in compact_tex
    assert "$<0.001$" in compact_tex
    assert "Compact subset (45 of 93 rows" in compact_tex
    assert "0.00e+00" not in full_tex
    assert "0.00e+00" not in compact_tex
