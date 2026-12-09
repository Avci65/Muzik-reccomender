# T-004 — MERVE v2 kod ve sonuç denetimi

## Kapsam ve kanıt düzeyi

- **Bağımsız doğrulama:** Salt okunur klonda `MERVE` HEAD'i `15cb3f15855500fafc413e9d077c345e0c682a4f` olarak doğrulandı. Teslim edilen yedi sayfalık `I2RS_v0.2.pdf` (SHA-256 `e702a0aa46e59449f8475b9bd15046b08c276c5397178c11b69248dabb387eeb`) ve koordinasyon reposundaki `SPEC.md` karşılaştırıldı. Aşağıdaki kod referansları bu commit'e aittir.
- **Uygulanmış kod** etiketi commit'teki davranışı, **bildirilen test** etiketi rapordaki ve JSON'daki veri çalıştırmalarını, **bağımsız doğrulama** etiketi bu denetimin kaynak karşılaştırmalarını, aritmetik kontrollerini ve sentetik çalıştırmalarını belirtir. **Öneri** etiketli maddeler ekip kararını veya ilerideki doğrulamayı gerektirir.

## Dosya envanteri

`git ls-tree -r --name-only HEAD` çıktısında 35 dosya var:

| Tür | Dosyalar |
| --- | --- |
| Doküman ve ayar (3) | `README.md`, `DATA_SUMMARY.md`, `.gitignore` |
| v2 boru hattı (2) | `make_splits_v2.py`, `density_and_longtail_v2.py` |
| Hazırlık ve önceki analiz (10) | `analysis_common.py`, `analyze_lfm.py`, `analyze_m4a_count.py`, `analyze_m4a_ts.py`, `analyze_yambda.py`, `coverage_m4a.py`, `m4a_ts_dates.py`, `make_splits.py`, `prep_m4a.py`, `split_eval.py` |
| v2 sonuçları (4) | `results_v2_density.json`, `results_v2_music4all_onion.json`, `results_v2_lfm_beyms.json`, `results_v2_yambda.json` |
| Önceki sonuçlar (12) | `results_final_split_{lfm_beyms,music4all_onion,yambda}.json`, `results_split_{lfm,m4a,yambda}.json`, `results_lfm.json`, `results_m4a_{count,coverage,dates,ts}.json`, `results_yambda.json` |
| Grafik (4) | `figures/longtail_{comparison,lfmbeyms,music4all,yambda}.png` |

Bu envanter hazırlık, split ve EDA çıktılarını kapsıyor. ALS eğitimi veya RQ metrik sonuçları bu commit envanterinde yer almıyor. PDF s. 6 da v0.2 aşamasında öneri modeli eğitimi/değerlendirmesi yapılmadığını bildiriyor.

## Split ve istatistik uygulaması

| Denetim | Uygulanmış kod ve rapor karşılaştırması |
| --- | --- |
| Kronoloji ve eşit zaman | `make_splits_v2.py:31–64` özgün satır indekslerini artan sırayla toplar, stabil `lexsort` ile kullanıcı/zaman sıralar. Eşit zaman damgası özgün girdi sırasını korur ve bir eşit zaman grubu sınırı aşabilir. Test sayısı `n // 5`, val sayısı `(n - n_test) // 10`. PDF III-D'deki yaklaşık %72/%8/%20 ve kullanıcı bazlı kronoloji ile uyumlu. Farklı kullanıcılar arasında global kronoloji sağlanmaz. |
| Olay bazlı `k=5` | `make_splits_v2.py:68–84,94–100` eğitim maskesinde kullanıcı ve parça için olayları sayar, ikisi de eşiği karşılayana dek filtreyi yineler. Tekrar dinlemeler ayrı olaylardır. PDF III-D ve SPEC §4 ile uyumlu. |
| Warm temizleme ve final fit | `make_splits_v2.py:87–113` val/test için filtreli train kataloğunu kullanır. `trainval` ham train ve val (`lab <= 1`) üzerinden yeniden `k=5` uygular ve `test_final` bu katalogla temizlenir. PDF III-D birleşim ve yeniden filtrelemeyi bildiriyor. Ham havuz ayrıntısı SPEC §4 ve kodda açık. |
| Seyreklik ve long-tail | `density_and_longtail_v2.py:14–43` trainval/test_final için benzersiz kullanıcı-parça çiftlerini batch içinde ve batch'ler arasında tekilleştirir. Payda her split'in aktif kullanıcı × parça sayısıdır. `46–64` long-tail eğrilerini filtreli train olay sayısından üretir. Table I seyreklik sütunu trainval'e aittir. |
| Üretim denetimi boşlukları | `make_splits_v2.py:124–142` Parquet'e yalnızca kullanıcı, parça ve zaman yazar ve satır sayısını kontrol eder. Aynı üçlüye sahip olayların kimliğini ve kaynak tie sırasını çıktıdan tekil olarak kanıtlamak için olay ID'si veya kaynak sırası manifesti gerekir. Ayrıklık her protokol grubunda ayrı kontrol edilmeli: train/val/test ve trainval/test_final. `109` boş fit'te, density `37–42` boş girdide hata verebilir. Paketlenmiş çift anahtarı ayrıca parça ID'sinin negatif olmamasına dayanır. |

