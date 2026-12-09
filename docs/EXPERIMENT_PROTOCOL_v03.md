# v0.3 Deney Protokolü ve Metodolojik Spesifikasyon (`EXPERIMENT_PROTOCOL_v03.md`)

> - **Durum:** **`FROZEN_T006_20261209`** (Kullanıcı onayıyla kilitlendi; `codex_cross_checker`: `PASS`)
> - **İlişkili Yapılandırma:** [`configs/experiment_v03.yaml`](../configs/experiment_v03.yaml)
> - **Kaynak Spesifikasyon:** [`SPEC.md`](../SPEC.md) · **Görev:** `T-006` Kilitli Protokol (`2026-12-09`)

Bu belge, I2RS Group A projesinin (*Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*) **v0.3** deney aşaması için tüm açık metodolojik kararları, matematiksel tanımları, normalizasyon ve fallback kurallarını, eşit tuning bütçesini, 15 Aralık 2026 **v0.3 ders duyurusu zorunlu koşullarını**, `codex_cross_checker` denetim düzeltmelerini ve hesaplama fizibilite planını dondurulmaya (`freeze`) hazır biçimde tanımlar.

Tüm ifadelerde aşağıdaki dört durum etiketi açıkça ayrılmıştır:
- `[öneri]` — `T-006` ekip/kullanıcı onayı bekleyen protokol tasarımı veya parametre seçimi.
- `[uygulanmış kod]` — Harici salt-okunur referans repoda (`_readonly_refs/RecommenderSystem_MERVE`) veya upstream `implicit` v0.7.2 kaynağında doğrudan incelenmiş mevcut kod davranışı.
- `[bildirilen test]` — `I2RS_v0.2.pdf`, `DATA_SUMMARY.md` ve `results_*.json` dosyalarından aktarılan, bu oturumda ham veri üzerinde yeniden çalıştırılmamış istatistikler.
- `[bağımsız doğrulama]` — Bu oturumda doğrudan dosya/JSON/kod incelemesi ile doğrulanmış şema ve tutarlılık bulguları (henüz `src/` altında çalıştırılmış model veya metrik kodu yoktur).

---

## 1. Kapsam, Veri Setleri ve Geçerli `v2` Split Şeması

### 1.1 Veri Seti × Araştırma Sorusu Kapsam Matrisi
`SPEC.md` temel alınarak ve `T-006` için LFM-BeyMS RQ4 çelişkisi tek yetkili YAML bayrağıyla (`datasets.lfm_beyms.rqs.rq4`) netleştirilerek önerilen kapsam (`[öneri]`):

| Veri Seti | RQ1 (Frequency ALS) | RQ2 (Taste-Aware) | RQ3 (Content CF) | RQ4 (Repeat vs Discovery) | Demo (Mixed Hybrid) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Music4All-Onion** | Evet | Evet | Evet | Evet | Evet |
| **LFM-BeyMS** | Evet | Evet | Koşullu (11 akustik özellik) | **Evet (`[öneri]` — `datasets.lfm_beyms.rqs.rq4`)** | Hayır |
| **Yambda-50M (`listens`)** | Evet | Hayır | Hayır | Evet | Hayır |

> **T-006 Scope Kararı (`datasets.lfm_beyms.rqs.rq4`):** `I2RS_v0.2.pdf` Section III-B her iki ana veri setinin tüm RQ'ları kapsadığını belirtirken önceki notlarda LFM-BeyMS RQ4 kapsam dışı bırakılmıştı. `make_splits_v2.py` LFM-BeyMS için tekrar dinlemeleri tekilleştirmeden koruduğundan (`[uygulanmış kod]`) ve LFM-BeyMS görece küçük (4.148 kullanıcı) olduğundan, tek yetkili bayrak **`datasets.lfm_beyms.rqs.rq4: true`** varsayılan olarak önerilmektedir (`[öneri]`).

### 1.2 Geçerli Split Dosyaları, Arrow Sözlük Kuralı ve Fit-Only Yeniden Hesaplama (`[uygulanmış kod]` & `[bağımsız doğrulama]`)
Salt-okunur `make_splits_v2.py` ve `results_v2_*.json` incelemesiyle doğrulanmış geçerli girdi sözleşmesi:
- **Klasör ve dosya adlandırması:** `splits_v2/{train,val,test,trainval,test_final}_{music4all_onion,lfm_beyms,yambda}.parquet`
- **Yasaklı eski dosyalar:** `make_splits.py`, `split_eval.py`, `splits/*`, `results_split_*.json` ve `results_final_split_*.json` **kesinlikle kullanılmaz** (split öncesi `k=5` nedeniyle test sızıntısı içerir — `DATA_SUMMARY.md` §3).
- **Parquet şeması ve Arrow `dictionary` decode kuralı:**
  - `user_id`: `int64` (ham kullanıcı kimliği; ardışık `0..U-1` değildir).
  - `item_id`: `music4all_onion` için Arrow `dictionary<int32, string>` (`track_id`), `lfm_beyms` ve `yambda` için `int64`.
  - **Zorunlu Katalog Kuralı (`[öneri]`):** `music4all_onion` için fit kataloğu ($\mathcal{I}_{\text{fit}}$) kesinlikle Arrow sözlüğünün global değer tablosundan (`dictionary.to_pylist()`) değil, **aktif fit satırlarında gerçekten geçen decode edilmiş `item_id` değerlerinden** oluşturulur.
  - `timestamp`: `int64` (`music4all_onion`: naive epoch saniye; `lfm_beyms`: Unix UTC saniye; `yambda`: göreli 5 saniyelik birim).
- **Olay bazlı yapı:** Satırlar tekil dinleme olaylarıdır (**deduplication yapılmaz**), her kullanıcı içinde `(timestamp, orijinal dosya sırası)` düzeninde sıralıdır.
- **Fit-Only Yeniden Hesaplama ve Sızıntısızlık Kuralları:**
  1. **Hiperparametre Seçimi (`train -> val`):** Yalnızca `train` üzerinde eğit, `val` üzerinde değerlendir (`selection_metric = NDCG@10`).
  2. **Final Eğitim ve Değerlendirme (`trainval -> test_final`):** En iyi hiperparametrelerle `trainval` (ham `train + val` üzerinde yeniden `k=5` filtrelenmiş küme) üzerinde eğit ve **`test_final` üzerinde yalnızca bir kez (`single-shot`)** ölç.
  3. **Sıfırdan Yeniden Üretim Zorunluluğu (`[öneri]`):** Kullanıcı/öğe ardışık indeksleri, sanatçı evreni ve istatistikleri ($\tau_u$, $H_u$), üçtebirlik alt grup eşikleri ($Q_{33.3}, Q_{66.7}$), popülerlik istatistikleri ($\text{pop}(i), p_{\text{fit}}(i)$) ve içerik ölçekleyicileri (`StandardScaler`, ortalama doldurma değerleri) **`train -> val` için yalnızca `train`'den**, **`trainval -> test_final` için ise `trainval`'dan sıfırdan yeniden hesaplanır**.
  4. `test` ve `test_final` üzerinde kesinlikle hiperparametre seçimi, normalizasyon istatistiği hesabı veya erken durdurma (`early stopping`) yapılmaz.

