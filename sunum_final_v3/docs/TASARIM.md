# Sunum v3: çalışan sistem

v2 yeterli bulunmadı: tablo ve düz çubuk gibi duruyordu, hareketi azdı. v3'te her sahnede gerçek veriyle çalışan bir düzenek var. Dört sahne hazır (1, 2, 8, 12); kalan 12 sahne onay bekliyor. `sunum_final/` ve `sunum_final_v2/` değişmedi.

Açmak için `index.html` dosyasına çift tıklayın. Resimler: `compare/`.

| Sahne | Hareket neyi anlatıyor | Akademik içerik |
|---|---|---|
| 1. Açılış | Gerçek dinlemeler akıp dönen bir halka oluşturur; ekranda sayı yok | Halkanın gerçek dinleme verisi olduğu yazar |
| 2. Sorun | Aynı halka açıklamasıyla döner: 3.421 dinleme, 307 şarkı, bir şarkı 127 kez. Fare bir ışının üstüne gelince o şarkının dinleme sayısı, adı ve sanatçısı yazar. Ardından iki kolay liste sırayla dizilir | Tekrar payı üç sette %70 ile %79; yalnız favoriler NDCG 0,472 ve %2 yeni şarkı, yalnız yeni şarkılar 0,087 ve %100 |
| 8. Mixed hybrid | Şarkılar dört hattan seçiciye gelir. Listede olan kırmızı olur ve düşer, seçilen yerine uçar | Her yöntemin puan formülü, atlanan aday sayısı, tekrar yerleri |
| 12. Sonuçlar | Hücreler yanar (biri 0,01 NDCG). Tekrar yerleri çıkınca mor hücreler kopar ve düşer | Eşleştirilmiş farklar, %95 güven aralığı, Wilcoxon ve Holm, dinleyici sayıları |

Işık yalnız veriden gelir: dinleme, yoldaki şarkı veya puan. Dekor olarak parçacık, arazi ya da harita yok. Mor, tekrar yerlerinin kattığı puandır.

## İçerik denetimi

- Sayılar `docs/reports/` içinden derlenir; güven aralıkları `v11_summaries/*/mixed_hybrid.json` dosyasından okunur. İddia veriyle uyuşmazsa derleme durur.
- Formüller rapordaki 3 ile 5. eşitliklerin ve `src/mixed_hybrid_eval.py` dosyasının sade yazımıdır. Karışımda `t_u` dinleyicinin ortalama popülerlik yüzdesidir, `beta` sıfırdır.
- Mor bölüm 12. sahnede "Mixed hybrid" için tekrarsız karışıma, "CF + same repeats" için yalın CF'ye göre ölçülür.
- Yalın CF ile tekrarsız karışım arasındaki fark yaklaşık 0,0001'dir. Yambda'da anlamlı değildir ve sahnede anlamlı diye gösterilmez.

## Sınırlar

Projektörde, sunum bilgisayarında ve süreli provada denenmedi. Koyu zemin aydınlık sınıfta sönük kalabilir; önceden bakılmalı. `Q` tuşu ilgili sahne eklenene kadar çalışmaz.
