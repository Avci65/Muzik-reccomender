# P0 — MERVE repo denetimi ve açık kararlar

[bagimsiz dogrulama] T-004 kapsamında yerel MERVE klonu, `SPEC.md` §§3–7 ve yerel `I2RS_v0.2.pdf` (özellikle §III-B, §III-D ve Table I) karşılaştırıldı. Git ağacı, kaynak kod, JSON aritmetiği ve erişilebilen Zenodo kaydı doğrudan denetlendi. Yerel klonda Parquet yoktu. Gerçek olay satırlarının, split üyeliğinin ve akustik değerlerin doğrulanması T-007 ve kaynak veri erişimine bağlı.

- `[uygulanmis kod]` kaynakta okunan davranışı gösterir.
- `[bildirilen test]` daha önce üretilmiş veri sonucu veya rapor iddiasını gösterir.
- `[bagimsiz dogrulama]` bu oturumda yapılan kaynak, metadata veya hesap kontrolünü gösterir.
- `[oneri]` ekip kararı ya da sonraki doğrulama adımını gösterir.

## 1. Yerel referans ve tam dosya envanteri

[bagimsiz dogrulama] `_readonly_refs/RecommenderSystem_MERVE` üzerinde yerel `HEAD`, `MERVE` ve yerel `origin/MERVE` referansı `15cb3f15855500fafc413e9d077c345e0c682a4f` noktasındaydı. Commit başlığı *Update README for splits_v2; add density/long-tail script and figures*. Salt okunur `git ls-tree -r --name-only HEAD` aşağıdaki 35 izlenen dosyayı verdi.

```text
.gitignore
DATA_SUMMARY.md
README.md
analysis_common.py
analyze_lfm.py
analyze_m4a_count.py
analyze_m4a_ts.py
analyze_yambda.py
coverage_m4a.py
density_and_longtail_v2.py
figures/longtail_comparison.png
figures/longtail_lfmbeyms.png
figures/longtail_music4all.png
figures/longtail_yambda.png
m4a_ts_dates.py
make_splits.py
make_splits_v2.py
prep_m4a.py
results_final_split_lfm_beyms.json
results_final_split_music4all_onion.json
results_final_split_yambda.json
results_lfm.json
results_m4a_count.json
results_m4a_coverage.json
results_m4a_dates.json
results_m4a_ts.json
results_split_lfm.json
results_split_m4a.json
results_split_yambda.json
results_v2_density.json
results_v2_lfm_beyms.json
results_v2_music4all_onion.json
results_v2_yambda.json
results_yambda.json
split_eval.py
```

## 2. Split ve density davranışı

