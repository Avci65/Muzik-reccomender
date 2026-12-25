// What the pages say about a listener with Turkish songs: a mark on the rows of the Turkish model, its reasons, and a note
// that the list is experimental. Flag: turkish. It changes no list, rank or number; other listeners stay as they are.
// Adapted from Merve Selçuk's demo/features/turkish.js. Load after features/i18n.js and before features/live.js.
(function () {
  "use strict";
  const model = window.DemoModel;
  if (!model || !model.turkish || !window.Demo) return;
  const { $, el, users } = window.Demo, turkish = () => { const i = window.DemoFx && window.DemoFx.i18n; return i ? i.lang === "tr" : !!(window.DemoLive && window.DemoLive.turkish); };
  const L = (en, tr) => turkish() ? tr : en, T = s => turkish() ? window.DemoFx.i18n.t(s) : s;
  const style = el("link"); style.rel = "stylesheet"; style.href = document.currentScript.src.replace(/[^/]*$/, "") + "turkish.css"; document.head.append(style);

  // ---- Profile page: where this profile comes from
  if (typeof window.show === "function" && $("about")) {
    const pageShow = window.show;
    window.show = function (id) {
      pageShow.apply(this, arguments);
      const u = users[id], e = u && u.engines, p = u && u.profile;
      for (const n of [$("about"), $("source")]) n.translate = !e; // written here in the chosen language
      if (!e) return;
      $("about").textContent = L(`Matched to two catalogues, Music4All-Onion and a Turkish listening dataset: ${p.n_matched} of ${p.n_playlist} tracks were found, and ${e.n_turkish} of them are Turkish.`,
        `İki katalogla eşleştirildi: Music4All-Onion ve bir Türkçe dinleme veri seti. ${p.n_playlist} şarkının ${p.n_matched} tanesi bulundu, bunların ${e.n_turkish} tanesi Türkçe.`);
      $("source").textContent = L("matched to Music4All-Onion and a Turkish listening dataset", "Music4All-Onion ve bir Türkçe dinleme veri setiyle eşleştirildi");
    };
    window.show(window.Demo.user);
    return;
  }
  if (typeof window.why !== "function" || typeof window.renderRows !== "function" || !$("rows")) return;

  // ---- Why a track is here. Each model has its own rankings and its own popularity scale, so the page's text is asked with
  // the numbers of the model that chose the track.
  const pageWhy = window.why;
  window.why = function (c, t) {
    const e = c.data.engines;
    if (!e || !t.engine) return pageWhy.apply(this, arguments);
    if (t.style && !t.sound_like) return [L("Chosen by sound only", "Yalnız sesine göre seçildi"), L(`It sounds closest to ${t.because.join(", ")}.`, `Sesçe en yakın olduğu şarkılar: ${t.because.join(", ")}.`),
      L("Too few people in the Turkish dataset play it, so this is a weaker suggestion.", "Türkçe veri setinde onu dinleyen çok az, bu yüzden daha zayıf bir öneri.")];
    const own = e[t.engine], lists = {}, only = x => x.filter(y => y.engine === t.engine), text = [];
    for (const s in c.lists) lists[s] = only(c.lists[s]);
    text.push(...pageWhy.call(this, { ...c, lists, data: { ...c.data, profile: { ...c.data.profile, ...own } } }, t).map(s => (s || "").replace(/(, undefined)* and undefined/g, "")));
    if (t.engine === "tr" && t.source === "content" && !t.sound_like) {
      text[0] = "Computed from the model";
      text[1] = L("Its place comes from its collaborative score and from 11 audio features; the Turkish dataset has no genres.", "Yeri, işbirlikçi puanından ve 11 ses özelliğinden gelir; Türkçe veri setinde tür yok.");
    }
    return turkish() ? text.map(s => s && T(s)) : text;
  };

  // ---- A mark on the rows of the Turkish model
  const pageRows = window.renderRows;
  window.renderRows = function (c) {
    pageRows.apply(this, arguments);
    c.now.forEach((t, i) => {
      const li = $("rows").children[i], artist = li && li.querySelector(".name > span");
      if (!artist || t.engine !== "tr") return;
      const mark = el("i", t.style ? L("Turkish, similar sound", "Türkçe, benzer ses") : L("Turkish", "Türkçe"), "fx-tr");
      mark.translate = false; mark.title = t.style ? L("From the Turkish catalogue, chosen by sound only", "Türkçe katalogdan, yalnız sesine göre seçildi") : L("Recommended by the Turkish model", "Türkçe model önerdi");
      artist.append(" ", mark);
    });
  };

  // ---- What this list is
  const note = el("p", null, "fx-tr-note"), notes = document.querySelector("#built .notes"), more = el("ul", null, "notes");
  note.translate = more.translate = false; note.hidden = more.hidden = true; $("say").after(note); if (notes) notes.before(more);
  const pageRender = window.render;
  window.render = function () {
    const out = pageRender.apply(this, arguments), e = users[state.user].engines;
    note.hidden = more.hidden = !e; $("say").hidden = !!e && state.mood === "any"; // the note takes its place, so the page keeps its height
    if (!e) return out;
    const now = window.compute().now, k = now.filter(t => t.engine === "tr").length; // what is on screen, not the target share
    note.textContent = L(`Two models, one list: ${k} of these ${now.length} tracks come from the Turkish model. Experimental, not in the report.`, `İki model, tek liste: bu ${now.length} şarkının ${k} tanesi Türkçe modelden. Deneysel, raporda yok.`);
    more.replaceChildren(...[
      L("For this listener the list is not the report's hybrid. Two separate models rank the tracks, one fitted on Music4All-Onion and one on a Turkish listening dataset. Their scores are never mixed: each of the four rankings is woven from both by rank, and then the same merge fills the list.",
        "Bu dinleyici için liste, rapordaki hibrit değildir. Şarkıları iki ayrı model sıralar: biri Music4All-Onion, diğeri bir Türkçe dinleme veri setiyle eğitildi. Puanları hiç karıştırılmaz: dört sıralamanın her biri iki modelden sırayla dokunur, sonra listeyi aynı birleştirme doldurur."),
      L("The Turkish model was fitted on 3,532 listeners and 6,649 tracks, 1,316 of them labelled Turkish. The label is an estimate made from the artist and the letters of the title.",
        "Türkçe model 3.532 dinleyici ve 6.649 şarkıyla eğitildi; bunların 1.316 tanesi Türkçe etiketli. Bu etiket, sanatçıya ve şarkı adındaki harflere bakan bir tahmindir."),
      L("Tracks marked “similar sound” have too few listeners for that model and are chosen by audio features only.", "“Benzer ses” işaretli şarkıların o model için yeterli dinleyicisi yok; yalnız ses özelliklerine göre seçilirler."),
      L("Data: listening profiles by GabeKahen on Hugging Face (MIT). Audio features: the Kaggle Spotify tracks table (CDLA-Sharing 1.0) and ReccoBeats.", "Veri: Hugging Face'te GabeKahen'in dinleme profilleri (MIT). Ses özellikleri: Kaggle'daki Spotify şarkı tablosu (CDLA-Sharing 1.0) ve ReccoBeats.")
    ].map(s => el("li", s)));
    return out;
  };
})();
