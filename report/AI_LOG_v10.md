# AI Usage & Multi-Agent Collaboration Log — I2RS 2627F Group A (v1.0)

> **Purpose:** Transparent, auditable record of all AI tools, multi-agent workflows, independent cross-verification audits, and human-in-the-loop quality controls used through the final **v1.0** milestone of *Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*.

| Field | Value |
| :--- | :--- |
| **Course / Term** | Introduction to Recommender Systems (I2RS 2627F) |
| **Group & Authors** | **Group A** — Merve Selçuk (`152120211116`), Abdullah Avcı (`152120191104`), Aslıgül Tercüman (`152120231104`) |
| **Milestone** | `v1.0` (Final Submission Date: `[[MISSING:v1.0 nihai teslim tarihi]]`) |
| **Frozen Experiment Config** | `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, SHA-256 `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`) |
| **Automated Test Suite** | `[[MISSING:v1.0 birleştirme sonrası nihai pytest test sayısı ve Python sürümü]]` (pre-integration baseline: `86 passed`, `pytest -q tests/`) |
| **Final PDF Page Budget Check** | Total: `[[MISSING:nihai PDF toplam sayfa sayısı (hedef <= 8)]]`, Sections IV+V: `[[MISSING:Sections IV+V sayfa sayısı (hedef <= 3)]]` |
| **Audit Trail Artifacts** | `HANDOFF.md` (Devir #1–#23+), `report/v03_REVISION_LOG.md`, `report/v10_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md` |

---

## 1. AI Tools & Responsibility Matrix (v0.1 – v1.0)

Every AI tool operated under a strictly scoped role. **No AI tool was permitted to fabricate experimental metrics, statistical test outcomes, or citations, alter the frozen configuration, or push unreviewed changes directly to `main`.**

| AI Tool / Model | Milestone(s) | Assigned Role & Concrete Contributions | Strict Boundaries / Non-Permitted Actions | Human Verification Checkpoint |
| :--- | :---: | :--- | :--- | :--- |
| **ChatGPT** | `v0.1` | Early project planning, literature organization, and initial `v0.1` drafting. | No code execution, no access to datasets or final metrics. | Team review and rewriting for `v0.1` submission. |
| **Claude Code** | `v0.2`, `v0.3`, `v1.0` | **v0.2:** Dataset download/EDA, preprocessing/split scripts, catching a pre-split `k`-core leakage bug.<br>**v0.3:** Real-data experiment execution support (`T-014`, `T-011`) and independent report/data consistency reviews.<br>**v1.0:** Music4All-Onion 5-seed integration (`T-011`/`V10-M1`, Devir #23), Section V.D/Abstract/Conclusion drafting support (`V10-S1`/`V10-S2`, `report/v10_SECTION_V_VI_DRAFT.md`, `report/v10_REVISION_LOG.md`). | No direct unreviewed merges to `main`; read-only on frozen protocol (`configs/experiment_v03.yaml`); no metric fabrication. | Authors verified all `docs/reports/` JSON manifests, audit tables, and Section V–VI edits. |
| **Antigravity (Google Gemini models)** | `v0.3`, `v1.0` | **Single Coordinator + Specialist Subagents:**<br>**v0.3:** Frozen protocol, sparse CSR models (`ALS`, baselines, RQ2–RQ4), `verify_splits.py`, `evaluator.py`, `run_experiment.py`, 76 tests, figures & IEEE LaTeX/Word builders.<br>**v1.0 (`V10-A1`, `V10-A2`):** Paired statistical significance (`src/significance.py`), leave-one-out hybrid ablation (`src/ablation.py`), per-user evaluator export, automated LaTeX/Markdown table generator (`scripts/build_v10_tables.py`), v1.0 report & Word builder synchronization (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`), and submission packager (`scripts/make_v10_zip.py`). | Must work on isolated `antigravity/*` branches; forbidden from fabricating metrics/p-values/citations, modifying frozen config, or adding raw datasets/PII to Git. | Team approved task scopes, executed all real-data runs locally, reviewed handoffs (`HANDOFF.md`), and performs final PDF/Word layout and scientific sign-off. |
| **OpenAI Codex CLI (`codex_cross_checker`)** | `v0.3`, `v1.0` | **Independent Read-Only Auditor:** Executed via `codex exec -s read-only` against feature branches before merge. Audited leakage safety, frozen config integrity, edge cases in `src/significance.py`/`src/ablation.py` (`V10-A1`: `PASS`), JSON-to-table numerical identity, statistical wording, and privacy/cleanliness gates. | Strictly **read-only sandbox** (`-s read-only`); never edits files directly; issues `PASS`, `PASS_WITH_NOTES`, or `FAIL`. | Merge to `main` was blocked on any `FAIL` verdict until fixed and re-audited. |

