"""Tests for scripts/make_v10_zip.py using synthetic repository fixtures."""

from __future__ import annotations

import zipfile
from pathlib import Path

import pytest

import scripts.make_v10_zip as make_v10_zip
from scripts.make_v10_zip import (
    ARCHIVE_ROOT,
    DATASETS,
    REQUIRED_FIGURES,
    SUPPLEMENTARY_DIR,
    build_zip,
)


def _write(path: Path, content: str = "clean content\n") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content.encode("utf-8"))
    return path


def _populate_fake_repo(root: Path, *, use_primary_ai_log: bool = True) -> Path:
    if use_primary_ai_log:
        _write(root / "report" / "I2RS_2627F_GroupA_v10_AI_LOG.md", "# Primary AI Log\n")
    else:
        _write(root / "report" / "AI_LOG_v10.md", "# Fallback AI Log\n")

    _write(root / "report" / "v10_REVISION_LOG.md", "# Revision Log\n")
    _write(root / "configs" / "experiment_v03.yaml", "protocol: FROZEN_T006_20261209\n")
    _write(root / "report" / "tables" / "v10_significance.md", "# Combined Significance\n")
    _write(root / "report" / "tables" / "v10_significance.tex", "\\begin{table}\\end{table}\n")
    _write(root / "report" / "v10_IEEE_REPORT.tex", "\\documentclass{IEEEtran}\n")
    _write(root / "report" / "draft.docx", "fake docx")
    _write(root / "src" / "helper.py", "print('hello')\n")

    for ds in DATASETS:
        _write(root / "docs" / "reports" / "t011_summaries" / ds / "summary_table.md", f"# {ds} summary\n")
        _write(root / "docs" / "reports" / "v10_summaries" / ds / "ablation_table.md", f"# {ds} ablation\n")
        _write(root / "docs" / "reports" / "v10_summaries" / ds / "significance_discovery.md", f"# {ds} sig disc\n")
        _write(root / "docs" / "reports" / "v10_summaries" / ds / "significance_full_warm.md", f"# {ds} sig fw\n")
        _write(root / "docs" / "reports" / "v10_summaries" / ds / "significance_discovery.json", "{}")

    for fig in REQUIRED_FIGURES:
        _write(root / "report" / "figures" / fig, "%PDF-1.4\n")

    # Extra figures and raw data files that must NEVER enter the zip
    _write(root / "report" / "figures" / "fig_extra.png", "png")
    _write(root / "data" / "raw.parquet", "parquet")

    return _write(root / "custom_report.pdf", "%PDF-1.4 fake pdf\n")