**Bağımsız doğrulama:** Mevcut NumPy split fonksiyonları AST ile ayrıştırılarak sentetik olaylarda çalıştırıldı. 13 olaylık örnekte beklenen sıralı olay indeksleri train `4..9`, val boş, test `[12]`, trainval `0..10` ve test_final `[11,12]` olarak eşleşti. Bu örnek eşit zaman sırasını, tekrar olay sayımını ve final katalogla warm üyeliğinin değiştiğini gösterdi. Ayrı 10 olaylık örnekte iteratif eleme `1,4,0` olay çıkardı. İki sentetik batch'te 5 olay ve 3 benzersiz çift, 2 × 2 katalog için %75 yoğunluk ve %25 seyreklik verdi. Ham veri ve üretim Parquet'leri bu çalıştırmalara dahil edilmedi.

## Table I ve LFM warm oranları

**Bağımsız doğrulama:** PDF s. 5 Table I değerleri, SPEC §3, üç `results_v2_<dataset>.json` ve `results_v2_density.json` ile karşılaştırıldı. `100 × (1 − unique_pairs / (users × items))` formülü JSON değerlerinden yeniden hesaplandı. Aşağıdaki sayılar **bildirilen test** artefaktlarından gelir.

| Veri seti | Trainval kullanıcı | Trainval parça | Trainval olay | Test_final olay | Trainval benzersiz çift | Seyreklik |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Music4All-Onion | 116,322 | 56,387 | 202,427,348 | 50,537,415 | 41,706,397 | %99,36 |
| LFM-BeyMS | 4,148 | 393,374 | 12,316,779 | 2,786,237 | 3,698,454 | %99,77 |
| Yambda-50M | 9,232 | 311,822 | 36,385,671 | 8,847,758 | 10,510,120 | %99,63 |

LFM warm temizleme oranları val `203620/1333331` (%15,27), test `629417/3335815` (%18,87), test_final `549578/3335815` (%16,48). PDF'deki tek ondalıklı yüzdelerle eşleşiyor. Trainval olay sayıları filtreli train ve val toplamını sırasıyla 10.978, 159.336 ve 110.064 olay aşıyor. Bu sayılar yeniden filtrelemeyle uyumlu. Gerçek olay üyeliği, tie sırası ve Parquet satırları için veri düzeyinde doğrulama gerekiyor.

## Açık bulgular ve T-006

- **Music4All epoch kaydı.** PDF s. 3–4 tarihi yazarken tek 1970 olayını tarih aralığının dışında tutuyor. `results_m4a_dates.json:2–12` bir `1970-01-01 01:00:36` olayı ve bu tarih hariç minimum `2005-02-14 01:07:46` bildiriyor. `m4a_ts_dates.py:12–29` tanılama yapıyor. `prep_m4a.py:13–20` ve v2 split kodunda açık bir epoch elemesi yok. PDF ve v2 JSON'un ham olay sayısı 252.984.396. Olayın train/fit Parquet'inde kaldığı ham satır ve split çıktısıyla ayrıca kontrol edilmeli.
- **LFM 681 kaydı.** PDF s. 4, 1.084.922 parçanın 681'inde kısmi akustik eksiklik bildiriyor. `analyze_lfm.py:17–29` parça kimliklerinin kesişimini, `results_lfm.json:55–61` bütün 1.084.922 kimliğin tabloda temsil edildiğini bildiriyor. Özellik hücreleri bu kodda kontrol edilmiyor. **Öneri:** Ham TSV ve fit kataloğu eşleştirilsin. Kimlik yokluğu, kısmi/tam özellik eksikliği, sonlu olmayan değerler ve yinelenen anahtarlar ayrı sayılsın. 681 iddiası ve fit kataloğundaki etkisi açık.
- **Deney kapsamı ve parametreler.** PDF III-B her iki ana veri setini bütün RQ'lara dahil ediyor. Önceki kapsam LFM RQ4'ü dışarıda bırakıyordu. **Öneri:** T-006'da ekip LFM RQ4 kapsamını, `τ_u` için Kendall varyantı/tie/fallback'i, `τ_u` ve `H_u` grup eşiklerini, CF/pop normalizasyonunu, RQ3 profil ağırlığı/ölçekleme/eksik özellik fallback'ini, RQ4 `δ` kotası ve birleştirme kuralını kilitlesin. Aday kümeleri, boş ground truth, deterministik eşit skor sırası, seed, eşit val tuning bütçesi ve ızgara da T-005 taslağıyla birlikte karara bağlansın.
- **Doğrulama bağımlılıkları.** Ham veri ve split Parquet yolları, kaynak sıra/olay ID bilgisi ve güncel v0.3 duyurusu bekleniyor. T-007 bu girdilerle fit kataloğu üyeliğini, ayrıklığı, kronolojiyi ve sayıları denetleyebilir. PDF s. 2 metin bozulması ve LFM konsept/sürüm DOI ayrımı rapor düzenleme listesinde kalır.