---

## 2. Multi-Agent Architecture & Cross-Verification Workflow (v1.0)

In `v1.0`, the team preserved the **separated-duties architecture** introduced in `v0.3` and extended it with parallelized engineering tracks (automated table generation + report/packaging integration) gated by automated tests and independent read-only cross-auditing.

```mermaid
flowchart LR
    H["Human Team (Group A)<br/>Local 5-Seed & v1.0 Runs, Decisions, Sign-Off"] --> AG["Antigravity Coordinator<br/>(V10-A1 Code, V10-A2 Tables/Report/Zip)"]
    H --> CC["Claude Code<br/>(V10-M1 5-Seed Sync, V10-S1/S2 Writing Review)"]
    AG --> BR["Isolated Feature Branches<br/>(antigravity/v10-*)"]
    BR --> PT["Automated Test Gate<br/>(pytest tests/)"]
    PT --> CX["OpenAI Codex CLI<br/>(codex_cross_checker, -s read-only)"]
    CX -- "FAIL (Bugs / Overclaims)" --> AG
    CX -- "PASS / PASS_WITH_NOTES" --> MG["--no-ff Merge to main<br/>+ 9-Field HANDOFF.md"]
    CC --> MG
    MG --> H
```

---

## 3. v1.0 Task-by-Task AI Collaboration Summary

