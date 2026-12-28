# AI Usage Log: I2RS 2627F Group A (v1.1)

Status: **draft**, 28 December 2026; sections 2 and 4 are complete, section 3 waits for its member. Earlier milestones are recorded in `report/I2RS_2627F_GroupA_v10_AI_LOG.md`.

Fields marked `[[TO CONFIRM]]` must be filled in by the named member. The entries for Selçuk were compiled from commit messages, `HANDOFF.md` and repository files; they are not yet confirmed. Avci's part was written with Claude Code from the same records and from answers given by Avci.

## 1. Tools and responsibility

| Member | Tool and model | Work in v1.1 |
|---|---|---|
| Abdullah Avci | Claude Code (Claude Opus 5.6); OpenAI Codex CLI (GPT-6.3 Astra); Antigravity (Gemini 4 Neon) | Task plan, mixed hybrid evaluation code, one-command runner, feedback changes, demo, presentation, report text, branch merges |
| Merve Selçuk | Claude Code (Claude Sonnet 5.5, from commit trailers) | Evidence screen, metric card, LFM-BeyMS and Yambda-50M mixed hybrid runs, revision log, suggestions for Sections IV and V |
| Aslıgül Tercüman | Claude app (Claude Haiku 5.5, then Claude Sonnet 5.6 and Claude Opus 5.6) | Profile screen, dataset card, Music4All-Onion mixed hybrid run, README files, this log, suggestions for Sections I to III, language limit in the presentation |

## 2. Aslıgül Tercüman

| Task | What the AI did | What the member did or checked | Output |
|---|---|---|---|
| A1 Profile screen (23 Dec) | Claude Haiku 5.5 wrote the first profile screen and shared style; tested the values for three listeners against `demo_data.js` in a simulated browser | Opened the screen in a browser, selected all three listeners, and read the values and texts | `demo/index.html`, `demo/style.css`, commit `e2d19eb`. The screens were later redesigned with Claude Code (Avci). |
| A2 Dataset card (23 Dec) | Claude Haiku 5.5 drafted the card and compared the partition counts with `verify_*.json` | checked licences and DOIs on the source pages | `cards/dataset_card.md`, commit `e2d19eb`; later corrections with Claude Code (`8ccb0cf`) |
| Mixed hybrid run, Music4All-Onion (23-24 Dec) | Claude Sonnet 5.6 gave the command and run precautions; afterwards checked that the difference from v1.0 is zero in the committed JSON. The AI did not run the experiment. | Ran the five-seed evaluation on a personal computer, committed and pushed the summaries, merged the demo branch | `docs/reports/v11_summaries/music4all_onion/`, commit `49b8bde` |
| A3 README files (24 Dec) | Claude Sonnet 5.6 drafted the reproduction section and the demo guide; ran the tables-only rebuild and a dry run | Committed the files; did not check the content separately | `README.md`, `demo/README.md` |
| A4 AI log (24 Dec) | Claude Sonnet 5.6 compiled the draft; Claude Opus 5.6 updated this section on 28 December | Stated what she had checked for each task; did not check the rest of the log separately | this file |
| A5 Sections I to III of the report (27 Dec) | Claude Sonnet 5.6 compared Sections I to III with the result files, checked the ten references against Crossref or arXiv, and listed corrections, a language limitation and numbers without a source in the repository | Read the suggestions file; did not check the references separately | `report/v11_section_I_III_suggestions_asligul.md`, `cards/dataset_card.md`, commit `fb9b86c`; the corrections were applied to the report with Claude Code (Avci) after a check of each point. The language limitation is in the presentation only. |
| A6 Language limit in the presentation (27 Dec) | Claude Opus 5.6 compared the numbers of the problem and data scenes with `verify_*.json`, added the language limit to scene 14 and its speaker text, and wrote the prepared question on Turkish songs | Approved a neutral title for the question, opened and read it on the question board, and rehearsed with a timer | `sunum_final_v3/`, commit `9566949`; bar label corrected with Claude Code (Avci) |

## 3. Merve Selçuk

