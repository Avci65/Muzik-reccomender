# Test raporu (25 Aralık 2026)

| Test | Sonuç |
|---|---|
| 35 sahne durumu, 1366x768, 1440x900, 1600x900, 1920x1080: taşma, çakışma, küçük yazı, betik hatası | Not yok |
| Gerçek tuşla baştan sona oynatma, doğrudan açılan durumla karşılaştırma | 34 durum aynı. 8.0'da "1" rakamı ölçüm anında henüz beliriyordu |
| Hızlı tuş basma, 9 soru kartı | Hata yok, taşma yok |
| Gezinme, sahne listesi, `S`, `C`, `Q`, `R`, `D`, tam ekran, sıfırlama, konuşmacı penceresi | Hepsi geçti |
| Demo: açılma, on öneri, dönüş, yeniden açınca kaldığı yer | Geçti; ilk açılış yaklaşık 2 sn |
| Ağ kapalı, Chrome ve Edge | Dış istek yok |
| Azaltılmış hareket | Animasyon oynamıyor |
| Proje testleri | 126 geçti |

Hız (Chrome, 1920x1080, Intel UHD): açılış 41, problem 60, kapanış 69, diğer sahneler 62 ile 121 kare/sn.

İnceleme sırasında düzeltilenler: `S` birleşme sahnesini yarım bırakıyordu; açılış 20 kare/sn idi; istatistik kartı taşıyordu; hatlar arazinin dışına kaçıyordu; 2 ve 10 numaralı bayraklar üst üste biniyordu; grafiklerde sıfır çizgisi etiketi kesiyordu.

## Denenmedi

- Projektör ve sunumun yapılacağı bilgisayar
- Firefox ve Mac (Mac'te Sitka ve Bahnschrift yok, yazı tipi değişir)
- Slayt içindeki demodan Spotify uygulamasının gerçekten açılması; yalnız bağlantının biçimi denetlendi
- Üç kişiyle süreli prova; süreler plandır

Komutlar `sunum_final/qa/` içinde; her dosyanın ilk satırı nasıl çalıştığını söyler.
