# Suggestions for Sections I, II and III (data) and the references (A5)

Prepared by Tercüman with AI assistance, 25 December 2026. Line numbers refer to `report/v11_IEEE_REPORT.tex`. The `.tex` file was not edited. The report already fills 8 pages, so the replacements are kept about the same length.

## 1. Required corrections

### 1.1 Line 51, Introduction: Yandex Music does have explicit feedback
Current: "Last.fm and Yandex Music rely almost exclusively on implicit logs, which prior work reports disproportionately hurts beyond-mainstream listeners and overlooks deliberate re-consumption."
Problem: Yambda includes likes and dislikes (dataset card and paper). The sentence also attributes the re-consumption point to Kowald et al., who did not study it.
Suggested: "We use only the implicit listening logs of Last.fm and Yandex Music. On such data, prior work reports lower recommendation accuracy for beyond-mainstream listeners~\cite{kowald2021}."

### 1.2 Line 51, Introduction: "single corpora"
Current: "Prior studies examine these factors separately on single corpora (Section~II)."
Problem: Tamm et al. use two corpora (Yambda-50M and Music4All-Onion).
Suggested: "Prior studies mostly examine these factors separately (Section~II)."

### 1.3 Line 97, Table (related work), Kowald row
Current: Content column "Acoustic".
Problem: Kowald et al. use acoustic features to cluster tracks and listeners. Their recommenders (UserItemAvg, UserKNN, UserKNNAvg, NMF) do not use them.
Suggested: Content "--". Difference column: "Top-$K$ ranking (they report rating-prediction MAE), fit-only tertiles, RQ2--RQ4 + ablation".

### 1.4 Line 98, Table (related work), Moscati row
Current: "LFM-BeyMS acoustic replication + warm-item CF ablation" reads as if it described their study.
Suggested: "Warm-item content CF, also on LFM-BeyMS acoustics, with ablation".

### 1.5 Reference order (lines 477-504)
IEEE numbers references in order of first citation. `kowald2021` is cited first (Introduction) but is listed as [5].
Suggested order: kowald2021, hu2008, sanchez2016, ploshkin2025, schedl2015, schedl2016, deldjoo2024, moscati2022, tamm2026, tran2024. Only the `\bibitem` blocks need to move.

## 2. Catalogue language limitation (instructor playlist)
Add to Section III-B, or to V-D if space allows only there:
"The catalogues come from listening logs that we did not balance by language. In the Music4All collection underlying Music4All-Onion, 84,103 of 109,269 tracks are labelled English~\cite{choi2021}. Music outside the catalogue cannot be recommended, so Turkish-language listeners are likely to be poorly served; we did not evaluate accuracy by language."

New reference (place it by first citation): K. Choi and Y. Wang, ``Listen, read, and identify: Multimodal singing language identification of music,'' arXiv preprint arXiv:2103.01893, 2021.


## 3. Figures in Section III that have no source in the repository
Project rule: every number comes from a JSON file in `docs/reports/`.

| Line | Figures | What was found | Needed |
|---|---|---|---|
| 123 | Yambda-50M: 9,238 users, 877,168 tracks | The published 50M table gives 10,000 users and 934,057 items; the event count 46,467,212 matches. The report figures may be for the listens file only. | Confirm, then write "in the listens file: ..." |
| 125 | Long-tail shares (32.5/74.4, 14.1/52.0, 16.2/51.2), 60,863, median 2, mean 5.06 | Found only in report and report-builder files | Script or JSON that produced them |
| 121 | 56,512 interacted tracks | Reported in `SPEC.md`, not in a JSON summary | Same |
| 127 | Warm-start pruning 15.3/18.9/16.5% | `SPEC.md` marks them as reported (`bildirilen`), not re-verified | Same |

Checked and matching `verify_*.json` or `dataset_feature_inventory.json`: Table I (users, items, partition rows), and the missing-value counts of the feature table (1, 0, 14, 10,839, 18).

## 4. Reference check

| Key | Checked against | Result |
|---|---|---|
| hu2008 | Crossref | Title, authors, venue, pages, year match |
| sanchez2016 | Crossref | Match. Crossref writes "Gil González" without a hyphen |
| ploshkin2025 | arXiv 2505.22238 | Title, first author, year match |
| schedl2015 | Crossref | Match |
| kowald2021 | Crossref, arXiv 2102.12188 | Match |
| schedl2016 | Crossref | Match |
| deldjoo2024 | Crossref | Match |
| moscati2022 | Crossref | Match. Five authors, so IEEE style would list all instead of "et al." |
| tamm2026 | arXiv 2604.07090 | Title, authors, venue, DOI match. **Pages 137-146 not verified** (Crossref could not be fetched); check the ACM page |
| tran2024 | Crossref | Match |

Dataset records: Zenodo 15394646 (CC BY 4.0; 109,269 tracks, 119,140 users, 252,984,396 events) and Zenodo 3784765 (CC BY 4.0; 4,148 users, 1,084,922 tracks, 16,687,363 events) match the report. The Moscati paper states the listening events come from LFM-2b, as line 125 says.

Not re-checked here: the detailed claims attributed to Schedl and Hauger, Sánchez-Moreno et al. and Deldjoo et al.; `report/EQUATION_AND_CITATION_AUDIT.md` records an earlier check.
