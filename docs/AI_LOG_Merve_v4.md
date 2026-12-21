## Merve Selçuk — AI Usage Contribution

### 1. Tools and Models

| Tool | Model / version | Used for | Period (dates) |
|---|---|---|---|
| Claude (claude.ai, chat) | Claude Sonnet 5 (same thread also shows Claude Sonnet 5.5 in earlier turns) | Reviewing and rewriting Section III (Data and Methodology) text; designing and iterating the pipeline architecture figure (Fig. 2); reviewing PDF drafts against the course roadmap and an external critique; research-question translation and defense/Q&A preparation | 4–8 Dec 2026, continuing 21 Dec 2026 |
| Claude Code (Anthropic), VS Code extension — data and preprocessing sessions | Claude Sonnet 5.5 | Dataset acquisition and integrity checks, preprocessing pipeline (splits_v2: per-user temporal split, train-only k=5 filtering), density/sparsity recalculation, long-tail figure generation, repository maintenance | 4–8 Dec 2026 |
| Claude Code (Anthropic), VS Code extension — v1.0 experiment and review sessions | Claude Sonnet 5.5 (`claude-sonnet-5-5`) for the sessions described here; earlier sessions Claude Opus | Running and monitoring the ablation and significance runs on LFM-BeyMS and Yambda, reading the team repository, reviewing the v1.0 report draft | 4–21 Dec 2026 |

### 2. Tasks Done with AI

| Task / branch | What the AI did | What I did / checked myself | Output (file, commit, JSON) |
|---|---|---|---|
| Section III rewrite | Rewrote III-B and III-D text to match the corrected (train-only k=5) split pipeline's real computed numbers | Verified every numeric claim (train/validation/test sizes, density, sparsity) against the actual pipeline output before accepting the wording | Report text, Section III-B/III-D (applied directly in the shared doc) |
| Pipeline figure (Fig. 2) | Produced three successive versions of the architecture flowchart; corrected an arrow-routing error (Mixed hybrid → Evaluation) flagged by an external review as contradicting the report text | Requested the shape conventions (cylinder for raw data, predefined-process box for the four parallel mechanisms, parallelogram for evaluation); verified the final version matched the report text exactly | `pipeline_flowchart_v3.png` (local file, 8 Dec 2026; not committed to any repository) |
| Baseline design | Proposed and justified a 5-baseline set (popularity, random, ItemKNN, binary-confidence ALS reuse, personal-frequency); recommended deferring BPR-MF as an optional extension given Music4All-Onion's scale | Made the final decision on which baselines to include and the justification for each | Report text, Section III-F (Baselines) |
| Submission review (v0.1, v0.2) | Checked two PDF drafts against course roadmap requirements and a critique another AI had produced; flagged typos, a broken DOI, figure-numbering errors, a duplicated sentence fragment, and literal unrendered markdown left in the text | Validated each flagged issue against the actual PDF (text extraction + page rasterization) before confirming it; independently caught one gap the external critique had missed (LFM-BeyMS group-label limitation disclosure) and corrected one of its inaccurate claims (abstract-placeholder status) | Review notes only, no separate file |
| splits_v2 pipeline (separate Claude Code session) | Implemented train-only k=5 filtering, per-user temporal split (≈72/8/20), corrected density/sparsity calculation (unique pairs, not raw rows), long-tail plot | Approved the corrected methodology and the k=5 threshold after reviewing a k=3/5/10 sensitivity comparison across all three datasets | Commits `3ee7dc2`, `15cb3f1` (8 Dec 2026, author Merve Selçuk, `MERVE` branch of my own `mersell/RecommenderSystem` repository); `DATA_SUMMARY.md`, `README.md`, `figures/` |
| V10-M2: ablation + paired significance on LFM-BeyMS (`merve/v10-experiments`) | Started `python -m src.ablation` (5 seeds), monitored the run, summarised results | Decided what to run, kept the frozen config and repo code unchanged, checked that outputs had no NaN/Inf | `docs/reports/v10_summaries/lfm_beyms/` (JSON/MD), commit `bb72568` |
| V10-M2: ablation + paired significance on Yambda | Same as above (run took about 1 h 02 min); compared baseline numbers with the earlier t011 summaries | Checked that ItemKNN / ALS-Binary / ALS-Raw / ALS-Log values matched the t011 summaries | `docs/reports/v10_summaries/yambda/`, commit `bb72568` |
| Music4All-Onion ablation attempt (local) | Started and monitored a 5-seed run | Run was killed after about 11 h by a Windows Update reboot and produced no outputs. It was not rerun because Aslıgül produced the 5-seed Music4All-Onion results and ablation, which are the ones reported | none (not used in the report) |
| Review of the integrated v1.0 report (`antigravity/v10-integration`, a347802) | Exported the branch read-only, read the `.tex`, revision log and AI log, compared table values with the JSON summaries, ran the test suite on the export, drafted a Turkish reading copy and a list of issues | Read the findings myself and decided what to forward to teammates; the review notes are for internal use and are not part of the submission | local review notes (not committed) |

