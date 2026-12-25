# Konuşma notları ve süre planı

Numaralı cümleler sahnede söylenir (İngilizce). Her numara bir tuş basışıdır.

Toplam 11:00. Kişi başına: Tercüman 2:30, Selçuk 2:50, Avcı 3:40. Son iki dakika sorular için.

| Sahne | Başlık | Konuşan | Süre | Başlangıç | Bitiş |
|---|---|---|---|---|---|
| 1 | Beyond Listening Counts | Tercüman | 10 sn | 0:00 | 0:10 |
| 2 | Plays are not ratings | Tercüman | 40 sn | 0:10 | 0:50 |
| 3 | Four ideas, studied apart | Tercüman | 35 sn | 0:50 | 1:25 |
| 4 | Three public datasets | Tercüman | 20 sn | 1:25 | 1:45 |
| 5 | First cut, then learn | Selçuk | 35 sn | 1:45 | 2:20 |
| 6 | A listener as a map of mood | Avcı | 15 sn | 2:20 | 2:35 |
| 7 | Four methods, one catalogue | Avcı | 35 sn | 2:35 | 3:10 |
| 8 | The mixed hybrid: they take turns | Avcı | 50 sn | 3:10 | 4:00 |
| 9 | Question 1: how should we use the count? | Selçuk | 30 sn | 4:00 | 4:30 |
| 10 | Questions 2 and 3: taste and content | Selçuk | 30 sn | 4:30 | 5:00 |
| 11 | Question 4: how many familiar songs? | Selçuk | 30 sn | 5:00 | 5:30 |
| 12 | What the mixed hybrid really gives | Selçuk | 45 sn | 5:30 | 6:15 |
| 13 | Live demo | Avcı | 120 sn | 6:15 | 8:15 |
| 14 | Where our evidence ends | Tercüman | 15 sn | 8:15 | 8:30 |
| 15 | What to remember | Tercüman | 30 sn | 8:30 | 9:00 |
| 16 | Questions | Everyone | 120 sn | 9:00 | 11:00 |

Geride kalırsanız: `S` animasyonu bitirir. Demo 8:15'te kapanmalı.

## 1. Beyond Listening Counts

**Tercüman, 0:00 ile 0:10 arası**

Özet: Halkayı burada anlatma; 2. sahnede açıklanıyor. Tek soru: 50 kez dinlemek ne anlama gelmeli?

1. Hello, we are Group A. Our question: when you play a song fifty times, what should a recommender do with that number?

## 2. Plays are not ratings

**Tercüman, 0:10 ile 0:50 arası**

Özet: Halka: 307 şarkı, 3.421 dinleme; ışının boyu dinleme sayısı. Fareyle bir iki ışını göster: yandaki sayı ve şarkı adı değişir; fare çekilince 127 geri gelir. Dinlemelerin %70-79'u tekrar. Yalnız favori listesi yüksek puan alır ama yeni bir şey göstermez. İkisine de yer olan tek liste istiyoruz.

1. This is one real listener. Every ray is a song, and the longest one was played 127 times. Music services do not get stars, they get plays. And most plays are repeats: 70 to 79 percent in our three datasets.
2. A list that only repeats your favourites scores very well, and shows you almost nothing new.
3. A list with only new songs is fresh, but it ignores what you love. We want one list where both have a place.

## 3. Four ideas, studied apart

**Tercüman, 0:50 ile 1:25 arası**

Özet: Dört fikir ayrı ayrı çalışılmış; karşılaştırdığımız çalışmalarda dördünü tek testte sınayan yok. Boşluk bu. Her ışık raporun Tablo I'inden; dört sütun = dört araştırma sorusu.

1. Four ideas can help, and each has been studied. Hu turned counts into confidence. Kowald looked at listeners beyond the mainstream. Moscati and Tamm used content. Tran studied repeat listening.
2. In the studies we compared, no one puts all four in one test. We do, with four questions: the count, taste, content, and how many familiar songs.

## 4. Three public datasets

**Tercüman, 1:25 ile 1:45 arası**

Özet: Üç açık veri seti; nokta sayısı dinleme sayısıyla orantılı. Yambda'da içerik verisi yok, bu yüzden içerik sorusu iki sette.

1. We use three public datasets. Music4All-Onion is the largest, with 202 million plays. LFM-BeyMS has mainstream and beyond-mainstream listeners. Yambda comes from Yandex Music, without content data.

## 5. First cut, then learn

**Selçuk, 1:45 ile 2:20 arası**

Özet: Sıra önemli: önce zamana göre böl, sonra yalnız öğrenme kısmında 5'ten az dinlenenleri ele. Tüm katalog sıralanır, 12 deneme, 5 tohum.

1. We sort every history by time and cut it. The first 80 percent is for learning, the last 20 percent is the hidden test.
2. Only after the cut do we filter rare songs. Popularity and taste also come from the learning part only, so nothing leaks from the future.
3. Then every model ranks the full catalogue. Settings come from validation data, and we run five seeds.

## 6. A listener as a map of mood

**Avcı, 2:20 ile 2:35 arası**

Özet: Her nokta bir şarkı, büyük nokta çok dinlenen şarkı. Fareyle bir noktayı gösterince adı çıkar. Gerçek, anonim profiller. Bundan sonra niş dinleyiciyi izliyoruz.

1. This is one listener as a map of mood: sad to happy, calm to energetic. Every point is a song.
2. And this is another one: fewer songs, less famous ones, another map. We follow this listener now.

## 7. Four methods, one catalogue

**Avcı, 2:35 ile 3:10 arası**

