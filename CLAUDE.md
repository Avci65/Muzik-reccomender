# CLAUDE.md — Claude Code Oturum Rehberi

Bu dosya, Claude Code oturum başlangıcında otomatik okunur. **İlk iş olarak aşağıda belirtilen okuma sırasını takip et ve kurallara uy.**

## 1. Proje Kimliği
- **Proje:** I2RS 2627F Term Project (Group A) — *Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*
- **Hedef Sürüm:** **v0.3** (Teslim: 15 Aralık 2026)
- **Ana GitHub Deposu:** `https://github.com/Avci65/Muzik-reccomender`

## 2. Zorunlu Oturum Başlangıcı Okuma Sırası
Her yeni oturumda kod yazmaya veya öneri üretmeye geçmeden önce sırasıyla şu dosyaları oku:
1. [AGENTS.md](AGENTS.md) — Bağlayıcı akademik kurallar, branch/commit/devir protokolü
2. [SPEC.md](SPEC.md) — v0.2 + P0 kilitli protokol (`FROZEN_T006_20261209`), matematiksel formüller ve güncel açık/kapalı kararlar
3. [TASKS.md](TASKS.md) — P0–P2 görev tablosu, sahiplik ve güncel durumlar
4. [HANDOFF.md](HANDOFF.md) — Son devir kayıtları, doğrulanan test sonuçları, açık notlar
5. [docs/EXPERIMENT_PROTOCOL_v03.md](docs/EXPERIMENT_PROTOCOL_v03.md) ve [configs/experiment_v03.yaml](configs/experiment_v03.yaml) — Kilitli deney protokolü (`FROZEN_T006_20261209`)
6. [docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md](docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md) — Hoca geri bildirimleri aksiyon planı (Contributions, Feature Table, Denklem-Kod denetimi, Knowledge Base, Multi-Engine Demo, evrensel Taste-Aware)
7. [docs/MERVE_DATA_GUIDE.md](docs/MERVE_DATA_GUIDE.md) — Merve (`T-014`) için yerel `verify_splits.py` + `feature_inventory.py` komutları ve 4 JSON gönderim akışı

> **Yerel Veri Çıktı Klasörü (`docs/reports/`):** Merve tarafından üretilecek hafif doğrulama ve özellik envanteri çıktıları (`verify_*.json`, `dataset_feature_inventory.json`) buraya eklenir; ham veri setleri asla eklenmez.

Son değişiklikleri hızlı görmek için:
```bash
git pull origin main
git log --oneline -n 15
```