| Task | AI-assisted work recorded in the repository | What the member did or checked | Output |
|---|---|---|---|
| M1 Evidence screen | Screen and its data builder (Claude Sonnet 5.5) | `[[TO CONFIRM]]` | `demo/results.html`, `scripts/build_results_data.py`, commits `371591a`, `7163361` |
| M2 Metric card | Drafted with Claude Sonnet 5.5 | `[[TO CONFIRM]]` | `cards/metric_card.md` |
| Mixed hybrid runs | `[[TO CONFIRM: what the AI did]]` | `[[TO CONFIRM]]` | `docs/reports/v11_summaries/{lfm_beyms,yambda}/` |
| M3, M4 Revision log and report suggestions | Drafted with Claude Sonnet 5.5; numbers compared with JSON summaries | `[[TO CONFIRM]]` | `report/v11_REVISION_LOG.md`, `report/v11_section_IV_V_suggestions_merve.md` |

## 4. Abdullah Avci

| Task | What the AI did | Recorded checks | What the member did or decided |
|---|---|---|---|
| Task plan (22 Dec) | Claude Code drafted the v1.1 task files | Documents only | Asked for the work to be split among the three members and for task files that each member's assistant can read |
| Mixed hybrid and runner (22-24 Dec) | Claude Code wrote the evaluation code. Antigravity wrote the first version of `scripts/run_all.py`; Claude Code completed it. | Synthetic tests; the tables-only run reproduced the v1.0 tables; CF and personal-frequency results equal v1.0 | The course asks every team for a mixed hybrid. The team decided together how to apply it. |
| Instructor feedback (22 Dec) | Claude Code changed the figures to lettered panels, built the Top-10 profile table and made the demo react to mood | Report at 8 pages; demo tried in a browser | Tercüman wrote down the feedback; the team agreed on the changes |
| Demo (22-27 Dec) | Claude Code designed and wrote the screens: track features, Sound match, 3D view, more lists, adding and playing a song, uploading a listening history; later a smoother map, zoom with the mouse wheel and colours for the stars. Codex cross-checked the 3D version and found seven issues, which were fixed. Antigravity checked an intermediate version. | Lists unchanged across tested settings; opened offline in Chrome and Edge | Opened and tried the demo in person, reported what was missing or wrong, and asked for the revisions |
| Experimental Turkish option in the demo (24-25 Dec) | Claude Code, Codex and Antigravity searched for data sources. Claude Code connected a second model, prepared by Selçuk, to the demo. | Browser and Python lists agree at 534 of 538 places; with the option off the lists are unchanged | Asked for the option and approved it. It is not evaluated and is not part of the report. |
| Presentation (25-26 Dec) | Claude Code designed and wrote the slides, animations and Turkish speaker notes. Antigravity reviewed the slides and made a separate draft for comparison; three figures were added after claims from the review were checked against the data. | Every step played through; opened offline in Chrome and Edge | Directed the design and structure: rejected earlier designs, chose animated figures instead of tables, asked for short Turkish notes |
| Report v1.1 (26-28 Dec) | Claude Code wrote the mixed hybrid method and results, revised the abstract, discussion and conclusion, and shortened other parts to stay within eight pages; checked and applied the corrections suggested for Sections I to III. Codex audited the report, revision log, presentation numbers and package on 28 December, and Antigravity reviewed the same material and the cards; Claude Code checked each finding, corrected the confirmed ones and wrote the script that downloads the public raw data (`get_data.py`) and the step that compares the results with the report (`compare_with_report.py`). | 148 tests pass; four of them compare the mixed hybrid table and main numbers with the result files | Decided which tables the report needs and how they look |

## 5. Integrity notes

- Experiment settings come from `configs/experiment_v03.yaml`; the v1.1 mixed hybrid runs did no tuning.
- On all three datasets, the CF and personal-frequency NDCG@10 and Recall@10 in the mixed hybrid runs show zero difference from v1.0.
- Sound match, the 3D view, further lists, added songs, uploaded histories and the Turkish option are demo features and were not evaluated.
- No raw data, private playlist or student number is included in this log.

## 6. Before submission

- [ ] Selçuk confirms section 3 and adds notes.
- [x] Avci answered the questions for section 4 (26 December).
- [ ] All three members read the final report.
- [x] Tercüman filled in section 2 (28 December).
- [ ] No `[[TO CONFIRM]]` mark remains.
- [ ] The AI Usage Statement in `report/v11_IEEE_REPORT.tex` matches this log (updated on 28 December; check the models of Selçuk).