| Task ID | Scope | Primary Executor(s) | Independent Auditor | Verified Artifacts & Outcomes |
| :--- | :--- | :--- | :--- | :--- |
| **`T-011` / `V10-M1`** | Music4All-Onion 5-seed completion (`[42, 123, 2026, 7, 999]`) | Human Team (Aslıgül) + Claude Code | Independent manifest/SHA-256 verification (Devir #23) | Replaced preliminary 3-seed outputs in `docs/reports/t011_summaries/music4all_onion/` with consistent 5-seed run (`n_users=112,358`, `fit_unique_pairs=41,706,712`, frozen SHA-256 verified, 0 NaN/Inf). |
| **`V10-A1`** | Paired significance (`IV-E`) & leave-one-out ablation (`IV-D`) implementation | Antigravity (`antigravity/v10-sig-ablation`) | OpenAI Codex CLI (`codex_cross_checker`: **PASS**, `2d09bb9`) | Added `src/significance.py`, `src/ablation.py`, `return_per_user` in `src/evaluator.py`, `tests/test_significance.py`, `tests/test_ablation.py`, and `docs/MERVE_V10_RUN_GUIDE.md` (`85 passed`). |
| **`V10-M1` / `V10-M2`** | Local real-data ablation & significance execution across all 3 corpora | Human Team (Merve / Aslıgül) | Manifest & JSON verification (`config_sha256` match) | Generated `docs/reports/v10_summaries/{lfm_beyms,yambda,music4all_onion}/{ablation_summary.json,significance_discovery.json,significance_full_warm.json}` (5 seeds, zero test tuning, `universal_mean_pop_pct_u` taste profile). |
| **`V10-S1` / `V10-S2`** | Section V.D limitations, v0.3→v1.0 audit, Abstract/Conclusion drafting | Human Team (Aslıgül) + Claude Code | Cross-checked against `verify_*.json` and `t011_summaries/` | Drafted `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md`; resolved `3,595/3,471,884` (`0.10%`) non-finite clarification, Audit #1/#20, repo-path traceability, and `F-1` (`PENDING-DECISION`). |
| **`V10-A2`** | Automated v1.0 tables, IEEE LaTeX/Word synchronization, AI Log & zip packager | Antigravity (`antigravity/v10-integration`) | `[[MISSING:V10-A2/V10-A3 codex_cross_checker commit hash ve karar (PASS/PASS_WITH_NOTES)]]` | Built `scripts/build_v10_tables.py` + `report/tables/v10_{ablation,significance}.{tex,md}`, `report/v10_IEEE_REPORT.tex`, synchronized `report/build_ieee_docx.py`, `report/AI_LOG_v10.md`, and `scripts/make_v10_zip.py`. |

---

## 4. Key Quality & Integrity Checks Enforced in v1.0

1. **Zero-Leakage & Frozen Config Lock:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) remained completely unmodified from `v0.3` through `v1.0`; every `t011_summaries/` and `v10_summaries/` JSON records the identical SHA-256 hash `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`.
2. **Zero Fabricated Metrics or Statistics:** All numbers in `TABLE IV`, `TABLE V`, `Table~\ref{tab:v10_ablation}`, `Table~\ref{tab:v10_significance}`, and Sections IV–VI are programmatically generated or verified directly from `docs/reports/` JSON files.
3. **Statistical Nuance & Honest Effect-Size Reporting:** In Section V-A, "large" rank-biserial correlations (`|r| >= 0.5`) for popularity reductions in ablation are explicitly distinguished from raw magnitude shifts (`Δ` and Cohen's `d_z`), preventing directional consistency from being overstated as a large practical change.
4. **Transparent Scope & Environment Disclosures:**
   - The `Music4All-Onion` transition from preliminary 3-seed (`n_users=112,354`) to final 5-seed (`n_users=112,358`) across Python/pandas environments (max metric shift `<= 0.0003`) is disclosed in Sections IV-A and V-D.
   - Universal interaction-only taste (`universal_mean_pop_pct_u`) in Section IV-D and the absence of content variants (`gamma=0.0`) on `Yambda-50M` are explicitly stated.
   - Unlinked artist metadata on `Music4All-Onion` and unit-tested but unevaluated software extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are transparently disclosed.
5. **Privacy & Packaging Guardrails:** Personal email addresses were removed from author blocks in `report/v10_IEEE_REPORT.tex` and `report/build_ieee_docx.py`; `scripts/make_v10_zip.py` enforces an allowlist, rejects raw data/Word artifacts (`.parquet`, `.tsv`, `.bz2`, `.npz`, `.csv`, `.docx`), and scans text files for local absolute paths, personal emails, and Google Docs links before creating a submission archive.

---

## 5. Pre-Submission Team Checklist & Sign-Off

Before building the final submission archive, the human team confirms:
- [ ] Title decision (`F-1` in `report/v10_SECTION_V_VI_DRAFT.md`) finalized: `[[MISSING:F-1 başlık kararı (mevcut başlık korundu mu / yeni başlık seçildi mi)]]`
- [ ] `report/v10_IEEE_REPORT.tex` compiled to `report/v10_IEEE_REPORT.pdf` and visually checked for IEEE layout & page limits (`<= 8` pages total, `Sections IV+V <= 3` pages): `[[MISSING:LaTeX derleyici ve PDF sayfa kontrolü onayı]]`
- [ ] Final `codex_cross_checker` audit verdict recorded above and all unresolved `MISSING` placeholders filled in.
- [ ] Final submission archive created via `python scripts/make_v10_zip.py --include-pdf --output <path>` and verified clean.

**Human Accountability Statement:** Consistent with the *AI Usage Statement* and *Author Contributions (CRediT)* in `report/v10_IEEE_REPORT.tex`, all AI-assisted code, tables, figures, and drafted text were reviewed, verified against JSON manifests, and edited by the student authors. **Merve Selçuk**, **Abdullah Avcı**, and **Aslıgül Tercüman** take full academic responsibility for all content, experimental results, statistical analyses, references, code, and scientific claims in this `v1.0` submission.

- **Team Sign-Off Date & Confirmation:** `[[MISSING:ekip son onay tarihi ve imza/onay kaydı]]`
