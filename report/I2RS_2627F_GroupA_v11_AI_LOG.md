# AI Usage Log: I2RS 2627F Group A (v1.1)

> **Purpose:** what the AI tools did in v1.1, what each member did and checked, and which AI mistakes were found and corrected.

| Field | Value |
|---|---|
| **Course** | Introduction to Recommender Systems (I2RS 2627F) |
| **Group and authors** | **Group A:** Merve Selçuk, Abdullah Avci, Aslıgül Tercüman |
| **Milestone** | v1.1, 29 December 2026 |
| **Period of this log** | 22 to 28 December 2026; earlier milestones are in `supplementary_material_v1.1/history/` |
| **Experiment settings** | `configs/experiment_v03.yaml`, frozen on 9 December 2026, not changed in v1.1 |
| **Tests** | 148 passed |
| **Report** | 8 pages |
| **Numbers checked against the results** | 165 of 165 agree (`code/scripts/compare_with_report.py`) |

Tercüman and Selçuk stated what they did and checked in Sections 6.1 and 6.2. The rest was written with Claude Code from commit messages, repository files and answers given by Avci.

## The whole project in one diagram

```mermaid
flowchart TB
    subgraph D["1. Data"]
        direction TB
        D1[("Music4All-Onion<br/>116,322 listeners")]
        D2[("LFM-BeyMS<br/>4,148 listeners")]
        D3[("Yambda-50M<br/>9,232 listeners")]
    end
    D --> P["2. Preparation<br/>each history split by time, k = 5 filter on training data only"]
    P --> M
    subgraph M["3. Four signals"]
        direction TB
        M1["RQ1 Frequency<br/>ALS: binary, raw, log"]
        M2["RQ2 Taste<br/>popularity profile"]
        M3["RQ3 Content<br/>audio and genre"]
        M4["RQ4 Repeat<br/>familiar or new"]
    end
    M --> H["4. Mixed hybrid<br/>the four lists take turns in one Top-10"]
    M --> E
    H --> E["5. Evaluation<br/>five seeds, full catalogue,<br/>baselines, ablation, paired tests"]
    E --> J[("6. Stored results<br/>JSON files")]
    J -->|165 numbers of the report checked| O
    subgraph O["7. Outputs"]
        direction TB
        O1["Report<br/>8 pages"]
        O2["Presentation<br/>16 scenes"]
        O3["Demo<br/>works offline"]
    end

    classDef data fill:#e3eefb,stroke:#2f6fb5,color:#111
    classDef cf fill:#dbe8ff,stroke:#2563eb,color:#111
    classDef taste fill:#ffe9d1,stroke:#d97706,color:#111
    classDef content fill:#dcf5e3,stroke:#15803d,color:#111
    classDef repeat fill:#eee3fb,stroke:#7e3fbf,color:#111
    classDef step fill:#f4f4f5,stroke:#52525b,color:#111
    classDef mix fill:#fde8ec,stroke:#be123c,color:#111
    class D1,D2,D3,J data
    class M1 cf
    class M2 taste
    class M3 content
    class M4 repeat
    class P,E,O1,O2,O3 step
    class H mix
```

Yambda-50M has no content features, so its mixed hybrid uses three lists. The listener numbers are those of the final training data (Table II of the report).

## 1. Tools and responsibility

| Member | Tool and model | Work in v1.1 |
|---|---|---|
| Abdullah Avci | Claude Code (Claude Opus 5.6); OpenAI Codex CLI (GPT-6.3 Astra); Antigravity (Gemini 4 Neon) | Task plan, mixed hybrid evaluation code, one-command runner, feedback changes, demo, presentation, report text, branch merges |
| Merve Selçuk | Claude Code (Claude Sonnet 5.5, then Claude Sonnet 5.6 and Claude Opus 5.6) | Evidence screen, metric card, LFM-BeyMS and Yambda-50M mixed hybrid runs, revision log, suggestions for Sections IV and V, a version of the demo interface, experimental Turkish model |
| Aslıgül Tercüman | Claude app (Claude Haiku 5.5, then Claude Sonnet 5.6 and Claude Opus 5.6) | Profile screen, dataset card, Music4All-Onion mixed hybrid run, README files, this log, suggestions for Sections I to III, language limit in the presentation |

