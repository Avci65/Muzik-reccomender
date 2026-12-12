# Merve Güncelleme Özeti & `T-011` Gerçek 5-Seed Deney Koşu Rehberi

> **Tarih:** 2026-12-11 · **Referans `main` Merge:** `8f20e26` (`T-014` tamamlandı) · **Kilitli Config:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209` — değiştirilmez)

---

## 1. Ne Değişti? (`T-014` Özeti — Senin Çıktıların Birleştirildi)

`merve/reports-v03` (`7331fe2`) dalındaki 4 JSON dosyası `codex_cross_checker` (`PASS_WITH_NOTES`) denetiminden geçerek `main` dalına (`8f20e26`) birleştirildi (`75/75` test geçti):

1. **Split Doğrulama (`docs/reports/verify_*.json`):**
   - `music4all_onion`, `lfm_beyms` ve `yambda` için **3/3 `passed: true`** (`0` hata, `0` cold user/item, `0` kronolojik terslik).
   - Tek ortak uyarı: `make_splits_v2.py` `event_id` yazmadığı için `source_row_id` yokluğu raporlandı (beklenen durum, ek işlem gerekmez).
2. **`SPEC.md` §6.3 Kapatıldı (LFM-BeyMS Akustik Eksik Satırlar):**
   - Tüm dosyada (`3,471,884` satır) **`3,595`** non-finite satır (`400` cutoff-fail); aktif `train`/`trainval` kataloglarında `160`/`181` non-finite (`13`/`18` unusable, `%99.995+` kullanılabilir).
3. **`SPEC.md` §6.4 Kapatıldı (Music4All `1970-01-01` Anomalisi):**
   - Yalnızca **1** kayıt (`user_id=20744`, `item_id=hfyWWbpjDcX7vCbx`, `timestamp=3636`), sadece **`train` ve `trainval`** içinde (`val`/`test`/`test_final` = `0`).
4. **`TABLE III` Envanteri (`docs/reports/dataset_feature_inventory.json`):**
   - 10 satır (`music4all_onion`: 5, `lfm_beyms`: 4, `yambda`: 1), `TABLE III`'ün 6 sütunuyla birebir uyumlu.

---

## 2. Sıradaki Adım: `T-011` Gerçek 5-Seed Koşuları (Önerilen Sıra)

Ham veri ve `splits_v2` klasörleri yalnızca senin bilgisayarında olduğu için `src/run_experiment.py` koşularını yerel ortamında çalıştırman gerekiyor. Önce repoyu güncelle:

```bash
git checkout main
git pull origin main
```

Aşağıdaki **hızlıdan yavaşa** önerilen sırayla çalıştır. **Her veri seti bittikçe** sonuçları ayrı ayrı gönderebilirsin (ör. önce `lfm_beyms` gelince biz hemen `T-012` rapor tablolarını doldurmaya başlarız, diğerleri arka planda koşarken zaman kazanırız).

> **Not:** `<...>` ile gösterilen yolları kendi bilgisayarındaki gerçek yerel klasör/dosya yollarıyla değiştir. `--stage all` komutu sırasıyla `val_tune` (12 deneme, `train -> val`) ve `final_5seed` (5 seed: `42,123,2026,7,999`, `trainval -> test_final`) aşamalarını çalıştırır.
>
> **Hız & RAM İpucu (Protokolü Değiştirmez):** Koşulardan önce PowerShell'de `$env:OPENBLAS_NUM_THREADS="1"; $env:MKL_NUM_THREADS="1"` ayarla (OpenBLAS/OpenMP çakışmasını kapatır). Ayrıca `src/run_experiment.py` artık deterministik baseline'ları (`Popularity`, `SparseItemKNN`, `PersonalFrequency`) 5 seed yerine 1 kez hesaplayıp birebir yeniden kullanır (`std=0.0`, tüm 5-seed manifestleri korunur). `Music4All-Onion` için RAM'i rahatlatmak adına `--stage val_tune` ve `--stage final_5seed` aşamalarını ayrı çalıştırman önerilir; `id_information.tsv.bz2` yoksa `--artist-file` satırını çıkarıp `--rqs rq1,rq3,rq4` kullanabilirsin.

### Adım 2.1 — `LFM-BeyMS` (~20–45 dk, RQ1–RQ4)
```bash
python -m src.run_experiment \
  --config configs/experiment_v03.yaml \
  --dataset lfm_beyms \
  --splits-dir "<LFM_SPLITS_V2_DIR>" \
  --artist-file "<LFM_EVENTS_CSV_PATH>" \
  --lfm-acoustic-tsv "<LFM_ACOUSTIC_FEATURES_TSV_PATH>" \
  --stage all \
  --rqs rq1,rq2,rq3,rq4 \
  --output-dir runs/lfm_beyms
```

### Adım 2.2 — `Yambda-50M` (~45–90 dk, RQ1 & RQ4)
```bash
python -m src.run_experiment \
  --config configs/experiment_v03.yaml \
  --dataset yambda \
  --splits-dir "<YAMBDA_SPLITS_V2_DIR>" \
  --stage all \
  --rqs rq1,rq4 \
  --output-dir runs/yambda
```

### Adım 2.3 — `Music4All-Onion` (~2–4 saat, RQ1–RQ4)
```bash
python -m src.run_experiment \
  --config configs/experiment_v03.yaml \
  --dataset music4all_onion \
  --splits-dir "<M4A_SPLITS_V2_DIR>" \
  --artist-file "<M4A_ID_INFORMATION_TSV_BZ2_PATH>" \
  --m4a-content-dir "<M4A_CONTENT_FEATURES_DIR>" \
  --stage all \
  --rqs rq1,rq2,rq3,rq4 \
  --output-dir runs/music4all_onion
```

> **Bilgi:** `--m4a-content-dir` klasöründe `id_musicnn`, `id_mfcc_stats` ve `id_genres_tf-idf` dosyaları bulunur; `--artist-file` ise `id_information.tsv.bz2` (`id`/`artist` veya `track_id`/`artist_id` başlıklarının ikisi de desteklenir). Aynı klasöre yeniden koşu gerekirse `--overwrite` ekle.

---

## 3. Çıktıları Repoya Nasıl Göndereceksin?

`.gitignore` içinde `runs/` bilinçli olarak yoksayıldığı için, her veri seti tamamlandığında **yalnızca hafif özet JSON ve Markdown dosyalarını** `docs/reports/t011_summaries/<dataset>/` altına kopyalayıp **`merve/runs-v03`** dalından push et (veya proje liderine ilet):

- **Gönderilecekler (hafif JSON/MD):**
  - `val_selected_params.json`
  - `summary_mean_std.json`
  - `summary_table.md`
  - Her alt koşu klasöründeki yalnızca `manifest.json` ve `metrics.json` (varsa `per_seed_*.json`)
- **ASLA eklenmeyecekler:** `.parquet`, `.csv`, `.tsv`, `.bz2`, `.npy`, `.npz`, `.pkl`, `.pt`, `.pdf` veya ham veri/model ağırlıkları.

```bash
git checkout -b merve/runs-v03
# Yalnızca hafif JSON/MD çıktılarını docs/reports/t011_summaries/<dataset>/ altına kopyala
git add docs/reports/t011_summaries/
git commit -m "[merve] runs: T-011 <dataset> 5-seed deney ozet ciktilari"
git push -u origin merve/runs-v03
```

Her veri seti push edildiğinde haber vermen yeterli; Antigravity + `codex_cross_checker` doğrulayıp `main`'e alacak ve `i2rs-ieee-report` ile `report/v03_IEEE_REPORT_DRAFT.tex` tablolarını dolduracağız.
