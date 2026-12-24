// recommend.html: search a song, add it to the listener, or play a song from the list; the ten places are computed again.
// Flag: live_songs. Needs features/live-state.js, so it is only there when demo/catalog_data.js exists.
// Load after features/track.js, because it shows its marks in the finished rows.
(function () {
  "use strict";
  const live = window.DemoLive, model = window.DemoModel, options = document.querySelector(".options"), head = document.querySelector(".headline"), list = document.getElementById("rows");
  if (!live || !options || !head || !list || !window.Demo) return;
  const { el, svg, button, users } = window.Demo, L = (en, tr) => live.turkish ? tr : en, FOUND = 7;
  const style = el("link"); style.rel = "stylesheet"; style.href = document.currentScript.src.replace(/[^/]*$/, "") + "live.css"; document.head.append(style);
  const names = songs => songs.length < 3 ? songs.join(L(" and ", " ve ")) : songs.slice(0, 2).join(", ") + L(` and ${songs.length - 2} more`, ` ve ${songs.length - 2} şarkı daha`);
  const play = () => { const i = svg("svg", { viewBox: "0 0 16 16", "aria-hidden": "true" }); i.append(svg("path", { d: "M4 2.5v11l9.5-5.5z" })); return i; };

  // ---- What one change did, said once until the next change
  let said = "";
  const ids = () => compute().now.map(key);
  function change(act, text) {
    const was = ids(), had = new Set(was), first = !was.length;
    act();
    sel = { i: 0 }; landOf = null; state.page = 0;
    window.render();
    const now = ids(), fresh = now.filter(k => !had.has(k)).length;
    said = text + " " + (!now.length ? "" : first ? L("Here are the first recommendations.", "İşte ilk öneriler.") : fresh ? L(`${fresh} of ${now.length} places have a new track.`, `${now.length} yerin ${fresh} tanesine yeni şarkı geldi.`)
      : L("The list stayed the same: one more play weighs little in this history.", "Liste aynı kaldı: bu geçmişte tek bir dinlemenin ağırlığı küçük."));
    note.textContent = said;
  }
  function add(item, played) {
    const t = model.info(item), known = live.has(state.user, item);
    change(() => live.add(state.user, item), played ? L(`You played ${t.title}, so it counts as a listen.`, `${t.title} çalındı ve dinleme olarak sayıldı.`)
      : known ? L(`${t.title} was already known; one more play was counted.`, `${t.title} zaten biliniyordu; bir dinleme daha sayıldı.`) : L(`${t.title} was added.`, `${t.title} eklendi.`));
  }
  const canPlay = t => live.can(state.user) && t && t.spotify_id;
  const start = id => { const a = el("a"); a.href = "spotify:track:" + encodeURIComponent(id); a.click(); };

  // ---- Search
  const box = el("div", null, "fx-add"), field = el("input"), found = el("ul");
  box.setAttribute("translate", "no");
  Object.assign(field, { type: "search", placeholder: L("Add a song: title or artist", "Şarkı ekle: ad veya sanatçı"), autocomplete: "off", spellcheck: false });
  for (const [k, v] of Object.entries({ role: "combobox", "aria-expanded": "false", "aria-controls": "fx-found", "aria-autocomplete": "list", "aria-label": L("Add a song to this listener", "Bu dinleyiciye şarkı ekle") })) field.setAttribute(k, v);
  found.id = "fx-found"; found.hidden = true; found.setAttribute("role", "listbox"); found.setAttribute("aria-label", L("Songs found", "Bulunan şarkılar"));
  box.append(field, found); options.append(box);
  let hits = [], at = 0;
  const close = () => { found.hidden = true; field.setAttribute("aria-expanded", "false"); field.removeAttribute("aria-activedescendant"); };
  function mark(i) {
    at = i;
    [...found.children].forEach((li, n) => li.setAttribute("aria-selected", String(n === i)));
    if (hits.length) field.setAttribute("aria-activedescendant", "fx-found-" + i);
  }
  function choose(item, played) { close(); field.value = ""; if (played) start(model.info(item).spotify_id); add(item, played); }
  function look() {
    const text = field.value.trim();
    if (text.length < 2) return close();
    hits = model.search(text, FOUND);
    const here = new Map(compute().now.map((t, i) => [key(t), i + 1]));
    found.replaceChildren(...hits.map((item, n) => {
      const t = model.info(item), li = el("li"), name = el("div", null, "t"), place = here.get(t.spotify_id);
      li.id = "fx-found-" + n; li.setAttribute("role", "option");
      name.append(el("b", t.title), el("span", t.artist)); li.append(name);
      if (live.has(state.user, item)) li.append(el("small", L("known", "biliniyor"))); else if (place) li.append(el("small", L(`number ${place} now`, `şu an ${place}. sırada`)));
      const p = button("", e => { e.stopPropagation(); choose(item, true); }, "fx-play"); p.append(play()); p.tabIndex = -1; p.title = L("Play in Spotify and add", "Spotify'da çal ve ekle"); p.setAttribute("aria-label", p.title + ": " + t.title);
      li.append(p, el("span", "+", "plus")); li.title = L("Add to this listener", "Bu dinleyiciye ekle");
      li.onclick = () => choose(item, false); li.onpointermove = () => { if (at !== n) mark(n); };
      return li;
    }));
    if (!hits.length) { const li = el("li", L(`Not among the ${model.tracks.toLocaleString("en")} songs of the demo. Try the artist.`, `Demodaki ${model.tracks.toLocaleString("tr")} şarkı arasında yok. Sanatçıyı dene.`), "none"); found.append(li); }
    found.hidden = false; field.setAttribute("aria-expanded", "true"); mark(0);
  }
  field.oninput = look; field.onfocus = () => { if (field.value) look(); };
  field.onkeydown = e => {
    if (e.key === "Escape") { close(); field.value = ""; }
    else if (found.hidden || !hits.length) return;
    else if (e.key === "ArrowDown" || e.key === "ArrowUp") { e.preventDefault(); mark((at + (e.key === "ArrowDown" ? 1 : hits.length - 1)) % hits.length); }
    else if (e.key === "Enter") { e.preventDefault(); choose(hits[at], false); }
  };
  document.addEventListener("pointerdown", e => { if (!box.contains(e.target)) close(); });

  // ---- The added songs, their weight and what changed
  const bar = el("div", null, "fx-live"), chips = el("div", null, "chips"), weight = el("div", null, "seg"), note = el("p", "", "sub"), lead = el("span", L("Added", "Eklenen")), counts = el("span", L("Weight", "Ağırlık"));
  bar.setAttribute("translate", "no"); note.setAttribute("role", "status"); weight.setAttribute("role", "group"); weight.setAttribute("aria-label", L("Weight of the added songs", "Eklenen şarkıların ağırlığı"));
  const SHARE = [[L("1 play each", "Birer dinleme"), L("An added song counts like any other play. This is what the model does.", "Eklenen şarkı, diğer dinlemeler gibi sayılır. Modelin yaptığı budur.")],
    [L("A third", "Üçte bir"), L("The added songs together make up a third of the profile. A demo setting, not evaluated.", "Eklenen şarkılar birlikte profilin üçte birini oluşturur. Demo ayarı, değerlendirilmedi.")],
    [L("Only these", "Yalnız bunlar"), L("Only the added songs count. A demo setting, not evaluated.", "Yalnız eklenen şarkılar sayılır. Demo ayarı, değerlendirilmedi.")]];
  SHARE.forEach(([text, tip], n) => { const b = button(text, () => change(() => live.setShare(n, state.user), tip.split(". ")[0] + ".")); b.title = tip; weight.append(b); });
  bar.append(lead, chips, counts, weight, note); head.before(bar);
  function drawBar() {
    const songs = live.songs(state.user), own = state.user === live.OWN;
    bar.hidden = !songs.length && !(own || said);
    chips.replaceChildren(...songs.slice(-6).map(s => {
      const t = model.info(s.item), chip = button("", () => change(() => live.remove(state.user, s.item), L(`${t.title} was taken out.`, `${t.title} çıkarıldı.`)));
      chip.append(el("span", t.title), s.plays > 1 ? el("small", "×" + s.plays) : "", el("i", "×")); chip.title = `${t.title} (${t.artist})`; chip.setAttribute("aria-label", L(`Take out ${t.title}`, `${t.title} şarkısını çıkar`));
      return chip;
    }), songs.length > 6 ? el("small", `+${songs.length - 6}`) : "");
    if (own && !songs.length) chips.replaceChildren(...model.popular(5).map(item => { const t = model.info(item), b = button("", () => add(item, false)); b.append(el("span", t.title), el("i", "+")); b.title = `${t.title} (${t.artist})`; return b; }));
    lead.textContent = songs.length ? L("Added", "Eklenen") : L("Or start with", "Ya da bununla başla"); lead.hidden = !songs.length && !own; counts.hidden = weight.hidden = own || !songs.length;
    [...weight.children].forEach((b, n) => b.setAttribute("aria-pressed", String(n === live.share)));
    note.textContent = own && !songs.length ? L("Search for a song you like. The list starts with the first song.", "Sevdiğin bir şarkıyı ara. Liste ilk şarkıyla başlar.") : said;
  }

  // ---- The rows: a play button, and what changed against the same listener without the added songs
  const link = window.spotify, aim = window.point;
  window.spotify = function (t, cls) { const a = link(t, cls); if (cls === "go") { a.classList.add("fx-go"); a.replaceChildren(play()); } return a; };
  window.point = function (a, t) {
    aim(a, t);
    if (!a.classList.contains("go") || !canPlay(t)) return;
    a.title = L("Play in Spotify and count it as a listen", "Spotify'da çal ve dinleme olarak say"); a.setAttribute("aria-label", a.title + ": " + t.title);
    a.onclick = () => { const item = model.itemOf(t.spotify_id); if (item >= 0) setTimeout(() => add(item, true), 60); }; // the link opens the app first
  };
  function marks() {
    const songs = live.songs(state.user), base = songs.length && live.before(state.user);
    list.classList.toggle("fx-live-on", !!songs.length);
    if (!songs.length) return;
    const c = compute(), rowsNow = [...list.children], mine = new Set(songs.map(s => model.info(s.item).spotify_id));
    let old = null;
    if (base) { const now = users[state.user]; users[state.user] = base; try { old = new Map(compute().now.map((t, i) => [key(t), i + 1])); } finally { users[state.user] = now; } }
    c.now.forEach((t, i) => {
      const li = rowsNow[i], mv = li && li.querySelector(".mv"), from = (t.because_id || []).findIndex(id => mine.has(id));
      if (!mv) return;
      if (old && !c.adjusted) mv.replaceChildren(window.change(old.get(key(t)), i + 1));
      li.classList.toggle("fx-from", from >= 0 && !(old && old.has(key(t))));
      li.querySelector(".name > span").dataset.from = from >= 0 && !(old && old.has(key(t))) ? L("because of ", "nedeni: ") + model.info(model.itemOf(t.because_id[from])).title : "";
    });
  }
  // Your own songs have no standard list to compare with.
  const pageCompute = window.compute;
  window.compute = function () { const c = pageCompute.apply(this, arguments); if (state.user === live.OWN) { c.adjusted = false; c.gone = []; } return c; };
  // A weight that the model does not have is named as what it is.
  const pageWhy = window.why;
  window.why = function (c, t) {
    const said = pageWhy(c, t);
    return state.user !== live.OWN && live.share > 0 && live.songs(state.user).length && said[0] === "Computed from the model" ? ["Illustrative setting", ...said.slice(1)] : said;
  };
  // A few songs of your own would otherwise fill the list with one artist. The button shows it and turns it off.
  const pick = document.getElementById("user").onchange;
  document.getElementById("user").onchange = e => { const own = e.target.value === live.OWN; if (own || state.user === live.OWN) state.varied = own; pick(e); };
  const notes = document.querySelector("#built .notes");
  if (notes) { const li = el("li", L("Add a song and the play buttons are demo features and were not evaluated. The song joins the listener's history, the listener's part of the model is solved again in this browser, and the same merge fills the list. Nothing is retrained. With \"1 play each\" a song counts like any other play; \"A third\" and \"Only these\" give the added songs more weight than the model would.",
    "Şarkı ekleme ve çalma düğmeleri demo özelliğidir, değerlendirilmedi. Şarkı dinleyicinin geçmişine katılır, modelin dinleyiciye ait kısmı bu tarayıcıda yeniden çözülür ve listeyi aynı birleştirme doldurur. Model yeniden eğitilmez. “Birer dinleme” seçiliyken şarkı diğer dinlemeler gibi sayılır; “Üçte bir” ve “Yalnız bunlar” eklenen şarkılara modelin vereceğinden fazla ağırlık verir.")); li.setAttribute("translate", "no"); notes.append(li); }
  const pageRender = window.render;
  window.render = function () {
    const out = pageRender.apply(this, arguments);
    if (state.user !== owner) { owner = state.user; said = ""; field.value = ""; }
    options.classList.toggle("fx-no-add", !live.can(state.user));
    drawBar(); marks();
    if (state.user === live.OWN && !live.songs(live.OWN).length) document.getElementById("head").textContent = L("No songs yet", "Henüz şarkı yok");
    else if (state.user === live.OWN && !state.page && state.mood === "any") { const n = live.songs(live.OWN).length; document.getElementById("head").textContent = n === 1 ? L("10 tracks from one song", "Bir şarkıdan 10 öneri") : L(`10 tracks from ${n} songs`, `${n} şarkıdan 10 öneri`); }
    if (live.songs(state.user).length) document.getElementById("reset").disabled = false;
    return out;
  };
  let owner = state.user;
  // Reset goes back to the report's list, so it also takes the added songs out. Your own songs stay.
  document.getElementById("reset").addEventListener("click", () => { if (state.user !== live.OWN && live.songs(state.user).length) { live.clear(state.user); said = ""; landOf = null; window.render(); } });
  for (const li of rows.values()) li.remove();
  rows.clear();
  window.render();
})();
