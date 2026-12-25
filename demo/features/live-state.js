// Songs added by hand or played from the list, kept per listener while the browser tab is open. Flag: live_songs.
// Load after demo_data.js, playlist_data.js, catalog_data.js and features/live-model.js, and before shared.js, so that every
// page reads the changed listener like any other one. Without the local catalogue nothing here runs and the demo is unchanged.
(function () {
  "use strict";
  const model = window.DemoModel, users = window.DEMO_DATA && window.DEMO_DATA.users;
  if (!model || !users || !(window.DemoFxConfig || {}).live_songs) return;
  const KEY = "demo_live_songs", OWN = "own", SHARES = ["plays", 1 / 3, 1], turkish = (() => {
    const asked = new URLSearchParams(location.search).get("lang");
    if (asked) return asked === "tr";
    try { return localStorage.getItem("demo_lang") === "tr"; } catch (e) { return false; }
  })();
  let saved = { songs: {}, share: 1, uploads: {} };
  try { saved = Object.assign(saved, JSON.parse(sessionStorage.getItem(KEY))); } catch (e) { /* nothing stored, or storage is off */ }
  const save = () => { try { sessionStorage.setItem(KEY, JSON.stringify(saved)); return true; } catch (e) { return false; /* private window */ } };
  // Listeners added with a file (features/upload.js): matched track numbers and play counts, kept only while the tab is open.
  if (saved.tracks !== model.tracks) { saved.uploads = {}; saved.songs = {}; saved.tracks = model.tracks; } // another catalogue has other numbers
  for (const id in saved.uploads) {
    const up = saved.uploads[id], u = model.build({ label: up.label, items: up.items, plays: up.plays, known: !!up.plays, n_playlist: up.n }, [], "plays");
    u.kind = up.kind; u.live.plays = up.plays; users[id] = u;
  }

  const given = { ...users }, plain = {}, bases = {};
  for (const id in given) {
    const from = given[id].live || model.listeners[id];
    if (from) bases[id] = { label: given[id].label, items: from.items, plays: from.plays, known: !!from.plays, n_playlist: given[id].profile.n_playlist };
  }
  bases[OWN] = { label: turkish ? "Kendi şarkıların" : "Your own songs", items: [], plays: [], known: true };

  const songs = id => saved.songs[id] || [];
  function empty() { // the page needs the same fields before the first song is there
    const none = { cf: [], taste: [], content: [], repeat: [], mixed: [] }, moods = {}, by = {}, pages = {}, tastes = {};
    for (const l of ["0.0", "0.1", "0.2", "0.4", "0.8"]) tastes[l] = [];
    for (const m of ["any", "energetic_bright", "energetic_intense", "calm_bright", "calm_melancholic"]) { moods[m] = none; pages[m] = { cf: [], content: [], repeat: [], taste: tastes }; }
    for (const l in tastes) by[l] = Object.fromEntries(Object.keys(moods).map(m => [m, []]));
    const lists = { 0: pages, "0.5": pages, "0.75": pages, "1.0": pages };
    return { label: bases[OWN].label, live: { items: [], added: 0 }, moods, lists: none, history: [], taste_by_lambda: by, sound: { tracks: [], lists }, deep: { known: [], lists },
      profile: { n_playlist: 0, n_matched: 0, known_plays: true, mean_popularity: 0, penalty_per_lambda: 1, repeat_intensity: 0, total_plays: 0, n_artists: 0, artist_entropy: 0, artist_evenness: 0, mean_energy: 0, mean_valence: 0,
        usual: { popularity: null, energy: null, valence: null, danceability: null, tempo: null }, mood_tracks: { energetic_bright: 0, energetic_intense: 0, calm_bright: 0, calm_melancholic: 0 }, play_histogram: [], top_tracks: [], top_artists: [], top_genres: [] } };
  }
  function apply(id) {
    const list = songs(id);
    if (list.length) users[id] = Object.assign(model.build(bases[id], list, id === OWN ? "plays" : SHARES[saved.share]), given[id] && { kind: given[id].kind });
    else if (id !== OWN) users[id] = given[id];
    else if (document.getElementById("rows")) users[OWN] = empty(); // only the recommendations page can start without a song
    else delete users[OWN];
  }
  const change = (id, list) => { if (list.length) saved.songs[id] = list; else delete saved.songs[id]; save(); apply(id); };

  window.DemoLive = {
    upload(up) { let k = 1; while (saved.uploads["file" + k]) k++; saved.uploads["file" + k] = up; if (save()) return "file" + k; delete saved.uploads["file" + k]; return null; },
    isUpload: id => !!saved.uploads[id], dropUpload(id) { delete saved.uploads[id]; delete saved.songs[id]; save(); },
    OWN, turkish, songs, shares: SHARES, get share() { return saved.share; },
    can: id => !!bases[id], has: (id, item) => bases[id].items.includes(item) || songs(id).some(s => s.item === item),
    add(id, item) { const old = songs(id).find(s => s.item === item); change(id, old ? songs(id).map(s => s === old ? { item, plays: s.plays + 1 } : s) : [...songs(id), { item, plays: 1 }]); },
    remove(id, item) { change(id, songs(id).filter(s => s.item !== item)); },
    clear(id) { change(id, []); },
    setShare(n, id) { saved.share = n; save(); apply(id); },
    // The same listener without the added songs, from the same browser model, so that a comparison shows only their effect.
    before(id) { return id === OWN ? null : plain[id] || (plain[id] = model.build(bases[id], [], "plays")); }
  };
  for (const id in bases) if (id === OWN || songs(id).length) apply(id);
})();
