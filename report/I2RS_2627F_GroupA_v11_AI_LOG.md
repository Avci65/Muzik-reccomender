# AI Usage Log: I2RS 2627F Group A (v1.1)

Status: **draft**, 24 December 2026. Earlier milestones are recorded in `report/I2RS_2627F_GroupA_v10_AI_LOG.md`.

Fields marked `[[TO CONFIRM]]` must be filled in by the named member. The entries for Selçuk and Avcı were compiled from commit messages, `HANDOFF.md` and repository files; they have not yet confirmed them.

## 1. Tools and responsibility

| Member | Tool and model | Work in v1.1 |
|---|---|---|
| Abdullah Avcı | Claude Code (Claude Opus 5.6, from commit trailers); OpenAI Codex CLI for cross-checks `[[TO CONFIRM: model]]`; Antigravity for the first version of `run_all` `[[TO CONFIRM: model]]` | Task plan, mixed hybrid evaluation code, one-command runner, feedback changes, demo screens, branch merges |
| Merve Selçuk | Claude Code (Claude Sonnet 5.5, from commit trailers) | Evidence screen, metric card, LFM-BeyMS and Yambda-50M mixed hybrid runs, revision log, suggestions for Sections IV and V |
| Aslıgül Tercüman | Claude app (Claude Haiku 5.5, then Claude Sonnet 5.6) | Profile screen, dataset card, Music4All-Onion mixed hybrid run, README files, this log |

## 2. Aslıgül Tercüman

| Task | What the AI did | What the member did or checked | Output |
|---|---|---|---|
| A1 Profile screen (23 Dec) | Claude Haiku 5.5 wrote the first profile screen and shared style; tested the values for three listeners against `demo_data.js` in a simulated browser | `[[TO CONFIRM: opened and checked the screen]]` | `demo/index.html`, `demo/style.css`, commit `e2d19eb`. The screens were later redesigned with Claude Code (Avcı). |
| A2 Dataset card (23 Dec) | Claude Haiku 5.5 drafted the card and compared the partition counts with `verify_*.json` | `[[TO CONFIRM: checked licences and DOIs on the source pages]]` | `cards/dataset_card.md`, commit `e2d19eb`; later corrections with Claude Code (`8ccb0cf`) |
| Mixed hybrid run, Music4All-Onion (23-24 Dec) | Claude Sonnet 5.6 gave the command and run precautions; afterwards checked that the difference from v1.0 is zero in the committed JSON. The AI did not run the experiment. | Ran the five-seed evaluation on her own computer, committed and pushed the summaries, merged the demo branch | `docs/reports/v11_summaries/music4all_onion/`, commit `49b8bde` |
| A3 README files (24 Dec) | Claude Sonnet 5.6 drafted the reproduction section and the demo guide; ran the tables-only rebuild and a dry run | `[[TO CONFIRM: review]]` | `README.md`, `demo/README.md` |
| A4 AI log (24 Dec) | Claude Sonnet 5.6 compiled this draft | `[[TO CONFIRM: review]]` | this file |

## 3. Merve Selçuk

| Task | AI-assisted work recorded in the repository | What the member did or checked | Output |
|---|---|---|---|
| M1 Evidence screen | Screen and its data builder (Claude Sonnet 5.5) | `[[TO CONFIRM]]` | `demo/results.html`, `scripts/build_results_data.py`, commits `371591a`, `7163361` |
| M2 Metric card | Drafted with Claude Sonnet 5.5 | `[[TO CONFIRM]]` | `cards/metric_card.md` |
| Mixed hybrid runs | `[[TO CONFIRM: what the AI did]]` | `[[TO CONFIRM]]` | `docs/reports/v11_summaries/{lfm_beyms,yambda}/` |
| M3, M4 Revision log and report suggestions | Drafted with Claude Sonnet 5.5; numbers compared with JSON summaries | `[[TO CONFIRM]]` | `report/v11_REVISION_LOG.md`, `report/v11_section_IV_V_suggestions_merve.md` |

## 4. Abdullah Avcı

| Task | AI-assisted work recorded in the repository | Recorded checks | What the member did or checked |
|---|---|---|---|
| Task plan | v1.1 task files and sample demo data (Claude Code) | Documents and sample data only | `[[TO CONFIRM]]` |
| Mixed hybrid and runner | Evaluation code and `scripts/run_all.py` (Claude Code, Antigravity) | Synthetic tests; tables-only run reproduced the v1.0 tables | `[[TO CONFIRM]]` |
| Instructor feedback | Lettered figures, Top-10 profile table, mood-aware demo | Report at 8 pages; demo tried in a browser | `[[TO CONFIRM]]` |
| Demo redesign, track features, Sound match, 3D view | Claude Code, with a Codex check of an intermediate design | Recommendation lists unchanged across tested settings; `120 passed` (`HANDOFF.md`, entry 33) | `[[TO CONFIRM]]` |

## 5. Integrity notes

- Experiment settings come from `configs/experiment_v03.yaml`; the v1.1 mixed hybrid runs did no tuning.
- On all three datasets, the CF and personal-frequency NDCG@10 and Recall@10 in the mixed hybrid runs show zero difference from v1.0.
- Sound match and the 3D view are demo features and were not evaluated.
- No raw data, private playlist or student number is included in this log.

## 6. Before submission

- [ ] Selçuk confirms section 3 and adds her notes.
- [ ] Avcı confirms section 4 and adds his notes.
- [ ] Tercüman fills in her `[[TO CONFIRM]]` fields.
- [ ] No `[[TO CONFIRM]]` mark remains.
- [ ] The AI Usage Statement in `report/v11_IEEE_REPORT.tex` matches this log (it currently describes v1.0).
