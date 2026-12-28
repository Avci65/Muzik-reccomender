// What is said and when. say: one paragraph for each step (spoken, Turkish; the slides are English). tr: a hint for the speaker. cue: what to do (demo).
"use strict";
const PLAYS = DATA.plays;
const TALK = [
  { id: "title", who: "Tercüman", sec: 10, title: "Beyond Listening Counts", say: ["Merhaba, biz Grup A. Bir şarkıyı elli kez dinlediniz. Öneri sistemi bu sayıyla ne yapmalı? Bizim sorumuz bu."], tr: "Halkayı burada anlatma, 2. sahnede açıklanıyor." },
  { id: "problem", who: "Tercüman", sec: 40, title: "Plays are not ratings", say: [
    "Bu gerçek bir dinleyici. Her çizgi bir şarkı. En uzunu 127 kez dinlenmiş. Müzikte yıldız vermiyoruz, sadece dinliyoruz. Ve çoğu zaman aynı şarkılara dönüyoruz. Verimizde dinlemelerin yüzde 70 ile 79'u tekrar.",
    "Hep sevdiği şarkıları önerirsek puanımız yükselir. Ama yeni bir şey göstermeyiz.",
    "Hep yeni şarkı önerirsek de sevdiklerini unuturuz. Biz ikisini tek listede istiyoruz."], tr: "Fareyle bir iki çizgiyi göster: sayı ve şarkı adı değişir. Halkada 307 şarkı, 3.421 dinleme var. Üç veri setinde tekrar oranı %70-79." },
  { id: "paths", who: "Tercüman", sec: 35, title: "Four ideas, studied apart", say: [
    "Bunun için dört fikir var: dinleme sayısı, kişinin zevki, şarkının içeriği ve tekrar. Hepsi daha önce çalışılmış.",
    "Ama karşılaştırdığımız çalışmalarda dördünü birlikte deneyen yok. Biz dördünü aynı testte denedik. Her fikir için bir soru sorduk."], tr: "Yazarların adını okumana gerek yok, slaytta yazıyor. Sorulursa: Hu dinleme sayısı, Kowald zevk, Moscati ve Tamm içerik, Tran tekrar." },
  { id: "data", who: "Tercüman", sec: 20, title: "Three public datasets", say: ["Üç açık veri seti kullandık. En büyüğü Music4All-Onion. Yalnız öğrenme kısmında 202 milyon dinleme var. LFM'de ana akım dışı dinleyiciler de var. Yambda, Yandex Music'ten geliyor, onda içerik bilgisi yok."], tr: "Test kısmıyla birlikte Music4All'da yaklaşık 253 milyon dinleme var. Yambda'da içerik verisi olmadığı için içerik sorusu iki sette denendi." },
  { id: "protocol", who: "Selçuk", sec: 35, title: "First cut, then learn", say: [
    "Önce dinlemeleri zamana göre sıraladık. İlk yüzde 80 ile öğrendik, son yüzde 20'yi test için sakladık.",
    "Az dinlenen şarkıları bu bölmeden sonra eledik. Yani model gelecekten hiçbir şey görmedi.",
    "Sonra her model bütün şarkıları sıraladı. Sonuçlara iki türlü baktık: önce yalnız yeni şarkılar, sonra bütün şarkılar."], tr: "Aynı modelin 9. sahnede 0,093, 12. sahnede 0,087 almasının nedeni bu iki bakış. Sorulursa: öğrenme kısmında 5'ten az dinlenen şarkılar elendi. Ayarlar doğrulama verisinde en çok 12 denemeyle seçildi, 5 farklı tohumla çalıştırıldı." },
  { id: "listener", who: "Avci", sec: 15, title: "A listener as a map of mood", say: [
    "Bu harita bir dinleyicinin müziği. Her nokta bir şarkı.",
    "Bu da başka biri. Daha az bilinen şarkılar dinliyor. Şimdi onu izleyeceğiz."], tr: "Sağa doğru mutlu, yukarı doğru enerjik. Büyük nokta çok dinlenen şarkı. Fareyle gösterince adı çıkar. Profiller gerçek ve anonim." },
  { id: "engines", who: "Avci", sec: 35, title: "Four methods, one catalogue", say: [
    "Bu dinleyici için dört yöntem öneri yapıyor. Birincisi, benzer kişilerin dinlediklerine bakıyor.",
    "İkincisi zevke bakıyor, çok popüler şarkıları biraz geri çekiyor.",
    "Üçüncüsü tür ve ses benzerliğine bakıyor.",
    "Dördüncüsü bildiği şarkıları geri getiriyor. İlk üç liste birbirine çok benziyor, on şarkının dokuzu aynı. Bu yüzden bir kural gerekiyor."], tr: "Listeler bu dinleyici için gerçek ilk 10. Çizgiler aynı şarkıyı birleştirir. Fareyle bir şarkıyı gösterince bütün listelerde parlar." },
  { id: "merge", who: "Avci", sec: 50, title: "The mixed hybrid: they take turns", say: [
    "Kuralımız basit: yöntemler sırayla şarkı koyuyor. İlk şarkıyı benzer dinleyiciler yöntemi koyuyor.",
    "Sonra zevk, sonra içerik. Şarkı zaten listedeyse o yöntem sıradaki şarkısını veriyor.",
    "Dördüncü ve sekizinci sıra tanıdık şarkıların. Böylece hepsi en üste yığılmıyor.",
    "Sonuç: sekiz yeni, iki tanıdık şarkı. Her şarkıyı hangi yöntemin seçtiğini de biliyoruz."], tr: "Acele etme, projenin ana fikri bu. Sorulursa: eğitilen bir ağırlık yok. Yambda'da tanıdık şarkı sıraları 3, 6 ve 9." },
  { id: "rq1", who: "Selçuk", sec: 30, title: "Question 1: how should we use the count?", short: "Question 1", say: [
    "Birinci soru: dinleme sayısını nasıl kullanalım? Sayıyı olduğu gibi kullanınca sıralama puanı üç sette de en düşük çıktı. Diğer iki yol neredeyse aynı.",
    "Bir de basit bir rakibimiz var: ItemKNN. Şarkı bulmada ortalaması üç sette de en yüksek. Bunu saklamıyoruz."], tr: "Sıralama puanı NDCG. Recall'da ham sayı Music4All'da üç ayarın en iyisi, o yüzden 'her ölçüde en kötü' deme. Diğer iki yol: logaritma ve 'dinledi / dinlemedi'. 'Şarkı bulma' burada recall. Farklar küçük. Sorulursa: ham sayı ile logaritma farkı, düzeltmeden (Holm) sonra yalnız Yambda'da anlamlı. ItemKNN'in recall üstünlüğü yalnız LFM'de anlamlı; orada NDCG'de de en iyi." },
  { id: "rq23", who: "Selçuk", sec: 30, title: "Questions 2 and 3: taste and content", short: "Questions 2 and 3", say: [
    "İkinci soru zevk. Liste biraz daha az popüler oldu, doğruluk değişmedi.",
    "Üçüncü soru içerik. O da doğruluğu artırmadı, hatta LFM'de çok az düşürdü. Yani bu ikisi puanı değil, gösterilen şarkıları değiştiriyor."], tr: "Sağdaki liste tek bir dinleyici: zevk ayarı artınca üç popüler şarkı birer sıra geriliyor, on şarkı aynı kalıyor. Soldaki grafikte çizgi 'değişiklik yok' demek: renkli nokta popülerlik, beyaz nokta doğruluk. Popülerlik LFM'de 0,745'ten 0,727'ye indi. Olumsuz sonucu rahatça söyle, bu bir bulgu." },
  { id: "rq4", who: "Selçuk", sec: 30, title: "Question 4: how many familiar songs?", short: "Question 4", say: [
    "Dördüncü soru: listede kaç tanıdık şarkı olsun? Tanıdık şarkı arttıkça doğruluk üç dört katına çıkıyor.",
    "Ama yeni şarkı neredeyse hiç kalmıyor. Bu yüzden iki çizgiye birlikte bakıyoruz."], tr: "Hepsi tanıdık olunca Music4All 0,313; 2. sahnedeki 0,472 ise şarkıları dinleme sayısına göre sıralıyor, o yüzden farklı. Fareyle grafikte gez: on sıralık liste ve sayılar değişir." },
  { id: "mixed", who: "Selçuk", sec: 45, title: "What the mixed hybrid really gives", short: "Mixed hybrid", say: [
    "Peki karma listemiz ne kazandırdı? Yalnız benzer dinleyicilere bakan modele göre puan yüzde 52 ile 56 arasında arttı.",
    "Ama tanıdık şarkıları çıkarınca neredeyse fark kalmıyor.",
    "O modele de aynı sayıda tanıdık şarkı verince bizi geçiyor.",
    "Çünkü o, tanıdık şarkıları çoğunlukla en üste koyuyor. Biz araya serpiyoruz, yeni şarkılar da görünsün diye. Yani daha doğru bir model yaptık demiyoruz. Dengeli ve nedeni belli bir liste yaptık diyoruz."], tr: "Puan burada NDCG, artış üç sette de var. Son figür: çubuk o sıranın puandaki değeri, mor kısım orada ne sıklıkla tanıdık şarkı olduğu. En önemli dürüstlük anı bu: son cümleyi yavaş söyle." },
  { id: "demo", who: "Avci", sec: 120, title: "Live demo", say: ["Şimdi canlı görelim. Bir dinleyici seçiyorum. On öneri geldi, yanında hangi yöntemin seçtiği yazıyor. Birini açıyorum, neden önerildiği burada. Tanıdık şarkı sayısını artırıyorum, liste değişiyor. Şimdi bir şarkı ekliyorum, öneriler yeniden hesaplanıyor. Birleştirme kuralı rapordakiyle aynı. Bu ayar ve şarkı ekleme sadece demo için, onları ölçmedik."], tr: "D: demo slaytın içinde açılır. Dönüş: alttaki 'Back to the slides' düğmesi (demoya tıkladıktan sonra klavye demodadır). Cümleleri yaptığın işle birlikte söyle, arada sus ve göster.",
    cue: ["0:00 Dinleyici seç, 'See recommendations'", "0:25 Bir şarkının nedenini aç (istersen Enter the track)", "0:55 Tanıdık ayarını oynat", "1:15 Şarkı ekle, liste değişsin", "1:45 Değerlendirilmeyenleri söyle, 'Back to the slides'"] },
  { id: "limits", who: "Tercüman", sec: 15, title: "Where our evidence ends", say: ["Sınırlarımız da var. Gerçek kullanıcıyla denemedik. İki veri setimiz aynı kaynaktan geliyor. Şarkıları dile göre dengelemedik; Türkçe müzikte ne kadar iyi olduğunu ölçmedik. Yeni çıkan şarkıyı da öneremiyoruz."], tr: "Türkçe şarkı sorulursa: A, sonra 0 tuşu. Ortak kaynak Last.fm. Demo ayarlarının ölçülmediği slaytta yazıyor." },
  { id: "close", who: "Tercüman", sec: 30, title: "What to remember", say: [
    "Üç şey aklınızda kalsın. Dinleme sayısını olduğu gibi kullanmayın. Tanıdık şarkı puanı artırır, o yüzden yeni şarkı oranına da bakın. Sırayla seçmek listeyi açıklanabilir yapar.",
    "Sırada ItemKNN'i modelimize katmak ve gerçek kullanıcılarla denemek var. Teşekkür ederiz."], tr: "Halka her cümleyi gösteriyor, yaklaşık 11 saniye sürer: önce logaritma (127 dinleme 4,9 olur), sonra mor renkte tekrarlar, sonra listenin on sırası. Bu sürede ilk paragrafı söyle, sonra ilerle. Gelecek işlerden üçüncüsü slaytta: her dinleyiciye ayrı tekrar oranı." },
  { id: "questions", who: "Everyone", sec: 120, title: "Questions", say: ["Sorularınızı alabiliriz."], tr: "A: soru panosu, 1-9 ve 0: soru. R: sonuçlar, Q: araştırma soruları, D: demo. Her üye cevap verebilmeli." }
];
const SETS = DATA.order.map(k => ({ key: k, ...DATA.sets[k] })), SHORT = { m4a: "Music4All", lfm: "LFM-BeyMS", yambda: "Yambda" };
const ENGINE = { cf: ["People like you", "Listeners with similar histories"], taste: ["Your side of the charts", "Lowers very popular songs"], content: ["Songs that sound alike", "Genre and audio features"], repeat: ["Songs you know", "Ranked by the model"] };
const ASK = { cf: ["Question 1", "How should we use the count?"], taste: ["Question 2", "Does taste help?"], content: ["Question 3", "Does content help?"], repeat: ["Question 4", "How many familiar songs?"] };
const ABOUT = { m4a: "The largest, with genre and sound", lfm: "Half of them beyond the mainstream", yambda: "Yandex Music, no content data" };
const REMEMBER = [["Do not trust the raw count", "Lowest NDCG of the three on every dataset, by a little"], ["Familiar songs lift the score", "So report discovery next to accuracy"], ["Taking turns can be explained", "Every place has an engine and a reason"]];
const NEXT = ["Combine ItemKNN with ALS", "A repeat share for each listener", "A test with real users"];
const LIMITS = [["Data", "Two of three datasets from Last.fm, languages not balanced"], ["Evaluation", "Offline only: no listener has judged the lists"], ["Model", "Only songs seen often enough in training"], ["Demo", "Slider, added songs, uploads: not evaluated"]];
const DEMO_STEPS = ["Choose a listener", "Ask why a song is there", "Move the familiar slider", "Add or play a song", "Watch the list change"];