## 2. How the team and the AI tools worked together

```mermaid
flowchart TB
    H["Human team<br/>decides, checks, approves"] --> C["Claude Code · Opus 5.6 orchestrator<br/>Avci's computer"]
    H --> M["Selçuk · Claude Code<br/>Sonnet 5.5, Sonnet 5.6, Opus 5.6"]
    H --> A["Tercüman · Claude app<br/>Haiku 5.5, Sonnet 5.6, Opus 5.6"]
    M --> B["Selçuk's branches<br/>evidence screen, metric card,<br/>LFM-BeyMS and Yambda-50M runs"]
    A --> W["Tercüman's branch<br/>profile screen, dataset card,<br/>Music4All-Onion run"]
    B & W --> C
    subgraph Production["Production with Claude Code"]
        direction TB
        P1["Evaluation code"]
        P2["Demo"]
        P3["Presentation"]
        P4["Report text"]
    end
    subgraph Verification["Verification, read only"]
        direction TB
        V1["Codex · GPT-6.3 Astra"]
        V2["Antigravity · Gemini 4 Neon"]
    end
    C --> Production
    C --> Verification
    Verification -->|"findings, each one checked"| C
    Production --> I["Team branch<br/>claude/v11-sunum"]
    I --> T["148 tests · 165 numbers · 8 pages"] --> Z["Submission package"]
    T -.->|after user approval| F["main"]

    classDef human fill:#fff4d6,stroke:#b7791f,color:#111
    classDef lead fill:#dbe8ff,stroke:#2563eb,stroke-width:3px,color:#111
    classDef member fill:#e8f5ec,stroke:#15803d,color:#111
    classDef check fill:#eee3fb,stroke:#7e3fbf,color:#111
    classDef step fill:#f4f4f5,stroke:#52525b,color:#111
    class H human
    class C lead
    class M,A,B,W member
    class V1,V2 check
    class P1,P2,P3,P4,I,T,Z,F step
```

## 3. Communication through Git

```mermaid
sequenceDiagram
    participant M as Selçuk and Tercüman
    participant Git as Repository
    participant C as Claude Code (Avci)
    participant R as Codex and Antigravity
    participant U as Avci
    C->>Git: Task files for each member
    M->>Git: Results and screens on their own branches
    C->>Git: Fetch the branches
    C->>C: Compare numbers with the result files, run the tests
    U->>C: Approve the merge
    C->>R: Copy without private data, read only
    R-->>C: Findings
    C->>C: Check each finding, correct the confirmed ones
    U->>C: Approve the push
    C->>Git: Push to the team branch
```

## 4. Timeline

```mermaid
gantt
    dateFormat YYYY-MM-DD
    axisFormat %d %b
    tickInterval 1day
    todayMarker off
    section Selçuk
    Evidence screen, metric card, two runs       :s1, 2026-12-23, 1d
    Demo interface version                       :s2, 2026-12-23, 2d
    Experimental Turkish model                   :s3, 2026-12-24, 2d
    Second check of tables and metric card       :s4, 2026-12-28, 1d
    section Tercüman
    Profile screen, dataset card                 :t1, 2026-12-23, 1d
    Music4All-Onion run                          :t2, 2026-12-23, 2d
    README files and this log                    :t3, 2026-12-24, 1d
    Sections I to III, language limit            :t4, 2026-12-27, 1d
    section Avci
    Mixed hybrid code and one-command runner     :a1, 2026-12-22, 3d
    Demo                                         :a2, 2026-12-22, 6d
    Presentation                                 :a3, 2026-12-25, 2d
    Report v1.1                                  :a4, 2026-12-26, 3d
    section Review
    Codex, 3D demo                               :r0, 2026-12-24, 1d
    Antigravity, slides                          :r2, 2026-12-26, 1d
    Codex and Antigravity, whole package         :r1, 2026-12-28, 1d
```

## 5. AI mistakes and how they were found

