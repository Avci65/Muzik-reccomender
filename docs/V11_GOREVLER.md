# v1.1 Görevleri (teslim: 29 Aralık 2026 Salı 13:59)

Agent'ına şunu yaz: **"docs/V11_GOREVLER.md dosyasını oku, [Merve / Aslıgül / Avcı] bölümündeki görevleri yap."**
Genel plan ve takvim: [V11_TEAM_PLAN.md](V11_TEAM_PLAN.md).

## Hocanın v1.0 geri bildirimi (22 Aralık)

| Not | Durum | Sorumlu |
|---|---|---|
| Fig. 5'teki iki grafik (a) ve (b) olarak ayrılsın | Yapıldı | Avcı |
| Birden çok grafik içeren her şekilde (a), (b) kullanılsın | Yapıldı: Fig. 3-6 | Avcı; slaytlarda herkes |
| Bir kullanıcı türü için Top-K çıktısı tablo olsun | Yapıldı: üç profil, Tablo V | Avcı |
| Demoda ruh hali değişince liste değişsin, neden ve nasıl değiştiği açıklansın | Yapıldı: `demo/recommend.html` | Avcı |
| Gerektiğinde materyalle desteklensin | Sürüyor | Merve: kanıt ekranı; Aslıgül: profil ekranı |

Kendi grafiklerinizde ve slaytlarınızda da birden çok grafik varsa (a), (b) harflerini ve ayrı başlıkları kullanın.

## Agent için ortak kurallar

1. Önce `CLAUDE.md` ve `AGENTS.md` dosyalarını oku.
2. Dalı aç (Merve için `merve/v11`, Aslıgül için `asligul/v11`):
   ```bash
   git fetch origin
   git switch -c merve/v11 origin/claude/v11-demo
   ```
3. Yalnızca kendi bölümündeki dosyaları değiştir. Başka dosyada sorun görürsen kullanıcına söyle, düzeltme.
4. Sayı uydurma. Her sayı `docs/reports/` içindeki bir JSON'dan gelir ve kaynağı yazılır.
5. Ham veri, model dosyası, kişisel bilgi, öğrenci numarası veya hocanın playlisti repoya eklenmez.
6. Demo, HTML dosyasına çift tıklanınca internetsiz çalışır: CDN, harici yazı tipi ve `fetch()` kullanma. Veriyi `<script src="...js">` ile yükle.
7. Demo ekranlarının dili İngilizcedir (rapor ve sunumla aynı).
8. `main`'e yazma. Kullanıcın onaylayınca kendi dalına push et.
9. AI'ın ne yaptığını ve insanın neyi kontrol ettiğini kısaca not al; AI log'a girecek.

## Merve

| Görev | Dosya | Bitti sayılması için | Tarih |
|---|---|---|---|
| **M1. Kanıt ekranı** | `demo/results.html` | Üç veri setinde NDCG@10 karşılaştırması; tekrar oranı (δ) arttıkça NDCG@10 ve DiscoveryProp@10; demodaki her bileşenin rapordaki tablo karşılığı; sınırları anlatan kısa bir not | 23 Ara |
| **M2. Metrik kartı** | `cards/metric_card.md` | Her metrik için tanım, formül, elle hesaplanmış küçük örnek ve sınırı; `src/metrics.py` ile uyumlu | 23 Ara |
| **M3. Revizyon logu** | `report/v11_REVISION_LOG.md` | İlk hali hazır; maddeleri raporla karşılaştır, karma hibrit sonucu gelince ekle | 25 Ara |
| **M4. Rapor** | Bölüm IV ve V için değişiklik önerileri | Sayılar JSON'larla karşılaştırılmış | 26 Ara |
| **M5. Temiz ortam denemesi** | Kısa not | Paket boş bir ortamda kurulup tek komutla çalışıyor | 27 Ara |
| **M6. Slaytlar** | Deney ve sonuçlar | 3 dakikada anlatılıyor | 26 Ara |

Veri kaynakları: `docs/reports/t011_summaries/<dataset>/summary_mean_std.json`, `docs/reports/v10_summaries/<dataset>/`.

## Aslıgül

