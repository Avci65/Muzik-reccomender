// The demo model in the browser: a history goes in, the same data object that scripts/build_demo_data.py writes comes out.
// Needs demo/catalog_data.js (local, scripts/build_demo_catalog.py). Without that file this script does nothing.
// The item factors stay fixed. Only the listener's own vector is solved again (the ALS user step of Hu et al. 2008),
// so an added song changes the lists at once and nothing is retrained.
(function () {
  "use strict";
  const C = typeof window !== "undefined" && window.DEMO_CATALOG;
  if (!C) return;
  const K = 10, LISTS = 3, PER_ARTIST = 2, POOL = 200, NEAR = 3, REPORT_LAMBDA = .2;
  const LAMBDAS = ["0.0", "0.1", "0.2", "0.4", "0.8"], WEIGHTS = ["0.5", "0.75", "1.0"];
  const MOODS = ["any", "energetic_bright", "energetic_intense", "calm_bright", "calm_melancholic"], SOURCES = ["cf", "taste", "content", "repeat"];
  const BINS = [[1, 1], [2, 2], [3, 5], [6, 10], [11, 20], [21, Infinity]];
  let M = null; // unpacked on first use

  function unpack() {
    const n = C.n;
    let bin;
    if (Uint8Array.fromBase64) bin = Uint8Array.fromBase64(C.data);
    else { const raw = atob(C.data); bin = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) bin[i] = raw.charCodeAt(i); }
    C.data = null; // unpacked once; the text is not needed again
    let at = 0;
    const take = (Type, length) => { const out = new Type(bin.buffer, bin.byteOffset + at, length); at += out.byteLength; return out; };
    // The same order as in scripts/build_demo_catalog.py, the wide types first.
    const F32 = Float32Array, U32 = Uint32Array, U16 = Uint16Array, U8 = Uint8Array, I8 = Int8Array;
    M = { gram: take(F32, C.dims * C.dims), fScale: take(F32, n), aScale: take(F32, n), sScale: take(F32, C.sound), pop: take(F32, n), pct: take(F32, n),
      gAt: take(U32, n + 1), shownAt: take(U32, n + 1), gW: take(F32, C.genre_nnz), valence: take(U16, n), energy: take(U16, n), gId: take(U16, C.genre_nnz),
      shown: take(U16, C.shown_nnz), dance: take(U8, n), tempo: take(U8, n), mood: take(U8, n), has: take(U8, n),
      f: take(I8, n * C.dims), a: take(I8, n * C.audio), s: take(I8, n * C.sound) };
    M.title = []; M.artist = []; M.spotify = []; M.find = [];
    for (const line of C.text.split("\n")) { const [t, a, id] = line.split("\t"); M.title.push(t); M.artist.push(a); M.spotify.push(id); M.find.push(plain(t + " " + a)); }
    M.first = M.artist.map(a => a.split(",")[0].trim().toLowerCase());
  }
  const model = () => { if (!M) unpack(); return M; };
  // ı has no decomposed form, so it is replaced by hand.
  const plain = s => s.toLowerCase().normalize("NFKD").replace(/[\u0300-\u036f]/g, "").replace(/ı/g, "i").replace(/[^\p{L}\p{N}]+/gu, " ").trim();

  // Every word has to start a word of the title or the artist. A full title or artist name comes first, then listeners.
  function scored(text) {
    const m = model(), words = plain(text).split(" ").filter(Boolean), hits = [];
    if (!words.length) return hits;
    const whole = words.join(" ");
    for (let i = 0; i < C.n; i++) {
      const s = " " + m.find[i];
      if (words.every(w => s.includes(" " + w))) hits.push([i, m.pop[i] + (plain(m.first[i]) === whole || plain(m.title[i]) === whole ? 2 : s.startsWith(" " + whole) ? 1 : 0)]);
    }
    return hits;
  }
  const search = (text, limit) => scored(text).sort((x, y) => y[1] - x[1] || x[0] - y[0]).slice(0, limit).map(h => h[0]);

  // Inverse of a symmetric positive definite matrix (Gauss-Jordan without pivoting).
  function inverse(a, d) {
    const x = new Float64Array(d * d);
    for (let i = 0; i < d; i++) x[i * d + i] = 1;
    for (let c = 0; c < d; c++) {
      const p = 1 / a[c * d + c];
      for (let j = 0; j < d; j++) { a[c * d + j] *= p; x[c * d + j] *= p; }
      for (let r = 0; r < d; r++) {
        const f = r === c ? 0 : a[r * d + c];
        if (f) for (let j = 0; j < d; j++) { a[r * d + j] -= f * a[c * d + j]; x[r * d + j] -= f * x[c * d + j]; }
      }
    }
    return x;
  }
  const times = (rows, scale, n, d, v) => { // int8 rows times one vector
    const out = new Float64Array(n);
    for (let i = 0, k = 0; i < n; i++) { let s = 0; for (let j = 0; j < d; j++) s += rows[k++] * v[j]; out[i] = s * scale[i]; }
    return out;
  };
  function minmax(x, use) { // over the usable tracks; the others stay at -Infinity
    let lo = Infinity, hi = -Infinity;
    for (let i = 0; i < x.length; i++) if (use[i]) { if (x[i] < lo) lo = x[i]; if (x[i] > hi) hi = x[i]; }
    const span = hi - lo, out = new Float64Array(x.length).fill(-Infinity);
    for (let i = 0; i < x.length; i++) if (use[i]) out[i] = span > 1e-12 ? (x[i] - lo) / span : 0;
    return out;
  }
  // Best k usable tracks. Tracks are stored in id order, so equal scores keep the order of the report's tie rule.
  function best(score, use, k) {
    const at = [];
    for (let i = 0; i < score.length; i++) if (use[i]) at.push(i);
    return at.sort((x, y) => Math.fround(score[y]) - Math.fround(score[x]) || x - y).slice(0, k);
  }
  const round = (x, digits) => +x.toFixed(digits);
  const lazy = (o, name, make) => Object.defineProperty(o, name, { configurable: true, enumerable: true, get() { const value = make(); Object.defineProperty(o, name, { value, enumerable: true }); return value; } });
  const quartiles = values => {
    const v = values.filter(x => x !== null).sort((x, y) => x - y), q = p => { const at = p * (v.length - 1), lo = Math.floor(at); return v[lo] + (at - lo) * ((v[lo + 1] === undefined ? v[lo] : v[lo + 1]) - v[lo]); };
    return v.length ? [.25, .5, .75].map(p => round(q(p), 3)) : null;
  };
  const top = (map, k) => [...map].sort((x, y) => y[1] - x[1]).slice(0, k);

  // base: { label, items, plays, known }, known = false when the play counts of the history are not known.
  // added: [{ item, plays }]. share: what the added songs weigh together. "plays" gives every added song only its own
  // plays, as the model does for all others; a number between 0 and 1 is that share of the whole profile.
  const build = (base, added, share) => page(rank(base, added, share), base, share);

  // The rankings of one listener, and what is known about each track.
  function rank(base, added, share) {
    const m = model(), n = C.n, d = C.dims, old = base.items.length;
    const plays = new Map(base.items.map((it, i) => [it, base.known ? base.plays[i] : 1]));
    const extra = new Map(added.map(a => [a.item, a.plays]));
    const items = [...plays.keys(), ...[...extra.keys()].filter(i => !plays.has(i))], count = items.map(i => (plays.get(i) || 0) + (extra.get(i) || 0));
    // One weight per history track: log(1 + plays), then scaled when the added songs get a share of their own.
    const log = count.map(p => Math.log1p(p)), mine = items.map(i => extra.has(i)), sum = (list, keep) => list.reduce((s, x, i) => keep(i) ? s + x : s, 0);
    const own = typeof share === "number" && old && extra.size, all = i => 1;
    const conf = log.map(x => 1 + C.alpha * x), confOld = sum(conf, i => !mine[i]), confNew = sum(conf, i => mine[i]);
    const c = own ? conf.map((x, i) => share >= 1 ? (mine[i] ? x : 0) : mine[i] ? x * share / (1 - share) * confOld / confNew : x) : conf;
    const part = list => { // the same shares for the taste and the content profile
      if (!own) return list;
      const a = sum(list, i => !mine[i]), b = sum(list, i => mine[i]);
      return list.map((x, i) => mine[i] ? x / b * share : a ? x / a * (1 - share) : 0);
    };

    // The user step: (Y'Y + Y'(C - I)Y + reg I) x = Y'C 1. Tracks with weight 0 are left out.
    const V = items.map(i => { const v = new Float64Array(d), at = i * d, s = m.fScale[i]; for (let j = 0; j < d; j++) v[j] = m.f[at + j] * s; return v; });
    const A = Float64Array.from(m.gram), b = new Float64Array(d);
    V.forEach((v, h) => { if (!c[h]) return; const w = c[h] - 1; for (let i = 0; i < d; i++) { b[i] += c[h] * v[i]; const f = w * v[i]; for (let j = 0; j < d; j++) A[i * d + j] += f * v[j]; } });
    for (let i = 0; i < d; i++) A[i * d + i] += C.regularization;
    const inv = inverse(A, d), solve = v => { const x = new Float64Array(d); for (let i = 0; i < d; i++) { let s = 0; for (let j = 0; j < d; j++) s += inv[i * d + j] * v[j]; x[i] = s; } return x; };
    const cf = times(m.f, m.fScale, n, d, solve(b));

    const seen = new Uint8Array(n), fresh = new Uint8Array(n).fill(1);
    for (const i of items) { seen[i] = 1; fresh[i] = 0; }
    const cf01 = minmax(cf, fresh);
    const tasteW = part(count), total = sum(tasteW, all), meanPop = items.reduce((s, i, h) => s + m.pct[i] * tasteW[h], 0) / total;
    const taste = {};
    for (const l of LAMBDAS) lazy(taste, l, () => cf01.map((x, i) => x - +l * (1 - meanPop) * m.pop[i]));

    // Content: the mean of the known tracks' audio and genre vectors, compared with every new track.
    const content = (() => {
      const w = part(log), audio = new Float64Array(C.audio), genre = new Float64Array(C.genres.length + 1000);
      items.forEach((i, h) => {
        if (!m.has[i]) return;
        for (let j = 0; j < C.audio; j++) audio[j] += w[h] * m.a[i * C.audio + j] * m.aScale[i];
        for (let g = m.gAt[i]; g < m.gAt[i + 1]; g++) genre[m.gId[g]] += w[h] * m.gW[g];
      });
      const s = times(m.a, m.aScale, n, C.audio, audio), use = fresh.map((x, i) => x && m.has[i]);
      for (let i = 0; i < n; i++) for (let g = m.gAt[i]; g < m.gAt[i + 1]; g++) s[i] += genre[m.gId[g]] * m.gW[g];
      const s01 = minmax(s, use);
      return cf01.map((x, i) => use[i] ? (1 - C.gamma) * x + C.gamma * s01[i] : x);
    })();

    // ---- What the page shows about one track
    const facts = i => ({ title: m.title[i], artist: m.artist[i], pop: m.pop[i], at: at(i), dance: m.dance[i] === 255 ? null : m.dance[i] / 100, tempo: m.tempo[i] || null, mood: m.mood[i], genres: genres(i) });
    const song = i => `${m.title[i]} (${m.artist[i]})`, unit = x => x === 65535 ? null : x / 1000, at = i => m.valence[i] === 65535 || m.energy[i] === 65535 ? null : [unit(m.valence[i]), unit(m.energy[i])];
    const genres = i => Array.from(m.shown.subarray(m.shownAt[i], m.shownAt[i + 1]), g => C.genres[g]);
    const genreCount = new Map();
    for (const i of items) for (const g of genres(i)) genreCount.set(g, (genreCount.get(g) || 0) + 1);
    const topGenres = top(genreCount, 10).map(g => g[0]);
    let cfRank = null;
    const rankOf = i => { if (!cfRank) { cfRank = new Uint32Array(n); best(cf, fresh, n).forEach((x, r) => { cfRank[x] = r + 1; }); } return cfRank[i]; };
    const roots = new Map();
    function because(i) { // the history tracks that add most to the collaborative score
      if (!roots.has(i)) {
        const v = new Float64Array(d); for (let j = 0; j < d; j++) v[j] = m.f[i * d + j] * m.fScale[i];
        const x = solve(v), add = V.map((h, k) => { let s = 0; for (let j = 0; j < d; j++) s += x[j] * h[j]; return s * c[k]; });
        roots.set(i, items.map((_, k) => k).sort((p, q) => add[q] - add[p] || p - q).slice(0, 3).map(k => items[k]));
      }
      return roots.get(i);
    }
    const playsOf = new Map(items.map((i, h) => [i, count[h]]));
    function describe(i, source) {
      const mood = MOODS[m.mood[i]], t = { popularity: round(m.pop[i], 3), title: m.title[i], artist: m.artist[i], genres: genres(i).slice(0, 3), spotify_id: m.spotify[i], energy: m.energy[i] === 65535 ? null : round(unit(m.energy[i]), 2),
        valence: m.valence[i] === 65535 ? null : round(unit(m.valence[i]), 2), danceability: m.dance[i] === 255 ? null : m.dance[i] / 100, tempo: m.tempo[i] || null, mood: m.mood[i] ? mood : null, source };
      if (source === "repeat") { t.plays = base.known ? playsOf.get(i) : null; return t; }
      const from = because(i);
      t.because = from.map(song); t.because_at = from.map(at); t.because_id = from.map(j => m.spotify[j]); t.cf_rank = rankOf(i);
      if (source === "content") { const shared = genres(i).filter(g => topGenres.includes(g)).slice(0, 3); if (shared.length) t.shared_genres = shared; }
      return t;
    }

    // ---- The rankings
    const inMood = (use, mood) => mood === "any" ? use : use.map((x, i) => x && MOODS[m.mood[i]] === mood ? 1 : 0);
    const scoreOf = (s, l) => s === "cf" || s === "repeat" ? cf : s === "content" ? content : taste[l];
    const list = (s, l, mood, k) => best(scoreOf(s, l), inMood(s === "repeat" ? seen : fresh, mood), k);
    // Sound match: the best 200 of a ranking, reordered by the distance to the nearest known tracks.
    let space = null;
    function near(i) {
      if (!space) space = items.map(k => k * C.sound);
      const e = space.map((k, h) => { let s = 0; for (let j = 0; j < C.sound; j++) { const x = (m.s[i * C.sound + j] - m.s[k + j]) * m.sScale[j]; s += x * x; } return [Math.sqrt(s), h]; }).sort((x, y) => x[0] - y[0] || x[1] - y[1]).slice(0, NEAR);
      return { far: e.reduce((s, x) => s + x[0], 0) / e.length, like: e.map(x => items[x[1]]) };
    }
    const nearOf = new Map(), nearTo = i => { if (!nearOf.has(i)) nearOf.set(i, near(i)); return nearOf.get(i); };
    function bySound(s, l, mood, w, k) {
      const pool = list(s, l, mood, POOL), scale = x => { const lo = Math.min(...x), span = Math.max(...x) - lo; return x.map(v => span > 0 ? (v - lo) / span : 0); };
      if (!pool.length) return [];
      const a = scale(pool.map(i => scoreOf(s, l)[i])), b = scale(pool.map(i => nearTo(i).far)), v = a.map((x, r) => (1 - w) * x - w * b[r]);
      return pool.map((_, r) => r).sort((p, q) => v[q] - v[p] || p - q).slice(0, k).map(r => [pool[r], r + 1]);
    }
    const like = i => nearTo(i).like.map(j => ({ title: m.title[j], artist: m.artist[j], spotify_id: m.spotify[j], tempo: m.tempo[j] || null, at: at(j) }));
    return { items, count, old, added: extra.size, meanPop, facts, describe, like, list, bySound, first: i => m.first[i] };
  }

  // The data object of the page. R is what rank() returns, from one model or from two (features/turkish-model.js).
  // The lists are made when the page first asks for them.
  function page(R, base, share) {
    const { items, count, old, meanPop, facts, describe, list, bySound } = R, song = items.map(facts);
    const moods = {}, taste_by_lambda = {};
    for (const mood of MOODS) lazy(moods, mood, () => { const o = {}; for (const s of SOURCES) lazy(o, s, () => list(s, "0.2", mood, K).map(i => describe(i, s))); return o; });
    for (const l of LAMBDAS) if (+l !== REPORT_LAMBDA) { taste_by_lambda[l] = {}; for (const mood of MOODS) lazy(taste_by_lambda[l], mood, () => list("taste", l, mood, K).map(i => describe(i, "taste"))); }

    const tracks = [], slots = new Map(), knownTracks = [], knownSlots = new Map();
    const slot = i => { if (!slots.has(i)) { slots.set(i, tracks.length); const t = describe(i, "content"); delete t.source; t.sound_like = R.like(i); tracks.push(t); } return slots.get(i); };
    const knownSlot = i => { if (!knownSlots.has(i)) { knownSlots.set(i, knownTracks.length); knownTracks.push(describe(i, "repeat")); } return knownSlots.get(i); };
    // What three lists of ten need, with and without at most two tracks per artist.
    function keep(ranked) {
      const out = new Set(ranked.slice(0, LISTS * K).keys());
      let left = [...ranked.keys()];
      for (let p = 0; p < LISTS; p++) {
        const used = {}, taken = new Set();
        for (const r of left) { if (taken.size === K) break; const a = R.first(ranked[r]); if ((used[a] || 0) < PER_ARTIST) { used[a] = (used[a] || 0) + 1; taken.add(r); } }
        taken.forEach(r => out.add(r)); left = left.filter(r => !taken.has(r));
      }
      return [...out].sort((x, y) => x - y);
    }
    const each = make => { const o = {}; lazy(o, "cf", () => make("cf")); lazy(o, "content", () => make("content")); o.taste = {}; for (const l of LAMBDAS) lazy(o.taste, l, () => make("taste", l)); return o; };
    const sound = { tracks, lists: {} }, deep = { known: knownTracks, lists: { 0: {} } };
    for (const mood of MOODS) lazy(deep.lists[0], mood, () => {
      const o = each((s, l) => { const r = list(s, l, mood, 3000); return keep(r).map(k => [slot(r[k]), k + 1]); });
      lazy(o, "repeat", () => { const r = list("repeat", "", mood, 3000); return keep(r).map(k => [knownSlot(r[k]), k + 1]); });
      return o;
    });
    for (const w of WEIGHTS) {
      sound.lists[w] = {}; deep.lists[w] = {};
      for (const mood of MOODS) {
        lazy(sound.lists[w], mood, () => each((s, l) => bySound(s, l, mood, +w, K).map(([i, was]) => [slot(i), was])));
        lazy(deep.lists[w], mood, () => each((s, l) => { const r = bySound(s, l, mood, +w, POOL); return keep(r.map(x => x[0])).map(k => [slot(r[k][0]), k + 1, r[k][1]]); }));
      }
    }

    const genreCount = new Map(), artistCount = new Map();
    song.forEach((s, h) => { for (const g of s.genres) genreCount.set(g, (genreCount.get(g) || 0) + 1); artistCount.set(s.artist, (artistCount.get(s.artist) || 0) + (base.known ? count[h] : 1)); });
    const known = !!base.known, artists = [...artistCount.values()], all2 = artists.reduce((s, x) => s + x, 0), H = -artists.reduce((s, x) => s + x / all2 * Math.log(x / all2), 0);
    const col = f => song.map(f), mean = v => { const x = v.filter(y => y !== null); return x.length ? round(x.reduce((s, y) => s + y, 0) / x.length, 2) : null; }, sumPlays = count.reduce((s, x) => s + x, 0);
    const energy = col(s => s.at && s.at[1]), valence = col(s => s.at && s.at[0]);
    return {
      label: base.label, live: { items, added: R.added, share },
      profile: {
        n_playlist: (base.n_playlist || old) + items.length - old, n_matched: items.length, known_plays: known, mean_popularity: round(meanPop, 2), penalty_per_lambda: round(1 - meanPop, 4),
        repeat_intensity: known ? round(1 - items.length / sumPlays, 2) : null, total_plays: known ? sumPlays : null, n_artists: artists.length, artist_entropy: round(H, 2), artist_evenness: artists.length > 1 ? round(H / Math.log(artists.length), 2) : 0,
        mean_energy: mean(energy), mean_valence: mean(valence),
        usual: { popularity: quartiles(col(s => s.pop)), energy: quartiles(energy), valence: quartiles(valence), danceability: quartiles(col(s => s.dance)), tempo: quartiles(col(s => s.tempo)) },
        mood_tracks: Object.fromEntries(MOODS.slice(1).map((x, k) => [x, song.filter(s => s.mood === k + 1).length])),
        play_histogram: known ? BINS.map(([lo, hi]) => ({ label: lo === hi ? String(lo) : hi === Infinity ? lo + "+" : `${lo}\u2013${hi}`, tracks: count.filter(p => p >= lo && p <= hi).length })) : null,
        top_tracks: known ? items.map((i, h) => [i, count[h], h]).sort((x, y) => y[1] - x[1] || x[0] - y[0]).slice(0, 5).map(([, p, h]) => ({ name: song[h].title, artist: song[h].artist, count: p })) : null,
        top_artists: top(artistCount, 10).map(([name, k]) => ({ name, count: k })), top_genres: top(genreCount, 10).map(([name, k]) => ({ name, count: k }))
      },
      moods, get lists() { return moods.any; }, history: song.map(s => s.at).filter(Boolean), taste_by_lambda, sound, deep
    };
  }

  const info = i => { const m = model(); return { item: i, title: m.title[i], artist: m.artist[i], spotify_id: m.spotify[i] }; };
  const itemOf = id => model().spotify.indexOf(id);
  const popular = k => { const m = model(), seen = new Set(); return [...Array(C.n).keys()].sort((x, y) => m.pop[y] - m.pop[x]).filter(i => !seen.has(m.first[i]) && seen.add(m.first[i])).slice(0, k); };
  // Rows named like their album often have the Spotify id of another song of it; for these the app searches by name.
  const albums = new Set(C.album || []), unsure = i => albums.has(i);
  const address = (id, title, artist) => { const i = itemOf(id); return i >= 0 && unsure(i) ? "spotify:search:" + encodeURIComponent(`${title || model().title[i]} ${artist || model().artist[i]}`) : "spotify:track:" + encodeURIComponent(id); };
  window.DemoModel = { unsure, address, popular, search, build, info, itemOf, tracks: C.n, listeners: C.listeners,
    parts: { percentile: i => model().pct[i], rank, page, scored, plain, inverse, times, minmax, best, round, K, LISTS, NEAR, POOL, LAMBDAS, MOODS } }; // for features/turkish-model.js
})();
