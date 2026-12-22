# AI Usage & Multi-Agent Collaboration Log — I2RS 2627F Group A (v1.0)

> **Purpose:** Transparent, auditable record of all AI tools, multi-agent workflows, independent cross-verification audits, and human-in-the-loop quality controls used through the final **v1.0** milestone of *Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation*.

| Field | Value |
| :--- | :--- |
| **Course / Term** | Introduction to Recommender Systems (I2RS 2627F) |
| **Group & Authors** | **Group A** — Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman |
| **Milestone** | `v1.0` (Final Submission Date: `22 December 2026, 13:59 (LAB-364)`) |
| **Frozen Experiment Config** | `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, SHA-256 `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`) |
| **Automated Test Suite** | 103 passed |
| **Final PDF Page Budget Check** | Total 8 pages (LaTeX, MiKTeX 25.12 pdfTeX, 2 passes, 0 Overfull); Sec. IV p4, V p5, VI p6, References p8; IV+V within 3 pages |
| **Audit Trail Artifacts** | `HANDOFF.md` (Handoffs #1–#23+), `report/v03_REVISION_LOG.md`, `report/v10_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md` |

## 1. AI Tools & Responsibility Matrix

| Responsible member | Tool and model | Work and review |
|---|---|---|
| Team | ChatGPT (v0.1) | Planning, literature organization and early drafts. The team rewrote the submission. No dataset access or execution. |
| Abdullah Avcı | Claude Code (v0.2–v1.0), Claude Opus 5.5 in v1.0 | Assigned tasks, integrated branches, applied feedback, tested and measured the PDF under Avcı's supervision. |
| Merve Selçuk | Claude chat (Sonnet 5 and 5.5), Claude Code (Sonnet 5.5, earlier Opus) | Reviewed methodology and figures, prepared data and supervised LFM-BeyMS and Yambda-50M runs. |
| Aslıgül Tercüman | Claude app (Opus 5.5) | Drafted and reviewed text with Claude and checked claims against JSON. Tercüman ran the Music4All-Onion five-seed experiments, and used Claude for the ablation and significance runs. |
| Avcı | Antigravity (Gemini 4 Carbon, Hydrogen and Neon, v1.0 roles) | Coordinated production, prepared tables, figures and packaging, and revised text and layout following feedback. |
| Avcı | OpenAI Codex CLI (GPT-6.3 Astra) | Edited Table IV, Figs. 5–6 and Sections IV–V. Separate read-only audits covered numbers, DOIs, figures and page images. Sol and Luna were labels for the same model. |

Antigravity and Codex contributed from v0.3 onward. The team retained control of the frozen configuration, interpretations and conclusions. Fabricated results and citations were prohibited.

## 2. Multi-Agent Architecture

```mermaid
flowchart TB
    H["Human team"] --> C["Claude Code · Opus 5.5 orchestrator<br/>Avcı's computer"]
    H --> M["Selçuk · Claude Code Sonnet 5.5"]
    H --> A["Tercüman · Claude Opus 5.5 for writing and guidance"]
    M --> B["merve/v10-experiments"]
    A --> W["asligul/v10-writing-review"]
    A -->|Human-run experiments| D["asligul/runs-v03-m4all-5seed<br/>asligul/v10-experiments"]
    B & W & D --> C
    subgraph Production
        G["Antigravity · Gemini 4 Carbon"] --> Y["Hydrogen · tables, figures, ZIP"]
        G --> N["Neon · text and layout"]
        E["Codex GPT-6.3 Astra · edits"]
    end
    C --> G & E
    subgraph Verification
        V["Codex GPT-6.3 Astra · read-only audits"]
    end
    C --> V
    Y & N & E --> I["antigravity/v10-integration"]
    V -->|Findings| C
    C -->|Team outputs| I
    I --> T["pytest · 103 passed"] --> R["Codex audit"]
    R -->|Findings| C
    R -.->|After resolution and user approval| F["main"]
```

## 3. Git-Based Communication Protocol

```mermaid
sequenceDiagram
    participant Team as Team members
    participant Git as Repository
    participant C as Coordinator
    participant A as Assigned agent
    participant U as User
    Team->>Git: Push approved branch updates
    C->>Git: Fetch and merge approved experiment branches (ad831ea, 17682c9)
    C->>A: Supply prompt file with task and file scope
    A-->>C: Return edits and short report or read-only findings
    C->>C: Run pytest, compile with MiKTeX and measure pages
    U->>C: Approve commit
    C->>Git: Commit with [antigravity] prefix and Co-Authored-By trailer
    U->>C: Approve push
    C->>Git: Push integration branch