## 3. Bağlayıcı Akademik ve Repo Kuralları
1. **Harici Ekip Kaynakları STRICTLY READ-ONLY:** `https://github.com/mersell/RecommenderSystem` (`MERVE` branch'i) ve Google Drive/Docs belgeleri salt-okunurdur. Asla commit, push, PR, yorum veya düzenleme yapma.
2. **Bilimsel Dürüstlük:** Hiçbir deney sonucu, veri istatistiği, tablo değeri veya literatür/DOI referansı uydurulmaz. İddiaları daima şu 4 etiketle ayır: `öneri`, `uygulanmış kod`, `bildirilen test`, `bağımsız doğrulama`.
3. **Bölme ve Config Disiplini:**
   - `test` / `test_final` bölmesi üzerinde hiperparametre ayarı (`tuning`) yapılmaz.
   - Dondurulmuş `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) dosyası açık kullanıcı onayı ve revizyon kaydı olmadan değiştirilmez.
4. **Veri ve Gizlilik:** Ham veri setleri, `.parquet`/`.csv`/`.tsv`, `.venv/`, `runs/`, `/data/`, `/models/`, kimlik bilgileri veya PDF dosyaları repoya eklenmez (`.gitignore` kurallarına uy).

## 4. Güncel Durum ve Değişim Özeti (`main` — 75/75 Test Geçti)
- **Phase P0 (`T-004`–`T-008`) — Tamamlandı:**
  - Repo ve boşluk denetimi: `docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`
  - Kilitli v0.3 deney protokolü (5 seed, 12 deneme bütçesi, tam katalog metrikler): `docs/EXPERIMENT_PROTOCOL_v03.md`, `configs/experiment_v03.yaml`
  - Sızıntısız split doğrulayıcı: `src/verify_splits.py`
  - Tam katalog yığınlı metrik ve değerlendirme motoru (`Recall@K`, `NDCG@K`, `AvgNormPop@K`, `CatalogCoverage@K`, `SelfInfoNovelty@K`, `DiscoveryProp@K`): `src/metrics.py`, `src/evaluator.py`
- **Phase P1 Model Çekirdeği (`T-009`, `T-010`) — Tamamlandı:**
  - `src/models/als.py` & `src/models/baselines.py`: Seyrek CSR Implicit ALS (`binary`/`raw`/`log`; `implicit 0.7.3` ile Hu et al. 2008 tam güven matrisi `1 + alpha * f(r_ui)` eşdeğerliği NumPy closed-form testle doğrulandı) ve baseline modeller (`RandomBaseline`, `PopularityBaseline`, `SparseItemKNNBaseline`, `PersonalFrequencyBaseline`)
  - `src/models/taste.py`, `src/models/content.py`, `src/models/repeat_discovery.py`: RQ2 Taste-Aware (`τ_u`, `H_u`), RQ3 eksik özellik fallback'li Content-Enhanced CF ve RQ4 Repeat-vs-Discovery (`δ`)
- **Phase P1 Hoca Yükseltmeleri (`T-013`) — Tamamlandı:**
  - `src/models/taste_extensions.py`: Sanatçı ID'si gerektirmeden 3 veri setinde çalışan evrensel taste profili (`tail_ratio_u`, `mean_pop_pct_u`, `repeat_intensity_u`, `item_entropy_u`) ve `EntropyModulatedTasteReranker`
  - `src/knowledge_base.py`: Yerel metadata tabanlı `MusicKnowledgeBase` (mood/tempo kuralları, kısıt filtreleme/gevşetme, olgusal açıklamalar)
  - `src/models/multi_engine.py`: Sahte çapraz kullanıcı ID birleştirmesi olmadan 3 veri setinin kalibrasyon kaynaklarını birleştiren `MultiDatasetHybridEngine`
- **Phase P1 Yerel Veri Doğrulama & Envanter (`T-014`) — Tamamlandı (`8f20e26`):**
  - `origin/merve/reports-v03` (`7331fe2`) → `docs/reports/` altında 4 JSON (`verify_{music4all_onion,lfm_beyms,yambda}.json` 3/3 `passed: true`, `0` hata; `dataset_feature_inventory.json` 10 satır `TABLE III` uyumlu) `codex_cross_checker: PASS_WITH_NOTES` ile `main`'e birleştirildi. `SPEC.md` §6.3 (`3,595` non-finite) ve §6.4 (`1` kayıt, yalnızca `train`/`trainval`) kapatıldı.
- **Phase P1 Deney Koşucusu (`T-011`) — Kod Tamamlandı, Merve Koşuları Sıradaki Adım (`in-progress`):**
  - `src/data_loader.py` & `src/run_experiment.py` `main`'de (`75/75` test). Merve için güncel durum özeti ve kopyalanabilir 5-seed koşu komutları `docs/MERVE_T011_RUN_GUIDE.md` dosyasında (`LFM-BeyMS → Yambda-50M → Music4All-Onion`).
- **Phase P2 IEEE Raporu (`T-012`) — Taslak, Atıf ve LaTeX Düzeltmeleri Tamamlandı (`in-progress`):**
  - `report/v03_IEEE_REPORT_DRAFT.tex`, `report/v03_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md`: `TABLE III` ve `SPEC.md` §6.3–§6.4 verileri `docs/reports/` içinde hazır; `[PENDING_RUN]` ve `[STUDENT_INTERPRETATION_PENDING]` alanları `T-011` koşu çıktılarını bekliyor.
- **Testler:** `tests/` altında **75** birim ve sentetik E2E testi (`75 passed, 3 warnings`).
- **Sıradaki Adım:** Merve'nin `docs/MERVE_T011_RUN_GUIDE.md` rehberiyle `T-011` 5-seed koşularını çalıştırıp hafif özetleri `docs/reports/t011_summaries/<dataset>/` (`merve/runs-v03`) altına göndermesi → ardından `T-012` IEEE rapor tablolarının doldurulması.

## 5. Ekip Arkadaşlarının Claude Code Çalışma Akışı
- Her zaman güncel `origin/main` üzerinden temiz bir feature branch aç: `claude/<gorev-adi>`. `main` üzerine doğrudan çalışma veya `force push` yapma.
- Commit mesajı öneki: `[claude] <kısa açıklama>`.
- Düzenlemeye başlamadan önce `TASKS.md` içinde ilgili görevi `in-progress` yap.
- Tur veya görev sonunda:
  1. Testleri çalıştır (`pytest -q tests/`).
  2. `TASKS.md` durumunu güncelle.
  3. `HANDOFF.md` sonuna **9 alanlı standart devir kaydı** ekle (`Agent`, `Task ID`, `Completed work`, `Files`, `Verified results`, `Decisions`, `Blockers`, `Dependencies`, `Next action`).
  4. Commit ve push yap.

## 6. Yerel Kurulum ve Doğrulama Komutları
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q tests/
git log --oneline -n 15
```
