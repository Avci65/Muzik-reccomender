# Final sunumu: Beyond Listening Counts, A Journey Through Musical Taste

`index.html` dosyasını çift tıklayarak açın. Demo, yanındaki `demo/` klasöründen açılır; bu yüzden iki klasör birlikte taşınmalı.

- [Konuşma notları ve süre planı](docs/KONUSMA_NOTLARI.md)
- [Çevrimdışı hazırlık listesi](docs/CEVRIMDISI_KONTROL.md)
- [Test raporu](docs/TEST_RAPORU.md)
- [Sahne resimleri](docs/scenes/)

## Tuşlar

| Tuş | İş |
|---|---|
| Sağ, boşluk, Page Down | İleri |
| Sol, Page Up | Geri |
| `S` | Süren animasyonu bitir |
| `C` | Sahneyi baştan oynat |
| `G`, ya da sahne numarası | Sahne listesi, doğrudan sahne |
| `Q` / `R` / `D` | Araştırma soruları / sonuçlar / demo |
| `A` | Soru-cevap panosu |
| `W` | Konuşmacı penceresi: not, kalan süre, sonraki sahne |
| `N`, `H` | Notlar, saat (izleyici de görür) |
| `F`, `B` | Tam ekran, siyah ekran |
| `Shift+R` | Başa dön, saati sıfırla |

Fare oynatılınca sağ altta küçük düğmeler belirir. Demoya tıkladıktan sonra klavye demodadır; dönüş için "Back to the slides" düğmesini kullanın.

## Tasarım

**Tek fikir:** gece dinleyicinin dünyası, gündüz kanıt. Ada, dinleyici ve mixed hybrid koyu zeminde; veri, yöntem ve ölçümler fildişi zeminde durur.

| Kaynak örnek | Alınan |
|---|---|
| Ada | Kabartma arazi, renkler, açılış ve kapanış, bayraklar |
| Metro | Dört motorun dört hattı, aktarma durağı, sırayla birleşme |
| Noktalar | Gerçek 3.421 dinleme; veri seti büyüklüğü, bölme ve katalog bu noktalarla anlatılır |

- **Renk:** gece `#10302d`, gündüz `#f4eddb`. Motorlar her yerde aynı renk ve biçimde: collaborative mavi daire, taste turuncu baklava, content yeşil kare, repeat mor altıgen.
- **Yazı:** başlıklar Sitka Display, geri kalanı Bahnschrift. İkisi de Windows ile gelir, dosyada yazı tipi yoktur.
- **Grafik:** iki boyutlu, sıfırdan başlar, değer çubuğun üstünde yazar.
- **Hareket:** nokta, arazi ve hatlar sahneler arasında silinmez, yeni yerine gider. Hareket yalnız bir şeyi açıklıyorsa var. Bilgisayarda azaltılmış hareket açıksa hiçbiri oynamaz.

## Dosyalar

`src/content.js` metin, `src/scenes.js` sahneler, `src/world.js` arazi, nokta ve hatlar, `src/engine.js` gezinme, saat ve demo, `src/board.js` soru panosu, `src/style.css` tasarım. Sayılar `docs/reports/` altındaki sonuç dosyalarından derleme sırasında gelir.

```
python sunum_final/build.py
node sunum_final/docs/make_notes.js
python sunum_final/build.py --demo supplementary_material_v1.1/demo/index.html --out <klasör>/I2RS_2627F_TermProject_A_presentation.html
```
