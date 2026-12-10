# Merve Yerel Veri Doğrulama ve Envanter Üretim Yönergesi (`T-014`)

Bu rehber, **`T-011` (gerçek 5-seed deneyleri)** ve **`T-012` (v0.3 IEEE raporu `TABLE III` / §6.3–§6.4)** önündeki engeli kaldırmak için yerel bilgisayardaki üç veri setinden (`Music4All-Onion`, `LFM-BeyMS`, `Yambda-50M`) **yalnızca hafif JSON raporlarının** nasıl üretileceğini ve repoya nasıl iletileceğini adım adım açıklar.

> **Kırmızı Çizgi:** Ham veri setleri (`.parquet`, `.csv`, `.tsv`, `.bz2`, `.zip`) asla GitHub'a eklenmez. `docs/reports/` altına **yalnızca aşağıdaki 4 hafif JSON dosyası** eklenir.

---

## 0. Hazırlık (Tek Seferlik)
Repoyu güncelleyip sanal ortamı etkinleştir:
```powershell
git fetch origin
git checkout main
git pull origin main
.\.venv\Scripts\Activate.ps1
```

---

## 1. Üç Veri Seti İçin Split Doğrulama Komutları (`src/verify_splits.py`)

> **Önemli Not (`--output-json`):** `src/verify_splits.py`, `--output-json` çıktısını özel **`"x"` (exclusive create)** modunda yazar; hedef dosya zaten varsa **üzerine yazmaz ve hata verir**. Tekrar çalıştıracaksan önce eski JSON dosyasını sil veya yeni ad ver.

Aşağıdaki `<...>` yollarını kendi bilgisayarındaki yerel klasör/dosya yollarıyla değiştirerek üç komutu çalıştır:

### 1.1 Music4All-Onion (ek dosya: `--m4a-artist-file`, opsiyonel: `--raw-events-parquet`)
```powershell
python -m src.verify_splits `
  --dataset music4all_onion `
  --splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --m4a-artist-file "<YEREL_M4A_KLASORU>\id_information.tsv.bz2" `
  --output-json docs/reports/verify_music4all_onion.json
```
*(Varsa ham olay Parquet dosyasını kontrol etmek için `--raw-events-parquet "<HAM_M4A_PARQUET>"` eklenebilir. `verify_splits.py`, `feature_inventory.py` ve `data_loader.py` üçlüsü aynı ortak sütun çözümlemesini kullanır: öğe için `item_id` / `track_id` / `id`, sanatçı için `artist_id` / `artist`; bu nedenle `id_information.tsv.bz2` başlığı `id`/`artist` veya `track_id`/`artist_id` olsa da birebir desteklenir.)*

### 1.2 LFM-BeyMS (ek dosya: `--lfm-acoustic-tsv`, opsiyonel: `--raw-events-parquet`)
```powershell
python -m src.verify_splits `
  --dataset lfm_beyms `
  --splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --lfm-acoustic-tsv "<YEREL_LFM_KLASORU>\creation\acoustic_features_lfm_id.tsv" `
  --output-json docs/reports/verify_lfm_beyms.json
```

### 1.3 Yambda-50M (ek dosya gerektirmez; opsiyonel: `--raw-events-parquet`)
```powershell
python -m src.verify_splits `
  --dataset yambda `
  --splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --output-json docs/reports/verify_yambda.json
```

---

## 2. Birleşik Özellik Envanteri Üretimi (`src/feature_inventory.py`)

`report/v03_IEEE_REPORT_DRAFT.tex` içindeki **`TABLE III` (Unified Three-Dataset Feature Inventory)** sütunlarıyla (`dataset`, `feature_group`, `data_type_dim`, `coverage_pct`, `missingness`, `target_role`) birebir eşleşen ve `raw` / `train` / `trainval` kataloglarını ayrı ayrı raporlayan **`docs/reports/dataset_feature_inventory.json`** dosyasını tek komutla üret:

```powershell
python -m src.feature_inventory `
  --m4a-splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --m4a-content-dir "<YEREL_M4A_KLASORU>" `
  --m4a-artist-file "<YEREL_M4A_KLASORU>\id_information.tsv.bz2" `
  --lfm-splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --lfm-acoustic-tsv "<YEREL_LFM_KLASORU>\creation\acoustic_features_lfm_id.tsv" `
  --lfm-events-csv "<YEREL_LFM_KLASORU>\dataset\events.csv" `
  --lfm-beyms-csv "<YEREL_LFM_KLASORU>\dataset\beyms.csv" `
  --lfm-ms-csv "<YEREL_LFM_KLASORU>\dataset\ms.csv" `
  --yambda-splits-dir "<YEREL_SPLITS_V2_KLASORU>" `
  --output-json docs/reports/dataset_feature_inventory.json
```

> **Notlar:**
> - `--output-json` varsayılan olarak `"x"` modunda çalışır (mevcut dosyanın üzerine yazmaz); bilerek yenilemek için `--overwrite` eklenebilir.
> - **Ham katalog (`raw`) kapsamı:** `--m4a-raw-parquet`, `--lfm-raw-parquet`, `--yambda-raw-parquet` verilmediğinde `coverage_pct.raw` alanı yapay olarak `%100` gösterilmez, `null` bırakılır (dosya geneli sayılar ayrıca `file_wide_stats` altında raporlanır). Ham etkileşim Parquet'leri mevcutsa bu 3 argüman eklenerek gerçek ham katalog kapsamı da ölçülebilir.
> - **`LFM-BeyMS` `events.csv` kapsamı:** Envanter JSON'unda `measurement_scope: "full_file_metadata_availability"` olarak etiketlenir; eğitim sırasında sıkı fit-only olay kota eşlemesi `src/data_loader.py::load_artist_map` tarafından uygulanır. LFM tür etiketleri (%15.43 kapsam nedeniyle RQ3 dışı) envanter kapsamı dışındadır; `beyms.csv` / `ms.csv` yalnızca tanımlayıcı kullanıcı alt grup dosyalarıdır.
> - Script akış tabanlıdır (Parquet batch + satır-satır `.tsv.bz2`/`.csv` taraması); yoğun matris oluşturmaz.

---

## 3. Üretilen 4 JSON Dosyasının Gönderim Yolu

Üretilen 4 hafif dosya şunlar olmalıdır:
1. `docs/reports/verify_music4all_onion.json`
2. `docs/reports/verify_lfm_beyms.json`
3. `docs/reports/verify_yambda.json`
4. `docs/reports/dataset_feature_inventory.json`

### Seçenek A — Git Branch + Pull Request (Önerilen)
```powershell
git checkout -b merve/reports-v03
git add docs/reports/verify_music4all_onion.json docs/reports/verify_lfm_beyms.json docs/reports/verify_yambda.json docs/reports/dataset_feature_inventory.json
git status --short   # Yalnızca 4 .json dosyasının listelendiğini doğrula!
git commit -m "[merve] reports: T-014 split dogrulama ve feature envanter JSON ciktilari"
git push -u origin merve/reports-v03
```
Ardından GitHub üzerinden `merve/reports-v03` → `main` için Pull Request aç (veya proje liderine dal adını bildir).

### Seçenek B — Doğrudan İletim
Git kullanmak istemezsen oluşan bu **4 hafif `.json` dosyasını** doğrudan proje liderine (Abdullah) ilet; proje lideri doğrulayıp `docs/reports/` altına ekleyecektir.

> **Tekrar Hatırlatma:** Hiçbir `.parquet`, `.csv`, `.tsv`, `.bz2` veya `runs/` ham veri dosyası commit edilmemelidir.