- [uygulanmis kod] `make_splits_v2.py:17–65` her kullanıcıyı tek aralıkta tutar. Artan kaynak satır indeksleri üzerinde stable `np.lexsort((T[idx], U[idx]))` kullanıcıyı birincil, timestamp'i ikincil anahtar yapar. Aynı kullanıcının eşit zamanlı olaylarında kaynak sırası korunur. Son `n // 5` olay `test`, kalan havuzun son `(n - n_test) // 10` olayı `val`. Eşit timestamp grubu sınırda bölünebilir. Küçük geçmişlerde floor nedeniyle holdout boş olabilir.
- [uygulanmis kod] `make_splits_v2.py:68–114` her iterasyonda yalnızca aktif maskenin olaylarını `np.bincount` ile sayar. User ve item sayıları en az 5 olana kadar satırları eler ve sabit noktaya ulaşır. Tekrarlı user–item olayları sayılır. `train` için giriş `lab == 0`. `val` ve `test`, her iki kimlik filtrelenmiş `train` içinde bulunduğunda tutulur. Pozitif sayım kontrolü bu aşamada yeterlidir çünkü fit maskesi zaten k-core sabit noktasındadır.
- [uygulanmis kod] `trainval` ham `lab <= 1` üzerinde ayrı bir k-core çalıştırır. `test_final` ham `lab == 2` olaylarından ve `trainval` üyeliğinden oluşturulur. Bu akış `SPEC.md` §4'ün ham `train + validation` şartını karşılar ve PDF §III-D'deki final fit adımını somutlaştırır. Kodun maskeleri birlikte üretmesi hiperparametre seçimi içermez.
- [uygulanmis kod] `make_splits.py:13–41,59–80` önce tüm olay havuzunda `split_eval.kcore_mask` çalıştırır, ardından stable `np.lexsort` ve son `n // 5` ile ikiye böler. Sadece cold item test satırları çıkarılır. Gelecekteki olaylar k-core üyeliğini etkileyebildiği için bu legacy akış, v2 train-only protokolüyle uyuşmaz.
- [uygulanmis kod] `analysis_common.py:11–45` kendisine verilen havuzda iteratif event-based k-core çalıştıran EDA yardımcısıdır. `basic_stats().density` olay sayısını aktif user × item sayısına böler. `unique_pairs()` paketlenmiş kimliklerden ayrı bir çift sayısı üretir. Table I unique-pair sparsity için bu `density` alanı kullanılmamalı.
- [uygulanmis kod] `density_and_longtail_v2.py:14–43,46–79` `trainval` ve `test_final` için `user_id` / `item_id` sütunlarını batch olarak tarar. String/dictionary item kodlarını dosya boyunca eşler, 64-bit user–item anahtarlarını batch içinde ve sonrasında tekilleştirir. `density_pct = 100 * unique_pairs / (users * items)`, `sparsity_pct = 100 - density_pct`. `test_final` paydası o dosyada görülen kullanıcı ve parçalardan gelir. Table I paydası `trainval` kataloğudur. Long-tail sıralaması `train` üzerindeki olay sayımıdır. Boş girdiler ve negatif kimlikler için koruma eksik. Batch tekilleştirmeden sonra bütün anahtar dizileri birleştirildiği için peak RAM ayrıca ölçülmeli.

## 3. Music4All-Onion ve LFM-BeyMS veri kontrolleri

[bildirilen test] Dalın önceki denetim kaydı (`4a6e86cc4133966727989ac729d1dc0e5bd7f40e`) sentetik NumPy yürütmelerinde 13 olay için beklenen split indekslerini, 10 olay için `1,4,0` k-core eleme dizisini ve 5 olay / 3 unique pair için %75 density sonucunu bildirir. Bu oturumda bu sentetik yürütmeler tekrarlanmadı.

### Music4All timestamp ve read-back

