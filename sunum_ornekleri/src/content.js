// What is said and when. Every deck uses the same scenes, steps and seconds, so the team can choose a look and keep the script.
// say: one paragraph for each step. tr: the point of the scene in Turkish, for the speaker.
"use strict";
const DEMO_URL = "../demo/index.html", QUESTION = "What should a play count mean?";
const TALK = [
  { id: "title", who: "Tercüman", sec: 15, title: "Beyond Listening Counts", say: ["Hello, we are Group A. Our project starts with one question: when you play a song fifty times, what should a recommender do with that number?"], tr: "Tek soru: Bir şarkıyı 50 kez dinlediysen sistem bu sayıyı nasıl kullanmalı?" },
  { id: "problem", who: "Tercüman", sec: 40, title: "Plays are not ratings", say: [
    "Music services do not get stars. They get plays. And most plays are repeats: in our three datasets, between 70 and 79 percent of all plays are songs the listener has already played.",
    "So here is a list that only repeats your favourites. It scores very well, and it shows you nothing new.",
    "And here is a list with only new songs. It is fresh, but it ignores what you love. We want one list of ten where both have a place."], tr: "Dinlemelerin %70-79'u tekrar. Yalnız favori listesi yüksek puan alır ama yeni bir şey göstermez. İkisine de yer olan bir liste istiyoruz." },
  { id: "literature", who: "Tercüman", sec: 30, title: "Four ideas, studied apart", say: [
    "Four ideas help here, and each has been studied. Hu and colleagues turned counts into confidence. Kowald and colleagues looked at listeners beyond the mainstream. Moscati and Tamm used the sound and the tags of a song. Tran studied repeat listening.",
    "But in the studies we compared, no one puts all four into one test. That is the gap we work on."], tr: "Dört fikir ayrı ayrı çalışılmış. Karşılaştırdığımız çalışmalarda dördünü tek düzende sınayan yok. Boşluk bu." },
  { id: "data", who: "Tercüman", sec: 45, title: "Three datasets, one rule for time", say: [
    "We use three public datasets. Music4All-Onion is the largest, with 116 thousand listeners and 202 million plays. LFM-BeyMS has mainstream and beyond-mainstream listeners. Yambda comes from Yandex Music.",
    "We cut every listener's history by time. The system learns from the first 80 percent. The last 20 percent is the test, and it stays hidden.",
    "Popularity, taste and all filters are also computed only from the learning part. So nothing from the future leaks into the past."], tr: "Üç açık veri seti. Her dinleyicinin geçmişi zamana göre bölünür: ilk %80 öğrenme, son %20 sınav. Gelecekten bilgi sızmaz." },
  { id: "engines", who: "Avcı", sec: 30, title: "Four engines", say: [
    "Our system has four engines. The first one is collaborative: people with similar histories lead to new songs.",
    "The second is taste-aware. It lowers very popular songs, and it does this more for listeners who go their own way.",
    "The third one compares content: genre and sound.",
    "The fourth is repeat: songs the listener already knows, ranked by the model."], tr: "Dört motor: benzer dinleyiciler, zevk (popülerliği düşürür), içerik (tür ve ses), tekrar (bilinen şarkılar)." },
  { id: "merge", who: "Avcı", sec: 50, title: "The mixed hybrid: they take turns", say: [
    "How do four lists become one? They take turns, like people at a table. Collaborative puts its best song first, then taste, then content.",
    "If a song is already in the list, the engine skips it and offers its next one.",
    "Places four and eight belong to the repeat engine. They are spread out, so that familiar songs do not sit on top together.",
    "The result has ten places: eight new songs and two familiar ones. And for every place we can say which engine chose it."], tr: "Motorlar sırayla şarkı koyar, listede olan atlanır. 4. ve 8. sıra tanıdık şarkının. Sonuç: 8 yeni, 2 tanıdık; her sıranın nedeni belli." },
  { id: "protocol", who: "Selçuk", sec: 20, title: "One fair test for every model", say: [
    "How do we test this? Every model ranks the full catalogue, not a small sample. Settings are chosen on validation data, with the same small budget for everyone.",
    "Then we run the test with five random seeds, and we compare the models listener by listener with a paired significance test."], tr: "Her model tüm kataloğu sıralar. Ayarlar doğrulama verisinde seçilir. Test 5 tohumla koşulur, farklar dinleyici bazında sınanır." },
  { id: "rq1", who: "Selçuk", sec: 35, title: "Question 1: how should we use the count?", short: "Question 1", say: [
    "Question one: how should the count enter the model? The raw number is the lowest of the three on every dataset. The logarithm, and simply played or not, are almost equal. So that you played it says more than how often.",
    "And an honest note: a simple neighbour model, ItemKNN, is a strong baseline. It has the best recall on all three datasets, and the best NDCG on LFM."], tr: "Ham sayı üç veride de en düşük. Log ile dinledi/dinlemedi neredeyse eşit. Basit ItemKNN güçlü: üç veride de en iyi recall." },
  { id: "rq23", who: "Selçuk", sec: 35, title: "Questions 2 and 3: taste and content", short: "Questions 2 and 3", say: [
    "Question two: does taste help? On LFM the average popularity of the list goes down, from 0.745 to 0.727, and accuracy stays the same.",
    "Question three: does content help? Accuracy does not move here either. So these two engines change which songs we show, not how high we score."], tr: "Zevk popülerliği düşürür, doğruluk aynı kalır. İçerik de doğruluğu değiştirmez. Yani hangi şarkının göründüğünü değiştirirler." },
  { id: "rq4", who: "Selçuk", sec: 35, title: "Question 4: how many familiar songs?", short: "Question 4", say: [
    "Question four: how many familiar songs? We turn the repeat share up from zero to one hundred percent. Accuracy climbs, to about three or four times the start.",
    "But at the same time the share of new songs falls to almost zero. So a high score alone can mean a list with nothing new. We always read these two lines together."], tr: "Tekrar payı arttıkça doğruluk 3-4 katına çıkar ama yeni şarkı payı sıfıra iner. İki çizgi birlikte okunur." },
  { id: "mixed", who: "Selçuk", sec: 50, title: "What the mixed hybrid really gives", short: "Mixed hybrid", say: [
    "Now our mixed hybrid. Against plain collaborative filtering, NDCG goes up by 52 to 56 percent on all three datasets.",
    "But look closer. If we take the repeat places out, the mix scores the same as plain collaborative filtering.",
    "And if we give plain collaborative filtering the same number of familiar songs, it scores even higher than our mix.",
    "So we do not claim a more accurate model. We claim a balanced list: mostly new songs, some familiar ones, and a reason for every place."], tr: "%52-56 artış tekrar sıralarından gelir. Aynı tekrar payı verilen CF daha yüksek puan alır. İddiamız daha doğru model değil, dengeli ve açıklanabilir liste." },
  { id: "demo", who: "Avcı", sec: 120, title: "Live demo", say: [
    "Let us see it live. I choose a listener, and here are the ten places, with the engine and the reason for each. I open one song and show why it is here. Then I move the familiar slider, and the list changes. Now I add a song, or I play one, and the list is computed again from the new history. The rule is the one from the report. Adding songs and the slider are demo features, we did not evaluate them."], tr: "D tuşu demoyu açar. Sıra: dinleyici seç, bir şarkının nedenini göster, tanıdık ayarını oynat, şarkı ekle ya da çal, listenin değiştiğini göster. Şarkı ekleme ve kaydırıcı değerlendirilmedi." },
  { id: "close", who: "Tercüman", sec: 35, title: "What to remember", say: [
    "Three things to remember. That you played a song says more than how often. Familiar songs lift the score, so discovery must be reported next to it. And taking turns gives a list that we can explain.",
    "Our tests are offline, and only with songs the system has seen before. Next, we would combine ItemKNN with our model, set the repeat share for each listener, and test with real users. Thank you!"], tr: "Üç sonuç, sonra sınırlar ve gelecek iş: ItemKNN ile birleştirme, kişiye özel tekrar payı, gerçek kullanıcı testi." },
  { id: "questions", who: "Everyone", sec: 120, title: "Questions", say: ["We are happy to take your questions. (A opens the question board, 1 to 9 choose a question.)"], tr: "A tuşu soru panosunu açar. Her üye cevap verebilmeli." }
];
// The sentences that stand on the slides, so that all decks say the same thing.
const SETS = DATA.order.map(k => ({ key: k, ...DATA.sets[k] })), SHORT = { m4a: "Music4All", lfm: "LFM-BeyMS", yambda: "Yambda" };
const ENGINE = { cf: ["People like you", "Listeners with similar histories"], taste: ["Your side of the charts", "Lowers very popular songs"], content: ["Songs that sound alike", "Genre and audio features"], repeat: ["Songs you know", "Ranked by the model"] };
const REMEMBER = [["Played or not beats how often", "Raw counts are lowest on all three datasets"], ["Familiar songs lift the score", "So report discovery next to accuracy"], ["Taking turns can be explained", "Every place has an engine and a reason"]];
const NEXT = ["Combine ItemKNN with ALS", "A repeat share for each listener", "A test with real users"], LIMITS = ["Offline tests only", "Only songs seen in training"];
const DEMO_STEPS = ["Choose a listener", "Ask why a song is there", "Move the familiar slider", "Add or play a song", "Watch the list change"];
