// One track as a 3D world: the track, its features, and the known tracks behind it. Opened by features/track.js.
// Adapted from the team's demo (Avci, branch claude/v11-demo, demo/worlds.js): both themes, Turkish, own overlay.
// It only reads what the page hands over; the lists, the ranks and the explanations are computed in recommend.html.
//
// Data to form (artistic mappings of track-level values, not a picture of the sound):
//   valence and energy  place on the ground, as on the 2D map       height of the ground  density of the known tracks
//   a crystal with five arms: energy, popularity, tempo, danceability, valence; a longer arm is a higher value
//   the outer ring is 1 (200 BPM for the tempo), a value that is not in the data has no arm
//   valence also gives the colour, from cold to warm; the crystal beats at the tempo of the track
(function () {
  "use strict";
  const { el, symbol } = Demo, { shape, camera } = WorldsGL;
  const turkish = () => !!(window.DemoFx && window.DemoFx.i18n && window.DemoFx.i18n.lang === "tr"), L_ = (en, tr) => turkish() ? tr : en;
  // The colours of the scene, one set for each theme. They are baked into the meshes, so a new theme builds a new scene.
  const DYES = {
    dark: { GROUND: [.051, .059, .071], PALE: [.95, .94, .965], GREY: [.6, .58, .68], COLD: [.42, .6, .9], MID: [.86, .83, .82], WARM: [1, .66, .3],
      METHOD: { cf: [.28, .58, 1], taste: [1, .52, .2], content: [.25, .78, .47], repeat: [.72, .47, 1] } },
    white: { GROUND: [1, 1, 1], PALE: [.09, .27, .47], GREY: [.36, .42, .48], COLD: [.08, .33, .69], MID: [.36, .38, .44], WARM: [.76, .34, .02],
      METHOD: { cf: [.1, .36, .69], taste: [.64, .26, 0], content: [.08, .42, .22], repeat: [.48, .21, .68] } }
  };
  let GROUND, PALE, GREY, METHOD, COLD, MID, WARM;
  const dye = theme => { ({ GROUND, PALE, GREY, METHOD, COLD, MID, WARM } = DYES[theme === "white" ? "white" : "dark"]); };
  const WX = 3.6, WZ = 2.4, HIGH = .62, S = .15, L = S * .42, LIFT = .27, TAU = Math.PI * 2;
  const mix = (a, b, k) => a.map((x, i) => x + (b[i] - x) * k), add = (a, b, k = 1) => a.map((x, i) => x + b[i] * k), clamp = (x, a, b) => Math.min(b, Math.max(a, x));
  const smooth = x => x * x * x * (x * (x * 6 - 15) + 10), two = x => x.toFixed(2);
  const warmth = v => v < .5 ? mix(COLD, MID, v * 2) : mix(MID, WARM, v * 2 - 1);
  const seedOf = s => { let h = 7; for (const c of s) h = (h * 31 + c.charCodeAt(0)) % 9973; return h / 9973 * 40; };
  const lobes = d => 3 + Math.round(d * 6);
  const LAYERS = {
    why: [L_("Why this track", "Neden bu şarkı"), L_("The known tracks behind it", "Arkasındaki bilinen şarkılar")], energy: [L_("Energy", "Enerji"), L_("Length of the arm", "Kolun uzunluğu")], valence: [L_("Valence", "Valans"), L_("Length of the arm, and the colour", "Kolun uzunluğu ve renk")],
    rhythm: [L_("Rhythm", "Ritim"), L_("Two arms: tempo and danceability", "İki kol: tempo ve dans")], popularity: [L_("Popularity", "Popülerlik"), L_("Length of the arm", "Kolun uzunluğu")], genre: [L_("Genres", "Türler"), L_("Its tags", "Etiketleri")]
  };
  const READ = L_("The longer an arm, the higher the value. The outer ring is 1; for the tempo it is 200 BPM.", "Kol ne kadar uzunsa değer o kadar yüksektir. Dış halka 1'dir, tempo için 200 BPM.");
  const ART = L_("The form is an artistic reading of these values. It is not a picture of the sound.", "Şekil, bu değerlerin sanatsal bir gösterimidir. Sesin resmi değildir.");

  // The five arms, clockwise from the top. "of" gives 0 to 1, or null when the demo data does not hold the value.
  const share = x => x === null || x === undefined ? null : Math.min(1, Math.max(0, x));
  const ARMS = [
    { layer: "energy", name: LAYERS.energy[0], of: t => share(t.energy), text: t => two(t.energy) }, { layer: "popularity", name: LAYERS.popularity[0], of: t => share(t.popularity), text: t => two(t.popularity) },
    { layer: "rhythm", name: L_("Tempo", "Tempo"), of: t => t.tempo ? share(t.tempo / 200) : null, text: t => `${t.tempo} BPM` }, { layer: "rhythm", name: L_("Danceability", "Dans"), of: t => share(t.danceability), text: t => two(t.danceability) },
    { layer: "valence", name: LAYERS.valence[0], of: t => share(t.valence), text: t => two(t.valence) }
  ];
  const CORE = .3, REACH = 1.05, DEEP = .46, tip = (i, r) => [Math.sin(i / 5 * TAU) * r, Math.cos(i / 5 * TAU) * r, 0];
  function crystal(gl, t) {
    const rim = []; ARMS.forEach((arm, i) => { const v = arm.of(t); rim.push(tip(i, v === null ? CORE * .9 : CORE + REACH * v), tip(i + .5, CORE)); });
    const front = [0, 0, DEEP], back = [0, 0, -DEEP], d = [], x = [], s = shape(), W1 = [1, 1, 1];
    for (const p of [...rim, front, back]) d.push(...p, 0, 1, 1, 1, 1);
    rim.forEach((p, i) => { const j = (i + 1) % 10; x.push(i, j, 10, j, i, 11); s.path([p, rim[j]], W1).path([p, front], W1, i % 2 ? .45 : 1).path([p, back], W1, i % 2 ? .45 : 1); });
    return { skin: gl.mesh("fill", d, x), edges: gl.mesh("line", s.data) };
  }

  function build(gl) {
    const rings = (n, m) => { const s = shape(); for (let i = 0; i < n; i++) { const p = []; for (let j = 0; j <= m; j++) p.push([j / m * TAU, i, 0, 0]); s.path(p, PALE, .95); } return gl.mesh("line", s.data); };
    const guide = shape(); for (const v of [.5, 1]) { const p = []; for (let i = 0; i <= 96; i++) p.push(tip(i / 96 * 5, CORE + REACH * v)); guide.path(p, GREY, v === 1 ? .55 : .28); }
    const cloud = shape(), N = 1400, order = [...Array(N).keys()]; let r = 17;
    for (let i = N - 1; i > 0; i--) { r = (r * 16807) % 2147483647; const j = r % (i + 1); [order[i], order[j]] = [order[j], order[i]]; }
    for (const i of order) { const y = 1 - 2 * (i + .5) / N, a = i * 2.39996, q = Math.sqrt(1 - y * y); cloud.dot([q * Math.cos(a), y, q * Math.sin(a)], 1, PALE); }
    const outline = { cf: 48, taste: 4, content: 4, repeat: 6 }, glyphs = {};
    for (const k in outline) { const n = outline[k], p = []; for (let i = 0; i <= n; i++) { const a = (i / n + (k === "content" ? .125 : 0)) * TAU; p.push([Math.cos(a), 0, Math.sin(a)]); } glyphs[k] = gl.mesh("line", shape().path(p, METHOD[k]).data); }
    const field = shape(); for (let i = 0; i <= 34; i++) { const p = []; for (let j = 0; j <= 110; j++) p.push([(j / 55 - 1) * 1.7, 0, (i / 17 - 1) * 1.1, 0]); field.path(p, PALE, .75); }
    return { guide: gl.mesh("line", guide.data), beats: rings(12, 160), cloud: gl.mesh("dot", cloud.data), cloudSize: N, glyphs, field: gl.mesh("line", field.data),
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
    const { canvas, labels, panel, crumbs } = opt, reduced = matchMedia("(prefers-reduced-motion: reduce)"), calm = { get matches() { return reduced.matches || !!opt.still; } };
    dye(opt.theme);
    let gl; try { gl = WorldsGL.create(canvas); } catch (e) { console.warn("3D view:", e.message); gl = null; }
    if (!gl) return null;
    const G = build(gl), nodes = new Map(), crystals = new Map();
    let D = null, land = null, landOf = null, stack = [], view = null, old = null, items = [], running = false, dirty = true, clock = 3, last = 0, ratio = Math.min(devicePixelRatio || 1, 1.5), slow = 0, W = 1, H = 1, cam, eye = [0, 0, 1], VP = null, tween = null, lost = false;
    const wide = () => innerWidth > 1080, stats = { frames: 0, ms: 0 };

    // ---- Nodes: a recommended track, or a known track that the model names as a source.
    const name = t => `${t.title} (${t.artist})`;
    const full = id => { if (!D.index) { D.index = new Map(); (function walk(o) { if (!o || typeof o !== "object") return; if (o.title && "popularity" in o && !D.index.has(name(o))) D.index.set(name(o), o); for (const k in o) walk(o[k]); })(D.data); } return D.index.get(id); };
    function source(t, i) {
      const like = t.sound_like && t.sound_like[i], id = t.because[i], cut = id.lastIndexOf(" ("), at = t.because_at[i], found = full(id);
      const T = like || { title: id.slice(0, cut), artist: id.slice(cut + 2, -1) };
      return { id, known: true, t: found ? { ...found } : { title: T.title, artist: T.artist, valence: at ? at[0] : null, energy: at ? at[1] : null, tempo: like ? like.tempo : undefined, genres: null }, spot: at };
    }
    const rec = (t, i) => ({ id: name(t), known: false, t, source: t.source, rank: i + 1, spot: null });
    const has = x => x !== null && x !== undefined;
    function where(n) { // the place of a node on the ground
      const live = nodes.get(n.id); if (live && !n.known) return live.goal;
      const v = n.spot ? n.spot[0] : has(n.t.valence) ? n.t.valence : .5, e = n.spot ? n.spot[1] : has(n.t.energy) ? n.t.energy : .5;
      return [(v - .5) * WX, land.h(v, e) + LIFT, (.5 - e) * WZ];
    }
    const form = (t, extra) => ({ u_energy: has(t.energy) ? t.energy : 0, u_dance: t.danceability || 0, u_lobes: lobes(t.danceability || 0), u_beat: t.tempo ? t.tempo / 60 : 0, u_seed: seedOf(name(t)), u_tint: [...(has(t.valence) ? warmth(t.valence) : GREY), 1], ...extra });

    // One track. "yaw" is the side it faces; it sways a little around it and beats at the tempo of the track.
    const sway = yaw => yaw + (calm.matches ? 0 : Math.sin(clock * .55) * .3);
    function organism(t, at, size, alpha, yaw, small) {
      const id = name(t); if (!crystals.has(id)) crystals.set(id, crystal(gl, t));
      const c = crystals.get(id), k = size * (1 + (t.tempo && !calm.matches ? .045 * Math.pow(.5 + .5 * Math.cos(TAU * clock * t.tempo / 60), 5) : 0));
      const f = { u_mode: 5, u_at: at, u_size: [k, k, k], u_turn: sway(yaw), u_alpha: alpha, u_tint: [...(has(t.valence) ? warmth(t.valence) : GREY), 1] }, e = k * 1.012;
      gl.draw(c.skin, { ...f, u_flat: 1 });
      gl.draw(c.edges, { ...f, u_size: [e, e, e], u_width: small ? 1 : 1.7 });
      if (!small) gl.draw(G.guide, { ...f, u_size: [size, size, size], u_tint: [0, 0, 0, 0], u_width: 1 });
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
    function portals(n, list, reach, size, s, seats) {
      const dir = around(n, list), lines = shape();
      let yaw = seats ? .3 : 0; const at = seats ? list.map((_, i) => [seats[i][0] * Math.cos(yaw), seats[i][1], -seats[i][0] * Math.sin(yaw)]) : dir.map((d, i) => [d[0] * reach, (i % 2 ? -.28 : .24) * reach * .5, d[2] * reach]);
      at.forEach((p, i) => { const q = []; for (let k = 0; k <= 40; k++) { const f = k / 40, a = n.known ? 1 - f : f; q.push([p[0] * (1 - f) , p[1] * (1 - f) + Math.sin(f * Math.PI) * .22, p[2] * (1 - f), a]); } lines.path(q, n.known ? METHOD[list[i].source] : n.source ? METHOD[n.source] : PALE, .95); });
      const mesh = list.length ? gl.mesh("line", lines.data) : null, base = where(n);
      return { at, bodies: () => at.map(p => ({ at: add(base, p, s), r: s * size * 1.1 })), free() { if (mesh) mesh.free(); }, draw(a) { gl.draw(mesh, { u_mode: 4, u_at: base, u_size: [s, s, s], u_alpha: a, u_width: 1.3 }); list.forEach((m, i) => organism(m.t, add(base, at[i], s), s * size, a, yaw, true)); },
        tags() { list.forEach((m, i) => { const b = press("", () => travel(m), "portal"); b.append(el("b", m.t.title), el("span", m.known ? L_(`${m.t.artist}, in their history`, `${m.t.artist}, geçmişinde var`) : L_(`${m.t.artist}, number ${m.rank}`, `${m.t.artist}, ${m.rank}. sırada`))); b.setAttribute("aria-label", L_(`Travel to ${m.t.title} by ${m.t.artist}`, `${m.t.title} (${m.t.artist}) şarkısına git`)); tag(add(base, add(at[i], [0, -size * 1.3, 0]), s), b, { dy: 16 }); }); },
        // The side from which the connected tracks cover each other least and stay clear of the text on the right.
        // SIDE is the room right of the centre in a 16:9 window, as a share of the distance; fit() handles other shapes.
        face(near, dist) {
          if (seats) return { yaw, dist };
          const SIDE = .262, r = size * 1.2; let best = null;
          for (let i = -32; i <= 32; i++) {
            const y = near + i * TAU / 65, c = Math.cos(y), k = Math.sin(y), x = [0, ...at.map(p => p[0] * c - p[2] * k)], z = at.map(p => p[0] * k + p[2] * c);
            let gap = 2.3; for (let a = 0; a < x.length; a++) for (let b = a + 1; b < x.length; b++) gap = Math.min(gap, Math.abs(x[a] - x[b]));
            const need = Math.max(dist, ...z.map((q, j) => q + (x[j + 1] + r) / SIDE)), score = gap - Math.abs(i) * .012 - (need / dist - 1) * 6;
            if (!best || score > best.score) best = { score, yaw: y, dist: need };
          }
          yaw = best.yaw; return { yaw, dist: best.dist };
        } };
    }
    const scaled = (g, s) => ({ yaw: g.yaw, dist: g.dist * s });
    const present = n => Object.keys(LAYERS).filter(k => k === "why" || (k === "rhythm" ? has(n.t.danceability) || has(n.t.tempo) : k === "genre" ? n.t.genres && n.t.genres.length : has(n.t[k])));

    const SEATS = [[-2.6, 1.05], [-2.6, -1.05], [2.05, -1.2], [2.05, 1.5], [0, -2.35]]; // beside the crystal, clear of its labels
    function trackView(n) {
      const base = where(n), list = links(n).slice(0, 5), P = portals(n, list, 0, .5, S, SEATS), goal = { target: add(base, [0, -.05 * S, 0]), pitch: .14, ...scaled(P.face(.3, 8.6), S) };
      return {
        type: "track", node: n, bodies: P.bodies, goal,
        draw(a) {
          organism(n.t, base, S, a, goal.yaw);
          if (n.source) gl.draw(G.glyphs[n.source], { u_at: add(base, [0, -1.8 * S, 0]), u_size: [S * 1.25, S, S * 1.25], u_alpha: a, u_width: 1.6 });
          P.draw(a);
        },
        // The name and the value at the end of every arm; they follow it when it turns.
        tags() {
          ARMS.forEach((arm, i) => {
            if (arm.of(n.t) === null) return;
            const p = tip(i, CORE + REACH + .2), b = press("", () => enter(arm.layer), "arm"); b.append(el("b", arm.name), el("span", arm.text(n.t)));
            tag(() => { const y = sway(goal.yaw); return add(base, [p[0] * Math.cos(y), p[1], -p[0] * Math.sin(y)], S); }, b);
          });
          P.tags();
        },
        free() { P.free(); }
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
        if (r) text([x, y((r[0] + r[2]) / 2), -z], L_(`Their usual range, ${two(r[0])} to ${two(r[2])}`, `Alışılmış aralığı: ${two(r[0])} ile ${two(r[2])}`), "usual");
        text([x, y(t.energy), z], L_(`This track, ${two(t.energy)}`, `Bu şarkı: ${two(t.energy)}`), "this");
        goal = { yaw: .42, pitch: .2, dist: L * 7.4 }; body = a => gl.draw(G.field, { ...here, u_mode: 2, u_energy: t.energy, u_level: y(t.energy), u_seed: seedOf(name(t)), u_tint: [...PALE, 0], u_alpha: a, u_width: .9 });
      } else if (k === "valence") {
        const r = usual.valence, X = v => (v - .5) * 4.4, hoop = (v, R, c, a) => { const p = []; for (let i = 0; i <= 72; i++) p.push([X(v), Math.sin(i / 72 * TAU) * R, Math.cos(i / 72 * TAU) * R]); extra.path(p, c, a); };
        for (let i = 0; i <= 60; i++) { const v = i / 60, inside = r && v >= r[0] && v <= r[2]; hoop(v, inside ? .92 : .74, warmth(v), inside ? .85 : .3); }
        const hot = shape(), p = []; for (let i = 0; i <= 90; i++) p.push([X(t.valence), Math.sin(i / 90 * TAU) * 1.2, Math.cos(i / 90 * TAU) * 1.2]); hot.path(p, warmth(t.valence)); const ring = gl.mesh("line", hot.data); own.push(ring);
        text([X(0), -.85, 0], L_("0, sad", "0, üzgün")); text([X(1), -.85, 0], L_("1, happy", "1, mutlu")); text([X(t.valence), 1.24, 0], L_(`This track, ${two(t.valence)}`, `Bu şarkı: ${two(t.valence)}`), "this"); if (r) text([X((r[0] + r[2]) / 2), -1.02, 0], L_(`Their usual range, ${two(r[0])} to ${two(r[2])}`, `Alışılmış aralığı: ${two(r[0])} ile ${two(r[2])}`), "usual");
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
          tags.push(() => { const s = el("span", g, "genre-text"); s.append(el("i", liked.has(g) ? L_(`${liked.get(g)} of their tracks`, `${liked.get(g)} şarkısında var`) : L_("not in their top 10", "ilk 10 türünde yok"))); tag(V(p), s, { left: true, dx: 10 }); });
          const same = D.tracks.map((x, j) => ({ x, j })).filter(({ x }) => !used.has(name(x)) && x.genres.includes(g)).slice(0, 2);
          same.forEach(({ x, j }, q) => { used.add(name(x)); const b = a + (q - (same.length - 1) / 2) * .5, w = [Math.cos(b) * 2.15, .55 - q * .8, Math.sin(b) * 2.15]; extra.path([p, w], GREY, .55); rel.push({ m: rec(x, j), w }); });
        });
        const dm = gl.mesh("dot", dots.data); own.push(dm);
        for (const { m, w } of rel) tags.push(() => { const b = press("", () => travel(m), "portal"); b.append(el("b", m.t.title), el("span", L_(`${m.t.artist}, number ${m.rank}`, `${m.t.artist}, ${m.rank}. sırada`))); b.setAttribute("aria-label", L_(`Travel to ${m.t.title} by ${m.t.artist}`, `${m.t.title} (${m.t.artist}) şarkısına git`)); tag(V(add(w, [0, -.36, 0])), b, { dy: 16 }); });
        goal = { yaw: .25, pitch: .42, dist: L * 9.2 }; bodies = () => rel.map(({ w }) => ({ at: V(w), r: L * .26 })); body = a => { organism(t, base, L * .5, a, goal.yaw, true); gl.draw(dm, { ...here, u_alpha: a, u_width: 12 }); for (const { m, w } of rel) organism(m.t, V(w), L * .24, a, goal.yaw, true); };
      } else {
        const list = links(n).slice(0, 5), P = portals(n, list, 1.9, .5, L), plays = shape(); own.push(P);
        if (n.source === "repeat" && t.plays) { for (let i = 0; i < Math.min(t.plays, 1500); i++) { const a = i * 2.39996, r = 1.15 + .045 * Math.sqrt(i); plays.dot([Math.cos(a) * r, 0, Math.sin(a) * r], 1, METHOD.repeat); } const pm = gl.mesh("dot", plays.data); own.push(pm); P.plays = pm; }
        bodies = P.bodies; tags.push(() => P.tags()); goal = { pitch: .3, ...scaled(P.face(.2, 8.2), L) };
        body = a => { organism(t, base, L * .8, a, goal.yaw); if (n.source) gl.draw(G.glyphs[n.source], { u_at: add(base, [0, -L * 1.15, 0]), u_size: [L * 1.05, L, L * 1.05], u_alpha: a, u_width: 1.8 }); gl.draw(P.plays, { ...here, u_alpha: a, u_width: 6 }); P.draw(a); };
      }
      const mesh = extra.data.length ? gl.mesh("line", extra.data) : null; if (mesh) own.push(mesh);
      goal.target = base;
      return { type: "layer", node: n, layer: k, goal, bodies, draw(a) { gl.draw(mesh, { ...here, u_alpha: a, u_width: 1.1 }); body(a); }, tags() { tags.forEach(f => f()); }, free() { own.forEach(o => o.free()); } };
    }

    // ---- The panel beside the scene: the same values as text, and buttons for every place.
    const VALUE = { why: () => "", energy: t => two(t.energy), valence: t => two(t.valence), rhythm: t => [has(t.tempo) ? `${t.tempo} BPM` : "", has(t.danceability) ? two(t.danceability) : ""].filter(Boolean).join(", "), popularity: t => two(t.popularity), genre: t => t.genres.length };
    function against(key, v, f = two) {
      const r = D.data.profile.usual[key]; if (!r) return "";
      return L_(`The middle half of this listener's known tracks lies between ${f(r[0])} and ${f(r[2])}. This track is ${v < r[0] ? "below that range" : v > r[2] ? "above that range" : "inside that range"}.`,
        `Dinleyicinin bildiği şarkıların ortadaki yarısı ${f(r[0])} ile ${f(r[2])} arasında. Bu şarkı ${v < r[0] ? "o aralığın altında" : v > r[2] ? "o aralığın üstünde" : "o aralığın içinde"}.`);
    }
    function words(n, k) {
      const t = n.t, whole = x => String(Math.round(x));
      if (k === "energy") return [L_("From calm (0) to energetic (1).", "Sakinden (0) enerjiğe (1)."), against("energy", t.energy), L_("The height of the field is the value. A higher value also makes the field rougher and faster. The purple frames hold the usual range.", "Yüzeyin yüksekliği değerdir. Değer arttıkça yüzey daha pürüzlü ve hızlı olur. Mor çerçeveler alışılmış aralığı gösterir.")];
      if (k === "valence") return [L_("From sad (0) to happy (1).", "Üzgünden (0) mutluya (1)."), against("valence", t.valence), L_("The scale runs from cold to warm. The large ring is this track. The wider, brighter rings are the usual range.", "Ölçek soğuktan sıcağa gider. Büyük halka bu şarkıdır. Daha geniş ve parlak halkalar alışılmış aralıktır.")];
      if (k === "rhythm") return [has(t.tempo) ? L_(`${t.tempo} beats per minute, one beat every ${(60 / t.tempo).toFixed(2)} seconds.`, `Dakikada ${t.tempo} vuruş, her ${(60 / t.tempo).toFixed(2)} saniyede bir.`) + " " + against("tempo", t.tempo, whole) : L_("The tempo is not in the demo data.", "Tempo demo verisinde yok."),
        has(t.danceability) ? L_(`Danceability is ${two(t.danceability)}.`, `Dans edilebilirlik ${two(t.danceability)}.`) + " " + against("danceability", t.danceability) : L_("Danceability is not in the demo data.", "Dans edilebilirlik demo verisinde yok."),
        L_("One ring leaves the centre on every beat. Deeper and more numerous lobes mean higher danceability. Only the tempo and one danceability value are known, not the real beats of the recording.", "Her vuruşta merkezden bir halka çıkar. Dilimler derinleşip çoğaldıkça dans edilebilirlik artar. Yalnızca tempo ve tek bir dans değeri bilinir, kaydın gerçek vuruşları bilinmez.")];
      if (k === "popularity") return [L_("How many listeners the track has, on a scale from 0 to 1.", "Şarkının kaç dinleyicisi olduğu, 0 ile 1 arasında."), against("popularity", t.popularity), L_(`The lit share of the ${G.cloudSize} dots is the value. The taste step takes points off popular tracks.`, `${G.cloudSize} noktanın yanan payı değerdir. Zevk adımı popüler şarkılardan puan düşer.`)];
      if (k === "genre") return [L_("The genre tags of the track. Green tags are in this listener's top 10.", "Şarkının tür etiketleri. Yeşil olanlar dinleyicinin ilk 10 türü içinde."), L_("Outside them are other tracks of the current ten that carry the same tag. A shared tag is the only link shown here; it is not a similarity score.", "Dış tarafta, listedeki on şarkıdan aynı etiketi taşıyanlar var. Burada gösterilen tek bağ ortak etikettir; benzerlik puanı değildir.")];
      if (n.known) { const l = links(n), names = l.map(m => m.t.title).join(", "); return [L_("This track is in the listener's history.", "Bu şarkı dinleyicinin geçmişinde var."), l.length ? L_(`It is one of the three tracks named for ${names} in the current list.`, `Listedeki şu önerilerin üç kaynağından biri: ${names}.`) : L_("No track of the current ten names it among its three sources.", "Listedeki on şarkının hiçbiri onu üç kaynağı arasında saymıyor.")]; }
      const [badge, ...text] = opt.explain(t), out = [text.filter(Boolean).join(" ")];
      if (t.because) out.push(t.sound_like ? L_("The connected tracks are the three known tracks that are closest in sound.", "Bağlı şarkılar, sesçe en yakın üç bilinen şarkıdır.") : L_("The connected tracks are the three known tracks that add most to its collaborative score. The size of each share is not shown, because the demo data does not hold it.", "Bağlı şarkılar, işbirlikçi puanına en çok katkı veren üç bilinen şarkıdır. Her birinin payı gösterilmez, çünkü demo verisinde yok."));
      else out.push(D.data.profile.known_plays ? L_("Each purple dot around it is one play.", "Çevresindeki her mor nokta bir dinlemedir.") : L_("There are no source tracks for a repeat.", "Tekrar için kaynak şarkı yoktur."));
      return [...out, badge + "."];
    }
    function paint() {
      crumbs.replaceChildren(); panel.hidden = !stack.length;
      if (!stack.length) return;
      const step = (text, fn, now) => { const li = el("li"), b = press(text, fn); if (now) b.setAttribute("aria-current", "location"); li.append(b); crumbs.append(li); };
      step(L_("All tracks", "Tüm şarkılar"), home); stack.forEach((s, i) => step(s.layer ? LAYERS[s.layer][0] : s.node.t.title, () => go(stack.slice(0, i + 1)), i === stack.length - 1));
      const now = stack[stack.length - 1], n = now.node, t = n.t, h = el("h2", now.layer ? LAYERS[now.layer][0] : t.title); h.tabIndex = -1;
      const head = el("div", null, "world-head " + (n.source || "")), by = el("p", now.layer ? `${t.title}, ${t.artist}` : t.artist, "by"); head.append(h, by);
      if (!now.layer) { const m = el("p", null, "from"); if (n.source) m.append(symbol(n.source), L_(`Number ${n.rank}, ${opt.method(n.source)}`, `${n.rank}. sıra, ${opt.method(n.source)}`)); else m.append(L_("In the listener's history", "Dinleyicinin geçmişinde")); head.append(m); }
      const out = [head];
      if (now.layer) {
        const v = VALUE[now.layer](t); if (v !== "" && now.layer !== "genre") out.push(el("p", v, "figure"));
        const w = words(n, now.layer), box = el("div", null, "words"); w.filter(Boolean).forEach((x, i) => box.append(el("p", x, i ? "sub" : "voice"))); out.push(box);
      } else {
        const said = el("p", null, "voice"), what = words(n, "why")[0]; said.append(...n.known || !opt.linked ? [what] : opt.linked(what, t)); out.push(said);
        if (n.known && !present(n).includes("genre")) out.push(el("p", L_("Only its place on the map is in the demo data. Popularity, danceability and genres are not, so those layers are missing.", "Demo verisinde yalnızca haritadaki yeri var. Popülerlik, dans edilebilirlik ve türler olmadığı için o bölümler gösterilmiyor."), "sub"));
      }
      const ul = el("ul", null, now.layer ? "layers short" : "layers");
      for (const k of present(n)) { const li = el("li"), b = press("", () => enter(k)); b.append(el("b", LAYERS[k][0])); if (!now.layer) b.append(el("span", k === "genre" ? t.genres.join(", ") : k !== "why" ? LAYERS[k][1] : !n.known ? t.because ? LAYERS.why[1] : L_("How the list chose it", "Liste onu nasıl seçti") : L_("The recommendations it stands behind", "Arkasında durduğu öneriler"))); b.append(el("i", VALUE[k](t))); if (k === now.layer) b.setAttribute("aria-current", "true"); li.append(b); ul.append(li); }
      out.push(ul); if (!now.layer) out.push(el("p", `${READ} ${ART}`, "sub small")); if (!now.layer && t.spotify_id) out.push(opt.spotify(t));
      panel.replaceChildren(...out);
      if (opt.quiet) opt.quiet = false; else h.focus({ preventScroll: true });
    }

    // ---- Moving between places. The stack never holds a track twice, so it cannot grow without end.
    const overview = () => ({ target: [0, .1, .08], yaw: 0, pitch: .98, dist: 6 });
    function fit(g) { const a = W / H, need = wide() ? 1.62 : 1.02; return { ...g, dist: g.dist * Math.max(1, need / a), shift: wide() ? (stack.length ? -.225 : -.262) : 0, lift: wide() && !stack.length ? .05 : 0 }; }
    function go(next, jump) {
      if (!next.length) { leave(); opt.onClose(); return; }
      stack = next; if (old) old.free && old.free();
      const s = stack[stack.length - 1]; old = view; view = s ? (s.layer ? layerView(s.node, s.layer) : trackView(s.node)) : null;
      clearTags(); paint();
      const to = fit(view ? view.goal : overview()), from = { ...cam }, far = Math.hypot(...to.target.map((x, i) => x - from.target[i]));
      from.yaw = Math.atan2(Math.sin(from.yaw), Math.cos(from.yaw));
      tween = { from, to, t: 0, time: jump || calm.matches ? 0 : 900 + Math.min(500, far * 260), rise: view && old && far > .05 ? Math.min(2.4, far * .9) : 0, was: gone, will: stack.length ? 1 : 0 };
      tagged = false; dirty = true;
    }
    function leave() { stack = []; if (old && old.free) old.free(); if (view) view.free(); old = view = tween = null; clearTags(); gone = 0; tagged = true; }
    let gone = 0, tagged = false; // gone: 0 in the universe, 1 inside a track
    const same = (a, b) => a.id === b.id && a.known === b.known;
    function travel(n) { const at = stack.findIndex(s => !s.layer && same(s.node, n)); go(at >= 0 ? stack.slice(0, at + 1) : [...stack, { node: n }]); }
    function enter(k) { const top = stack[stack.length - 1], n = top.node, base = top.layer ? stack.slice(0, -1) : stack; go([...base, { node: n, layer: k }]); }
    function home() { if (stack.length) go([]); }
    function back() { if (stack.length) go(stack.slice(0, -1)); }
    function finish() { if (tween) tween.t = tween.time; }

    // ---- The ground with all tracks: seen while the camera flies in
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
        const k = S * q.size * (on ? .82 : .62); organism(q.t, q.pos, k, a * dim, 0, true);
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
      if (!tween && !tagged) { tagged = true; if (view) view.tags(); }
      placeTags(); dirty = false;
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
    canvas.addEventListener("pointerup", () => { drag = null; });
    canvas.addEventListener("pointercancel", () => { drag = null; });
    canvas.addEventListener("wheel", e => { e.preventDefault(); zoom(Math.exp(clamp(e.deltaY, -120, 120) * .0012)); }, { passive: false });
    canvas.addEventListener("keydown", e => { const k = { ArrowLeft: [-14, 0], ArrowRight: [14, 0], ArrowUp: [0, 14], ArrowDown: [0, -14] }[e.key]; if (k) { e.preventDefault(); finish(); turn(...k); } else if (e.key === "+" || e.key === "=") zoom(.85); else if (e.key === "-") zoom(1.18); });
    addEventListener("keydown", e => { if (running && e.key === "Escape" && stack.length) back(); });
    canvas.addEventListener("webglcontextlost", e => { e.preventDefault(); if (!lost) { lost = true; opt.onLost(); } });
    addEventListener("resize", () => { if (!running || !cam) return; resize(); cam = fit(view ? view.goal : overview()); for (const it of items) it.w = 0; dirty = true; });

    return {
      update, back, zoom, finish,
      // Starts above all tracks and flies to one of them.
      open(t, i) { leave(); tagged = false; cam = fit(overview()); go([{ node: rec(t, i) }]); },
      close: leave, destroy() { running = false; lost = true; leave(); const x = gl.gl.getExtension("WEBGL_lose_context"); if (x) x.loseContext(); },
      layer: enter,
      reset() { finish(); const to = fit(view ? view.goal : overview()); tween = { from: { ...cam }, to, t: 0, time: calm.matches ? 0 : 500, rise: 0, was: gone, will: gone }; dirty = true; },
      start() { if (!running) { running = true; last = 0; dirty = true; requestAnimationFrame(frame); } }, stop() { running = false; },
      get inside() { return stack.length > 0; }, get place() { return stack.map(s => s.layer || s.node.t.title); }, get stats() { return { ...stats, ratio, calls: gl.calls, meshes: gl.meshes, moving: !!tween }; }, id: name
    };
  }
  window.Worlds = { create };
})();
