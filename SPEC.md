# Proje Spesifikasyonu (SPEC.md)

> **Durum:** `I2RS_v0.2.pdf` (8 Aralık 2026 teslimi) ve `I2RS_Project_Continuation.md` (9 Aralık 2026) temel alınarak oluşturuldu; **P0 (`T-004`–`T-008`) tamamlandı** ve deney protokolü `FROZEN_T006_20261209` (`configs/experiment_v03.yaml`) ile kilitlendi. Aşağıdaki v2 veri/split sayıları teslim edilen v0.2 raporundan aktarılan `bildirilen` değerlerdir; yerel Parquet doğrulaması için yalnızca §6.3 ve §6.4 (`[PENDING_MERVE_VERIFY]`) açıktır.

## 1. Proje Kimliği ve Hedef
- **Proje Başlığı:** *Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*
- **Ders / Grup:** I2RS 2627F — Group A (Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman)
- **Son Teslim Edilen Kilometre Taşı:** v0.2 (8 Aralık 2026 — Section I–III)
- **Hedef Kilometre Taşı:** **v0.3 (15 Aralık 2026)** — *Section IV Experimental Setup & Preliminary Results* + *Section V Discussion*
- **Temel Motivasyon:** Dinleme sayısı (`play count`) açık bir beğeni (`explicit rating`) değildir; dinlenmemiş bir parça kesin negatif tercih anlamına gelmez. Tekrar dinleme sıklığı, kullanıcının mainstream ile uyumu (`mainstreaminess`), sanatçı çeşitliliği (`diversity`) ve müzikal içerik sinyalleri ayrı bilgi taşır. Amaç yeni bir algoritma icat etmek değil, mevcut yaklaşımları ortak bir deney çerçevesinde çoklu veri setlerinde sistematik olarak karşılaştırmaktır.

## 2. Araştırma Soruları (Submitted v0.2 — İngilizce Aslı)
- **RQ1.** How does frequency weighting affect Top-K recommendation quality?
- **RQ2.** How does taste-aware ranking affect accuracy and popularity alignment for users with different diversity and mainstreaminess profiles?
- **RQ3.** What additional benefit do musical content features provide over collaborative filtering, and how consistent are the findings across datasets?
- **RQ4.** How does retaining frequently replayed tracks, rather than recommending exclusively novel items, affect offline Top-K recommendation accuracy and novelty?

### Veri Seti × Araştırma Sorusu Kapsamı
| Dataset | RQ1 | RQ2 | RQ3 | RQ4 | Demo |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Music4All-Onion** | yes | yes | yes | yes | yes |
| **LFM-BeyMS** | yes | yes | conditional on usable acoustic features | **yes (`FROZEN_T006_20261209`)** | no |
| **Yambda-50M** | yes | no | no | yes | no |

- *Not:* İki Last.fm türevi veri seti (`Music4All-Onion` ve `LFM-BeyMS`) aynı platformun farklı örnekleme dönemleridir; tam bağımsız platform örnekleri olarak yorumlanmaz. Kullanıcı kimlikleri veri setleri arasında birleştirilmez. `Yambda-50M` yalnızca dinleme (`listens`) verisi ile sınırlı genelleme testi içindir (completion/reactions çekirdek deney değildir).

## 3. Veri Setleri ve Bildirilen v2 İstatistikleri (`bildirilen`)
### Kaynak ve Lisans Özeti
| Dataset | Kaynak / Lisans | Tarih / Zaman Aralığı | Notlar |
| :--- | :--- | :--- | :--- |
| **Music4All-Onion** | Zenodo v2 (`10.5281/zenodo.15394646`), CC BY 4.0 | 2005-02-14 .. 2020-03-20 | 109,269 katalog parçası; 56,512 etkileşim parçası; 1970-01-01 anomalisi durumu `P0`'da doğrulanacak. |
| **LFM-BeyMS** | Zenodo (`10.5281/zenodo.3784764` PDF / `3784765` sürüm DOI), CC BY 4.0 | 2005-02-14 .. 2014-09-01 UTC | 11 Spotify-benzeri akustik özellik (`acoustic_features`); tür etiketleri %15.43 kapsamda olduğu için içerik deneyleri akustik özelliklere dayanır. |
| **Yambda-50M** | Hugging Face (`yandex/yambda`, `flat/50m/listens.parquet`), Apache-2.0 | Göreli saniye (5-sn çözünürlük, 0–26M sn, ~300.9 gün) | Yalnızca `listens` dosyası; içerik embedding'leri RQ3 kapsamı dışındadır. |