### 1.3 Bildirilen `splits_v2` İstatistikleri (`[bildirilen test]`) ve `T-007` Doğrulama Kapısı
`results_v2_*.json` ve `results_v2_density.json` dosyalarından aktarılan değerler:

| Veri Seti | `train` (Satır / User / Item) | `val` (Satır / User / Item) | `trainval` (Satır / User / Item / Tekil Çift) | `test_final` (Satır / User / Item / Tekil Çift) |
| :--- | ---: | ---: | ---: | ---: |
| **Music4All-Onion** | 182.235.112 / 116.322 / 55.870 | 20.181.258 / 113.530 / 55.815 | 202.427.348 / 116.322 / 56.387 / 41.706.397 | 50.537.415 / 116.322 / 56.375 / 16.954.113 |
| **LFM-BeyMS** | 11.027.732 / 4.148 / 368.576 | 1.129.711 / 4.144 / 220.534 | 12.316.779 / 4.148 / 393.374 / 3.698.454 | 2.786.237 / 4.147 / 298.004 / 1.275.423 |
| **Yambda-50M** | 32.707.993 / 9.230 / 294.637 | 3.567.614 / 9.182 / 206.258 | 36.385.671 / 9.232 / 311.822 / 10.510.120 | 8.847.758 / 9.211 / 252.088 / 4.138.634 |

- **`T-007` Fiziksel Parquet ve Akustik Kapı Gereksinimi (`[öneri]`):** Yerel `splits_v2/*.parquet` dosyaları mevcut çalışma ağacında bulunmadığından, `T-007` split denetleyicisi çalıştırıldığında şu maddeler fiziksel olarak doğrulanacaktır: (i) 5 Parquet dosyasının okunabilirliği ve şema/satır sayısı tutarlılığı, (ii) timestamp eşitliği ve kaynak sıra politikası, (iii) Music4All 1970-01-01 kaydının yalnızca `train`/`trainval` üyeliği, (iv) LFM-BeyMS akustik dosyasında ham, `train` ve `trainval` katalogları için `null`, geçersiz değer, yinelenen ID ve eşleşmeyen ID sayılarının ayrı raporlanması (PDF'deki `681` vs tam TSV'deki `3.595` satır farkının kapatılması).

---

## 2. Değerlendirme Protokolü: Aday Havuzları, İlgililik ve Sıralama Kuralları (`[öneri]`)

### 2.1 Kanonik İç İndeksleme
- Aktif eğitim bölmesi (`train` veya `trainval`) satırlarında geçen tekil `user_id` değerleri artan sırada $[0, |\mathcal{U}_{\text{fit}}|-1]$ ve decode edilmiş tekil `item_id` değerleri kanonik artan sırada ($[0, |\mathcal{I}_{\text{fit}}|-1]$; `music4all_onion` için alfabetik string, diğerleri için sayısal `int64`) eşlenir.
- Bu eşleme sayesinde iç indeks sırası (`0..I_fit-1`), deterministik tie-break kuralı olan **`item_id` artan sırası** ile birebir örtüşür.

### 2.2 Aday Kümeleri ($\mathcal{C}_u$) ve İlgililik ($\mathcal{G}_u$) Kuralları
Her kullanıcı $u \in \mathcal{U}_{\text{fit}}$ için:
- $\mathcal{I}_{\text{fit}}$: Aktif fit bölmesindeki tüm öğelerin kataloğu.
- $\mathcal{I}_u^{\text{fit}}$: Kullanıcı $u$'nun aktif fit bölmesinde dinlediği tekil öğeler kümesi.
- $\mathcal{I}_u^{\text{eval}}$: Kullanıcı $u$'nun değerlendirme bölmesinde (`val` veya `test_final`) dinlediği tekil öğeler kümesi (ikili ilgililik; olay sayısı tekrar sayılmaz).

İki değerlendirme rejimi uygulanır:

1. **RQ1 – RQ3 (Discovery-Oriented Full-Catalog Evaluation):**
   - **Aday Havuzu:** $\mathcal{C}_u^{\text{disc}} = \mathcal{I}_{\text{fit}} \setminus \mathcal{I}_u^{\text{fit}}$ (fit geçmişindeki tüm öğeler skor vektöründe $-\infty$ ile maskelenir).
   - **İlgililik (Ground Truth):** $\mathcal{G}_u^{\text{disc}} = \mathcal{I}_u^{\text{eval}} \setminus \mathcal{I}_u^{\text{fit}}$.
   - *Gerekçe:* Fit geçmişi aday havuzundan maskelenirken aynı öğelerin $\mathcal{G}_u$ içinde bırakılması ulaşılması imkânsız öğeler yüzünden Recall tavanını yapay biçimde düşürür; keşif değerlendirmesinde hem aday havuzu hem doğruluk kümesi yalnızca fit tarihinde görülmemiş sıcak öğeleri içerir.

2. **RQ4 (Full Warm Catalogue — Repeat-vs-Discovery Evaluation):**
   - **Aday Havuzu:** $\mathcal{C}_u^{\text{full}} = \mathcal{I}_{\text{fit}}$ (hiçbir öğe maskelenmez). Havuz iki ayrık alt kümeye bölünür:
     - Repeat havuzu: $\mathcal{R}_u = \mathcal{I}_u^{\text{fit}}$
     - Discovery havuzu: $\mathcal{D}_u = \mathcal{I}_{\text{fit}} \setminus \mathcal{I}_u^{\text{fit}}$
   - **İlgililik (Ground Truth):** $\mathcal{G}_u^{\text{full}} = \mathcal{I}_u^{\text{eval}}$ (fit geçmişinde görülen tekrar dinlenen öğeler dahil tüm sıcak değerlendirme öğeleri).

