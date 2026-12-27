// index.html: add a listener from a Spotify listening history or from a playlist. Flag: upload.
// The files are read in this browser and stay there: only the matched track numbers and play counts are kept, in this tab.
// Needs features/live-state.js, so it is only there when demo/catalog_data.js exists.
(function () {
  "use strict";
  const live = window.DemoLive, model = window.DemoModel, people = document.getElementById("people");
  if (!(window.DemoFxConfig || {}).upload || !live || !model || !people || !window.Demo) return;
  const { el, button } = window.Demo, L = (en, tr) => live.turkish ? tr : en, MIN_MS = 30000, num = x => x.toLocaleString(live.turkish ? "tr" : "en");
  const fail = (en, tr) => { throw new Error("say:" + L(en, tr)); };

  // ---- Reading. A row is { id, title, artist, plays }; the id may be missing.
  const idOf = s => { const m = /(?:spotify:track:|open\.spotify\.com\/(?:intl-[a-z]+\/)?track\/)([A-Za-z0-9]{22})/.exec(s || ""); return m ? m[1] : /^[A-Za-z0-9]{22}$/.test((s || "").trim()) ? s.trim() : null; };
  function json(text, name) { try { return JSON.parse(text); } catch (e) { return fail(`${name} is not a readable JSON file.`, `${name} okunabilir bir JSON dosyası değil.`); } }

  // files: [{ name, text }]. Both exports of Spotify: account data (msPlayed) and extended history (ms_played).
  function readHistory(files) {
    const rows = new Map(); let days = null, plays = 0;
    for (const { name, text } of files) {
      const data = json(text, name);
      if (!Array.isArray(data) && data && data.playlists) fail(`${name} is a playlist file. Use the playlist box.`, `${name} bir çalma listesi dosyası. Çalma listesi kutusunu kullan.`);
      if (!Array.isArray(data) || !data.some(r => r && ("msPlayed" in r || "ms_played" in r))) fail(`${name} is not a Spotify listening history.`, `${name} bir Spotify dinleme geçmişi değil.`);
      for (const r of data) {
        const title = r.trackName || r.master_metadata_track_name, artist = r.artistName || r.master_metadata_album_artist_name, ms = "msPlayed" in r ? r.msPlayed : r.ms_played, day = String(r.endTime || r.ts || "").slice(0, 10);
        if (!title || !artist || !(ms >= MIN_MS)) continue; // podcasts have no track, shorter plays are skips
        const key = artist + "\t" + title, row = rows.get(key) || { id: idOf(r.spotify_track_uri), title, artist, plays: 0 };
        row.plays++; plays++; rows.set(key, row);
        if (day) days = days ? [day < days[0] ? day : days[0], day > days[1] ? day : days[1]] : [day, day];
      }
    }
    return { rows: [...rows.values()], plays, days };
  }

  function table(text, cut) { // CSV or TSV with quotes
    const out = []; let row = [], cell = "", quoted = false;
    for (let i = 0; i < text.length; i++) {
      const c = text[i];
      if (quoted) { if (c === '"' && text[i + 1] === '"') { cell += c; i++; } else if (c === '"') quoted = false; else cell += c; }
      else if (c === '"' && !cell && cut !== "\t") quoted = true;
      else if (c === cut) { row.push(cell); cell = ""; }
      else if (c === "\n") { row.push(cell.replace(/\r$/, "")); out.push(row); row = []; cell = ""; }
      else cell += c;
    }
    if (cell || row.length) { row.push(cell); out.push(row); }
    return out.filter(r => r.some(x => x.trim()));
  }
  // One playlist from text: CSV or TSV with a header, copied Spotify links, or one "Artist - Title" per line.
  function readList(text) {
    text = text.replace(/^\ufeff/, "");
    const first = text.split("\n", 1)[0], cut = [",", ";", "\t"].sort((a, b) => first.split(b).length - first.split(a).length)[0];
    if (first.includes(cut)) {
      const rows = table(text, cut), head = rows[0].map(h => h.trim().toLowerCase()), col = re => head.findIndex(h => re.test(h));
      const title = col(/^(track ?name|track|title|song|song ?name|name|şarkı|şarkı adı)$/), artist = col(/^(artist|artists|artist ?name|artist ?name\(s\)|artist names|sanatçı|sanatçılar)$/), id = col(/^(track ?ur[il]|spotify ?(track ?)?(id|ur[il])|spotify[ _-]id|track ?id|ur[il]|url|id)$/);
      if (id >= 0 || title >= 0 && artist >= 0) return rows.slice(1).map(r => ({ id: id >= 0 ? idOf(r[id]) : null, title: r[title] || "", artist: r[artist] || "", plays: 1 })).filter(r => r.id || r.title && r.artist);
      if (rows[0].length >= 3 && idOf(rows[0][0])) return rows.map(r => ({ id: idOf(r[0]), title: r[1] || "", artist: r[2] || "", plays: 1 }));
    }
    if (/open\.spotify\.com\/(?:intl-[a-z]+\/)?playlist\//.test(text) && !idOf(text)) fail("A playlist link cannot be read without the internet. Open the playlist in the Spotify desktop app, select all songs, copy them and paste them here.", "Çalma listesi bağlantısı internetsiz okunamaz. Listeyi Spotify masaüstü uygulamasında aç, bütün şarkıları seçip kopyala ve buraya yapıştır.");
    return text.split(/\s*\n\s*/).filter(Boolean).flatMap(line => {
      const ids = line.split(/\s+/).map(idOf).filter(Boolean);
      if (ids.length) return ids.map(id => ({ id, title: "", artist: "", plays: 1 }));
      const at = line.search(/\s[-\u2013\u2014]\s/);
      return at > 0 ? [{ id: null, artist: line.slice(0, at), title: line.slice(at + 3), plays: 1, either: true }] : [];
    });
  }
  // Returns [{ name, rows }]: the playlist export of Spotify holds every playlist of the account.
  function readPlaylist({ name, text }) {
    if (!/^\s*[[{]/.test(text)) return [{ name: name.replace(/\.[^.]*$/, ""), rows: readList(text) }];
    const data = json(text, name);
    if (Array.isArray(data) && data.some(r => r && ("msPlayed" in r || "ms_played" in r))) fail(`${name} is a listening history. Use the history box.`, `${name} bir dinleme geçmişi. Dinleme geçmişi kutusunu kullan.`);
    if (!data || !Array.isArray(data.playlists)) fail(`${name} has no playlists.`, `${name} içinde çalma listesi yok.`);
    return data.playlists.map(p => ({ name: p.name, rows: (p.items || []).map(x => x.track).filter(Boolean).map(t => ({ id: idOf(t.trackUri), title: t.trackName, artist: t.artistName, plays: 1 })) })).filter(p => p.rows.length);
  }

  // ---- Matching with the catalogue, by the same rules as scripts/build_demo_data.py: artist and title, then the Spotify id if the titles agree.
  const norm = s => s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/\s*[([].*?[)\]]/g, "").replace(/\s+-\s+.*$/, "").replace(/[^a-z0-9]+/g, " ").trim();
  let ids = null, names = null;
  function index() {
    ids = new Map(); names = new Map();
    for (let i = 0; i < model.tracks; i++) { const t = model.info(i), key = norm(t.artist.split(",")[0]) + "\t" + norm(t.title); ids.set(t.spotify_id, i); if (!names.has(key)) names.set(key, i); }
  }
  function match(rows) {
    if (!ids) index();
    const plays = new Map();
    for (const r of rows) {
      let i;
      const look = (artist, title) => { const t = norm(title); for (const a of [artist, artist.split(",")[0], artist.split(",")[0].split("&")[0]]) { const k = norm(a); if (i === undefined && k && t) i = names.get(k + "\t" + t); } };
      if (i === undefined && r.title) look(r.artist, r.title);
      if (i === undefined && r.either) look(r.title, r.artist); // "Title - Artist"
      const same = r.id ? ids.get(r.id) : undefined; // some rows carry the id of another song of the album
      if (i === undefined && same !== undefined && (r.title ? norm(model.info(same).title) === norm(r.title) : !model.unsure(same))) i = same;
      if (i !== undefined) plays.set(i, (plays.get(i) || 0) + r.plays);
    }
    const items = [...plays.keys()].sort((a, b) => a - b);
    return { items, plays: items.map(i => plays.get(i)) };
  }
  window.DemoImport = { readHistory, readPlaylist, match };

  // ---- The window with the two boxes
  const box = el("dialog", null, "fx-upload"), title = el("h2", L("Add a listener", "Dinleyici ekle")), name = el("input"), nameRow = el("label", L("Name", "Ad"), "who"), close = button("\u00d7", () => box.close(), "close"), cols = el("div", null, "two");
  box.setAttribute("translate", "no"); title.id = "fx-upload-title"; box.setAttribute("aria-labelledby", title.id);
  close.setAttribute("aria-label", L("Close", "Kapat")); name.maxLength = 40; name.value = L("New listener", "Yeni dinleyici"); nameRow.append(name);

  function card(kind, head, text, formats, accept, many) {
    const c = el("section"), pick = el("input"), drop = el("label", null, "drop"), msg = el("p", null, "msg"), next = el("div", null, "next");
    Object.assign(pick, { type: "file", accept, multiple: many }); pick.dataset.kind = kind;
    drop.append(pick, el("b", many ? L("Choose the files", "Dosyaları seç") : L("Choose the file", "Dosyayı seç")), el("span", many ? L("or drop them here", "ya da buraya bırak") : L("or drop it here", "ya da buraya bırak")));
    msg.setAttribute("role", "status");
    const list = el("ul", null, "formats"); for (const [n, t] of formats) { const li = el("li"); li.append(el("code", n), " " + t); list.append(li); }
    c.append(el("h3", head), el("p", text), drop, list);
    const say = (t, bad) => { msg.textContent = t; msg.classList.toggle("bad", !!bad); };
    async function take(files) {
      files = [...files]; next.replaceChildren(); if (!files.length) return;
      try {
        if (files.some(f => /\.zip$/i.test(f.name))) fail("Unzip the file first, then choose the files inside.", "Önce ZIP dosyasını çıkar, sonra içindeki dosyaları seç.");
        say(L("Reading\u2026", "Okunuyor\u2026"));
        const read = await Promise.all(files.map(async f => ({ name: f.name, text: await f.text() })));
        kind === "history" ? history(read) : playlists(read.flatMap(readPlaylist));
      } catch (e) { problem(e); }
      pick.value = "";
    }
    const problem = e => { if (!e.message.startsWith("say:")) console.warn(e); say(e.message.startsWith("say:") ? e.message.slice(4) : L("The file could not be read.", "Dosya okunamadı."), true); };
    function finish(rows, extra) {
      const found = match(rows), n = rows.length;
      if (!n) return say(L("No songs were found in it.", "İçinde şarkı bulunamadı."), true);
      if (found.items.length < 3) return say(L(`Only ${found.items.length} of ${num(n)} songs are in the demo's catalogue. At least 3 are needed.`, `${num(n)} şarkıdan yalnız ${found.items.length} tanesi demonun kataloğunda. En az 3 gerekli.`), true);
      const who = name.value.trim() || L("New listener", "Yeni dinleyici");
      const id = live.upload({ label: `${who}: ${kind === "history" ? "Spotify history" : "playlist"}`, kind, items: found.items, plays: kind === "history" ? found.plays : null, n: new Set(rows.map(r => r.id || r.artist + "\t" + r.title)).size, ...extra });
      if (!id) return say(L("This browser does not let the page keep the listener.", "Tarayıcı, sayfanın bu dinleyiciyi saklamasına izin vermiyor."), true);
      Demo.setUser(id); location.reload();
    }
    function history(read) { const h = readHistory(read); finish(h.rows, { all_plays: h.plays }); }
    function playlists(all) {
      if (all.length < 2) return finish(all.length ? all[0].rows : []);
      say(L("Which playlist?", "Hangi çalma listesi?"));
      const select = el("select"); select.setAttribute("aria-label", msg.textContent);
      all.forEach((p, i) => { const o = el("option", `${p.name} (${num(p.rows.length)})`); o.value = i; select.append(o); });
      next.append(select, button(L("Add", "Ekle"), () => finish(all[select.value].rows), "main"));
    }
    pick.onchange = () => take(pick.files);
    drop.ondragover = e => { e.preventDefault(); drop.classList.add("over"); }; drop.ondragleave = () => drop.classList.remove("over");
    drop.ondrop = e => { e.preventDefault(); drop.classList.remove("over"); take(e.dataTransfer.files); };
    if (kind === "playlist") {
      const area = el("textarea"); area.rows = 3; area.placeholder = "https://open.spotify.com/track/\u2026"; area.setAttribute("aria-label", L("Or paste the songs", "Ya da şarkıları yapıştır"));
      const go = button(L("Add the pasted songs", "Yapıştırılanları ekle"), () => { try { next.replaceChildren(); finish(readList(area.value)); } catch (e) { problem(e); } });
      c.append(el("p", L("Or select all songs in the Spotify desktop app, copy them and paste them here:", "Ya da Spotify masaüstü uygulamasında bütün şarkıları seçip kopyala ve buraya yapıştır:"), "paste"), area, go);
    }
    c.append(msg, next); return c;
  }
  cols.append(
    card("history", L("Spotify listening history", "Spotify dinleme geçmişi"), L("Has play counts, so the repeats are known. Best choice.", "Dinleme sayıları var, yani tekrarlar biliniyor. En iyi seçenek."), [
      ["StreamingHistory_music_0.json", L("account data, last year; choose all numbered files", "hesap verisi, son bir yıl; numaralı dosyaların hepsini seç")],
      ["Streaming_History_Audio_\u2026.json", L("extended history, all years", "genişletilmiş geçmiş, bütün yıllar")]], ".json,application/json,.zip", true),
    card("playlist", L("Playlist", "Çalma listesi"), L("Has no play counts: every song counts once.", "Dinleme sayısı yok: her şarkı bir kez sayılır."), [
      [".csv, .tsv", L("with title and artist columns, or a Spotify link column", "şarkı ve sanatçı sütunlu, ya da Spotify bağlantısı sütunlu")],
      ["Playlist1.json", L("from the Spotify account data", "Spotify hesap verisinden")],
      [".txt", L("one “Artist - Title” or Spotify link per line", "her satırda “Sanatçı - Şarkı” ya da Spotify bağlantısı")]], ".csv,.tsv,.txt,.json,.zip", false));
  box.append(close, title, nameRow, cols, el("p", L("Files are read only in this browser and are not sent anywhere. The listener is gone when this tab is closed.", "Dosyalar yalnız bu tarayıcıda okunur, hiçbir yere gönderilmez. Sekme kapanınca dinleyici silinir."), "sub small"));
  box.onclick = e => { if (e.target === box) box.close(); };
  document.body.append(box);

  const tile = button("", () => { box.showModal(); name.focus(); name.select(); }, "fx-tile"), plus = el("span", "+", "plus");
  tile.setAttribute("translate", "no"); plus.setAttribute("aria-hidden", "true"); tile.append(plus, L("Add a listener", "Dinleyici ekle")); people.append(tile);

  // ---- An added listener can be removed again
  const away = button(L("Remove this listener", "Bu dinleyiciyi kaldır"), () => { live.dropUpload(Demo.user); Demo.setUser(Object.keys(Demo.users)[0]); location.reload(); }, "fx-away"); away.setAttribute("translate", "no");
  const update = () => { away.hidden = !live.isUpload(Demo.user); };
  document.getElementById("about").after(away); people.addEventListener("click", update); update();
})();