Özet: Dört liste bu dinleyici için gerçek ilk 10. Çizgi aynı şarkıyı birleştirir. İlk üç listede 9 şarkı ortak; bu yüzden birleştirme kuralı gerekli. Fareyle bir şarkıyı gösterince bütün listelerde parlar.

1. Four methods rank the songs for this listener. Collaborative: people with similar histories lead to new songs.
2. Taste-aware lowers very popular songs, more so for listeners who go their own way.
3. Content compares genre and sound.
4. Repeat brings back songs the listener already knows. The first three share nine of their ten songs here, so we need a rule.

## 8. The mixed hybrid: they take turns

**Avcı, 3:10 ile 4:00 arası**

Özet: Motorlar sırayla şarkı koyar, listede olan atlanır (üstü çizilir). 4. ve 8. sıra tanıdık şarkının. Eğitilen ağırlık yok. Yambda'da sıra 3, 6, 9.

1. The rule is simple: they take turns, like people at a table. Collaborative puts its best song first.
2. Then taste, then content. If a song is already in the list, the engine skips it and offers its next one.
3. Places four and eight belong to the repeat engine. They are spread out, so familiar songs do not sit on top together.
4. The result: eight new songs, two familiar ones. And for every place we can say which engine chose it.

## 9. Question 1: how should we use the count?

**Selçuk, 4:00 ile 4:30 arası**

Özet: Ham sayı üç sette de en düşük; fark yalnız Yambda'da anlamlı. ItemKNN üç sette en iyi recall, LFM'de en iyi NDCG. Farklar küçük, çubuklar sıfırdan başlıyor. Alttaki aralık çizgiyi kesiyorsa fark net değil. Sorulursa: Music4All'da logaritma-ham farkının aralığı sıfırı kesmiyor ama Holm düzeltmesinden sonra anlamlı olan yalnız Yambda. ItemKNN Music4All'da logaritmayla aynı (fark 0,000007).

1. Question one. The raw count is the lowest of the three on every dataset. The logarithm, and simply played or not, are almost equal.
2. An honest note: ItemKNN, a simple neighbour model, is a strong rival. It has the best recall on all three.

## 10. Questions 2 and 3: taste and content

**Selçuk, 4:30 ile 5:00 arası**

Özet: Zevk popülerliği biraz düşürür, doğruluk aynı. İçerik doğruluğu artırmaz: olumsuz bulguyu açıkça söyle.

1. Question two: taste makes the list less mainstream, from 0.745 to 0.727 on LFM, and accuracy stays the same.
2. Question three: content does not change accuracy either. These engines change which songs we show, not how high we score.

## 11. Question 4: how many familiar songs?

**Selçuk, 5:00 ile 5:30 arası**

Özet: Tekrar payı arttıkça doğruluk 3-4 katına çıkar, yeni şarkı payı sıfıra iner. İki grafik birlikte okunur. Fareyle grafikte gezince on sıralık liste ve sayılar değişir.

1. Question four. We turn the repeat share up from zero to one hundred percent, and accuracy climbs to about three or four times the start.
2. But the share of new songs falls to almost zero. So we always read these two lines together.

## 12. What the mixed hybrid really gives

**Selçuk, 5:30 ile 6:15 arası**

Özet: %52-56 artış tekrar sıralarından gelir. Aynı tekrarlar verilen CF bizi geçer. İddia: daha doğru model değil, dengeli ve açıklanabilir liste.

1. Against plain collaborative filtering, our mix lifts NDCG by 52 to 56 percent on all three datasets.
2. But take the repeat places out, and it scores the same as collaborative filtering.
3. Give collaborative filtering the same repeats, and it scores even higher than our mix.
4. So we do not claim a more accurate model. We claim a balanced list, with a reason for every place.

## 13. Live demo

**Avcı, 6:15 ile 8:15 arası**

Özet: D: demo slaytın içinde açılır. Dönüş: alttaki 'Back to the slides' düğmesi (demoya tıkladıktan sonra klavye demodadır).

1. Let us see it live. I choose a listener, and here are the ten places with the engine and the reason for each. I open one song and show why it is here. I move the familiar slider, and the list changes. Now I add a song, and the list is computed again. The merge rule is the one from the report. The slider and adding songs are demo features, we did not evaluate them.

Demo adımları:

- 0:00 Dinleyici seç, 'See recommendations'
- 0:25 Bir şarkının nedenini aç (istersen Enter the track)
- 0:55 Tanıdık ayarını oynat
- 1:15 Şarkı ekle, liste değişsin
- 1:45 Değerlendirilmeyenleri söyle, 'Back to the slides'

## 14. Where our evidence ends

**Tercüman, 8:15 ile 8:30 arası**

Özet: Sınırları kısaca say; demo ayarlarının değerlendirilmediğini tekrar et.

1. Our evidence has limits. The tests are offline, two datasets share one source, and the models need songs they have seen in training.

## 15. What to remember

**Tercüman, 8:30 ile 9:00 arası**

Özet: Üç sonuç, sonra gelecek iş. Açılıştaki halka geri geldi.

1. Three things to remember. The raw count is the weakest way to read plays. Familiar songs lift the score, so report discovery next to it. And taking turns gives a list we can explain.
2. Next: ItemKNN with our model, a repeat share for each listener, and real users. Thank you!

## 16. Questions

**Everyone, 9:00 ile 11:00 arası**

Özet: A: soru panosu, 1-9: soru. R: sonuçlar, Q: araştırma soruları, D: demo. Her üye cevap verebilmeli.

1. We are happy to take your questions.