### 2.3 Boş Ground-Truth Kullanıcı Politikası, Kısa Listeler ve Tie-Break
- **Boş Ground-Truth ($|\mathcal{G}_u| = 0$) Politikası:**
  - Bir kullanıcı `val`/`test_final` dosyasında hiç satıra sahip olmayabilir (örn. Music4All `val`'da 116.322 fit kullanıcının 2.792'si yoktur) veya RQ1–RQ3'te `eval` satırlarının tamamı zaten $\mathcal{I}_u^{\text{fit}}$ içinde yer aldığı için $\mathcal{G}_u^{\text{disc}} = \emptyset$ olabilir.
  - Bu kullanıcılar (`|G_u| == 0`) Recall/NDCG paydası tanımsız olduğundan değerlendirme ortalaması ($\mathcal{U}_{\text{eval}} = \{u \in \mathcal{U}_{\text{fit}} : |\mathcal{G}_u| > 0\}$) **dışında tutulur**; ancak `fit_users`, `eval_raw_users`, `N_users` (`eval_active_users = |U_eval|`) ve `excluded_empty_gt_users` sayıları her raporlanan metriğin yanında ve run manifest dosyasında zorunlu olarak bildirilir.
- **Kısa Liste (Short-List) Kuralı:**
  - Eğer $|\mathcal{C}_u| < K$ ise mevcut tüm $|\mathcal{C}_u|$ öğe döndürülür (yapay doldurma/padding yapılmaz); `IDCG@K` her zaman $\min(|\mathcal{G}_u|, K)$ üzerinden hesaplanır.
