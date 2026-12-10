# Hoca Geri Bildirimleri Aksiyon Planı ve Mimari Yol Haritası (`v0.3`)

Bu doküman, ekip liderinin paylaştığı **13 hoca geri bildirimini** doğrudan kod, deney protokolü (`T-011`, `T-013`) ve `v0.3` rapor (`T-012`) aksiyonlarına bağlar. Kilitli [`configs/experiment_v03.yaml`](../configs/experiment_v03.yaml) (`FROZEN_T006_20261209`) çekirdek deney kuralları korunur; yeni özellikler ek modül ve ablasyon olarak inşa edilir.

---

## 1. Hoca Geri Bildirimi → Teknik / Rapor Eşleştirme Matrisi

| # | Hoca Geri Bildirimi | Sorumlu Görev | Somut Aksiyon ve Çıktı |
| :---: | :--- | :---: | :--- |
| 1 | **Contribution bizde yok** | `T-012` | Section I sonuna 3–4 maddelik net **Contributions** listesi eklenecek (çoklu veri seti ortak protokolü, evrensel & sanatçı-bazlı taste analizi, içerik/KB katkısı, tekrar-vs-keşif analizi). |
| 2 | **Atıf kısımlarını en azından gerekli cümleleri oku** | `T-012` | Section II'deki tüm referansların kaynak metin cümleleri ve DOI'leri birebir doğrulanacak (`[bağımsız doğrulama]`). |
| 3 | **Feature'ları tabloya dökelim** | `T-012` + Merve | 3 veri setinin tüm feature/kolonları, veri tipleri, kapsam yüzdeleri (`%`), eksik değer oranları ve hedef RQ/KB rolleri tek bir birleşik tabloda toplanacak (girdi: `docs/reports/dataset_feature_inventory.json`). |
| 4 | **Dosya yolu ve farklı font kullanımı (hoca beğendi)** | `T-012` | Dosya yolları, konfigürasyon anahtarları, kolon adları ve betikler raporda tutarlı `monospace` fontla gösterilecek. |
| 5 | **Sorularla yazı uyumu, yazılarda soruya atıf** | `T-012` | Tüm yöntem alt başlıkları, tablolar ve deney bulguları açıkça `(RQ1)`–`(RQ4)` etiketleriyle bağlanacak. |
| 6 | **Metni madde madde yapıp okunabilirliği artırma (az yazı, çok tablo/şema)** | `T-012` | Uzun düz paragraflar kompakt maddelere, karşılaştırma tablolarına ve şemalara dönüştürülecek (`Sections IV+V <= 3 sayfa`, toplam `<= 8 sayfa`). |
| 7 | **Paragraf biçimi, puntolar, boşluklar (Word + Claude son geçişi)** | `T-012` | Tüm sayısal deney sonuçları ve tablolar bittikten sonra Word düzeni tamamlanacak ve son editorial/biçim kontrolü Claude ile yapılacak. |
| 8 | **Flowchart ile soruları ilişkilendirme (hoca beğendi)** | `T-012` | Veri → split doğrulama → CF/Baseline → Taste/Content+KB/Repeat → Multi-Engine Demo akış şeması üzerinde her kutu `(RQ1)`–`(RQ4)` ile eşleştirilecek. |
| 9 | **Denklemler numaralandırılmalı ve tüm denklemlerin kodda kullanıldığı doğrulanmalı** | `T-011`, `T-012`, `T-013` | Tüm denklemler `(1), (2), ...` biçiminde numaralandırılacak ve rapordaki her denklem için **Denklem → Kod → Deney İzlenebilirlik Tablosu** tutulacak (ör. `H_u` için yalnızca alt grup kesimi değil `EntropyModulatedTasteReranker` ablasyonu da eklenecek). |
| 10 | **Önceki makalelerin çalışmalarını karşılaştırma tablosu (CS örneği)** | `T-012` | Section II sonuna Related Work karşılaştırma matrisi eklenecek (çalışma, veri seti, frekans ağırlığı, taste/popülerlik, içerik/KB, repeat/discovery, metrik, bizim farkımız). |
| 11 | **Knowledge Base yok — araştırılıp uygunsa eklenmeli** | `T-013` | Yerel CC BY 4.0 metadata'dan (`Music4All` tür/etiket/sanatçı + `LFM-BeyMS` 11 akustik özellik) kural ve kısıt tabanlı hafif `MusicKnowledgeBase` (`src/knowledge_base.py`) oluşturulacak. |
| 12 | **Tek veya 3 ayrı demo yerine birleşik Multi-Dataset Demo Motoru** | `T-013` | Veri setleri arası sahte kullanıcı ID birleştirmesi yapmadan, her veri setinin güçlü olduğu sinyalden beslenen tek bir `MultiDatasetHybridEngine` (`src/models/multi_engine.py`) geliştirilecek. |
| 13 | **Taste-Aware'de çıtayı yükseltme (kendimiz hesaplayabilir miyiz?)** | `T-013` | Sanatçı ID'si olmayan `Yambda-50M` dahil 3 veri setinde etkileşimden hesaplanan evrensel taste profili (`tail_ratio_u`, `mean_pop_pct_u`, `repeat_intensity_u`, `item_entropy_u`) ve `EntropyModulatedTasteReranker` (`src/models/taste_extensions.py`) eklenecek. |

