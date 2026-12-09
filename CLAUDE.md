# CLAUDE.md — Claude Code Oturum Rehberi

Bu dosya, Claude Code oturum başlangıcında otomatik okunur. **İlk iş olarak aşağıda belirtilen okuma sırasını takip et ve kurallara uy.**

## 1. Proje Kimliği
- **Proje:** I2RS 2627F Term Project (Group A) — *Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*
- **Hedef Sürüm:** **v0.3** (Teslim: 15 Aralık 2026)
- **Ana GitHub Deposu:** `https://github.com/Avci65/Muzik-reccomender`

## 2. Zorunlu Oturum Başlangıcı Okuma Sırası
Her yeni oturumda kod yazmaya veya öneri üretmeye geçmeden önce sırasıyla şu dosyaları oku:
1. [AGENTS.md](AGENTS.md) — Bağlayıcı akademik kurallar, branch/commit/devir protokolü
2. [SPEC.md](SPEC.md) — v0.2 kaynak gerçeği, matematiksel formüller, bilinen tutarsızlıklar
3. [TASKS.md](TASKS.md) — P0–P2 görev tablosu, sahiplik ve güncel durumlar
4. [HANDOFF.md](HANDOFF.md) — Son devir kayıtları, doğrulanan test sonuçları, açık notlar
5. [docs/EXPERIMENT_PROTOCOL_v03.md](docs/EXPERIMENT_PROTOCOL_v03.md) ve [configs/experiment_v03.yaml](configs/experiment_v03.yaml) — Kilitli deney protokolü (`FROZEN_T006_20261209`)
6. [docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md](docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md) — Hoca geri bildirimleri aksiyon planı (Contributions, Feature Table, Denklem-Kod denetimi, Knowledge Base, Multi-Engine Demo, evrensel Taste-Aware)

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

## 4. Güncel Durum ve Değişim Özeti (`main` @ `5f3d75e`)
- **Phase P0 (`T-004`–`T-008`) — Tamamlandı:**
  - Repo ve boşluk denetimi: `docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`
  - Kilitli v0.3 deney protokolü (5 seed, 12 deneme bütçesi, tam katalog metrikler): `docs/EXPERIMENT_PROTOCOL_v03.md`, `configs/experiment_v03.yaml`
  - Sızıntısız split doğrulayıcı: `src/verify_splits.py`
  - Tam katalog yığınlı metrik ve değerlendirme motoru (`Recall@K`, `NDCG@K`, `AvgNormPop@K`, `CatalogCoverage@K`, `SelfInfoNovelty@K`, `DiscoveryProp@K`): `src/metrics.py`, `src/evaluator.py`
- **Phase P1 Model Çekirdeği (`T-009`, `T-010`) — Tamamlandı:**
  - `src/models/als.py` & `src/models/baselines.py`: Seyrek CSR Implicit ALS (`binary`/`raw`/`log`; `implicit 0.7.3` ile Hu et al. 2008 tam güven matrisi `1 + alpha * f(r_ui)` eşdeğerliği NumPy closed-form testle doğrulandı) ve baseline modeller (`RandomBaseline`, `PopularityBaseline`, `SparseItemKNNBaseline`, `PersonalFrequencyBaseline`)
  - `src/models/taste.py`: RQ2 Taste-Aware ağırlıklandırma (`τ_u`, `H_u`)
  - `src/models/content.py`: RQ3 eksik özellik fallback'li Content-Enhanced CF
  - `src/models/repeat_discovery.py`: RQ4 Repeat-vs-Discovery (`δ`)
- **Testler:** `tests/` altında 54 birim ve sentetik test (`test_verify_splits.py`, `test_evaluator.py`, `test_als_baselines.py`, `test_taste_content_repeat.py`).
- **Sıradaki Görev (`T-011`):** `src/run_experiment.py` (5 seed `[42, 123, 2026, 7, 999]`, 12 denemelik eşit validasyon bütçesi, `runs/<run_id>/` manifest üreticisi) ve gerçek veri çalıştırmaları.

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