```

- Commits, pushes and merges require user approval.
- External team repositories and shared documents remain read-only.
- Each handoff uses the nine fields in `HANDOFF.md`.
- JSON files under `docs/reports/` are the single source of experimental numbers.
- Raw data never enters Git.

## 4. Agent Cockpit

The coordinator built a local web dashboard. Claude Code hooks and the Codex and Antigravity bridge scripts (`codex_bridge` and `agy_bridge`) recorded each dispatch, command, file read or write, and result in an event stream. The user watched the task board live to see which agent was working on each assignment.

## 5. Audit & Fix Timeline

The team recorded the following sequence for 2026-12-19 through 2026-12-21. Test and PDF measurements here come from the project records.

| Step | Finding or change |
|---|---|
| `b67f579` | Integrated team outputs after the experiment branch merges. |
| Codex audit 1 · **FAIL** | Rounding, the bound on absolute r, the δ claim and obsolete three-seed references needed correction. |
| `3786660` | Corrected the claims, rounding notes and Music4All five-seed reporting. |
| Codex figure and reference audit · **PASS_WITH_NOTES** | Verified 10/10 references and checked figure data. |
| `9326bb8` | Applied instructor feedback on authorship, model labels and Table IV. |
| `3ed4347` | Simplified Table IV and converted Tables V and VI to Figs. 5 and 6. |
| Codex final audit 1 · **FAIL** | Sections IV and V together exceeded the page allowance. |
| Codex final audit 2 · **FAIL** (minor) | Log measurements, Music4All tie wording and Table IV standard deviation rounding needed attention. |
| `a347802` | Corrected the logs, tie wording and rounding. |
| `31d486b` | Added Claude to the AI disclosure after the team flagged its omission. |
| `b02ce33` | Used the full eight-page budget while keeping Sections IV and V within three pages. |

## 6. Per-Member Contributions

The following accounts reflect each member's sessions. Draft references describe the versions reviewed at the time. Double-bracketed confirmation requests remain open.

### 6.1 Merve Selçuk

#### 1. Tools and Models

| Tool | Model / version | Used for | Period (dates) |
|---|---|---|---|
| Claude (claude.ai, chat) | Claude Sonnet 5 (same thread also shows Claude Sonnet 5.5 in earlier turns) | Reviewing and rewriting Section III (Data and Methodology) text; designing and iterating the pipeline architecture figure (Fig. 2); reviewing PDF drafts against the course roadmap and an external critique; research-question translation and defense/Q&A preparation | 4–8 Dec 2026, continuing 21 Dec 2026 |
| Claude Code (Anthropic), VS Code extension — data and preprocessing sessions | Claude Sonnet 5.5 | Dataset acquisition and integrity checks, preprocessing pipeline (splits_v2: per-user temporal split, train-only k=5 filtering), density/sparsity recalculation, long-tail figure generation, repository maintenance | 4–8 Dec 2026 |
| Claude Code (Anthropic), VS Code extension — v1.0 experiment and review sessions | Claude Sonnet 5.5 (`claude-sonnet-5-5`) for the sessions described here; earlier sessions Claude Opus | Running and monitoring the ablation and significance runs on LFM-BeyMS and Yambda, reading the team repository, reviewing the v1.0 report draft | 4–21 Dec 2026 |

#### 2. Tasks Done with AI

| Task / branch | What the AI did | What I did / checked myself | Output (file, commit, JSON) |
|---|---|---|---|
| Section III rewrite | Rewrote III-B and III-D text to match the corrected (train-only k=5) split pipeline's real computed numbers | Verified every numeric claim (train/validation/test sizes, density, sparsity) against the actual pipeline output before accepting the wording | Report text, Section III-B/III-D (applied directly in the shared doc) |
| Pipeline figure (Fig. 2) | Produced three successive versions of the architecture flowchart; corrected an arrow-routing error (Mixed hybrid → Evaluation) flagged by an external review as contradicting the report text | Requested the shape conventions (cylinder for raw data, predefined-process box for the four parallel mechanisms, parallelogram for evaluation); verified the final version matched the report text exactly | `pipeline_flowchart_v3.png` (local file, 8 Dec 2026; not committed to any repository) |
| Baseline design | Proposed and justified a 5-baseline set (popularity, random, ItemKNN, binary-confidence ALS reuse, personal-frequency); recommended deferring BPR-MF as an optional extension given Music4All-Onion's scale | Made the final decision on which baselines to include and the justification for each | Report text, Section III-F (Baselines) |
| Submission review (v0.1, v0.2) | Checked two PDF drafts against course roadmap requirements and a critique another AI had produced; flagged typos, a broken DOI, figure-numbering errors, a duplicated sentence fragment, and literal unrendered markdown left in the text | Validated each flagged issue against the actual PDF (text extraction + page rasterization) before confirming it; independently caught one gap the external critique had missed (LFM-BeyMS group-label limitation disclosure) and corrected one of its inaccurate claims (abstract-placeholder status) | Review notes only, no separate file |
| splits_v2 pipeline (separate Claude Code session) | Implemented train-only k=5 filtering, per-user temporal split (≈72/8/20), corrected density/sparsity calculation (unique pairs, not raw rows), long-tail plot | Approved the corrected methodology and the k=5 threshold after reviewing a k=3/5/10 sensitivity comparison across all three datasets | Commits `3ee7dc2`, `15cb3f1` (8 Dec 2026, author Merve Selçuk, `MERVE` branch of my own `RecommenderSystem` repository); `DATA_SUMMARY.md`, `README.md`, `figures/` |
| V10-M2: ablation + paired significance on LFM-BeyMS (`merve/v10-experiments`) | Started `python -m src.ablation` (5 seeds), monitored the run, summarised results | Decided what to run, kept the frozen config and repo code unchanged, checked that outputs had no NaN/Inf | `docs/reports/v10_summaries/lfm_beyms/` (JSON/MD), commit `bb72568` |
| V10-M2: ablation + paired significance on Yambda | Same as above (run took about 1 h 02 min); compared baseline numbers with the earlier t011 summaries | Checked that ItemKNN / ALS-Binary / ALS-Raw / ALS-Log values matched the t011 summaries | `docs/reports/v10_summaries/yambda/`, commit `bb72568` |
| Music4All-Onion ablation attempt (local) | Started and monitored a 5-seed run | Run was killed after about 11 h by a Windows Update reboot and produced no outputs. It was not rerun because Aslıgül produced the 5-seed Music4All-Onion results and ablation, which are the ones reported | none (not used in the report) |
| Review of the integrated v1.0 report (`antigravity/v10-integration`, a347802) | Exported the branch read-only, read the `.tex`, revision log and AI log, compared table values with the JSON summaries, ran the test suite on the export, drafted a Turkish reading copy and a list of issues | Read the findings myself and decided what to forward to teammates; the review notes are for internal use and are not part of the submission | local review notes (not committed) |

#### 3. Workflow Diagram

```mermaid
flowchart TD
    Merve[Merve Selcuk] --> ClaudeChat[Claude - claude.ai chat]
    Merve --> CCData[Claude Code - data and splits sessions]
    Merve --> CCExp[Claude Code - v1.0 experiment and review sessions]
    CCData --> Splits[splits_v2 pipeline + density/long-tail figures]
    ClaudeChat --> ReportText[Section III text + Fig. 2 flowchart + PDF review notes]
    CCExp --> Abl[LFM and Yambda ablation + significance summaries]
    CCExp --> Rev[v1.0 report review notes]
    Splits --> MerveBranch[MERVE branch]
    Abl --> V10Branch[merve/v10-experiments]
    ReportText --> SharedDoc[Shared report draft]
    MerveBranch --> Integration[antigravity/v10-integration]
    V10Branch --> Integration
    Rev --> Feedback[Feedback to teammates]
    Feedback --> Integration
