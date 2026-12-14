# AI Usage & Multi-Agent Collaboration Log — I2RS 2627F Group A (v0.3)

> **Purpose:** Transparent, auditable record of all AI tools, multi-agent workflows, independent cross-verification audits, and human-in-the-loop quality controls used in **v0.3** of *Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*.

| Field | Value |
| :--- | :--- |
| **Course / Term** | Introduction to Recommender Systems (I2RS 2627F) |
| **Group & Authors** | **Group A** — Merve Selçuk (`152120211116`), Abdullah Avcı (`152120191104`), Aslıgül Tercüman (`152120231104`) |
| **Milestone** | `v0.3` (Submission: 15 December 2026) |
| **Frozen Experiment Config** | `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, SHA-256 `16ededef...6ad2b65`) |
| **Automated Test Suite** | `76 passed, 2 warnings` (`pytest -q tests/`, Python 3.13.5 / `implicit 0.7.3`) |
| **Audit Trail Artifacts** | `HANDOFF.md` (Devir #1–#20 on `main`), `report/v03_REVISION_LOG.md` (#1–#18 on `main`, #19–#20 on `claude/t012-section5-fixes`), `report/EQUATION_AND_CITATION_AUDIT.md` |

---

## 1. AI Tools & Responsibility Matrix (v0.1 – v0.3)

Every AI tool operated under a strictly scoped role. **No AI tool was permitted to fabricate experimental metrics, alter the frozen configuration, or push directly to `main`.**

| AI Tool / Model | Milestone(s) | Assigned Role & Concrete Contributions | Strict Boundaries / Non-Permitted Actions | Human Verification Checkpoint |
| :--- | :---: | :--- | :--- | :--- |
| **ChatGPT** | `v0.1` | Early project planning, literature organization, and initial `v0.1` drafting. | No code execution, no access to datasets or final metrics. | Team review and rewriting for `v0.1` submission. |
| **Claude Code** | `v0.2`, `v0.3` | **v0.2:** Dataset download/EDA, preprocessing/split scripts, catching a pre-split `k`-core leakage bug.<br>**v0.3:** Real-data experiment execution support on local datasets (`T-014` & `T-011`), independent report/data consistency reviews, and Turkish–English translation support. | No direct unreviewed merges to `main`; read-only on frozen protocol (`configs/experiment_v03.yaml`). | Authors verified all `docs/reports/` JSON outputs, review findings, and Section V edits. |
| **Antigravity (Google Gemini models)** | `v0.3` | **Single Orchestrator + Specialist Subagents:** Formalized the frozen protocol, implemented sparse CSR models (`ALS`, baselines, RQ2–RQ4, `MusicKnowledgeBase`, `MultiDatasetHybridEngine`), built `verify_splits.py`, `feature_inventory.py`, `evaluator.py`, `run_experiment.py`, wrote 76 unit/E2E tests, generated 600-DPI IEEE figures & LaTeX/Word (`.docx`) builds, and drafted Section V text when explicitly requested. | Must work on `antigravity/*` feature branches; forbidden from fabricating metrics/hardware/citations or merging without independent Codex audit. | Team approved task scopes, reviewed handoffs (`HANDOFF.md`), and performs final Word layout & interpretation sign-off before submission. |
| **OpenAI Codex CLI (`codex_cross_checker`)** | `v0.3` | **Independent Read-Only Auditor:** Executed via `codex exec -s read-only` against every feature branch before merge. Audited leakage safety, frozen config integrity, JSON-to-table numerical identity, statistical wording, citation order, and formatting. | Strictly **read-only sandbox** (`-s read-only`); never writes code or edits files directly; outputs `PASS`, `PASS_WITH_NOTES`, or `FAIL`. | Merge to `main` was blocked on any `FAIL` verdict until fixed and re-audited. |

---

## 2. Multi-Agent Architecture & Cross-Verification Workflow

Instead of relying on a single AI session, `v0.3` used a **separated-duties architecture** (inspired by software engineering code review): one system implemented changes on isolated branches, a second independent model family audited them in a read-only sandbox, and a third tool + human team performed end-to-end consistency review.

```mermaid
flowchart LR
    H["Human Team (Group A)<br/>Goals, Real Data Runs, Final Approval"] --> AG["Antigravity Orchestrator<br/>(Gemini + Specialist Subagents)"]
    AG --> BR["Isolated Feature Branch<br/>(antigravity/*)"]
    BR --> PT["Automated Test Gate<br/>(pytest: 76/76 pass)"]
    PT --> CX["OpenAI Codex CLI<br/>(codex_cross_checker, -s read-only)"]
    CX -- "FAIL (Bugs / Overclaims)" --> AG
    CX -- "PASS / PASS_WITH_NOTES" --> MG["--no-ff Merge to main<br/>+ 9-Field HANDOFF.md"]
    MG --> CC["Claude Code<br/>Independent Consistency Audit"]
    CC -- "Review Findings" --> AG
    CC --> H
```

### Key Workflow Rules Enforced Throughout v0.3
- **Single-Coordinator Branch Discipline:** Standard workflow used isolated `antigravity/<task>` feature branches merged into `main` via `--no-ff` after passing `pytest` and `codex_cross_checker` (one early documentation commit, `b4d4e87`, landed directly on `main`, was flagged in review, and branch-only merges were enforced for all subsequent tasks).
- **Read-Only Audit Isolation:** `codex_cross_checker` ran in OpenAI Codex CLI's `-s read-only` mode, directly inspecting `git diff`, `configs/experiment_v03.yaml`, and `docs/reports/t011_summaries/*.json` without sharing Antigravity's internal reasoning.
- **9-Field Handoff Ledger (`HANDOFF.md`):** Every merge recorded *Task, Branch/Commit, Completed Work, Files, Verified Results, Decisions, Blockers, Dependencies,* and *Next Action* (20 handoffs on `main`).
- **Evidence Tagging:** Every reported figure, equation, and metric was traced back to `docs/reports/` JSON manifests (`[bağımsız doğrulama]`) rather than copied from chat memory.

---

## 3. Phase-by-Phase AI Collaboration Summary (v0.3)

| Phase | Tasks | Primary AI Executor | Independent Auditor | Key Deliverables & Verification Outcome |
| :--- | :--- | :--- | :--- | :--- |
| **P0 — Protocol & Guardrails** | `T-001` – `T-008` | Codex / GPT (gap analysis `fb2b43d`) + Antigravity (`i2rs-eval-protocol`, `i2rs-cross-checker`) | Codex CLI (`codex_cross_checker`) / Antigravity | Gap analysis (`docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`, by Codex/GPT `fb2b43d`), frozen config (`configs/experiment_v03.yaml`), split verifier (`src/verify_splits.py`), batched full-catalog evaluator (`src/metrics.py`, `src/evaluator.py`). |
| **P1 — Models & Runner** | `T-009`, `T-010`, `T-011` (code), `T-013` | Antigravity (`i2rs-als-baselines`, orchestrator) | Codex CLI (`codex_cross_checker`) | Sparse CSR `ImplicitALSModel` (`binary`/`raw`/`log`), 4 baselines, RQ2 Taste + Universal/Entropy (`taste_extensions.py`), RQ3 Content, RQ4 Repeat–Discovery, `MusicKnowledgeBase`, `MultiDatasetHybridEngine`, `run_experiment.py` (21-field manifests, deterministic baseline 5-seed caching). |
| **P1 — Real-Data Verification & Runs** | `T-014`, `T-011` (runs) | Human Team (Merve) + Claude Code (local run support) | Antigravity + Codex CLI (`PASS_WITH_NOTES`) | Verified 3 real datasets (`docs/reports/verify_*.json` all `passed: true`, `0` errors; `dataset_feature_inventory.json` 10 rows); merged real T-011 summaries (`LFM-BeyMS` 5s, `Yambda-50M` 5s, `Music4All-Onion` 3s) verified against frozen SHA-256. |
| **P2 — IEEE Report & Formatting** | `T-012` | Antigravity (`i2rs-ieee-report`) | Codex CLI + Claude Code | Dual-format IEEE report (`report/v03_IEEE_REPORT_DRAFT.tex` + `report/I2RS_2627F_GroupA_v03_DRAFT.docx`), 600-DPI figures (`Fig. 1–3`), native Word OMML equations `(1)–(10)`, 10/10 citation & page audit, 8-page budget optimization (`~6.77p` est.), B1–B7 polish (`32e9400`). |
| **P2 — Section V Review** | `T-012` (Sec. V) | Antigravity (draft) + Claude Code (review fixes) | Codex CLI + Human Team | Drafted & audited Section V (`bd2d14b` → `5df8cc5`), then refined on `claude/t012-section5-fixes` (`dfd16d2`, `A1–A4, A6–A9`) for final author review. |

---

## 4. Real Issues Caught by Independent Cross-Audits (Codex & Claude Code)

A core strength of our workflow was **adversarial cross-checking**. Below are concrete defects caught by `codex_cross_checker` or `Claude Code` *before* final submission and how each was resolved:

| # | Caught By | Verdict / Finding | Root Cause Detected | Concrete Resolution & Evidence |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **Codex CLI** (`codex_cross_checker`) | **Blocked merge** (`.gitignore` collision) | Global `runs/` pattern in `.gitignore` silently matched `docs/reports/runs/`, risking uncommittable T-011 summaries. | Moved lightweight summaries to `docs/reports/t011_summaries/` and verified `git check-ignore` exit code 1 (`2fed43f`). |
| **2** | **Codex CLI** (`codex_cross_checker`) | **`FAIL`** (Seed & `std` over-generalization) | Draft text implied 5 seeds for all 3 datasets and stated `std <= 0.0002` across all metrics on `Music4All-Onion`. | Qualified `Music4All-Onion` as **3 seeds `[42, 123, 2026]`** everywhere (seeds `[7, 999]` deferred to `v1.0`) and restricted `std <= 0.0002` strictly to `NDCG@10`/`Recall@10` (`5869e9a` → `PASS`). |
| **3** | **Codex CLI** (`codex_cross_checker`) | **`FAIL`** (`bd2d14b` — Statistical claim & hedging) | `Yambda-50M` ALS-Log vs. ALS-Binary `NDCG@10` diff (`0.000274`) exceeded both models' `std` (`0.000270`, `0.000180`), invalidating `"within one std"`; Sec. V had over-strong causal wording. | Restricted `"within one std"` to `LFM-BeyMS` only, changed `Yambda-50M` to `"only marginally above (0.1419 vs. 0.1416)"`, and hedged Sec. V wording (`5df8cc5` → `PASS_WITH_NOTES`). |
| **4** | **Claude Code** (Independent Audit) | **Schema & CLI gap** (`T-014`) | `Music4All-Onion` artist column naming (`artist_id` vs. `artist`) differed across modules; `verify_splits.py` CLI and `dataset_feature_inventory.json` generator were undocumented. | Aligned schema across `verify_splits.py`, `feature_inventory.py`, and `data_loader.py` (`f0b1d50`, `codex: PASS`); added `docs/MERVE_DATA_GUIDE.md`. |
| **5** | **Claude Code** (Independent Review) | **Honesty & technical precision** (16 items + B1–B7) | Deferred components (`KB`, `MultiDatasetHybridEngine`, `β>0`, universal taste) could be misread as evaluated; Yambda span was listed as `1,504.6d` instead of `300.9d`; Word had stray `**`, `^`, and missing `TABLE V` `±std`. | Explicitly marked all 4 deferred components `"implemented; evaluation deferred to v1.0"`, fixed Yambda to `≈300.9d` (including `SPEC.md` & `Fig. 1`), added 11 manifest-verified `±std` values & 4 verified citation page ranges, fixed Word super/subscripts (`1b09180`, `32e9400`). |
| **6** | **Antigravity + Codex CLI** | **Anti-fabrication check** (Hardware B2) | Requested CPU/RAM string (`Ryzen 7 5800H / 16 GB / Win 11`) did not appear in `per_run/*/manifest.json`. | Refused to invent unverified hardware specs; reported only `16 logical cores, AMD64, Windows`, confirmed across all **271** manifests by `codex_cross_checker` (`32e9400`). |

---

## 5. Reproducibility & Academic Integrity Guardrails

- **Frozen Configuration Lock:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) was never modified after `T-006`; every T-011 manifest records its SHA-256 hash.
- **Zero Fabricated Results:** Every single metric in `TABLE IV`, `TABLE V`, `Fig. 2`, and `Fig. 3` is programmatically read or cross-checked against `docs/reports/t011_summaries/{lfm_beyms,yambda,music4all_onion}/summary_mean_std.json` (zero `NaN`/`Inf`).
- **Automated Regression Protection:** All model, data-loader, leakage, and evaluation invariants are covered by `76` automated `pytest` tests (`tests/`), executed after every code or report-builder change.
- **Transparent Scope Disclosure:** Components implemented in `src/` but not yet run in `run_experiment.py` (universal taste profile, entropy-modulated reranker $\beta>0$, `MusicKnowledgeBase`, and weighted `MultiDatasetHybridEngine`) are explicitly disclosed as *"implemented; evaluation deferred to v1.0"*.

---

## 6. Human Accountability & Sign-Off

Consistent with the **AI Usage Statement** and **Author Contributions (CRediT)** in the v0.3 report:
- All AI-generated code, figures, tables, and drafted text were inspected, tested, and cross-audited before inclusion.
- The student authors — **Merve Selçuk**, **Abdullah Avcı**, and **Aslıgül Tercüman** — verify and take full academic responsibility for all content, experimental results, references, code, and scientific claims in this submission.