- **Deterministik Tie-Breaking:**
  - Top-K seçicisi **önce** uygun olmayan öğeleri (`is_eligible == False`, örn. RQ1–RQ3'te $\mathcal{I}_u^{\text{fit}}$ geçmişi) kesin olarak maskeler/dışlar; aday havuzu dışındaki hiçbir öğe sınır/tie-break yarışına sokulmaz.
  - Genel sıralama anahtarı (uygun adaylar $\mathcal{C}_u$ içinde): tahmin skoru **azalan** (`score` descending), eşitlikte kanonik **`item_id` artan** (`canonical_item_id` ascending).
  - RQ3 `gamma = 1.0` (saf içerik baseline'ı) için uygun adaylar içinde geçerli içerik önceliğini garanti eden iki katmanlı anahtar uygulanır (bkz. §6.2).
  - Yığınlı `argpartition` kullanıldığında yalnızca uygun adaylar arasından $K$. sınır skoruna eşit tüm öğeler sınır kümesine dahil edilip `(item_id_idx, -score)` ile deterministik sıralanarak tam $O(I)$ hızda sıfır belirsizlik sağlanır.

---

## 3. Çevrimdışı Metrikler: Doğruluk ve Zorunlu Beyond-Accuracy Özellikleri (`[öneri]`)

Kesim noktaları $K \in \{10, 20\}$ olarak sabitlenmiştir; doğrulama (`val`) model seçimi birincil metriği **`NDCG@10`** değeridir. 15 Aralık 2026 v0.3 duyurusu gereği, raporlanan **her metrik ortalaması** için:
- kesim noktası (`K=10`, `K=20`),
- sıralama rejimi (`full_catalog_batched`),
- ortalama yöntemi ($\mathcal{U}_{\text{eval}}$ üzerinde `macro-average`),
- kesin kullanıcı sayısı (**`N_users = |U_eval|`**),
- final değerlendirmede 5 tohum üzerinden **`mean ± std`** (hem tablolarda hem grafiklerde hata çubuğu / varyasyon olarak) zorunlu olarak raporlanır.

### 3.1 Doğruluk Metrikleri (RQ1–RQ4)
Kullanıcı $u \in \mathcal{U}_{\text{eval}}$ için öneri listesi $\hat{L}_u^{(K)} = (\hat{i}_1, \dots, \hat{i}_{m})$, $m = \min(K, |\mathcal{C}_u|)$ olmak üzere:

$$\text{Recall@}K(u) = \frac{|\hat{L}_u^{(K)} \cap \mathcal{G}_u|}{|\mathcal{G}_u|}$$

$$\text{DCG@}K(u) = \sum_{j=1}^{m} \frac{\mathbb{I}[\hat{i}_j \in \mathcal{G}_u]}{\log_2(j + 1)}, \qquad \text{IDCG@}K(u) = \sum_{j=1}^{\min(|\mathcal{G}_u|, K)} \frac{1}{\log_2(j + 1)}, \qquad \text{NDCG@}K(u) = \frac{\text{DCG@}K(u)}{\text{IDCG@}K(u)}$$

### 3.2 Standart Beyond-Accuracy Özellikleri (Tüm Modellerde Tekdüze Zorunlu)
15 Aralık 2026 v0.3 duyurusunun *"en az iki beyond-accuracy özelliği"* şartını aşacak biçimde, **tüm modeller ve tüm araştırma soruları (RQ1–RQ4) için tekdüze olarak şu 3 standart beyond-accuracy metriği** hesaplanır:

1. **Ortalama Normalize Popülerlik (`AvgNormPop@K` — Popularity Bias / Alignment):**
   $$\text{AvgNormPop@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{1}{|\hat{L}_u^{(K)}|} \sum_{i \in \hat{L}_u^{(K)}} \text{pop}(i)$$
   Burada $\text{pop}(i) \in [0, 1]$, Bölüm 5.2'de tanımlanan fit-only log tekil-dinleyici popülerliğidir.
2. **Katalog Kapsama (`CatalogCoverage@K` — Aggregate Diversity):**
   $$\text{CatalogCoverage@}K = \frac{\left|\bigcup_{u \in \mathcal{U}_{\text{eval}}} \hat{L}_u^{(K)}\right|}{|\mathcal{I}_{\text{fit}}|}$$
3. **Popülerlik Tabanlı Öz-Bilgi Yeniliği (`SelfInfoNovelty@K` — Unexpectedness / Novelty):**
   $$\text{SelfInfoNovelty@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{1}{|\hat{L}_u^{(K)}|} \sum_{i \in \hat{L}_u^{(K)}} -\log_2\big(p_{\text{fit}}(i)\big), \qquad p_{\text{fit}}(i) = \frac{\max(1, n_i^{\text{users}})}{|\mathcal{U}_{\text{fit}}|}$$
   Burada $n_i^{\text{users}}$, aktif fit bölmesinde öğe $i$'yi en az bir kez dinleyen tekil kullanıcı sayısıdır.

### 3.3 RQ'ya Özgü Ek Metrikler
- **RQ2 Alt Grup Kırılımı:** $H_u$ ve $\tau_u$ üçtebirlik dilimlerine (`Low`, `Medium`, `High`) göre ayrı ayrı `Recall@10/20`, `NDCG@10/20` ve 3 beyond-accuracy metriği (her alt grubun kendi `N_users` sayısı ile).
- **RQ4 Keşif Oranı (`DiscoveryProp@K`, birincil RQ4 yenilik metriği):**
  $$\text{DiscoveryProp@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{|\hat{L}_u^{(K)} \cap \mathcal{D}_u|}{|\hat{L}_u^{(K)}|} = 1 - \text{RepeatProp@}K$$

---

## 4. RQ1: Implicit ALS, Frekans Ağırlıklandırma ve Baseline Modeller (`[öneri]`)

### 4.1 Seyrek Etkileşim Matrisi ve Güven Ağırlığı (`Confidence`)
Aktif fit bölmesindeki olay satırları tekil $(u, i)$ çiftlerine toplanarak ham dinleme sayısı $r_{ui} \in \mathbb{Z}_{\ge 1}$ elde edilir ve `float32` seyrek CSR matrisi $R_{\text{fit}} \in \mathbb{R}^{|\mathcal{U}_{\text{fit}}| \times |\mathcal{I}_{\text{fit}}|}$ oluşturulur.

Tercih ve güven tanımları ($p_{ui} = \mathbb{I}[r_{ui} > 0]$; gözlenmeyen çiftlerde $p_{ui}=0, c_{ui}=1$):
$$c_{ui} = 1.0 + \alpha \cdot f(r_{ui})$$

| Varyant | $f(r_{ui})$ | Açık Güven Formülü $c_{ui}$ |
| :--- | :--- | :--- |
| **`binary`** | $\mathbb{I}[r_{ui} > 0] = 1$ | $1.0 + \alpha$ |
| **`raw`** | $r_{ui}$ | $1.0 + \alpha \cdot r_{ui}$ |
| **`log`** | $\ln(1 + r_{ui})$ (`np.log1p`) | $1.0 + \alpha \cdot \ln(1 + r_{ui})$ |

### 4.2 `implicit` v0.7.2 Güven Matrisi Düzeltmesi (`[uygulanmış kod]` & `[öneri]`)
`codex_cross_checker` doğrulamasına göre upstream `implicit` v0.7.2 CPU `fit` implementasyonu (`implicit/cpu/als.py`, `_als.pyx`), verilen CSR matris değerlerini model `alpha` katsayısıyla çarpar ve **gözlenen $(u, i)$ girişlerine `+1` eklemez**; solver bu çarpılmış değeri doğrudan $c_{ui}$ olarak kullanır (gözlenmeyen çiftler CSR dışında kaldığı için örtük olarak $c_{ui}=1.0, p_{ui}=0$ kabul edilir).

**Zorunlu Protokol Kuralı:**
1. Gözlenen her $(u, i)$ ($r_{ui} > 0$) için CSR matrisine doğrudan tam güven değeri yazılır:
   $$C_{ui}^{\text{CSR}} = 1.0 + \alpha \cdot f(r_{ui}) \quad (\text{dtype}=\texttt{float32})$$
2. Gözlenmeyen çiftler CSR matrisine **eklenmez** (`implicit` solver'da $c_{ui}=1.0, p_{ui}=0$ kalır).
3. Doğrudan `implicit.cpu.als.AlternatingLeastSquares(factors=..., regularization=..., alpha=1.0, iterations=15, random_state=seed)` çağrılır (ya da genel `implicit.als.AlternatingLeastSquares` factory'si kullanılıyorsa `use_gpu=False` verilir; CPU sınıfı kurucusu `use_gpu` parametresi almadığından doğrudan CPU importu ile verilir) ve `model.fit(C_csr)` çalıştırılır (`model.alpha` kesinlikle `1.0` sabitlenir; böylece ne `+1` kaybı ne de $\alpha^2$ çift-ölçeklemesi oluşur ve CUDA olan makinelerde sessiz GPU geçişi engellenir).
4. Kullanılan `implicit` sürümü (`0.7.2`) ve `backend` (`cpu` / `gpu`) run manifest'e kaydedilir.
5. `tests/test_als.py` içinde sentetik küçük matris üzerinde, `binary`, `raw` ve `log` varyantlarının her biri için solver'ın gözlenen çiftlerde tam olarak $c_{ui} = 1.0 + \alpha \cdot f(r_{ui})$ ve gözlenmeyen çiftlerde $c_{ui} = 1.0$ kullandığını doğrulayan **zorunlu birim testi** yazılacaktır.

### 4.3 Baseline Modeller
1. **`Random`:** Her kullanıcı $u$ için `np.random.default_rng([seed, u])` üreteciyle aday havuzu $\mathcal{C}_u$ üzerinde deterministik rastgele skorlama (yoğun $U \times I$ matris oluşturulmaz; yalnızca RQ1 ve RQ4; 5 final tohumunda koşulur).
2. **`Popularity`:** Aktif fit bölmesindeki toplam global dinleme sayısına göre sıralama ($s(i) = \sum_{u \in \mathcal{U}_{\text{fit}}} r_{ui}$, eşitlikte kanonik `item_id` artan; deterministik).
3. **`ItemKNN`:** Seyrek CSR $R_{\text{fit}}$ üzerinden öğe-öğe benzerliği (`cosine` veya `bm25`; ağırlıklandırma `binary` veya `log1p`, komşuluk $k \in \{20, 50, 100\}$). Puanlama yığınlı (`batch`) seyrek çarpımla yapılır; asla tam yoğun $I \times I$ matris tutulmaz (deterministik).
4. **`ALS-Binary`:** RQ1 `binary` varyantı ile ortaktır.
5. **`Personal Frequency`:** $s(u, i) = r_{ui}$ (fit dinleme sayısı). **Yalnızca RQ4'te** çalıştırılır; çünkü RQ1–RQ3'te $\mathcal{I}_u^{\text{fit}}$ maskeli olduğu için aday havuzundaki tüm öğelerde $r_{ui}=0$ olur ve skorlama tie-break'e dejenere olur.

---

## 5. RQ2: Taste-Aware Ranking (`[öneri]`)

### 5.1 Fit-Only Sanatçı Evreni, $\tau_u$ (Mainstreaminess) ve $H_u$ (Diversity)
- **Fit-Only Sanatçı Eşleme Kuralı:**
  - Sanatçı eşlemesi ve $\mathcal{A}_{\text{fit}}$ evreni **kesinlikle held-out `val`/`test` olaylarına dayanmadan** yalnızca statik parça meta verisinden veya aktif fit olaylarından (`train` veya `trainval`) türetilir:
    - `LFM-BeyMS`: `track_id -> artist_id` sözlüğü **yalnızca aktif fit bölmesine ait olaylardan** (veya `events.csv`'nin aktif fit satırlarına filtrelenmiş halinden) çıkarılır. Eğer bir `track_id` fit olaylarında birden fazla `artist_id` ile eşleşirse en sık görülen `artist_id` (eşitlikte en küçük `artist_id`) seçilir (`multi_artist_policy`). Sanatçı eşlemesi olmayan parçaların olayları $\tau_u$ ve $H_u$ hesabından dışlanır ve `missing_artist_items` / `missing_artist_events` manifeste kaydedilir.
    - `Music4All-Onion`: `results_m4a_coverage.json` envanterinde sanatçı sütunu içeren tablo görülmediği için `T-006` aşamasında Zenodo (`10.5281/zenodo.15394646`) statik parça-sanatçı meta dosyasının (ör. `id_information.tsv.bz2`) yerel varlığı veya indirilmesi doğrulanmalıdır.
- **Kendall's $\tau_u$ Tanımı ve Fallback:**
  - Kullanıcı $u$'nun fit sanatçı dinleme vektörü $\mathbf{c}_u \in \mathbb{Z}_{\ge 0}^{|\mathcal{A}_{\text{fit}}|}$ ve global fit sanatçı dinleme vektörü $\mathbf{C}_{\text{global}} = \sum_{u \in \mathcal{U}_{\text{fit}}} \mathbf{c}_u$ tanımlanır (dinlenmemiş fit sanatçılar $c_{u,a} = 0$ alır).
  - Eşitlikleri (`ties`, özellikle $c_{u,a}=0$ bloğu) düzgün normalize etmek için **Kendall's $\tau_b$** (`scipy.stats.kendalltau(..., variant='b')` ile eşdeğer $O(|\mathcal{A}_u| \log |\mathcal{A}_u|)$ seyrek-bağ hesaplaması; sentetik testle doğrulanır) kullanılır.
  - **Tanımsız $\tau_u$ Fallback:** $\mathbf{c}_u$ varyansı sıfırsa (`NaN`) $\tau_u = 0.0$ atanır; geçerli değerler $[-1.0, 1.0]$ aralığında kırpılır.
- **Shannon Entropisi ($H_u$) ve Alt Grup Eşikleri:**
  - $p_{u,a} = c_{u,a} / \sum_{a' \in \mathcal{A}_u} c_{u,a'}$ olmak üzere $H_u = -\sum_{a \in \mathcal{A}_u} p_{u,a} \ln(p_{u,a})$.
  - $H_u$ sıralama formülüne **girmez**; yalnızca kullanıcıları alt gruplara ayırmak içindir.
  - **Fit-only üçtebirlik yüzdelikler (`tertiles`: $Q_{33.3}$, $Q_{66.7}$):** Her fit aşamasında (`train` ve `trainval` için ayrı ayrı) aktif fit kullanıcıları üzerinden yeniden hesaplanır (`Low`, `Medium`, `High`).
- **LFM-BeyMS `beyms.csv` / `ms.csv` Karşılaştırma Notu:**
  - `beyms.csv` (2.074) ve `ms.csv` (2.074) etiketleri tam LFM-1b geçmişinden miras alındığı için (`SPEC.md` §4.5) eğitim, tuning veya birincil sıralamada **asla kullanılmaz**; yalnızca `test_final` raporunda ikincil tanımlayıcı uyum tablosu olarak sunulabilir.

### 5.2 Skor Normalizasyonu ve Sıralama Formülü
RQ1'de `val` üzerinde en yüksek `NDCG@10` değerini veren Implicit ALS modeli (5 final tohumunun her biri üzerinden ayrı ayrı değerlendirilerek `mean ± std` üretilir) taban CF puanlayıcısıdır ($\text{score}_{\text{CF}}(u, i) = \mathbf{x}_u^\top \mathbf{y}_i$):

1. **$\text{score}_{\text{CF}}(u, i)$ Normalizasyonu:** Kullanıcı $u$'nun aday havuzu $\mathcal{C}_u$ üzerinde **kullanıcı-bazlı min-max normalizasyon**:
   $$\widetilde{\text{score}}_{\text{CF}}(u, i) = \frac{\text{score}_{\text{CF}}(u, i) - \min_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j)}{\max_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j) - \min_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j)}$$
   **Sıfır-Payda Koruması:** Eğer $\max - \min < 10^{-12}$ (veya $|\mathcal{C}_u| \le 1$) ise $\widetilde{\text{score}}_{\text{CF}}(u, i) = 0.0$ atanır.
2. **$\text{pop}(i)$ Normalizasyonu:** Yalnızca aktif fit bölmesindeki tekil dinleyici sayısı $n_i^{\text{users}}$ üzerinden **global log-tekil-dinleyici min-max normalizasyonu**:
   $$\text{pop}(i) = \frac{\ln(1 + n_i^{\text{users}}) - \min_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}})}{\max_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}}) - \min_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}})} \in [0, 1]$$
   **Sıfır-Payda Koruması:** Eğer $\max - \min < 10^{-12}$ (veya $|\mathcal{I}_{\text{fit}}| \le 1$) ise tüm öğeler için $\text{pop}(i) = 0.0$ atanır.
