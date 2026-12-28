# Muzik-reccomender — I2RS Group A Ortak Çalışma Alanı

**Beyond Listening Counts: Frequency, Taste, Content, and Repeat Listening in Multi-Dataset Music Recommendation** projesi için ekip üyeleri ve AI kodlama ajanları (**Antigravity**, **Codex / GPT**, **Claude Code**, **Cursor**, **Gemini CLI**) arasında GitHub üzerinden eşgüdümlü geliştirme ve doğrulama alanı.

## Reproducing the results (v1.1)

All commands are run from the repository root. Numbers in the report come from the JSON summaries under `docs/reports/`.

**No dataset is needed to check the report.** The results of every run are in this repository as JSON files.

### 1. Check the report (no download, no packages)

```powershell
python scripts/compare_with_report.py
```

It compares 165 numbers printed in the report (Tables II, IV and V, and the RQ2-RQ4 numbers of Section VI) with the stored results and takes a few seconds. The means of Table IV and Section VI are calculated from the result file of each seed.

### 2. Rebuild the tables and figures (no dataset, about one minute)

Use Python 3.13, the version the pinned packages were tested with.

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1          # macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python scripts/run_all.py
pytest -q tests/
```

`run_all.py` without options rebuilds the ablation, significance and mixed hybrid tables and the result figures from the stored results, and repeats the comparison of step 1. Every compared number is listed in `comparison.md` in the run folder.

**The rest of this section is optional.** It is needed only to train the models again.

### 3. Optional: data for a new training

Raw data is not in the repository. `get_data.py` (in `scripts/`) downloads the public files and checks them.

| Dataset | Source | Licence (as reported) |
|---|---|---|
| Music4All-Onion | Zenodo, DOI `10.5281/zenodo.15394646` | CC BY 4.0 |
| LFM-BeyMS | Zenodo, DOI `10.5281/zenodo.3784765` | CC BY 4.0 |
| Yambda-50M | Hugging Face `yandex/yambda`, `flat/50m/listens.parquet` | Apache-2.0 |

See [cards/dataset_card.md](cards/dataset_card.md) for sizes, features and limits.

`run_all.py` starts from **prepared per-user temporal splits** (`splits_v2`). The script that builds them from the raw files (`make_splits_v2.py`) is not part of this repository, so `--from-raw` in section 4 needs its folder in `--data-scripts`. The split rules are described in the dataset card, section 3.

Expected layout under the data root:

```text
<DATA_ROOT>/
  splits_v2/{train,val,test,trainval,test_final}_{lfm_beyms,yambda,music4all_onion}.parquet
  lfm_beyms/dataset/events.csv
  lfm_beyms/creation/acoustic_features_lfm_id.tsv
  music4all_onion/id_musicnn.tsv.bz2
  music4all_onion/id_mfcc_stats.tsv.bz2
  music4all_onion/id_genres_tf-idf.tsv.bz2
