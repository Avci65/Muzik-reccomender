# v10_REVISION_LOG.md — v0.3 → v1.0 revision log (Sections I–V)

> **Owner:** Aslıgül Tercüman (`asligultercuman`) · **Branch:** `asligul/v10-writing-review`
> **Rule (V10_TEAM_PLAN, Golden Rule):** every change in Sections I–V between v0.3 and v1.0 is logged as *Section / What changed / Why*.
> **Language note:** written in English because it documents changes to the English report. Easy to translate on request.
> **Source of truth:** `report/v03_IEEE_REPORT_DRAFT.tex` (v0.3), `docs/reports/t011_summaries/`. No new experimental numbers appear in this log.

## Status legend

| Status | Meaning |
| :-- | :-- |
| **PROPOSED** | New text is drafted in `report/v10_SECTION_V_VI_DRAFT.md`. It is **not yet in the `.tex`**; Abdullah applies it in `V10-A2`. |
| **PENDING-DATA** | Depends on Merve's `V10-M1/M2` outputs (`docs/reports/v10_summaries/`). Do not write numbers before they exist. |
| **PENDING-DECISION** | Needs a team choice (see Section 6 of the draft file). |
| **APPLIED** | Verified present in the final `.tex`/`.docx`. *None yet.* Update this column in `V10-S3`/`V10-S4`. |

Row IDs match the audit numbers in `v10_SECTION_V_VI_DRAFT.md` (Section 2) where applicable.