| Date | What was wrong | Found by | Correction |
|---|---|---|---|
| 23 Dec | Six entries of the revision log were wrong, because the AI had read an old copy of v1.0 | Avci's review; compared with the files at Selçuk's request | Entries deleted (`7163361`) |
| 23 Dec | The report called ItemKNN the leader on Music4All-Onion; the results show a tie with ALS-Log | Selçuk with Claude Sonnet 5.5 | Text and table note corrected |
| 24 Dec | Seven issues in the 3D version of the demo | Codex | Fixed (`fd646d6`) |
| 28 Dec | The note of Table V gave 0.003 as the largest standard deviation; it is 0.001 | Codex; also found by Selçuk with Claude Opus 5.6 | Note corrected (`40e793c`) |
| 28 Dec | A reference to a section that does not exist, an effect size that was announced but not reported, and Table III contradicting Table VI on artist names | Antigravity | Report corrected (`f7c9891`) |
| 28 Dec | The slide on earlier work showed one study as using content features | Antigravity | Slide corrected (`f7c9891`) |
| 28 Dec | Reviewers reported missing figure files and a broken build of the presentation | Checked against the repository | Rejected: the files were missing only in the copy given to the reviewers |
| 28 Dec | An added sentence moved the report to nine pages | Page count of the PDF | Text shortened; the package script now stops when the page count is wrong (`52deb39`) |

## 6. Contributions of each member

### 6.1 Merve Selçuk

| Task | What the AI did | What the member did or checked | Output |
|---|---|---|---|
| M1 Evidence screen (23 Dec) | Claude Sonnet 5.5 wrote the screen and the script that builds its data from the JSON summaries; tested both languages in a simulated browser | Opened the screen in a browser, asked for Turkish language support, had Avci's corrections compared with the files first and then approved them | `demo/results.html`, `scripts/build_results_data.py`, commits `371591a`, `7163361`. The screen was later redesigned with Claude Code (Selçuk and Avci). |
| M2 Metric card (23 Dec) | Claude Sonnet 5.5 drafted the card. On 28 December Claude Opus 5.6 recalculated all seven examples with `src/metrics.py` and with a separate calculation; all agree. | Approved the commit and asked for the second check | `cards/metric_card.md`, commit `371591a` |
| Mixed hybrid runs, LFM-BeyMS and Yambda-50M (23 Dec) | Claude Sonnet 5.5 started the existing evaluation command on Selçuk's computer, followed the logs and compared the results with v1.0. The difference is 0.0 on both datasets. Code and settings did not change. | Had the runs started, required unchanged settings and a difference from v1.0 close to zero, approved the commit and push | `docs/reports/v11_summaries/{lfm_beyms,yambda}/`, commit `371591a` |
| M3 Revision log (23 Dec) | Claude Sonnet 5.5 compared the v1.0 and v1.1 reports and added entries. Six entries were wrong because an old copy of v1.0 was used; they were deleted after Avci's review. | Asked for Avci's comments to be compared with the files first, then approved the deletions | `report/v11_REVISION_LOG.md`, commits `371591a`, `7163361` |
| M4 Suggestions for Sections IV and V (23 Dec) | Claude Sonnet 5.5 compared the claims of both sections with the JSON summaries and listed corrections (for example, that ItemKNN is tied on Music4All-Onion). On 28 December Claude Opus 5.6 checked the test results, the mixed hybrid numbers and every cell of Tables IV and V again; all agree. It found one wrong table note (the largest standard deviation in Table V). | Approved the commit and asked for the second check | `report/v11_section_IV_V_suggestions_merve.md`, commit `371591a`; applied to the report with Claude Code (Avci) |
| Version of the demo interface (23-24 Dec) | Claude Sonnet 5.5, Claude Sonnet 5.6 and Claude Opus 5.6 wrote the Turkish language layer, themes, the simple view, the hologram map, the card animation and the comparison panel | Tried the versions in Chrome, chose the design, rejected several animations and one page layout, asked for corrections | Merged into the team demo with Claude Code (Avci), commit `2026b5f` |
| Experimental Turkish model (24-25 Dec) | Claude Opus 5.6 searched for data, prepared public listening data (`music-listening-profiles-500k` on Hugging Face, MIT) with audio features from the Kaggle Spotify tracks table (CDLA-Sharing 1.0) and ReccoBeats, trained a second model and wrote the code that joins the two models in one list | Asked for Turkish recommendations; decided on a separate model and on no language filter | Connected to the demo with Claude Code (Avci), commit `b9f8182`; not evaluated and not part of the report |

