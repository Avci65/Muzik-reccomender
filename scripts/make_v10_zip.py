"""Build a clean, privacy-audited v1.0 submission zip archive for I2RS 2627F Group A.

Collects strictly allowlisted v1.0 report artifacts:
  - report/v10_IEEE_REPORT.tex
  - report/tables/v10_ablation.{tex,md}
  - report/tables/v10_significance.{tex,md}
  - report/figures/* (image/vector assets only)
  - report/AI_LOG_v10.md
  - report/v10_IEEE_REPORT.pdf (optional via --include-pdf / --pdf; warns if absent)

Enforces strict security and privacy gates:
  - Rejects raw data extensions (.parquet, .tsv, .bz2, .npz, .csv), Word files (.docx),
    archives, binaries/models, and anything outside the explicit allowlist.
  - Scans included text files (.tex, .md, .txt, .bib) for local absolute paths, personal
    email addresses, and Google Docs/Drive URLs.
  - Reports any unresolved [[MISSING:...]] placeholders as warnings (or errors with
    --strict-missing).

Usage:
    python scripts/make_v10_zip.py --dry-run --include-pdf
    python scripts/make_v10_zip.py --include-pdf --output dist/I2RS_2627F_GroupA_v10.zip
"""

from __future__ import annotations

import argparse
import re
import sys
import zipfile
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT = REPO_ROOT / "dist" / "I2RS_2627F_GroupA_v10_submission.zip"
DEFAULT_PDF = REPO_ROOT / "report" / "v10_IEEE_REPORT.pdf"