## A. Front matter (outside Sections I–V, logged for completeness)

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| F-1 | Title | "…A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation" → "…Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation" | "Taste-Aware Hybrid" over-weights two partially supported components (taste reranking is LFM-BeyMS only; content hybrid only matches CF). New title lists the four evaluated factors. | PROPOSED |
| F-2 | Abstract | Rewritten (204 words). Removed the claim "NDCG@10/Recall@10 std ≤ 0.0002" and the sentence on unevaluated modules; added ItemKNN result; added RQ4 numbers; added the "offline" limit. | NDCG@10 std is 0.0008 on LFM-BeyMS and 0.0003 on Yambda-50M, so the old std claim was wrong (audit #1). Unevaluated modules gave a promise with no results (#2). ItemKNN leads Recall@10 on all datasets and NDCG@10 on LFM-BeyMS (#3). | PROPOSED; IV.D/IV.E sentence PENDING-DATA |
| F-3 | Index Terms | Removed "knowledge base", "hybrid recommender", "taste diversity", "listening frequency"; added "beyond-accuracy evaluation", "content-based filtering", "popularity bias"; alphabetized. | The knowledge base was never evaluated and H_u is used only for subgroup stratification (#5). | PROPOSED |

## B. Section I — Introduction

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| I-1 | I (para 1) | Add `\cite{kowald2021}` to "hurting beyond-mainstream listeners", or frame it as prior-work motivation. Add a pointer to Section V-D for the "unplayed ≠ dislike" point. | The claim had no citation in the Introduction, and our results do not test it: Fig. 2 compares with Popularity only and no ALS subgroup result exists (#6, #7). | PROPOSED |
| I-2 | I (para 2) | "comparative architectural study" → "comparative empirical study". | No architectures are compared; we compare weighting schemes and reranking add-ons (#8). | PROPOSED |
| I-3 | I, RQ2 | Narrow to LFM-BeyMS: effect of taste-aware reranking on accuracy and popularity, and how accuracy differs across τ_u groups. | RQ2 was evaluated on one dataset, with τ_u subgroups and a Popularity-only subgroup baseline. As written, the RQ promised more than delivered (#9). | PENDING-DECISION |
| I-4 | I, RQ3 | "across datasets" → "across the two datasets with content features". | Yambda-50M has no content features (#10). | PROPOSED |
| I-5 | I, Contributions | Remove the "implemented, evaluation deferred to v1.0" clauses on universal taste/β>0, MusicKnowledgeBase, and MultiDatasetHybridEngine. Update seed counts. Add IV.D and IV.E as contributions only if delivered. | Golden Rule: the Introduction must not promise what Section IV does not show. A v1.0 report cannot defer to v1.0 (#11, #12). | PROPOSED; seed text PENDING-DATA |
| I-6 | I (roadmap paragraph) | Update the section outline: Section IV adds IV.D (ablation) and IV.E (significance); Section V-D is limitations; drop "v1.0 roadmap". | The outline must match the final structure (#13). | PROPOSED; PENDING-DATA for IV.D/IV.E |

## C. Section II — Related Work

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| II-1 | II.E and Table I | "Content/KB" column → "Content"; remove "(KB v1.0)", "univ./β>0 v1.0", "+KB impl., v1.0", and "eval. deferred to v1.0" from the table and the paragraph above it. | The table credited this study with a knowledge-base capability that has no results (#14). | PROPOSED |

## D. Section III — Data and Methodology

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| III-1 | III.B feature-inventory table | Replace "Deferred to v1.0" / "(RQ2 on M4A deferred)" for `id_information.tsv.bz2` with the final status from `V10-M1` (RQ2 run, or data-constraint note from the manifest). | The "deferred" wording is stale in a final report (#15). | PENDING-DATA |
| III-2 | III.D(ii) | Replace "In v0.3, only β=0 is evaluated… implemented with evaluation deferred to v1.0" with the final status: β>0 reported only if Abdullah's ablation produces it; otherwise say β=0 is the only evaluated setting. | Same reason as III-1 (#15). | PENDING-DATA |
| III-3 | III.D(v) | Remove the subsection, or shrink it to one sentence "implemented, not evaluated"; delete "no demo was built". | Neither module has results; the text spends page budget on unevaluated work (#15). | PENDING-DECISION |
| III-4 | Fig. 1 | Remove the MusicKnowledgeBase and MultiDatasetHybridEngine boxes, or draw them dashed and label them "not evaluated". | The figure implies these components are part of the evaluated pipeline (#15). | PENDING-DECISION (Abdullah) |
| III-5 | Table II caption | Check "(Reported v0.2)" against the current split-verification JSONs; correct if stale. | Cannot be verified from the files available to this review (#20). | PENDING-DECISION (Abdullah) |

## E. Section IV — Experimental Setup and Results

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| IV-1 | IV.A | Update "[7, 999] deferred to v1.0" and the Music4All seed statement. Update the "76/76 tests" count after `V10-A1`. | `V10-M1` may complete five seeds for Music4All-Onion; new modules add tests. | PENDING-DATA |
| IV-2 | New IV.D | Add leave-one-out component ablation (Full vs. −Taste, −Entropy, −Content, −Repeat, as supported per dataset). | Required by the v1.0 plan; also lets the tie-breaker interpretation of content (V, RQ3) be checked (#19). | PENDING-DATA (`V10-A1`, `V10-M2`) |
| IV-3 | New IV.E | Add per-user paired significance (Wilcoxon, paired bootstrap 95% CI, Holm–Bonferroni, effect sizes). | v0.3 reported seed-only standard deviations and ran no tests (#17). | PENDING-DATA (`V10-A1`, `V10-M2`) |
| IV-4 | Table III note | Remove "its RQ2 and seeds [7, 999] are deferred to v1.0". | Stale wording (#15). | PENDING-DATA |

## F. Section V — Discussion

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| V-1 | V title | "Discussion and v1.0 Roadmap" → "Discussion". | The roadmap items are either done (IV.D, IV.E), pending (Music4All seeds/RQ2), or move to Future Work in Section VI (#16). | PROPOSED |
| V-2 | V.A | Add the paragraph "Do the v0.3 interpretations still hold with the final results? If something changed, why?" | Required by `V10-S3`. | PENDING-DATA |
| V-3 | V.A, RQ1 and "Unexpected Results" | Qualify "outperforms" with the IV.E significance results once available. | v0.3 compared means only (#17). | PENDING-DATA |
| V-4 | V.A, RQ4 | Replace "smooth Pareto frontiers" with "monotonic accuracy–novelty trade-off". Note that on Music4All-Onion, Unconstrained (NDCG@10 0.2687; DiscProp@10 0.3328) dominates δ=0.7 (0.2675; 0.3061). | The Pareto-frontier claim is too strong for Music4All-Onion (#4). Numbers from `summary_table (1).md`. | PROPOSED |
| V-5 | V.D (was "Threats to Validity and v1.0 Roadmap") | Replaced with "Limitations and Threats to Validity": MNAR / unobserved-equals-negative assumption, LFM-BeyMS acoustic gaps, Music4All-Onion artist file and tag block, limits of offline evaluation, and the existing methodological threats. Removed "no significance tests were run in v0.3" and the four-item roadmap. | Required by `V10-S1`. v0.3 listed threats briefly but did not discuss missing-data assumptions or why offline gains do not imply user benefit (#16, #17). | PROPOSED; significance clause PENDING-DATA |
| V-6 | V.A, RQ1/RQ3 and "Unexpected Results" | Keep mechanism explanations hedged ("suggests", "appears"). Revisit after IV.D. | The explanations are interpretation, not measured effects (#19). | PROPOSED (no text change unless IV.D contradicts) |

## G. Section VI and other parts (logged for completeness)

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| VI-1 | VI. Conclusion | Replaced (253 words). Removed "3 seeds in v0.3" and the `% TEAM TO REVIEW` marker. Added evidence-based answers to RQ1–RQ4, an offline-only caveat, and Future Work tied to findings. | Required by `V10-S2`. Keeps the section under the 0.5-page limit (#18). | PROPOSED; ablation/significance sentence PENDING-DATA |
| O-1 | AI Usage Statement | Add the v1.0 drafting and review assistance (V.D, Abstract, Conclusion, audit) before submission. | The statement must cover v1.0 work; owned by Abdullah's `.tex`. | PENDING-DECISION (Abdullah) |

## H. What did not change

- `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`), model code, and the existing result tables. This branch touches only `report/v10_SECTION_V_VI_DRAFT.md` and `report/v10_REVISION_LOG.md`.
- The headline numbers quoted in the new Abstract, Conclusion, and V-D were checked against the `summary_table` files for all three datasets. A full cell-by-cell check of Tables III and IV is `V10-A3` (Codex cross-check).

## Hoca geri bildirimi 2026-12-20

| ID | Bölüm / Hedef | Ne değişti | Neden | Durum |
| :-- | :-- | :-- | :-- | :-- |
| PF-1 | Yazar bloğu (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | Ayrı `\IEEEauthorblockN`/`\IEEEauthorblockA` blokları (ve Word 3 sütunlu yazar tablosu) kaldırıldı; başlık altında yazar adları tek satırda virgülle ayrıldı (`Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman`), altında tek ortak kurum satırı (`Department of Computer Engineering, I2RS 2627F -- Group A`) kullanıldı. Repoda üniversite/şehir bilgisi bulunmadığı için yeni bilgi eklenmedi (`% PENDING-TEAM-CONFIRM`). | Hoca geri bildirimi: tek yazar bloğu, tek satır virgüllü adlar ve altında ortak "Department of Computer Engineering" kurum satırı. | APPLIED (üniversite/şehir `PENDING-TEAM-CONFIRM`) |
| PF-2 | Table I (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | Karşılaştırma tablosundaki `This Study` satır etiketi `Proposed` yapıldı. | Hoca geri bildirimi: Table I'de "This study" etiketinin "Proposed" olması. | APPLIED |
| PF-3 | Table IV (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | İlk üç sütun `Dataset`, `N_users`, `Model` sırasına alındı; aynı veri setine ait 6'şar satırda `Dataset` ve `N_users` hücreleri LaTeX'te `\multirow{6}{*}` (`\usepackage{multirow}` preambulda mevcut) ve Word üreticisinde dikey hücre birleştirme (`w:vMerge`) ile birleştirildi. Sayısal değerler değiştirilmedi. | Hoca geri bildirimi: Table IV sütun sırası ve veri seti / kullanıcı sayısı hücre birleştirmesi. | APPLIED |
| PF-4 | Author Contributions (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | CRediT taksonomisiyle yeniden yazıldı; roller yalnızca `docs/V10_TEAM_PLAN.md`, `TASKS.md`, `HANDOFF.md` ve `git log` kanıtından çıkarıldı (CRediT dışı `Integration` kaldırıldı). Her rolün yanına kanıt dosyası iç not olarak (`%` / `#`) eklendi; doğrudan repo commit'i bulunmayan atamalar (`Conceptualization` tüm yazarlar, `Writing – review & editing` Merve Selçuk) `% PENDING-TEAM-CONFIRM` ile işaretlendi. | Hoca geri bildirimi: standart CRediT taksonomisi ve kanıta dayalı rol ataması. | APPLIED (bazı roller `PENDING-TEAM-CONFIRM`) |

### Ek Notlar (Hoca geri bildirimi 2026-12-20)

- **(a) Sayfa 5 başındaki denklem kayması:** Ayrı bir görsel inceleme ajanı PDF üzerinden kontrol edecektir.
- **(b) Spotify verisi:** Hoca verisi gelmezse public oynatma listesi verisi kullanılabilir; bu kapsam dışı demo için ayrıca değerlendirilecektir.