```

#### 4. Communication with the Team via Git

- Pushed the corrected `splits_v2` pipeline, `DATA_SUMMARY.md`, and the density/long-tail figures to the `MERVE` branch (commits `3ee7dc2`, `15cb3f1`).
- Pushed the ablation and paired-significance summaries for LFM-BeyMS and Yambda to `merve/v10-experiments` (commit `bb72568`, under `docs/reports/v10_summaries/{lfm_beyms,yambda}/`). Only light JSON/MD summaries were committed; raw data, splits and `runs/` were not.
- The integration branch `antigravity/v10-integration` merged this branch together with Aslıgül's `asligul/v10-experiments`.
- Report-text and figure changes produced in the claude.ai chat session were applied directly into the shared report document rather than pushed as a separate repository commit.
- Review feedback on the v1.0 draft was shared with teammates directly.

#### 5. Prompts / Instructions (examples)

- Asked for the k-core filtering step to be recomputed so that it only uses the training partition, not the combined train+test data, after identifying this as a leakage source.
- Asked for the pipeline figure to use standard flowchart symbols (cylinder, predefined-process box, parallelogram) instead of plain rectangles, and for the arrow logic to match the text exactly.
- Asked for a point-by-point validation of an externally-produced critique against our own course roadmap before applying any of its suggested fixes.
- Asked for the ablation and significance command to be run for all five seeds without changing the config or the code, and to report and stop if a command failed.
- Asked for only the light summaries to be committed to my own branch, with `git status --short` shown first and no raw data or `runs/`.
- Asked for the integrated branch to be read and the report tables compared with the JSON summaries, with a list of what has to change before submission.

#### 6. Verification and Responsibility

I checked every numeric claim in the rewritten Section III (train/validation/test partition sizes, density, sparsity) against the actual pipeline output before accepting it into the report. I independently verified an external AI-written critique's claims against our own roadmap documents before acting on any of them, catching one inaccurate claim in it (the abstract-placeholder issue) and one gap it had missed (the LFM-BeyMS group-label limitation disclosure). I visually reviewed the rasterized PDF pages myself before confirming each formatting fix, rather than relying on text extraction alone.

For the v1.0 runs, the baseline numbers from the new ablation runs were compared with the earlier t011 summaries, the six summary JSON files were checked for NaN/Inf before the push, and the numbers in Table IV, the abstract and the conclusion were compared with the JSON summaries by script and read by hand. I decided myself which results are reported, what is claimed in the text, and which runs are used.

I reviewed all AI-assisted outputs and take responsibility for them.

#### 7. Time / Usage Note

Ablation run time: about 1 h 21 min (LFM) and 1 h 02 min (Yambda), plus the failed Music4All-Onion attempt of about 11 h.

### 6.2 Aslıgül Tercüman

#### 1. Tools and Models

| Tool | Model / version | Used for | Period (dates) |
|---|---|---|---|
| Claude (Claude app, agentic workspace) | Claude Opus 5.5 | Drafting Section V.D, Introduction–Results consistency audit, Title/Abstract/Index Terms, Section VI; v0.3→v1.0 revision log; numeric cross-check of the draft against `t011_summaries` JSON files; guidance on running/sharing Music4All-Onion seeds 7 and 999; drafting this log | 2026-12-16, 2026-12-21 |
| Microsoft Word | — (no AI feature used) | Final 8-page / Section VI ≤ 0.5 page layout check (`V10-S4`) | December 2026 |

#### 2. Tasks Done with AI

| Task / branch | What the AI did | What I did / checked myself | Output (file, commit, JSON) |
|---|---|---|---|
| `V10-S1` — Section V.D (Limitations and Threats to Validity), `asligul/v10-writing-review` | Drafted a full (~430 words) and a short (~210 words) V.D covering the missing-not-at-random assumption in model and evaluation, LFM-BeyMS acoustic gaps, Music4All-Onion tag/artist-file gaps, Yambda's lack of side features, warm-start pruning, and limits of offline metrics. Used only numbers already in the v0.3 report and `docs/reports/t011_summaries/`; left `{{…}}` placeholders for numbers that depend on v1.0 runs. | Provided the source files (v0.3 `.tex`, `V10_TEAM_PLAN.md`, the three datasets' `summary_mean_std.json`, `summary_table.md`, `val_selected_params.json`); reviewed the text and chose the version for the page budget | `report/v10_SECTION_V_VI_DRAFT.md` (Part 1); commit `5f658aa` |
| `V10-S1` — Introduction–Results consistency audit | Checked 18 claims in the Title, Abstract, Index Terms, Sections I–III and Fig. 1 against the verified results, with `.tex` line numbers and a verdict (supported / partly / not supported) plus a proposed fix for each. Found from the JSON summaries that on Music4All-Onion the unconstrained ALS point (NDCG@10 0.2687, DiscProp@10 0.3328) dominates the δ = 0.7 point (0.2675, 0.3061), which weakens the "Pareto frontier" wording. | Reviewed each audit row and decided which fixes to pass to Abdullah for `V10-A2` | `report/v10_SECTION_V_VI_DRAFT.md` (Part 2) |
| `V10-S2` — Final Title, Abstract, Index Terms | Proposed three titles (one recommended), a ~230-word standalone abstract with a provenance table mapping every number to its JSON field, and revised Index Terms (removed unevaluated "knowledge base" and "hybrid recommender"). | Chose the final title ("Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation") and approved the abstract wording | `report/v10_SECTION_V_VI_DRAFT.md` (Part 3) |
| `V10-S2` — Section VI (Conclusion) | Drafted a ~300-word conclusion: one evidence-backed answer per RQ1–RQ4 and four future-work items derived from the findings. | Checked length in Word against the ≤ 0.5 page limit | `report/v10_SECTION_V_VI_DRAFT.md` (Part 4) |
| Revision log | Created the v0.3→v1.0 log with 23 entries (R01–R23), each with Section / What changed / Why / Status, plus a pre-merge checklist. | Updated statuses as Merve's and Abdullah's outputs arrived | `report/v10_REVISION_LOG.md` |
| Numeric verification of the drafts | Ran a Python script over the three `summary_mean_std.json` files to re-tabulate every metric used, confirmed seed counts and max std values, and corrected table references to LaTeX labels (`tab:rq1_results`, `tab:rq234_results`) to avoid wrong table numbers. | Spot-checked numbers against the report tables | (no separate file; checks reflected in the two drafts) |
| Music4All-Onion seeds 7 and 999 (support for `V10-M1`) | Explained that the seed runs can be done independently of Merve, listed prerequisites (frozen config hash, package versions, no re-tuning), and gave PowerShell commands as a template plus a verification script (deterministic models must match the 3-seed means exactly). Later, since I had already run all seeds in v0.3, advised verifying them and sharing only lightweight summaries on a separate branch. **The AI did not run any experiment.** | Ran the seed experiments myself during v0.3; verified config hash / deterministic values; shared results with Merve | Seed outputs from `asligul/runs-v03-m4all-5seed` and `asligul/v10-experiments`; files under `docs/reports/v10_summaries/` |
| `V10-M2`: ablation and paired significance on Music4All-Onion (`asligul/v10-experiments`) | Assisted Tercüman with the run | Ran the five-seed leave-one-out ablation and the paired significance tests on Music4All-Onion and shared the summaries | `docs/reports/v10_summaries/music4all_onion/` (JSON/MD), commit `218ed75` |

#### 3. Workflow Diagram

```mermaid
flowchart TD
    A["Aslıgül Tercüman"] -->|"uploads v0.3 .tex, team plan, t011 JSON summaries"| C["Claude Opus 5.5<br/>(Claude app)"]
    C -->|"number cross-check (Python on JSON)"| C
    C --> D1["v10_SECTION_V_VI_DRAFT.md<br/>V.D · audit · title/abstract · VI"]
    C --> D2["v10_REVISION_LOG.md<br/>R01–R23"]
    C --> D3["Seed 7/999 run and<br/>verification guidance"]
    D1 --> R["Aslıgül reviews and edits"]
    D2 --> R
    R --> B1["asligul/v10-writing-review"]
    D3 --> S["Aslıgül's own v0.3 seed runs<br/>(verified by her)"]
    A --> E["Aslıgül's Music4All-Onion<br/>ablation + significance runs<br/>(with Claude)"]
    S --> B2["asligul/runs-v03-m4all-5seed<br/>asligul/v10-experiments"]
    E --> B2
    B1 --> I["antigravity/v10-integration<br/>(Abdullah: .tex / .docx)"]
    B2 --> I
    I --> W["Word check: ≤ 8 pages,<br/>Section VI ≤ 0.5 page"]