### Bildirilen v0.2 Final Fit Kataloğu (`I2RS_v0.2.pdf` Table I — `bildirilen`)
| Dataset | Users | Items | Trainval rows | Test_final rows | Sparsity (trainval, unique-pair) |
| :--- | ---: | ---: | ---: | ---: | ---: |
| **Music4All-Onion** | 116,322 | 56,387 | 202,427,348 | 50,537,415 | 99.36% |
| **LFM-BeyMS** | 4,148 | 393,374 | 12,316,779 | 2,786,237 | 99.77% |
| **Yambda-50M** | 9,232 | 311,822 | 36,385,671 | 8,847,758 | 99.63% |

## 4. Mevcut Metodoloji (`I2RS_v0.2.pdf` Source of Truth)
1. **Kullanıcı Bazlı Zamansal Bölme (Per-User Temporal Split):** Her kullanıcının etkileşimleri kronolojik sıralanır; son ~%20 `test`, kalan %80'in son ~%10'u `validation` (~72/8/20 ön-filtreleme) olur.
2. **Yalnızca Eğitimde Olay Bazlı `k=5` Filtreleme:** `train` üzerinde kullanıcı ve parça başına en az 5 dinleme olayı kalana kadar iteratif eleme uygulanır (aynı parçanın 5 kez dinlenmesi kullanıcı eşiğini sağlar; tekrar dinlemeler tekilleştirilmez).
3. **Soğuk Kayıt Temizliği:** Filtrelenmiş `train` kataloğunda yer almayan kullanıcı/parçalar `validation` ve `test`'ten çıkarılır.
4. **Final Yeniden Eğitim (`trainval` / `test_final`):** Hiperparametreler yalnızca `train`/`validation` ile seçildikten sonra ham `train + validation` havuzu birleştirilip üzerinde yeniden `k=5` filtresi çalıştırılır (hazır filtrelenmiş kümeler doğrudan birleştirilmez) ve `test_final` bu `trainval` kataloğuna göre temizlenir.
5. **Bilinen Metodolojik Sınırlamalar (Raporda Açıklanan):**
   - Kullanıcı bazlı bölme global kronoloji sağlamaz (bir kullanıcının eğitimi başka kullanıcının test tarihini geçebilir).
   - LFM-BeyMS üzerinde `train-only` temizleme önemli oranda `warm-start` elemesine yol açar (bildirilen: %15.3 val, %18.9 test, %16.5 test_final satırı elendi).
   - LFM-BeyMS `beyms.csv` / `ms.csv` etiketleri tam LFM-1b geçmişinden miras alınmıştır; bizim hesapladığımız `τ_u` ve `H_u` skorları ise kesinlikle yalnızca fit eğitim verisinden hesaplanır.

## 5. Modeller, Formüller ve Baseline'lar (Submitted v0.2)
- **Mekanizma (i) — Implicit ALS (RQ1):**
  - `p_ui = 1[r_ui > 0]`, `c_ui = 1 + α · f(r_ui)`
  - Üç dönüşüm: `binary` (`f(r) = 1[r > 0]`), `raw` (`f(r) = r`), `log` (`f(r) = log(1 + r)`).
  - BPR-MF yüksek maliyet nedeniyle opsiyonel ek olarak bırakılmıştır.
- **Mekanizma (ii) — Taste-Aware Ranking (RQ2):**
  - `τ_u`: Kullanıcının eğitim verisindeki sanatçı dinleme dağılımı ile global dağılım arasındaki Kendall rank korelasyonu.
  - `H_u = -Σ p_a ln p_a`: Sanatçı dağılımı üzerinden Shannon entropisi — **yalnızca alt grup analizi için**, doğrudan sıralama formülüne girmez.
  - Sıralama formülü: `score_taste(u, i) = score_CF(u, i) - λ₁ · (1 - τ_u) · pop(i)`.
- **Mekanizma (iii) — Content-Enhanced CF (RQ3):**
  - `score_hybrid(u, i) = (1 - γ) · score_CF(u, i) + γ · score_content(u, i)`
  - `score_content(u, i)`: Eğitim parçalarından oluşturulan kullanıcı içerik profili ile aday parça vektörü arasındaki kosinüs benzerliği.