FORBIDDEN_EXTENSIONS: frozenset[str] = frozenset({
    ".parquet",
    ".tsv",
    ".bz2",
    ".npz",
    ".csv",
    ".docx",
    ".doc",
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

ALLOWED_FIGURE_EXTENSIONS: frozenset[str] = frozenset({".png", ".svg", ".pdf", ".eps"})
TEXT_SCAN_EXTENSIONS: frozenset[str] = frozenset({".tex", ".md", ".txt", ".bib"})

REQUIRED_FILES: tuple[str, ...] = (
    "report/v10_IEEE_REPORT.tex",
    "report/tables/v10_ablation.tex",
    "report/tables/v10_ablation.md",
    "report/tables/v10_significance.tex",
    "report/tables/v10_significance.md",
    "report/AI_LOG_v10.md",
)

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


def _has_forbidden_suffix(path: Path) -> bool:
    """Reject forbidden extensions including compound suffixes like .tsv.bz2."""
    return any(s.lower() in FORBIDDEN_EXTENSIONS for s in path.suffixes)


def collect_package_files(
    repo_root: Path,
    *,
    include_pdf: bool,
    pdf_path: Path | None,
) -> tuple[list[tuple[Path, str]], list[AuditFinding]]:
    """Collect allowlisted (source_path, archive_rel_path) entries and structural findings."""
    entries: list[tuple[Path, str]] = []
    findings: list[AuditFinding] = []
    seen_arc: set[str] = set()

    def _add(src: Path, arc_rel: str) -> None:
        if _has_forbidden_suffix(src):
            findings.append(
                AuditFinding("ERROR", arc_rel, "forbidden_extension", None, f"Forbidden file extension: {src.name}")
            )
            return
        if arc_rel not in seen_arc:
            entries.append((src, arc_rel))
            seen_arc.add(arc_rel)

    for rel in REQUIRED_FILES:
        src = repo_root / rel
        if not src.is_file():
            findings.append(
                AuditFinding("WARN", rel, "missing_required_file", None, "Expected file does not exist yet")
            )
            continue
        _add(src, rel)

    figures_dir = repo_root / "report" / "figures"
    if figures_dir.is_dir():
        for child in sorted(figures_dir.iterdir()):
            if not child.is_file():
                continue
            rel = child.relative_to(repo_root).as_posix()
            if _has_forbidden_suffix(child):
                findings.append(
                    AuditFinding("ERROR", rel, "forbidden_extension", None, f"Forbidden file in figures/: {child.name}")
                )
                continue
            if child.suffix.lower() not in ALLOWED_FIGURE_EXTENSIONS:
                findings.append(
                    AuditFinding("WARN", rel, "skipped_non_figure", None, f"Excluded non-figure asset: {child.name}")
                )
                continue
            _add(child, rel)
    else:
        findings.append(
            AuditFinding("WARN", "report/figures", "missing_figures_dir", None, "report/figures directory not found")
        )

    if include_pdf:
        resolved_pdf = pdf_path if pdf_path is not None else (repo_root / "report" / "v10_IEEE_REPORT.pdf")
        if resolved_pdf.is_file():
            if resolved_pdf.suffix.lower() != ".pdf" or _has_forbidden_suffix(resolved_pdf):
                findings.append(
                    AuditFinding("ERROR", resolved_pdf.name, "invalid_pdf", None, "Provided --pdf is not a .pdf file")
                )
            else:
                arc_name = f"report/{resolved_pdf.name}"
                _add(resolved_pdf, arc_name)
        else:
            findings.append(
                AuditFinding(
                    "WARN",
                    "report/v10_IEEE_REPORT.pdf",
                    "missing_optional_pdf",
                    None,
                    "Compiled PDF not found; continuing without PDF (compile v10_IEEE_REPORT.tex before final submission)",
                )
            )

    return entries, findings


def scan_text_files(
    entries: list[tuple[Path, str]],
    *,
    strict_missing: bool = False,
) -> list[AuditFinding]:
    """Scan included text files for privacy leaks, local paths, and [[MISSING:...]] markers."""
    findings: list[AuditFinding] = []
    for src, arc_rel in entries:
        if src.suffix.lower() not in TEXT_SCAN_EXTENSIONS:
            continue
        content = src.read_text(encoding="utf-8", errors="replace")
        for line_no, line in enumerate(content.splitlines(), start=1):
            for rule_name, pattern in PRIVACY_PATTERNS:
                for match in pattern.finditer(line):
                    findings.append(
                        AuditFinding(
                            severity="ERROR",
                            rel_path=arc_rel,
                            rule=rule_name,
                            line_no=line_no,
                            detail=f"Forbidden pattern matched: {match.group(0)!r}",
                        )
                    )
            for match in MISSING_MARKER_RE.finditer(line):
                findings.append(
                    AuditFinding(
                        severity="ERROR" if strict_missing else "WARN",
                        rel_path=arc_rel,
                        rule="unresolved_missing_marker",
                        line_no=line_no,
                        detail=match.group(0),
                    )
                )
    return findings


def build_zip(
    output_path: Path,
    *,
    repo_root: Path = REPO_ROOT,
    dry_run: bool = False,
    include_pdf: bool = False,
    pdf_path: Path | None = None,
    strict_missing: bool = False,
) -> int:
    entries, struct_findings = collect_package_files(
        repo_root, include_pdf=include_pdf, pdf_path=pdf_path
    )
    text_findings = scan_text_files(entries, strict_missing=strict_missing)
    all_findings = struct_findings + text_findings

    errors = [f for f in all_findings if f.severity == "ERROR"]
    warnings = [f for f in all_findings if f.severity == "WARN"]

    mode_label = "DRY-RUN" if dry_run else "BUILD"
    print(f"=== v1.0 Submission Packager ({mode_label}) ===")
    print(f"Target archive : {output_path.as_posix() if not dry_run else '(none — dry-run)'}")
    print(f"Files staged   : {len(entries)}")
    total_bytes = 0
    for src, arc_rel in entries:
        sz = src.stat().st_size
        total_bytes += sz
        print(f"  + {arc_rel} ({sz:,} bytes)")
    print(f"Total raw size : {total_bytes:,} bytes")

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

    # On real build (non-dry-run), refuse to write if any REQUIRED_FILES are missing.
    missing_req = [w for w in warnings if w.rule == "missing_required_file"]
    if not dry_run and missing_req:
        print("\nPackaging ABORTED: required files are missing (run scripts/build_v10_tables.py first).")
        return 1

    if dry_run:
        print("\nDry-run PASSED (privacy/extension gates clean; no zip file written).")
        return 0

    output_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output_path, mode="w", compression=zipfile.ZIP_DEFLATED) as zf:
        for src, arc_rel in entries:
            zf.write(src, arcname=arc_rel)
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
        help="List staged files and run all privacy/extension checks without writing a zip.",
    )
    parser.add_argument(
        "--include-pdf",
        action="store_true",
        help="Include report/v10_IEEE_REPORT.pdf (or --pdf) if present; warns without crashing if absent.",
    )
    parser.add_argument(
        "--pdf",
        type=Path,
        default=None,
        help=f"Optional explicit PDF path (default: {DEFAULT_PDF.relative_to(REPO_ROOT).as_posix()}).",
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
