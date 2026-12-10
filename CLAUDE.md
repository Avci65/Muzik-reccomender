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

## 4. Güncel Durum ve Değişim Özeti (`main` — 73/73 Test Geçti)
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
- **Phase P1 Deney Koşucusu (`T-011`) — Kod Tamamlandı, Gerçek Veri Koşuları Bekliyor (`in-progress`):**
  - `src/data_loader.py` & `src/run_experiment.py`: Arrow sözlük sızıntı korumalı split yükleyici, sıradan bağımsız artist eşleme, `forbid_test_tuning`, 12-denemelik `train→val` tuning, 5-seed `trainval→test_final` ve 21-alanlı `runs/<run_id>/` manifest + `N_users` özet tablo üreticisi `main`'e birleştirildi (`6/6` E2E test geçti). Geriye yalnızca Merve'nin yerel `splits_v2` verileriyle gerçek koşular kaldı.
- **Phase P2 IEEE Raporu (`T-012`) — Taslak, Atıf ve LaTeX Düzeltmeleri Tamamlandı (`in-progress`):**
  - `report/v03_IEEE_REPORT_DRAFT.tex`, `report/v03_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md`: 11/11 denklem→kod eşlendi, 10/10 atıf doğrulandı (`[8]` `UMAP '26`, `[10]` DOI `10.1145/2911996.2912004`), LaTeX derleme/sütun taşması düzeltmeleri birleştirildi; `[PENDING_MERVE_INVENTORY]`, `[PENDING_MERVE_VERIFY]` ve `[PENDING_RUN]` alanları gerçek veri/koşu çıktılarını bekliyor.
- **Testler:** `tests/` altında **73** birim ve sentetik E2E testi (`test_verify_splits.py`, `test_evaluator.py`, `test_als_baselines.py`, `test_taste_content_repeat.py`, `test_kb_and_multi_engine.py`, `test_run_experiment.py`, `test_feature_inventory.py`).
- **Sıradaki Adım:** Merve'nin `docs/reports/` altına bırakacağı `verify_*.json` ve `dataset_feature_inventory.json` çıktıları + gerçek 5-seed `src.run_experiment` koşularıyla `report/v03_IEEE_REPORT_DRAFT.tex` tablolarını doldurmak.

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