```

#### 4. Communication with the Team via Git

- For writing, I worked on my own branch `asligul/v10-writing-review`; no direct commits to `main`, and no `.tex` or `.py` file was changed by me or by the AI.
- Pushed `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md` for Abdullah to integrate into the `.tex`/`.docx` in `V10-A2` (pushed as `5f658aa` on `asligul/v10-writing-review`, integrated in `b67f579`).
- Every `{{…}}` placeholder in the draft is explicitly reserved for numbers from Merve's `docs/reports/v10_summaries/`, so the team knows which sentences wait on her outputs.
- Audit IDs (C1–C18) and revision IDs (R01–R23) let Abdullah apply changes one by one and mark them "Applied" with a commit hash.
- Pushed the Music4All-Onion ablation and paired-significance summaries to `asligul/v10-experiments` (commit `218ed75`), merged into `antigravity/v10-integration` by the coordinator.
- For Music4All-Onion seeds 7 and 999: told Merve the results already existed so she would not re-run them; shared lightweight summaries only (no raw data, no `runs/` folder) via `asligul/runs-v03-m4all-5seed` and `asligul/v10-experiments`.
- Feedback channel: WhatsApp (team group) and GitHub (branch pushes and commits).

#### 5. Prompts / Instructions (examples)

1. "Read `docs/V10_TEAM_PLAN.md` and `report/v03_IEEE_REPORT_DRAFT.tex`; without touching any other `.tex`/`.py` file, create only `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md` for tasks V10-S1 and V10-S2. Do not invent experiment numbers; use only `t011_summaries` and verified report figures."
2. "I want to run one of Merve's Music4All-Onion seeds (7 or 999). Do not start anything without my permission; only explain how, whether I can do it independently, and whether you need file access."
3. "Share the commands I should run as text."
4. "I already ran all seeds in v0.3 — should I open a separate branch and share my results?"

#### 6. Verification and Responsibility

- The AI re-tabulated all metrics from the three `summary_mean_std.json` files with a script before writing, and every number in the abstract has a provenance row naming its JSON field.
- Numbers not yet available (Music4All-Onion 5-seed values, IV.D ablation, IV.E significance) were left as placeholders instead of being estimated.
- The AI could not access the GitHub repository; it worked on copies of the files I uploaded, so line numbers in the audit refer to the uploaded v0.3 `.tex`.
- I interpreted the findings myself where judgment was needed: choosing the title, deciding which audit fixes to apply, and choosing between the full and short V.D.
- The seed experiments were run by me, not by the AI; the AI only provided guidance and a verification checklist.

I reviewed all AI-assisted outputs and take responsibility for them.

#### 7. Time / Usage Note (optional)

Two Claude sessions in one conversation: 2026-12-16 (about 22:00–22:45 Istanbul time; drafting, verification, seed guidance) and 2026-12-21 (this log).

### 6.3 Abdullah Avcı (orchestrator)

Avcı supervised the workflow in Sections 2–4 and coordinated the fixes in Section 5. The table links team assignments to their outputs and checks.

| Task ID | Scope | Primary Executor(s) | Independent Auditor | Verified Artifacts & Outcomes |
| :--- | :--- | :--- | :--- | :--- |
| **`T-011` / `V10-M1`** | Music4All-Onion 5-seed completion (`[42, 123, 2026, 7, 999]`) | Human Team (Aslıgül) | Independent manifest/SHA-256 verification (Devir #23) | Replaced preliminary 3-seed outputs in `docs/reports/t011_summaries/music4all_onion/` with consistent 5-seed run (`n_users=112,358`, `fit_unique_pairs=41,706,712`, frozen SHA-256 verified, 0 NaN/Inf). |
| **`V10-A1`** | Paired significance (`IV-E`) & leave-one-out ablation (`IV-D`) implementation | Antigravity (`antigravity/v10-sig-ablation`) | OpenAI Codex CLI (`codex_cross_checker`: **PASS**, `2d09bb9`) | Added `src/significance.py`, `src/ablation.py`, `return_per_user` in `src/evaluator.py`, `tests/test_significance.py`, `tests/test_ablation.py`, and `docs/MERVE_V10_RUN_GUIDE.md` (`85 passed`). |
| **`V10-M1` / `V10-M2`** | Local real-data ablation & significance execution across all 3 corpora | Merve (LFM-BeyMS and Yambda), Aslıgül (Music4All-Onion) | Manifest & JSON verification (`config_sha256` match) | Generated `docs/reports/v10_summaries/{lfm_beyms,yambda,music4all_onion}/{ablation_summary.json,significance_discovery.json,significance_full_warm.json}` (5 seeds, zero test tuning, `universal_mean_pop_pct_u` taste profile). |
| **`V10-S1` / `V10-S2`** | Section V.D limitations, v0.3→v1.0 audit, Abstract/Conclusion drafting | Aslıgül with Claude + Antigravity (abstract) | Cross-checked against `verify_*.json` and `t011_summaries/` | Drafted `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md`; resolved `3,595/3,471,884` (`0.10%`) non-finite clarification, Audit #1/#20, repo-path traceability, and `F-1` (initially pending, later accepted). |
| **`V10-A2`** | Automated v1.0 tables, IEEE LaTeX/Word synchronization, AI Log & zip packager | Antigravity (draft and packaging), Codex CLI (editing) | Codex CLI (read-only audits) | Built `scripts/build_v10_tables.py` + `report/tables/v10_{ablation,significance}.{tex,md}`, `report/v10_IEEE_REPORT.tex`, synchronized `report/build_ieee_docx.py`, `report/I2RS_2627F_GroupA_v10_AI_LOG.md`, and `scripts/make_v10_zip.py`. |
| **`V10-A2` edits** | Tables, figures and text | OpenAI Codex CLI | Team review | Simplified Table IV, converted Tables V and VI to Figs. 5 and 6, shortened Sections IV and V and addressed audit findings. |
| **v1.0 coordination** | Integration, task assignment, pytest and PDF build | Claude Code | Codex CLI (visual page check) | Integrated both experiment branches and measured 8 pages with Sections IV+V within 3 pages. |

## 7. Quality & Integrity Checks

1. **Zero-Leakage & Frozen Config Lock:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) remained completely unmodified from `v0.3` through `v1.0`; every `t011_summaries/` and `v10_summaries/` JSON records the identical SHA-256 hash `16ededef3db1fe0515aeddf4929340a3d1b11cb9cfa813281e53a00016ad2b65`.
2. **Zero Fabricated Metrics or Statistics:** All numbers in `TABLE IV`, Figs. 5 and 6, and Sections IV–VI are programmatically generated or verified directly from `docs/reports/` JSON files.
3. **Statistical Nuance & Honest Effect-Size Reporting:** In Section V-A, "large" rank-biserial correlations (`|r| >= 0.5`) for popularity reductions in ablation are explicitly distinguished from raw magnitude shifts (`Δ` and Cohen's `d_z`), preventing directional consistency from being overstated as a large practical change.
4. **Transparent Scope & Environment Disclosures:**
   - The separate Windows/Python 3.14 CPU environment used for the 5-seed `Music4All-Onion` run (`n_users=112,358`) is disclosed in this log; Section V-D notes the separate hardware as a limitation.
   - Universal interaction-only taste (`universal_mean_pop_pct_u`) in Section IV-D and the absence of content variants (`gamma=0.0`) on `Yambda-50M` are explicitly stated.
   - Unlinked artist metadata on `Music4All-Onion` and unit-tested but unevaluated software extensions (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`) are transparently disclosed.
