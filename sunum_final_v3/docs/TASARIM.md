# Sunum v3: çalışan sistem

v2 yeterli bulunmadı: tablo ve düz çubuk gibi duruyordu, hareketi azdı. v3'te her sahnede gerçek veriyle çalışan bir düzenek var. 16 sahnenin hepsi hazır. `sunum_final/` ve `sunum_final_v2/` değişmedi.

Açmak için `index.html` dosyasına çift tıklayın. Konuşma notları: `KONUSMA_NOTLARI.md`. Resimler: `scenes.jpg` ve `compare/`.

| Sahne | Hareket neyi anlatıyor | Akademik içerik |
|---|---|---|
| 1. Açılış | Gerçek dinlemeler akıp dönen bir halka oluşturur; ekranda sayı yok | Halkanın gerçek dinleme verisi olduğu yazar |
| 2. Sorun | Aynı halka açıklamasıyla döner: 3.421 dinleme, 307 şarkı, bir şarkı 127 kez. Fare bir ışının üstüne gelince o şarkının dinleme sayısı, adı ve sanatçısı yazar. Ardından iki kolay liste sırayla dizilir | Tekrar payı üç sette %70 ile %79; yalnız favoriler NDCG 0,472 ve %2 yeni şarkı, yalnız yeni şarkılar 0,087 ve %100 |
| 3. Boşluk | Yedi çalışma sırayla ışık yakar; bizim satır dördünü birden yakar ve soruları besler | Rapordaki Tablo I, dört araştırma sorusu |
| 4. Veri setleri | Her nokta 40.000 dinleme; diskler dolarak büyür | Alanlar veri büyüklüğüyle orantılı; dinleyici ve şarkı sayıları |
| 5. Protokol | Zaman çizgisi kesilir, bilgi yalnız sol taraftan akar, test en sonda açılır | %72, %8, %20 bölme; yalnız eğitimde filtre; tam katalog, 12 deneme, 5 tohum |
| 6. Dinleyici | Bir dinleyicinin noktaları ötekine dönüşür. Fare şarkının adını yazar | Gerçek enerji ve valans değerleri, popülerlik ortalaması |
| 7. Yöntemler | Dört liste yan yana kurulur, çizgi aynı şarkıyı birleştirir. Fare şarkıyı bütün listelerde yakar | Puan formülleri; ilk üç listede 9 ortak şarkı |
| 8. Mixed hybrid | Şarkılar dört hattan seçiciye gelir. Listede olan kırmızı olur ve düşer, seçilen yerine uçar | Her yöntemin puan formülü, atlanan aday sayısı, tekrar yerleri |
| 9. Soru 1 | Hücreli çubuklar, altında aralıklar sıfır çizgisinden açılır | Eşleştirilmiş farklar, %95 aralık, Holm notu, ItemKNN |
| 10. Soru 2 ve 3 | Nokta 'değişiklik yok' çizgisinden kendi değerine kayar | Üç veri setinde popülerlik ve NDCG farkı, tek ölçek; olumsuz bulgu açık yazılı |
| 11. Soru 4 | Pay sıfırdan yüze yürür, sonra fareyi izler | Ölçülen yedi pay için NDCG ve yeni şarkı payı |
| 12. Sonuçlar | Hücreler yanar (biri 0,01 NDCG). Tekrar yerleri çıkınca mor hücreler kopar ve düşer | Eşleştirilmiş farklar, %95 güven aralığı, Wilcoxon ve Holm, dinleyici sayıları |
| 13. Demo | Işık, demonun gerçek ekranında adımları gezer | Değerlendirilmeyen özellikler yazılı |
| 14. Sınırlar | Kesikli çizim, denenmeyeni gösterir | Dört sınır |
| 15. Kapanış | Halka geri gelir | Üç sonuç, sonraki adımlar |
| 16. Sorular | Halka döner | Cevaplar, sorular, sonuçlar ve demo düğmeleri |

Işık veriden gelir (14. sahnedeki küçük çizimler şematiktir): dinleme, yoldaki şarkı veya puan. Dekor olarak parçacık, arazi ya da harita yok. Mor, tekrar yerlerinin kattığı puandır.

## İçerik denetimi

- Sayılar `docs/reports/` içinden derlenir; güven aralıkları `v11_summaries/*/mixed_hybrid.json` dosyasından okunur. İddia veriyle uyuşmazsa derleme durur.
- Formüller rapordaki 3 ile 5. eşitliklerin ve `src/mixed_hybrid_eval.py` dosyasının sade yazımıdır. Karışımda `t_u` dinleyicinin ortalama popülerlik yüzdesidir, `beta` sıfırdır.
- ItemKNN'in Yambda NDCG değeri 0,12894971'dir ve 0,1289 yazılır. Önce altı haneye yuvarlanınca 0,1290 çıkıyordu; derleme artık yuvarlanmamış değeri alır.
- Music4All-Onion'da logaritma ile ham sayı farkının aralığı sıfırı kesmez, ama Holm düzeltmesinden sonra yalnız Yambda anlamlıdır. Bu, 9. sahnede yazar.
- Mor bölüm 12. sahnede "Mixed hybrid" için tekrarsız karışıma, "CF + same repeats" için yalın CF'ye göre ölçülür.
- Yalın CF ile tekrarsız karışım arasındaki fark yaklaşık 0,0001'dir. Yambda'da anlamlı değildir ve sahnede anlamlı diye gösterilmez.

## Sınırlar

Projektörde, sunum bilgisayarında ve süreli provada denenmedi. Koyu zemin aydınlık sınıfta sönük kalabilir; önceden bakılmalı.
- 5. sahnede test ikiye ayrılır: yalnız yeni şarkılar (soru 1-3) ve bütün şarkılar (soru 4, karışım). Aynı modelin 0,093 ve 0,087 almasının nedeni budur.
- 12. sahnenin son figürü (`scripts/build_repeat_places.py`) demo modeliyle 4.000 Music4All-Onion dinleyicisinde sayılmıştır; doğruluk ölçümü değildir. 1,43 ve 0,75, iki tekrar da tutarsa alınacak ortalama DCG payıdır, NDCG sonucu değildir.
