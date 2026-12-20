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
| **APPLIED** | Verified present in the final `.tex`/`.docx`. |

Row IDs match the audit numbers in `v10_SECTION_V_VI_DRAFT.md` (Section 2) where applicable.

## A. Front matter (outside Sections I–V, logged for completeness)

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| F-1 | Title | "…A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation" → "…Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation" | "Taste-Aware Hybrid" over-weights two partially supported components (taste reranking is LFM-BeyMS only; content hybrid only matches CF). New title lists the four evaluated factors. | ACCEPTED (team, 2026-12-20) |
| F-2 | Abstract | Rewritten with problem, approach, 3 datasets, 5-seed protocol, RQ1–RQ4 & IV.D/IV.E numbers from JSON, concluding takeaway, and "offline" limit. Removed inaccurate v0.3 std claim and unevaluated-module promise; added ItemKNN lead. | NDCG@10 std is 0.0008 on LFM-BeyMS and 0.0003 on Yambda-50M (audit #1); unevaluated modules gave a promise with no results (#2); ItemKNN leads Recall@10 everywhere and NDCG@10 on LFM-BeyMS (#3). | ACCEPTED (team, 2026-12-20) |
| F-3 | Index Terms | Removed "knowledge base", "hybrid recommender", "taste diversity", "listening frequency"; added "beyond-accuracy evaluation", "content-based filtering", "popularity bias"; alphabetized. | The knowledge base was never evaluated and H_u is used only for entropy modulation in IV-D (#5). | ACCEPTED (team, 2026-12-20) |

## B. Section I — Introduction

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| I-1 | I (para 1) | Added `\cite{kowald2021}` ("prior work reports") and pointer to Section V-D for "unplayed ≠ dislike". | Claim had no citation in Introduction and is not tested by our subgroup results (#6, #7). | APPLIED |
| I-2 | I (para 2) | "comparative architectural study" → "comparative empirical study". | We compare weighting schemes, reranking add-ons, content hybrids, and repeat quotas (#8). | APPLIED |
| I-3 | I, RQ2 | Scoped to LFM-BeyMS artist-based reranking across $\tau_u$ mainstreaminess tertiles plus cross-dataset universal taste & entropy modulation ($\beta=0.5$). Removed $H_u$ tertile promise. | Matches Section IV-C ($\tau_u$ tertiles) and IV-D ($\beta=0.5$ universal ablation) without promising unreported $H_u$ tertiles (#9). | APPLIED |
| I-4 | I, RQ3 | "across datasets" → "across the two content-bearing corpora (`LFM-BeyMS`, `Music4All-Onion`)". | Yambda-50M has no content features (#10). | APPLIED |
| I-5 | I, Contributions | Removed all unevaluated/deferred clauses (`MusicKnowledgeBase`, `MultiDatasetHybridEngine`, demo, $H_u$ tertiles). Updated to 5 seeds across all 3 corpora and added IV-D ablation & IV-E paired significance. | Golden Rule: Introduction & Contributions must only claim what Section IV proves (#11, #12). | APPLIED |
| I-6 | I (roadmap paragraph) | Updated outline to include IV-D (ablation), IV-E (significance), Section V findings/limitations, and Section VI conclusion; dropped "v1.0 roadmap". | Outline matches final v1.0 structure (#13). | APPLIED |

## C. Section II — Related Work

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| II-1 | II and Table I | "Content/KB" column → "Content"; removed all "(KB v1.0)", "eval. deferred to v1.0", and "$H_u$ tertiles" claims; updated to 5-seed protocol + IV-D/IV-E. | Table I no longer credits unevaluated modules (#14). | APPLIED |

## D. Section III — Data and Methodology

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| III-1 | III.B feature-inventory table | Replaced "Deferred to v1.0" for `id_information.tsv.bz2` with "Not linked; universal taste in IV-D" / "Artist RQ2 (not run)". | Removes stale deferred wording (#15). | APPLIED |
| III-2 | III.C(ii) | Replaced deferred $\beta>0$ wording with final status: artist $\tau_u$ ($\beta=0$) across $\tau_u$ tertiles in RQ2; universal taste + $\beta=0.5$ in IV-D. | Matches final evaluated scope (#15). | APPLIED |
| III-3 | III.C(iv) | Shrunk unevaluated `MusicKnowledgeBase` / `MultiDatasetHybridEngine` to one transparent sentence ("unit-tested in `src/` but excluded from Section IV's offline benchmark (reserved for future work)"). | Prevents spending page budget on unevaluated modules while staying transparent (#15). | APPLIED |
| III-4 | Fig. 1 | Kept `MusicKnowledgeBase` / `MultiDatasetHybridEngine` in a dashed box explicitly labeled "Code Ext. (Not Eval.)" / "(future work)" in caption. | Clearly separates evaluated pipeline from unevaluated software extensions (#15). | APPLIED |
| III-5 | Table II caption | Removed "(Reported v0.2)"; verified all counts against `docs/reports/verify_*.json`. | All 3 split verifications pass with 0 errors (#20). | APPLIED |

## E. Section IV — Experimental Setup and Results

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| IV-1 | IV.A | Updated all 3 corpora to 5 seeds `[42, 123, 2026, 7, 999]`; disclosed separate Python 3.14 CPU environment for Music4All-Onion (`n_users=112,358`); updated test count. | Reflects completed `V10-M1` 5-seed runs. | APPLIED |
| IV-2 | New IV.D | Added leave-one-out discovery component ablation (`UnifiedDiscoveryHybrid`, 5 seeds, universal taste + $\beta=0.5$, Table V). | Required by v1.0 plan; directly tests the tie-breaker interpretation (#19). | APPLIED |
| IV-3 | New IV.E | Added paired user-level Wilcoxon + 2,000-resample 95% bootstrap CI + Holm–Bonferroni + rank-biserial $r$ (Table VI) and explicit **"large enough to matter"** practical-magnitude paragraph distinguishing tiny hybrid shifts ($\Delta\in[-0.0149,-0.0025]$ Pop, $\Delta\le 0.0002$ NDCG) from genuinely large RQ4 / ItemKNN shifts. | Addresses v0.3 seed-only std limit (#17) and prevents conflating statistical significance at large $N$ with practical magnitude. | APPLIED |
| IV-4 | Table IV note | Removed stale Music4All 3-seed / deferred wording; noted ItemKNN vs ALS-Log 4-decimal tie (0.093259 vs 0.093252). | Stale wording removed (#15). | APPLIED |

## F. Section V — Discussion

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| V-1 | V title | "Discussion and v1.0 Roadmap" → "Discussion". | Roadmap items completed or moved to Future Work (#16). | APPLIED |
| V-2 | New V.B (`Preliminary (v0.3) vs. Final (v1.0) Reading`) | Added 4-sentence comparison (marked `% TEAM-REVIEW`) detailing what held (directional rankings, content near CF, RQ4 repeat dominance) and what changed (ItemKNN rising 0.0930→0.0933 to tie ALS-Log on M4A; ALS-Log vs ALS-Raw Holm-significant only on Yambda-50M; tiny hybrid ablation deltas & non-strict M4A Pareto curve prompting F-1 title revision). | **Change of direction forced by results** (`V10-S3` / course requirement). | APPLIED |
| V-3 | V.A, RQ1 and V.C | Qualified "outperforms" claims with Section IV-E Holm-corrected p-values and effect sizes. | Replaces v0.3 mean-only claims (#17). | APPLIED |
| V-4 | V.A, RQ4 | Replaced "smooth Pareto frontiers" with empirical accuracy–novelty trade-off and noted M4A `Unconstrained` (0.2690 / 0.3327) dominating $\delta=0.7$ (0.2678 / 0.3061). | Pareto claim was too strong for Music4All-Onion (#4). | APPLIED |
| V-5 | V.D (`Limitations and Threats to Validity`) | Reorganized (marked `% TEAM-REVIEW`) into three explicit parts: (1) revisiting missing data (MNAR) & modeling assumptions, (2) data & protocol threats (LFM 0.10% acoustic non-finite rows, unlinked M4A artist file, excluded tag block, shared Last.fm lineage, per-user cutoffs, 16.5% LFM pruning, separate Python 3.14 machine), and (3) where offline results stand. Removed v0.3 roadmap. | Required by `V10-S1` and v1.0 course rubric (#16, #17). | APPLIED |
| V-6 | V.A, RQ1/RQ3 | Preserved hedged mechanism explanations ("appears", "indicates") and backed tie-breaker interpretation with IV-D ablation deltas. | Keeps interpretation distinct from measured effects (#19). | APPLIED |

## G. Section VI and other parts (logged for completeness)

| ID | Section | What changed | Why | Status |
| :-- | :-- | :-- | :-- | :-- |
| VI-1 | VI. Conclusion | Rewritten (~0.27 page, $\le 0.5$ page): one evidence-backed sentence per RQ (RQ1–RQ4) with exact JSON numbers and significance qualifications, offline & LFM-only artist-subgroup caveats, and 4 finding-grounded Future Work directions. Removed `% TEAM TO REVIEW` and 3-seed wording. | Required by `V10-S2` and v1.0 course rubric (#18). | APPLIED |
| O-1 | AI Usage Statement & AI Log | Updated AI Usage Statement to cover v0.3–v1.0 and point to renamed `report/I2RS_2627F_GroupA_v10_AI_LOG.md`; recorded accepted F-1 title in AI log. | Matches `docs/V10_TEAM_PLAN.md` naming and v1.0 transparency requirements. | APPLIED |

## H. What did not change

- Frozen configuration and model code remain unchanged. Integration revised figures, Tables IV–VI and IEEE page layout.
- The headline numbers quoted in the new Abstract, Conclusion, and V-D were checked against the `summary_table` files for all three datasets. A full cell-by-cell check of Tables III and IV is `V10-A3` (Codex cross-check).

## Hoca geri bildirimi 2026-12-20

| ID | Bölüm / Hedef | Ne değişti | Neden | Durum |
| :-- | :-- | :-- | :-- | :-- |
| PF-1 | Yazar bloğu (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | Tek yazar bloğu altında tek satır virgüllü adlar (`Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman`) ve altında tek ortak kurum satırı (`Department of Computer Engineering, Eskişehir Osmangazi University, Eskişehir, Türkiye`; LaTeX: `Eski\c{s}ehir`, `T\"{u}rkiye`) kullanıldı. `I2RS 2627F -- Group A` ve `PENDING-TEAM-CONFIRM` kaldırıldı. | Hoca geri bildirimi ve ekip onayı (2026-12-20): tek ortak üniversite/bölüm kurum satırı. | APPLIED |
| PF-2 | Table I (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | Karşılaştırma tablosundaki `This Study` satır etiketi `Proposed` yapıldı. | Hoca geri bildirimi: Table I'de "This study" etiketinin "Proposed" olması. | APPLIED |
| PF-3 | Table IV (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | İlk üç sütun `Dataset`, `N_users`, `Model` sırasına alındı; aynı veri setine ait 6'şar satırda `Dataset` ve `N_users` hücreleri LaTeX'te `\multirow{6}{*}` (`\usepackage{multirow}` preambulda mevcut) ve Word üreticisinde dikey hücre birleştirme (`w:vMerge`) ile birleştirildi. Sayısal değerler değiştirilmedi. | Hoca geri bildirimi: Table IV sütun sırası ve veri seti / kullanıcı sayısı hücre birleştirmesi. | APPLIED |
| PF-4 | Author Contributions (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | CRediT taksonomisiyle kesinleştirildi: `Conceptualization` üç yazara da verildi, `Writing – review & editing` Merve Selçuk için onaylandı; tüm `% PENDING-TEAM-CONFIRM`, `% evidence:` ve `#` iç notları kaldırıldı. | Hoca geri bildirimi ve ekip onayı (2026-12-20): standart CRediT taksonomisi ve temiz çıktı. | APPLIED (team confirmed 2026-12-20) |

### Ek Notlar (Hoca geri bildirimi 2026-12-20)

- **(a) Sayfa 5 başındaki denklem kayması:** Ayrı bir görsel inceleme ajanı PDF üzerinden kontrol edecektir.
- **(b) Spotify verisi:** Hoca verisi gelmezse public oynatma listesi verisi kullanılabilir; bu kapsam dışı demo için ayrıca değerlendirilecektir.

## Düzen ve sayfa düzeltmesi 2026-12-20

| ID | Bölüm / Hedef | Ne değişti | Neden | Durum |
| :-- | :-- | :-- | :-- | :-- |
| LP-1 | Figürler (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | `fig_split_ratios.pdf` (tek sütun, Bölüm IV-A; (a) şematik, (b) `docs/reports/verify_*.json` gerçek olay oranları), `fig_rq1_results.pdf` (çift sütun, Bölüm IV-B) ve `fig_rq2_rq4.pdf` (çift sütun, Bölüm IV-C) eklendi. Eski Table V (`tab:rq234_results`) ve eski `fig_rq2_subgroups`/`fig_rq4_pareto` kaldırıldı; Table V'deki temel sayılar Bölüm IV-C metninde 3 cümlede özetlendi (tam tablolar: `docs/reports/t011_summaries/`). | 12 sayfadan ≤ 8 sayfaya inmek ve RQ1–RQ4 sonuçlarını görsel olarak yoğunlaştırmak. | APPLIED |
| LP-2 | Table IV (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | `Dataset \| N_users \| Model` sırası ve `\multirow{6}{*}` birleştirmesi korundu; sütunlar `NDCG@10`, `Recall@10`, `AvgNormPop@10`, `Cov@10` ile sınırlandı, `SelfInfo@10` çıkarıldı (tam tablo `docs/reports/t011_summaries/` referanslı), `\footnotesize` ve `\setlength{\tabcolsep}{3pt}` uygulandı. | Hoca geri bildirimini koruyarak tablo genişliğini ve okunabilirliğini iyileştirmek. | APPLIED |
| LP-3 | Ablasyon ve Anlamlılık Tabloları (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | Ek (appendix) kullanılmadı. Ablasyon tablosundan Table IV'te tekrarlanan 12 RQ1 satırı çıkarılarak 15 ablasyon satırına indirildi (`report/tables/v10_ablation.tex` ve `docs/reports/v10_summaries/` referanslı). 93 satırlık `v10_significance.tex` ve 45 satırlık `v10_significance_compact.tex` 8 sayfa sınırına sığmadığı için ana metinde 18 kritik satırlık (veri seti başına 6: `item_knn vs als_log`, `als_log vs als_raw`, `full_hybrid vs base_cf_only` NDCG/Pop, `δ=1.0 vs δ=0` NDCG/DiscProp) satır-içi kompakt tabloya indirildi; 45 ve 93 satırlık tam tablolara repo yolu ile referans verildi. | ≤ 8 sayfa hedefi, "Float too large" uyarısının giderilmesi ve ek sayfa kullanmama kuralı. | APPLIED |
| LP-4 | Kısaltma, Denklemler ve Bölüm VI (`report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py`) | v0.3 tekrarları temizlendi, Bölüm II (Related Work) sıkıştırıldı, Bölüm III-C EDA özeti III-B içine alındı, Bölüm V-B (`Preliminary vs. Final Reading`), V-C (`Unexpected Results and Beyond Accuracy`) ve V-D (`Limitations and Threats to Validity`) olarak düzenlendi ve Bölüm VI ≤ 0.5 sayfa (~0.27 sayfa) olacak şekilde yapılandırıldı. Figür genişlikleri (`0.84\textwidth`, `0.88\columnwidth`) ve tablo `arraystretch` (`0.84`–`0.86`) ayarlandı. İki geçişli `pdflatex` doğrulaması: **8 sayfa**, **0 Overfull `\hbox`**, **0 LaTeX uyarısı**. | ≤ 8 sayfa ve Bölüm VI ≤ 0.5 sayfa hedeflerini sağlamak, denklem taşmalarını sıfırlamak. | APPLIED |

- **Table IV okunabilirlik düzenlemesi** — LaTeX ve Word için dört ondalıklı ortalamalar, birleşik hücreler ve ince grup çizgileri uygulandı. T011 JSON verilerinden metrik başına en büyük standart sapmalar ve ham ortalama sıralamaları doğrulandı. Music4All NDCG@10 lideri yalnız ItemKNN. MiKTeX kurulum ve erişim engeli nedeniyle güncel PDF sayfa sayısı doğrulanamadı.

### Final space and consistency revision
- Condensed IV–V in LaTeX and the DOCX generator, retained 12 paired results in Table VI and preserved the full supplementary table. Rounded Table IV standard deviations upward and separated the RQ4 discovery contrasts using the warm JSON files. PDF measurements await coordinator verification.

- Table V/VI → Fig. 5/6 (hoca: şekil/grafik tercih ediyor)
