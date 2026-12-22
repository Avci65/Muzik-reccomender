## Aslıgül Tercüman — AI Usage Contribution

### 1. Tools and Models

| Tool | Model / version | Used for | Period (dates) |
|---|---|---|---|
| Claude (Claude app, agentic workspace) | Claude Opus 5.5 | Drafting Section V.D, Introduction–Results consistency audit, Title/Abstract/Index Terms, Section VI; v0.3→v1.0 revision log; numeric cross-check of the draft against `t011_summaries` JSON files; guidance on running/sharing Music4All-Onion seeds 7 and 999; drafting this log | 2026-12-16, 2026-12-21 |
| Microsoft Word | — (no AI feature used) [[TO CONFIRM]] | Final 8-page / Section VI ≤ 0.5 page layout check (`V10-S4`) | [[TO CONFIRM]] |
| [[TO CONFIRM: any other AI tool used, e.g. ChatGPT/Gemini for translation or proofreading — remove row if none]] | | | |

### 2. Tasks Done with AI

| Task / branch | What the AI did | What I did / checked myself | Output (file, commit, JSON) |
|---|---|---|---|
| `V10-S1` — Section V.D (Limitations and Threats to Validity), `asligul/v10-writing-review` | Drafted a full (~430 words) and a short (~210 words) V.D covering the missing-not-at-random assumption in model and evaluation, LFM-BeyMS acoustic gaps, Music4All-Onion tag/artist-file gaps, Yambda's lack of side features, warm-start pruning, and limits of offline metrics. Used only numbers already in the v0.3 report and `docs/reports/t011_summaries/`; left `{{…}}` placeholders for numbers that depend on v1.0 runs. | Provided the source files (v0.3 `.tex`, `V10_TEAM_PLAN.md`, the three datasets' `summary_mean_std.json`, `summary_table.md`, `val_selected_params.json`); reviewed the text and chose the version for the page budget [[TO CONFIRM]] | `report/v10_SECTION_V_VI_DRAFT.md` (Part 1); commit [[TO CONFIRM]] |
| `V10-S1` — Introduction–Results consistency audit | Checked 18 claims in the Title, Abstract, Index Terms, Sections I–III and Fig. 1 against the verified results, with `.tex` line numbers and a verdict (supported / partly / not supported) plus a proposed fix for each. Found from the JSON summaries that on Music4All-Onion the unconstrained ALS point (NDCG@10 0.2687, DiscProp@10 0.3328) dominates the δ = 0.7 point (0.2675, 0.3061), which weakens the "Pareto frontier" wording. | Reviewed each audit row and decided which fixes to pass to Abdullah for `V10-A2` [[TO CONFIRM]] | `report/v10_SECTION_V_VI_DRAFT.md` (Part 2) |
| `V10-S2` — Final Title, Abstract, Index Terms | Proposed three titles (one recommended), a ~230-word standalone abstract with a provenance table mapping every number to its JSON field, and revised Index Terms (removed unevaluated "knowledge base" and "hybrid recommender"). | Chose the final title and approved the abstract wording [[TO CONFIRM: which title was chosen]] | `report/v10_SECTION_V_VI_DRAFT.md` (Part 3) |
| `V10-S2` — Section VI (Conclusion) | Drafted a ~300-word conclusion: one evidence-backed answer per RQ1–RQ4 and four future-work items derived from the findings. | Checked length in Word against the ≤ 0.5 page limit [[TO CONFIRM]] | `report/v10_SECTION_V_VI_DRAFT.md` (Part 4) |
| Revision log | Created the v0.3→v1.0 log with 23 entries (R01–R23), each with Section / What changed / Why / Status, plus a pre-merge checklist. | Updated statuses as Merve's and Abdullah's outputs arrived [[TO CONFIRM]] | `report/v10_REVISION_LOG.md` |
| Numeric verification of the drafts | Ran a Python script over the three `summary_mean_std.json` files to re-tabulate every metric used, confirmed seed counts and max std values, and corrected table references to LaTeX labels (`tab:rq1_results`, `tab:rq234_results`) to avoid wrong table numbers. | Spot-checked numbers against the report tables [[TO CONFIRM]] | (no separate file; checks reflected in the two drafts) |
| Music4All-Onion seeds 7 and 999 (support for `V10-M1`) | Explained that the seed runs can be done independently of Merve, listed prerequisites (frozen config hash, package versions, no re-tuning), and gave PowerShell commands as a template plus a verification script (deterministic models must match the 3-seed means exactly). Later, since I had already run all seeds in v0.3, advised verifying them and sharing only lightweight summaries on a separate branch. **The AI did not run any experiment.** | Ran the seed experiments myself during v0.3; verified config hash / deterministic values [[TO CONFIRM]]; shared results with Merve [[TO CONFIRM]] | Branch `asligul/v10-m4a-seeds-7-999` [[TO CONFIRM: created or not]]; files under `docs/reports/v10_summaries/` [[TO CONFIRM]] |

