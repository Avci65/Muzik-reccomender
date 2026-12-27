// A second, separate model for Turkish songs, and the merge of both models into one listener. Flag: turkish.
// Needs demo/turkish_data.js (local, scripts/build_turkish_catalog.py). Without that file this script does nothing.
// Load after features/live-model.js and before features/live-state.js. The method is scripts/turkish_engine.py by Merve Selçuk:
// the scores of two models are not comparable, so they are never mixed. Every ranking is woven from both by rank, and the
// Turkish share of its places is the Turkish share of the known songs. A listener without Turkish songs gets the same lists as before.
// This is a demo feature. It was not evaluated with the report's protocol and is not in the report.
(function () {
  "use strict";
  const C = window.DEMO_TURKISH, main = window.DemoModel;
  if (!C || !main || !(window.DemoFxConfig || {}).turkish) return;
  if (C.main_tracks !== main.tracks) { console.warn("turkish_data.js was built for another catalog_data.js"); return; }
  const { rank, page, scored, plain, inverse, times, minmax, best, round, K, LISTS, NEAR, POOL, LAMBDAS, MOODS } = main.parts;
  const N = main.tracks, STYLE_PLACES = [2, 5, 8];
  let M = null; // unpacked on first use

  // Numbers: 0 to N-1 are the main catalogue. N and up are the rows of this model; the first C.own of them are only here,
  // the others are also in the main catalogue. home() gives a song in both its main number, so that it counts once.
  function model() {
    if (M) return M;
    const raw = atob(C.data), bin = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) bin[i] = raw.charCodeAt(i);
    C.data = null;
    let at = 0;
    const T = C.rows, n = C.n, take = (Type, length) => { const out = new Type(bin.buffer, at, length); at += out.byteLength; return out; };
    M = { gram: take(Float32Array, C.dims * C.dims), fScale: take(Float32Array, n), aScale: take(Float32Array, T), sScale: take(Float32Array, C.sound), pop: take(Float32Array, n), pct: take(Float32Array, n),
      main: take(Int32Array, T), same: take(Int32Array, T), number: take(Uint16Array, T), valence: take(Uint16Array, T), energy: take(Uint16Array, T), dance: take(Uint8Array, T), tempo: take(Uint8Array, T), spotifyPop: take(Uint8Array, T),
      mood: take(Uint8Array, T), has: take(Uint8Array, T), turkish: take(Uint8Array, T), style: take(Uint8Array, T), f: take(Int8Array, n * C.dims), a: take(Int8Array, T * C.audio), s: take(Int8Array, T * C.sound) };
    M.title = []; M.artist = []; M.spotify = [];
    for (const line of C.text.split("\n")) { const [t, a, id] = line.split("\t"); M.title.push(t); M.artist.push(a); M.spotify.push(id); }
    M.row = new Uint16Array(T); M.number.forEach((x, j) => { M.row[x] = j; });
    M.partner = new Map(C.pairs); M.artists = new Set(C.artists); M.bySpotify = new Map(); M.spotify.forEach((id, j) => { if (id && !M.bySpotify.has(id)) M.bySpotify.set(id, j); });
    return M;
  }
  const rowOf = i => i < N ? model().partner.get(i) : model().row[i - N], home = i => i < N || model().main[rowOf(i)] < 0 ? i : M.main[rowOf(i)];
  const isTurkish = i => { const j = rowOf(i); return j === undefined ? model().artists.has(i) : !!model().turkish[j]; };
  const spotify = j => M.main[j] < 0 ? M.spotify[j] : main.info(M.main[j]).spotify_id || M.spotify[j]; // one address per song

  // The four rankings of Turkish songs for one listener: the same steps as in the main model, with this model's own settings
  // (every known song counts once). songs: [{ j, plays, mine }]. Songs that too few people play are ranked by sound only.
  function turkishRank(songs, share, known) {
    const m = model(), n = C.n, T = C.rows, d = C.dims, own = typeof share === "number" && songs.some(s => !s.mine) && songs.some(s => s.mine);
    const split = w => { if (!own) return w; const sum = keep => w.reduce((x, y, i) => songs[i].mine === keep ? x + y : x, 0), a = sum(false), b = sum(true); return w.map((x, i) => songs[i].mine ? x / b * share : x / a * (1 - share)); };
    const core = songs.filter(s => s.j < n), seen = new Uint8Array(n), fresh = new Uint8Array(n).fill(1), heard = new Set(songs.map(s => m.same[s.j]));
    for (const s of core) { seen[s.j] = 1; fresh[s.j] = 0; }
    const coreOwn = own && core.some(s => !s.mine) && core.some(s => s.mine), base = 1 + C.alpha, nOld = core.filter(s => !s.mine).length, nNew = core.length - nOld;
    const c = core.map(s => !coreOwn ? base : share >= 1 ? (s.mine ? base : 0) : s.mine ? base * share / (1 - share) * nOld / nNew : base);
    const V = core.map(s => { const v = new Float64Array(d); for (let k = 0; k < d; k++) v[k] = m.f[s.j * d + k] * m.fScale[s.j]; return v; }), A = Float64Array.from(m.gram), b = new Float64Array(d);
    V.forEach((v, h) => { if (!c[h]) return; for (let x = 0; x < d; x++) { b[x] += c[h] * v[x]; const f = (c[h] - 1) * v[x]; for (let y = 0; y < d; y++) A[x * d + y] += f * v[y]; } });
    for (let x = 0; x < d; x++) A[x * d + x] += C.regularization;
    const inv = inverse(A, d), solve = v => { const x = new Float64Array(d); for (let i = 0; i < d; i++) { let s = 0; for (let k = 0; k < d; k++) s += inv[i * d + k] * v[k]; x[i] = s; } return x; };
    const cf = times(m.f, m.fScale, n, d, solve(b)), cf01 = minmax(cf, fresh);
    const pw = split(songs.map(s => s.plays)), rated = songs.map((s, h) => [s.j, pw[h]]).filter(x => x[0] < n), all = rated.reduce((x, r) => x + r[1], 0), meanPop = all ? rated.reduce((x, r) => x + m.pct[r[0]] * r[1], 0) / all : null;
    const taste = {}; for (const l of LAMBDAS) taste[l] = cf01.map((x, i) => x - +l * (1 - (meanPop === null ? 1 : meanPop)) * m.pop[i]);
    // The content ranking compares with the known songs that the model was fitted on, the sound-only ranking with all of them.
    const described = songs.filter(s => m.has[s.j]), lw = split(songs.map(s => Math.log1p(s.plays)));
    const closeTo = limit => { const p = new Float64Array(C.audio); songs.forEach((s, h) => { if (s.j < limit && m.has[s.j]) for (let k = 0; k < C.audio; k++) p[k] += lw[h] * m.a[s.j * C.audio + k] * m.aScale[s.j]; }); return times(m.a, m.aScale, T, C.audio, p); };
    const sim = closeTo(T), use = fresh.map((x, i) => x && m.has[i]), sim01 = minmax(closeTo(n).subarray(0, n), use), content = cf01.map((x, i) => use[i] ? (1 - C.gamma) * x + C.gamma * sim01[i] : x);

    const fits = fresh.map((x, i) => x && m.turkish[i] && !heard.has(m.same[i]) ? 1 : 0), again = seen.map((x, i) => x && m.turkish[i]), unheard = new Uint8Array(T);
    if (described.length) for (let j = n; j < T; j++) unheard[j] = m.style[j] && m.same[j] === j && !heard.has(j) ? 1 : 0;
    const inMood = (list, mood) => mood === "any" ? list : list.map((x, i) => x && MOODS[m.mood[i]] === mood ? 1 : 0), scoreOf = (s, l) => s === "cf" || s === "repeat" ? cf : s === "content" ? content : taste[l];
    function list(s, l, mood, k) {
      const a = core.length ? best(scoreOf(s, l), inMood(s === "repeat" ? again : fits, mood), k) : [];
      if (s !== "content") return a;
      const extra = best(sim, inMood(unheard, mood), Math.max(3, Math.floor(k / 3))), out = [];
      let x = 0, y = 0;
      while (out.length < k && (x < a.length || y < extra.length)) out.push(y < extra.length && (STYLE_PLACES.includes(out.length % 10 + 1) || x === a.length) ? extra[y++] : a[x++]);
      return out;
    }
    const nearOf = new Map();
    function near(i) {
      if (!nearOf.has(i)) {
        const e = described.map((q, h) => { let s = 0; for (let k = 0; k < C.sound; k++) { const x = (m.s[i * C.sound + k] - m.s[q.j * C.sound + k]) * m.sScale[k]; s += x * x; } return [Math.sqrt(s), h]; }).sort((x, y) => x[0] - y[0] || x[1] - y[1]).slice(0, NEAR);
        nearOf.set(i, { far: e.reduce((s, x) => s + x[0], 0) / e.length, like: e.map(x => described[x[1]].j) });
      }
      return nearOf.get(i);
    }
    function bySound(s, l, mood, w, k) {
      if (!core.length || !described.length) return [];
      const pool = best(scoreOf(s, l), inMood(fits, mood).map((x, i) => x && m.has[i]), POOL), scale = x => { const lo = Math.min(...x), span = Math.max(...x) - lo; return x.map(v => span > 0 ? (v - lo) / span : 0); };
      if (!pool.length) return [];
      const a = scale(pool.map(i => scoreOf(s, l)[i])), b2 = scale(pool.map(i => near(i).far)), v = a.map((x, r) => (1 - w) * x - w * b2[r]);
      return pool.map((_, r) => r).sort((p, q) => v[q] - v[p] || p - q).slice(0, k).map(r => [pool[r], r + 1]);
    }
    let order = null; const plays = new Map(songs.map(s => [s.j, s.plays])), name = j => `${m.title[j]} (${m.artist[j]})`, roots = new Map();
    function because(i) {
      if (!roots.has(i)) {
        const v = new Float64Array(d); for (let k = 0; k < d; k++) v[k] = m.f[i * d + k] * m.fScale[i];
        const x = solve(v), add = V.map((h, q) => { let s = 0; for (let k = 0; k < d; k++) s += x[k] * h[k]; return s * c[q]; });
        roots.set(i, core.map((_, q) => q).sort((p, q) => add[q] - add[p] || p - q).slice(0, 3).map(q => core[q].j));
      }
      return roots.get(i);
    }
    function describe(j, source) {
      const f = facts(j), t = { engine: "tr", popularity: f.pop === null ? null : round(f.pop, 3), title: f.title, artist: f.artist, genres: [], spotify_id: spotify(j), energy: f.at && round(f.at[1], 2), valence: f.at && round(f.at[0], 2), danceability: f.dance, tempo: f.tempo, mood: f.mood ? MOODS[f.mood] : null, source };
      if (source === "repeat") { t.plays = known ? plays.get(j) : null; return t; }
      if (j >= n) t.style = true;
      else { if (!order) { order = new Map(); best(cf, fits, n).forEach((x, r) => order.set(x, r + 1)); } t.cf_rank = order.get(j); }
      const from = j >= n ? near(j).like : because(j);
      t.because = from.map(name); t.because_at = from.map(q => facts(q).at); t.because_id = from.map(spotify);
      return t;
    }
    const like = j => near(j).like.map(q => ({ title: m.title[q], artist: m.artist[q], spotify_id: spotify(q), tempo: facts(q).tempo, at: facts(q).at }));
    return { list, bySound, describe, like, meanPop };
  }
  function facts(j) {
    const m = model(), unit = x => x === 65535 ? null : x / 1000, at = m.valence[j] === 65535 || m.energy[j] === 65535 ? null : [unit(m.valence[j]), unit(m.energy[j])];
    return { title: m.title[j], artist: m.artist[j], pop: j < C.n ? m.pop[j] : null, at, dance: m.dance[j] === 255 ? null : m.dance[j] / 100, tempo: m.tempo[j] === 255 ? null : m.tempo[j] || null, mood: m.mood[j], genres: [] };
  }

  // Two rankings as one, by rank only: about "share" of every beginning is Turkish, and a song in both comes once.
  function weave(a, b, share, k, id = x => x) {
    const out = [], had = new Set(); let x = 0, y = 0, placed = 0;
    while (out.length < k && (x < a.length || y < b.length)) {
      const turn = y < b.length && (x === a.length || share === 1 || Math.floor((out.length + 1) * share + .5 * (share < 1)) > placed), item = turn ? b[y++] : a[x++], key = home(id(item));
      if (had.has(key)) continue;
      had.add(key); placed += turn; out.push(item);
    }
    return out;
  }

  function build(base, added, share) {
    const extra = new Map(added.map(s => [home(s.item), s.plays])), plays = new Map();
    base.items.forEach((i, h) => plays.set(home(i), (plays.get(home(i)) || 0) + (base.known ? base.plays[h] : 1)));
    const old = plays.size, items = [...plays.keys(), ...[...extra.keys()].filter(i => !plays.has(i))], count = items.map(i => (plays.get(i) || 0) + (extra.get(i) || 0));
    // The Turkish share counts songs, not plays. Added songs weigh as much here as the page's weight buttons say.
    const part = list => list.length ? list.filter(isTurkish).length / list.length : 0, mine = [...extra.keys()], rest = items.filter(i => !extra.has(i));
    const turkish = typeof share === "number" && old && mine.length ? share * part(mine) + (1 - (rest.length ? share : 1)) * part(rest) : part(items);
    if (items.every(i => i < N) && Math.floor(LISTS * K * turkish + .5) < 1) return main.build(base, added, share); // no Turkish place in three lists
    if (!turkish && !items.some(i => i < N)) return main.build({ ...base, items: [], plays: [] }, [], "plays");

    const has = base.items.map((i, h) => [home(i), h]).filter(x => x[0] < N), first = { ...base, items: has.map(x => x[0]), plays: base.known ? has.map(x => base.plays[x[1]]) : base.plays }, mainAdded = [...extra].filter(x => x[0] < N).map(([item, p]) => ({ item, plays: p }));
    const one = first.items.length || mainAdded.length ? rank(first, mainAdded, share) : null, rows = new Map();
    items.forEach((i, h) => { const j = rowOf(i); if (j !== undefined) { const q = model().same[j], s = rows.get(q) || { j: q, plays: 0, mine: false }; s.plays += count[h]; s.mine = s.mine || extra.has(i); rows.set(q, s); } });
    const songs = [...rows.values()].sort((x, y) => x.j - y.j), usable = turkish && songs.some(s => s.j < C.n || model().has[s.j]), two = usable ? turkishRank(songs, share, base.known) : null, number = j => N + model().number[j], known = new Set(items);
    const fresh = list => list.filter(i => !known.has(i)), pairs = list => list.filter(x => !known.has(x[0]));
    const R = {
      items, count, old, added: extra.size, meanPop: null,
      facts: i => i < N ? one.facts(i) : facts(rowOf(i)),
      describe: (i, s) => i < N ? { ...one.describe(i, s), engine: "m4a" } : two.describe(rowOf(i), s),
      like: i => i < N ? one.like(i) : two.like(rowOf(i)),
      first: i => (i < N ? main.info(i).artist : model().artist[rowOf(i)]).split(",")[0].trim().toLowerCase(),
      list(s, l, mood, k) { const a = one ? one.list(s, l, mood, 2 * k) : []; return weave(s === "repeat" ? a : fresh(a), two ? two.list(s, l, mood, k).map(number) : [], turkish, k); },
      bySound(s, l, mood, w, k) { const a = one ? pairs(one.bySound(s, l, mood, w, 2 * k)) : []; return weave(a, two ? two.bySound(s, l, mood, w, k).map(([j, r]) => [number(j), r]) : [], turkish, k, x => x[0]); }
    };
    // Popularity is measured inside the catalogue that knows the song.
    const rated = items.map((i, h) => [i < N ? main.parts.percentile(i) : rowOf(i) < C.n ? model().pct[rowOf(i)] : null, count[h]]).filter(x => x[0] !== null), all = rated.reduce((s, x) => s + x[1], 0);
    R.meanPop = all ? rated.reduce((s, x) => s + x[0] * x[1], 0) / all : 0;
    const u = page(R, base, share), step = r => r && r.meanPop !== null ? { mean_popularity: round(r.meanPop, 2), penalty_per_lambda: round(1 - r.meanPop, 4) } : null;
    u.engines = { share: turkish, n_known: items.length, n_turkish: items.filter(isTurkish).length, m4a: step(one), tr: step(two) };
    u.profile.penalty_per_lambda = Math.max(...[u.engines.m4a, u.engines.tr].filter(Boolean).map(e => e.penalty_per_lambda), 0);
    return u;
  }

  let words = null;
  function search(text, limit) {
    const w = plain(text).split(" ").filter(Boolean), hits = scored(text), m = model();
    if (!w.length) return [];
    const whole = w.join(" ");
    if (!words) { words = []; for (let x = 0; x < C.own; x++) { const j = m.row[x]; words.push(m.turkish[j] && m.same[j] === j ? " " + plain(m.title[j] + " " + m.artist[j]) : ""); } }
    words.forEach((s, x) => {
      if (!s || !w.every(q => s.includes(" " + q))) return;
      const j = m.row[x], full = plain(m.title[j]) === whole || plain(m.artist[j]) === whole;
      hits.push([N + x, (j < C.n ? m.pop[j] : m.spotifyPop[j] === 255 ? 0 : m.spotifyPop[j] / 1000) + (full ? 2 : s.startsWith(" " + whole) ? 1 : 0)]);
    });
    return hits.sort((x, y) => y[1] - x[1] || x[0] - y[0]).slice(0, limit).map(h => h[0]);
  }
  const info = i => { if (i < N) return main.info(i); const j = rowOf(i); return { item: i, title: model().title[j], artist: M.artist[j], spotify_id: spotify(j) }; };
  const itemOf = id => { const i = id ? main.itemOf(id) : -1; if (i >= 0) return i; const j = id ? model().bySpotify.get(id) : undefined; return j === undefined ? -1 : home(N + model().number[M.same[j]]); };
  window.DemoModel = { ...main, build, search, info, itemOf, unsure: i => i < N && main.unsure(i), tracks: N + C.own, turkish: { is: isTurkish, songs: C.rows, listeners: 3532 } };
})();
