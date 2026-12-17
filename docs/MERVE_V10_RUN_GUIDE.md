# Merve v1.0 Koşu Rehberi (`IV.D` Ablation + `IV.E` Significance + `M4A` 5-Seed)

> **Dal:** `merve/v10-experiments` (`origin/main`'den açılır)  
> **Hedef klasör:** Yalnızca hafif JSON/MD özetler → `docs/reports/v10_summaries/<dataset>/`  
> **Kural:** `configs/experiment_v03.yaml` değiştirilmez; ham veri (`.parquet`, `.tsv`, `.bz2`, `.npz`) asla commit edilmez.

---

## 0. Ortam Hazırlığı (Windows PowerShell)
```powershell
git fetch origin
git checkout -B merve/v10-experiments origin/main
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
```

---

## 1. `V10-M2` — Leave-One-Out Ablasyon (`IV.D`) ve Anlamlılık Testleri (`IV.E`)

`src/ablation.py`, zaten seçilmiş `docs/reports/t011_summaries/<dataset>/val_selected_params.json` hiperparametrelerini okur (**sıfır tuning**, doğrudan `trainval -> test_final` koşar) ve hem `ablation_summary.json` / `ablation_table.md` hem de kullanıcı bazlı eşleştirilmiş **Wilcoxon + %95 paired bootstrap CI + Holm–Bonferroni + rank-biserial $r$ + Cohen's $d_z$** dosyalarını üretir.

### 1a. `LFM-BeyMS` (En hızlı — önce bunu koş!)
*(Sanatçı bazlı `tau_u` için `--artist-file` ile `events.csv` yolunu ver; verilmezse YAML varsayılan yolu aranır.)*
```powershell
python -m src.ablation `
  --dataset lfm_beyms `
  --splits-dir <LFM_SPLITS_V2_DIR> `
  --val-params-json docs/reports/t011_summaries/lfm_beyms/val_selected_params.json `
  --lfm-acoustic-tsv <LFM_ACOUSTIC_TSV_PATH> `
  --artist-file <LFM_EVENTS_CSV_PATH> `
  --output-dir docs/reports/v10_summaries/lfm_beyms `
  --beta 0.5 `
  --n-bootstrap 2000
```

### 1b. `Yambda-50M`
```powershell
python -m src.ablation `
  --dataset yambda `
  --splits-dir <YAMBDA_SPLITS_V2_DIR> `
  --val-params-json docs/reports/t011_summaries/yambda/val_selected_params.json `
  --output-dir docs/reports/v10_summaries/yambda `
  --beta 0.5 `
  --n-bootstrap 2000
```

### 1c. `Music4All-Onion`
*(5 seed `[42, 123, 2026, 7, 999]` varsayılan; süre çok uzun gelirse önce `--seeds 42 123 2026` ile de koşulabilir, JSON bunu şeffafça kaydeder. Diskte `id_information.tsv.bz2` varsa `--m4a-artist-file <PATH>` ekle.)*
```powershell
python -m src.ablation `
  --dataset music4all_onion `
  --splits-dir <M4A_SPLITS_V2_DIR> `
  --val-params-json docs/reports/t011_summaries/music4all_onion/val_selected_params.json `
  --m4a-content-dir <M4A_CONTENT_DIR> `
  --output-dir docs/reports/v10_summaries/music4all_onion `
  --beta 0.5 `
  --n-bootstrap 2000
```

---

## 2. `V10-M1` — `Music4All-Onion` Kalan 2 Seed (`[7, 999]`) (İsteğe bağlı / zaman kalırsa)
Eğer `1c` tam 5 seed ile bittiyse `ablation_summary.json` zaten 5-seed `ALS-Raw`, `ALS-Binary`, `ALS-Log`, `ItemKNN`, `ContentHybrid`, `PersonalFreq` ve `RepeatDiscovery` (`δ=0, 0.5, 1.0`) ortalamalarını üretmiş olacaktır! Ek olarak `run_experiment.py` ile tam RQ4 Pareto eğrisi güncellenmek istenirse `--seeds 42 123 2026 7 999` kullanılabilir.

---

## 3. Gönderim (Commit & Push)
```powershell
git status --short
# Sadece docs/reports/v10_summaries/ altındaki .json ve .md dosyaları görünmeli!
git add docs/reports/v10_summaries/
git commit -m "[merve] v1.0: ablation and paired significance summaries"
git push -u origin merve/v10-experiments
```
