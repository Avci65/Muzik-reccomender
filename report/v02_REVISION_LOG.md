# Revision Log: v0.1 to v0.2

> **Written afterwards.** v0.2 (8 December 2026) was submitted without a revision log. This one was written on 28 December 2026 by comparing the submitted v0.1 and v0.2 reports and the v0.2 AI log. It lists changes that can be seen in those files. The project repository has no written record of the feedback on v0.1, so none is quoted here.

| # | Section | What changed from v0.1 to v0.2 |
|---|---|---|
| 1 | I. Introduction | The claim that earlier work validates each aspect "on a single dataset each" became "cross-dataset validation of each aspect in combination remains limited". The two Last.fm-derived datasets are described as "spanning different but overlapping periods" instead of "collected at different times". |
| 2 | II-B. Taste | The sentence on Kowald et al. now speaks of the size of the performance disparity for beyond-mainstream listeners, not of the benefit of taste features for them. |
| 3 | II-C. Cold-start study | The difference from our work was reworded: we rank items with enough interaction history, not new items. An editing error left a broken sentence here; it was corrected in v0.3. |
| 4 | II-E. Positioning | Content experiments on LFM-BeyMS no longer "depend on the availability" of features: the report names the `acoustic_features` file. |
| 5 | III-A. Problem formulation (new) | Defines users, items and play counts, the candidate items for each research question, full ranking of the catalogue, and Recall and NDCG at 10 and 20. |
| 6 | III-B. Dataset (new) | Sources, licences, sizes, time ranges and feature coverage of the three datasets. States that Music4All-Onion and LFM-BeyMS come from the same platform. |
| 7 | III-C. Exploratory analysis (new) | Skewed play counts, activity by year and the long tail of item popularity (Fig. 1). |
| 8 | III-D. Preprocessing and split (new) | Four-step split by time for each user, with `k = 5` filtering on training data only, and the resulting sizes (Table I). The first split filtered before splitting, which leaked information; it was replaced before submission (v0.2 AI log). |
| 9 | III-E. System and model (new) | ALS confidence and loss, taste-aware score, content score, repeat-versus-discovery and the mixed hybrid, with a pipeline figure (Fig. 2). |
| 10 | III-F. Baselines (new) | Popularity, random, ItemKNN, binary ALS and personal frequency. BPR stays an optional extension. |
| 11 | References | Added [10], the LFM-1b dataset paper. |
| 12 | AI usage statement | Describes the use of Claude Code for data analysis, splits, figures and text review, and says that no model had been trained yet. |

The abstract was still a placeholder in v0.2. The report grew from 3 to 7 pages.
