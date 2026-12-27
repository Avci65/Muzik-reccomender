# Decision log: I2RS 2627F Group A (v1.1)

Status: 26 December 2026. Main design decisions, with the reason and the place where each is recorded.
Dates are those of the record. Frozen settings are in `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`).

## Data and protocol

| # | Date | Decision | Reason | Alternative not taken | Record |
|---|---|---|---|---|---|
| D1 | 8 Dec | Split each user's history by time: about 72% training, 8% validation, 20% test | A recommender predicts later listening from earlier listening | Random split; one global date for all users | Report III-B; dataset card, section 3 |
| D2 | 8 Dec | Apply the k = 5 filter to the training part only | Filtering before the split lets test events decide which users and tracks remain | Filtering all events first (an earlier version did this and was dropped) | `docs/EXPERIMENT_PROTOCOL_v03.md`, 1.2 |
| D3 | 8 Dec | Keep repeated plays | Listening frequency (RQ1) and repeats (RQ4) are the subject of the study | One row per user and track | Dataset card, section 3 |
| D4 | 9 Dec | Freeze the protocol before the experiments | Settings cannot be adapted to test results | Changing settings during the runs | `configs/experiment_v03.yaml` |
| D5 | 9 Dec | Choose settings by NDCG@10 on validation data, with at most 12 trials per model | Same budget for every model; test data is not used for tuning | Larger searches for some models | Protocol, section 1.2; run manifests |
| D6 | 9 Dec | Rank the full catalogue | Sampled candidates can change the order of the models | Ranking against sampled negatives | Metric card |
| D7 | 9 Dec | RQ1 to RQ3 score new tracks only; RQ4 and the mixed hybrid score all tracks | Repeats can only be judged when known tracks may be recommended. The two settings are never compared with each other. | One setting for everything | Protocol, section 2.2 |
| D8 | 9 Dec | Include LFM-BeyMS in RQ4 | Its repeated plays are kept, and it is small enough to run | Leaving it out, as an earlier note said | `SPEC.md`, 6.1 |
| D9 | 20 Dec | Report five seeds on all three datasets; Music4All-Onion was rerun and its three-seed results were removed | Same evidence for every dataset | Mixing three and five seeds | `HANDOFF.md`, 20 December |

## Models

| # | Date | Decision | Reason | Alternative not taken | Record |
|---|---|---|---|---|---|
| D10 | 8 Dec | Implicit ALS as the shared CF model | Handles play counts through confidence weights and scales to 202 million events | BPR-MF (cost) | `SPEC.md`, section 5 |
| D11 | v1.0 | Ablation and mixed hybrid use a taste profile built from track popularity | It needs no artist data, so it works on all three datasets | Artist-based profile, available only on LFM-BeyMS | Report III-C |
| D12 | v1.0 | Paired user-level Wilcoxon tests, Holm correction, bootstrap intervals and effect sizes | With many users, tiny differences can be significant; the effect size shows whether they matter | Comparing means only | `src/significance.py`; Report IV-E |

## Mixed hybrid (v1.1)

| # | Date | Decision | Reason | Alternative not taken | Record |
|---|---|---|---|---|---|
| D13 | 22 Dec | CF, taste, content and repeat rankings take turns; a track already in the list is skipped | Every place names the method that filled it, and no weights must be trained | A weighted sum of scores | Report III-C, Eq. 8 |
| D14 | 22 Dec | Evaluate the mix offline with five seeds, not only in the demo | The demo and the report then show the same method | Demo only (earlier plan) | `SPEC.md`, section 5 |
| D15 | 22 Dec | No tuning of the order | The order is a design choice; tuning it after seeing results would weaken the test | Searching for the best order | Report V-C |
| D16 | 22 Dec | Yambda-50M mixes three rankings | It has no content features | Filling the place with another method unmarked | Report III-C |
| D17 | 24 Dec | Present the mix as a balance of familiar and new tracks, not as a more accurate model | CF with the same number of repeats has a higher NDCG@10 on all three datasets | Reporting only the gain over CF | Report IV-F, Table V |

## Demo and presentation

| # | Date | Decision | Reason | Record |
|---|---|---|---|---|
| D18 | 22 Dec | The demo runs offline from a double-click | Only uploaded files may be used in the presentation | `demo/README.md` |
| D19 | 22 Dec | Pick the three example listeners by a fixed rule before seeing any list | Avoids choosing listeners whose lists look good | Report IV-G, Table VI |
| D20 | 23-25 Dec | Mark Sound match, more lists, added songs, uploaded files and the Turkish option as not evaluated | They are outside the protocol | `demo/README.md` |
| D21 | 26 Dec | Tables stay in the report; the slides use figures | Tables are hard to read on a projector | `HANDOFF.md`, entry 53 |

## Known limits of these decisions

- A per-user split does not give one global time order.
- Two of the three datasets come from Last.fm, so they are not fully independent.
- Music4All-Onion ran on another computer with Python 3.14; the other two ran with Python 3.10. Versions are in each run manifest.
- Offline tests do not measure satisfaction.