```mermaid
flowchart LR
    S["Selçuk"] --> C["Claude Code"]
    C --> E["Evidence screen<br/>and metric card"]
    C --> X["Mixed hybrid runs<br/>LFM-BeyMS, Yambda-50M"]
    C --> D["Demo version,<br/>Turkish model"]
    E --> K["Checked in the browser,<br/>approved"]
    X --> Q["Difference from v1.0: 0.0"]
    D --> K2["Tried in Chrome,<br/>designs chosen or rejected"]
    K --> B["Own branch<br/>or repository"]
    Q --> B
    K2 --> B
    B --> T["Merged into the team branch"]
```

### 6.2 Aslıgül Tercüman

| Task | What the AI did | What the member did or checked | Output |
|---|---|---|---|
| A1 Profile screen (23 Dec) | Claude Haiku 5.5 wrote the first profile screen and shared style; tested the values for three listeners against `demo_data.js` in a simulated browser | Opened the screen in a browser, selected all three listeners, and read the values and texts | `demo/index.html`, `demo/style.css`, commit `e2d19eb`. The screens were later redesigned with Claude Code (Avci). |
| A2 Dataset card (23 Dec) | Claude Haiku 5.5 drafted the card and compared the partition counts with `verify_*.json` | checked licences and DOIs on the source pages | `cards/dataset_card.md`, commit `e2d19eb`; later corrections with Claude Code (`8ccb0cf`) |
| Mixed hybrid run, Music4All-Onion (23-24 Dec) | Claude Sonnet 5.6 gave the command and run precautions; afterwards checked that the difference from v1.0 is zero in the committed JSON. The AI did not run the experiment. | Ran the five-seed evaluation on a personal computer, committed and pushed the summaries, merged the demo branch | `docs/reports/v11_summaries/music4all_onion/`, commit `49b8bde` |
| A3 README files (24 Dec) | Claude Sonnet 5.6 drafted the reproduction section and the demo guide; ran the tables-only rebuild and a dry run | Committed the files; did not check the content separately | `README.md`, `demo/README.md` |
| A4 AI log (24 Dec) | Claude Sonnet 5.6 compiled the draft; Claude Opus 5.6 updated this section on 28 December | Stated what had been checked for each task; did not check the rest of the log separately | this file |
| A5 Sections I to III of the report (27 Dec) | Claude Sonnet 5.6 compared Sections I to III with the result files, checked the ten references against Crossref or arXiv, and listed corrections, a language limitation and numbers without a source in the repository | Read the suggestions file; did not check the references separately | `report/v11_section_I_III_suggestions_asligul.md`, `cards/dataset_card.md`, commit `fb9b86c`; the corrections were applied to the report with Claude Code (Avci) after a check of each point. The language limitation is in the presentation only. |
| A6 Language limit in the presentation (27 Dec) | Claude Opus 5.6 compared the numbers of the problem and data scenes with `verify_*.json`, added the language limit to scene 14 and its speaker text, and wrote the prepared question on Turkish songs | Approved a neutral title for the question, opened and read it on the question board, and rehearsed with a timer | `sunum_final_v3/`, commit `9566949`; bar label corrected with Claude Code (Avci) |

```mermaid
flowchart LR
    A["Tercüman"] --> C["Claude app"]
    A -->|ran it in person| X["Music4All-Onion run,<br/>five seeds"]
    C -->|command and precautions| X
    C --> P["Profile screen,<br/>dataset card, README files"]
    C --> W["Suggestions for<br/>Sections I to III"]
    C --> L["Language limit<br/>in the presentation"]
    X --> Q["Difference from v1.0: 0.0"]
    Q --> B["Own branch"]
    P --> B
    W --> B
    L --> B
    B --> T["Merged into the team branch"]
```

### 6.3 Abdullah Avci

