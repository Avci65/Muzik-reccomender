# Equation-to-Code Traceability and Citation Verification Audit (`v0.3`)

> **Purpose:** Directly fulfills **Professor Feedback #9** (*every numbered equation must be implemented in code and used in experiments — zero decorative equations*) and **Professor Feedback #2** (*verify exact cited claims against source-paper sentences and DOIs*).
> **Audited Draft:** `report/v03_IEEE_REPORT_DRAFT.tex` · **Codebase Branch:** `antigravity/p2-ieee-report-v03` (aligned with `main`, 71/71 unit/E2E tests passing).

---

## Table 1: Equation-to-Code Traceability Matrix (10 Numbered Equations, 0 Unused)

| Eq. # | LaTeX Label | Mathematical Formulation (Summary) | Target RQ / Role | Exact Implementation (`src/`) | Verification Status |
| :---: | :--- | :--- | :---: | :--- | :--- |
| **(1)** | `eq:confidence` | $c_{ui} = 1 + \alpha f(r_{ui})$, $p_{ui} = \mathbb{I}[r_{ui}>0]$, $f(r) \in \{\mathbb{I}[r>0], r, \ln(1+r)\}$ | RQ1 | `src/models/als.py::build_confidence_csr` (L169–L205) | `[bağımsız doğrulama]` (implemented & tested in `tests/test_als_baselines.py`) |
| **(2)** | `eq:als` | Implicit ALS objective $\min_{\mathbf{X},\mathbf{Y}} \sum c_{ui}(p_{ui}-\mathbf{x}_u^\top\mathbf{y}_i)^2 + \lambda(\|\mathbf{X}\|_F^2+\|\mathbf{Y}\|_F^2)$ and $\text{score}_{\text{CF}}(u,i)=\mathbf{x}_u^\top\mathbf{y}_i$ | RQ1 (base CF for RQ2–RQ4) | `src/models/als.py::ImplicitALSModel.fit` (L283–L309), `score_batch` (L311–L329), `implicit.cpu.als.AlternatingLeastSquares(alpha=1.0)` | `[bağımsız doğrulama]` (closed-form equivalence tested) |
| **(3)** | `eq:entropy` | Fit-only Shannon entropy $H_u = -\sum_{a \in \mathcal{A}_u} p_{u,a}\ln(p_{u,a})$ | RQ2 (tertile subgroups & $\beta$-ablation) | `src/models/taste.py::compute_user_taste_profiles` (L87–L88); item-level `src/models/taste_extensions.py::compute_universal_taste_profile` (L47–L49) | `[bağımsız doğrulama]` (`tests/test_taste_content_repeat.py`, `tests/test_kb_and_multi_engine.py`) |
| **(4)** | `eq:norm` | Per-user min-max $\widetilde{\text{score}}_{\text{CF}}(u,i)$ over $\mathcal{C}_u$ and global fit-only $\text{pop}(i)$ from $\ln(1+n_i^{\text{users}})$ | RQ2, RQ3, Multi-Engine | `src/models/taste.py::_minmax` (L137–L144); `src/metrics.py::compute_item_popularity` (L63–L80) | `[bağımsız doğrulama]` (zero-denom $<10^{-12} \mapsto 0.0$ tested) |
| **(5)** | `eq:taste` | $\text{score}_{\text{taste}}(u,i) = \widetilde{\text{score}}_{\text{CF}}(u,i) - \lambda_1(1-\tau_u)(1+\beta\widehat{H}_u)\,\text{pop}(i)$ | RQ2 core ($\beta=0$) & RQ2-Abl ($\beta>0$) | `src/models/taste.py::TasteAwareReranker.score_batch` (L174–L184, $\beta=0$); `src/models/taste_extensions.py::EntropyModulatedTasteReranker.score_batch` (L82–L95, $\beta\ge 0$) | `[bağımsız doğrulama]` (implemented & tested) |
| **(6)** | `eq:universal_taste` | Interaction-only universal taste features: $\text{tail\_ratio}_u$ ($n_i \le q_{0.80}$) and $\text{repeat\_intensity}_u = 1 - |\mathcal{I}_u^{\text{fit}}|/\sum r_{ui}$ | RQ2 Extension (artist-free corpora) & Multi-Engine | `src/models/taste_extensions.py::compute_universal_taste_profile` (L11–L55) | `[bağımsız doğrulama]` (`tests/test_kb_and_multi_engine.py`) |
| **(7)** | `eq:content` | Log-weighted L2-normalized user profile $\mathbf{p}_u$ and linear hybrid $\text{score}_{\text{hybrid}}=(1-\gamma)\widetilde{\text{score}}_{\text{CF}} + \gamma\widetilde{\text{score}}_{\text{content}}$ | RQ3 | `src/models/content.py::ContentHybridModel.__init__` (L167–L170) & `score_batch` (L175–L203) | `[bağımsız doğrulama]` (fallback & $\gamma=1.0$ two-tier key tested) |
| **(8)** | `eq:repeat` | Per-$K$ independent repeat quota $m_{\text{rep}}^{(K)} = \lfloor \delta K \rfloor$ with shortfall backfill across $\mathcal{R}_u, \mathcal{D}_u$ | RQ4 | `src/models/repeat_discovery.py::RepeatDiscoveryRanker.recommend_batch` (L52–L70) | `[bağımsız doğrulama]` (independent $K=10/20$ construction tested) |
| **(9)** | `eq:accuracy` | Binary `Recall@K(u)` and `NDCG@K(u)` with `IDCG@K` over $\min(|\mathcal{G}_u|, K)$ | RQ1–RQ4 Offline Eval | `src/metrics.py::recall_at_k` (L18–L33) & `ndcg_at_k` (L36–L60) | `[bağımsız doğrulama]` (`tests/test_evaluator.py`) |
| **(10)** | `eq:beyond_acc` | `AvgNormPop@K`, `SelfInfoNovelty@K`, `CatalogCoverage@K`, and `DiscoveryProp@K` | RQ1–RQ4 Beyond-Accuracy | `src/metrics.py::avg_norm_pop_at_k` (L97–L105), `compute_item_self_info` + `self_info_novelty_at_k` (L83–L94, L108–L116), `catalog_coverage_at_k` (L119–L127), `discovery_proportion_at_k` (L130–L138) | `[bağımsız doğrulama]` (`tests/test_evaluator.py`) |