---

## 2. Multi-Dataset Demo Motoru Rol Dağılımı (`T-013`)

Amaç: Üç ayrı demo yapmak yerine, **her veri setinin güçlü olduğu özelliklerle kalibre edilmiş tek bir öneri motoru** sunmak:

1. **Music4All-Onion:** Ana CF çekirdeği + sanatçı bazlı Taste (`τ_u`, `H_u`) + tür/etiket (`genres`/`tags`) ve sanatçı **Knowledge Base** omurgası.
2. **LFM-BeyMS:** 11 Spotify-benzeri akustik özellikten türetilen **Mood / Tempo KB kuralları** + beyond-mainstream (`λ₁`) ve akustik içerik (`γ`) kalibrasyonu.
3. **Yambda-50M:** Büyük ölçekli akış verisinden **Repeat-vs-Discovery (`δ`)** ve frekans dönüşümü (`raw` / `log`) genelleme kalibrasyonu.

> **Kırmızı Çizgi:** Veri setleri arasında hiçbir şekilde sahte kullanıcı ID eşleştirmesi yapılmaz; birleşik motor, kaynak veri setlerinin kalibre edilmiş katsayılarını ve KB kurallarını tek öneri boru hattında birleştirir (`DatasetCalibrationPrior`).

---

## 3. Merve Yerel Veri Çıktı Bırakma Sözleşmesi (`docs/reports/` · `T-014`)

Ham veri setleri (`.parquet`, `.csv`, `.tsv`, `.bz2`) asla GitHub'a yüklenmez. Merve'nin yerel veri setleri üzerinde çalıştıracağı tüm kopyalanabilir `src/verify_splits.py` ve `src/feature_inventory.py` komutları ile Git/PR gönderim akışı **[`docs/MERVE_DATA_GUIDE.md`](MERVE_DATA_GUIDE.md)** dosyasında adım adım belgelenmiştir. Yalnızca şu 4 hafif JSON dosyası **`docs/reports/`** klasörüne eklenir:

- `docs/reports/verify_music4all_onion.json`
- `docs/reports/verify_lfm_beyms.json`
- `docs/reports/verify_yambda.json`
- `docs/reports/dataset_feature_inventory.json` (`TABLE III` şemasıyla birebir uyumlu)
- Ardından `T-011` (`src/run_experiment.py`) çalıştırıldığında oluşan özet tablolar (`runs/<run_id>/` yerelde kalır, hafif özet tablolar `docs/reports/` altına alınır).