- [bildirilen test] `results_m4a_dates.json` içinde `total_rows = 252984396`, `rows_1970_01_01 = 1`, `rows_year_1970 = 1`, `examples_1970 = ["1970-01-01 01:00:36"]`, `min_excluding_1970 = "2005-02-14 01:07:46"`. PDF §III-B anomalinin dışlandığını söyler. `DATA_SUMMARY.md:224` manuel silinmediğini ve en eski olay olarak train tarafına atandığını bildirir.
- [uygulanmis kod] `m4a_ts_dates.py:19–35` 1970'i yalnızca tarih özeti için dışlar. `prep_m4a.py:5–27` bütün satırları `tmp_m4a/{u,i,t}.npy` dizilerine yazar ve toplamı 252.984.396 olarak kontrol eder. `make_splits_v2.py:149–155` dizileri `mmap_mode='r'` ile ve `tmp_m4a/tracks.csv` içindeki `track_id` eşlemesiyle okur. Tarih filtresi uygulamaz. [bagimsiz dogrulama] `results_v2_music4all_onion.json.rows_raw` tarih raporunun toplamıyla aynı. Anomali split girişinde tutulur. Kaynak saatinin timezone-naive epoch saniyesi karşılığı 3636 olduğu için `timestamp == 0` kontrolü bu olayı yakalamaz. Olayın filtrelenmiş `train` veya `trainval` dosyasında bulunup bulunmadığı, user/item k-core sonrası ham satıra bağlanmadan belirlenemez.
- [uygulanmis kod] `make_splits_v2.py:117–145` `splits_v2/{train,val,test,trainval,test_final}_<ds>.parquet` dosyalarını `zstd` ile yazar. `<ds>` değerleri `music4all_onion`, `lfm_beyms`, `yambda`. Arrow şeması `user_id: int64`, `timestamp: int64`, Music4All için `item_id: dictionary<int32, string>`, diğerleri için `item_id: int64`. Music4All timestamp prep kodunda epoch saniyesine çevrilir. LFM epoch saniyesi, Yambda göreli 5 saniyelik birimdir. Music4All kullanıcı ID'si prep girdisinden gelir. LFM `events.csv` (`user_id`, `track_id`, `timestamp`) ve Yambda `data/yambda/listens.parquet` (`uid`, `item_id`, `timestamp`) için çıktı raw ID'leri geri yazar. `event_id`, `source_row` ve `artist_id` şemada yok.
- [uygulanmis kod] Writer kapandıktan sonra beş dosyada sadece footer `metadata.num_rows` kontrol edilir ve `bytes` kaydedilir. [bildirilen test] Density JSON, Music4All `trainval` ve `test_final` için iki kimlik sütununun, `train_longtail` için train item sütununun tarandığını bildirir. [bagimsiz dogrulama] Beş dosyada bütün kolonları kapsayan **full read-back** kanıtı yok. Özellikle `val`, `test`, timestamp, eşit timestamp sınırları ve event-level ayrıklık doğrulaması açık.
- [oneri] T-007 bu beş dosyayı batch olarak okuyup `item_id` değerlerini dictionary indeksinden bağımsız çözmeli. Kronoloji ve olay ayrıklığı için aynı girdiye bağlı immutable source row ordinal veya sidecar mapping gerekli. Üç sütunun birebir aynı olabildiği tekrar olayları multiset olarak ele alınmalı. `trainval` ile `train` ve `test_final` ile `test` arasındaki beklenen örtüşme fit aşamalarına göre değerlendirilmelidir.

### LFM akustik kapsamı ve warm-start

- [bildirilen test] PDF §III-B, 1.084.922 interaction track içinde 681 track'in 11 acoustic feature alanından bazılarında eksik değer bildirir. `DATA_SUMMARY.md:215` tüm acoustic feature dosyasında en az bir boş değer içeren 3.595 satır bildirir ve bu satırların interaction alt kümesiyle kesişiminin sayılmadığını belirtir.
- [uygulanmis kod] `analyze_lfm.py:17–30`, `creation/acoustic_features_lfm_id.tsv` dosyasında sadece `track_id` küme kesişimiyle kapsamı hesaplar. [bildirilen test] `results_lfm.json.n_tracks_in_events = 1084922`. `coverage["creation/acoustic_features_lfm_id.tsv"]` altında `rows = 3471884`, `tracks_in_file = 3471884`, `covered = 1084922`, `coverage = 1.0`. [bagimsiz dogrulama] Kod ve JSON'da feature null sayımı veya 681 değerini doğrulayan alan yok. Kapsam track ID eşleşmesini ölçer.
- [bagimsiz dogrulama] `results_v2_lfm_beyms.json` içindeki `removed_in_cleaning` değerleri ham holdout paydalarıyla yeniden hesaplandığında aşağıdaki oranlar PDF ve `SPEC.md` §4'te bildirilen değerlerle uyuşur. `test_final` paydası da `raw_split.test`.

| Holdout | Elenen / ham olay | Hesaplanan | Bildirilen |
| --- | ---: | ---: | ---: |
| `val` | 203620 / 1333331 | %15,2715 | %15,3 |
| `test` | 629417 / 3335815 | %18,8685 | %18,9 |
| `test_final` | 549578 / 3335815 | %16,4751 | %16,5 |

- [oneri] 681 iddiası için event track ID'leriyle join sonrası 11 feature kolonunda `any null`, `all null`, eksik ID, duplicate ID ve geçersiz sayısal değerler sayılmalı. Raw interaction kataloğu, `train` ve `trainval` katalogları için ayrı kapsam kaydı çıkarılmalı.