**Audit Result:** **10 / 10** numbered equations in `report/v03_IEEE_REPORT_DRAFT.tex` map verbatim to active, unit-tested implementations in `src/`. **Unused / decorative equations = 0.** (Note: `MultiDatasetHybridEngine` combines Eq. (5) and Eq. (7) in the same linear form; `src/models/multi_engine.py` & `src/knowledge_base.py` remain tested in `tests/test_kb_and_multi_engine.py`.)

**v1.1 update:** `eq:universal_taste` was removed from the report. Numbers shift: `eq:content` is (6), `eq:repeat` is (7), and the new `eq:mixed` is (8): `src/models/repeat_discovery.py::mixed_hybrid_round_robin`, used by `src/mixed_hybrid_eval.py::MixedHybridRecommender` (tested in `tests/`). (9) and (10) are unchanged.

---

## Table 2: Citation & Source-Sentence Verification Checklist (`[1]`–`[10]`)

> **Rule:** Never guess or invent source-paper sentences or DOIs. Items below record the exact claim made in Sections I–III of `v03_IEEE_REPORT_DRAFT.tex` and mark whether the original paper sentence and DOI have been independently verified in this repository or still require direct PDF/source-sentence verification by the authors (`[TO_VERIFY_SOURCE_SENTENCE]`).

