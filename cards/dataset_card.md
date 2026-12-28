# Dataset Card: I2RS 2627F Group A (v1.1)

Status: v1.1, 28 December 2026. Owner: Aslıgül (A2).
Scope: the three datasets used in the study, *Music4All-Onion*, *LFM-BeyMS* and *Yambda-50M*. Section 9 describes the data that only the demo uses.

Source labels follow the project rules. **Counts** were read from `docs/reports/verify_*.json` and `docs/reports/dataset_feature_inventory.json` (the outputs of the split verifier). **Licences and DOIs** were checked on the source pages (Zenodo, Hugging Face).

## 1. Overview

| Dataset | Origin and source | Licence (reported) | Time range | Used for |
|---|---|---|---|---|
| Music4All-Onion | Zenodo v2, DOI `10.5281/zenodo.15394646` | CC BY 4.0 | 2005-02-14 to 2020-03-20 | RQ1, RQ3, RQ4, ablation with universal taste, mixed hybrid; demo profiles |
| LFM-BeyMS | Zenodo, concept DOI `10.5281/zenodo.3784764`, version DOI `10.5281/zenodo.3784765` | CC BY 4.0 | 2005-02-14 to 2014-09-01 (UTC) | RQ1, RQ2, RQ3 (acoustic only), RQ4, ablation, mixed hybrid |
| Yambda-50M | Hugging Face, `yandex/yambda`, file `flat/50m/listens.parquet` | Apache-2.0 | Relative seconds (5 s resolution, about 300.9 days) | RQ1, RQ4, ablation with universal taste, mixed hybrid |

The ablation is in `docs/reports/v10_summaries/`. The three built-in listeners of the demo come from Music4All-Onion. The optional Turkish songs in the demo come from separate data, described in Section 9. Yambda uses listens only, so it has no content features.

## 2. Size and splits

Per-user temporal split, computed by the split pipeline (`splits_v2`). `Events` are listening events, `users` and `items` are distinct counts in each partition.

**Music4All-Onion**

| Partition | Events | Users | Items |
|---|---:|---:|---:|
| train | 182,235,112 | 116,322 | 55,870 |
| val | 20,181,258 | 113,530 | 55,815 |
| test | 50,473,961 | 116,322 | 55,858 |
| trainval | 202,427,348 | 116,322 | 56,387 |
| test_final | 50,537,415 | 116,322 | 56,375 |

**LFM-BeyMS**

| Partition | Events | Users | Items |
|---|---:|---:|---:|
| train | 11,027,732 | 4,148 | 368,576 |
| val | 1,129,711 | 4,144 | 220,534 |
| test | 2,706,398 | 4,146 | 281,227 |
| trainval | 12,316,779 | 4,148 | 393,374 |
| test_final | 2,786,237 | 4,147 | 298,004 |

**Yambda-50M**

| Partition | Events | Users | Items |
|---|---:|---:|---:|
| train | 32,707,993 | 9,230 | 294,637 |
| val | 3,567,614 | 9,182 | 206,258 |
| test | 8,754,016 | 9,211 | 239,681 |
| trainval | 36,385,671 | 9,232 | 311,822 |
| test_final | 8,847,758 | 9,211 | 252,088 |

Sparsity on trainval (unique user-item pairs) is reported as 99.36% (Music4All-Onion), 99.77% (LFM-BeyMS) and 99.63% (Yambda-50M) (report Table II).

## 3. Split protocol

1. **Per-user temporal split.** Each user's events are sorted by time. The last part of each history becomes `test`, and the last part of the rest becomes `validation` (report Section III-B).
2. **Filter on train only.** Iterative `k = 5` filtering keeps users and items with at least 5 listening events in `train`. Repeat listens are not merged.
3. **Cold-record cleanup.** Users and items missing from the filtered `train` catalogue are removed from `validation` and `test`.
4. **Final retraining.** Hyperparameters are chosen on `train` and `validation` only. Then `train` and `validation` are pooled, `k = 5` is applied again, and `test_final` is cleaned against that `trainval` catalogue.

Verifier results (`verify_*.json`): all three datasets pass (`passed: true`), with zero cold users and items in the warm-start checks and zero chronological inversions in every partition. Ties at split boundaries are reported (see §5).

## 4. Features

| Dataset | Feature group | Dimensions | Role in study | Coverage (trainval, usable) |
|---|---|---:|---|---:|
| Music4All-Onion | user_id, item_id, timestamp | 3 | Core interactions | 100.0% |
| Music4All-Onion | `id_musicnn` | 50 | Dense content (RQ3) | 99.998% |
| Music4All-Onion | `id_mfcc_stats` | 104 | Dense content (RQ3) | 100.0% |
| Music4All-Onion | `id_genres_tf-idf` | 685 | Sparse content (RQ3), knowledge base genres | 99.975% |
| Music4All-Onion | `id_tags_tf-idf` | 178,108 | Excluded from RQ3; optional knowledge-base tags only | 80.78% |
| LFM-BeyMS | user_id, item_id, timestamp | 3 | Core interactions | 100.0% |
| LFM-BeyMS | `events.csv` (track to artist) | 1 | Artist map, fit-only, for τ_u and H_u (RQ2) | 100.0% |
| LFM-BeyMS | `acoustic_features` | 11 | Dense content (RQ3), mood and tempo rules | 99.995% |
| LFM-BeyMS | `beyms.csv`, `ms.csv` | 1 | Descriptive user labels only; not used in training or ranking | n/a |
| Yambda-50M | user_id, item_id, timestamp | 3 | Core interactions (RQ1, RQ4, taste ablation) | 100.0% |

