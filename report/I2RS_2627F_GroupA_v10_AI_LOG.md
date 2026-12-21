# AI Usage & Multi-Agent Collaboration Log — I2RS 2627F Group A (v1.0)

> **Purpose:** Transparent, auditable record of all AI tools, multi-agent workflows, independent cross-verification audits, and human-in-the-loop quality controls used through the final **v1.0** milestone of *Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation*.

| Field | Value |
| :--- | :--- |
| **Course / Term** | Introduction to Recommender Systems (I2RS 2627F) |
| **Group & Authors** | **Group A** — Merve Selçuk (`152120211116`), Abdullah Avcı (`152120191104`), Aslıgül Tercüman (`152120231104`) |
| **Milestone** | `v1.0` (Final Submission Date: `22 December 2026, 13:59 (LAB-364)`) |
| **Frozen Experiment Config** | `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, SHA-256 `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`) |
| **Automated Test Suite** | `103 passed (.venv, yerel, 2026-12-20)` (pre-integration baseline: `86 passed`, `pytest -q tests/`) |
| **Final PDF Page Budget Check** | Total 7 pages (LaTeX, MiKTeX 25.12 pdfTeX, 2 passes, 0 Overfull \hbox); Sections IV+V within 3 pages including floats (Codex visual audit 2026-12-20) |
| **Audit Trail Artifacts** | `HANDOFF.md` (Devir #1–#23+), `report/v03_REVISION_LOG.md`, `report/v10_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md` |

---

## 1. AI Tools & Responsibility Matrix (v0.1 – v1.0)

Every AI tool operated under a strictly scoped role. **No AI tool was permitted to fabricate experimental metrics, statistical test outcomes, or citations, alter the frozen configuration, or push unreviewed changes directly to `main`.**

| AI Tool / Model | Milestone(s) | Assigned Role & Concrete Contributions | Strict Boundaries / Non-Permitted Actions | Human Verification Checkpoint |
| :--- | :---: | :--- | :--- | :--- |
| **ChatGPT** | `v0.1` | Early project planning, literature organization, and initial `v0.1` drafting. | No code execution, no access to datasets or final metrics. | Team review and rewriting for `v0.1` submission. |
| **Claude Code (Anthropic)** | v0.2–v1.0 | In v1.0 Claude Opus 5.5 wrote task briefs on Avcı's computer, integrated team branches, ran tests, compiled LaTeX, measured page counts and committed changes. | Pushes and merges required Avcı's approval. | The coordinator applied team feedback. |
| **Antigravity (Google Gemini)** | v0.3–v1.0 | Gemini 4 Carbon coordinated the first integration round. Gemini 4 Hydrogen produced tables, figures and the ZIP script. Gemini 4 Neon revised text and layout and addressed instructor feedback. | These assignments describe v1.0. | Team feedback went to the coordinator. |
| **OpenAI Codex CLI (GPT-6.3 Astra)** | v0.3–v1.0 | In v1.0 Codex checked JSON values against LaTeX, verified reference DOIs and figure data, and inspected page images. It also edited Table IV and Figs. 5 and 6 and shortened Sections IV and V. | Audits were read-only. Sol and Luna were role labels for the same GPT-6.3 Astra model. | The team reviewed interpretations and conclusions. |

---

## 2. Multi-Agent Architecture & Cross-Verification Workflow (v1.0)

Merve Selçuk ran LFM-BeyMS and Yambda-50M experiments on her computer with Claude Code. Aslıgül Tercüman ran the Music4All-Onion five-seed and ablation experiments and reviewed the writing with her own AI assistant. All reported numbers came from JSON files under `docs/reports/` and were verified with Codex. The authors take full responsibility for all content.

```mermaid
flowchart LR
    M["Merve Selçuk with Claude Code"] -->|merve/v10-experiments| I["antigravity/v10-integration"]
    A["Aslıgül Tercüman<br/>Writing review with her own AI assistant"] -->|asligul/v10-experiments| I
    H["Team feedback"] --> C["Claude Code on Avcı's computer<br/>Claude Opus 5.5"]
    C -->|Integrates branches and applies feedback| I
    C --> G["Antigravity · Google Gemini"]
    G --> B["Gemini 4 Carbon · First integration round"]
    G --> D["Gemini 4 Hydrogen · Tables, figures, ZIP script"]
    G --> N["Gemini 4 Neon · Text, instructor feedback, layout"]
    C --> X["OpenAI Codex CLI · GPT-6.3 Astra"]
    X --> E["Table IV, Figs. 5 and 6, Sections IV and V"]
    X --> R["Read-only checks of numbers, DOIs, figures and page images"]
    I --> T["Team review of interpretations and conclusions"]
