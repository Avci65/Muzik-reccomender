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
| `T-011` | `P1` | Kilitli protokole göre `src/data_loader.py` + `src/run_experiment.py` (`train`/`val` 12-deneme tuning, `trainval` yeniden eğitimi, 5-seed `test_final` ve 21-alanlı `runs/<run_id>/` manifest üreticisi) + gerçek koşular | `merve + asligul + antigravity` | `done` | LFM-BeyMS ve Yambda-50M 5-seed (`merve`, `41fde4f`); Music4All-Onion 5-seed `[42, 123, 2026, 7, 999]` (`asligul`, `7a34194` → `claude/m4a-5seed`, eski 3-seed çıktılarının yerine; 112,358 değerlendirme kullanıcısı) |
| `T-012` | `P2` | v0.3 IEEE raporu teknik desteği (`docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md`: Contributions, Related Work karşılaştırma tablosu, birleşik Feature Table, RQ-bağlı flowchart, numaralı denklem→kod denetimi, DOI doğrulaması, Word+Claude son düzeni; bilimsel yorumlar öğrencilere ait) | `kullanıcı + ortak` | `in-progress` | `report/v03_IEEE_REPORT_DRAFT.tex` hazır (`4bc5c0f`); `T-014` verileri (`TABLE III` & `SPEC.md` §6.3–§6.4) `docs/reports/` içinde hazır, `[PENDING_RUN]` ve `[STUDENT_INTERPRETATION_PENDING]` için `T-011` çıktıları bekleniyor |
| `T-013` | `P1` | Hoca geri bildirim yükseltmeleri: evrensel/entropi-modülasyonlu Taste-Aware (`src/models/taste_extensions.py`), hafif `MusicKnowledgeBase` (`src/knowledge_base.py`) ve birleşik `MultiDatasetHybridEngine` (`src/models/multi_engine.py`) + birim testler | `gpt` | `done` | `gpt/p1-kb-taste-multi-engine` (`d87d889`) `main`'e birleştirildi; `11/11` test geçti; `i2rs-cross-checker`: `PASS_WITH_NOTES` (`65/65` koordinatör pytest) |
| `T-014` | `P1` | Merve yerel veri doğrulama ve özellik envanteri üretimi (`docs/MERVE_DATA_GUIDE.md` komutlarıyla `docs/reports/verify_music4all_onion.json`, `verify_lfm_beyms.json`, `verify_yambda.json`, `dataset_feature_inventory.json` üretilip `merve/reports-v03` PR veya proje liderine iletimi; ham veri eklenmez) | `merve` | `done` | `origin/merve/reports-v03` (`7331fe2`) `codex_cross_checker: PASS_WITH_NOTES` ile `main`'e `--no-ff` birleştirildi (`8f20e26`, `75/75` test); 3/3 `passed: true`, §6.3 (`3,595`) ve §6.4 (`1` kayıt, yalnızca `train`/`trainval`) doğrulandı |

## v1.0 Geliştirme, İstatistiksel Doğrulama ve Final Rapor Entegrasyonu
| ID | Öncelik | Görev | Sorumlu | Durum | Branch / Bağımlılık |
| :--- | :---: | :--- | :--- | :---: | :--- |
| `V10-A1` | `P0` | Kullanıcı düzeyi eşleştirilmiş anlamlılık (`src/significance.py`), leave-one-out hibrit ablasyon (`src/ablation.py`), `src/evaluator.py` `return_per_user` ve `docs/MERVE_V10_RUN_GUIDE.md` | `antigravity` | `done` | `antigravity/v10-sig-ablation` (`2d09bb9`, `codex_cross_checker`: `PASS`, `85` test) |
| `V10-M1` | `P0` | Music4All-Onion 5-seed tamamlama (`[42, 123, 2026, 7, 999]`, `n_users=112,358`) ve yerel v1.0 koşu hazırlığı | `asligul + claude` | `done` | `claude/m4a-5seed` (`7a34194` → `main`, `86` test) |
| `V10-M2` | `P0` | Üç veri setinde (`lfm_beyms`, `yambda`, `music4all_onion`) 5-seed ablasyon ve eşleştirilmiş anlamlılık (`discovery` & `full_warm`) yerel koşularının üretilmesi (`docs/reports/v10_summaries/`) | `merve + asligul` | `done` | `antigravity/v10-integration` içine merge edildi (3/3 veri seti, `config_sha256[:8]=16ededef`, `universal_mean_pop_pct_u`) |
| `V10-S1` | `P1` | Bölüm V.D (Limitations & Threats to Validity) ve v0.3→v1.0 Giriş–Sonuç tutarlılık denetimi (`report/v10_SECTION_V_VI_DRAFT.md`, `report/v10_REVISION_LOG.md`) | `asligul + claude` | `done` | `antigravity/v10-integration` içinde düzeltildi (`3,595/3,471,884`, Audit #1/#20, repo yolları) |
| `V10-S2` | `P1` | v1.0 Final Başlık (`F-1`: `PENDING-DECISION`), Abstract, Index Terms ve Bölüm VI (Conclusion + Future Work) | `asligul + claude` | `done` | `report/v10_SECTION_V_VI_DRAFT.md` → `report/v10_IEEE_REPORT.tex` |
| `V10-A2` | `P0` | v1.0 tablo üreticisi (`scripts/build_v10_tables.py` + `tests/test_build_v10_tables.py`), `report/tables/v10_{ablation,significance}.{tex,md}`, `report/v10_IEEE_REPORT.tex`, `report/build_ieee_docx.py` senkronu, `report/AI_LOG_v10.md` ve `scripts/make_v10_zip.py` | `antigravity` (Carbon / Hydrogen / Neon) | `done` | `antigravity/v10-integration` (yerel commit; `90 passed, 3 warnings`; `codex_cross_checker` ve PDF sayfa kontrolü bekliyor) |

## v1.1 Final ve Sunum (Hedef: 29 Aralık 2026)
Ayrıntılı görevler ve agent kuralları: [docs/V11_GOREVLER.md](docs/V11_GOREVLER.md)

| ID | Görev | Sorumlu | Durum | Branch |
| :--- | :--- | :--- | :---: | :--- |
| `V11-M` | Kanıt ekranı, metrik kartı, revizyon logu, Bölüm IV-V, temiz ortam denemesi, sonuç slaytları | `merve` | `in-progress` | `merve/v11-results` |
| `V11-A` | Profil ekranı, veri kartı, README'ler, AI log, Bölüm I-III, problem/veri slaytları | `asligul` | `in-progress` | `asligul/v11` |
| `V11-V` | Öneri motoru ve ekranı, `run_all`; v1.1 raporu yazıldı (ekip okuması bekliyor); karar kaydı ve zip betiği hazır; AI log alanları, birleştirme ve son zip kaldı | `avci` | `in-progress` | `claude/v11-demo` |
| `V11-S` | Final sunumu (`sunum_final/`) hazır; yeni tasarım (`sunum_final_v3/`) 16 sahneyle hazır, süreli prova bekliyor; sekiz örnek `sunum_ornekleri/` içinde | `avci` | `in-progress` | `claude/v11-sunum` |
