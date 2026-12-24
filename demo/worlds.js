// Nested sound worlds: the 3D view of the recommendations page.
// Universe -> track -> one feature or the reason -> a source track -> its own world.
// It only reads what the page hands over; the lists, the ranks and the explanations are computed in recommend.html.
//
// Data to form (artistic mappings of track-level values, not a picture of the sound):
//   valence and energy  place on the ground, as on the 2D map       height of the ground  density of the known tracks
//   energy              how rough the body is and how fast it moves  valence               colour, from cold to warm
//   danceability        depth and number of the regular lobes        tempo                 one pulse of light per beat
//   popularity          share of a fixed cloud of dots that is lit   genres                labelled satellites
//   title and artist    only turn the pattern (a seed); no meaning
(function () {
  "use strict";
  const { el, svg, symbol, shape: glyph, hover, features } = Demo, { shape, camera } = WorldsGL;
  const GROUND = [.07, .073, .082], PALE = [.945, .937, .914], GREY = [.6, .61, .64];
  const METHOD = { cf: [1, .831, .376], taste: [1, .616, .467], content: [.486, .91, .71], repeat: [.961, .663, .925] };
  const WX = 3.6, WZ = 2.4, HIGH = .62, S = .15, L = S * .42, LIFT = .27, TAU = Math.PI * 2;
  const mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k), add = (a, b, k = 1) => a.map((x, i) => x + b[i] * k), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const smooth = x => x * x * x * (x * (x * 6 - 15) + 10), two = x => x.toFixed(2);
  const COLD = [.42, .6, .9], MID = [.86, .83, .79], WARM = [1, .66, .3];
  const warmth = v => v < .5 ? mix(COLD, MID, v * 2) : mix(MID, WARM, v * 2 - 1);
  const seedOf = s => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 9973; return h / 9973 * 40; };
  const lobes = d => 3 + Math.round(d * 6);
  const LAYERS = {
    why: ["Why this track", "Portals to the tracks behind it"], energy: ["Energy", "Roughness and speed of the body"], valence: ["Valence", "Colour, from cold to warm"],
    rhythm: ["Rhythm", "Lobes: danceability. Pulse: tempo"], popularity: ["Popularity", "Share of the dots that is lit"], genre: ["Genres", "Satellites"]
  };
  const ART = "The form is an artistic reading of these values. It is not a picture of the sound.";

  function build(gl) {
    const rings = (n, m, mode) => { const s = shape(); for (let i = 0; i < n; i++) { const v = mode ? -1 + 2 * (i + .5) / n : i, p = []; for (let j = 0; j <= m; j++) p.push([j / m * TAU, v, 0, 0]); s.path(p, PALE, .95); } return gl.mesh("line", s.data); };
    const skin = (n, m) => { const d = [], x = []; for (let i = 0; i <= n; i++) for (let j = 0; j <= m; j++) d.push(j / m * TAU, -Math.cos(i / n * Math.PI) * .999, 0, 0, 1, 1, 1, 1); for (let i = 0; i < n; i++) for (let j = 0; j < m; j++) { const a = i * (m + 1) + j, b = a + m + 1; x.push(a, b, a + 1, a + 1, b, b + 1); } return gl.mesh("fill", d, x); };
    const cloud = shape(), N = 1400, order = [...Array(N).keys()]; let r = 17;
    for (let i = N - 1; i > 0; i--) { r = (r * 16807) % 2147483647; const j = r % (i + 1); [order[i], order[j]] = [order[j], order[i]]; }
    for (const i of order) { const y = 1 - 2 * (i + .5) / N, a = i * 2.39996, q = Math.sqrt(1 - y * y); cloud.dot([q * Math.cos(a), y, q * Math.sin(a)], 1, PALE); }
    const outline = { cf: 48, taste: 4, content: 4, repeat: 6 }, glyphs = {};
    for (const k in outline) { const n = outline[k], p = []; for (let i = 0; i <= n; i++) { const a = (i / n + (k === "content" ? .125 : 0)) * TAU; p.push([Math.cos(a), 0, Math.sin(a)]); } glyphs[k] = gl.mesh("line", shape().path(p, METHOD[k]).data); }
    const field = shape(); for (let i = 0; i <= 34; i++) { const p = []; for (let j = 0; j <= 110; j++) p.push([(j / 55 - 1) * 1.7, 0, (i / 17 - 1) * 1.1, 0]); field.path(p, PALE, .75); }
    return { high: rings(64, 150, 1), low: rings(20, 64, 1), skin: skin(44, 90), skinLow: skin(20, 48), beats: rings(12, 160, 0), cloud: gl.mesh("dot", cloud.data), cloudSize: N, glyphs, field: gl.mesh("line", field.data),
      stem: gl.mesh("line", shape().path([[0, 0, 0], [0, 1, 0]], PALE).data) };
  }

  // The ground: Gaussian density (bandwidth 0.07) of the known tracks, the same as on the 2D map, drawn as height.
  function ground(gl, known) {
    const n = 66, spill = .18, m = Math.round(n * (1 + 2 * spill)), at = i => i / n - spill, k = 1 / (2 * .07 * .07);
    const raw = (v, e) => { let d = 0; for (const [a, b] of known) d += Math.exp(-((a - v) ** 2 + (b - e) ** 2) * k); return d; };
    const z = []; let peak = 1e-9; for (let j = 0; j <= m; j++) for (let i = 0; i <= m; i++) { const d = raw(at(i), at(j)); z.push(d); if (d > peak) peak = d; }
    const X = v => (v - .5) * WX, Z = e => (.5 - e) * WZ, h = (v, e) => raw(v, e) / peak * HIGH, d = [], x = [], s = shape(), dots = shape();
    for (let j = 0; j <= m; j++) for (let i = 0; i <= m; i++) d.push(X(at(i)), z[j * (m + 1) + i] / peak * HIGH - .006, Z(at(j)), 0, 1, 1, 1, 1);
    for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) { const a = j * (m + 1) + i, b = a + m + 1; x.push(a, a + 1, b, a + 1, b + 1, b); }
    for (let l = 1; l <= 26; l++) {
      const share = l === 1 ? .015 : (l - 1) / 26, level = share * peak, tone = mix([.36, .38, .44], PALE, share);
      for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [at(a), at(b), z[b * (m + 1) + a]]), cut = [];
        for (let q = 0; q < 4; q++) { const a = c[q], b = c[(q + 1) % 4]; if ((a[2] >= level) !== (b[2] >= level)) { const f = (level - a[2]) / (b[2] - a[2]); cut.push([X(a[0] + f * (b[0] - a[0])), share * HIGH, Z(a[1] + f * (b[1] - a[1]))]); } }
        for (let q = 0; q + 1 < cut.length; q += 2) s.path([cut[q], cut[q + 1]], tone, .4 + .5 * share);
      }
    }
    const f = [.34, .35, .39]; s.path([[X(0), 0, Z(0)], [X(1), 0, Z(0)], [X(1), 0, Z(1)], [X(0), 0, Z(1)], [X(0), 0, Z(0)]], f, .9).path([[X(.5), 0, Z(0)], [X(.5), 0, Z(1)]], f, .6).path([[X(0), 0, Z(.5)], [X(1), 0, Z(.5)]], f, .6);
    for (const [v, e] of known) dots.dot([X(v), h(v, e) + .008, Z(e)], 1, PALE, .8);
    const all = [gl.mesh("fill", d, x), gl.mesh("line", s.data), gl.mesh("dot", dots.data)];
    return { h, fill: all[0], lines: all[1], dots: all[2], free() { all.forEach(q => q.free()); } };
  }

  function create(opt) {
    const { canvas, labels, panel, crumbs } = opt, calm = matchMedia("(prefers-reduced-motion: reduce)");
    let gl; try { gl = WorldsGL.create(canvas); } catch (e) { console.warn("3D view:", e.message); gl = null; }
    if (!gl) return null;
    const G = build(gl), nodes = new Map();
    let D = null, land = null, landOf = null, stack = [], view = null, old = null, items = [], running = false, dirty = true, clock = 3, last = 0, ratio = Math.min(devicePixelRatio || 1, 1.5), slow = 0, W = 1, H = 1, cam, eye = [0, 0, 1], VP = null, tween = null, lost = false;
    const wide = () => innerWidth > 1080, stats = { frames: 0, ms: 0 };

    // ---- Nodes: a recommended track, or a known track that the model names as a source.
    const name = t => `${t.title} (${t.artist})`;
    const full = id => { if (!D.index) { D.index = new Map(); (function walk(o) { if (!o || typeof o !== "object") return; if (o.title && "popularity" in o && !D.index.has(name(o))) D.index.set(name(o), o); for (const k in o) walk(o[k]); })(D.data); } return D.index.get(id); };
    function source(t, i) {
      const like = t.sound_like && t.sound_like[i], id = t.because[i], cut = id.lastIndexOf(" ("), at = t.because_at[i], found = full(id);
      const T = like || { title: id.slice(0, cut), artist: id.slice(cut + 2, -1) };
      return { id, known: true, t: found ? { ...found } : { title: T.title, artist: T.artist, valence: at ? at[0] : null, energy: at ? at[1] : null, tempo: like ? like.tempo : undefined, genres: null, spotify_id: (t.because_id || [])[i] }, spot: at };
    }
    const rec = (t, i) => ({ id: name(t), known: false, t, source: t.source, rank: i + 1, spot: null });
    const has = x => x !== null && x !== undefined;
    function where(n) { // the place of a node on the ground
      const live = nodes.get(n.id); if (live && !n.known) return live.goal;
      const v = n.spot ? n.spot[0] : has(n.t.valence) ? n.t.valence : .5, e = n.spot ? n.spot[1] : has(n.t.energy) ? n.t.energy : .5;
      return [(v - .5) * WX, land.h(v, e) + LIFT, (.5 - e) * WZ];
    }
    const form = (t, extra) => ({ u_mode: 1, u_energy: has(t.energy) ? t.energy : 0, u_dance: t.danceability || 0, u_lobes: lobes(t.danceability || 0), u_beat: t.tempo ? t.tempo / 60 : 0, u_seed: seedOf(name(t)), u_tint: [...(has(t.valence) ? warmth(t.valence) : GREY), 1], ...extra });

    function organism(t, at, size, alpha, small) {
      const f = form(t, { u_at: at, u_size: [size, size, size] });
      if (small) { gl.draw(G.skinLow, { ...f, u_alpha: alpha, u_rim: .8 }); gl.draw(G.low, { ...f, u_alpha: alpha, u_width: .75 }); return; }
      gl.draw(G.skinLow, { ...f, u_size: [size * .42, size * .42, size * .42], u_alpha: alpha, u_rim: 1.5 });
      gl.draw(G.skin, { ...f, u_alpha: alpha * .62, u_rim: .85, glass: 1 });
      gl.draw(G.high, { ...f, u_alpha: alpha * .95, u_width: .72 });
    }

    // ---- Labels: real buttons and text that follow points in space.
    function tag(at, node, o = {}) { node.classList.add("tag"); labels.append(node); const it = { at, node, ...o }; items.push(it); return it; }
    function clearTags() { items = []; labels.replaceChildren(); }
    const press = (text, fn, cls) => Demo.button(text, fn, cls);

    // ---- Views
    const spread = angles => { for (let r = 0; r < 60; r++) for (let a = 0; a < angles.length; a++) for (let b = a + 1; b < angles.length; b++) { let d = Math.atan2(Math.sin(angles[b] - angles[a]), Math.cos(angles[b] - angles[a])); if (Math.abs(d) < 1.15) { const p = (1.15 - Math.abs(d)) / 2 * (d < 0 ? -1 : 1); angles[a] -= p; angles[b] += p; } } return angles; };
    function links(n) { // only relations that are in the data
      if (n.known) return D.tracks.map((t, i) => ({ t, i })).filter(({ t }) => t.because && t.because.includes(n.id)).map(({ t, i }) => rec(t, i));
      return n.t.because ? n.t.because.map((_, i) => source(n.t, i)) : [];
    }
    function around(n, list) { // directions on the ground from this track to the others; distances are not to scale
      const o = where(n), a = list.map(m => { const p = where(m); return Math.atan2(p[2] - o[2], p[0] - o[0]); });
      return spread(a).map(x => [Math.cos(x), 0, Math.sin(x)]);
    }
    function portals(n, list, reach, size, s) {
      const dir = around(n, list), lines = shape();
      const at = dir.map((d, i) => [d[0] * reach, (i % 2 ? -.28 : .24) * reach * .5, d[2] * reach]);
      at.forEach((p, i) => { const q = []; for (let k = 0; k <= 40; k++) { const f = k / 40, a = n.known ? 1 - f : f; q.push([p[0] * (1 - f) , p[1] * (1 - f) + Math.sin(f * Math.PI) * .22, p[2] * (1 - f), a]); } lines.path(q, n.known ? METHOD[list[i].source] : n.source ? METHOD[n.source] : PALE, .95); });
      const mesh = list.length ? gl.mesh("line", lines.data) : null, base = where(n);
      return { at, bodies: () => at.map(p => ({ at: add(base, p, s), r: s * size * 1.1 })), free() { if (mesh) mesh.free(); }, draw(a) { gl.draw(mesh, { u_mode: 4, u_at: base, u_size: [s, s, s], u_alpha: a, u_width: 1.3 }); list.forEach((m, i) => organism(m.t, add(base, at[i], s), s * size, a, true)); },
        tags() { list.forEach((m, i) => { const b = press("", () => travel(m), "portal"); b.append(el("b", m.t.title), el("span", m.known ? `${m.t.artist}, ${D.data.profile.known_plays ? "in their history" : "a known track"}` : `${m.t.artist}, number ${m.rank}`)); b.setAttribute("aria-label", `Travel to ${m.t.title} by ${m.t.artist}`); tag(add(base, add(at[i], [0, -size * 1.3, 0]), s), b, { dy: 16 }); }); },
        // The side from which the connected tracks cover each other least and stay clear of the text on the right.
        // SIDE is the room right of the centre in a 16:9 window, as a share of the distance; fit() handles other shapes.
        face(near, dist) {
          const SIDE = .262, r = size * 1.2; let best = null;
          for (let i = -32; i <= 32; i++) {
            const y = near + i * TAU / 65, c = Math.cos(y), k = Math.sin(y), x = [0, ...at.map(p => p[0] * c - p[2] * k)], z = at.map(p => p[0] * k + p[2] * c);
            let gap = 1.7; for (let a = 0; a < x.length; a++) for (let b = a + 1; b < x.length; b++) gap = Math.min(gap, Math.abs(x[a] - x[b]));
            const need = Math.max(dist, ...z.map((q, j) => q + (x[j + 1] + r) / SIDE)), score = gap - Math.abs(i) * .012 - (need / dist - 1) * 6;
            if (!best || score > best.score) best = { score, yaw: y, dist: need };
          }
          return { yaw: best.yaw, dist: best.dist };
        } };
    }
    const scaled = (g, s) => ({ yaw: g.yaw, dist: g.dist * s });
    const present = n => Object.keys(LAYERS).filter(k => k === "why" || (k === "rhythm" ? has(n.t.danceability) || has(n.t.tempo) : k === "genre" ? n.t.genres && n.t.genres.length : has(n.t[k])));

    function trackView(n) {
      const base = where(n), list = links(n).slice(0, 5), P = portals(n, list, 2.75, .4, S), sat = shape(), genres = (n.t.genres || []).slice(0, 5), gat = [];
      genres.forEach((g, i) => { const a = 2.3 + i / Math.max(genres.length, 1) * TAU, p = [Math.cos(a) * 1.72, 1.15 - i * .12, Math.sin(a) * 1.72]; gat.push(p); sat.path([[p[0] * .5, p[1] * .75, p[2] * .5], p], GREY, .5); });
      const wires = genres.length ? gl.mesh("line", sat.data) : null, beads = shape(); gat.forEach(p => beads.dot(p, 1, PALE)); const bm = genres.length ? gl.mesh("dot", beads.data) : null;
      return {
        type: "track", node: n, bodies: P.bodies, goal: { target: add(base, [0, -.05 * S, 0]), pitch: .24, ...scaled(P.face(.3, 8.6), S) },
        draw(a) {
          organism(n.t, base, S, a);
          if (has(n.t.popularity)) gl.draw(G.cloud, { u_at: base, u_size: [S * 1.5, S * 1.5, S * 1.5], u_alpha: a * .5, u_width: 1.7 }, n.t.popularity * .6);
          if (n.source) gl.draw(G.glyphs[n.source], { u_at: add(base, [0, -1.22 * S, 0]), u_size: [S * 1.25, S, S * 1.25], u_alpha: a, u_width: 1.6 });
          gl.draw(wires, { u_at: base, u_size: [S, S, S], u_alpha: a }); gl.draw(bm, { u_at: base, u_size: [S, S, S], u_alpha: a, u_width: 7 }); P.draw(a);
        },
        tags() { P.tags(); genres.forEach((g, i) => tag(add(base, gat[i], S), press(g, () => enter("genre"), "bead"), { dx: 8, left: true })); },
        free() { P.free(); if (wires) wires.free(); if (bm) bm.free(); }
      };
    }

    // Every feature has its own kind of place. A scale from 0 to 1 is always drawn with the listener's usual range.
    function layerView(n, k) {
      let bodies = null;
      const base = where(n), t = n.t, own = [], extra = shape(), tags = [], usual = D.data.profile.usual, sz = [L, L, L], V = p => add(base, p, L), here = { u_at: base, u_size: sz };
      let goal, body;
      const text = (p, s, cls) => tags.push(() => tag(V(p), el("span", s, "mark-text " + (cls || "")), { left: true, dx: 8 }));
      if (k === "energy") {
        const y = v => (v - .5) * 2.3, r = usual.energy, x = 1.72, z = 1.12;
        extra.path([[-x, y(0), -z], [-x, y(1), -z]], GREY, .9); for (const v of [0, .5, 1]) { extra.path([[-x, y(v), -z], [-x + .09, y(v), -z]], GREY, .9); text([-x + .1, y(v), -z], String(v)); }
        if (r) for (const v of [r[0], r[2]]) extra.path([[-x, y(v), -z], [x, y(v), -z], [x, y(v), z], [-x, y(v), z], [-x, y(v), -z]], METHOD.repeat, .85);
        if (r) text([x, y((r[0] + r[2]) / 2), -z], `Their usual range, ${two(r[0])} to ${two(r[2])}`, "usual");
        text([x, y(t.energy), z], `This track, ${two(t.energy)}`, "this");
        goal = { yaw: .42, pitch: .2, dist: L * 7.4 }; body = a => gl.draw(G.field, { ...here, u_mode: 2, u_energy: t.energy, u_level: y(t.energy), u_seed: seedOf(name(t)), u_tint: [...PALE, 0], u_alpha: a, u_width: .9 });
      } else if (k === "valence") {
        const r = usual.valence, X = v => (v - .5) * 4.4, hoop = (v, R, c, a) => { const p = []; for (let i = 0; i <= 72; i++) p.push([X(v), Math.sin(i / 72 * TAU) * R, Math.cos(i / 72 * TAU) * R]); extra.path(p, c, a); };
        for (let i = 0; i <= 60; i++) { const v = i / 60, inside = r && v >= r[0] && v <= r[2]; hoop(v, inside ? .92 : .74, warmth(v), inside ? .85 : .3); }
        const hot = shape(), p = []; for (let i = 0; i <= 90; i++) p.push([X(t.valence), Math.sin(i / 90 * TAU) * 1.2, Math.cos(i / 90 * TAU) * 1.2]); hot.path(p, warmth(t.valence)); const ring = gl.mesh("line", hot.data); own.push(ring);
        text([X(0), -.85, 0], "0, sad"); text([X(1), -.85, 0], "1, happy"); text([X(t.valence), 1.24, 0], `This track, ${two(t.valence)}`, "this"); if (r) text([X((r[0] + r[2]) / 2), -1.02, 0], `Their usual range, ${two(r[0])} to ${two(r[2])}`, "usual");
        goal = { yaw: .62, pitch: .16, dist: L * 8.8 }; body = a => gl.draw(ring, { ...here, u_alpha: a, u_width: 4 });
      } else if (k === "rhythm") {
        goal = { yaw: .3, pitch: .8, dist: L * 6.6 }; const f = form(t, here);
        body = a => gl.draw(G.beats, { ...f, u_mode: 3, u_alpha: a, u_width: 1.5 });
      } else if (k === "popularity") {
        goal = { yaw: .3, pitch: .2, dist: L * 6.4 }; const size = [L * 1.35, L * 1.35, L * 1.35];
        body = a => { gl.draw(G.cloud, { ...here, u_size: size, u_alpha: a * .2, u_width: 3 }); gl.draw(G.cloud, { ...here, u_size: size, u_alpha: a, u_width: 5, u_tint: [...METHOD.taste, 1] }, t.popularity); };
      } else if (k === "genre") {
        const liked = new Map(D.data.profile.top_genres.map(g => [g.name, g.count])), used = new Set([n.id]), dots = shape(), rel = [];
        t.genres.forEach((g, i) => {
          const a = i / t.genres.length * TAU + .5, p = [Math.cos(a) * 1.15, .15, Math.sin(a) * 1.15], c = liked.has(g) ? METHOD.content : GREY; extra.path([[0, 0, 0], p], c, .9); dots.dot(p, liked.has(g) ? 1.5 : 1, c);
          tags.push(() => { const s = el("span", g, "genre-text"); s.append(el("i", liked.has(g) ? `${liked.get(g)} of their tracks` : "not in their top 10")); tag(V(p), s, { left: true, dx: 10 }); });
          const same = D.tracks.map((x, j) => ({ x, j })).filter(({ x }) => !used.has(name(x)) && (x.genres || []).includes(g)).slice(0, 2);
          same.forEach(({ x, j }, q) => { used.add(name(x)); const b = a + (q - (same.length - 1) / 2) * .5, w = [Math.cos(b) * 2.15, .55 - q * .8, Math.sin(b) * 2.15]; extra.path([p, w], GREY, .55); rel.push({ m: rec(x, j), w }); });
        });
        const dm = gl.mesh("dot", dots.data); own.push(dm);
        for (const { m, w } of rel) tags.push(() => { const b = press("", () => travel(m), "portal"); b.append(el("b", m.t.title), el("span", `${m.t.artist}, number ${m.rank}`)); b.setAttribute("aria-label", `Travel to ${m.t.title} by ${m.t.artist}`); tag(V(add(w, [0, -.36, 0])), b, { dy: 16 }); });
        goal = { yaw: .25, pitch: .42, dist: L * 9.2 }; bodies = () => rel.map(({ w }) => ({ at: V(w), r: L * .26 })); body = a => { organism(t, base, L * .5, a, true); gl.draw(dm, { ...here, u_alpha: a, u_width: 12 }); for (const { m, w } of rel) organism(m.t, V(w), L * .24, a, true); };
      } else {
        const list = links(n).slice(0, 5), P = portals(n, list, 1.9, .5, L), plays = shape(); own.push(P);
        if (n.source === "repeat" && t.plays) { for (let i = 0; i < Math.min(t.plays, 1500); i++) { const a = i * 2.39996, r = 1.15 + .045 * Math.sqrt(i); plays.dot([Math.cos(a) * r, 0, Math.sin(a) * r], 1, METHOD.repeat); } const pm = gl.mesh("dot", plays.data); own.push(pm); P.plays = pm; }
        bodies = P.bodies; tags.push(() => P.tags()); goal = { pitch: .3, ...scaled(P.face(.2, 8.2), L) };
        body = a => { organism(t, base, L * .8, a); if (n.source) gl.draw(G.glyphs[n.source], { u_at: add(base, [0, -L, 0]), u_size: [L * 1.05, L, L * 1.05], u_alpha: a, u_width: 1.8 }); gl.draw(P.plays, { ...here, u_alpha: a, u_width: 6 }); P.draw(a); };
      }
      const mesh = extra.data.length ? gl.mesh("line", extra.data) : null; if (mesh) own.push(mesh);
      goal.target = base;
      return { type: "layer", node: n, layer: k, goal, bodies, draw(a) { gl.draw(mesh, { ...here, u_alpha: a, u_width: 1.1 }); body(a); }, tags() { tags.forEach(f => f()); }, free() { own.forEach(o => o.free()); } };
    }

    // ---- The panel beside the scene: the same values as text, and buttons for every place.
    const VALUE = { why: () => "", energy: t => two(t.energy), valence: t => two(t.valence), rhythm: t => [has(t.tempo) ? `${t.tempo} BPM` : "", has(t.danceability) ? two(t.danceability) : ""].filter(Boolean).join(", "), popularity: t => two(t.popularity), genre: t => t.genres.length };
    function against(key, v, f = two) { const r = D.data.profile.usual[key]; return r ? `The middle half of this listener's known tracks lies between ${f(r[0])} and ${f(r[2])}. This track is ${v < r[0] ? "below that range" : v > r[2] ? "above that range" : "inside that range"}.` : ""; }
    function words(n, k) {
      const t = n.t, whole = x => String(Math.round(x));
      if (k === "energy") return ["From calm (0) to energetic (1).", against("energy", t.energy), "The height of the field is the value. A higher value also makes the field rougher and faster. The pink frames hold the usual range."];
      if (k === "valence") return ["From sad (0) to happy (1).", against("valence", t.valence), "Walk along the scale from cold to warm. The large ring is this track. The wider, brighter rings are the usual range."];
      if (k === "rhythm") return [has(t.tempo) ? `${t.tempo} beats per minute, one beat every ${(60 / t.tempo).toFixed(2)} seconds. ${against("tempo", t.tempo, whole)}` : "The tempo is not in the demo data.", has(t.danceability) ? `Danceability is ${two(t.danceability)}. ${against("danceability", t.danceability)}` : "Danceability is not in the demo data.", "One ring leaves the centre on every beat. Deeper and more numerous lobes mean higher danceability. Only the tempo and one danceability value are known, not the real beats of the recording."];
      if (k === "popularity") return [D.data.profile.popularity_note || "How many listeners the track has, on a scale from 0 to 1.", against("popularity", t.popularity), `The lit share of the ${G.cloudSize} dots is the value. The taste step takes points off popular tracks.`];
      if (k === "genre") return ["The genre tags of the track. Green tags are in this listener's top 10.", "Outside them are other tracks of the current ten that carry the same tag. A shared tag is the only link shown here; it is not a similarity score."];
      if (n.known) { const l = links(n); return [D.data.profile.known_plays ? "This track is in the listener's history." : "This is one of the known tracks.", l.length ? `It is one of the tracks named for ${l.map(m => m.t.title).join(", ")} in the current list.` : "No track of the current ten names it among its sources."]; }
      const [badge, ...text] = opt.explain(t), out = [text.filter(Boolean).join(" ")];
      if (t.because && t.roots && !t.sound_like) { // an experimental profile: a track can have one, two, three or no links
        if (!out[0].includes(t.roots)) out.push(t.roots);
        if (t.because.length) out.push(t.because.length > 1 ? "The connected tracks are the known tracks behind its co-listening links. The strength of a link is not shown." : "The connected track is the known track behind its co-listening link. The strength of the link is not shown.");
      } else if (t.because) out.push(t.sound_like ? "The connected tracks are the three known tracks that are closest in sound." : "The connected tracks are the three known tracks that add most to its collaborative score. The size of each share is not shown, because the demo data does not hold it.");
      else out.push(D.data.profile.known_plays ? "Each pink dot around it is one play." : "There are no source tracks for a repeat.");
      return [...out, badge + "."];
    }
    function paint() {
      crumbs.replaceChildren(); panel.hidden = !stack.length;
      if (!stack.length) return;
      const step = (text, fn, now) => { const li = el("li"), b = press(text, fn); if (now) b.setAttribute("aria-current", "location"); li.append(b); crumbs.append(li); };
      step("All tracks", home); stack.forEach((s, i) => step(s.layer ? LAYERS[s.layer][0] : s.node.t.title, () => go(stack.slice(0, i + 1)), i === stack.length - 1));
      const now = stack[stack.length - 1], n = now.node, t = n.t, h = el("h2", now.layer ? LAYERS[now.layer][0] : t.title); h.tabIndex = -1;
      const head = el("div", null, "world-head " + (n.source || "")), by = el("p", now.layer ? `${t.title}, ${t.artist}` : t.artist, "by"); head.append(h, by);
      if (!now.layer) { const m = el("p", null, "from"); if (n.source) m.append(symbol(n.source), `Number ${n.rank}, ${opt.method[n.source]}`); else m.append(D.data.profile.known_plays ? "In the listener's history" : "One of the known tracks"); head.append(m); }
      const out = [head], say = (x, cls) => { const p = el("p", null, cls); p.append(...(n.known ? [x] : opt.linked(x, t))); return p; };
      if (now.layer) {
        const v = VALUE[now.layer](t); if (v !== "" && now.layer !== "genre") out.push(el("p", v, "figure"));
        const w = words(n, now.layer), box = el("div", null, "words"); w.filter(Boolean).forEach((x, i) => box.append(say(x, i ? "sub" : "voice"))); out.push(box);
      } else {
        out.push(say(words(n, "why")[0], "voice"));
        const lost = ["energy", "valence", "rhythm", "popularity", "genre"].filter(k => !present(n).includes(k)).map(k => LAYERS[k][0].toLowerCase());
        if (lost.length) out.push(el("p", `Not in the demo data for this track: ${lost.join(", ")}.`, "sub"));
      }
      const ul = el("ul", null, now.layer ? "layers short" : "layers");
      for (const k of present(n)) { const li = el("li"), b = press("", () => enter(k)); b.append(el("b", LAYERS[k][0])); if (!now.layer) b.append(el("span", k !== "why" ? LAYERS[k][1] : !n.known ? t.because && t.because.length ? t.because.length > 1 ? LAYERS.why[1] : "Portal to the track behind it" : "How the list chose it" : "Portals to the tracks it stands behind")); b.append(el("i", VALUE[k](t))); if (k === now.layer) b.setAttribute("aria-current", "true"); li.append(b); ul.append(li); }
      out.push(ul); if (!now.layer) out.push(el("p", ART, "sub small")); if (!now.layer && t.spotify_id) out.push(opt.spotify(t));
      panel.replaceChildren(...out);
      if (opt.quiet) opt.quiet = false; else h.focus({ preventScroll: true });
    }

    // ---- Moving between places. The stack never holds a track twice, so it cannot grow without end.
    const overview = () => ({ target: [0, .1, .08], yaw: 0, pitch: .98, dist: 6 });
    function fit(g) { const a = W / H, need = wide() ? 1.62 : 1.02; return { ...g, dist: g.dist * Math.max(1, need / a), shift: wide() ? (stack.length ? -.225 : -.262) : 0, lift: wide() && !stack.length ? .05 : 0 }; }
    function go(next, jump) {
      stack = next; if (old) old.free && old.free();
      const s = stack[stack.length - 1]; old = view; view = s ? (s.layer ? layerView(s.node, s.layer) : trackView(s.node)) : null;
      clearTags(); paint(); opt.onMove(stack.length ? s : null);
      const to = fit(view ? view.goal : overview()), from = { ...cam }, far = Math.hypot(...to.target.map((x, i) => x - from.target[i]));
      from.yaw = Math.atan2(Math.sin(from.yaw), Math.cos(from.yaw));
      tween = { from, to, t: 0, time: jump || calm.matches ? 0 : 900 + Math.min(500, far * 260), rise: view && old && far > .05 ? Math.min(2.4, far * .9) : 0, was: gone, will: stack.length ? 1 : 0 };
      tagged = false; dirty = true;
    }
    let gone = 0, tagged = false; // gone: 0 in the universe, 1 inside a track
    const same = (a, b) => a.id === b.id && a.known === b.known;
    function travel(n) { const at = stack.findIndex(s => !s.layer && same(s.node, n)); go(at >= 0 ? stack.slice(0, at + 1) : [...stack, { node: n }]); }
    function enter(k) { const top = stack[stack.length - 1], n = top.node, base = top.layer ? stack.slice(0, -1) : stack; go([...base, { node: n, layer: k }]); }
    function home() { if (stack.length) go([]); }
    function back() { if (stack.length) go(stack.slice(0, -1)); }
    function finish() { if (tween) tween.t = tween.time; }

    // ---- The universe
    let axes = [];
    function universeTags() {
      for (const [id, label, right, top] of Demo.MOODS) { const b = press(label, () => opt.onMood(id), "region"); b.setAttribute("aria-pressed", D.mood === id); tag([(right ? .5 : -.5) * WX, 0, (top ? -.66 : .5) * WZ], b, { dy: top ? -14 : 20, edge: right ? 1 : -1 }); }
      tag([0, 0, .5 * WZ], el("span", "Valence, sad to happy", "axis"), { dy: 20 }); tag([-.5 * WX, 0, 0], el("span", "Energy, calm to energetic", "axis"), { dx: -14, turn: true });
      D.tracks.forEach((t, i) => {
        const id = name(t), b = press("", () => { if (D.sel === i) opt.onEnter(t, i); else opt.onSelect(i); }, `song ${t.source}`), rank = el("span", null, "rank " + t.source); rank.append(symbol(t.source, ""), el("b", i + 1)); b.append(rank, el("em", t.title));
        b.setAttribute("aria-label", `${i + 1}, ${t.title} by ${t.artist}${D.sel === i ? ", selected. Press to enter the track" : ""}`); if (D.sel === i) b.classList.add("sel");
        if (D.only && D.only !== t.source) b.classList.add("away");
        b.onpointerenter = () => opt.onHover(t, true); b.onpointerleave = () => opt.onHover(t, false);
        tag(() => { const q = nodes.get(id); return q ? [q.pos[0], q.pos[1] + S * .95, q.pos[2]] : null; }, b, { dy: -13, song: id, sel: D.sel === i });
      });
    }
    function update(d) {
      const fresh = !D; D = { ...d, index: D && D.data === d.data ? D.index : null };
      if (landOf !== d.data) { if (land) land.free(); land = ground(gl, d.data.history); landOf = d.data; }
      const keep = new Set();
      d.tracks.forEach((t, i) => {
        const id = name(t), p = d.places[i], v = p ? p[0] : t.valence, e = p ? p[1] : t.energy; if (!has(v)) return;
        const goal = [(v - .5) * WX, land.h(v, e) + LIFT, (.5 - e) * WZ]; keep.add(id); let q = nodes.get(id);
        if (!q) { q = { pos: [...goal], size: fresh || calm.matches ? 1 : 0 }; nodes.set(id, q); }
        Object.assign(q, { t, goal, floor: goal[1] - LIFT, leave: false, i });
      });
      for (const [id, q] of nodes) if (!keep.has(id)) q.leave = true;
      if (!cam) { resize(); cam = fit(overview()); }
      if (!stack.length) { clearTags(); tagged = false; } dirty = true;
    }
    function drawUniverse(a) {
      const mask = D.mood ? [D.mood.endsWith("bright") ? 1 : -1, D.mood.startsWith("energetic") ? 1 : -1] : [0, 0];
      if (a > .5) gl.draw(land.fill, { u_rim: 0 });
      gl.draw(land.lines, { u_alpha: .1 + .9 * a, u_width: .95, u_mask: mask }); gl.draw(land.dots, { u_alpha: a * .75, u_width: 2.6, u_mask: mask });
      for (const [, q] of nodes) {
        const s = q.size * a, c = METHOD[q.t.source], dim = D.only && D.only !== q.t.source ? .28 : 1, on = q.i === D.sel && !q.leave; if (s < .02) continue;
        const tall = q.pos[1] - q.floor - S * .66;
        if (on) gl.draw(G.stem, { u_at: [q.pos[0], q.floor, q.pos[2]], u_size: [1, Math.max(.01, tall), 1], u_tint: [...c, 1], u_alpha: s * dim, u_width: 1.6 });
        gl.draw(G.glyphs[q.t.source], { u_at: [q.pos[0], q.floor + .012, q.pos[2]], u_size: [.105, 1, .105], u_alpha: s * dim, u_width: on ? 2.4 : 1.5 });
        if (on) gl.draw(G.glyphs[q.t.source], { u_at: [q.pos[0], q.floor + .012, q.pos[2]], u_size: [.15, 1, .15], u_alpha: s * .7, u_width: 1.2 });
        const k = S * q.size * (on ? .82 : .62); organism(q.t, q.pos, k, a * dim, true);
      }
    }

    // ---- One frame
    const project = p => { const m = VP, w = m[3] * p[0] + m[7] * p[1] + m[11] * p[2] + m[15]; return w <= 0 ? null : [(m[0] * p[0] + m[4] * p[1] + m[8] * p[2] + m[12]) / w * W / 2 + W / 2, H / 2 - (m[1] * p[0] + m[5] * p[1] + m[9] * p[2] + m[13]) / w * H / 2, w]; };
    function resize() {
      const r = canvas.getBoundingClientRect(); if (!r.width) return false;
      W = r.width; H = r.height; const w = Math.round(W * ratio), h = Math.round(H * ratio);
      if (canvas.width !== w || canvas.height !== h) { canvas.width = w; canvas.height = h; dirty = true; } return true;
    }
    function frame(now) {
      if (!running) return; requestAnimationFrame(frame);
      if (document.hidden || lost) { last = now; return; }
      const real = now - last || 16, dt = Math.min(60, real); last = now;
      const moving = [...nodes.values()].some(q => q.leave || Math.abs(q.size - 1) > .002 || q.pos.some((x, i) => Math.abs(x - q.goal[i]) > 1e-4));
      if (calm.matches && !dirty && !tween && !drag) return;
      if (!calm.matches) clock += dt / 1000;
      if (!resize()) return;
      stats.frames++; stats.ms = stats.ms ? stats.ms * .95 + dt * .05 : dt;
      if (dt > 26) slow++; else slow = Math.max(0, slow - .5); if (slow > 45 && ratio > .7) { ratio *= .82; slow = 0; }
      if (moving) { const k = calm.matches ? 1 : 1 - Math.exp(-dt / 130); for (const [id, q] of nodes) { q.size += ((q.leave ? 0 : 1) - q.size) * k; q.pos = mix(q.pos, q.goal, k); if (q.leave && q.size < .02) nodes.delete(id); } }
      let mixv = 1;
      if (tween) {
        tween.t += Math.min(250, real); const f = tween.time ? Math.min(1, tween.t / tween.time) : 1, s = smooth(f), a = tween.from, b = tween.to; mixv = f;
        cam = { target: mix(a.target, b.target, s), yaw: a.yaw + (b.yaw - a.yaw) * s, pitch: a.pitch + (b.pitch - a.pitch) * s, dist: Math.exp(Math.log(a.dist) + (Math.log(b.dist) - Math.log(a.dist)) * s) + tween.rise * Math.sin(Math.PI * s) ** 2, shift: a.shift + (b.shift - a.shift) * s, lift: a.lift + (b.lift - a.lift) * s };
        gone = tween.was + (tween.will - tween.was) * s; if (tween.rise) gone = Math.min(gone, 1 - .7 * Math.sin(Math.PI * s));
        if (f === 1) { tween = null; if (old) { old.free(); old = null; } }
      }
      const c = camera(cam.target, cam.yaw, cam.pitch, cam.dist, W / H, cam.shift, cam.lift); VP = c.M; eye = c.eye;
      gl.begin({ u_vp: VP, u_eye: eye, u_time: clock, ratio }, GROUND);
      drawUniverse(1 - gone);
      if (old && old.draw) old.draw(clamp(1 - mixv * 2, 0, 1)); if (view) view.draw(clamp(mixv * 2 - .8, 0, 1));
      if (!tween && !tagged) { tagged = true; if (view) view.tags(); else universeTags(); }
      placeTags(); opt.onFrame(); dirty = false;
    }
    function placeTags() {
      labels.classList.toggle("ready", tagged && !tween); if (!tagged) return;
      const boxes = [];
      for (const it of items) {
        const p = typeof it.at === "function" ? it.at() : it.at, s = p && project(p); it.node.hidden = !s; if (!s) continue;
        if (!it.w) { it.w = it.node.offsetWidth; it.h = it.node.offsetHeight; }
        let x = s[0] + (it.dx || 0), y = s[1] + (it.dy || 0); if (it.edge) x -= it.edge * it.w / 2 * .9; if (!it.left && !it.turn && !it.song) x -= it.w / 2;
        if (view) x = wide() ? Math.min(x, W * .585 - it.w) : clamp(x, 10, Math.max(10, W - it.w - 10));
        if (it.song) { // the title gives way when two would cover each other; the number always stays
          const flip = it.sel && wide() && x - 14 + it.w > W * .6; it.node.classList.toggle("flip", flip); x += flip ? 14 - it.w : -14; const box = [x, y - it.h / 2, x + it.w, y + it.h / 2], hit = boxes.some(b => box[0] < b[2] && box[2] > b[0] && box[1] < b[3] && box[3] > b[1]) || box[2] > W * (wide() ? .6 : 1);
          it.node.classList.toggle("short", hit && !it.sel); boxes.push(hit && !it.sel ? [x, box[1], x + 28, box[3]] : box);
        } else if (!it.turn) { let g = 0; const over = b => x < b[2] && x + it.w > b[0] && y - it.h / 2 < b[3] && y + it.h / 2 > b[1]; while (g++ < 8) { const b = boxes.find(over); if (!b) break; y = b[3] + it.h / 2 + 2; } boxes.push([x, y - it.h / 2, x + it.w, y + it.h / 2]); }
        it.node.style.transform = it.turn ? `translate(${x}px,${y}px) rotate(${Math.atan2(...(() => { const a = project([-.5 * WX, 0, .5 * WZ]), b = project([-.5 * WX, 0, -.5 * WZ]); return a && b ? [b[1] - a[1], b[0] - a[0]] : [-1, 0]; })())}rad) translate(-50%,-100%)` : `translate(${x.toFixed(1)}px,${y.toFixed(1)}px) translateY(-50%)`;
      }
    }

    // ---- Pointer and keys
    let drag = null;
    function turn(dx, dy) { cam.yaw -= dx * .006; cam.pitch = clamp(cam.pitch + dy * .005, stack.length ? -.5 : .16, 1.4); dirty = true; }
    function zoom(k) { finish(); const g = fit(view ? view.goal : overview()).dist; cam.dist = clamp(cam.dist * k, g * .42, g * 1.8); dirty = true; }
    canvas.addEventListener("pointerdown", e => { finish(); drag = { x: e.clientX, y: e.clientY, far: 0 }; canvas.setPointerCapture(e.pointerId); });
    canvas.addEventListener("pointermove", e => { if (!drag || tween) return; const dx = e.clientX - drag.x, dy = e.clientY - drag.y; drag.x = e.clientX; drag.y = e.clientY; drag.far += Math.abs(dx) + Math.abs(dy); turn(dx, dy); });
    canvas.addEventListener("pointerup", e => {
      const tap = drag && drag.far < 5; drag = null; if (!tap || stack.length) return;
      const r = canvas.getBoundingClientRect(), x = e.clientX - r.left, y = e.clientY - r.top; let best = null, near = 34;
      for (const [, q] of nodes) { const s = !q.leave && project(q.pos), d = s ? Math.hypot(s[0] - x, s[1] - y) : 99; if (d < near) { near = d; best = q; } }
      if (best) { if (best.i === D.sel) opt.onEnter(best.t, best.i); else opt.onSelect(best.i); }
    });
    canvas.addEventListener("pointercancel", () => { drag = null; });
    canvas.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(clamp(e.deltaY, -120, 120) * .0012)); }, { passive: false });
    canvas.addEventListener("keydown", e => { const k = { ArrowLeft: [-14, 0], ArrowRight: [14, 0], ArrowUp: [0, 14], ArrowDown: [0, -14] }[e.key]; if (k) { e.preventDefault(); finish(); turn(...k); } else if (e.key === "+" || e.key === "=") zoom(.85); else if (e.key === "-") zoom(1.18); });
    addEventListener("keydown", e => { if (running && e.key === "Escape" && stack.length) back(); });
    canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); lost = true; opt.onLost(); });
    addEventListener("resize", () => { if (!running || !cam) return; resize(); cam = fit(view ? view.goal : overview()); for (const it of items) it.w = 0; dirty = true; });

    return {
      update, back, home, zoom, travel, finish,
      enter(t, i, layer) { const n = rec(t, i); go(layer ? [{ node: n }, { node: n, layer }] : [{ node: n }]); }, layer: enter,
      reset() { finish(); const to = fit(view ? view.goal : overview()); tween = { from: { ...cam }, to, t: 0, time: calm.matches ? 0 : 500, rise: 0, was: gone, will: gone }; dirty = true; },
      start() { if (!running) { running = true; last = 0; dirty = true; requestAnimationFrame(frame); } }, stop() { running = false; },
      extents() { return view && view.bodies && VP ? view.bodies().map(b => { const q = project(b.at); return q ? [q[0], q[1], b.r * H / (2 * Math.tan(.36) * q[2])] : null; }) : []; },
      screen(id) { const q = nodes.get(id), p = q && VP && !stack.length && project(q.pos); return p ? [p[0], p[1]] : null; },
      get inside() { return stack.length > 0; }, get place() { return stack.map(s => s.layer || s.node.t.title); }, get stats() { return { ...stats, ratio, calls: gl.calls, meshes: gl.meshes, moving: !!tween }; }, id: name
    };
  }
  window.Worlds = { create };
})();