Source: `docs/reports/dataset_feature_inventory.json` (generated 2026-12-11). Yambda content embeddings are outside the RQ3 scope.

## 5. Limits

- **Not independent platforms.** Music4All-Onion and LFM-BeyMS are two sampling periods of the same Last.fm-derived source (report Section III-B). They are not two independent platform samples.
- **No user linkage.** User IDs are not joined across datasets.
- **No global chronology.** A per-user split does not give a global time ordering; one user's training period can overlap another user's test period (report Section III-B).
- **Warm-start loss on LFM-BeyMS.** Train-only cleaning removes a large share of rows: 15.3% of validation, 18.9% of test and 16.5% of test_final rows (report Section III-B).
- **Acoustic gaps on LFM-BeyMS.** The acoustic TSV has 3,595 rows with non-finite values, 400 items fail the missing-ratio cutoff, and matched items that are unusable number 13 on train (`verify_lfm_beyms.json`) and 18 on trainval (`dataset_feature_inventory.json`). Genre tags cover only about 15.43% of items, so content experiments rely on acoustic features.
- **Tag coverage on Music4All-Onion.** `id_tags_tf-idf` covers 80.78% of the trainval catalogue and is excluded from RQ3.
- **Timestamp anomaly.** One Music4All-Onion event has a timestamp before 1971 (`timestamp = 3636`). It is in `train` and therefore also in `trainval`; `val`, `test` and `test_final` have none (`verify_music4all_onion.json`, `pre_1971_count`). It does not affect any test partition.
- **Missing source IDs.** None of the three verifier reports has source row IDs. Event identity and the order of tied timestamps therefore cannot be verified. Boundary ties are 82 (Music4All-Onion, train to val) and 1,634 (Yambda, train to val).
- **Yambda scope.** Listens only, with relative timestamps. Completion and reaction data are not used in core experiments.
- **Demo profiles.** Profiles in the demo are built from Music4All-Onion for illustration. They are not evaluation results. Accuracy is reported on the Evidence page.

## 6. Privacy and redistribution

- Raw data, split parquet files, CSV and TSV files, and model files are not committed (`.gitignore`). The repository holds only JSON and Markdown summaries.
- A private playlist used for the live demo is kept local only (`demo/playlist_data.js`, gitignored). It is not part of these datasets and is not described here.
- Music4All-Onion and LFM-BeyMS are CC BY 4.0. Any redistribution of derived tables must keep attribution to the source DOIs above.

## 7. Reproduction

Verification runs on local copies of each dataset. The download script, the split scripts and the steps are in `data/` of the package; the commands are in `code/README.md`. The outputs are `docs/reports/verify_*.json` and `docs/reports/dataset_feature_inventory.json`.

## 8. References (dataset sources)

- Music4All-Onion: Zenodo, DOI 10.5281/zenodo.15394646, CC BY 4.0 (`reported`).
- LFM-BeyMS: Zenodo, concept DOI 10.5281/zenodo.3784764 and version DOI 10.5281/zenodo.3784765, CC BY 4.0 (`reported`).
- Yambda-50M: Hugging Face, `yandex/yambda`, Apache-2.0 (`reported`).

## 9. Data used only in the demo: Turkish songs

This data is used only by the experimental Turkish option of the demo. It was not evaluated and is not part of the report.

| Part | Source | Licence or terms (checked on the source pages, 28 December 2026) |
|---|---|---|
| Listening counts | Hugging Face, [`GabeKahen/music-listening-profiles-500k`](https://huggingface.co/datasets/GabeKahen/music-listening-profiles-500k) | MIT |
| Audio features | Kaggle, [`yamaerenay/spotify-dataset-19212020-600k-tracks`](https://www.kaggle.com/datasets/yamaerenay/spotify-dataset-19212020-600k-tracks), file `tracks.csv` | CDLA-Sharing 1.0 |
| Remaining audio features | [ReccoBeats](https://reccobeats.com) | Free to use under its own terms of service |

- **Size.** The model was fitted on 3,532 listeners, 6,649 tracks and 72,908 listener-track pairs. 1,316 of the tracks are labelled Turkish.
- **The Turkish label is an estimate.** It was made from the artist and the letters in the names.
- **No dates.** The source has play counts per listener but no listening dates, so a split by time was not possible.
- **No accuracy claim.** The model was fitted on all pairs, so its lists are examples only.
- **Redistribution.** `demo/turkish_data.js` in the package holds values derived from these sources; their terms apply to it.
