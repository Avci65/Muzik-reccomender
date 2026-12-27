// Turkish strings for index.html and recommend.html, and for the few strings of results.html that are not in its
// own T.tr dictionary. The body of results.html stays translated by T in that file.
// A string with no entry here stays in English. Track and artist names, numbers and metric names are not translated.
(function () {
  "use strict";
  if (!(window.DemoFxConfig && window.DemoFxConfig.i18n)) return;

  const MOOD = { "All moods": "Tüm ruh halleri", "Intense": "Yoğun", "Happy and energetic": "Mutlu ve enerjik", "Melancholic": "Melankolik", "Relaxed": "Sakin",
    "intense": "yoğun", "happy and energetic": "mutlu ve enerjik", "melancholic": "melankolik", "relaxed": "sakin" };
  const SOURCE = { "Collaborative": "İşbirlikçi", "Taste-aware": "Zevke duyarlı", "Content": "İçerik", "Repeat": "Tekrar" };
  const ORDER = { "collaborative": "işbirlikçi", "taste-aware": "zevke duyarlı", "content": "içerik", "repeat": "tekrar" };
  const LONG = { "Collaborative filtering": "İşbirlikçi filtreleme", "Taste-aware ranking": "Zevke duyarlı sıralama", "Content-enhanced CF": "İçerik destekli CF", "Repeat (known tracks)": "Tekrar (bilinen şarkılar)" };
  const KIND = { "mainstream": "ana akım", "niche": "niş", "repeat-heavy": "tekrarcı", "streaming": "Spotify", "playlist": "çalma listesi" };

  // ---- Honesty labels. Each one must say exactly what the English says (CONTRACT.md, section i).
  const HONESTY = {
    "Computed from the model": "Modelden hesaplandı",
    "Illustrative setting": "Örnek amaçlı ayar",
    "Experimental setting": "Deneysel ayar",
    "off, as in the report": "kapalı, rapordaki gibi",
    "From the genre tags": "Tür etiketlerinden",
    "From the listening history": "Dinleme geçmişinden",
    "From the playlist": "Çalma listesinden",
    "With 2 familiar tracks, taste strength 0.2, Sound match off and all moods, this is the mixed hybrid of the report: collaborative, taste, content and repeat take turns, and duplicates are skipped.":
      "2 tanıdık şarkı, 0.2 zevk gücü, kapalı Ses eşleşmesi ve tüm ruh halleriyle bu liste, rapordaki karma hibrittir: işbirlikçi, zevk, içerik ve tekrar sırayla seçer, yinelenenler atlanır.",
    "The Familiar tracks slider, Sound match, the mood areas, list 2 and 3, Max 2 per artist, Not for me and Rank by are demo features. Lists made with them were not evaluated.":
      "“Tanıdık şarkılar” kaydırıcısı, “Ses eşleşmesi”, ruh hali alanları, liste 2 ve 3, “Sanatçı başına en çok 2”, “Beğenmedim” ve “Neye göre” demo özelliğidir. Bunlarla oluşturulan listeler değerlendirilmedi.",
    "Taste here uses the listener's mean track popularity, which works on all three datasets. The report's main RQ2 test on LFM-BeyMS uses an artist-based score.":
      "Buradaki zevk ölçüsü, dinleyicinin ortalama şarkı popülerliğini kullanır; bu, üç veri setinde de çalışır. Raporun LFM-BeyMS üzerindeki ana RQ2 testi ise sanatçı tabanlı bir puan kullanır.",
    "Content here uses genre and MFCC features. The evaluated model on Music4All-Onion also used MusiCNN features, which are not available on this computer.":
      "Buradaki içerik yöntemi tür ve MFCC özelliklerini kullanır. Music4All-Onion üzerinde değerlendirilen model MusiCNN özelliklerini de kullandı; bunlar bu bilgisayarda yok.",
    "Track features: the taste step uses popularity. Content uses genre and the MFCC sound features, which have no single readable value. Collaborative filtering uses the listener's play counts. Energy and valence place the track on the map and drive the mood filter. Danceability, tempo and energy are also used by Sound match when it is on.":
      "Şarkı özellikleri: zevk adımı popülerliği kullanır. İçerik yöntemi türü ve MFCC ses özelliklerini kullanır; bunların okunabilir tek bir değeri yoktur. İşbirlikçi filtreleme dinleyicinin dinleme sayılarını kullanır. Enerji ve valans şarkıyı haritaya yerleştirir ve ruh hali filtresini belirler. Ses eşleşmesi açıkken dans uyumunu, tempoyu ve enerjiyi de kullanır.",
    "Sound match is experimental and was not evaluated. It takes the first 200 new tracks of each ranking and moves up those whose timbre (13 MFCC means) and rhythm (tempo, danceability, energy) are closest to three known tracks. MFCC describes the colour of the sound, not the pitch of the notes. When it is off, it changes nothing; with the other settings at their defaults, the list is then the mixed hybrid of the report.":
      "Ses eşleşmesi deneyseldir ve değerlendirilmedi. Her sıralamanın ilk 200 yeni şarkısını alır; tınısı (13 MFCC ortalaması) ve ritmi (tempo, dans uyumu, enerji) üç bilinen şarkıya en yakın olanları yukarı taşır. MFCC notaların perdesini değil, sesin rengini tanımlar. Kapalıyken hiçbir şeyi değiştirmez; diğer ayarlar da varsayılansa liste, rapordaki karma hibrittir.",
    "List 2 and 3 are the next ten tracks: the tracks of the earlier lists are taken out and the same merge runs again. Max 2 per artist keeps at most two tracks by the same first-named artist in one list. Both are demo features and were not evaluated; the report covers only list 1 without the limit.":
      "Liste 2 ve 3, sonraki onar şarkıdır: önceki listelerin şarkıları çıkarılır ve aynı birleştirme yeniden çalışır. “Sanatçı başına en çok 2”, bir listede ilk adı aynı olan sanatçıdan en fazla iki şarkı bırakır. İkisi de demo özelliğidir ve değerlendirilmedi; rapor yalnızca sınırsız liste 1'i kapsar.",
    "The demo model was trained without a held-out test set, so these lists are examples. Accuracy is on the Evidence page.":
      "Demo modeli, ayrılmış bir test kümesi olmadan eğitildi; bu yüzden bu listeler örnektir. Doğruluk değerleri Kanıtlar sayfasındadır.",
    "The contours show how densely the listener's known tracks fill each part of the map (Gaussian smoothing, bandwidth 0.07). They do not show a score. Marks that would cover each other are moved apart inside their mood area; the exact values are in the track details.":
      "Eş yükselti çizgileri, dinleyicinin bilinen şarkılarının haritanın her bölümünü ne kadar yoğun doldurduğunu gösterir (Gauss yumuşatma, bant genişliği 0.07). Bir puan göstermezler. Üst üste binecek işaretler kendi ruh hali alanları içinde ayrılır; kesin değerler şarkı ayrıntılarındadır.",
    ", summarised by scripts/build_demo_data.py. Profiles are examples, not evaluation results.":
      "; scripts/build_demo_data.py ile özetlendi. Profiller örnektir, değerlendirme sonucu değildir."
  };

  const exact = Object.assign({}, MOOD, SOURCE, LONG, HONESTY, {
    // top bar and the two views
    "Language": "Dil", "Colour theme": "Renk teması", "Dark": "Koyu", "White": "Beyaz",
    "How it works": "Nasıl çalışır", "Simple view": "Sade görünüm", "Close": "Kapat",
    "List": "Liste", "Max 2 per artist": "Sanatçı başına en çok 2", "The first ten tracks": "İlk on şarkı",
    "Compare": "Karşılaştır", "How it was built": "Nasıl oluştu",
    "What you change here is a demo feature and was not evaluated. The report covers only list 1 with the standard settings.": "Burada değiştirdikleriniz demo özelliğidir ve değerlendirilmedi. Rapor yalnızca standart ayarlardaki liste 1'i kapsar.",
    // motion features (hooks/a4_motion.md)
    "See recommendations for this listener": "Bu dinleyicinin önerilerini gör",
    "Profile: what a listener plays.": "Profil: bir dinleyicinin neler dinlediği.",
    "Recommendations: their list, and why each track is there.": "Öneriler: dinleyicinin listesi ve her şarkının neden orada olduğu.",
    "Evidence: offline results on three datasets.": "Kanıtlar: üç veri setinde çevrimdışı sonuçlar.",
    "Skip intro": "Girişi geç",
    "Back": "Geri", "Pause": "Duraklat", "Continue": "Devam", "Next": "İleri",
    // page titles, navigation, shared frame
    "Listener profile | Beyond Listening Counts": "Dinleyici profili | Beyond Listening Counts",
    "Recommendations | Beyond Listening Counts": "Öneriler | Beyond Listening Counts",
    "Evidence | Beyond Listening Counts": "Kanıtlar | Beyond Listening Counts",
    "Profile": "Profil", "Recommendations": "Öneriler", "Evidence": "Kanıtlar",
    "Skip to content": "İçeriğe geç",
    "The demo data did not load": "Demo verisi yüklenemedi",
    "Keep demo_data.js in the same folder as this page, then reload.": "demo_data.js dosyasını bu sayfayla aynı klasörde tutun, sonra yeniden yükleyin.",

    // map and legend
    "Map": "Harita", "Few": "Az", "many known tracks": "çok bilinen şarkı", "one known track": "bir bilinen şarkı", "left the list": "listeden çıkan",
    "Valence, sad to happy": "Valans, üzgünden mutluya", "Energy, calm to energetic": "Enerji, sakinden enerjiğe",
    "Map of the listener's music by valence and energy": "Dinleyicinin müziğinin valans ve enerjiye göre haritası",

    // listeners
    "Listener": "Dinleyici", "Mainstream listener": "Ana akım dinleyici", "Niche listener": "Niş dinleyici", "Repeat-heavy listener": "Tekrarcı dinleyici", "Streaming listener": "Spotify dinleyicisi", "Playlist listener": "Çalma listesi dinleyicisi",
    "Plays mostly popular tracks. Picked by a fixed rule: the listener nearest the median of the top 10% by mainstreaminess.":
      "Çoğunlukla popüler şarkılar dinliyor. Sabit bir kuralla seçildi: ana akım düzeyine göre en üst %10'un medyanına en yakın dinleyici.",
    "Plays many less popular tracks. Picked by a fixed rule: the listener nearest the median of the bottom 10% by mainstreaminess. The score looks high because most plays in this dataset go to popular tracks; about 95% of comparable listeners score higher.":
      "Daha az popüler birçok şarkı dinliyor. Sabit bir kuralla seçildi: ana akım düzeyine göre en alt %10'un medyanına en yakın dinleyici. Puan yüksek görünüyor, çünkü bu veri setindeki dinlemelerin çoğu popüler şarkılara gidiyor; karşılaştırılabilir dinleyicilerin yaklaşık %95'inin puanı daha yüksek.",
    "Plays the same tracks many times. Picked by a fixed rule: the listener nearest the median of the top 10% by repeat share.":
      "Aynı şarkıları defalarca dinliyor. Sabit bir kuralla seçildi: tekrar payına göre en üst %10'un medyanına en yakın dinleyici.",

    // profile page
    "What their music is like": "Dinlediği müzik nasıl",
    "Middle value of the known tracks. The band holds the middle half of them. The symbol marks a feature that the taste step uses.":
      "Bilinen şarkıların orta değeri. Bant, şarkıların ortadaki yarısını kapsar. Sembol, zevk adımının kullandığı özelliği gösterir.",
    "Top artists": "En çok dinlenen sanatçılar", "Most played tracks": "En çok çalınan şarkılar", "Top genres": "Öne çıkan türler", "How often tracks are played": "Şarkılar ne sıklıkla çalınmış",
    "Number of tracks with each genre tag.": "Her tür etiketini taşıyan şarkı sayısı.",
    "Source:": "Kaynak:",
    "Music4All-Onion listening history": "Music4All-Onion dinleme geçmişi",
    "Spotify streaming history matched to the Music4All-Onion catalogue": "Music4All-Onion kataloğuyla eşleştirilmiş Spotify dinleme geçmişi",
    "playlist matched to the Music4All-Onion catalogue": "Music4All-Onion kataloğuyla eşleştirilmiş çalma listesi",
    "Mainstreaminess": "Ana akım düzeyi", "Artist diversity": "Sanatçı çeşitliliği", "Repeat share": "Tekrar payı",
    "The average popularity of the listener's tracks, weighted by plays. 0 means only the least played tracks in the catalogue, 1 only the most played. The taste step uses this number.":
      "Dinleyicinin şarkılarının, dinleme sayısıyla ağırlıklandırılmış ortalama popülerliği. 0, yalnızca katalogdaki en az çalınan şarkılar; 1, yalnızca en çok çalınanlar demektir. Zevk adımı bu sayıyı kullanır.",
    "How evenly the listener's music is split between artists. 100% means every artist has the same share. Entropy is the Shannon entropy in nats; it also grows with the number of artists.":
      "Dinleyicinin müziğinin sanatçılar arasında ne kadar dengeli dağıldığı. %100, her sanatçının payının aynı olduğu anlamına gelir. Entropi, nat cinsinden Shannon entropisidir; sanatçı sayısıyla birlikte de büyür.",
    "The share of plays that are not the first play of a track.": "Bir şarkının ilk dinlemesi olmayan dinlemelerin payı.",
    "Not known": "Bilinmiyor", "A playlist has no play counts": "Çalma listesinde dinleme sayısı yoktur",
    "Plays per artist.": "Sanatçı başına dinleme.", "Tracks per artist in the playlist.": "Çalma listesinde sanatçı başına şarkı.",
    "Plays per track.": "Şarkı başına dinleme.", "Not available: a playlist has no play counts.": "Yok: çalma listesinde dinleme sayısı yoktur.",
    "Number of tracks, by how many times they were played.": "Kaç kez çalındığına göre şarkı sayısı.",

    // track features
    "Popularity": "Popülerlik", "Energy": "Enerji", "Valence": "Valans", "Danceability": "Dans uyumu", "Tempo": "Tempo", "Unknown": "Bilinmiyor",
    "How many listeners the track has, from 0 to 1. The taste step takes points off popular tracks.": "Şarkının kaç dinleyicisi olduğu, 0 ile 1 arasında. Zevk adımı popüler şarkılardan puan düşer.",
    "From calm to energetic. It places the track on the map and drives the mood filter. Sound match also uses it.": "Sakinden enerjiğe. Şarkıyı haritaya yerleştirir ve ruh hali filtresini belirler. Ses eşleşmesi de kullanır.",
    "From sad to happy. It places the track on the map and drives the mood filter.": "Üzgünden mutluya. Şarkıyı haritaya yerleştirir ve ruh hali filtresini belirler.",
    "How easy it is to dance to. Only the experimental Sound match uses it.": "Dans etmenin ne kadar kolay olduğu. Yalnızca deneysel Ses eşleşmesi kullanır.",
    "Beats per minute. Only the experimental Sound match uses it.": "Dakikadaki vuruş sayısı. Yalnızca deneysel Ses eşleşmesi kullanır.",

    // recommendations page
    "Familiar tracks": "Tanıdık şarkılar", "Taste strength": "Zevk gücü", "Sound match": "Ses eşleşmesi",
    "Show all moods": "Tüm ruh halleri", "Reset": "Sıfırla",
    "Compare two methods": "İki yöntemi karşılaştır", "Compare": "Karşılaştır", "with": "ile",
    "How this list was built": "Bu liste nasıl oluşturuldu", "Replay the selection": "Seçimi baştan oynat", "Final list": "Son liste", "Demo and report": "Demo ve rapor",
    "Tracks that left the standard list": "Standart listeden çıkan şarkılar", "Kept for a familiar track": "Tanıdık bir şarkıya ayrıldı", "No more matches": "Başka eşleşme yok",
    "No track matches. Choose another mood or press Reset.": "Eşleşen şarkı yok. Başka bir ruh hali seçin ya da Sıfırla'ya basın.",
    "Added": "Eklendi", "Same": "Aynı", "Familiar": "Tanıdık", "New to them": "Onun için yeni",
    "Left the list": "Listeden çıktı", "Genre": "Tür", "Plays": "Dinleme", "none yet": "henüz yok", "not known": "bilinmiyor",
    "Band: middle half of their known tracks. Bold genre: in their top 10. Symbol: the method that uses it.":
      "Bant: bilinen şarkılarının ortadaki yarısı. Kalın tür: ilk 10 türünde. Sembol: bu özelliği kullanan yöntem.",
    "Open in the Spotify app": "Spotify uygulamasında aç",
    "Energy or valence is missing": "Enerji ya da valans eksik",
    "Both sides show the same method. Choose another one.": "İki taraf da aynı yöntemi gösteriyor. Başka birini seçin.",
    "These two lists cannot share a track.": "Bu iki listede ortak şarkı olamaz.",
    "The two rankings are identical for this listener.": "Bu dinleyici için iki sıralama birebir aynı.",

    // results.html: only what its own T dictionary does not cover
    "Results": "Sonuçlar", "Topic": "Konu", "Language": "Dil",
    "Binary": "İkili", "Raw": "Ham", "Random": "Rastgele", "Mixed hybrid": "Karma hibrit",
    "Table IV, Fig. 3": "Tablo IV, Şekil 3", "Fig. 4(b)-(c), Fig. 5": "Şekil 4(b)-(c), Şekil 5", "Fig. 4(a)": "Şekil 4(a)"
  });

  const RANK = { "Up": "yukarı", "Down": "aşağı" };
  const side = w => w === "at least" ? "en az 0.5" : "0.5'in altında";
  const under = v => v.replace(/^just under (.*)$/, "$1'nin hemen altında");
  const times = n => `${n} kez`;
  const names = s => s.replace(/\(tempo unknown\)/g, "(tempo bilinmiyor)").replace(/^([\s\S]*\)) and ([\s\S]*)$/, "$1 ve $2");

  // Whole strings that are built from a template. fn(match, t): t translates a part and leaves it alone if unknown.
  // fn returns null to decline.
  const patterns = [
    [/^Step (\d+) of (\d+)$/, m => `Adım ${m[1]}/${m[2]}`],
    [/^(\d+(?:\.\d+)?)%$/, m => `%${m[1]}`],
    [/^Map of ([\d,]+) known tracks by valence and energy\. (.*)$/, (m, t) => `${m[1]} bilinen şarkının valans ve enerjiye göre haritası. ` + m[2].replace(/(Happy and energetic|Intense|Relaxed|Melancholic) (\d+)%/g, (x, mood, n) => `${t(mood)} %${n}`)],
    [/^Relief: where this listener's ([\d,]+) known tracks lie\. Mean energy ([\d.]+), mean valence ([\d.]+)\.$/, m => `Kabartma: bu dinleyicinin ${m[1]} bilinen şarkısının haritadaki yeri. Ortalama enerji ${m[2]}, ortalama valans ${m[3]}.`],
    [/^Relief: where this listener's ([\d,]+) known tracks lie\. Choose an area to filter by mood\.$/, m => `Kabartma: bu dinleyicinin ${m[1]} bilinen şarkısının haritadaki yeri. Ruh haline göre süzmek için bir alan seçin.`],
    [/^energy (at least|below) 0\.5 and valence (at least|below) 0\.5$/, m => `enerji ${side(m[1])} ve valans ${side(m[2])}`],
    [/^Lit area: (.*)\. A demo feature, not evaluated\.$/, (m, t) => `Aydınlık alan: ${t(m[1])}. Demo özelliği, değerlendirilmedi.`],
    [/^(Happy and energetic|Intense|Relaxed|Melancholic): (energy .*)$/, (m, t) => `${t(m[1])}: ${t(m[2])}`],
    [/^(0 is niche, 1 is popular|Evenness over [\d,]+ artists, entropy [\d.]+|[\d,]+ plays of [\d,]+ tracks|A playlist has no play counts)\. Others: (.*)\.$/, (m, t) =>
      `${t(m[1])}. Diğerleri: ` + m[2].split(", ").map(x => x.replace(/^(mainstream|niche|repeat-heavy|streaming|playlist) (.*)$/, (y, kind, v) => `${KIND[kind]} ${t(v)}`).replace(/: Spotify history /, ": Spotify geçmişi ").replace(/: playlist /, ": çalma listesi ").replace(/Not known$/, "bilinmiyor")).join(", ") + "."],
    [/^0 is niche, 1 is popular$/, () => "0 niş, 1 popüler"],
    [/^Evenness over ([\d,]+) artists, entropy ([\d.]+)$/, m => `${m[1]} sanatçı üzerinde dengelilik, entropi ${m[2]}`],
    [/^([\d,]+) plays of ([\d,]+) tracks$/, m => `${m[2]} şarkının ${m[1]} dinlemesi`],
    [/^(Mainstreaminess|Artist diversity|Repeat share): (.*)$/, (m, t) => `${t(m[1])}: ${t(m[2])}`],
    [/^A Spotify listening history matched to the Music4All-Onion catalogue: ([\d,]+) of ([\d,]+) tracks were found\. Plays under 30 seconds are not counted\.$/, m => `Music4All-Onion kataloğuyla eşleştirilmiş Spotify dinleme geçmişi: ${m[2]} şarkının ${m[1]} tanesi bulundu. 30 saniyeden kısa dinlemeler sayılmadı.`],
    [/^([\s\S]{1,60}): Spotify history$/, m => `${m[1]}: Spotify geçmişi`],
    [/^([\s\S]{1,60}): playlist$/, m => `${m[1]}: çalma listesi`],
    [/^A playlist matched to the Music4All-Onion catalogue: ([\d,]+) of ([\d,]+) tracks were found\. Play counts are not known\.$/, m => `Music4All-Onion kataloğuyla eşleştirilmiş çalma listesi: ${m[2]} şarkının ${m[1]} tanesi bulundu. Dinleme sayıları bilinmiyor.`],
    [/^([\s\S]*?) The largest mood group is (happy and energetic|intense|relaxed|melancholic), and the most common genres are (.*)\.$/, (m, t) => {
      // Genre names can contain "and", so the pair is taken from the data when it can be.
      const users = (window.Demo && window.Demo.users) || {};
      const pair = Object.values(users).map(u => u.profile.top_genres.slice(0, 2).map(g => g.name)).find(g => g.join(" and ") === m[3]);
      return `${t(m[1])} En büyük ruh hali grubu ${t(m[2])}; en yaygın türler ${pair ? pair.join(" ve ") : m[3].replace(" and ", " ve ")}.`;
    }],
    [/^([\s\S]*?) (\d) mood groups are equally large: (.*), and the most common genres are (.*)\.$/, (m, t) =>
      `${t(m[1])} ${m[2]} ruh hali grubu eşit büyüklükte: ${m[3].split(", ").map(t).join(", ")}; en yaygın türler ${m[4].replace(" and ", " ve ")}.`],
    [/^Usual: ([\d.]+) to ([\d.]+)$/, m => `Genelde: ${m[1]} – ${m[2]}`],
    [/^Usual for this listener: ([\d.]+) to ([\d.]+)$/, m => `Bu dinleyici için olağan aralık: ${m[1]} – ${m[2]}`],

    [/^([\d.]+), as in the report$/, m => `${m[1]}, rapordaki gibi`],
    [/^([\d.]+), illustrative$/, m => `${m[1]}, örnek amaçlı`],
    [/^([\d.]+), experimental$/, m => `${m[1]}, deneysel`],
    [/^(\d+) requested, (\d+) shown$/, m => `${m[1]} istendi, ${m[2]} gösterildi`],
    [/^Energy ((?:just under )?[\d.]+), valence ((?:just under )?[\d.]+)$/, m => `Enerji ${under(m[1])}, valans ${under(m[2])}`],
    [/^(.*), square ([A-E][1-5])$/, (m, t) => `${t(m[1])}, kare ${m[2]}`],
    [/^(Familiar|New to them), ([A-E][1-5])$/, (m, t) => `${t(m[1])}, ${m[2]}`],
    [/^(\d+) times?$/, m => times(m[1])],
    [/^Open (.*) in the Spotify app$/, m => `Spotify uygulamasında aç: ${m[1]}`],
    [/^List (\d) of (\d): the next (\d+) tracks$/, m => `Liste ${m[1]}/${m[2]}: sonraki ${m[3]} şarkı`],
    [/^The next ten tracks, (\d+) to (\d+)$/, m => `Sonraki on şarkı, ${m[1]}–${m[2]}`],
    [/^(Up|Down) (\d+)$/, m => `${m[2]} sıra ${RANK[m[1]]}`],
    [/^(\d+) tracks for this listener$/, m => `Bu dinleyici için ${m[1]} şarkı`],
    [/^(Your settings|Happy and energetic|Intense|Relaxed|Melancholic): (\d+) tracks? changed$/, (m, t) => `${m[1] === "Your settings" ? "Ayarlarınız" : t(m[1])}: ${m[2]} şarkı değişti`],
    [/^(\d+) of (\d+) tracks are in both lists\. (\d+) added, (\d+) removed, (\d+) moved\.$/, m => `İki listede de olan şarkı: ${m[1]} / ${m[2]}. ${m[3]} eklendi, ${m[4]} çıkarıldı, ${m[5]} yer değiştirdi.`],
    [/^Place (\d+): (Collaborative filtering|Taste-aware ranking|Content-enhanced CF|Repeat \(known tracks\)) gives ([\s\S]*?)\.(?: Skipped, already in the list(?: or artist limit reached)?: ([\s\S]*)\.)?$/, (m, t) =>
      `${m[1]}. sıra, ${t(m[2])}: ${m[3]}.` + (m[4] ? ` Listede zaten olduğu için atlanan: ${m[4].replace(/\((Collaborative|Taste-aware|Content|Repeat)\)(?=, |$)/g, (x, s) => `(${SOURCE[s]})`)}.` : "")],
    [/^(\d+) places? of (\d+) (?:is|are) for familiar tracks, spread over the list\. In the other places, Collaborative, Taste-aware and Content take turns\. A track that is already in the list is skipped\.( So is a third track by the same artist\.)?(?: The tracks of the (first list|first two lists) are left out before the merge\.)?(?: One ranking ran out of matching tracks, so (\d+) familiar tracks? (?:is|are) shown\.)?$/, m =>
      `${m[2]} sıranın ${m[1]} tanesi tanıdık şarkılara ayrılır ve listeye yayılır. Diğer sıralarda İşbirlikçi, Zevke duyarlı ve İçerik sırayla seçer. Listede zaten olan şarkı atlanır.` + (m[3] ? " Aynı sanatçının üçüncü şarkısı da atlanır." : "") + (m[4] ? ` Birleştirmeden önce ${m[4] === "first list" ? "ilk listenin" : "ilk iki listenin"} şarkıları çıkarılır.` : "") + (m[5] !== undefined ? ` Bir sıralamada uygun şarkı kalmadı; bu yüzden ${m[5]} tanıdık şarkı gösteriliyor.` : "")],
    // " (artist): reason" after a removed track's title
    [/^\(([\s\S]*?)\): ([\s\S]*)$/, (m, t) => { const reason = t(m[2]); return reason === m[2] ? null : `(${m[1]}): ${reason}`; }],
    // names of the models in the bar charts of results.html
    [/^(?:(?:Binary|Raw|Log|ItemKNN|Popularity|Random) [\d.]+(?:, |$))+$/, (m, t) => m[0].replace(/Binary|Raw|Popularity|Random/g, x => t(x))]
  ];

  // Sentences that why() and goneWhy() join with spaces. A string is translated only if every sentence in it is known.
  const sentences = [
    [/^It sounds closest to (.*?\))\.(?=$|\s+(?:Its own tempo|It stays number|Sound match moved))/, m => `Sesi en çok şunlara yakın: ${names(m[1])}.`],
    [/^Its own tempo is ([\d.]+) BPM\./, m => `Kendi temposu ${m[1]} BPM.`],
    [/^It stays number (\d+) in the (collaborative|taste-aware|content|repeat) order\./, m => `${ORDER[m[2]]} sıralamasında yine ${m[1]} numarada.`.replace(/^./, c => c.toLocaleUpperCase("tr"))],
    [/^Sound match moved it from number (\d+) to (\d+) in the (collaborative|taste-aware|content|repeat) order\./, m => `Ses eşleşmesi onu ${ORDER[m[3]]} sıralamasında ${m[1]} numaradan ${m[2]} numaraya taşıdı.`],
    [/^Its collaborative score comes mostly from (.*?)\.(?=$| Without the mood filter it is number)/, m => `İşbirlikçi puanı en çok şu şarkılardan geliyor: ${names(m[1])}.`],
    [/^Without the mood filter it is number (\d+) in the collaborative ranking\./, m => `Ruh hali filtresi olmadan işbirlikçi sıralamada ${m[1]} numarada.`],
    [/^The taste step is off, so this is the collaborative order\./, () => "Zevk adımı kapalı; bu yüzden bu, işbirlikçi sıralamadır."],
    [/^The taste step took ([\d.]+) off its score of at most 1, because the listener's mainstreaminess is ([\d.]+) and the track's popularity is ([\d.]+)\./, m => `Zevk adımı, en fazla 1 olan puanından ${m[1]} düştü; çünkü dinleyicinin ana akım düzeyi ${m[2]}, şarkının popülerliği ${m[3]}.`],
    [/^It is number (\d+) here and in the collaborative ranking\./, m => `Hem burada hem işbirlikçi sıralamada ${m[1]} numarada.`],
    [/^It is number (\d+) here and number (\d+) in the collaborative ranking\./, m => `Burada ${m[1]} numarada, işbirlikçi sıralamada ${m[2]} numarada.`],
    [/^It is number (\d+) here and outside the collaborative top 10\./, m => `Burada ${m[1]} numarada; işbirlikçi ilk 10'un dışında.`],
    [/^It shares genres with the listener's top 10: (.*?)\.(?=$| It is number)/, m => `Dinleyicinin ilk 10 türüyle ortak türleri var: ${m[1]}.`],
    [/^It shares no genre with the listener's top 10, so its place comes mainly from collaborative filtering\./, () => "Dinleyicinin ilk 10 türüyle ortak türü yok; bu yüzden yeri esas olarak işbirlikçi filtrelemeden geliyor."],
    [/^The listener has played it (\d+) times?\./, m => `Dinleyici bunu ${times(m[1])} dinledi.`],
    [/^It is already in the playlist\. Play counts are not known\./, () => "Zaten çalma listesinde. Dinleme sayıları bilinmiyor."],
    [/^Known tracks are ordered by their collaborative score, not by play count\./, () => "Bilinen şarkılar dinleme sayısına göre değil, işbirlikçi puanlarına göre sıralanır."],
    [/^Energy or valence is missing, so its mood is unknown\./, () => "Enerji ya da valans eksik, bu yüzden ruh hali bilinmiyor."],
    [/^For (happy and energetic|intense|relaxed|melancholic), (energy|valence) ((?:just under )?[\d.]+) is too (low|high)(?: and valence ((?:just under )?[\d.]+) is too (low|high))?\./, m => {
      const what = { energy: "enerji", valence: "valans" }, how = { low: "fazla düşük", high: "fazla yüksek" };
      return `“${MOOD[m[1]]}” için ${what[m[2]]} ${under(m[3])} ${how[m[4]]}` + (m[5] ? ` ve valans ${under(m[5])} ${how[m[6]]}` : "") + ".";
    }],
    [/^Familiar tracks went down from (\d+) to (\d+) of (\d+)\./, m => `Tanıdık şarkı sayısı azaldı: ${m[1]} → ${m[2]} (toplam ${m[3]}).`],
    [/^New tracks went down from (\d+) to (\d+) of (\d+)\./, m => `Yeni şarkı sayısı azaldı: ${m[1]} → ${m[2]} (toplam ${m[3]}).`],
    [/^Sound match reordered the new tracks, so tracks that sound closer took its place\./, () => "Ses eşleşmesi yeni şarkıları yeniden sıraladı; sesi daha yakın şarkılar onun yerini aldı."],
    [/^Its artist already has two tracks in the list\./, () => "Sanatçısının listede zaten iki şarkısı var."],
    [/^With at most two tracks per artist, other tracks took its place\./, () => "Sanatçı başına en çok iki şarkı kuralıyla yerini başka şarkılar aldı."],
    [/^It is number (\d+) in the (collaborative|taste-aware|content|repeat) ranking\./, m => `${ORDER[m[2]]} sıralamasında ${m[1]} numarada.`.replace(/^./, c => c.toLocaleUpperCase("tr"))],
    [/^Both orders keep at most two tracks per artist\./, () => "İki sıralamada da sanatçı başına en çok iki şarkı var."],
    [/^Tracks of the (first list|first two lists) are left out\./, m => `${m[1] === "first list" ? "İlk listenin" : "İlk iki listenin"} şarkıları çıkarıldı.`],
    [/^The taste list was reordered with strength ([\d.]+), so other tracks took its place\./, m => `Zevk listesi ${m[1]} gücüyle yeniden sıralandı; yerini başka şarkılar aldı.`],
    [/^Other tracks took its place in the merge\./, () => "Birleştirmede yerini başka şarkılar aldı."],
    // the note under "Compare two methods"
    [/^Repeat contains only known tracks, and the others contain only new ones\. This is RQ4 at its two ends: all familiar against all new\./, () => "Tekrar listesinde yalnızca bilinen şarkılar, diğerlerinde yalnızca yeni şarkılar var. Bu, RQ4'ün iki ucudur: tamamı tanıdık, tamamı yeni."],
    [/^This is what the models returned; nothing was changed to create a difference\./, () => "Modeller bunu döndürdü; fark yaratmak için hiçbir şey değiştirilmedi."],
    [/^At strength ([\d.]+), the taste step can take at most ([\d.]+) off a score that runs from 0 to 1\./, m => `${m[1]} gücünde zevk adımı, 0 ile 1 arasında değişen puandan en fazla ${m[2]} düşebilir.`],
    [/^Sound match is on \(([\d.]+)\), so (both orders also follow|the order of the new tracks also follows) closeness in sound\./, m => `Ses eşleşmesi açık (${m[1]}); bu yüzden ${m[2][0] === "b" ? "iki sıralama da" : "yeni şarkıların sırası da"} ses yakınlığını izliyor.`],
  ];

  // Strings whose meaning depends on where they stand; i18n.js applies them only there.
  const special = {
    leftTheList: [/^([\s\S]*) left the list$/, m => `${m[1]} listeden çıktı`],
    // tooltip of a cell in "How this list was built": "Title (Artist), place 3"
    cellTitle: [/^([\s\S]*)(?:, place (\d+)|, (already in the list(?: or artist limit reached)?)|, (not reached))$/, m => m[1] + (m[2] ? `, ${m[2]}. sırada` : m[3] ? m[3].includes("limit") ? ", zaten listede ya da sanatçı sınırı doldu" : ", zaten listede" : ", sıraya gelmedi")]
  };

  window.DemoFx = window.DemoFx || {};
  window.DemoFx.i18nTr = { exact, patterns, sentences, special };
})();