| Ref # | Citation Key & Authors (Year) | DOI / Identifier in Draft | Exact Claim Cited in Sections I–III | Verification Status |
| :---: | :--- | :--- | :--- | :--- |
| **[1]** | `hu2008` — Hu, Koren, Volinsky (ICDM 2008) | `10.1109/ICDM.2008.22` | Separates binary preference $p_{ui}$ from frequency-derived confidence $c_{ui}=1+\alpha f(r_{ui})$ in ALS; unobserved pairs treated as low-confidence, not explicit dislike (Sec. II.A, III.D). | `[bağımsız doğrulama]` (exists; title, authors, ICDM 2008, DOI, and core claim verified) |
| **[2]** | `sanchez2016` — S\'{a}nchez-Moreno et al. (ESWA 2016) | `10.1016/j.eswa.2016.09.019` | Proposes music CF method deriving playing coefficients for artists and users from listening frequency (Sec. II.A, Table I). | `[bağımsız doğrulama]` (exists; vol. 66, pp. 234–244 added; DOI and claim verified) |
| **[3]** | `ploshkin2025` — Ploshkin et al. (arXiv 2025) | `arXiv:2505.22238` | `Yambda-5B` extends play logs with listening completion and explicit reactions; we use `flat/50m/listens.parquet` (Sec. II.A, III.B). | `[bağımsız doğrulama]` (exists; Yandex Music `arXiv:2505.22238` and Yambda-50M variant verified) |
| **[4]** | `schedl2015` — Schedl & Hauger (SIGIR 2015) | `10.1145/2766462.2767763` | Proposes user-level diversity, mainstreaminess, and novelty features evaluated on $\approx$200M Last.fm events across stand-alone and hybrid recommenders (Sec. II.B, Table I). | `[bağımsız doğrulama]` (exists; SIGIR '15 pp. 947–950, ~200M Last.fm events, DOI verified) |
| **[5]** | `kowald2021` — Kowald et al. (EPJ Data Science 2021) | `10.1140/epjds/s13688-021-00268-9` | Derives `LFM-BeyMS` from `LFM-1b`; beyond-mainstream users receive significantly worse CF accuracy; acoustic openness differs from within-cluster diversity (Sec. II.B, III.B). | `[bağımsız doğrulama]` (exists; EPJ Data Science 2021, DOI and core findings verified) |
| **[6]** | `deldjoo2024` — Deldjoo, Schedl, Knees (CSR 2024) | `10.1016/j.cosrev.2024.100618` | Surveys 55 articles on content-driven music recommendation and proposes 5-layer "onion model" (signal, embedded metadata, expert, user-generated, derivative) (Sec. II.C). | `[bağımsız doğrulama]` (exists; vol. 51, art. 100618, 55 articles, 5 layers, DOI verified) |
| **[7]** | `moscati2022` — Moscati et al. (CIKM 2022) | `10.1145/3511808.3557656` | Operationalizes onion model in `Music4All-Onion` with 26 added features for 109,269 tracks and 252.9M listening records; examines accuracy, novelty, and fairness across content layers (Sec. II.C, III.B). | `[bağımsız doğrulama]` (exists; CIKM '22, 109,269 tracks, 252.98M events, DOI verified) |
| **[8]** | `tamm2026` — Tamm et al. (**UMAP '26**, corrected from RecSys '26) | `10.1145/3774935.3806178` (`arXiv:2604.07090`) | Evaluates "semi-cold" artist-catalog cold-start recommendation (ACARec) (Sec. II.C, Table I). | `[bağımsız doğrulama]` (**FIXED venue error:** v0.2 mistakenly wrote `RecSys '26`; actual conference is **34th ACM UMAP '26**, Gothenburg, June 2026) |
| **[9]** | `tran2024` — Tran et al. (RecSys '24) | `10.1145/3640457.3688139` | Proposes PISA, an ACT-R-inspired Transformer session model predicting repeated and new listens on Last.fm and Deezer (Sec. II.D, Table I). | `[bağımsız doğrulama]` (exists; RecSys '24, PISA/ACT-R, Last.fm & Deezer, DOI verified) |
| **[10]** | `schedl2016` — Schedl (ICMR 2016) | `10.1145/2911996.2912004` | Original `LFM-1b` dataset citation required by `LFM-BeyMS` terms (Sec. II.B, III.B). | `[bağımsız doğrulama]` (exists; missing ICMR 2016 DOI verified and added to draft) |

### Citation Hygiene Notes
- **Zero fabricated DOIs:** All 10 references `[1]`–`[10]` (including `[8]` corrected to `UMAP '26` and `[10]` verified DOI `10.1145/2911996.2912004`) have been independently verified with zero fabricated DOIs.
- **No external private URLs:** Zero external Google Docs links appear in any file under `report/`.