3. **Taste-Aware Sıralama Formülü:**
   $$\text{score}_{\text{taste}}(u, i) = \widetilde{\text{score}}_{\text{CF}}(u, i) - \lambda_1 \cdot (1 - \tau_u) \cdot \text{pop}(i), \qquad \lambda_1 \in \{0.0, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0\}$$

---

## 6. RQ3: Content-Enhanced CF (`[öneri]`)

### 6.1 Blok-Ayrışımlı Fit-Only Ön İşleme
Yoğun akustik özellik blokları ile seyrek TF-IDF blokları ayrı ön işleme hatlarından geçirilir:
1. **Yoğun Akustik Bloklar** (`LFM-BeyMS`: 11 Spotify akustik özellik; `Music4All-Onion`: `id_musicnn` [50d] ve `id_mfcc_stats` [104d]):
   - Ortalama ve standart sapma **yalnızca aktif fit kataloğundaki ($\mathcal{I}_{\text{fit}}$)** geçerli öğeler üzerinde fit-only `StandardScaler` ile hesaplanır (`std < 1e-12` için `1.0` koruması).
   - Bir öğenin bloktaki eksik özellik oranı **`< 0.5`** (`missing_ratio < 0.5`) ise fit-only sütun ortalaması (ölçekleme sonrası `0.0`) ile doldurulur; **`>= 0.5`** ise veya eşleme yoksa öğe `has_content[i] = False` işaretlenir.
   - Her yoğun blok ayrı ayrı **blok-bazlı L2 normalize** edilir.