### 3. Workflow Diagram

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
    S -.->|"[[TO CONFIRM]]"| B2["asligul/v10-m4a-seeds-7-999"]
    B1 --> I["antigravity/v10-integration<br/>(Abdullah: .tex / .docx)"]
    B2 -.-> M["Merve: 5-seed aggregation"]
    M -.-> I
    I --> W["Word check: ≤ 8 pages,<br/>Section VI ≤ 0.5 page"]
```

### 4. Communication with the Team via Git

- Worked only on my own branch `asligul/v10-writing-review`; no direct commits to `main`, and no `.tex` or `.py` file was changed by me or by the AI.
- Pushed `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md` for Abdullah to integrate into the `.tex`/`.docx` in `V10-A2` [[TO CONFIRM: commit hash]].
- Every `{{…}}` placeholder in the draft is explicitly reserved for numbers from Merve's `docs/reports/v10_summaries/`, so the team knows which sentences wait on her outputs.
- Audit IDs (C1–C18) and revision IDs (R01–R23) let Abdullah apply changes one by one and mark them "Applied" with a commit hash.
- For Music4All-Onion seeds 7 and 999: told Merve the results already existed so she would not re-run them [[TO CONFIRM]]; shared lightweight summaries only (no raw data, no `runs/` folder) [[TO CONFIRM: branch or direct hand-off]].
- Feedback channel: [[TO CONFIRM: e.g. WhatsApp / GitHub PR comments / HANDOFF.md]].

### 5. Prompts / Instructions (examples)

1. "Read `docs/V10_TEAM_PLAN.md` and `report/v03_IEEE_REPORT_DRAFT.tex`; without touching any other `.tex`/`.py` file, create only `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md` for tasks V10-S1 and V10-S2. Do not invent experiment numbers; use only `t011_summaries` and verified report figures."
2. "I want to run one of Merve's Music4All-Onion seeds (7 or 999). Do not start anything without my permission; only explain how, whether I can do it independently, and whether you need file access."
3. "Share the commands I should run as text."
4. "I already ran all seeds in v0.3 — should I open a separate branch and share my results?"

### 6. Verification and Responsibility

- The AI re-tabulated all metrics from the three `summary_mean_std.json` files with a script before writing, and every number in the abstract has a provenance row naming its JSON field.
- Numbers not yet available (Music4All-Onion 5-seed values, IV.D ablation, IV.E significance) were left as placeholders instead of being estimated.
- The AI could not access the GitHub repository; it worked on copies of the files I uploaded, so line numbers in the audit refer to the uploaded v0.3 `.tex`.
- I interpreted the findings myself where judgment was needed: choosing the title, deciding which audit fixes to apply, and choosing between the full and short V.D [[TO CONFIRM]].
- The seed experiments were run by me, not by the AI; the AI only provided guidance and a verification checklist.

I reviewed all AI-assisted outputs and take responsibility for them.

### 7. Time / Usage Note (optional)

Two Claude sessions in one conversation: 2026-12-16 (about 22:00–22:45 Istanbul time; drafting, verification, seed guidance) and 2026-12-21 (this log).