| Görev | Dosya | Bitti sayılması için | Tarih |
|---|---|---|---|
| **A1. Profil ekranı** | `demo/index.html`, `demo/style.css` | Şarkı sayıları, en çok yer alan 10 sanatçı, türler; üç ekran arasında menü (`index.html`, `recommend.html`, `results.html`); yazılar projeksiyonda okunuyor. Veri: `demo/demo_data.js` (gerçek, `window.DEMO_DATA.users` içinde üç kullanıcı türü) | 23 Ara |
| **A2. Veri kartı** | `cards/dataset_card.md` | Üç veri seti için kaynak, lisans, boyut, bölme, özellikler, sınırlar | 23 Ara |
| **A3. README'ler** | `README.md` (yeniden üretim bölümü), `demo/README.md` | Kurulum, veri, tek komut, çıktıların yeri; demoyu açma adımları | 25 Ara |
| **A4. AI log** | `report/I2RS_2627F_GroupA_v11_AI_LOG.md` | Üç kişinin notları tek dosyada, kişisel bilgi yok | 25 Ara |
| **A5. Rapor** | Bölüm I, II ve III veri kısmı için değişiklik önerileri | Kaynakça tek tek kontrol edilmiş | 26 Ara |
| **A6. Slaytlar** | Problem, literatür, veri; birleştirme | 2 dakikada anlatılıyor, sunum tek dosyada | 27 Ara |

Veri kaynakları: `docs/reports/verify_*.json`, `docs/reports/dataset_feature_inventory.json`.

## Avcı

| Görev | Dosya | Bitti sayılması için | Tarih |
|---|---|---|---|
| **V1. Öneri motoru ve ekranı** | `demo/recommend.html`, `scripts/build_demo_data.py` | Dört liste ve `mixed_hybrid_round_robin` ile karma liste; kaynak, gerekçe, Spotify bağlantısı; ruh hali ya da tanıdık/yeni şarkı ayarı değişince liste değişiyor ve nedeni açıklanıyor | 23 Ara |
| **V2. Tek komut** | `scripts/run_all.py` | Tabloları ve deneyleri tek komutla üretiyor | 25 Ara |
| **V3. Karar kaydı** | `cards/decision_log.md` | Önemli kararlar ve gerekçeleri | 25 Ara |
| **V4. Rapor** | Bölüm III yöntem, `.tex` birleştirme | Karma hibrit anlatılmış, 8 sayfayı geçmiyor | 26 Ara |
| **V5. Demo birleştirme ve zip** | Paketleyici | Üç ekran birlikte çalışıyor, zip yönergeye uygun | 25-28 Ara |
| **V6. Slaytlar** | Yöntem ve demo | 3 dakikada anlatılıyor | 26 Ara |

## Karma hibrit ölçümü (Merve ve Aslıgül, 24-25 Aralık)

Karma liste, dört bileşenin önerilerinden sırayla birer şarkı alır (CF, zevk, içerik, tekrar). Bu koşu onu 5 seed ile ölçer.
Ayar yapılmaz; doğrulamada seçilmiş parametreler okunur. Kod: `src/mixed_hybrid_eval.py`.

| Veri seti | Kim |
|---|---|
| LFM-BeyMS, sonra Yambda | Merve |
| Music4All-Onion | Aslıgül |

v1.0 ablasyonunda kullandığınız veri yollarını kullanın. Önce PowerShell'de:

```powershell
$env:OPENBLAS_NUM_THREADS="1"
$env:MKL_NUM_THREADS="1"
```

**LFM-BeyMS**

```powershell
python -m src.mixed_hybrid_eval --dataset lfm_beyms --splits-dir <LFM_SPLITS_V2_DIR> --lfm-acoustic-tsv <LFM_ACOUSTIC_TSV_PATH>
```

**Yambda**

```powershell
python -m src.mixed_hybrid_eval --dataset yambda --splits-dir <YAMBDA_SPLITS_V2_DIR>
```

**Music4All-Onion** (saatler sürebilir; gece çalıştırın)

```powershell
python -m src.mixed_hybrid_eval --dataset music4all_onion --splits-dir <M4A_SPLITS_V2_DIR> --m4a-content-dir <M4A_CONTENT_DIR>
```

**Kontrol:** Son satırdaki `Difference from v1.0` değerleri 0'a çok yakın olmalı. `Inputs differ from the v1.0 run` hatası çıkarsa
veri yolları v1.0'dakinden farklıdır; ayarı değiştirmeyin, haber verin.

**Gönderim:** Yalnızca `docs/reports/v11_summaries/<veri seti>/` altındaki `mixed_hybrid.json` ve `mixed_hybrid.md`.
Sonuç beklenenden kötü çıksa da olduğu gibi gönderilir.
