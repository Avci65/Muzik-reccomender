# v0.3 Deney Protokolü ve Metodolojik Spesifikasyon (`EXPERIMENT_PROTOCOL_v03.md`)

> - **Durum:** `DRAFT_AWAITING_T006_FREEZE` (`[öneri]`)
> - **İlişkili Yapılandırma:** [`configs/experiment_v03.yaml`](../configs/experiment_v03.yaml)
> - **Kaynak Spesifikasyon:** [`SPEC.md`](../SPEC.md) · **Görev:** `T-005` -> `T-006` (Kilitlenme Öncesi Taslak)

Bu belge, I2RS Group A projesinin (*Beyond Listening Counts: A Multi-Dataset Study of Taste-Aware Hybrid Music Recommendation*) **v0.3** deney aşaması için tüm açık metodolojik kararları, matematiksel tanımları, normalizasyon ve fallback kurallarını, eşit tuning bütçesini ve hesaplama fizibilite planını dondurulmaya (`freeze`) hazır biçimde tanımlar.

Tüm ifadelerde aşağıdaki dört durum etiketi açıkça ayrılmıştır:
- `[öneri]` — `T-006` ekip/kullanıcı onayı bekleyen protokol tasarımı veya parametre seçimi.
- `[uygulanmış kod]` — Harici salt-okunur referans repoda (`_readonly_refs/RecommenderSystem_MERVE`) doğrudan incelenmiş mevcut kod davranışı.
- `[bildirilen test]` — `I2RS_v0.2.pdf`, `DATA_SUMMARY.md` ve `results_*.json` dosyalarından aktarılan, bu oturumda ham veri üzerinde yeniden çalıştırılmamış istatistikler.
- `[bağımsız doğrulama]` — Bu oturumda doğrudan dosya/JSON/kod incelemesi ile doğrulanmış şema ve tutarlılık bulguları (henüz `src/` altında çalıştırılmış model veya metrik kodu yoktur).

---

## 1. Kapsam, Veri Setleri ve Geçerli `v2` Split Şeması

### 1.1 Veri Seti × Araştırma Sorusu Kapsam Matrisi
`SPEC.md` temel alınarak ve `T-006` için LFM-BeyMS RQ4 çelişkisine açık bayrak eklenerek önerilen kapsam (`[öneri]`):

| Veri Seti | RQ1 (Frequency ALS) | RQ2 (Taste-Aware) | RQ3 (Content CF) | RQ4 (Repeat vs Discovery) | Demo (Mixed Hybrid) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| **Music4All-Onion** | Evet | Evet | Evet | Evet | Evet |
| **LFM-BeyMS** | Evet | Evet | Koşullu (11 akustik özellik) | **Evet (`[öneri]` — T-006 onayı gerekir)** | Hayır |
| **Yambda-50M (`listens`)** | Evet | Hayır | Hayır | Evet | Hayır |

> **T-006 Scope Kararı (`include_lfm_beyms_rq4`):** `I2RS_v0.2.pdf` Section III-B her iki ana veri setinin tüm RQ'ları kapsadığını belirtirken önceki notlarda LFM-BeyMS RQ4 kapsam dışı bırakılmıştı. `make_splits_v2.py` LFM-BeyMS için tekrar dinlemeleri tekilleştirmeden koruduğundan (`[uygulanmış kod]`) ve LFM-BeyMS görece küçük (4.148 kullanıcı) olduğundan, **`include_lfm_beyms_rq4: true`** varsayılan olarak önerilmektedir (`[öneri]`).

### 1.2 Geçerli Split Dosyaları ve Şema (`[uygulanmış kod]` & `[bağımsız doğrulama]`)
Salt-okunur `make_splits_v2.py` ve `results_v2_*.json` incelemesiyle doğrulanmış geçerli girdi sözleşmesi:
- **Klasör ve dosya adlandırması:** `splits_v2/{train,val,test,trainval,test_final}_{music4all_onion,lfm_beyms,yambda}.parquet`
- **Yasaklı eski dosyalar:** `make_splits.py`, `split_eval.py`, `splits/*`, `results_split_*.json` ve `results_final_split_*.json` **kesinlikle kullanılmaz** (split öncesi `k=5` nedeniyle test sızıntısı içerir — `DATA_SUMMARY.md` §3).
- **Parquet şeması:**
  - `user_id`: `int64` (ham kullanıcı kimliği; ardışık `0..U-1` değildir).
  - `item_id`: `music4all_onion` için `dictionary<int32, string>` (`track_id`), `lfm_beyms` ve `yambda` için `int64`.
  - `timestamp`: `int64` (`music4all_onion`: naive epoch saniye; `lfm_beyms`: Unix UTC saniye; `yambda`: göreli 5 saniyelik birim).