## 4. Yedi JSON manifesti ve Table I

[bildirilen test] `results_v2_<ds>.json` içindeki `rows_raw`, `raw_split.{train,val,test}`, her split için `rows/users/items/bytes` ve `removed_in_cleaning.{val,test,test_final}` çalıştırma çıktısıdır. Aşağıda ham ve son maskelerin olay sayıları verilmiştir.

| `<ds>` | `rows_raw` | `raw_split` train / val / test | `train.rows` | `val.rows` | `test.rows` | `removed_in_cleaning` val / test / test_final |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| `music4all_onion` | 252984396 | 182243948 / 20191268 / 50549180 | 182235112 | 20181258 | 50473961 | 10010 / 75219 / 11765 |
| `lfm_beyms` | 16687363 | 12018217 / 1333331 / 3335815 | 11027732 | 1129711 | 2706398 | 203620 / 629417 / 549578 |
| `yambda` | 46467212 | 33463787 / 3713646 / 9289779 | 32707993 | 3567614 | 8754016 | 146032 / 535763 / 442021 |

[bagimsiz dogrulama] Üç v2 split manifestinde ham toplam ve cleanup çıkarımları tutarlı. `trainval.rows - (train.rows + val.rows)` sırasıyla 10978, 159336 ve 110064. Bu sayılar manifestlerdeki final fit büyüklüğünün temiz kümelerin doğrudan toplamından farklı olduğunu gösterir. Satır kimliği doğrulaması açık.

[bagimsiz dogrulama] PDF Table I ve `SPEC.md` §3 sayıları aşağıdaki v2 değerleriyle birebir uyuşur. `results_v2_density.json` ile split manifestlerinin `trainval` ve `test_final` içindeki `rows/users/items` alanları eşleşti. `unique_pairs` üzerinden `density_pct` / `sparsity_pct` yeniden hesaplandı. `train_longtail.rows/items` split manifestindeki `train` ile eşleşti ve `train_longtail.min = 5` üçünde de sağlandı.

| `<ds>` | `trainval.users` | `trainval.items` | `trainval.rows` | `test_final.rows` | `trainval.unique_pairs` | `trainval.sparsity_pct` → Table I | `test_final.unique_pairs` |
| --- | ---: | ---: | ---: | ---: | ---: | --- | ---: |
| `music4all_onion` | 116322 | 56387 | 202427348 | 50537415 | 41706397 | 99.3641395353 → 99.36% | 16954113 |
| `lfm_beyms` | 4148 | 393374 | 12316779 | 2786237 | 3698454 | 99.7733395108 → 99.77% | 1275423 |
| `yambda` | 9232 | 311822 | 36385671 | 8847758 | 10510120 | 99.6349056382 → 99.63% | 4138634 |

[bildirilen test] `results_final_split_<ds>.json` dosyaları legacy `splits/{train,test}_<ds>.parquet` yollarını `train_file` ve `test_file` altında kaydeder. `final_test_rows` legacy cold-item cleanup sonrası sayıdır. Dosyalarda v2 `trainval`, `test_final` veya unique-pair sparsity alanı bulunmaz.

| `<ds>` | `rows_after_k5` | `train_rows` | `test_rows_before_cold` | `cold_item_test_rows_removed` | `final_test_rows` | Legacy eksi Table I, fit / test |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `music4all_onion` | 252978828 | 202429648 | 50549180 | 1345 | 50547835 | +2300 / +10420 |
| `lfm_beyms` | 15544915 | 12437611 | 3107304 | 84348 | 3022956 | +120832 / +236719 |
| `yambda` | 45588881 | 36474844 | 9114037 | 62390 | 9051647 | +89173 / +203889 |

[bagimsiz dogrulama] Üç legacy manifestte `rows_before_k5` v2 `rows_raw` ile aynı. `train_rows = pass1_train_rows = train_parquet_rows`, `train_rows + test_rows_before_cold = rows_after_k5`, `final_test_rows = test_parquet_rows = test_rows_before_cold - cold_item_test_rows_removed` tutarlı. Table I için v2 manifest ailesi kullanılmalı.