- **Mekanizma (iv) — Repeat-vs-Discovery (RQ4):**
  - Eğitimde dinlenen parçalar `repeat candidate` sayılır; `δ` parametresi öneri listesinde tutulan tekrar oranını kontrol eder (sıralı oturum modeli PISA'nın basitleştirilmiş, oturum-dışı uyarlaması).
- **Mixed Hybrid (Demo ve v1.1 ölçümü):**
  - Dört bileşen çıktısı sabit `round-robin` sırasıyla (`CF -> taste -> content -> repeat/discovery`) `K` öğeye kadar birleştirilir. v1.1 kararı (2026-12-22): karma liste, tekrar içerdiği için RQ4 (`full_warm`) protokolüyle 5 seed üzerinde ölçülür (`src/mixed_hybrid_eval.py`); ayar yapılmaz.
- **Baseline'lar:** `Random`, `Popularity` (global play count), `ItemKNN`, `ALS-Binary` (RQ1 ile ortak), `Personal Frequency` (kullanıcının kendi dinleme sayısı).
- **Değerlendirme Metrikleri:** Tam katalog sıralaması (`full ranking`), `Recall@10/20` ve `NDCG@10/20`; RQ1–RQ3 için aday havuzu ve doğruluk yalnızca fit tarihinde görülmemiş sıcak parçaları kapsar, RQ4 için fit tarihinde görülen parçalar da aday ve ilgili (`relevant`) kabul edilir. RQ2 için ortalama normalize popülerlik; RQ4 için görülmemiş öneri oranı (`discovery proportion`).

## 6. Bilinen Tutarsızlıklar ve Durumları (`P0` Sonrası)
1. **LFM-BeyMS RQ4 kapsam çelişkisi — `[ÇÖZÜLDÜ / KİLİTLENDİ]`:** `configs/experiment_v03.yaml` (`FROZEN_T006_20261209`, `datasets.lfm_beyms.rqs.rq4: true`) ile LFM-BeyMS için RQ4 kapsamı `true` olarak kilitlendi ve `report/v03_REVISION_LOG.md` içine işlendi.
2. **LFM-BeyMS DOI uyuşmazlığı — `[ÇÖZÜLDÜ]`:** Konsept DOI (`10.5281/zenodo.3784764`) ve sürüm DOI (`10.5281/zenodo.3784765`) ayrımı `report/v03_IEEE_REPORT_DRAFT.tex` Section III.B ve `report/v03_REVISION_LOG.md` içinde netleştirildi.
3. **LFM akustik eksik değer sayısı — `[ÇÖZÜLDÜ / DOĞRULANDI — T-014]`:** `docs/reports/verify_lfm_beyms.json` (`8f20e26`) çıktısı tüm dosyada (`3,471,884` satır) **`3,595`** non-finite satır (`400` cutoff-fail), aktif `train`/`trainval` kataloglarında ise `160`/`181` non-finite (`13`/`18` unusable, `%99.995+` kullanılabilir) olduğunu doğruladı (`681` v0.2 PDF p.4 uyumsuzluğu kapandı).
4. **Music4All 1970-01-01 anomalisi — `[ÇÖZÜLDÜ / DOĞRULANDI — T-014]`:** `docs/reports/verify_music4all_onion.json` (`8f20e26`) çıktısı yalnızca **1** kayıt (`timestamp=3636`) olduğunu ve bunun yalnızca **`train` ve `trainval`** içinde bulunduğunu (`val`/`test`/`test_final` = `0`) doğruladı.
5. **v0.2 PDF p.2 metin bozulması — `[ÇÖZÜLDÜ]`:** Section II.C soğuk başlangıç `[8]` paragrafındaki karışık metin `report/v03_IEEE_REPORT_DRAFT.tex` içinde düzeltildi (`v03_REVISION_LOG.md` #3).
6. **Deney parametreleri (`T-005` & `T-006`) — `[KİLİTLENDİ: FROZEN_T006_20261209]`:** `score_CF`/`pop(i)` normalizasyonları, `kendall_tau_b` ve fallback, `H_u`/`τ_u` tertil eşikleri, RQ3 profil/fallback, RQ4 `floor(δ·K)` kotası, boş ground-truth politikası, deterministik tie-break, 5 seed `[42, 123, 2026, 7, 999]` ve 12 denemelik eşit tuning bütçesi `configs/experiment_v03.yaml` içinde kilitlenip `src/` altında uygulandı.

## 7. Hesaplama ve Tekrarlanabilirlik Kısıtları
- **Seyrek Matris Zorunluluğu:** `Music4All-Onion` 202M+ `trainval` olayı içerir; her zaman seyrek (`sparse CSR`) yapılar kullanılır, asla yoğun (`dense`) `users × items` matrisi oluşturulmaz.
- **Yığınlı Tam Sıralama:** Tam katalog sıralaması kullanıcı/öğe yığınları (`batch`) ve kısmi top-K seçimi ile yapılır; eğitim geçmişi maskelemesi sentetik testlerle doğrulanır.
- **Aşamalı Çalıştırma:** Sentetik birim testler -> belgelenmiş küçük pilot -> kilitli tam deney.
- **Çalıştırma Kaydı (Run Manifest):** Her deneyde Python/kütüphane sürümleri, rastgele tohumlar (`seed`), CPU/GPU/RAM, çalışma süresi, yapılandırma ve commit hash kaydedilir.

## 8. Harici Referanslar (READ-ONLY)
- Takım Kod Reposunun `MERVE` Dalı: `https://github.com/mersell/RecommenderSystem/tree/MERVE` (**STRICTLY READ-ONLY**)
- Yerel v0.2 Teslim PDF'si ve Devir Notu: Kullanıcı bilgisayarında `I2RS_v0.2.pdf` ve `I2RS_Project_Continuation.md` (bu repoya kopyalanmaz).