- **Olay bazlı yapı:** Satırlar tekil dinleme olaylarıdır (**deduplication yapılmaz**), her kullanıcı içinde `(timestamp, orijinal dosya sırası)` düzeninde sıralıdır.
- **Bölme ve Sızıntısızlık Kuralları:**
  1. **Hiperparametre Seçimi:** Yalnızca `train` üzerinde eğit, `val` üzerinde değerlendir (`selection_metric = NDCG@10`).
  2. **Final Eğitim ve Değerlendirme:** En iyi hiperparametrelerle `trainval` (ham `train + val` üzerinde yeniden `k=5` filtrelenmiş küme) üzerinde eğit ve **`test_final` üzerinde yalnızca bir kez (`single-shot`)** ölç.
  3. `test` ve `test_final` üzerinde kesinlikle hiperparametre seçimi, normalizasyon istatistiği hesabı veya erken durdurma (`early stopping`) yapılmaz.

### 1.3 Bildirilen `splits_v2` İstatistikleri (`[bildirilen test]`)
`results_v2_*.json` ve `results_v2_density.json` dosyalarından aktarılan değerler:

| Veri Seti | `train` (Satır / User / Item) | `val` (Satır / User / Item) | `trainval` (Satır / User / Item / Tekil Çift) | `test_final` (Satır / User / Item / Tekil Çift) |
| :--- | ---: | ---: | ---: | ---: |
| **Music4All-Onion** | 182.235.112 / 116.322 / 55.870 | 20.181.258 / 113.530 / 55.815 | 202.427.348 / 116.322 / 56.387 / 41.706.397 | 50.537.415 / 116.322 / 56.375 / 16.954.113 |
| **LFM-BeyMS** | 11.027.732 / 4.148 / 368.576 | 1.129.711 / 4.144 / 220.534 | 12.316.779 / 4.148 / 393.374 / 3.698.454 | 2.786.237 / 4.147 / 298.004 / 1.275.423 |
| **Yambda-50M** | 32.707.993 / 9.230 / 294.637 | 3.567.614 / 9.182 / 206.258 | 36.385.671 / 9.232 / 311.822 / 10.510.120 | 8.847.758 / 9.211 / 252.088 / 4.138.634 |

---

## 2. Değerlendirme Protokolü: Aday Havuzları, İlgililik ve Sıralama Kuralları (`[öneri]`)

### 2.1 Kanonik İç İndeksleme
- Aktif eğitim bölmesi (`train` veya `trainval`) içindeki tekil `user_id` değerleri artan sırada $[0, |\mathcal{U}_{\text{fit}}|-1]$ ve tekil `item_id` değerleri kanonik artan sırada ($[0, |\mathcal{I}_{\text{fit}}|-1]$; `music4all_onion` için alfabetik string, diğerleri için sayısal `int64`) eşlenir.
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
  - Bu kullanıcılar (`|G_u| == 0`) Recall/NDCG paydası tanımsız olduğundan değerlendirme ortalaması ($\mathcal{U}_{\text{eval}} = \{u \in \mathcal{U}_{\text{fit}} : |\mathcal{G}_u| > 0\}$) **dışında tutulur**; ancak `fit_users`, `eval_raw_users`, `eval_active_users` ve `excluded_empty_gt_users` sayıları her run manifest ve sonuç JSON'unda zorunlu olarak raporlanır.
- **Kısa Liste (Short-List) Kuralı:**
  - Eğer $|\mathcal{C}_u| < K$ ise mevcut tüm $|\mathcal{C}_u|$ öğe döndürülür (yapay doldurma/padding yapılmaz); `IDCG@K` her zaman $\min(|\mathcal{G}_u|, K)$ üzerinden hesaplanır.
- **Deterministik Tie-Breaking:**
  - Birincil anahtar: Tahmin skoru **azalan** (`score` descending).
  - İkincil anahtar (eşitlik durumu): Kanonik **`item_id` artan** (`canonical_item_id` ascending).
  - Yığınlı `argpartition` kullanıldığında $K$. sınır skoruna eşit tüm öğeler sınır kümesine dahil edilip `(item_id_idx, -score)` ile deterministik sıralanarak tam $O(I)$ hızda sıfır belirsizlik sağlanır.

---

## 3. Çevrimdışı Metrikler (`src/metrics.py` Spesifikasyonu, `[öneri]`)

Kesim noktaları $K \in \{10, 20\}$ olarak sabitlenmiştir; doğrulama (`val`) model seçimi birincil metriği **`NDCG@10`** değeridir.

### 3.1 Doğruluk Metrikleri (RQ1–RQ4)
Kullanıcı $u \in \mathcal{U}_{\text{eval}}$ için öneri listesi $\hat{L}_u^{(K)} = (\hat{i}_1, \dots, \hat{i}_{m})$, $m = \min(K, |\mathcal{C}_u|)$ olmak üzere:

$$\text{Recall@}K(u) = \frac{|\hat{L}_u^{(K)} \cap \mathcal{G}_u|}{|\mathcal{G}_u|}$$

$$\text{DCG@}K(u) = \sum_{j=1}^{m} \frac{\mathbb{I}[\hat{i}_j \in \mathcal{G}_u]}{\log_2(j + 1)}, \qquad \text{IDCG@}K(u) = \sum_{j=1}^{\min(|\mathcal{G}_u|, K)} \frac{1}{\log_2(j + 1)}, \qquad \text{NDCG@}K(u) = \frac{\text{DCG@}K(u)}{\text{IDCG@}K(u)}$$