## 5. LFM-BeyMS Zenodo DOI

- [bagimsiz dogrulama] `README.md:12` ve PDF §III-B / veri kaynakları `10.5281/zenodo.3784764` kullanıyor. `DATA_SUMMARY.md:15,257` bunu concept DOI olarak tanımlıyor ve arşiv indirme yolunda `3784765` kullanıyor. [bildirilen test] `DATA_SUMMARY.md:257` concept ID'nin dosya adresinin 404 verdiğini bildirir.
- [bagimsiz dogrulama] Zenodo v1 sayfası `10.5281/zenodo.3784765`, `LFM-BeyMS.zip`, CC BY 4.0 ve belgede bildirilen MD5 `009f9e2104ce7566425de55060751b7b` değerini gösteriyor. Bu oturumda `3784764` DOI çözümlemesi ve doğrudan kayıt sayfası üzerinden bağımsız HTTP durumu doğrulanamadı. [Zenodo LFM-BeyMS v1](https://zenodo.org/records/3784765)
- [oneri] v0.3 kaynakçasında kullanılan veri sürümünü `10.5281/zenodo.3784765` ile sabitleyin ve run manifestine kaynak dosya checksum'ını ekleyin. [Zenodo DOI versioning](https://zenodo.org/help/versioning)

## 6. T-006 protocol freeze kararları

| Durum | Açık karar ve risk | Freeze / doğrulama ölçütü |
| --- | --- | --- |
| [oneri] | Music4All 1970 anomalisi ve tarih raporu | Epoch kaydının split girişinde tutulması veya prep öncesi filtrelenmesi kararı alınmalı. Filtre seçilirse çıktı ve Table I yeniden üretilmeli. Tutulursa tarih özeti ile split popülasyonu açıkça belgelenmeli ve final üyelik sayılmalı. |
| [oneri] | Timestamp ties ve olay kimliği | Source ordinal, girdi hash'i, timestamp birimi ve split sınırı kuralı sabitlenmeli. Aynı zamanlı olayların sınırı geçmesi kilitlenen kurala göre sınanmalı. Per-user zaman sırası, global zaman sırası garantisi vermez. |
| [oneri] | Split artefact doğrulaması | Beş dosyanın tam kolon read-back'i, raw split'ten ayrı `k=5` replay, warm membership, expected overlap, test ayrıklığı ve unique-pair density, T-007 için kabul ölçütü olarak yazılmalı. Girdi/çıktı yolları, hash'ler, şema ve Python/NumPy/pandas/PyArrow sürümleri kaydedilmeli. |
| [oneri] | LFM RQ3 feature kapsamı | 681 sayımının popülasyonu ve akustik kolon listesi sabitlenmeli. Eksik değer/vektör fallback'i, ölçekleme, profil `log` / `raw` ağırlığı ve `gamma` aralığı onaylanmalı. |
| [oneri] | LFM RQ4 ve held-out popülasyonu | PDF §III-B ile önceki kapsam arasındaki RQ4 ayrımını ekip çözmeli. Warm-start kayıplarını paydalarıyla raporlayın. Aday/ground-truth maskeleri, boş ground-truth politikası, `floor(delta * K)`, kota açığı ve birleştirme/tie kuralı kilitlenmeli. |
| [oneri] | RQ2 fit-only özellikleri ve ortak tuning | Artist join ve fit-only `tau_u` / `H_u` hesaplaması, `tau-b`, tanımsız değer fallback'i, grup eşikleri ve `score_CF` / `pop(i)` ölçekleri kararlaştırılmalı. Seed, score tie-break, ızgara ve eşit arama bütçesi `train/val` ile sabitlenmeli. Final fit `trainval` ve tek final değerlendirme `test_final` üzerinde yürütülmeli. |

[oneri] T-006 için T-004 bulgularını T-005 protokolüyle çapraz inceleyin. T-007 tamamlanana kadar Table I satırlarını önceki çalıştırmanın bildirdiği değerler olarak kullanın.
