# Görev Listesi (TASKS.md)

Durum değerleri: `todo` | `in-progress` | `done` | `blocked`

## Kurulum ve Smoke Test (Tamamlandı)
| ID | Görev | Sorumlu | Durum | Branch / Notlar |
| :--- | :--- | :--- | :--- | :--- |
| `T-001` | Repo kurulumu ve ortak haberleşme protokolünün oluşturulması | `antigravity` | `done` | `main` (`c6c9d84`) |
| `T-002` | Smoke test: protokolü okuyup `gpt/smoke-test` branch'inde yanıt bırakmak ve push etmek | `gpt` | `done` | `gpt/smoke-test` (`29a1124`) |
| `T-003` | `I2RS_Project_Continuation.md` ve `I2RS_v0.2.pdf` analizi; `AGENTS.md`, `SPEC.md`, `TASKS.md` ve P0-P2 planının çıkarılması | `antigravity` | `done` | `main` |

## v0.3 Geliştirme ve Doğrulama Planı (Hedef: 15 Aralık 2026)
| ID | Öncelik | Görev | Sorumlu | Durum | Branch / Bağımlılık |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `T-004` | `P0` | `mersell/RecommenderSystem` (`MERVE` branch) **READ-ONLY** denetimi: commit/dosya envanteri, `v2` split kodları ve `results_v2_*.json` ile `I2RS_v0.2.pdf` tutarsızlıklarının kontrolü (`docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`) | `gpt` | `done` | `gpt/p0-audit-gap-analysis` (`i2rs-cross-checker`: `PASS_WITH_NOTES`) |
| `T-005` | `P0` | v0.3 deney protokolü ve kilitlenmemiş parametre taslağı (`docs/EXPERIMENT_PROTOCOL_v03.md`, `configs/experiment_v03.yaml`): normalizasyon, fallback, aday kümeleri, metrikler, eşit tuning bütçesi, hesaplama fizibilite planı | `antigravity` | `done` | `antigravity/p0-experiment-protocol` (`codex_cross_checker`: `PASS`) |
| `T-006` | `P0` | Çapraz P0 incelemesi ve açık kararların ekip/kullanıcı tarafından kilitlenmesi (LFM RQ4 kapsamı, `τ_u`/`H_u`, RQ3/RQ4 formül ayrıntıları, hiperparametre ızgarası, 5 seed & >=2 beyond-accuracy) | `kullanıcı + ortak` | `done` | `main` (`FROZEN_T006_20261209`) |
| `T-007` | `P0` | Salt-okunur split & veri denetleyicisi (`src/verify_splits.py` + `tests/test_verify_splits.py`): ayrık olay ID'leri, kronoloji/tie, `train-only k=5`, `warm` uygunluk, benzersiz çift sayısı, `trainval` yeniden filtreleme | `gpt` | `done` | `gpt/p0-split-verifier` (`619cbc4`, `17/17`, `i2rs-cross-checker`: `PASS_WITH_NOTES`) |
| `T-008` | `P0` | Yığınlı tam katalog değerlendirme motoru (`src/metrics.py`, `src/evaluator.py` + `tests/test_evaluator.py`): `Recall@10/20`, `NDCG@10/20`, RQ2 popülerlik uyumu, RQ4 keşif oranı, geçmiş maskeleme | `antigravity` | `done` | `antigravity/p0-eval-engine` (`8746553`, `12/12`, `codex_cross_checker`: `PASS`) |
| `T-009` | `P1` | Seyrek CSR Implicit ALS (`binary`/`raw`/`log`) ve baseline'lar (`Random`, `Popularity`, `ItemKNN`, `Personal Frequency`) + sentetik testler ve bellek/süre logu | `antigravity` | `done` | `antigravity/p1-als-baselines` (`61000a2`) `main`'e birleştirildi; 13/13 sentetik test geçti; `codex_cross_checker`: PASS |
| `T-010` | `P1` | RQ2 Taste-Aware (`τ_u`, `H_u`), RQ3 Content-Enhanced CF (eksik özellik fallback'li) ve RQ4 Repeat-vs-Discovery (`δ`) modülleri + birim testler | `gpt` | `done` | `gpt/p1-taste-content-repeat` (`d085ea2`) `main`'e birleştirildi; 12/12 birim test geçti; `i2rs-cross-checker`: PASS |
| `T-011` | `P1` | Kilitli protokole göre `src/data_loader.py` + `src/run_experiment.py` (`train`/`val` 12-deneme tuning, `trainval` yeniden eğitimi, 5-seed `test_final` ve 21-alanlı `runs/<run_id>/` manifest üreticisi) + Merve'nin yerel split'leriyle gerçek koşular | `antigravity + ortak` | `in-progress` | Runner & sentetik E2E `antigravity/p1-experiment-runner` (`fc95755`, `6/6` test, `codex_cross_checker`: `PASS_WITH_NOTES`) `main`'e birleştirildi; gerçek veri koşuları Merve'nin `docs/reports/` çıktılarını bekliyor |
| `T-012` | `P2` | v0.3 IEEE raporu teknik desteği (`docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md`: Contributions, Related Work karşılaştırma tablosu, birleşik Feature Table, RQ-bağlı flowchart, numaralı denklem→kod denetimi, DOI doğrulaması, Word+Claude son düzeni; bilimsel yorumlar öğrencilere ait) | `kullanıcı + ortak` | `in-progress` | `report/v03_IEEE_REPORT_DRAFT.tex`, `report/v03_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md` (`27aad5e` → `0276902` 10/10 atıf/DOI doğrulandı & `[8]` `UMAP '26` düzeltildi → `4bc5c0f` `i2rs-ieee-report` LaTeX/sütun düzeltmeleri `main`'e birleştirildi); `[PENDING_MERVE_*]` / `[PENDING_RUN]` / `[STUDENT_INTERPRETATION_PENDING]` gerçek veri ve koşuları bekliyor |
| `T-013` | `P1` | Hoca geri bildirim yükseltmeleri: evrensel/entropi-modülasyonlu Taste-Aware (`src/models/taste_extensions.py`), hafif `MusicKnowledgeBase` (`src/knowledge_base.py`) ve birleşik `MultiDatasetHybridEngine` (`src/models/multi_engine.py`) + birim testler | `gpt` | `done` | `gpt/p1-kb-taste-multi-engine` (`d87d889`) `main`'e birleştirildi; `11/11` test geçti; `i2rs-cross-checker`: `PASS_WITH_NOTES` (`65/65` koordinatör pytest) |