2. **Seyrek TF-IDF Blokları** (`Music4All-Onion`: `id_genres_tf-idf` [685d]; `id_tags_tf-idf` %80,67 kapsaması nedeniyle dışlanır):
   - Seyrekliği korumak için `StandardScaler` uygulanmaz; satır-bazlı L2 normalizasyon (ve blok-bazlı L2 normalizasyon) uygulanır.
3. **Birleştirme ve Nihai Vektör:** Bloklar birleştirildikten sonra nihai parça vektörü $\mathbf{v}_i$ tekrar L2-normalize edilir (`||v_i||_2 < 1e-12` ise `has_content[i] = False`). Tüm istatistikler `train -> val` ve `trainval -> test_final` için sıfırdan yeniden hesaplanır.

### 6.2 Kullanıcı İçerik Profili, Hibrit Formül ve İki Katmanlı Sıralama Anahtarı
- **Kullanıcı Profili ($\mathbf{p}_u$):** Fit geçmişinde `has_content[i] == True` olan parçalar üzerinden **log dinleme sayısı ağırlıklı** ortalama:
  $$\tilde{\mathbf{p}}_u = \sum_{i \in \mathcal{I}_u^{\text{fit}}, \, \text{valid}(i)} \ln(1 + r_{ui}) \, \mathbf{v}_i, \qquad \mathbf{p}_u = \frac{\tilde{\mathbf{p}}_u}{\|\tilde{\mathbf{p}}_u\|_2}$$
  Eğer kullanıcının hiç geçerli içerik parçası yoksa veya $\|\tilde{\mathbf{p}}_u\|_2 < 10^{-12}$ ise `user_has_content[u] = False` işaretlenir.
- **İçerik Skoru ve Sıfır-Payda Koruması:**
  - Geçerli çiftler (`user_has_content[u] and has_content[i]`) için $\text{sim}_{\text{content}}(u, i) = \mathbf{p}_u^\top \mathbf{v}_i \in [-1, 1]$ hesaplanır ve kullanıcı $u$'nun **geçerli içerik adayları** üzerinde `[0, 1]` aralığına min-max normalize edilerek $\widetilde{\text{score}}_{\text{content}}(u, i)$ elde edilir.
  - **Sıfır-Payda Koruması:** Eğer geçerli aday sayısı $\le 1$ veya $\max - \min < 10^{-12}$ ise geçerli adaylar için $\widetilde{\text{score}}_{\text{content}}(u, i) = 0.0$ atanır (diğer normlarla tutarlı).
- **Hibrit Sıralama Formülü ve Fallback Kuralları:**
  $$\text{score}_{\text{hybrid}}(u, i) = (1 - \gamma) \cdot \widetilde{\text{score}}_{\text{CF}}(u, i) + \gamma \cdot \widetilde{\text{score}}_{\text{content}}(u, i), \qquad \gamma \in \{0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0\}$$
  - **Hibrit Mod ($0 < \gamma < 1$) Eksik/Sıfır Vektör Fallback:** `not user_has_content[u]` veya `not has_content[i]` durumunda çift doğrudan CF skoruna düşer: $\text{score}_{\text{hybrid}}(u, i) = \widetilde{\text{score}}_{\text{CF}}(u, i)$.
  - **Content-Only Baseline ($\gamma = 1.0$) İki Katmanlı Sıralama Anahtarı (`codex_cross_checker` düzeltmesi):**
    - Eksik içerikli adaylara `0.0` skoru verildiğinde min-max skoru `0.0` olan geçerli içerikli bir adayla eşitlik oluşup `item_id` tie-break ile eksik adayın öne geçme hatasını — ayrıca fit geçmişindeki maskelenmiş öğelerle eksik içerikli uygun adayların aynı `-inf` skorunu paylaşma riskini — önlemek için:
      1. Top-K seçicisi **önce** fit geçmişindeki uygun olmayan öğeleri (`is_eligible == False`) tamamen dışlar.
      2. Yalnızca uygun adaylar ($\mathcal{C}_u^{\text{disc}}$) içinde $\gamma = 1.0$ modunda eksik içerikli adaylara **`-inf` (`-np.inf`)** atanır ve iki katmanlı anahtar uygulanır:
         `key(u, i) = (is_eligible[u, i] == True, is_valid_content[u, i] desc, norm_score_content(u, i) desc, canonical_item_id asc)`.
    - Böylece `fit` geçmişinden hiçbir öğe listeye sızamaz; `is_valid_content == True` olan her uygun aday (`0.0` dahil) daima eksik içerikli uygun adayların önünde sıralanır ve CF sızıntısı sıfırdır.

---

## 7. RQ4: Repeat-vs-Discovery ve Demo Politikası (`[öneri]`)

### 7.1 RQ4 Bağımsız $K$ İnşası ve Pareto Split Disiplini
- **Aday Havuzları:** Tekrar havuzu $\mathcal{R}_u = \mathcal{I}_u^{\text{fit}}$ ve keşif havuzu $\mathcal{D}_u = \mathcal{I}_{\text{fit}} \setminus \mathcal{I}_u^{\text{fit}}$.
- **Bağımsız Per-K Listeler (`codex_cross_checker` düzeltmesi):**
  - `K = 10` listesi ($\hat{L}_u^{(10)}$, kota $m_{\text{rep}}^{(10)} = \lfloor \delta \cdot 10 \rfloor$) ve `K = 20` listesi ($\hat{L}_u^{(20)}$, kota $m_{\text{rep}}^{(20)} = \lfloor \delta \cdot 20 \rfloor$) **birbirinden tamamen bağımsız olarak inşa edilir**; kesinlikle top-20 listesinden ilk 10 öğe dilimlenerek (`[:10]`) top-10 üretilmez.
- **Kota, Shortfall Fallback ve Liste İçi Sıralama:**
  1. Her $K \in \{10, 20\}$ için $m_{\text{rep}} = \lfloor \delta \cdot K \rfloor$ ve $m_{\text{disc}} = K - m_{\text{rep}}$.
  2. $\mathcal{R}_u$ içinden en yüksek `score_CF` değerine sahip $\tilde{m}_{\text{rep}} = \min(m_{\text{rep}}, |\mathcal{R}_u|)$ öğe seçilir (eşitlikte `item_id` artan).
  3. Eksiklik (`shortfall`) durumunda kalan $(K - \tilde{m}_{\text{rep}})$ kontenjan $\mathcal{D}_u$ içinden (tersi durumda kalan $\mathcal{R}_u$ içinden) en yüksek `score_CF` ile tamamlanır.
  4. Seçilen $K$ öğe kendi aralarında `score_CF(u, i)` azalan (eşitlikte `item_id` artan) sıraya dizilir (`T-006` alternatifi: `repeat_first`).