```

### 4. Optional: train everything again with one command

From nothing: downloads the public raw data (about 6 GB), builds the splits, trains, evaluates and compares with the report.

```powershell
python scripts/run_all.py --from-raw <EMPTY_DIR>
```

The smallest dataset alone (369 MB download):

```powershell
python scripts/run_all.py --from-raw <EMPTY_DIR> --datasets yambda
```

With splits that already exist:

```powershell
python scripts/run_all.py --data-root <DATA_ROOT>
```

The last step compares the new results with the report. A number counts as `close` when it differs by at most 0.002, twice the largest standard deviation over seeds, because a new training on another computer is not bit-identical. Starting the same command again keeps finished downloads and splits. The chain was tested from download to comparison with small synthetic files; the reported runs were started step by step on the full data.

For each dataset it verifies the splits, runs the five-seed experiments, the ablation with paired tests and the mixed hybrid evaluation, then builds tables and figures. Settings come from `configs/experiment_v03.yaml`; nothing is tuned on the test split. Music4All-Onion alone can take many hours.

| Option | Effect |
|---|---|
| `--from-raw <dir>` | Download the raw data and build the splits first. |
| `--datasets lfm_beyms yambda` | Run a subset. Figures are built only when all three datasets are selected. |
| `--dry-run` | Print the planned commands without running them. |
| `--out <dir>` | Change the output root (default `runs/`). |

### 5. Where the outputs are

Each run creates `runs/<YYMMDDHHMM>-<name>/` and never overwrites `docs/reports/`.

| Path inside the run folder | Content |
|---|---|
| `note.md`, `run.log`, `commands.json`, `config.yaml` | What was run, with status and the exact settings |
| `comparison.md` | Every compared number: report, result and verdict |
| `reports/` | New JSON summaries (full runs only) |
| `tables/`, `figures/` | Rebuilt tables and figures |

### 6. Demo

Double-click `demo/index.html`. No server or internet connection is needed. See [demo/README.md](demo/README.md).

## Haberleşme ve Takip Dosyaları
- [AGENTS.md](AGENTS.md) — Bağlayıcı çalışma, akademik dürüstlük, branch ve 9 alanlı devir protokolü
- [CLAUDE.md](CLAUDE.md) — Claude Code için otomatik oturum başlangıcı rehberi
- [SPEC.md](SPEC.md) — v0.2 + P0 kilitli protokol (`FROZEN_T006_20261209`), metodoloji, formüller ve güncel açık/kapalı kararlar
- [TASKS.md](TASKS.md) — P0–P2 görev tablosu ve paralel dosya/dal sahipliği
- [HANDOFF.md](HANDOFF.md) — Ajanlar arası tur sonu 9 alanlı devir kayıtları
- [docs/EXPERIMENT_PROTOCOL_v03.md](docs/EXPERIMENT_PROTOCOL_v03.md) — Kilitli v0.3 deney protokolü
- [docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md](docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md) — v0.2 → v0.3 boşluk analizi ve repo denetimi
- [docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md](docs/PROFESSOR_FEEDBACK_ACTION_PLAN.md) — Hoca geri bildirimleri aksiyon planı ve mimari yükseltmeler
- [docs/MERVE_DATA_GUIDE.md](docs/MERVE_DATA_GUIDE.md) — Merve (`T-014`, tamamlandı) için `verify_splits.py` / `feature_inventory.py` komutları
- [docs/MERVE_T011_RUN_GUIDE.md](docs/MERVE_T011_RUN_GUIDE.md) — Merve için `T-014` güncelleme özeti ve `T-011` gerçek 5-seed deney koşu rehberi (`LFM-BeyMS → Yambda-50M → Music4All-Onion`)
- [configs/experiment_v03.yaml](configs/experiment_v03.yaml) — Kilitli deney konfigürasyonu (`FROZEN_T006_20261209`)
- `docs/reports/` — Hafif doğrulama (`verify_*.json`) ve özellik envanteri (`dataset_feature_inventory.json`) çıktı klasörü

## Proje Değişim Özeti ve Güncel Durum (P0–P2)

| Faz | Görevler | Özet Değişiklik ve Eklenen Dosyalar | Doğrulama / Durum |
|---|---|---|---|
| **Kurulum** | `T-001` – `T-003` | Ortak çalışma kuralları, 9 alanlı devir şablonu, `.codex/agents/*.toml` ve alt ajan mimarisi | `done` |
| **P0 (Protokol & Denetim)** | `T-004` – `T-006` | `docs/P0_REPO_AUDIT_AND_GAP_ANALYSIS.md`, `docs/EXPERIMENT_PROTOCOL_v03.md`, `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`) | `done` (`main`) |
| **P0 (Doğrulama & Metrikler)** | `T-007` – `T-008` | `src/verify_splits.py`, `src/metrics.py`, `src/evaluator.py` + `tests/test_verify_splits.py`, `tests/test_evaluator.py` | `done` (`29` test) |
| **P1 (Modeller & Baseline'lar)** | `T-009` – `T-010` | `src/models/{als,baselines,taste,content,repeat_discovery}.py` + testler | `done` (`54` test) |
| **P1 (Taste / KB / Multi-Engine)** | `T-013` | `src/models/taste_extensions.py`, `src/knowledge_base.py`, `src/models/multi_engine.py` + `tests/test_kb_and_multi_engine.py` | `done` (`65` test) |
| **P1 (Deney Koşucusu)** | `T-011` | `src/data_loader.py`, `src/run_experiment.py` + `docs/MERVE_T011_RUN_GUIDE.md` | `done` (üç veri seti, 5 seed) |
| **P1 (Yerel Veri Doğrulama & Envanter)** | `T-014` | `docs/reports/{verify_*.json,dataset_feature_inventory.json}` (`8f20e26`) | `done` (`merve`; 3/3 `passed: true`, §6.3/§6.4 kapandı, `codex_cross_checker: PASS_WITH_NOTES`) |
| **P2 (IEEE v0.3 Raporu)** | `T-012` | `report/v03_IEEE_REPORT_DRAFT.tex`, `report/v03_REVISION_LOG.md`, `report/EQUATION_AND_CITATION_AUDIT.md` | `done`; güncel rapor `report/v11_IEEE_REPORT.tex` |

## Klasör ve Dosya Haritası
- `configs/` — Kilitli v0.3 deney konfigürasyonu (`experiment_v03.yaml`)
- `docs/` — Repo/v0.2 denetim raporu, v0.3 deney protokolü, hoca geri bildirim planı (`PROFESSOR_FEEDBACK_ACTION_PLAN.md`), Merve veri yönergesi (`MERVE_DATA_GUIDE.md`) ve hafif veri raporları (`docs/reports/`)
- `report/` — IEEE v0.3 LaTeX taslağı (`v03_IEEE_REPORT_DRAFT.tex`), revizyon kaydı (`v03_REVISION_LOG.md`) ve denklem/atıf denetimi (`EQUATION_AND_CITATION_AUDIT.md`)
- `src/` — Split doğrulama (`verify_splits.py`), özellik envanteri (`feature_inventory.py`), Parquet veri yükleyici (`data_loader.py`), metrikler (`metrics.py`), değerlendirici (`evaluator.py`), 5-seed deney koşucusu (`run_experiment.py`), yerel Müzik Bilgi Tabanı (`knowledge_base.py`)
- `src/models/` — Implicit ALS (`als.py`), baseline'lar (`baselines.py`), RQ2 (`taste.py`, `taste_extensions.py`), RQ3 (`content.py`), RQ4 (`repeat_discovery.py`), birleşik demo motoru (`multi_engine.py`)
- `tests/` — Birim ve sentetik E2E doğrulama testleri (**`75` test**)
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