def test_build_zip_exact_v10_structure(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf_path = _populate_fake_repo(tmp_path, use_primary_ai_log=True)
    monkeypatch.setattr(make_v10_zip, "get_git_commit_hash", lambda _root: "abc123def456")

    out_zip = tmp_path / "dist" / f"{ARCHIVE_ROOT}.zip"
    rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=pdf_path)
    assert rc == 0
    assert out_zip.is_file()

    expected_members = {
        f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}.pdf",
        f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}_ai-log.md",
        f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}_revision-log.md",
        f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/README.md",
        f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/configs/experiment_v03.yaml",
        f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/results/v10_significance.md",
    }
    for ds in DATASETS:
        expected_members.update({
            f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/results/{ds}_summary_table.md",
            f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/results/{ds}_ablation_table.md",
            f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/results/{ds}_significance_discovery.md",
            f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/results/{ds}_significance_full_warm.md",
        })
    for fig in REQUIRED_FIGURES:
        expected_members.add(f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/figures/{fig}")

    with zipfile.ZipFile(out_zip, "r") as zf:
        names = set(zf.namelist())
        assert names == expected_members
        readme_text = zf.read(f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/README.md").decode("utf-8")
        assert "abc123def456" in readme_text
        assert "configs/experiment_v03.yaml" in readme_text
        assert "results/lfm_beyms_summary_table.md" in readme_text
        assert "figures/fig_rq1_results.pdf" in readme_text
        assert zf.read(f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}_ai-log.md").decode("utf-8") == "# Primary AI Log\n"


def test_ai_log_fallback_and_primary_precedence(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pdf_path = _populate_fake_repo(tmp_path, use_primary_ai_log=False)
    monkeypatch.setattr(make_v10_zip, "get_git_commit_hash", lambda _root: "deadbeef")

    out_zip = tmp_path / "dist" / "out.zip"
    rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=pdf_path)
    assert rc == 0

    with zipfile.ZipFile(out_zip, "r") as zf:
        assert zf.read(f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}_ai-log.md").decode("utf-8") == "# Fallback AI Log\n"

    # When primary also exists, primary takes precedence
    _write(tmp_path / "report" / "I2RS_2627F_GroupA_v10_AI_LOG.md", "# Primary Wins\n")
    rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=pdf_path)
    assert rc == 0
    with zipfile.ZipFile(out_zip, "r") as zf:
        assert zf.read(f"{ARCHIVE_ROOT}/{ARCHIVE_ROOT}_ai-log.md").decode("utf-8") == "# Primary Wins\n"


def test_rejects_forbidden_pdf_and_privacy_leaks(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _populate_fake_repo(tmp_path)
    out_zip = tmp_path / "dist" / "bad.zip"

    # Reject .tex / .docx / .py passed as --pdf
    for bad_name in ("bad.tex", "bad.docx", "bad.py", "data.parquet"):
        bad_file = _write(tmp_path / bad_name, "dummy")
        rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=bad_file)
        assert rc == 1
        assert not out_zip.exists()

    # Reject local absolute path and email in staged markdown/yaml
    pdf_path = _write(tmp_path / "ok.pdf", "%PDF-1.4\n")
    _write(tmp_path / "report" / "v10_REVISION_LOG.md", "Path: C:\\Users\\alice\\secret.txt\n")
    rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=pdf_path)
    assert rc == 1
    assert "windows_abs_path" in capsys.readouterr().out
    assert not out_zip.exists()

    _write(tmp_path / "report" / "v10_REVISION_LOG.md", "Contact: alice@example.com\n")
    rc = build_zip(out_zip, repo_root=tmp_path, pdf_path=pdf_path)
    assert rc == 1
    assert "email_address" in capsys.readouterr().out
    assert not out_zip.exists()


def test_dry_run_prints_tree_without_writing_zip(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    _populate_fake_repo(tmp_path)
    out_zip = tmp_path / "dist" / f"{ARCHIVE_ROOT}.zip"

    rc = build_zip(out_zip, repo_root=tmp_path, dry_run=True)
    assert rc == 0
    assert not out_zip.exists()

    stdout = capsys.readouterr().out
    assert f"{ARCHIVE_ROOT}.zip" in stdout
    assert f"{ARCHIVE_ROOT}/" in stdout
    assert f"{SUPPLEMENTARY_DIR}/" in stdout
    assert f"{ARCHIVE_ROOT}.pdf" not in stdout
    assert "lfm_beyms_summary_table.md" in stdout
    assert "v10_significance.md" in stdout
    assert "fig_rq2_rq4.pdf" in stdout


def test_strict_missing_gate(tmp_path: Path) -> None:
    pdf_path = _populate_fake_repo(tmp_path)
    _write(tmp_path / "report" / "I2RS_2627F_GroupA_v10_AI_LOG.md", "Date: [[MISSING:date]]\n")
    out_zip = tmp_path / "dist" / "out.zip"

    assert build_zip(out_zip, repo_root=tmp_path, dry_run=True, pdf_path=pdf_path) == 0
    assert build_zip(out_zip, repo_root=tmp_path, dry_run=True, pdf_path=pdf_path, strict_missing=True) == 1


def test_git_commit_hash_and_default_output() -> None:
    assert make_v10_zip.DEFAULT_OUTPUT.name == "I2RS_2627F_TermProject_A_v1.0.zip"
    assert make_v10_zip.DEFAULT_OUTPUT.parent.name == "dist"
    commit_hash = make_v10_zip.get_git_commit_hash(make_v10_zip.REPO_ROOT)
    assert len(commit_hash) == 40
    assert all(c in "0123456789abcdef" for c in commit_hash)