- **Deterministik $\delta^*$ Seçimi ve Pareto Eğrisi Split Disiplini:**
  - **Tam `val` taraması:** $\delta \in \{0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0\}$ + `unconstrained` noktalarının tamamı `val` üzerinde ölçülüp Pareto eğrisi raporlanır.
  - **Dondurulmuş $\delta^*$ seçimi:** `val` üzerinde en yüksek `NDCG@10` değerini veren $\delta^*$ seçilir; eşit `val NDCG@10` durumunda **daha yüksek yenilik (`DiscoveryProp`) lehine en küçük $\delta$** (`lowest_delta`) deterministik olarak seçilir.
  - **`test_final` ön-kayıtlı raporlama:** `test_final` üzerinde tek seferde (`single-shot`) hem seçilen $\delta^*$ noktası hem de önceden kayıtlı sabit Pareto ızgarası (`[0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0]` + `unconstrained`) çalıştırılır; **ancak `test_final` sonuçlarına bakılarak sonradan $\delta$ seçimi yapılmaz** (yalnızca doğruluk–yenilik sınırını çizmek içindir).

### 7.2 Mixed Hybrid Demo Spesifikasyonu (`Music4All-Onion` Yalnızca)
- `SPEC.md` §5 ile uyumlu olarak demo yalnızca **`music4all_onion`** için tanımlanır (`datasets.music4all_onion.rqs.demo: true`).
- Dört bileşen (`cf`, `taste`, `content`, `repeat_discovery`) öneri listeleri sabit **`CF -> taste -> content -> repeat/discovery`** `round-robin` sırasıyla $K$ öğeye kadar birleştirilir.
- Bir önceki bileşenlerden eklenmiş öğeler atlanır (`skip_duplicates: true`) ve sonraki adayla devam edilir.
- Farklı aday havuzları kullandığı için Mixed Hybrid demo çıktısı **çevrimdışı değerlendirme metriklerinin dışında tutulur** (`exclude_from_offline_metrics: true`).

---

## 8. Eşit Hiperparametre Bütçesi, 5-Tohum Politikası ve Deney Akışı (`[öneri]`)

### 8.1 Tohum ve Bütçe Eşitliği (15 Aralık v0.3 Duyurusu Uyumlu)
- **Doğrulama Tuning (`train -> val`):** Tüm parametrik modellerde yalnızca `validation` seti üzerinde **eşit `max_trials = 12` arama bütçesi** ve sabit `tuning_seed = 42` kullanılır. Arama uzayı, deneme sayısı ve seçim metriği (`NDCG@10`) her manifeste yazılır.
- **Final Değerlendirme (`trainval -> test_final`) — En Az 5 Tohum:**
  - `val` üzerinde seçilen en iyi konfigürasyonlar **5 sabit tohum `[42, 123, 2026, 7, 999]`** ile `trainval` üzerinde eğitilir ve `test_final` üzerinde tek seferde ölçülür.
  - Tüm final tablo ve grafiklerde (hata çubukları / gölgeli aralıklar) **deterministik baseline'lar dahil her konfigürasyon** fiilen 5 tohum (`[42, 123, 2026, 7, 999]`) ile çalıştırılır (her biri için 5 ayrı run manifesti kaydedilir) ve **`mean ± std`** raporlanır; deterministik modellerde `std = 0.0` fiilî 5 koşudan doğrulanmış olarak çıkar.
- **Eşit Arama Uzayı (`max_trials = 12`):**
  - `ALS-Binary`, `ALS-Raw`, `ALS-Log`: `factors` $\in \{64, 128\}$ (2) $\times$ `regularization` $\in \{0.01, 0.1\}$ (2) $\times$ `alpha` $\in \{1.0, 10.0, 40.0\}$ (3) = **12 deneme**, `iterations = 15`.
  - `ItemKNN`: `k` $\in \{20, 50, 100\}$ (3) $\times$ `weighting` $\in \{\text{binary}, \text{log1p}\}$ (2) $\times$ `similarity` $\in \{\text{cosine}, \text{bm25}\}$ (2) = **12 deneme**.
  - `Random`, `Popularity`, `Personal Frequency`: `0` tuning denemesi.
  - `RQ2 (lambda1: 7 nokta)`, `RQ3 (gamma: 8 nokta)`, `RQ4 (delta: 7 nokta + unconstrained)`: Taban ALS sabitken tek boyutlu yeniden sıralama/harmanlama taraması.

---

## 9. Hesaplama Fizibilite Planı ve Ek Materyal (`runs/<run_id>/`, `[öneri]`)

### 9.1 Bellek ve Yığınlı İşlem Bütçesi
- **Yoğun (`dense`) Matris Yasağı:** `Music4All-Onion` ($26,2\text{ GB}$ `float32`) veya `LFM-BeyMS` ($6,5\text{ GB}$) yoğun kullanıcı-öğe matrisi asla oluşturulmaz; yalnızca tekil çiftlerden kurulan `float32` seyrek CSR matrisleri kullanılır (`trainval` boyutları: M4A $\approx 334\text{ MB}$, Yambda $\approx 84\text{ MB}$, LFM $\approx 30\text{ MB}$).
- **Yığınlı Tam Katalog Puanlama:** `eval_batch_size = 256` (maksimum $512\text{ MB}$ tampon tavanı; LFM 393K öğede tepe $\approx 403\text{ MB}$), CSR üzerinden yerinde `-np.inf` geçmiş maskeleme ve `argpartition` + sınır eşitlik düzeltmesi.

### 9.2 Aşamalı Çalıştırma ve Zorunlu Ek Materyal (`runs/<run_id>/`)
1. **Aşama 0 — Sentetik Birim Testleri (`tests/`):** Maskeleme, metrikler, tie-break, `implicit` v0.7.2 güven matrisi (`c_ui = 1 + alpha * f(r)` ve gözlenmeyen `c_ui=1`), RQ2/RQ3/RQ4 fallback'leri.
2. **Aşama 1 — Belgelenmiş Pilot:** `lfm_beyms` ve `music4all_onion` 1.000 kullanıcılı alt örnek pilotu.
3. **Aşama 2 — Kilitli `train -> val` Tuning** (`seed = 42`).
4. **Aşama 3 — Tek Seferlik `trainval -> test_final` Final Değerlendirme** (5 tohum: `[42, 123, 2026, 7, 999]`).

