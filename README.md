# Muzik-reccomender — I2RS Group A Ortak Çalışma Alanı

**Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation** projesi için ekip üyeleri ve AI kodlama ajanları (**Antigravity**, **Codex / GPT**, **Claude Code**, **Cursor**, **Gemini CLI**) arasında GitHub üzerinden eşgüdümlü geliştirme ve doğrulama alanı.

## Haberleşme ve Takip Dosyaları
- [AGENTS.md](AGENTS.md) — Bağlayıcı çalışma, akademik dürüstlük, branch ve 9 alanlı devir protokolü
- [CLAUDE.md](CLAUDE.md) — Claude Code için otomatik oturum başlangıcı rehberi
- [SPEC.md](SPEC.md) — v0.2 kaynak gerçeği, metodoloji, formüller, bilinen tutarsızlıklar ve kısıtlar
- [TASKS.md](TASKS.md) — P0–P2 görev tablosu ve paralel dosya/dal sahipliği
- [HANDOFF.md](HANDOFF.md) — Ajanlar arası tur sonu 9 alanlı devir kayıtları
- [docs/EXPERIMENT_PROTOCOL_v03.md](docs/EXPERIMENT_PROTOCOL_v03.md) — Kilitli v0.3 deney protokolü
- [docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md](docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md) — v0.2 → v0.3 boşluk analizi ve repo denetimi
- [docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md](docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md) — Hoca geri bildirimleri aksiyon planı ve mimari yükseltmeler
- [configs/experiment_v03.yaml](configs/experiment_v03.yaml) — Kilitli deney konfigürasyonu (`FROZEN_T006_20261209`)
- `docs/reports/` — Hafif doğrulama (`verify_*.json`) ve özellik envanteri (`dataset_feature_inventory.json`) çıktı klasörü

## Proje Değişim Özeti ve Güncel Durum (P0–P1)

| Faz | Görevler | Özet Değişiklik ve Eklenen Dosyalar | Doğrulama / Durum |
|---|---|---|---|
| **Kurulum** | `T-001` – `T-003` | Ortak çalışma kuralları, 9 alanlı devir şablonu, `.codex/agents/*.toml` ve alt ajan mimarisi | `done` |
| **P0 (Protokol & Denetim)** | `T-004` – `T-006` | `docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`, `docs/EXPERIMENT_PROTOCOL_v03.md`, `configs/experiment_v03.yaml` (5 seed, 12 deneme bütçesi) | `done` (`main`) |
| **P0 (Doğrulama & Metrikler)** | `T-007` – `T-008` | `src/verify_splits.py`, `src/metrics.py`, `src/evaluator.py` + `tests/test_verify_splits.py`, `tests/test_evaluator.py` | `done` (`29` test) |
| **P1 (Modeller & Baseline'lar)** | `T-009` – `T-010` | `src/models/als.py`, `src/models/baselines.py`, `src/models/taste.py`, `src/models/content.py`, `src/models/repeat_discovery.py` + testler | `done` (`main` toplam `54` test) |
| **P1–P2 (Sıradaki)** | `T-011` – `T-014` | `src/run_experiment.py` (5-seed koşucu, `runs/<run_id>/`), gerçek veri koşuları, ablasyon ve v0.3/v1.0 çıktıları | `todo` / sırada (`T-011`) |

## Klasör ve Dosya Haritası
- `configs/` — Kilitli v0.3 deney konfigürasyonu (`experiment_v03.yaml`)
- `docs/` — Repo/v0.2 denetim raporu ve v0.3 deney protokolü
- `src/` — Split doğrulama (`verify_splits.py`), metrikler (`metrics.py`), değerlendirici (`evaluator.py`)
- `src/models/` — Implicit ALS (`als.py`), baseline'lar (`baselines.py`), RQ2 (`taste.py`), RQ3 (`content.py`), RQ4 (`repeat_discovery.py`)
- `tests/` — Birim ve sentetik doğrulama testleri (`54` test)
- `.codex/agents/` — Codex CLI özel alt ajan tanımları

## Ekip Üyeleri ve AI Ajanları İçin Hızlı Başlangıç

### 1. Kurulum ve Test
```bash
git clone https://github.com/Avci65/Muzik-reccomender.git
cd Muzik-reccomender
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
pytest -q tests/
```

### 2. Ajanlara Göre Giriş Noktaları
- **Claude Code:** Depo kökündeki [CLAUDE.md](CLAUDE.md) dosyasını oturum başında otomatik okur.
- **Codex CLI:** Kök `AGENTS.md` ve `.codex/agents/*.toml` tanımlarını okur.
- **Cursor / Antigravity / Gemini CLI / Diğer Ajanlar:** Oturum başında sırasıyla `AGENTS.md`, `SPEC.md`, `TASKS.md`, `HANDOFF.md` dosyalarını okuyup `git log --oneline -n 15` ile son değişiklikleri incelemelidir.

### 3. Ajanınıza Verebileceğiniz Hazır Başlangıç Komutu
```text
Önce git pull origin main yap ve git log --oneline -n 15 ile son değişiklikleri kontrol et. Ardından sırasıyla CLAUDE.md, AGENTS.md, SPEC.md, TASKS.md ve HANDOFF.md dosyalarını oku. Mevcut durumu, biten görevleri ve sıradaki adımı özetle; benim onayım olmadan kilitli configs/experiment_v03.yaml dosyasına veya main dalına doğrudan değişiklik yapma.
```