Tüm raporlanan değerler $\mathcal{U}_{\text{eval}}$ üzerindeki kullanıcı makro-ortalamasıdır (`macro-average`).

### 3.2 RQ2 Popülerlik Uyumu ve Alt Grup Metrikleri
- **Ortalama Normalize Popülerlik (`AvgNormPop@K`):**
  $$\text{AvgNormPop@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{1}{|\hat{L}_u^{(K)}|} \sum_{i \in \hat{L}_u^{(K)}} \text{pop}(i)$$
  Burada $\text{pop}(i) \in [0, 1]$, Bölüm 5.2'de tanımlanan yalnızca fit-verisi tabanlı log tekil-dinleyici popülerliğidir.
- **Alt Grup Kırılımı:** $H_u$ ve $\tau_u$ üçtebirlik dilimlerine (`Low`, `Medium`, `High`) göre ayrı ayrı `Recall@10/20`, `NDCG@10/20` ve `AvgNormPop@10/20`.
- **Tanısal Katalog Kapsama (`CatalogCoverage@K`):** $\left|\bigcup_{u \in \mathcal{U}_{\text{eval}}} \hat{L}_u^{(K)}\right| / |\mathcal{I}_{\text{fit}}|$ (ek raporlama).

### 3.3 RQ4 Yenilik (Novelty) Metrikleri
- **Keşif Oranı (`DiscoveryProp@K`, birincil RQ4 yenilik metriği):**
  $$\text{DiscoveryProp@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{|\hat{L}_u^{(K)} \cap \mathcal{D}_u|}{|\hat{L}_u^{(K)}|} = 1 - \text{RepeatProp@}K$$
- **Popülerlik Tabanlı Öz-Bilgi Yeniliği (`SelfInfoNovelty@K`, ikincil ek metrik):**
  $$\text{SelfInfoNovelty@}K = \frac{1}{|\mathcal{U}_{\text{eval}}|} \sum_{u \in \mathcal{U}_{\text{eval}}} \frac{1}{|\hat{L}_u^{(K)}|} \sum_{i \in \hat{L}_u^{(K)}} -\log_2\big(p_{\text{fit}}(i)\big), \qquad p_{\text{fit}}(i) = \frac{\max(1, n_i^{\text{users}})}{|\mathcal{U}_{\text{fit}}|}$$
  Burada $n_i^{\text{users}}$, aktif fit bölmesinde öğe $i$'yi en az bir kez dinleyen tekil kullanıcı sayısıdır.

---

## 4. RQ1: Implicit ALS, Frekans Ağırlıklandırma ve Baseline Modeller (`[öneri]`)

### 4.1 Seyrek Etkileşim Matrisi ve Güven Ağırlığı (`Confidence`)
Aktif fit bölmesindeki olay satırları tekil $(u, i)$ çiftlerine toplanarak ham dinleme sayısı $r_{ui} \in \mathbb{Z}_{\ge 1}$ elde edilir ve `float32` seyrek CSR matrisi $R_{\text{fit}} \in \mathbb{R}^{|\mathcal{U}_{\text{fit}}| \times |\mathcal{I}_{\text{fit}}|}$ oluşturulur.

Tercih ve güven tanımları ($p_{ui} = \mathbb{I}[r_{ui} > 0]$):
$$c_{ui} = 1 + \alpha \cdot f(r_{ui})$$

| Varyant | $f(r_{ui})$ | Açık Güven Formülü $c_{ui}$ |
| :--- | :--- | :--- |
| **`binary`** | $\mathbb{I}[r_{ui} > 0] = 1$ | $1 + \alpha$ |
| **`raw`** | $r_{ui}$ | $1 + \alpha \cdot r_{ui}$ |
| **`log`** | $\ln(1 + r_{ui})$ (`np.log1p`) | $1 + \alpha \cdot \ln(1 + r_{ui})$ |

### 4.2 `implicit` Kütüphanesi Çift-Ölçekleme (Double-Scaling) Kontrolü
Python `implicit.als.AlternatingLeastSquares` kütüphanesi, verilen seyrek matris girdisine içsel olarak $1$ ekleyip $c_{ui} = 1 + \alpha_{\text{model}} \cdot X_{ui}$ (veya `alpha=1.0` iken $1 + X_{ui}$) hesaplar; ayrıca kullanıcı-öğe girişinde `alpha` çarpımı uygularsa çift ölçekleme riski doğar:
- Eğer matris olarak $\alpha \cdot f(r_{ui})$ verilip aynı anda `AlternatingLeastSquares(..., alpha=alpha)` ayarlanırsa efektif güven $1 + \alpha^2 f(r_{ui})$ olur (**HATA**).
- Eğer matris olarak $1 + \alpha \cdot f(r_{ui})$ verilirse efektif güven $2 + \alpha \cdot f(r_{ui})$ olur (**HATA**).

**Zorunlu Protokol Kuralı:**
1. Dönüştürülmüş frekans matrisi $F_{ui} = f(r_{ui})$ oluşturulur (`1` eklenmez, $\alpha$ ile çarpılmaz).
2. `AlternatingLeastSquares(factors=..., regularization=..., alpha=alpha, iterations=15, random_state=seed)` çağrılır ve `model.fit(F_ui)` verilir (veya eşdeğer olarak `alpha=1.0` sabitlenip `alpha * F_ui` verilir — ikisi arasında yalnızca **tek bir kod yolu** `F_ui + alpha=alpha` standartlaştırılır).
3. `tests/test_als.py` içinde sentetik küçük matris üzerinde, `implicit`'in gerçek kullandığı güven katsayısının $1 + \alpha \cdot f(r_{ui})$ ile birebir eşleştiği (`atol=1e-6`) **zorunlu birim testi** olarak doğrulanacaktır.

### 4.3 Baseline Modeller
1. **`Random`:** Her kullanıcı $u$ için `np.random.default_rng([seed, u])` üreteciyle aday havuzu $\mathcal{C}_u$ üzerinde deterministik rastgele skorlama (yoğun $U \times I$ matris oluşturulmaz; yalnızca RQ1 ve RQ4).
2. **`Popularity`:** Aktif fit bölmesindeki toplam global dinleme sayısına göre sıralama ($s(i) = \sum_{u \in \mathcal{U}_{\text{fit}}} r_{ui}$, eşitlikte kanonik `item_id` artan). `SPEC.md` §5 ile uyumludur.
3. **`ItemKNN`:** Seyrek CSR $R_{\text{fit}}$ üzerinden öğe-öğe benzerliği (`cosine` veya `bm25`; ağırlıklandırma `binary` veya `log1p`, komşuluk $k \in \{20, 50, 100\}$). Puanlama yığınlı (`batch`) seyrek-yoğun veya seyrek-seyrek çarpımla yapılır; asla tam yoğun $I \times I$ matris tutulmaz.
4. **`ALS-Binary`:** RQ1 `binary` varyantı ile ortaktır.
5. **`Personal Frequency`:** $s(u, i) = r_{ui}$ (fit dinleme sayısı). **Yalnızca RQ4'te** çalıştırılır; çünkü RQ1–RQ3'te $\mathcal{I}_u^{\text{fit}}$ maskeli olduğu için aday havuzundaki tüm öğelerde $r_{ui}=0$ olur ve skorlama tie-break'e dejenere olur.

---

## 5. RQ2: Taste-Aware Ranking (`[öneri]`)

### 5.1 Sanatçı Evreni, $\tau_u$ (Mainstreaminess) ve $H_u$ (Diversity)
- **Sanatçı Eşlemesi ve Evreni:**
  - Yalnızca aktif fit bölmesindeki (`train` veya `trainval`) dinleme olayları kullanılır; bu olaylardaki parçalara karşılık gelen tekil sanatçılar fit sanatçı evrenini ($\mathcal{A}_{\text{fit}}$) oluşturur.
  - `splits_v2/*.parquet` dosyaları `artist_id` sütunu **içermediği için** (`[bağımsız doğrulama]`) statik `track_id -> artist_id` sözlüğü kullanılır:
    - `LFM-BeyMS`: `data/lfm_beyms/extracted/LFM-BeyMS/dataset/events.csv` içindeki `(track_id, artist_id)` sütunları.
    - `Music4All-Onion`: `results_m4a_coverage.json` envanterinde indirilmiş dosyalar arasında sanatçı kimliği içeren bir tablo görülmediği için `T-006` aşamasında Zenodo (`10.5281/zenodo.15394646`) içindeki sanatçı/meta veri dosyasının (ör. `id_information.tsv.bz2`) yerel varlığı veya indirilme gereksinimi doğrulanmalıdır.
- **Kendall's $\tau_u$ Tanımı ve Fallback:**
  - Kullanıcı $u$'nun fit sanatçı dinleme vektörü $\mathbf{c}_u \in \mathbb{Z}_{\ge 0}^{|\mathcal{A}_{\text{fit}}|}$ ve global fit sanatçı dinleme vektörü $\mathbf{C}_{\text{global}} = \sum_{u \in \mathcal{U}_{\text{fit}}} \mathbf{c}_u$ tanımlanır (dinlenmemiş fit sanatçılar $c_{u,a} = 0$ alır).
  - **Ölçüt:** Eşitlikleri (`ties`, özellikle $c_{u,a}=0$ bloğu) düzgün normalize etmek için **Kendall's $\tau_b$** (`scipy.stats.kendalltau(..., variant='b')`) kullanılır. (Performans için tüm $|\mathcal{A}_{\text{fit}}|$ boyutlu yoğun dizi açmadan, sıfır-bağ bloğu analitik olarak hesaba katılarak $O(|\mathcal{A}_u| \log |\mathcal{A}_u|)$ sürede tam eşdeğer $\tau_b$ hesaplanabilir; sentetik testle doğrulanacaktır).
  - **Tanımsız $\tau_u$ Fallback:** Eğer kullanıcının $\mathbf{c}_u$ vektöründe varyans sıfırsa (ör. $|\mathcal{A}_u| \le 1$ veya tüm $\mathcal{A}_{\text{fit}}$ üzerinde eşit dinleme) ve $\tau_b$ tanımsız (`NaN`) çıkarsa $\tau_u = 0.0$ atanır. Geçerli değerler $[-1.0, 1.0]$ aralığında tutulur.
- **Shannon Entropisi ($H_u$) ve Alt Grup Eşikleri:**
  - $p_{u,a} = c_{u,a} / \sum_{a' \in \mathcal{A}_u} c_{u,a'}$ olmak üzere $H_u = -\sum_{a \in \mathcal{A}_u} p_{u,a} \ln(p_{u,a})$ (doğal logaritma).
  - $H_u$ **sıralama formülüne girmez**; yalnızca kullanıcıları alt gruplara ayırmak içindir.
  - **Alt grup eşikleri:** Aktif fit kullanıcıları üzerindeki **üçtebirlik yüzdelikler (`fit-only tertiles`: $Q_{33.3}$, $Q_{66.7}$)** ile `Low` ($< Q_{33.3}$), `Medium` ($[Q_{33.3}, Q_{66.7})$), `High` ($\ge Q_{66.7}$) grupları oluşturulur. (Her veri setinde dengeli ~%33'lük grup büyüklüğü sağlar).
- **LFM-BeyMS `beyms.csv` / `ms.csv` Karşılaştırma Notu:**
  - Veri setiyle gelen `beyms.csv` (2.074 kullanıcı) ve `ms.csv` (2.074 kullanıcı) etiketleri tam LFM-1b geçmişinden miras alındığı için (`SPEC.md` §4.5) eğitim, tuning veya birincil sıralamada **asla kullanılmaz**. Final `test_final` raporunda, yalnızca Section V tartışmasına bağlam sağlamak amacıyla, fit-tabanlı $\tau_u / H_u$ tertillerinin `BeyMS` vs `MS` etiketleriyle tanımlayıcı uyumu ikincil bir tanısal tablo olarak eklenebilir.

### 5.2 Skor Normalizasyonu ve Sıralama Formülü
RQ1'de `val` üzerinde en yüksek `NDCG@10` değerini veren Implicit ALS modeli taban CF puanlayıcısı olarak alınır ($\text{score}_{\text{CF}}(u, i) = \mathbf{x}_u^\top \mathbf{y}_i$):

1. **$\text{score}_{\text{CF}}(u, i)$ Normalizasyonu:** Kullanıcı $u$'nun aday havuzu $\mathcal{C}_u$ üzerinde **kullanıcı-bazlı min-max normalizasyon**:
   $$\widetilde{\text{score}}_{\text{CF}}(u, i) = \frac{\text{score}_{\text{CF}}(u, i) - \min_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j)}{\max_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j) - \min_{j \in \mathcal{C}_u} \text{score}_{\text{CF}}(u, j)}$$
   Eğer $\max - \min < 10^{-12}$ ise $\widetilde{\text{score}}_{\text{CF}}(u, i) = 0.0$ atanır.
   *Gerekçe:* Farklı kullanıcılar ve veri setleri arasındaki ALS iç çarpım ölçek farklarını $[0, 1]$ aralığına sabitler; z-skorun aksine uç değerlerde sınırsız büyümez ve $\text{pop}(i) \in [0, 1]$ ile aynı ölçekte doğrusal olarak birleşir.
2. **$\text{pop}(i)$ Normalizasyonu:** Yalnızca aktif fit bölmesindeki tekil dinleyici sayısı $n_i^{\text{users}}$ üzerinden **global log-tekil-dinleyici min-max normalizasyonu**:
   $$\text{pop}(i) = \frac{\ln(1 + n_i^{\text{users}}) - \min_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}})}{\max_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}}) - \min_{j \in \mathcal{I}_{\text{fit}}} \ln(1 + n_j^{\text{users}})} \in [0, 1]$$
   *Gerekçe:* Tekil dinleyici kullanımı ağır tekrar dinlemelerin global popülerliği çarpıtmasını önler; $\ln(1+\cdot)$ dönüşümü aşırı uzun kuyruk çarpıklığını yumuşatarak orta-kuyruk ve baş öğeler arasında anlamlı ayrım korur.
