"""Build a clean, privacy-audited v1.0 submission zip archive for I2RS 2627F Group A.

Packages the course-mandated v1.0 submission hierarchy:
  I2RS_2627F_TermProject_A_v1.0.zip
  └─ I2RS_2627F_TermProject_A_v1.0/
     ├─ I2RS_2627F_TermProject_A_v1.0.pdf              (when --pdf or --include-pdf is used)
     ├─ I2RS_2627F_TermProject_A_v1.0_ai-log.md
     ├─ I2RS_2627F_TermProject_A_v1.0_revision-log.md
     └─ supplementary_material_v1.0/
        ├─ README.md                                   (generated: contents + git commit hash)
        ├─ configs/experiment_v03.yaml
        ├─ results/
        │  ├─ <dataset>_summary_table.md               (from docs/reports/t011_summaries/)
        │  ├─ <dataset>_ablation_table.md              (from docs/reports/v10_summaries/)
        │  ├─ <dataset>_significance_*.md              (from docs/reports/v10_summaries/)
        │  └─ v10_significance.md                      (from report/tables/v10_significance.md)
        └─ figures/
           ├─ fig_split_ratios.pdf
           ├─ fig_rq1_results.pdf
           ├─ fig_rq2_rq4.pdf
           ├─ fig_ablation.pdf
           └─ fig_significance.pdf

Enforces strict security and privacy gates:
  - Rejects .tex, .docx, .py, raw data extensions (.parquet, .tsv, .csv, .bz2, .npz),
    archives, binaries/models, and anything outside the explicit allowlist.
  - Scans included text files (.md, .txt, .yaml, .yml) and generated README.md for local
    absolute paths, personal email addresses, and Google Docs/Drive URLs.
  - Reports any unresolved [[MISSING:...]] placeholders as warnings (or errors with
    --strict-missing).

Usage:
    python scripts/make_v10_zip.py --dry-run
    python scripts/make_v10_zip.py --pdf report/v10_IEEE_REPORT.pdf
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
ARCHIVE_ROOT = "I2RS_2627F_TermProject_A_v1.0"
SUPPLEMENTARY_DIR = "supplementary_material_v1.0"

DEFAULT_OUTPUT = REPO_ROOT / "dist" / f"{ARCHIVE_ROOT}.zip"
DEFAULT_PDF_CANDIDATES: tuple[str, ...] = (
    f"report/{ARCHIVE_ROOT}.pdf",
    "report/v10_IEEE_REPORT.pdf",
)

PDF_ARCHIVE_NAME = f"{ARCHIVE_ROOT}.pdf"
AI_LOG_ARCHIVE_NAME = f"{ARCHIVE_ROOT}_ai-log.md"
REVISION_LOG_ARCHIVE_NAME = f"{ARCHIVE_ROOT}_revision-log.md"

AI_LOG_PRIMARY = "report/I2RS_2627F_GroupA_v10_AI_LOG.md"
AI_LOG_FALLBACK = "report/AI_LOG_v10.md"
REVISION_LOG_SOURCE = "report/v10_REVISION_LOG.md"
CONFIG_SOURCE = "configs/experiment_v03.yaml"
COMBINED_SIGNIFICANCE_SOURCE = "report/tables/v10_significance.md"

DATASETS: tuple[str, ...] = ("lfm_beyms", "music4all_onion", "yambda")
REQUIRED_FIGURES: tuple[str, ...] = (
    "fig_split_ratios.pdf",
    "fig_rq1_results.pdf",
    "fig_rq2_rq4.pdf",
    "fig_ablation.pdf",
    "fig_significance.pdf",
)

FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset({
    ".tex",
    ".docx",
    ".doc",
    ".py",
    ".pyc",
    ".pyo",
    ".parquet",
    ".tsv",
    ".csv",
    ".bz2",
    ".npz",
    ".gz",
    ".zip",
    ".tar",
    ".7z",
    ".pkl",
    ".joblib",
    ".pt",
    ".pth",
    ".h5",
    ".hdf5",
    ".env",
    ".key",
    ".pem",
})

TEXT_SCAN_EXTENSIONS: frozenset[str] = frozenset({".md", ".txt", ".yaml", ".yml", ".tex", ".bib"})

PRIVACY_PATTERNS: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("windows_abs_path", re.compile(r"(?<![A-Za-z0-9_])[A-Za-z]:[\\/][^\s\"'<>`]+")),
    ("unix_home_path", re.compile(r"(?<![A-Za-z0-9_])/(?:Users|home)/[^\s\"'<>`]+")),
    ("email_address", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("google_docs_url", re.compile(r"(?:docs|drive)\.google\.com", re.IGNORECASE)),
)

MISSING_MARKER_RE = re.compile(r"\[\[MISSING:[^\]]*\]\]")


@dataclass(frozen=True)
class AuditFinding:
    severity: str  # "ERROR" | "WARN"
    rel_path: str
    rule: str
    line_no: int | None
    detail: str


@dataclass(frozen=True)
class StagedEntry:
    arc_rel: str
    source_path: Path | None = None
    content: str | None = None

    @property
    def size_bytes(self) -> int:
        if self.content is not None:
            return len(self.content.encode("utf-8"))
        assert self.source_path is not None
        return self.source_path.stat().st_size


def _has_forbidden_suffix(path: Path) -> bool:
    """Reject forbidden extensions including compound suffixes like .tsv.bz2."""
    return any(s.lower() in FORBIDDEN_EXTENSIONS for s in path.suffixes)


def get_git_commit_hash(repo_root: Path) -> str:
    """Return HEAD commit hash via git rev-parse, or 'unknown' outside a git repo."""
    try:
        proc = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=repo_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError:
        return "unknown"
    if proc.returncode == 0 and proc.stdout.strip():
        return proc.stdout.strip()
    return "unknown"


def build_supplementary_readme(commit_hash: str, entries: list[StagedEntry]) -> str:
    """Generate a concise English README.md listing supplementary contents and commit hash."""
    supp_prefix = f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}/"
    supp_files = sorted(
        e.arc_rel[len(supp_prefix):]
        for e in entries
        if e.arc_rel.startswith(supp_prefix)
    )
    lines = [
        "# I2RS 2627F Group A — Term Project v1.0 Supplementary Material",
        "",
        "- **Course:** Introduction to Recommender Systems (I2RS 2627F)",
        "- **Group:** Group A",
        "- **Milestone:** v1.0",
        f"- **Repository Commit:** `{commit_hash}`",
        "",
        "## Contents",
        "",
        "- `configs/experiment_v03.yaml` — Frozen experimental protocol configuration.",
        "- `results/` — Per-dataset T-011 summary tables, v1.0 ablation and paired significance tables, and the combined v1.0 significance summary.",
        "- `figures/` — Vector PDF figures included in the report.",
        "",
        "### File Manifest",
        "",
    ]
    for rel in supp_files:
        lines.append(f"- `{rel}`")
    lines.append("")
    return "\n".join(lines)


def collect_package_entries(
    repo_root: Path,
    *,
    include_pdf: bool = False,
    pdf_path: Path | None = None,
) -> tuple[list[StagedEntry], list[AuditFinding]]:
    """Collect allowlisted archive entries and structural validation findings."""
    entries: list[StagedEntry] = []
    findings: list[AuditFinding] = []
    seen_arc: set[str] = set()

    def _add_file(src: Path, arc_rel: str) -> None:
        if _has_forbidden_suffix(src) or _has_forbidden_suffix(Path(arc_rel)):
            findings.append(
                AuditFinding("ERROR", arc_rel, "forbidden_extension", None, f"Forbidden file extension: {src.name}")
            )
            return
        if arc_rel not in seen_arc:
            entries.append(StagedEntry(arc_rel=arc_rel, source_path=src))
            seen_arc.add(arc_rel)

    def _require_file(rel_src: str, arc_rel: str) -> None:
        src = repo_root / rel_src
        if not src.is_file():
            findings.append(
                AuditFinding("WARN", rel_src, "missing_required_file", None, f"Expected file not found: {rel_src}")
            )
            return
        _add_file(src, arc_rel)

    # 1. Optional or explicit PDF
    if pdf_path is not None:
        resolved_pdf = pdf_path if pdf_path.is_absolute() else (repo_root / pdf_path)
        if not resolved_pdf.is_file():
            findings.append(
                AuditFinding("ERROR", pdf_path.as_posix(), "missing_pdf", None, "Provided --pdf file does not exist")
            )
        elif resolved_pdf.suffix.lower() != ".pdf" or _has_forbidden_suffix(resolved_pdf):
            findings.append(
                AuditFinding("ERROR", resolved_pdf.name, "invalid_pdf", None, "Provided --pdf is not a .pdf file")
            )
        else:
            _add_file(resolved_pdf, f"{ARCHIVE_ROOT}/{PDF_ARCHIVE_NAME}")
    elif include_pdf:
        found_pdf = next((repo_root / c for c in DEFAULT_PDF_CANDIDATES if (repo_root / c).is_file()), None)
        if found_pdf is not None:
            _add_file(found_pdf, f"{ARCHIVE_ROOT}/{PDF_ARCHIVE_NAME}")
        else:
            findings.append(
                AuditFinding(
                    "WARN",
                    f"{ARCHIVE_ROOT}/{PDF_ARCHIVE_NAME}",
                    "missing_optional_pdf",
                    None,
                    "Compiled PDF not found; continuing without PDF",
                )
            )

    # 2. Top-level AI log and revision log
    ai_primary = repo_root / AI_LOG_PRIMARY
    ai_fallback = repo_root / AI_LOG_FALLBACK
    if ai_primary.is_file():
        _add_file(ai_primary, f"{ARCHIVE_ROOT}/{AI_LOG_ARCHIVE_NAME}")
    elif ai_fallback.is_file():
        _add_file(ai_fallback, f"{ARCHIVE_ROOT}/{AI_LOG_ARCHIVE_NAME}")
    else:
        findings.append(
            AuditFinding(
                "WARN",
                AI_LOG_PRIMARY,
                "missing_required_file",
                None,
                f"Neither {AI_LOG_PRIMARY} nor {AI_LOG_FALLBACK} found",
            )
        )

    _require_file(REVISION_LOG_SOURCE, f"{ARCHIVE_ROOT}/{REVISION_LOG_ARCHIVE_NAME}")

    # 3. Supplementary config
    supp_base = f"{ARCHIVE_ROOT}/{SUPPLEMENTARY_DIR}"
    _require_file(CONFIG_SOURCE, f"{supp_base}/configs/experiment_v03.yaml")

    # 4. Supplementary results
    for dataset in DATASETS:
        _require_file(
            f"docs/reports/t011_summaries/{dataset}/summary_table.md",
            f"{supp_base}/results/{dataset}_summary_table.md",
        )
        _require_file(
            f"docs/reports/v10_summaries/{dataset}/ablation_table.md",
            f"{supp_base}/results/{dataset}_ablation_table.md",
        )
        v10_ds_dir = repo_root / "docs" / "reports" / "v10_summaries" / dataset
        sig_files = sorted(p for p in v10_ds_dir.glob("significance_*.md") if p.is_file()) if v10_ds_dir.is_dir() else []
        if not sig_files:
            findings.append(
                AuditFinding(
                    "WARN",
                    f"docs/reports/v10_summaries/{dataset}/significance_*.md",
                    "missing_required_file",
                    None,
                    f"No significance_*.md files found for dataset {dataset}",
                )
            )
        else:
            for sig_path in sig_files:
                _add_file(sig_path, f"{supp_base}/results/{dataset}_{sig_path.name}")

    _require_file(COMBINED_SIGNIFICANCE_SOURCE, f"{supp_base}/results/v10_significance.md")

    # 5. Supplementary figures
    for fig_name in REQUIRED_FIGURES:
        _require_file(f"report/figures/{fig_name}", f"{supp_base}/figures/{fig_name}")

    # 6. Generated supplementary README.md (inserted at start of supplementary_material_v1.0/)
    readme_arc = f"{supp_base}/README.md"
    commit_hash = get_git_commit_hash(repo_root)
    readme_entry = StagedEntry(
        arc_rel=readme_arc,
        content=build_supplementary_readme(
            commit_hash,
            [*entries, StagedEntry(arc_rel=readme_arc, content="")],
        ),
    )
    entries.append(readme_entry)

    return entries, findings


def scan_text_entries(
    entries: list[StagedEntry],
    *,
    strict_missing: bool = False,
) -> list[AuditFinding]:
    """Scan staged text files and generated content for privacy leaks and [[MISSING:...]] markers."""
    findings: list[AuditFinding] = []
    for entry in entries:
        ext = Path(entry.arc_rel).suffix.lower()
        if ext not in TEXT_SCAN_EXTENSIONS:
            continue
        if entry.content is not None:
            content = entry.content
        elif entry.source_path is not None:
            content = entry.source_path.read_text(encoding="utf-8", errors="replace")
        else:
            continue

        for line_no, line in enumerate(content.splitlines(), start=1):
            for rule_name, pattern in PRIVACY_PATTERNS:
                for match in pattern.finditer(line):
                    findings.append(
                        AuditFinding(
                            severity="ERROR",
                            rel_path=entry.arc_rel,
                            rule=rule_name,
                            line_no=line_no,
                            detail=f"Forbidden pattern matched: {match.group(0)!r}",
                        )
                    )
            for match in MISSING_MARKER_RE.finditer(line):
                findings.append(
                    AuditFinding(
                        severity="ERROR" if strict_missing else "WARN",
                        rel_path=entry.arc_rel,
                        rule="unresolved_missing_marker",
                        line_no=line_no,
                        detail=match.group(0),
                    )
                )
    return findings


def format_archive_tree(zip_name: str, entries: list[StagedEntry]) -> str:
    """Render an indented directory tree of staged archive paths."""
    use_utf8 = (sys.stdout.encoding or "").lower().startswith("utf")
    branch_mid = "├─ " if use_utf8 else "|-- "
    branch_end = "└─ " if use_utf8 else "`-- "
    vert_bar = "│  " if use_utf8 else "|  "
    spacer = "   "

    tree: dict[str, dict] = {}
    for entry in entries:
        node = tree
        for part in entry.arc_rel.split("/"):
            node = node.setdefault(part, {})

    def _sort_key(item: tuple[str, dict]) -> tuple[int, str]:
        name, children = item
        return (1 if children else 0, name)

    lines = [zip_name]

    def _walk(node: dict[str, dict], prefix: str) -> None:
        items = sorted(node.items(), key=_sort_key)
        for idx, (name, children) in enumerate(items):
            is_last = idx == len(items) - 1
            connector = branch_end if is_last else branch_mid
            suffix = "/" if children else ""
            lines.append(f"{prefix}{connector}{name}{suffix}")
            if children:
                child_prefix = prefix + (spacer if is_last else vert_bar)
                _walk(children, child_prefix)

    _walk(tree, "")
    return "\n".join(lines)


def build_zip(
    output_path: Path,
    *,
    repo_root: Path = REPO_ROOT,
    dry_run: bool = False,
    include_pdf: bool = False,
    pdf_path: Path | None = None,
    strict_missing: bool = False,
) -> int:
    entries, struct_findings = collect_package_entries(
        repo_root, include_pdf=include_pdf, pdf_path=pdf_path
    )
    text_findings = scan_text_entries(entries, strict_missing=strict_missing)
    all_findings = struct_findings + text_findings

    errors = [f for f in all_findings if f.severity == "ERROR"]
    warnings = [f for f in all_findings if f.severity == "WARN"]

    mode_label = "DRY-RUN" if dry_run else "BUILD"
    print(f"=== v1.0 Submission Packager ({mode_label}) ===")
    print(f"Target archive : {output_path.as_posix() if not dry_run else '(none — dry-run)'}")
    print(f"Files staged   : {len(entries)}")
    total_bytes = sum(e.size_bytes for e in entries)
    print(f"Total raw size : {total_bytes:,} bytes")
    print()
    print(format_archive_tree(output_path.name, entries))

    if warnings:
        print(f"\nWarnings ({len(warnings)}):")
        for w in warnings:
            loc = f"{w.rel_path}:{w.line_no}" if w.line_no is not None else w.rel_path
            print(f"  [WARN] {loc} [{w.rule}] {w.detail}")

    if errors:
        print(f"\nErrors ({len(errors)}):")
        for e in errors:
            loc = f"{e.rel_path}:{e.line_no}" if e.line_no is not None else e.rel_path
            print(f"  [ERROR] {loc} [{e.rule}] {e.detail}")
        print("\nPackaging ABORTED due to security/privacy or validation errors.")
        return 1

    missing_req = [w for w in warnings if w.rule == "missing_required_file"]
    if not dry_run and missing_req:
        print("\nPackaging ABORTED: required files are missing.")
        return 1

    if dry_run:
        print("\nDry-run PASSED (privacy/extension gates clean; no zip file written).")
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for entry in sorted(entries, key=lambda e: e.arc_rel):
            if entry.content is not None:
                zf.writestr(entry.arc_rel, entry.content.encode("utf-8"))
            else:
                assert entry.source_path is not None
                zf.write(entry.source_path, arcname=entry.arc_rel)
    print(f"\nCreated v1.0 submission zip: {output_path.name} ({output_path.stat().st_size:,} bytes)")
    return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Package I2RS Group A v1.0 report artifacts into a privacy-audited zip archive."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="Destination .zip path (ignored when --dry-run is set).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the archive tree and run all privacy/extension checks without writing a zip.",
    )
    parser.add_argument(
        "--include-pdf",
        action="store_true",
        help="Auto-include compiled report PDF if present under report/; warns if absent.",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=None,
        help=f"Explicit PDF path to include as {ARCHIVE_ROOT}/{PDF_ARCHIVE_NAME}.",
    )
    parser.add_argument(
        "--strict-missing",
        action="store_true",
        help="Fail with non-zero exit code if any [[MISSING:...]] marker remains in staged text files.",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    return build_zip(
        output_path=args.output,
        dry_run=args.dry_run,
        include_pdf=args.include_pdf,
        pdf_path=args.pdf,
        strict_missing=args.strict_missing,
    )


if __name__ == "__main__":
    sys.exit(main())