**Ek Materyal (`Supplementary Material`) Zorunluluğu:** Raporda sunulan her sayının izlenebilir olması için kod sürümü, yapılandırma ve çalıştırma kayıtları **`runs/<run_id>/`** klasörüne arşivlenir:
- `runs/<run_id>/config.yaml` (çalıştırılan tam YAML kopyası)
- `runs/<run_id>/manifest.json` (`run_id`, `timestamp_utc`, `git_commit`, `git_dirty`, `config_hash_sha256`, `dataset`, `split_pair`, `rq`, `model_name`, `backend`, `hyperparams`, `search_space`, `trial_count`, `seed`, `python_version`, `package_versions` [`implicit==0.7.2`, `numpy`, `scipy`, `pandas`, `pyarrow`, `scikit-learn`], `hardware`, `counts` [`fit_users`, `fit_items`, `fit_events`, `fit_unique_pairs`, `eval_raw_users`, `N_users` / `eval_active_users`, `excluded_empty_gt_users`, `missing_content_items`, `missing_artist_items`], `timing_sec`, `peak_rss_mb`, `metrics`)
- `runs/<run_id>/metrics.json` (kesim noktaları, ortalama yöntemi, `N_users`, tüm doğruluk ve 3+ beyond-accuracy metrikleri).

---

## 10. v0.3 Rapor Kısıtları, Revizyon Kaydı ve v1.0 Yol Haritası

### 10.1 v0.3 IEEE Rapor Kısıtları ve Revizyon Kaydı (`Revision Log`)
15 Aralık 2026 v0.3 teslimi için bağlayıcı rapor kuralları:
- **Sayfa Bütçesi:** `Sections IV + V <= 3 sayfa`, toplam rapor **`<= 8 sayfa`**.
- **Zorunlu Revizyon Kaydı (`Revision Log`):** v0.2'den (8 Aralık 2026) bu yana Sections I–III üzerinde yapılan her düzeltme açıkça listelenir:
  1. `I2RS_v0.2.pdf` s.2 Section II.C metin bozulmasının (`Music4All-Oniowe ... itemsn`) temizlenmesi.
  2. `LFM-BeyMS` Zenodo DOI ayrımının (`10.5281/zenodo.3784764` kavram vs `3784765` dosya sürüm DOI'si) netleştirilmesi.
  3. `LFM-BeyMS` akustik eksik değer sayısının (`681` etkileşim kataloğu vs `3.595` tam TSV satırı) `T-007` çıktısıyla uzlaştırılması.
  4. `LFM-BeyMS` RQ4 kapsam çelişkisinin (`Section III-B` vs önceki not) `T-006` kararıyla sabitlenmesi.

### 10.2 v1.0 Yol Haritası (`v1.0 Roadmap`)
v0.3 ön sonuçlarının ardından final **v1.0** aşamasında planlanan derinleştirme adımları (`[öneri]`):
- **Bileşen Ablasyonları:** Music4All `id_essentia` / `id_lyrics` ekleme ablasyonu, RQ2 `tau_u` fit-evren vs dinlenen-altküme duyarlılığı, RQ4 `score_CF` sıralama vs `repeat_first` kıyaslaması ve `Personal Frequency` tekrar sıralayıcı ablasyonu.
- **Eşleştirilmiş İstatistiksel Anlamlılık Testleri (`Paired Statistical Significance`):** Kullanıcı bazında eşleştirilmiş bootstrap (`paired bootstrap resampling`) veya `Wilcoxon signed-rank` testi + çoklu karşılaştırma düzeltmesi (`Holm-Bonferroni`), 5 tohum `mean ± std` varyans analiziyle birlikte raporlanacaktır.

---

## 11. Kilitli `T-006` Kararları (`FROZEN — 2026-12-09`)

Aşağıdaki 8 karar Kullanıcı (Proje Lideri) onayıyla kilitlenmiştir; `T-007`..`T-011` uygulamaları bu sözleşmeye birebir uyar (`test_final` öncesi protokol değiştirilemez):

| # | Karar Maddesi | Kilitli Sözleşme (`FROZEN — experiment_v03.yaml`) | Not / Koşul |
| :---: | :--- | :--- | :--- |
| **1** | **LFM-BeyMS RQ4 kapsamı** (`datasets.lfm_beyms.rqs.rq4`) | `true` (v0.2 Section III-B ile uyumlu) | Revizyon logunda belgelenecek |
| **2** | **Music4All-Onion `artist_id` kaynağı** (RQ2 için) | Zenodo `15394646` statik meta (`id_information.tsv.bz2`) | İlgili veri erişildiğinde T-007'de doğrulanır |
| **3** | **RQ2 `tau_u` tanımı, çoklu-sanatçı ve fallback** | Fit evreni $\mathcal{A}_{\text{fit}}$ üzerinde `Kendall tau-b`, `NaN -> 0.0`; fit mod `artist_id` | Yalnızca aktif fit olayları |
| **4** | **RQ2 `score_CF` ve `pop(i)` normalizasyonu** | `score_CF`: kullanıcı-bazlı `min-max`; `pop(i)`: global `log1p(tekil dinleyici)` `min-max`; payda `<1e-12 -> 0.0` | Sıfır payda korumalı |
| **5** | **RQ2 `H_u` / `tau_u` alt grup eşikleri** | Fit-only üçtebirlik yüzdelikler (`tertiles`: %33,3 / %66,7; `train` ve `trainval` ayrı) | Sızıntısız alt grup kırılımı |
| **6** | **RQ3 blok ön işleme ve $\gamma=1.0$ sıralaması** | Yoğun: fit-only `StandardScaler` (`missing_ratio < 0.5`); TF-IDF: L2 norm; $\gamma=1.0$: `is_eligible` sonrası iki katmanlı (`valid_first`, eksik `-inf`) | `T-007` ile LFM eksik oranı doğrulanır |
| **7** | **RQ4 bağımsız per-$K$ liste, $\delta^*$ ve birleştirme** | $K=10, 20$ ayrı inşa; `val` en yüksek `NDCG@10` (eşitlikte en küçük $\delta$); `score_CF` azalan birleştirme | `test_final` ön-kayıtlı Pareto noktaları |
| **8** | **Bütçe, 5 tohum ve ek materyal (`runs/`)** | Eşit `12` deneme (`val`, `seed=42`) + `test_final` fiilen **`5` tohum** (`[42, 123, 2026, 7, 999]`, `mean ± std`) + `runs/<run_id>/` | Tüm modellerde 5 gerçek koşu + manifest |