| Task | What the AI did | Recorded checks | What the member did or decided |
|---|---|---|---|
| Task plan (22 Dec) | Claude Code drafted the v1.1 task files | Documents only | Asked for the work to be split among the three members and for task files that each member's assistant can read |
| Mixed hybrid and runner (22-24 Dec) | Claude Code wrote the evaluation code. Antigravity wrote the first version of `scripts/run_all.py`; Claude Code completed it. | Synthetic tests; the tables-only run reproduced the v1.0 tables; CF and personal-frequency results equal v1.0 | The course asks every team for a mixed hybrid. The team decided together how to apply it. |
| Instructor feedback (22 Dec) | Claude Code changed the figures to lettered panels, built the Top-10 profile table and made the demo react to mood | Report at 8 pages; demo tried in a browser | Tercüman wrote down the feedback; the team agreed on the changes |
| Demo (22-27 Dec) | Claude Code designed and wrote the screens: track features, Sound match, 3D view, more lists, adding and playing a song, uploading a listening history; later a smoother map, zoom with the mouse wheel and colours for the stars. Codex cross-checked the 3D version and found seven issues, which were fixed. Antigravity checked an intermediate version. | Lists unchanged across tested settings; opened offline in Chrome and Edge | Opened and tried the demo in person, reported what was missing or wrong, and asked for the revisions |
| Experimental Turkish option in the demo (24-25 Dec) | Claude Code, Codex and Antigravity searched for data sources. Claude Code connected a second model, prepared by Selçuk, to the demo. | Browser and Python lists agree at 534 of 538 places; with the option off the lists are unchanged | Asked for the option and approved it. It is not evaluated and is not part of the report. |
| Presentation (25-26 Dec) | Claude Code designed and wrote the slides, animations and Turkish speaker notes. Antigravity reviewed the slides and made a separate draft for comparison; three figures were added after claims from the review were checked against the data. | Every step played through; opened offline in Chrome and Edge | Directed the design and structure: rejected earlier designs, chose animated figures instead of tables, asked for short Turkish notes |
| Report v1.1 (26-28 Dec) | Claude Code wrote the mixed hybrid method and results, revised the abstract, discussion and conclusion, and shortened other parts to stay within eight pages; checked and applied the corrections suggested for Sections I to III. Codex audited the report, revision log, presentation numbers and package on 28 December, and Antigravity reviewed the same material and the cards; Claude Code checked each finding, corrected the confirmed ones and wrote the script that downloads the public raw data (`get_data.py`) and the step that compares the results with the report (`compare_with_report.py`). | 148 tests pass; four of them compare the mixed hybrid table and main numbers with the result files | Decided which tables the report needs and how they look |

```mermaid
flowchart LR
    V["Avci<br/>asks, tries, rejects, approves"] --> C["Claude Code"]
    C --> E["Mixed hybrid code"]
    C --> D["Demo"]
    C --> P["Presentation"]
    C --> R["Report text"]
    E --> O["Codex and Antigravity<br/>review"]
    D --> O
    P --> O
    R --> O
    O -->|findings| C
    O --> T["Tests and comparison<br/>with the results"]
    T --> V
```

## 7. Checks behind the main claims

| Claim | How it was checked | Evidence in the package |
|---|---|---|
| The numbers in the report are the results of the runs | A script reads 165 numbers from the report and compares them with the result files | `code/scripts/compare_with_report.py` |
| The metrics are calculated correctly | Tests on examples calculated by hand; seven worked examples | `code/tests/metric_test_output.txt`, `cards/metric_card.md` |
| The mixed hybrid runs use the same models as v1.0 | CF and personal-frequency results compared with v1.0 | `difference_from_v10` in `code/docs/reports/v11_summaries/*/mixed_hybrid.json` |
| No setting was tuned on test data | The settings file is frozen; its checksum is stored with each result | `code/configs/experiment_v03.yaml` |
| The demo and the presentation work without internet | Opened in a browser with the network switched off: no request, no error | `demo/`, the presentation file |

## 8. Integrity notes

- Experiment settings come from `configs/experiment_v03.yaml`; the v1.1 mixed hybrid runs did no tuning.
- On all three datasets, the CF and personal-frequency NDCG@10 and Recall@10 in the mixed hybrid runs show zero difference from v1.0.
- Sound match, the 3D view, further lists, added songs, uploaded histories and the Turkish option are demo features and were not evaluated.
- No raw data, private playlist or student number is included in this log.
