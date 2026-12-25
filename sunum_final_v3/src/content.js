// What is said and when. say: one paragraph for each step (spoken, English). tr: the point of the scene, for the speaker. cue: what to do (demo).
"use strict";
const PLAYS = DATA.plays;
const TALK = [
  { id: "title", who: "Tercüman", sec: 10, title: "Beyond Listening Counts", say: ["Hello, we are Group A. Our question: when you play a song fifty times, what should a recommender do with that number?"], tr: "Halkayı burada anlatma; 2. sahnede açıklanıyor. Tek soru: 50 kez dinlemek ne anlama gelmeli?" },
  { id: "problem", who: "Tercüman", sec: 40, title: "Plays are not ratings", say: [
    "This is one real listener. Every ray is a song, and the longest one was played 127 times. Music services do not get stars, they get plays. And most plays are repeats: 70 to 79 percent in our three datasets.",
    "A list that only repeats your favourites scores very well, and shows you almost nothing new.",
    "A list with only new songs is fresh, but it ignores what you love. We want one list where both have a place."], tr: "Halka: 307 şarkı, 3.421 dinleme; ışının boyu dinleme sayısı. Fareyle bir iki ışını göster: yandaki sayı ve şarkı adı değişir; fare çekilince 127 geri gelir. Dinlemelerin %70-79'u tekrar. Yalnız favori listesi yüksek puan alır ama yeni bir şey göstermez. İkisine de yer olan tek liste istiyoruz." },
  { id: "paths", who: "Tercüman", sec: 35, title: "Four ideas, studied apart", say: [
    "Four ideas can help, and each has been studied. Hu turned counts into confidence. Kowald looked at listeners beyond the mainstream. Moscati and Tamm used content. Tran studied repeat listening.",
    "In the studies we compared, no one puts all four in one test. We do, with four questions: the count, taste, content, and how many familiar songs."], tr: "Dört fikir ayrı ayrı çalışılmış; karşılaştırdığımız çalışmalarda dördünü tek testte sınayan yok. Boşluk bu. Her ışık raporun Tablo I'inden; dört sütun = dört araştırma sorusu." },
  { id: "data", who: "Tercüman", sec: 20, title: "Three public datasets", say: [
    "We use three public datasets. Music4All-Onion is the largest, with 202 million plays. LFM-BeyMS has mainstream and beyond-mainstream listeners. Yambda comes from Yandex Music, without content data."], tr: "Üç açık veri seti; nokta sayısı dinleme sayısıyla orantılı. Yambda'da içerik verisi yok, bu yüzden içerik sorusu iki sette." },
  { id: "protocol", who: "Selçuk", sec: 35, title: "First cut, then learn", say: [
    "We sort every history by time and cut it. The first 80 percent is for learning, the last 20 percent is the hidden test.",
    "Only after the cut do we filter rare songs. Popularity and taste also come from the learning part only, so nothing leaks from the future.",
    "Then every model ranks the full catalogue. Settings come from validation data, and we run five seeds."], tr: "Sıra önemli: önce zamana göre böl, sonra yalnız öğrenme kısmında 5'ten az dinlenenleri ele. Tüm katalog sıralanır, 12 deneme, 5 tohum." },
  { id: "listener", who: "Avcı", sec: 15, title: "A listener as a map of mood", say: [
    "This is one listener as a map of mood: sad to happy, calm to energetic. Every point is a song.",
    "And this is another one: fewer songs, less famous ones, another map. We follow this listener now."], tr: "Her nokta bir şarkı, büyük nokta çok dinlenen şarkı. Fareyle bir noktayı gösterince adı çıkar. Gerçek, anonim profiller. Bundan sonra niş dinleyiciyi izliyoruz." },
  { id: "engines", who: "Avcı", sec: 35, title: "Four methods, one catalogue", say: [
    "Four methods rank the songs for this listener. Collaborative: people with similar histories lead to new songs.",
    "Taste-aware lowers very popular songs, more so for listeners who go their own way.",
    "Content compares genre and sound.",
    "Repeat brings back songs the listener already knows. The first three share nine of their ten songs here, so we need a rule."], tr: "Dört liste bu dinleyici için gerçek ilk 10. Çizgi aynı şarkıyı birleştirir. İlk üç listede 9 şarkı ortak; bu yüzden birleştirme kuralı gerekli. Fareyle bir şarkıyı gösterince bütün listelerde parlar." },
  { id: "merge", who: "Avcı", sec: 50, title: "The mixed hybrid: they take turns", say: [
    "The rule is simple: they take turns, like people at a table. Collaborative puts its best song first.",
    "Then taste, then content. If a song is already in the list, the engine skips it and offers its next one.",
    "Places four and eight belong to the repeat engine. They are spread out, so familiar songs do not sit on top together.",
    "The result: eight new songs, two familiar ones. And for every place we can say which engine chose it."], tr: "Motorlar sırayla şarkı koyar, listede olan atlanır (üstü çizilir). 4. ve 8. sıra tanıdık şarkının. Eğitilen ağırlık yok. Yambda'da sıra 3, 6, 9." },
  { id: "rq1", who: "Selçuk", sec: 30, title: "Question 1: how should we use the count?", short: "Question 1", say: [
    "Question one. The raw count is the lowest of the three on every dataset. The logarithm, and simply played or not, are almost equal.",
    "An honest note: ItemKNN, a simple neighbour model, is a strong rival. It has the best recall on all three."], tr: "Ham sayı üç sette de en düşük; fark yalnız Yambda'da anlamlı. ItemKNN üç sette en iyi recall, LFM'de en iyi NDCG. Farklar küçük, çubuklar sıfırdan başlıyor. Alttaki aralık çizgiyi kesiyorsa fark net değil. Sorulursa: Music4All'da logaritma-ham farkının aralığı sıfırı kesmiyor ama Holm düzeltmesinden sonra anlamlı olan yalnız Yambda. ItemKNN Music4All'da logaritmayla aynı (fark 0,000007)." },
  { id: "rq23", who: "Selçuk", sec: 30, title: "Questions 2 and 3: taste and content", short: "Questions 2 and 3", say: [
    "Question two: taste makes the list less mainstream, from 0.745 to 0.727 on LFM, and accuracy stays the same.",
    "Question three: content does not change accuracy either. These engines change which songs we show, not how high we score."], tr: "Zevk popülerliği biraz düşürür, doğruluk aynı. İçerik doğruluğu artırmaz: olumsuz bulguyu açıkça söyle." },
  { id: "rq4", who: "Selçuk", sec: 30, title: "Question 4: how many familiar songs?", short: "Question 4", say: [
    "Question four. We turn the repeat share up from zero to one hundred percent, and accuracy climbs to about three or four times the start.",
    "But the share of new songs falls to almost zero. So we always read these two lines together."], tr: "Tekrar payı arttıkça doğruluk 3-4 katına çıkar, yeni şarkı payı sıfıra iner. İki grafik birlikte okunur. Fareyle grafikte gezince on sıralık liste ve sayılar değişir." },
  { id: "mixed", who: "Selçuk", sec: 45, title: "What the mixed hybrid really gives", short: "Mixed hybrid", say: [
    "Against plain collaborative filtering, our mix lifts NDCG by 52 to 56 percent on all three datasets.",
    "But take the repeat places out, and it scores the same as collaborative filtering.",
    "Give collaborative filtering the same repeats, and it scores even higher than our mix.",
    "So we do not claim a more accurate model. We claim a balanced list, with a reason for every place."], tr: "%52-56 artış tekrar sıralarından gelir. Aynı tekrarlar verilen CF bizi geçer. İddia: daha doğru model değil, dengeli ve açıklanabilir liste." },
  { id: "demo", who: "Avcı", sec: 120, title: "Live demo", say: [
    "Let us see it live. I choose a listener, and here are the ten places with the engine and the reason for each. I open one song and show why it is here. I move the familiar slider, and the list changes. Now I add a song, and the list is computed again. The merge rule is the one from the report. The slider and adding songs are demo features, we did not evaluate them."], tr: "D: demo slaytın içinde açılır. Dönüş: alttaki 'Back to the slides' düğmesi (demoya tıkladıktan sonra klavye demodadır).",
    cue: ["0:00 Dinleyici seç, 'See recommendations'", "0:25 Bir şarkının nedenini aç (istersen Enter the track)", "0:55 Tanıdık ayarını oynat", "1:15 Şarkı ekle, liste değişsin", "1:45 Değerlendirilmeyenleri söyle, 'Back to the slides'"] },
  { id: "limits", who: "Tercüman", sec: 15, title: "Where our evidence ends", say: [
    "Our evidence has limits. The tests are offline, two datasets share one source, and the models need songs they have seen in training."], tr: "Sınırları kısaca say; demo ayarlarının değerlendirilmediğini tekrar et." },
  { id: "close", who: "Tercüman", sec: 30, title: "What to remember", say: [
    "Three things to remember. The raw count is the weakest way to read plays. Familiar songs lift the score, so report discovery next to it. And taking turns gives a list we can explain.",
    "Next: ItemKNN with our model, a repeat share for each listener, and real users. Thank you!"], tr: "Üç sonuç, sonra gelecek iş. Açılıştaki halka geri geldi." },
  { id: "questions", who: "Everyone", sec: 120, title: "Questions", say: ["We are happy to take your questions."], tr: "A: soru panosu, 1-9: soru. R: sonuçlar, Q: araştırma soruları, D: demo. Her üye cevap verebilmeli." }
];
const SETS = DATA.order.map(k => ({ key: k, ...DATA.sets[k] })), SHORT = { m4a: "Music4All", lfm: "LFM-BeyMS", yambda: "Yambda" };
const ENGINE = { cf: ["People like you", "Listeners with similar histories"], taste: ["Your side of the charts", "Lowers very popular songs"], content: ["Songs that sound alike", "Genre and audio features"], repeat: ["Songs you know", "Ranked by the model"] };
const ASK = { cf: ["Question 1", "How should we use the count?"], taste: ["Question 2", "Does taste help?"], content: ["Question 3", "Does content help?"], repeat: ["Question 4", "How many familiar songs?"] };
const ABOUT = { m4a: "The largest, with genre and sound", lfm: "Half of them beyond the mainstream", yambda: "Yandex Music, no content data" };
const REMEMBER = [["Do not trust the raw count", "Lowest of three on every dataset, by a little"], ["Familiar songs lift the score", "So report discovery next to accuracy"], ["Taking turns can be explained", "Every place has an engine and a reason"]];
const NEXT = ["Combine ItemKNN with ALS", "A repeat share for each listener", "A test with real users"];
const LIMITS = [["Data", "Two of the three datasets come from Last.fm"], ["Evaluation", "Offline only: no listener has judged the lists"], ["Model", "Only songs seen often enough in training"], ["Demo", "Slider, added songs, uploads: not evaluated"]];
const DEMO_STEPS = ["Choose a listener", "Ask why a song is there", "Move the familiar slider", "Add or play a song", "Watch the list change"];