```

---

## 3. v1.0 Task-by-Task AI Collaboration Summary

| Task ID | Scope | Primary Executor(s) | Independent Auditor | Verified Artifacts & Outcomes |
| :--- | :--- | :--- | :--- | :--- |
| **`T-011` / `V10-M1`** | Music4All-Onion 5-seed completion (`[42, 123, 2026, 7, 999]`) | Human Team (Aslıgül) | Independent manifest/SHA-256 verification (Devir #23) | Replaced preliminary 3-seed outputs in `docs/reports/t011_summaries/music4all_onion/` with consistent 5-seed run (`n_users=112,358`, `fit_unique_pairs=41,706,712`, frozen SHA-256 verified, 0 NaN/Inf). |
| **`V10-A1`** | Paired significance (`IV-E`) & leave-one-out ablation (`IV-D`) implementation | Antigravity (`antigravity/v10-sig-ablation`) | OpenAI Codex CLI (`codex_cross_checker`: **PASS**, `2d09bb9`) | Added `src/significance.py`, `src/ablation.py`, `return_per_user` in `src/evaluator.py`, `tests/test_significance.py`, `tests/test_ablation.py`, and `docs/MERVE_V10_RUN_GUIDE.md` (`85 passed`). |
| **`V10-M1` / `V10-M2`** | Local real-data ablation & significance execution across all 3 corpora | Merve (LFM-BeyMS and Yambda), Aslıgül (Music4All-Onion) | Manifest & JSON verification (`config_sha256` match) | Generated `docs/reports/v10_summaries/{lfm_beyms,yambda,music4all_onion}/{ablation_summary.json,significance_discovery.json,significance_full_warm.json}` (5 seeds, zero test tuning, `universal_mean_pop_pct_u` taste profile). |
| **`V10-S1` / `V10-S2`** | Section V.D limitations, v0.3→v1.0 audit, Abstract/Conclusion drafting | Human Team (Aslıgül) + Antigravity (abstract) | Cross-checked against `verify_*.json` and `t011_summaries/` | Drafted `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md`; resolved `3,595/3,471,884` (`0.10%`) non-finite clarification, Audit #1/#20, repo-path traceability, and `F-1` (`PENDING-DECISION`). |
| **`V10-A2`** | Automated v1.0 tables, IEEE LaTeX/Word synchronization, AI Log & zip packager | Antigravity (draft and packaging), Codex CLI (editing) | Codex CLI (three read-only audits) | Built `scripts/build_v10_tables.py` + `report/tables/v10_{ablation,significance}.{tex,md}`, `report/v10_IEEE_REPORT.tex`, synchronized `report/build_ieee_docx.py`, `report/I2RS_2627F_GroupA_v10_AI_LOG.md`, and `scripts/make_v10_zip.py`. |
| **`V10-A2` edits** | Tables, figures and text | OpenAI Codex CLI | Team review | Simplified Table IV, converted Tables V and VI to Figs. 5 and 6, shortened Sections IV and V and addressed audit findings. |
| **v1.0 coordination** | Integration, task assignment, pytest and PDF build | Claude Code | Codex CLI (visual page check) | Integrated both experiment branches and measured 7 pages with Sections IV+V within 3 pages. |

---

## 4. Key Quality & Integrity Checks Enforced in v1.0

1. **Zero-Leakage & Frozen Config Lock:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) remained completely unmodified from `v0.3` through `v1.0`; every `t011_summaries/` and `v10_summaries/` JSON records the identical SHA-256 hash `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`.
2. **Zero Fabricated Metrics or Statistics:** All numbers in `TABLE IV`, Figs. 5 and 6, and Sections IV–VI are programmatically generated or verified directly from `docs/reports/` JSON files.
3. **Statistical Nuance & Honest Effect-Size Reporting:** In Section V-A, "large" rank-biserial correlations (`|r| >= 0.5`) for popularity reductions in ablation are explicitly distinguished from raw magnitude shifts (`Δ` and Cohen's `d_z`), preventing directional consistency from being overstated as a large practical change.
4. **Transparent Scope & Environment Disclosures:**
   - The separate Windows/Python 3.14 CPU environment used for the 5-seed `Music4All-Onion` run (`n_users=112,358`) is disclosed in Sections IV-A and V-D.
   - Universal interaction-only taste (`universal_mean_pop_pct_u`) in Section IV-D and the absence of content variants (`gamma=0.0`) on `Yambda-50M` are explicitly stated.
   - Unlinked artist metadata on `Music4All-Onion` and unit-tested but unevaluated software extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are transparently disclosed.
5. **Privacy & Packaging Guardrails:** Personal email addresses were removed from author blocks in `report/v10_IEEE_REPORT.tex` and `report/build_ieee_docx.py`; `scripts/make_v10_zip.py` enforces an allowlist, rejects raw data/Word artifacts (`.parquet`, `.tsv`, `.bz2`, `.npz`, `.csv`, `.docx`), and scans text files for local absolute paths, personal emails, and Google Docs links before creating a submission archive.

---

## 5. Pre-Submission Team Checklist & Sign-Off

Before building the final submission archive, the human team confirms:
- [x] Title decision (`F-1` in `report/v10_SECTION_V_VI_DRAFT.md`) finalized: ACCEPTED (team, 2026-12-20) — *"Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation"*.
- [x] Coordinator PDF measurements and Codex visual page check recorded above.
- [x] Codex audits recorded — 2026-12-20 audit 1 FAIL → fixes; audit 2 FAIL (minor: logs, tie wording, std rounding) → fixes
- [ ] Final submission archive created via `python scripts/make_v10_zip.py --include-pdf --output <path>` and verified clean.

**Human Accountability Statement:** Consistent with the *AI Usage Statement* and *Author Contributions (CRediT)* in `report/v10_IEEE_REPORT.tex`, all AI-assisted code, tables, figures, and drafted text were reviewed, verified against JSON manifests, and edited by the student authors. **Merve Selçuk**, **Abdullah Avcı**, and **Aslıgül Tercüman** take full academic responsibility for all content, experimental results, statistical analyses, references, code, and scientific claims in this `v1.0` submission.

- **Team Sign-Off Date & Confirmation:** `[[MISSING: team final approval — pending]]`