5. **Privacy & Packaging Guardrails:** Personal email addresses were removed from author blocks in `report/v10_IEEE_REPORT.tex` and `report/build_ieee_docx.py`; `scripts/make_v10_zip.py` enforces an allowlist, rejects raw data/Word artifacts (`.parquet`, `.tsv`, `.bz2`, `.npz`, `.csv`, `.docx`), and scans text files for local absolute paths, personal emails, and Google Docs links before creating a submission archive.

---

### Pre-Submission Sign-Off

Before building the final submission archive, the human team confirms:
- [x] Title decision (`F-1` in `report/v10_SECTION_V_VI_DRAFT.md`) finalized: ACCEPTED (team, 2026-12-20) — *"Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation"*.
- [x] Coordinator measured the eight-page build. Codex visually checked the earlier seven-page build.
- [x] Codex audits recorded — 2026-12-20 audit 1 FAIL → fixes; audit 2 FAIL (minor: logs, tie wording, std rounding) → fixes
- [x] Final submission archive created via `python scripts/make_v10_zip.py --include-pdf --output <path>` and verified clean.

**Human Accountability Statement:** Consistent with the *AI Usage Statement* and *Author Contributions (CRediT)* in `report/v10_IEEE_REPORT.tex`, all AI-assisted code, tables, figures, and drafted text were reviewed, verified against JSON manifests, and edited by the student authors. **Merve Selçuk**, **Abdullah Avcı**, and **Aslıgül Tercüman** take full academic responsibility for all content, experimental results, statistical analyses, references, code, and scientific claims in this `v1.0` submission.

- **Team Sign-Off Date & Confirmation:** 22 December 2026 — approved by Merve Selçuk, Abdullah Avcı, and Aslıgül Tercüman.