### 3. Workflow Diagram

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

### 4. Communication with the Team via Git

- Pushed the corrected `splits_v2` pipeline, `DATA_SUMMARY.md`, and the density/long-tail figures to the `MERVE` branch (commits `3ee7dc2`, `15cb3f1`).
- Pushed the ablation and paired-significance summaries for LFM-BeyMS and Yambda to `merve/v10-experiments` (commit `bb72568`, under `docs/reports/v10_summaries/{lfm_beyms,yambda}/`). Only light JSON/MD summaries were committed; raw data, splits and `runs/` were not.
- The integration branch `antigravity/v10-integration` merged this branch together with Aslıgül's `asligul/v10-experiments`.
- Report-text and figure changes produced in the claude.ai chat session were applied directly into the shared report document rather than pushed as a separate repository commit.
- Review feedback on the v1.0 draft was shared with teammates directly.

### 5. Prompts / Instructions (examples)

- Asked for the k-core filtering step to be recomputed so that it only uses the training partition, not the combined train+test data, after identifying this as a leakage source.
- Asked for the pipeline figure to use standard flowchart symbols (cylinder, predefined-process box, parallelogram) instead of plain rectangles, and for the arrow logic to match the text exactly.
- Asked for a point-by-point validation of an externally-produced critique against our own course roadmap before applying any of its suggested fixes.
- Asked for the ablation and significance command to be run for all five seeds without changing the config or the code, and to report and stop if a command failed.
- Asked for only the light summaries to be committed to my own branch, with `git status --short` shown first and no raw data or `runs/`.
- Asked for the integrated branch to be read and the report tables compared with the JSON summaries, with a list of what has to change before submission.

### 6. Verification and Responsibility

I checked every numeric claim in the rewritten Section III (train/validation/test partition sizes, density, sparsity) against the actual pipeline output before accepting it into the report. I independently verified an external AI-written critique's claims against our own roadmap documents before acting on any of them, catching one inaccurate claim in it (the abstract-placeholder issue) and one gap it had missed (the LFM-BeyMS group-label limitation disclosure). I visually reviewed the rasterized PDF pages myself before confirming each formatting fix, rather than relying on text extraction alone.

For the v1.0 runs, the baseline numbers from the new ablation runs were compared with the earlier t011 summaries, the six summary JSON files were checked for NaN/Inf before the push, and the numbers in Table IV, the abstract and the conclusion were compared with the JSON summaries by script and read by hand. I decided myself which results are reported, what is claimed in the text, and which runs are used.

I reviewed all AI-assisted outputs and take responsibility for them.

### 7. Time / Usage Note

Ablation run time: about 1 h 21 min (LFM) and 1 h 02 min (Yambda), plus the failed Music4All-Onion attempt of about 11 h.
