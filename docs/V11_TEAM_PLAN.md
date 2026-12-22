# v1.1 Ekip Planı (teslim: 29 Aralık 2026 Salı 13:59)

Teslim: tek zip. Rapor (en çok 8 sayfa), sunum, AI log, revizyon logu ve tam paket (`supplementary_material_v1.1/`).
Sunum soru-cevap dahil **en çok 11 dakika**. Sunumda **yalnızca zip'e yüklenen dosyalar** kullanılabilir.
Hoca herkese her bölümden soru sorabilir.

## Kim ne yapıyor

| | Avcı | Merve | Aslıgül |
|---|---|---|---|
| **Demo** | Öneri motoru ve "Öneriler" ekranı | "Kanıt" ekranı: üç veri setinin ana sonuçları | "Profil" ekranı, ortak görünüm |
| **Deney** (karma hibrit ölçülürse) | Değerlendirme kodu | LFM-BeyMS + Yambda koşusu | Music4All-Onion koşusu |
| **Paket** | `run_all`, `decision_log.md`, zip | `metric_card.md`, temiz ortam denemesi | `dataset_card.md`, `code/README.md`, `demo/README.md` |
| **Rapor** | Yöntem (karma hibrit dahil) | Deney, sonuç, tartışma | Giriş, literatür, veri, kaynakça |
| **Loglar** | Kendi AI kullanımı | Revizyon logu | AI logunu birleştirme |
| **Sunum** | Yöntem + canlı demo (3 dk) | Deney + sonuçlar (3 dk) | Problem, literatür, veri (2 dk), slaytları birleştirme |

Kalan 3 dakika soru-cevap içindir. Son zip'i Avcı yükler.

## Görevler

Herkesin görevleri, dosyaları ve agent kuralları: [V11_GOREVLER.md](V11_GOREVLER.md).
Demo üç ekrandır: profil (Aslıgül), öneriler (Avcı), kanıt (Merve). Hocanın playlisti GitHub'a eklenmez.

## Takvim

| Gün | Avcı | Merve | Aslıgül |
|---|---|---|---|
| 23 Ara Çar | Öneri motoru ve ekranı | Kanıt ekranı, `metric_card.md` | Profil ekranı, `dataset_card.md` |
| 24 Ara Per | Değerlendirme kodu ve koşu rehberi | LFM koşusu, Yambda'yı başlatma | Music4All-Onion koşusu |
| 25 Ara Cum | Demoyu birleştirme, `run_all` | Koşu özetleri, revizyon logu | README'ler, AI log |
| 26 Ara Cmt | Rapor: yöntem, slaytlar | Rapor: sonuçlar, slaytlar | Rapor: giriş/literatür, slaytlar |
| 27 Ara Paz | Raporun tamamını okuma | Temiz ortam denemesi | Slaytları birleştirme |
| 28 Ara Pzt | Son zip, prova (süre tutarak) | Prova | Prova |
| 29 Ara Sal | 13:59'dan önce yükleme, sunum | Sunum | Sunum |

v1.0 geri bildirimi gelince her madde revizyon loguna yazılır ve bölüm sahibine verilir.

## Kurallar

- Karma hibrit koşularında ayar yapılmaz; doğrulamada seçilmiş mevcut parametreler kullanılır.
- Ham veri ve büyük model dosyaları GitHub'a eklenmez; yalnızca JSON/MD özetleri gönderilir.
- Dallar: `claude/v11-demo` (Avcı), `merve/v11`, `asligul/v11`. Herkes yalnızca kendi dosyalarını değiştirir.
- Eski sürüm zip'leri (`history/`): v0.2 ve v1.0 Avcı'da; v0.1 ve v0.3 aranıyor.
