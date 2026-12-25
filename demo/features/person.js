// index.html: the playlist and the listening history of one person side by side. Flag: person_compare.
// Only shown for a listener whose local data (playlist_data.js) holds both, and only when that listener is selected.
(function () {
  "use strict";
  const D = window.Demo, users = D && D.users, people = document.getElementById("people"), before = document.querySelector(".band.traits");
  if (!(window.DemoFxConfig || {}).person_compare || !D || !people || !before) return;
  const a = users.playlist, b = users.history;
  if (!a || !b || !a.person || a.person !== b.person || !a.live || !b.live) return;
  const { el, symbol } = D, turkish = !!(window.DemoLive && window.DemoLive.turkish), L = (en, tr) => turkish ? tr : en, num = x => x.toLocaleString(turkish ? "tr" : "en"), pct = x => L(Math.round(x * 100) + "%", "%" + Math.round(x * 100));

  // The report's merge: the four rankings take turns and skip what is already there.
  const merged = u => { const out = [], had = new Set(), src = ["cf", "taste", "content", "repeat"], at = [0, 0, 0, 0]; for (let t = 0, idle = 0; out.length < 10 && idle < 4; t++) { const s = t % 4, list = u.moods.any[src[s]]; while (at[s] < list.length && had.has(list[at[s]].spotify_id)) at[s]++; if (at[s] < list.length) { had.add(list[at[s]].spotify_id); out.push({ ...list[at[s]++], source: src[s] }); idle = 0; } else idle++; } return out; };
  const model = window.DemoModel, inA = new Set(a.live.items), inB = new Map(b.live.items.map((x, i) => [x, b.live.plays ? b.live.plays[i] : null])), both = a.live.items.filter(x => inB.has(x)).length;
  const la = merged(a), lb = merged(b), idsA = new Set(la.map(t => t.spotify_id)), idsB = new Set(lb.map(t => t.spotify_id)), same = la.filter(t => idsB.has(t.spotify_id)).length;

  const box = el("section", null, "band fx-person"); box.setAttribute("translate", "no"); box.setAttribute("aria-label", a.person);
  box.append(el("h2", L(`${a.person}: playlist against listening history`, `${a.person}: çalma listesi ve dinleme geçmişi`)),
    el("p", L("The same person seen twice. The playlist says what was saved; the history says what was played, and how often.", "Aynı kişi, iki kaynak. Çalma listesi neyin kaydedildiğini, geçmiş neyin kaç kez dinlendiğini söyler."), "voice"));

  const total = a.live.items.length + b.live.items.length - both, share = el("div", null, "share"), parts = [[a.live.items.length - both, "only-a", L("only in the playlist", "yalnız çalma listesinde")], [both, "both", L("in both", "ikisinde de")], [b.live.items.length - both, "only-b", L("only in the history", "yalnız geçmişte")]];
  for (const [n, c, t] of parts) { const s = el("div", null, c); s.style.flexGrow = n / total; s.append(el("b", num(n)), el("span", t)); share.append(s); }
  box.append(el("h3", L("Songs the model knows", "Modelin tanıdığı şarkılar")), share);

  const table = el("table"), row = (cells, tag) => { const r = el("tr"); cells.forEach((c, i) => { const x = el(i && !tag ? "td" : "th", c); x.scope = tag ? "col" : i ? "" : "row"; if (!x.scope) x.removeAttribute("scope"); r.append(x); }); table.append(r); }, P = a.profile, H = b.profile, first = p => p.top_artists.slice(0, 3).map(x => x.name).join(", ");
  row(["", L("Playlist", "Çalma listesi"), L("Listening history", "Dinleme geçmişi")], "th");
  row([L("Songs found in the catalogue", "Katalogda bulunan şarkı"), `${num(P.n_matched)} / ${num(P.n_playlist)}`, `${num(H.n_matched)} / ${num(H.n_playlist)}`]);
  row([L("Plays", "Dinleme"), L("not known", "bilinmiyor"), num(H.total_plays)]);
  row([L("Repeat share", "Tekrar payı"), L("not known", "bilinmiyor"), pct(H.repeat_intensity)]);
  row([L("Mainstreaminess, 0 to 1", "Ana akım düzeyi, 0–1"), P.mean_popularity.toFixed(2), H.mean_popularity.toFixed(2)]);
  row([L("Artist diversity", "Sanatçı çeşitliliği"), pct(P.artist_evenness), pct(H.artist_evenness)]);
  row([L("Top artists", "En çok sanatçılar"), first(P), first(H)]);
  const wrap = el("div", null, "tablewrap"); wrap.append(table); box.append(wrap);

  // A song offered as new from one source can already be known from the other one, and the page says so.
  function column(head, list, other, mark) {
    const c = el("div"), ol = el("ol"); c.append(el("h3", head));
    for (const t of list) {
      const li = el("li"), text = el("div"), note = mark(t); text.append(el("b", t.title), el("span", t.artist)); li.append(symbol(t.source, ""), text);
      if (other.has(t.spotify_id)) li.append(el("small", L("in both lists", "iki listede de"), "both"));
      else if (t.source !== "repeat" && note) li.append(el("small", note));
      ol.append(li);
    }
    c.append(ol); return c;
  }
  const lists = el("div", null, "lists"), item = t => model ? model.itemOf(t.spotify_id) : -1;
  lists.append(column(L("Ten songs from the playlist", "Çalma listesinden on öneri"), la, idsB, t => { const n = inB.get(item(t)); return n ? L(`played ${n} ${n === 1 ? "time" : "times"}`, `${n} kez dinlenmiş`) : ""; }),
    column(L("Ten songs from the history", "Dinleme geçmişinden on öneri"), lb, idsA, t => inA.has(item(t)) ? L("already in the playlist", "zaten çalma listesinde") : ""));
  box.append(el("h3", L(`Same model, two inputs: ${same} of 10 recommendations are the same`, `Aynı model, iki girdi: 10 öneriden ${same} tanesi aynı`)), lists,
    el("p", L("Each list knows only its own source, so a song that is new for one can be known in the other. Examples, not an evaluation.", "Her liste yalnız kendi kaynağını bilir; biri için yeni olan şarkı ötekinde bilinen olabilir. Örnektir, değerlendirme değildir."), "sub small"));
  before.before(box);
  const jump = el("a", L("Compare playlist and history", "Çalma listesi ile geçmişi karşılaştır"), "fx-jump"); jump.href = "#fx-person"; box.id = "fx-person"; jump.setAttribute("translate", "no");
  document.getElementById("about").after(jump);
  const update = () => { jump.hidden = box.hidden = !["playlist", "history"].includes(D.user); };
  people.addEventListener("click", update); update();
})();