3. **Taste-Aware Sıralama Formülü:**
   $$\text{score}_{\text{taste}}(u, i) = \widetilde{\text{score}}_{\text{CF}}(u, i) - \lambda_1 \cdot (1 - \tau_u) \cdot \text{pop}(i), \qquad \lambda_1 \in \{0.0, 0.05, 0.1, 0.2, 0.5, 1.0, 2.0\}$$

---

## 6. RQ3: Content-Enhanced CF (`[öneri]`)

### 6.1 Veri Setine Göre İçerik Özellikleri ve Ön İşleme
- **Music4All-Onion (`[bildirilen test]` kapsamasına dayalı `[öneri]`):**
  - `results_m4a_coverage.json` incelemesine göre `id_tags_tf-idf` yalnızca %80,67 kapsamaya sahip olduğundan birincil deney dışı bırakılır.
  - Birincil içerik vektörü %100–%99,998 kapsamaya sahip tamamlayıcı ailelerden kurulur: `id_musicnn` (50 boyut, %99,998), `id_mfcc_stats` (104 boyut, %100) ve `id_genres_tf-idf` (685 boyut, %100). Her özellik ailesi ayrı ayrı fit-only standardize edilip (yoğun akustik bloklar) veya TF-IDF L2-normalize edilip blok bazında L2-normalize edildikten sonra birleştirilir ve son parça vektörü $\mathbf{v}_i$ tekrar L2-normalize edilir (`block-wise L2 normalization` sayesinde yüksek boyutlu TF-IDF vektörleri 50 boyutlu MusicNN sinyalini bastırmaz).
