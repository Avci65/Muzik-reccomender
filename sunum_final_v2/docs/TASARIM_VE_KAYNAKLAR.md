# Sunum v2, ilk aşama: kaynaklar, tasarım ve üç imza sahne

Üç sahne hazır: 1 (açılış), 8 (mixed hybrid) ve 12 (sonuçlar). Diğer 13 sahne onaydan sonra yapılacak; `sunum_final/` olduğu gibi duruyor.

Açmak için `sunum_final_v2/index.html` dosyasına çift tıklayın. Karşılaştırma resimleri: [açılış](compare/01-title.jpg), [mixed hybrid](compare/08-merge.jpg), [sonuçlar](compare/12-results.jpg).

## Kaynaklardan ne gördük

| Kaynak | Ne kadarı incelendi |
|---|---|
| 1. Liang ve Willemsen, UMAP 2019 | 26 slaydın metni ve kapağı. Şekil ve grafikler açılmadı |
| 2. Van Niedek ve de Vries, RecSys 2018 | 23 slaydın metni; 4 ile 23 arası resim olarak da görüldü |
| 3. Ferraro ve ark., RecSys Challenge 2018 | 17 slaydın metni, model şemalarının etiketleri. Sonuç grafikleri görülmedi |
| 4. Lesota ve ark., ISMIR 2025 | Özet sayfası. Poster ve slaytlar görülmedi. Çalışma kullanıcı araştırması, model karşılaştırması değil |
| 5. Knees, RecSys Summer School 2019 | 112 slaytlık PDF'in bir bölümü; 19 ile 21 okunur boyda, 16 ile 58 arasının bir kısmı küçük resim olarak |
| 6. NUS atölyesi 2023 | Program sayfası. Slayt bağlantısı yok |

| Gözlem | Bizde karşılığı |
|---|---|
| Model tek şemada anlatılıyor: ayrı sıralamalar, birleştirme, tek liste (3) | 8. sahne: dört aday listesi, üç kural, son liste |
| Yöntem adım adım kuruluyor, şema yerinde kalıyor (1, 2) | Her tuş aynı şemanın üstünde ilerler |
| Sonuç tablosunda temel yöntem hep yanda (2, 3) | 12. sahnede temel yöntem ilk satır, kesikli çizgiyle bütün satırlarda |
| Olumsuz bulgu sonuç slaydında açıkça yazıyor (1) | "Not a more accurate model" sahnede yazılı |
| "Bu neden önerildi?" sorusu ayrı bir konu (5) | Her sıranın hangi yöntemden geldiği görünür |
| Zayıf yan: küçük grafik yazıları ve uzun maddeler (2) | En küçük yazı 1920 genişlikte 22 piksel, madde listesi yok |

## Tasarım sistemi

- **Zemin:** kâğıt `#F4F3EE` kanıt için, grafit `#111817` açılış ve kapanış için.
- **Vurgu:** açık yeşil `#D6E9B2`, sahne başına bakılacak tek yer için. İkincil: `#789D90`, `#8C9792`.
- **Yöntemler:** collaborative mavi daire, taste turuncu baklava, content yeşil kare, repeat mor altıgen. Başka anlamda kullanılmaz.
- **Yazı:** Segoe UI Variable Display; sayılar Bahnschrift. İkisi de Windows ile gelir.
- **Izgara:** 12 sütun, 96 piksel kenar boşluğu. Kart, gölge, arazi, bayrak veya hat yok.
- **Hareket:** aday seçimi, tekrarın çizilmesi, şarkının listeye geçmesi ve çubukların sıfırdan büyümesi. `S` bitirir; azaltılmış harekette hiçbiri oynamaz.

## Bilimsel içerik denetimi

- 12. sahnedeki 12 değer ve 3 yüzde, `docs/reports/v11_summaries/*/mixed_hybrid.json` ile karşılaştırıldı; aynı.
- Başlıktaki iddia derleme sırasında denetlenir: tekrar yerleri çıkınca puan temel yöntemle aynı kalmazsa derleme durur.
- 8. sahnedeki liste, demodaki gerçek listeyle aynı. Tekrar yerleri: Music4All-Onion ve LFM-BeyMS'te 4 ve 8, Yambda-50M'de 3, 6 ve 9.
- Eklenen açıklama: Yambda-50M'de içerik verisi olmadığı için karışım üç yöntemlidir. Önceki sahnede yazmıyordu.
- Açılıştaki çubuklar gerçek dinleme sayılarıdır. Ses dalgası olmadığı ekranda yazar.

## Testler

Dört çözünürlükte (1366x768 ile 1920x1080 arası) taşma ve çakışma yok. Tuşlar, `S`, `C`, sahne listesi, tam ekran, konuşmacı penceresi, soru panosu, demo ve dönüş, azaltılmış hareket geçti. Ağ kapalıyken Chrome ve Edge'de açıldı. Hız 1920x1080'de 80 ile 121 kare/sn.

## Sınırlar

- Yalnız üç sahne var; `Q` tuşu araştırma soruları sahnesi eklenene kadar bir şey yapmaz.
- Projektörde ve sunum bilgisayarında denenmedi. Windows 10'da başlık yazısı Segoe UI olur.
- 8. sahnede aday şarkı adları 27 piksel; sınıfın en arkasından okunması projektörde denenmeli.
