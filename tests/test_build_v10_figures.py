"""Tests for scripts/build_v10_figures.py using synthetic small JSON fixtures."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from PIL import Image
import pytest

import scripts.build_v10_figures as build_v10_figures
from scripts.build_v10_figures import (
    DATASETS_ORDER,
    PNG_DPI,
    build_all_figures,
    build_fig_rq2_rq4,
    compute_split_ratios,
    load_summary_reports,
    main,
)


def _make_verify_json(dataset: str, scale: int = 1) -> dict[str, Any]:
    return {
        "dataset": dataset,
        "partitions": {
            "train": {"total_events": 720 * scale},
            "val": {"total_events": 80 * scale},
            "test": {"total_events": 200 * scale},
            "trainval": {"total_events": 800 * scale},
            "test_final": {"total_events": 200 * scale},
        },
        "passed": True,
    }


def _make_result_entry(
    rq: str,
    model_name: str,
    dataset: str,
    ndcg: float,
    pop: float,
    *,
    ndcg_std: float = 0.001,
    disc_prop: float | None = None,
    base_als_weighting: str | None = None,
) -> dict[str, Any]:
    mean: dict[str, float] = {
        "ndcg@10": ndcg,
        "avg_norm_pop@10": pop,
        "recall@10": ndcg * 0.2,
    }
    std: dict[str, float] = {
        "ndcg@10": ndcg_std,
        "avg_norm_pop@10": 0.0005,
        "recall@10": 0.0002,
    }
    if disc_prop is not None:
        mean["discovery_proportion@10"] = disc_prop
        std["discovery_proportion@10"] = 0.0

    hyperparams: dict[str, Any] = {}
    if base_als_weighting is not None:
        hyperparams["base_als_weighting"] = base_als_weighting

    return {
        "rq": rq,
        "model_name": model_name,
        "dataset": dataset,
        "mean": mean,
        "std": std,
        "hyperparams": hyperparams,
        "n_seeds": 5,
    }


def _make_summary_json(
    dataset: str,
    *,
    include_rq2: bool = True,
    include_rq3: bool = True,
    base_als_weighting: str = "binary",
) -> dict[str, Any]:
    results: list[dict[str, Any]] = [
        _make_result_entry("rq1", "random", dataset, 0.001, 0.20),
        _make_result_entry("rq1", "popularity", dataset, 0.030, 0.92),
        _make_result_entry("rq1", "item_knn", dataset, 0.095, 0.55),
        _make_result_entry("rq1", "als_binary", dataset, 0.090, 0.78),
        _make_result_entry("rq1", "als_raw", dataset, 0.085, 0.74),
        _make_result_entry("rq1", "als_log", dataset, 0.092, 0.76),
        _make_result_entry(
            "rq4",
            "repeat_discovery_delta_0.0",
            dataset,
            0.088,
            0.78,
            disc_prop=1.0,
            base_als_weighting=base_als_weighting,
        ),
        _make_result_entry(
            "rq4",
            "repeat_discovery_delta_0.5",
            dataset,
            0.220,
            0.79,
            disc_prop=0.5,
            base_als_weighting=base_als_weighting,
        ),
        _make_result_entry(
            "rq4",
            "repeat_discovery_delta_1.0",
            dataset,
            0.310,
            0.77,
            disc_prop=0.01,
            base_als_weighting=base_als_weighting,
        ),
        _make_result_entry(
            "rq4",
            "personal_frequency",
            dataset,
            0.520,
            0.60,
            disc_prop=0.01,
        ),
    ]
    if include_rq2:
        results.append(
            _make_result_entry(
                "rq2",
                "taste_aware",
                dataset,
                0.093,
                0.73,
                base_als_weighting=base_als_weighting,
            )
        )
    if include_rq3:
        results.append(
            _make_result_entry(
                "rq3",
                "content_hybrid",
                dataset,
                0.091,
                0.75,
                base_als_weighting=base_als_weighting,
            )
        )
    return {"dataset": dataset, "results": results}


def _populate_synthetic_reports(root: Path) -> tuple[Path, Path]:
    reports_dir = root / "reports"
    summaries_dir = reports_dir / "t011_summaries"
    reports_dir.mkdir(parents=True, exist_ok=True)

    configs = {
        "lfm_beyms": {"scale": 10_000, "rq2": True, "rq3": True, "als": "binary"},
        "yambda": {"scale": 50_000, "rq2": False, "rq3": False, "als": "binary"},
        "music4all_onion": {"scale": 200_000, "rq2": False, "rq3": True, "als": "log"},
    }
    for ds_key, _, _ in DATASETS_ORDER:
        cfg = configs[ds_key]
        verify_path = reports_dir / f"verify_{ds_key}.json"
        verify_path.write_text(
            json.dumps(_make_verify_json(ds_key, scale=cfg["scale"])),
            encoding="utf-8",
        )
        ds_summary_dir = summaries_dir / ds_key
        ds_summary_dir.mkdir(parents=True, exist_ok=True)
        summary_path = ds_summary_dir / "summary_mean_std.json"
        summary_path.write_text(
            json.dumps(
                _make_summary_json(
                    ds_key,
                    include_rq2=cfg["rq2"],
                    include_rq3=cfg["rq3"],
                    base_als_weighting=cfg["als"],
                )
            ),
            encoding="utf-8",
        )
    for key, _, _ in DATASETS_ORDER:
        folder = reports_dir / "v10_summaries" / key
        folder.mkdir(parents=True)
        variants = {}
        for i, name in enumerate(build_v10_figures.VARIANTS):
            if key == "yambda" and name in ("no_content", "no_taste"):
                continue
            variants["ablation_" + name if i else name] = {
                "mean": {"ndcg@10": .1 + i * .001, "avg_norm_pop@10": .7 + i * .002},
                "std": {"ndcg@10": .001, "avg_norm_pop@10": .002},
            }
        (folder / "ablation_summary.json").write_text(json.dumps({"discovery_ablation_summary": variants}))
        for regime in ("discovery", "full_warm"):
            rows = [
                dict(model_a=a, model_b=b, metric=m, mean_diff=.02, ci_low=.01, ci_high=.03,
                     p_holm_family=.1234, rank_biserial_r=.2345, significant_family=False,
                     ci_excludes_zero=True)
                for protocol, a, b, m, _ in build_v10_figures.CONTRASTS if protocol == regime
            ]
            (folder / f"significance_{regime}.json").write_text(json.dumps({"comparisons": rows}))
    return reports_dir, summaries_dir


def test_build_all_figures_creates_pdf_and_png(tmp_path: Path) -> None:
    reports_dir, summaries_dir = _populate_synthetic_reports(tmp_path)
    output_dir = tmp_path / "figures"

    created = build_all_figures(
        reports_dir=reports_dir,
        summaries_dir=summaries_dir,
        output_dir=output_dir,
    )

    expected_stems = (
        "fig_split_ratios",
        "fig_split_ratios_bars",
        "fig_rq1_results",
        "fig_rq2_rq4",
        "fig_ablation",
        "fig_significance",
    )
    expected_paths = []
    for stem in expected_stems:
        expected_paths.append(output_dir / f"{stem}.pdf")
        expected_paths.append(output_dir / f"{stem}.png")

    assert created == expected_paths
    for path in expected_paths:
        assert path.exists(), f"Expected figure missing: {path}"
        data = path.read_bytes()
        assert len(data) > 100
        if path.suffix == ".pdf":
            assert data.startswith(b"%PDF-")
        elif path.suffix == ".png":
            assert data.startswith(b"\x89PNG\r\n\x1a\n")

    with Image.open(output_dir / "fig_split_ratios.png") as im:
        width_in = im.width / PNG_DPI
        height_in = im.height / PNG_DPI
        assert width_in <= 3.50
        assert height_in <= 2.20


def test_cli_main_generates_figures_and_prints_caption_ratios(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    reports_dir, summaries_dir = _populate_synthetic_reports(tmp_path)
    output_dir = tmp_path / "cli_figures"

    rc = main(
        [
            "--reports-dir",
            str(reports_dir),
            "--summaries-dir",
            str(summaries_dir),
            "--output-dir",
            str(output_dir),
        ]
    )
    assert rc == 0
    for stem in (
        "fig_split_ratios",
        "fig_split_ratios_bars",
        "fig_rq1_results",
        "fig_rq2_rq4",
        "fig_ablation",
        "fig_significance",
    ):
        assert (output_dir / f"{stem}.pdf").is_file()
        assert (output_dir / f"{stem}.png").is_file()

    captured = capsys.readouterr().out
    assert "LFM-BeyMS: tune train=72.00% val=8.00% test=20.00%" in captured
    assert "final trainval=80.00% test_final=20.00%" in captured


def test_compute_split_ratios_reads_json_dynamically() -> None:
    verify_data = {
        "lfm_beyms": {
            "partitions": {
                "train": {"total_events": 600},
                "val": {"total_events": 150},
                "test": {"total_events": 250},
                "trainval": {"total_events": 750},
                "test_final": {"total_events": 250},
            }
        }
    }
    rows = compute_split_ratios(
        verify_data,
        datasets=(("lfm_beyms", "LFM-BeyMS", "LFM"),),
    )
    assert len(rows) == 1
    assert rows[0]["train_pct"] == pytest.approx(60.0)
    assert rows[0]["val_pct"] == pytest.approx(15.0)
    assert rows[0]["test_pct"] == pytest.approx(25.0)
    assert rows[0]["trainval_pct"] == pytest.approx(75.0)
    assert rows[0]["test_final_pct"] == pytest.approx(25.0)


def test_missing_verify_json_raises(tmp_path: Path) -> None:
    reports_dir = tmp_path / "empty_reports"
    summaries_dir = reports_dir / "t011_summaries"
    reports_dir.mkdir(parents=True, exist_ok=True)
    with pytest.raises(FileNotFoundError):
        build_all_figures(
            reports_dir=reports_dir,
            summaries_dir=summaries_dir,
            output_dir=tmp_path / "out",
        )


def test_fig_rq2_rq4_layout_and_personal_freq_separation(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _, summaries_dir = _populate_synthetic_reports(tmp_path)
    summary_data = load_summary_reports(summaries_dir)

    captured: dict[str, Any] = {}
    orig_save = build_v10_figures._save_figure

    def _capture_save(fig: Any, output_dir: Path, stem: str) -> tuple[Path, Path]:
        fig.canvas.draw()
        renderer = fig.canvas.get_renderer()
        captured["constrained"] = fig.get_constrained_layout()
        captured["legends_count"] = len(fig.legends)
        captured["axes_legends"] = [ax.get_legend() for ax in fig.axes]
        captured["leg_bbox"] = fig.legends[0].get_window_extent(renderer)
        captured["leg_texts_y"] = [
            t.get_window_extent(renderer).y0 for t in fig.legends[0].get_texts()
        ]
        captured["axes_info"] = []
        for ax in fig.axes:
            title_text = ax.get_title()
            title_bbox = ax.title.get_window_extent(renderer) if title_text else None
            lines_info = [
                {
                    "xdata": list(line.get_xdata()),
                    "linestyle": line.get_linestyle(),
                    "marker": line.get_marker(),
                    "mfc": line.get_markerfacecolor(),
                }
                for line in ax.get_lines()
            ]
            na_count = sum(1 for txt in ax.texts if txt.get_text() == "n/a")
            captured["axes_info"].append(
                {
                    "title": title_text,
                    "title_bbox": title_bbox,
                    "lines": lines_info,
                    "na_count": na_count,
                }
            )
        return orig_save(fig, output_dir, stem)

    monkeypatch.setattr(build_v10_figures, "_save_figure", _capture_save)
    pdf_path, png_path = build_fig_rq2_rq4(summary_data, tmp_path / "out")
    assert pdf_path.is_file()
    assert png_path.is_file()

    # Constrained layout + single-row shared figure legend above panel titles
    assert captured["constrained"] is True
    assert captured["legends_count"] == 1
    assert all(leg is None for leg in captured["axes_legends"])
    assert len(captured["leg_texts_y"]) == 6
    assert max(captured["leg_texts_y"]) - min(captured["leg_texts_y"]) < 2.0

    leg_bbox = captured["leg_bbox"]
    titled_axes = [a for a in captured["axes_info"] if a["title"]]
    assert [a["title"][:3] for a in titled_axes] == ["(a)", "(b)", "(c)"]
    for ax_info in titled_axes:
        assert leg_bbox.y0 > ax_info["title_bbox"].y1

    # Panel (a): lines stop at delta=1.0 (x=2); Pers.Freq (x=3) has markers only
    ax_a_info, ax_a_r_info = captured["axes_info"][0], captured["axes_info"][1]
    for info in (ax_a_info, ax_a_r_info):
        connected_lines = [
            ln for ln in info["lines"] if ln["linestyle"] not in ("None", "none", "")
        ]
        # Exclude the vertical separator line (x=[2.5, 2.5])
        data_lines = [ln for ln in connected_lines if len(ln["xdata"]) == 3]
        assert len(data_lines) == 3
        for ln in data_lines:
            assert max(float(x) for x in ln["xdata"]) == pytest.approx(2.0)

        pf_markers = [
            ln
            for ln in info["lines"]
            if ln["linestyle"] in ("None", "none", "")
            and ln["marker"] in ("o", "s", "^")
            and len(ln["xdata"]) == 1
            and float(ln["xdata"][0]) == pytest.approx(3.0)
        ]
        assert len(pf_markers) == 3
        if info is ax_a_info:
            assert all(ln["mfc"] != "white" for ln in pf_markers)
        else:
            assert all(ln["mfc"] == "white" for ln in pf_markers)

    # Panel (b): n/a labels preserved for missing RQ2/RQ3 entries (3 per subplot)
    assert sum(a["na_count"] for a in captured["axes_info"][2:]) == 6


def test_validation_fallback(tmp_path: Path) -> None:
    indexed = build_v10_figures._index_results(_make_summary_json("ds"))
    for entry in indexed.values():
        entry["hyperparams"].clear()
    path = tmp_path / "val_selected_params.json"
    with pytest.raises(FileNotFoundError):
        build_v10_figures._resolve_base_als_key(indexed, path)
    path.write_text(json.dumps({"best_rq1_als_weighting": "raw"}))
    assert build_v10_figures._resolve_base_als_key(indexed, path) == "als_raw"


def test_raw_ndcg_highlights(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from matplotlib.colors import to_rgba

    summaries = {}
    for i, (key, _, _) in enumerate(DATASETS_ORDER):
        summary = summaries[key] = _make_summary_json(key)
        idx = build_v10_figures._index_results(summary)
        idx["rq1", "item_knn"]["mean"]["ndcg@10"] = 0.09325922
        idx["rq1", "als_log"]["mean"]["ndcg@10"] = 0.09325922 if i == 0 else 0.09325211

    def capture(fig, output_dir, stem):
        green = to_rgba(build_v10_figures.PALETTE["green"])
        for i, ax in enumerate(fig.axes[::2]):
            winners = [bar.get_height() for bar in ax.patches if bar.get_facecolor()[:3] == green[:3]]
            assert winners == [0.09325922] * (2 if i == 0 else 1)
        build_v10_figures.plt.close(fig)
        return output_dir, output_dir

    monkeypatch.setattr(build_v10_figures, "_save_figure", capture)
    build_v10_figures.build_fig_rq1_results(summaries, tmp_path)