- **LFM-BeyMS (`[bildirilen test]` kapsamasına dayalı `[öneri]`):**
  - `creation/acoustic_features_lfm_id.tsv` içindeki 11 Spotify akustik özelliği: `danceability`, `energy`, `key`, `loudness`, `mode`, `speechiness`, `acousticness`, `instrumentalness`, `liveness`, `valence`, `tempo`.
  - Dosyanın tamamında (3.471.884 satır) 3.595 satırda kısmi eksik alan bulunduğu bildirilmiştir (`DATA_SUMMARY.md` §4; PDF'deki 681 sayısıyla farkı `T-004`/`T-007` denetiminde çalışma alt kümesi üzerinde doğrulanacaktır).
- **Fit-Only Ölçekleme ve Eksik/Sıfır Vektör Kuralı:**
  1. Ortalama ve standart sapma **yalnızca aktif fit kataloğundaki ($\mathcal{I}_{\text{fit}}$)** geçerli öğeler üzerinden hesaplanır (`std < 1e-12` için `1.0` koruması).
  2. Bir öğenin özelliklerinin $<\%50$'si eksik (`NaN`) ise fit-only sütun ortalaması (ölçekleme sonrası `0.0`) ile doldurulur; $\ge \%50$'si eksikse, eşleme yoksa veya L2 normu $< 10^{-12}$ ise öğe `has_content[i] = False` olarak işaretlenir.

### 6.2 Kullanıcı İçerik Profili, Hibrit Formül ve Fallback
- **Kullanıcı Profili ($\mathbf{p}_u$):** Kullanıcının fit geçmişinde `has_content[i] == True` olan parçalar üzerinden **log dinleme sayısı ağırlıklı** ortalama:
  $$\tilde{\mathbf{p}}_u = \sum_{i \in \mathcal{I}_u^{\text{fit}}, \, \text{valid}(i)} \ln(1 + r_{ui}) \, \mathbf{v}_i, \qquad \mathbf{p}_u = \frac{\tilde{\mathbf{p}}_u}{\|\tilde{\mathbf{p}}_u\|_2}$$
  Eğer kullanıcının hiç geçerli içerik parçası yoksa veya $\|\tilde{\mathbf{p}}_u\|_2 < 10^{-12}$ ise `user_has_content[u] = False` işaretlenir.
- **İçerik Skoru ve Normalizasyon:**
  - Geçerli çiftler için $\text{sim}_{\text{content}}(u, i) = \mathbf{p}_u^\top \mathbf{v}_i \in [-1, 1]$ hesaplanır ve kullanıcı $u$'nun geçerli adayları üzerinde `[0, 1]` aralığına min-max normalize edilerek $\widetilde{\text{score}}_{\text{content}}(u, i)$ elde edilir.
- **Hibrit Sıralama Formülü ve Fallback Kuralları:**
  $$\text{score}_{\text{hybrid}}(u, i) = (1 - \gamma) \cdot \widetilde{\text{score}}_{\text{CF}}(u, i) + \gamma \cdot \widetilde{\text{score}}_{\text{content}}(u, i), \qquad \gamma \in \{0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 0.9, 1.0\}$$
  - **Hibrit Mod ($0 < \gamma < 1$) Eksik/Sıfır Vektör Fallback:** `not user_has_content[u]` veya `not has_content[i]` durumunda çift doğrudan CF skoruna düşer: $\text{score}_{\text{hybrid}}(u, i) = \widetilde{\text{score}}_{\text{CF}}(u, i)$.
  - **Content-Only Baseline ($\gamma = 1.0$):** Saf içerik baseline'ının CF bilgisi sızdırmaması için, eksik içerik vektörlü çiftlere CF fallback **uygulanmaz**; bunun yerine taban skor `0.0` (geçerli `[0, 1]` adaylarının altında, deterministik `item_id` sırasıyla) verilir.

---

## 7. RQ4: Repeat-vs-Discovery (`[öneri]`)

- **Aday Havuzları:** Tekrar havuzu $\mathcal{R}_u = \mathcal{I}_u^{\text{fit}}$ ve keşif havuzu $\mathcal{D}_u = \mathcal{I}_{\text{fit}} \setminus \mathcal{I}_u^{\text{fit}}$.
- **Taban Puanlayıcı:** RQ1'in doğrulanan en iyi Implicit ALS modeli (`score_CF(u, i)`). (Ek referans olarak `Personal Frequency` ve kısıtsız `ALS-Unconstrained` tam katalog sıralaması da raporlanır).
- **Tekrar Kotası ve Eksiklik (Shortfall) Fallback:**
  1. Hedef tekrar sayısı: $m_{\text{rep}} = \lfloor \delta \cdot K \rfloor$, hedef keşif sayısı: $m_{\text{disc}} = K - m_{\text{rep}}$.
  2. $\mathcal{R}_u$ içinden en yüksek `score_CF` değerine sahip $\tilde{m}_{\text{rep}} = \min(m_{\text{rep}}, |\mathcal{R}_u|)$ öğe seçilir (eşitlikte `item_id` artan).
  3. Eğer $|\mathcal{R}_u| < m_{\text{rep}}$ ise kalan $(K - \tilde{m}_{\text{rep}})$ kontenjan $\mathcal{D}_u$ içinden en yüksek `score_CF` ile tamamlanır (tersi durumda da kalan $\mathcal{R}_u$ öğeleriyle tamamlanır).
- **Seçilen $K$ Öğenin Liste İçi Sıralaması (`T-006` Onay Maddesi):**
  - **Önerilen varsayılan (`score_cf_desc_then_item_id_asc`):** İki havuzdan kota ile seçilen toplam $K$ öğe kendi aralarında `score_CF(u, i)` azalan (eşitlikte `item_id` artan) sıraya dizilir.
  - *Gerekçe:* `Recall@K` ve `DiscoveryProp@K` sıra-bağımsızdır; `NDCG@K` ise kullanıcının gerçek model güven sırasını yansıtmalıdır. (Alternatif olarak tüm tekrar öğelerini en üste koyan `repeat_first` seçeneği `T-006`'da değerlendirilebilir).
- **$\delta$ Izgarası:** $\delta \in \{0.0, 0.1, 0.2, 0.3, 0.5, 0.7, 1.0\}$ + `unconstrained`. Sonuçlarda hem `val NDCG@10` ile seçilen $\delta^*$ noktası hem de tam doğruluk–yenilik Pareto eğrisi raporlanır.

---

## 8. Eşit Hiperparametre Bütçesi, Tohumlar ve Deney Akışı (`[öneri]`)

### 8.1 Tohum ve Bütçe Eşitliği
- **Tuning (`train -> val`):** Tek sabit tohum `seed = 42` ile hızlı ve adil karşılaştırma.
- **Final Değerlendirme (`trainval -> test_final`):** `val` üzerinde seçilen en iyi konfigürasyonlar **3 sabit tohum `[42, 123, 2026]`** ile yeniden eğitilir ve `test_final` üzerinde tek seferde ölçülüp `ortalama ± std` raporlanır. (Deterministik modellerde yalnızca tek değerlendirme yeterlidir; RQ2–RQ4 için base ALS tohumları üzerinden 3 tekrar miras alınır).
- **Eşit Arama Bütçesi (`max_trials = 12`):**
  - `ALS-Binary`, `ALS-Raw`, `ALS-Log`: Her biri için birebir aynı **12 deneme**: `factors` $\in \{64, 128\}$ (2) $\times$ `regularization` $\in \{0.01, 0.1\}$ (2) $\times$ `alpha` $\in \{1.0, 10.0, 40.0\}$ (3), `iterations = 15`.
  - `ItemKNN`: Tam **12 deneme**: `k` $\in \{20, 50, 100\}$ (3) $\times$ `weighting` $\in \{\text{binary}, \text{log1p}\}$ (2) $\times$ `similarity` $\in \{\text{cosine}, \text{bm25}\}$ (2).
  - `Random`, `Popularity`, `Personal Frequency`: `0` tuning denemesi (parametresiz).
  - `RQ2 (lambda1: 7 nokta)`, `RQ3 (gamma: 8 nokta)`, `RQ4 (delta: 7 nokta + unconstrained)`: Taban ALS sabitken tek boyutlu yeniden sıralama/harmanlama taraması.

---

## 9. Hesaplama Fizibilite Planı ve Çalıştırma Kaydı (`Run Manifest`, `[öneri]`)

### 9.1 Bellek ve İşlem Bütçesi
- **Yoğun (`dense`) Matris Yasağı:** `Music4All-Onion` için tam yoğun $116.322 \times 56.387$ `float32` matrisi $\approx 26,2\text{ GB}$, `LFM-BeyMS` için $4.148 \times 393.374 \approx 6,5\text{ GB}$ RAM tüketir; **asla oluşturulmaz**.
- **Seyrek CSR Boyutu:** Tekil çiftler üzerinden kurulan `float32` CSR matrisleri (`trainval`): Music4All-Onion $\approx 334\text{ MB}$, Yambda $\approx 84\text{ MB}$, LFM-BeyMS $\approx 30\text{ MB}$.
- **Yığınlı Tam Katalog Puanlama (`Batched Full Ranking`):**
  - Varsayılan kullanıcı yığın boyutu `eval_batch_size = 256` (veya maksimum yığın bellek tavanı `512 MB` ile dinamik sınırlı).
  - En büyük öğe sayısına sahip `LFM-BeyMS` (`393.374` öğe) üzerinde bile $256 \times 393.374 \times 4\text{ B} \approx 403\text{ MB}$ tepe skor tamponu oluşur.
  - Geçmiş maskeleme CSR `indptr/indices` üzerinden yerinde (`-np.inf`) uygulanır; `np.argpartition` + sınır eşitlik düzeltmesi ile tam katalogdan top-20 çıkarılır.

### 9.2 Aşamalı Çalıştırma Planı
1. **Aşama 0 — Sentetik Birim Testleri (`tests/`):** Küçük sentetik matrislerde (`10x20`) maskeleme, metrikler, deterministik tie-break, `implicit` güven matrisi eşliği, RQ2/RQ3/RQ4 fallback kuralları.
2. **Aşama 1 — Belgelenmiş Pilot Koşusu:** `lfm_beyms` (küçük veri seti) ve `music4all_onion` 1.000 kullanıcılı alt örneğinde `train -> val` uçtan uca süre/RAM doğrulaması.
3. **Aşama 2 — Kilitli `train -> val` Tuning:** Onaylı `experiment_v03.yaml` ile tüm veri setlerinde model seçimi.
4. **Aşama 3 — Tek Seferlik `trainval -> test_final` Final Değerlendirme:** 3 tohumlu nihai sonuçlar ve `run_manifest` arşivleme.

### 9.3 Zorunlu `Run Manifest` Şeması (`artifacts/manifests/<run_id>.json`)
Her deney koşusu otomatik olarak şu alanları kaydeder:
`run_id`, `timestamp_utc`, `git_commit`, `git_dirty`, `config_hash_sha256`, `dataset`, `split_pair`, `rq`, `model_name`, `hyperparams`, `seed`, `python_version`, `package_versions` (`numpy`, `scipy`, `pandas`, `pyarrow`, `implicit`, `scikit-learn`), `hardware` (`cpu_count`, `ram_total_gb`, `gpu_info`), `counts` (`fit_users`, `fit_items`, `fit_events`, `fit_unique_pairs`, `eval_raw_users`, `eval_active_users`, `excluded_empty_gt_users`, `missing_content_items`, `missing_artist_items`), `timing_sec` (`load_sec`, `train_sec`, `eval_sec`, `total_sec`), `peak_rss_mb`, `metrics`.

---

## 10. Kullanıcı / Ekip Onayı Bekleyen Kararlar (`T-006` Checklist)

`T-007`..`T-011` uygulama kodları dondurulmadan önce ekip/kullanıcı tarafından onaylanması gereken 8 karar:

| # | Karar Maddesi | Önerilen Varsayılan (`experiment_v03.yaml`) | Alternatif / Açık Risk |
| :---: | :--- | :--- | :--- |
| **1** | **LFM-BeyMS RQ4 kapsamı** (`include_lfm_beyms_rq4`) | `true` (v0.2 Section III-B ile uyumlu; düşük ek maliyet) | `false` (önceki kapsam dışı notuna dönüş) |
| **2** | **Music4All-Onion `artist_id` kaynağı** (RQ2 için) | Zenodo `15394646` track-artist meta dosyasının yerel konumu doğrulanmalı (`splits_v2`'de `artist_id` yok) | Sanatçı dosyası yoksa M4A RQ2 bloklanır |
| **3** | **RQ2 `tau_u` tanımı ve fallback** | Fit sanatçı evreni $\mathcal{A}_{\text{fit}}$ üzerinde `Kendall tau-b`, `NaN -> 0.0` | Yalnızca dinlenen $\mathcal{A}_u$ üzerinde `tau-b` |
| **4** | **RQ2 `score_CF` ve `pop(i)` normalizasyonu** | `score_CF`: kullanıcı-bazlı `min-max`; `pop(i)`: global `log1p(tekil dinleyici)` `min-max` | `score_CF` z-skor veya `pop(i)` toplam play count |
| **5** | **RQ2 `H_u` / `tau_u` alt grup eşikleri** | Fit-only üçtebirlik yüzdelikler (`tertiles`: %33,3 / %66,7) | Sabit mutlak eşikler veya LFM `beyms`/`ms` karşılaştırmasının kapsamı |
| **6** | **RQ3 özellik seçimi ve fallback** | M4A: `musicnn + mfcc_stats + genres_tf-idf` (blok L2); LFM: 11 akustik; `hybrid -> CF`, `gamma=1.0 -> 0.0` | M4A `essentia`/`lyrics` ekleme; LFM kısmi eksik satır eşik ayarı |
| **7** | **RQ4 `delta` liste içi birleştirme sırası** | Kota sonrası seçilen $K$ öğede `score_CF` azalan sıra | Tüm tekrar öğelerini en üste (`repeat_first`) koyma |
| **8** | **Hiperparametre ızgaraları ve bütçe** | Eşit `12` deneme (`train->val`, seed `42`) + `test_final`'da `3` tohum (`[42, 123, 2026]`) | `factors=32` eklenerek 18 denemeye çıkarılması |
