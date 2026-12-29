// The map drawn as a hologram, on the Profile and Recommendations pages. Flag: holo_map. ?map=flat shows the flat map.
// It holds no data and no rules of its own: each frame it draws what the page's SVG map holds (known tracks, the
// numbered marks, ghosts, lines, mood areas, labels), so both maps always say the same thing. The SVG stays in the
// page, invisible, for screen readers and keyboard users; clicks and pointing on the canvas are passed on to it.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {}, map = document.getElementById("map"), query = new URLSearchParams(location.search);
  if (!config.holo_map || !map || query.get("map") === "flat") return;
  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const still = () => calm.matches || query.get("anim") === "off";

  const style = document.createElement("style");
  style.textContent = "html.fx-holo #map { opacity: 0; pointer-events: none; } .fx-holo-canvas { position: absolute; touch-action: manipulation; }";
  document.head.append(style);
  const canvas = document.createElement("canvas"), g = canvas.getContext("2d");
  if (!g) return;
  canvas.className = "fx-holo-canvas";
  let zoomed = 1, wanted = 1, panX = 0, panY = 0, focus = null; // buttons under the map and the mouse wheel; focus: the point that stays in place
  canvas.setAttribute("aria-hidden", "true");
  map.after(canvas);
  map.parentElement.style.position = "relative";
  document.documentElement.classList.add("fx-holo");

  const N = 48, LEVELS = [.05, .12, .2, .29, .38, .48, .58, .68, .79, .9], LIFT = .032; // same levels as the flat map
  const METHOD = { cf: "#2f86ff", taste: "#f97316", content: "#1fa95f", repeat: "#a45cf5" };
  const LOOK = {
    dark: { line: ["#3b2a78", "#4c2f8c", "#60319b", "#7733a6", "#9236ab", "#ad3ca9", "#c8439f", "#e24f92", "#f66f8c", "#ffb0a0"], blend: "lighter", fill: .075, glow: 13, grid: "#8b5cf633", edge: "#d24d8f", label: "#f3e9ff", soft: "#b4b1c2", dot: "#ffd9f0", beam: "210,77,143", bg: "13,15,18" },
    white: { line: ["#8cc3ea", "#72b2e4", "#5aa0dc", "#478fd2", "#367fc6", "#2a70b8", "#2262a8", "#1a5496", "#134682", "#0d386b"], blend: "source-over", fill: .09, glow: 6, grid: "#256db026", edge: "#256db0", label: "#0d2a47", soft: "#4a5560", dot: "#0d386b", beam: "37,109,176", bg: "255,255,255" }
  };
  let look = LOOK.white, W = 0, H = 0, view = null, dirty = true, redraw = true, signature = "", field = new Float64Array((N + 1) ** 2), geometry = [];
  let born = performance.now(), phase = 0, yaw = 0, last = born, over = null, hits = [];
  let manual = false, userYaw = 0, drag = null, dragged = false; // once dragged, the map stays where it was left
  const moved = new WeakMap(); // where each mark is on screen now, and when it appeared

  // ---- What the flat map holds, read back in its own units (0 to 1 on both axes).
  const num = (node, name) => +node.getAttribute(name);
  const at = (x, y) => [x / 600, 1 - y / 600];
  const translate = text => { const m = /translate\(\s*([-\d.]+)(?:px)?[ ,]+([-\d.]+)/.exec(text || ""); return m ? at(+m[1], +m[2]) : null; };
  const sourceOf = node => Object.keys(METHOD).find(s => node.classList.contains(s)) || "cf";
  const words = node => [...node.childNodes].map(n => n.textContent.trim()).filter(Boolean).join("  ");

  function read() {
    const all = s => [...map.querySelectorAll(s)];
    const terrain = all(".terrain").pop();
    const dots = terrain ? [...terrain.querySelectorAll("circle.known")].map(c => at(num(c, "cx"), num(c, "cy"))) : [];
    const axes = all("text").filter(t => !t.getAttribute("class") && !t.closest(".mark"));
    view = {
      dots,
      marks: all(".mark").map(n => ({ node: n, source: sourceOf(n), pos: translate(n.style.transform), text: n.textContent.trim(), sel: n.classList.contains("sel"), hot: n.classList.contains("hot") })).filter(m => m.pos),
      ghosts: all(".ghost").map(n => ({ node: n, source: sourceOf(n.firstElementChild || n), pos: translate(n.getAttribute("transform")) })).filter(m => m.pos),
      quads: all(".quad").map(n => { const x = num(n, "x"), y = num(n, "y"), w = num(n, "width"), h = num(n, "height"); return { node: n, x0: x / 600, x1: (x + w) / 600, y0: 1 - (y + h) / 600, y1: 1 - y / 600, off: n.classList.contains("off"), on: n.getAttribute("aria-pressed") === "true" }; }),
      roads: all(".road:not(.under)").map(p => { const length = p.getTotalLength(); return Array.from({ length: 33 }, (_, i) => { const q = p.getPointAtLength(length * i / 32); return at(q.x, q.y); }); }),
      towns: all(".town").map(c => at(num(c, "cx"), num(c, "cy"))),
      places: all(".place").map(t => ({ pos: at(num(t, "x"), num(t, "y")), align: t.getAttribute("text-anchor") === "end" ? "right" : "left", text: t.textContent })),
      regions: all("text.region").map(t => ({ right: t.getAttribute("text-anchor") === "end", top: num(t, "y") < 300, off: t.classList.contains("off"), text: words(t) })),
      refs: all("text.ref").map(t => ({ pos: at(num(t, "x"), num(t, "y")), text: t.textContent })),
      valence: axes.filter(t => !t.getAttribute("transform") && num(t, "y") > 600).map(t => t.textContent)[0] || "",
      energy: axes.filter(t => t.getAttribute("transform")).map(t => t.textContent)[0] || "",
      pickable: !!map.querySelector(".pickable") || map.classList.contains("pickable")
    };
    const now = view.marks.length && typeof window.compute === "function" ? window.compute().now : [];
    for (const m of view.marks) m.track = now[parseInt(m.text, 10) - 1] || null;
    const next = dots.length + ":" + dots.slice(0, 6).join() + dots.slice(-3).join();
    if (next !== signature) { signature = next; build(dots); born = performance.now(); }
    dirty = false;
  }

  // ---- The relief: the same Gaussian density of known tracks as the flat map (bandwidth 0.07), cut at the same levels.
  function build(dots) {
    const k = 1 / (2 * .07 * .07);
    let peak = 0;
    for (let j = 0; j <= N; j++) for (let i = 0; i <= N; i++) {
      let d = 0;
      for (const [v, e] of dots) d += Math.exp(-((v - i / N) ** 2 + (e - j / N) ** 2) * k);
      field[j * (N + 1) + i] = d; if (d > peak) peak = d;
    }
    for (let i = 0; i < field.length; i++) field[i] = peak ? field[i] / peak : 0;
    // Contours of each level: "edges" are the lines, "areas" are the closed outlines to fill. The outlines come from a
    // grid with one more ring of empty cells pressed onto the border, so that every one of them closes.
    const value = (i, j) => i < 0 || j < 0 || i > N || j > N ? 0 : field[j * (N + 1) + i], spot = i => Math.min(N, Math.max(0, i)) / N;
    geometry = LEVELS.map(level => {
      const areas = [], edges = [];
      for (let j = -1; j <= N; j++) for (let i = -1; i <= N; i++) {
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([x, y]) => [spot(x), spot(y), value(x, y)]), cuts = [];
        for (let q = 0; q < 4; q++) {
          const p = c[q], r = c[(q + 1) % 4];
          if ((p[2] >= level) !== (r[2] >= level)) { const f = (level - p[2]) / (r[2] - p[2]), side = q > 1 ? [i + (q === 3 ? 0 : .5), j + (q === 2 ? 1 : .5)] : [i + (q === 1 ? 1 : .5), j + (q === 0 ? 0 : .5)]; cuts.push([p[0] + f * (r[0] - p[0]), p[1] + f * (r[1] - p[1]), side.join()]); }
        }
        for (let q = 0; q + 1 < cuts.length; q += 2) { areas.push([cuts[q], cuts[q + 1]]); if (i >= 0 && j >= 0 && i < N && j < N) edges.push([cuts[q], cuts[q + 1]]); }
      }
      return { areas: chain(areas), edges: chain(edges) };
    });
  }
  // The short pieces of a contour joined end to end: one long line is much cheaper to draw than hundreds of pieces.
  function chain(pieces) {
    const key = p => p[2], ends = new Map(), used = new Set(), out = [];
    pieces.forEach((piece, i) => piece.forEach(p => { const k = key(p); ends.has(k) ? ends.get(k).push(i) : ends.set(k, [i]); }));
    const next = p => { const i = ends.get(key(p)).find(n => !used.has(n)); if (i === undefined) return null; used.add(i); const [a, b] = pieces[i]; return key(a) === key(p) ? b : a; };
    pieces.forEach((piece, i) => {
      if (used.has(i)) return;
      used.add(i);
      const points = [...piece];
      for (let p; (p = next(points[points.length - 1]));) points.push(p);
      for (let p; (p = next(points[0]));) points.unshift(p);
      out.push(points);
    });
    return out;
  }

  // ---- Projection: the square tilted away from the viewer and turned a little.
  const TILT = .62;
  let tilt = TILT, CT = Math.cos(TILT), ST = Math.sin(TILT);
  let cos = 1, sin = 0, size = 1, grown = 1, midX = 0, midY = 0, tall = 1;
  function project(x, y, h) {
    const X = x - .5, Y = y - .5, Xr = X * cos - Y * sin, Yr = X * sin + Y * cos, far = 3.4 / (3.4 + Yr * ST);
    return [midX + size * Xr * far, midY - size * tall * (Yr * CT + (h || 0) * ST) * far];
  }
  // Scale and centre. At rest the map fills its box. Once it is turned by hand it gets one size that fits at every
  // angle, so it turns like a solid body and does not swell or shrink on the way.
  let orbit = 0, fitted = {};
  function fit() {
    const key = [W, H, tilt, signature, view.marks.length > 0, view.regions.length, view.energy].join("|");
    if (fitted.key !== key) fitted = { key, rest: measure([-.11, 0, .11], true), free: orbit || manual ? measure([0, .4, .8, 1.2, 1.6, 2, 2.4, 2.8, 3.2, 3.6, 4, 4.4, 4.8, 5.2, 5.6, 6], false) : null };
    if (!fitted.free && (orbit || manual)) { fitted.key = ""; return fit(); }
    const { rest, free } = fitted, s = orbit * orbit * (3 - 2 * orbit);
    [size, tall, midX, midY] = free ? rest.map((x, i) => x + (free[i] - x) * s) : rest;
    if (zoomed !== 1) { midX = W / 2 + (midX - W / 2) * zoomed + panX; midY = H / 2 + (midY - H / 2) * zoomed + panY; size *= zoomed; }
  }
  // One step towards the wanted zoom. The map never leaves its box: at zoom 1 it is back in the middle.
  function approach() {
    const next = still() || Math.abs(wanted - zoomed) < .004 ? wanted : zoomed + (wanted - zoomed) * .22, k = next / zoomed, x = (focus ? focus[0] : W / 2) - W / 2, y = (focus ? focus[1] : H / 2) - H / 2;
    const hold = (v, side) => Math.max(-1, Math.min(1, v / Math.max(1e-6, side))) * side;
    panX = hold(x + (panX - x) * k, Math.max(0, next - 1) * W / 2); panY = hold(y + (panY - y) * k, Math.max(0, next - 1) * H / 2);
    zoomed = next; redraw = true;
  }
  function measure(angles, names) {
    const kept = [cos, sin, grown];
    size = 1; tall = 1; midX = 0; midY = 0; grown = 1;
    let left = Infinity, right = -Infinity, top = Infinity, bottom = -Infinity;
    const take = (x, y, h) => { const [a, b] = project(x, y, h); left = Math.min(left, a); right = Math.max(right, a); top = Math.min(top, b); bottom = Math.max(bottom, b); };
    for (const angle of angles) {
      cos = Math.cos(angle); sin = Math.sin(angle);
      for (let i = 0; i <= 10; i++) for (let j = 0; j <= 10; j++) take(i / 10, j / 10, topAt(i / 10, j / 10) + .07);
      if (!names) for (const [x, y] of [[0, 0], [1, 0], [1, 1], [0, 1]]) take(x, y);
      if (!names || angle) continue;
      for (const region of view.regions) take(region.right ? 1.06 : -.06, region.top ? 1.12 : -.08, region.top ? .1 : 0);
      take(.5, -.13); if (view.energy) take(-.1, .5);
    }
    [cos, sin, grown] = kept;
    const side = names ? 44 : 16, above = BODY && view.marks.length ? 54 : 30, below = 14, room = H - above - below;
    const wide = Math.max(1, Math.min((W - 2 * side) / (right - left), room / (bottom - top)));
    const high = Math.max(1, Math.min(1.5, room / (wide * (bottom - top)))); // a narrow box: use the height as well
    return [wide, high, W / 2 - wide * (left + right) / 2, (above + H - below) / 2 - wide * high * (top + bottom) / 2];
  }
  function topAt(v, e) {
    const x = Math.min(.9999, Math.max(0, v)) * N, y = Math.min(.9999, Math.max(0, e)) * N, i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j, a = j * (N + 1) + i;
    const d = field[a] * (1 - fx) * (1 - fy) + field[a + 1] * fx * (1 - fy) + field[a + N + 1] * (1 - fx) * fy + field[a + N + 2] * fx * fy;
    let steps = 0;
    while (steps < LEVELS.length && d >= LEVELS[steps]) steps++;
    return steps * LIFT * grown;
  }
  const on = ([v, e], lift) => project(v, e, topAt(v, e) + (lift || 0));
  const line = points => points.forEach((p, n) => n ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]));
  // The outline of a mood area, following the relief.
  function outline(q) {
    const points = [], corners = [[q.x0, q.y0], [q.x1, q.y0], [q.x1, q.y1], [q.x0, q.y1]];
    corners.forEach(([x, y], c) => { const [x2, y2] = corners[(c + 1) % 4]; for (let i = 0; i < 12; i++) points.push(on([x + (x2 - x) * i / 12, y + (y2 - y) * i / 12])); });
    return points;
  }
  function shape(source, x, y, r) {
    const corners = source === "taste" ? [[0, -1.22], [1.22, 0], [0, 1.22], [-1.22, 0]] : source === "content" ? [[-.92, -.92], [.92, -.92], [.92, .92], [-.92, .92]]
      : source === "repeat" ? [[-.58, -1], [.58, -1], [1.12, 0], [.58, 1], [-.58, 1], [-1.12, 0]] : null;
    g.beginPath();
    if (!corners) g.arc(x, y, r, 0, 2 * Math.PI);
    else { line(corners.map(([a, b]) => [x + a * r, y + b * r])); g.closePath(); }
  }
  function halo(text, x, y, color) { g.lineWidth = 4; g.lineJoin = "round"; g.strokeStyle = `rgba(${look.bg},.85)`; g.strokeText(text, x, y); g.fillStyle = color; g.fillText(text, x, y); }

  // A track as a small crystal, as in the track world: five arms (energy, popularity, tempo, danceability, valence),
  // a longer arm is a higher value; valence also gives the colour. A value that is not in the data has no arm.
  const WARMTH = { dark: [[107, 153, 230], [219, 212, 209], [255, 168, 77]], white: [[20, 84, 176], [92, 97, 112], [194, 87, 5]] };
  function warmth(v) {
    const set = WARMTH[look === LOOK.white ? "white" : "dark"], k = v < .5 ? v * 2 : v * 2 - 1, [a, b] = v < .5 ? [set[0], set[1]] : [set[1], set[2]];
    return a.map((x, i) => Math.round(x + (b[i] - x) * k));
  }
  // The selected or pointed star opens into one colour for each arm, in the order of ARMS. None is a method colour.
  // "ink" is the same colour, dark or light enough for text.
  const HUES = { white: [[214, 40, 57], [222, 170, 0], [0, 150, 170], [226, 72, 150], [104, 78, 62]], dark: [[255, 92, 105], [255, 214, 64], [64, 214, 232], [255, 122, 190], [214, 184, 160]] };
  const INK = { white: ["#b3202f", "#7a5c00", "#00697a", "#b0206f", "#5c4335"], dark: ["#ff8d96", "#ffd640", "#5fdcee", "#ff94cb", "#dcc0aa"] };
  const theme = () => look === LOOK.white ? "white" : "dark";
  function body(track, x, y, r, t, open) {
    const [R, G, B] = warmth(track.valence === null ? .5 : track.valence), ink = `${R},${G},${B}`, values = [track.energy, track.popularity, track.tempo ? track.tempo / 200 : null, track.danceability, track.valence];
    const beat = !still() && track.tempo ? 1 + .06 * Math.pow(.5 + .5 * Math.cos(2 * Math.PI * t * track.tempo / 60), 5) : 1, turn = Math.sin(t * .55 + x) * .45, c = Math.cos(turn), s = Math.sin(turn), rim = [];
    const at = (a, q, z) => [x + (Math.sin(a) * q * c + z * s) * r * beat, y - Math.cos(a) * q * r * beat];
    values.forEach((v, i) => { const a = i / 5 * 2 * Math.PI; rim.push(at(a, v === null || v === undefined ? .3 : .34 + .86 * Math.min(1, Math.max(0, v)), 0), at(a + Math.PI / 5, .34, 0)); });
    const front = at(0, 0, .5);
    g.lineJoin = "round"; g.lineWidth = r > 16 ? 1.2 : 1;
    const ground = look.bg.split(",").map(Number), tone = (c, k) => c.map((x, i) => ground[i] + (x - ground[i]) * k);
    rim.forEach((p, i) => { // each face in one colour, then all lines together
      const q = rim[(i + 1) % 10];
      g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(q[0], q[1]); g.lineTo(front[0], front[1]);
      const plain = tone([R, G, B], [.72, .3, .5, .22, .6, .26, .42, .2, .66, .34][i]), arm = tone(HUES[theme()][Math.floor((i + 1) / 2) % 5], i % 2 ? .62 : .98);
      g.fillStyle = `rgb(${plain.map((c, k) => Math.round(c + (arm[k] - c) * open))})`; g.fill();
    });
    g.beginPath(); line([...rim, rim[0]]); for (const p of rim) { g.moveTo(p[0], p[1]); g.lineTo(front[0], front[1]); }
    g.strokeStyle = open > .5 ? look === LOOK.white ? "rgba(30,40,60,.8)" : "rgba(13,15,18,.85)" : `rgba(${ink},.95)`; g.stroke();
  }
  // The arms by name and value, written around the selected or pointed star once the map is zoomed in.
  const say = (en, tr) => { const i18n = window.DemoFx && window.DemoFx.i18n; return i18n && i18n.lang === "tr" ? tr : en; };
  const ARMS = [["energy", "Energy", "Enerji"], ["popularity", "Popularity", "Popülerlik"], ["tempo", "Tempo", "Tempo"], ["danceability", "Danceability", "Dans"], ["valence", "Valence", "Valans"]];
  function armNames(track, x, y, r) {
    g.textBaseline = "middle"; g.textAlign = "center"; g.font = "700 15px Bahnschrift, sans-serif";
    halo(track.title, x, y + r * 1.2 + 24, look.label);
    g.font = "600 13px Bahnschrift, sans-serif";
    ARMS.forEach(([field, en, tr], i) => {
      const v = track[field], a = i / 5 * 2 * Math.PI, far = r * 1.2 + 9, none = v === null || v === undefined;
      const text = `${say(en, tr)} ${none ? say("unknown", "bilinmiyor") : field === "tempo" ? Math.round(v) + " BPM" : v.toFixed(2)}`;
      g.textAlign = i === 0 ? "left" : i < 3 ? "left" : "right";
      halo(text, x + Math.sin(a) * far + (i === 0 ? r * .55 : 0), y - Math.cos(a) * far * (i === 0 ? .8 : 1), INK[theme()][i]);
    });
  }
  const BODY = config.track_world !== false; // off: plain numbered marks
  function draw(now) {
    if (!view) return;
    const moving = !still(), t = now / 1000, age = moving ? (now - born) / 1000 : 99;
    grown = Math.min(1, age / 1.2);
    cos = Math.cos(yaw); sin = Math.sin(yaw); CT = Math.cos(tilt); ST = Math.sin(tilt); fit();
    g.clearRect(0, 0, W, H);

    // light from the projector under the map
    const [bx, by] = project(.5, .5, -.2), glow = g.createRadialGradient(bx, by, 4, bx, by, W * .42);
    glow.addColorStop(0, `rgba(${look.beam},.28)`); glow.addColorStop(1, `rgba(${look.beam},0)`);
    g.save(); g.translate(bx, by); g.scale(1, .36); g.translate(-bx, -by); g.fillStyle = glow; g.fillRect(bx - W, by - W, 2 * W, 2 * W); g.restore();
    g.strokeStyle = look.grid; g.lineWidth = 1;
    if (config.map_grid !== false) for (let i = 0; i <= 5; i++) { g.beginPath(); line([project(i / 5, 0), project(i / 5, 1)]); g.stroke(); g.beginPath(); line([project(0, i / 5), project(1, i / 5)]); g.stroke(); }
    g.strokeStyle = look.edge; g.shadowColor = look.edge; g.shadowBlur = look.glow; g.lineWidth = 1.6;
    g.beginPath(); line([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]].map(([x, y]) => project(x, y))); g.stroke();
    g.setLineDash([7, 6]); g.beginPath(); line([project(.5, 0), project(.5, 1)]); g.stroke(); g.beginPath(); line([project(0, .5), project(1, .5)]); g.stroke(); g.setLineDash([]); g.shadowBlur = 0;

    // the relief, with a band of brighter light that climbs it now and then
    const scan = moving ? (t * 3.2) % 18 : -9;
    g.globalCompositeOperation = look.blend;
    geometry.forEach(({ areas, edges }, l) => {
      const h = (l + 1) * LIFT * grown, bright = Math.max(0, 1 - Math.abs(scan - l) / 1.3), color = look.line[l];
      g.beginPath(); // no closePath: fill() closes each piece itself, and the call is very slow on a path of many pieces
      for (const poly of areas) poly.forEach(([x, y], n) => { const p = project(x, y, h); n ? g.lineTo(p[0], p[1]) : g.moveTo(p[0], p[1]); });
      g.globalAlpha = look.fill + bright * .1; g.fillStyle = color; g.fill("evenodd");
      g.beginPath();
      for (const points of edges) line(points.map(([x, y]) => project(x, y, h)));
      // the glow is one wide, faint stroke: a blurred shadow on every level is too slow for a smooth turn
      const thin = 1.4 + bright * 1.5; g.strokeStyle = color; g.lineJoin = "round";
      g.globalAlpha = .16; g.lineWidth = thin + look.glow * .55 + bright * 5; g.stroke();
      g.globalAlpha = .75 + bright * .25; g.lineWidth = thin; g.stroke();
    });
    g.globalCompositeOperation = "source-over"; g.globalAlpha = 1;

    // one point for each known track
    g.fillStyle = look.dot;
    const groups = moving ? 6 : 1; // the dots twinkle in six groups, each drawn in one go
    for (let k = 0; k < groups; k++) {
      g.globalAlpha = moving ? .6 + .3 * Math.sin(t * 2 + k * 2 * Math.PI / groups) : .85; g.beginPath();
      for (let i = k; i < view.dots.length; i += groups) { const [x, y] = on(view.dots[i]); g.moveTo(x + 2, y); g.arc(x, y, 2, 0, 2 * Math.PI); }
      g.fill();
    }
    g.globalAlpha = 1;

    // mood areas: the ones not chosen are veiled, the chosen or focused one gets a bright outline
    for (const q of view.quads) {
      if (q.off) { g.beginPath(); line(outline(q)); g.closePath(); g.fillStyle = `rgba(${look.bg},.62)`; g.fill(); }
    }
    for (const q of view.quads) if (q.on || document.activeElement === q.node) { g.beginPath(); line(outline(q)); g.closePath(); g.strokeStyle = look.edge; g.lineWidth = 3; g.shadowColor = look.edge; g.shadowBlur = 16; g.stroke(); g.shadowBlur = 0; }

    // lines from the selected track to the known tracks behind it
    for (const road of view.roads) {
      const from = topAt(...road[0]) + .07, to = topAt(...road[road.length - 1]), last = road.length - 1;
      const points = road.map(([v, e], i) => project(v, e, from + (to - from) * i / last + .1 * Math.sin(Math.PI * i / last)));
      g.beginPath(); line(points); g.strokeStyle = `rgba(${look.bg},.8)`; g.lineWidth = 5; g.stroke();
      g.beginPath(); line(points); g.strokeStyle = look.label; g.lineWidth = 2; g.setLineDash([6, 6]); g.lineDashOffset = moving ? t * 24 : 0; g.stroke(); g.setLineDash([]);
    }
    for (const town of view.towns) { const [x, y] = on(town); g.beginPath(); g.arc(x, y, 5.5, 0, 2 * Math.PI); g.fillStyle = `rgb(${look.bg})`; g.fill(); g.lineWidth = 2.2; g.strokeStyle = look.label; g.stroke(); }

    // numbered marks: placed as on the flat map, nudged apart where the tilt would stack them
    const near = Math.min(2.8, Math.max(1, zoomed) ** .8); // stars grow with the zoom, so that their arms can be read
    const hitsNow = [], marks = view.marks.map((m, i) => {
      let was = moved.get(m.node);
      if (!was) moved.set(m.node, was = { v: m.pos[0], e: m.pos[1], since: now });
      const step = moving ? .16 : 1;
      was.v += (m.pos[0] - was.v) * step; was.e += (m.pos[1] - was.e) * step;
      const order = (parseInt(m.text, 10) || i + 1) - 1, fresh = was.since - born < 600;
      const seen = !moving ? 9 : fresh ? (now - born) / 1000 - 1.2 - order * .22 : (now - was.since) / 1000;
      const base = on([was.v, was.e]), tip = on([was.v, was.e], .07);
      return { ...m, was, tip, base, x: tip[0], y: tip[1], r: m.sel ? 15.5 : m.hot ? 14 : 12, room: BODY && m.track ? (m.sel ? 25 : 19) * near : 0, seen };
    });
    for (let pass = 0; pass < 12; pass++) for (let a = 0; a < marks.length; a++) for (let b = a + 1; b < marks.length; b++) {
      const p = marks[a], q = marks[b];
      const flat = p.room && q.room ? .66 : 1; // a body with its number is taller than wide
      let dx = q.x - p.x, dy = (q.y - p.y) * flat, d = Math.hypot(dx, dy);
      const gap = p.room || q.room ? (p.room || p.r) + (q.room || q.r) : p.r + q.r + 1;
      if (d >= gap) continue;
      if (d < .01) { dx = 1; dy = 0; d = 1; }
      const push = (gap - d) / 2;
      p.x -= dx / d * push; p.y -= dy / d * push / flat; q.x += dx / d * push; q.y += dy / d * push / flat;
      if (zoomed <= 1) for (const m of [p, q]) if (m.room) m.y = Math.max(m.sel ? 58 : 42, m.y); // the number stays inside the canvas
    }
    for (const m of marks) { // the nudge follows slowly, so marks that pass each other while the map turns do not jump
      const w = m.was, k = moving && w.dx !== undefined ? .2 : 1, dx = m.x - m.tip[0], dy = m.y - m.tip[1];
      w.dx = k === 1 ? dx : w.dx + (dx - w.dx) * k; w.dy = k === 1 ? dy : w.dy + (dy - w.dy) * k;
      m.x = m.tip[0] + w.dx; m.y = m.tip[1] + w.dy;
    }
    let named = null;
    for (const m of marks.sort((a, b) => a.sel - b.sel || a.base[1] - b.base[1])) { // the nearer one in front
      if (m.seen < 0) continue;
      const color = METHOD[m.source], beam = g.createLinearGradient(m.base[0], m.base[1], m.x, m.y);
      beam.addColorStop(0, color + "00"); beam.addColorStop(1, color);
      g.beginPath(); line([m.base, [m.x, m.y]]); g.strokeStyle = beam; g.lineWidth = 3; g.stroke();
      if (m.seen < 1) { g.beginPath(); g.arc(m.x, m.y, 12 + m.seen * 30, 0, 2 * Math.PI); g.globalAlpha = 1 - m.seen; g.strokeStyle = color; g.lineWidth = 2.2; g.stroke(); g.globalAlpha = 1; }
      const grownUp = Math.min(1, m.seen / .25), r = m.r * grownUp * (m.room ? .8 : 1);
      if (m.room) { // the body floats where the mark was, and carries its number on top
        const big = (m.sel ? 23 : m.hot ? 18 : 16) * grownUp * near;
        const goal = m.sel || m.hot ? 1 : 0;
        m.was.open = !moving || m.was.open === undefined ? goal : m.was.open + (goal - m.was.open) * .16;
        body(m.track, m.x, m.y, big, moving ? t : 0, m.was.open);
        hitsNow.push({ node: m.node, x: m.x, y: m.y, r: big + 2 });
        if (zoomed > 1.45 && (m.hot || (m.sel && !marks.some(o => o.hot)))) named = [m.track, m.x, m.y, big];
        m.y -= big * 1.1 + r - 1;
      }
      if (m.sel) { shape(m.source, m.x, m.y, r + 5.5); g.strokeStyle = look.label; g.lineWidth = 2.4; g.stroke(); }
      shape(m.source, m.x, m.y, r); g.shadowColor = color; g.shadowBlur = m.sel || m.hot ? 24 : 12; g.fillStyle = color; g.fill(); g.shadowBlur = 0; g.strokeStyle = "#ffffff"; g.lineWidth = 1.8; g.stroke();
      g.fillStyle = "#ffffff"; g.font = `700 ${m.room && !m.sel ? 11 : 12}px Bahnschrift, sans-serif`; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(m.text, m.x, m.y + .5);
      hitsNow.push({ node: m.node, x: m.x, y: m.y, r: m.room ? r + 2 : m.r + 4 });
    }
    for (const ghost of view.ghosts) {
      const [x, y] = on(ghost.pos, .03);
      shape(ghost.source, x, y, 9); g.fillStyle = `rgba(${look.bg},.7)`; g.fill(); g.setLineDash([3, 3]); g.strokeStyle = look.label; g.lineWidth = 1.6; g.stroke(); g.setLineDash([]);
      hitsNow.push({ node: ghost.node, x, y, r: 12 });
    }
    if (named) armNames(...named);
    document.documentElement.classList.toggle("fx-arms", !!named && marks.some(m => m.hot)); // the names replace the tooltip
    hits = hitsNow;

    // words: song names on the lines, grid references, mood areas and axes
    g.textBaseline = "alphabetic";
    g.font = "600 13px Bahnschrift, sans-serif";
    for (const place of view.places) { const [x, y] = on(place.pos, .02); g.textAlign = place.align; halo(place.text, x, y, look.label); }
    g.font = "11px Bahnschrift, sans-serif"; g.textAlign = "center"; g.fillStyle = look.soft;
    for (const ref of config.map_grid === false ? [] : view.refs) {
      const top = ref.pos[1] > .9 && /[A-E]/.test(ref.text);
      const [x, y] = top ? project(ref.pos[0] + .085, 1.035) : project(-.03, ref.pos[1]);
      g.fillText(ref.text, x, y);
    }
    const font = Math.max(14, Math.round(size / Math.max(1, zoomed) * .034));
    const within = (value, low, high) => Math.min(high, Math.max(low, value));
    for (const region of view.regions) {
      g.font = `italic 600 ${font}px "Sitka Text", Constantia, Georgia, serif`; g.textAlign = "center";
      const [x, y] = project(region.right ? 1.06 : -.06, region.top ? 1.12 : -.08, region.top ? .1 : 0), half = g.measureText(region.text).width / 2 + 8;
      g.globalAlpha = region.off ? .55 : 1; halo(region.text, within(x, half, W - half), within(y, font + 4, H - 8), look.label); g.globalAlpha = 1;
    }
    g.font = "13px Bahnschrift, sans-serif"; g.textAlign = "center";
    const along = (text, from, to) => { // written along one edge of the map, never upside down
      const a = project(...from), b = project(...to);
      let angle = Math.atan2(b[1] - a[1], b[0] - a[0]);
      if (angle > Math.PI / 2 + .01) angle -= Math.PI; else if (angle < -Math.PI / 2 - .01) angle += Math.PI;
      g.save(); g.translate(within((a[0] + b[0]) / 2, 12, W - 12), within((a[1] + b[1]) / 2, 14, H - 8)); g.rotate(angle); halo(text, 0, 4, look.soft); g.restore();
    };
    if (zoomed < 1.2) along(view.valence, [0, -.13], [1, -.13]); // zoomed in, the edges are outside the picture
    if (view.energy && zoomed < 1.2) along(view.energy, [-.1, 0], [-.1, 1]);
    // faint scan lines, the hologram texture
    g.fillStyle = `rgba(${look.beam},.045)`;
    g.globalCompositeOperation = "source-atop";
    g.beginPath(); for (let y = moving ? (t * 18) % 4 : 0; y < H; y += 4) g.rect(0, y, W, 1);
    g.fill();
    g.globalCompositeOperation = "source-over";
  }

  function place() {
    const box = map.parentElement, width = box.clientWidth, height = map.getBoundingClientRect().height, ratio = window.devicePixelRatio || 1;
    canvas.style.left = "0px"; canvas.style.top = map.offsetTop + "px"; canvas.style.width = width + "px"; canvas.style.height = height + "px";
    if (width === W && height === H && canvas.width === Math.round(width * ratio)) return;
    W = width; H = height; canvas.width = Math.round(W * ratio); canvas.height = Math.round(H * ratio);
    g.setTransform(ratio, 0, 0, ratio, 0, 0);
  }

  // ---- Pointing and clicking are passed to the matching SVG element, so the page does what it always did.
  function inside(point, polygon) {
    let found = false;
    for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
      const [x, y] = polygon[i], [x2, y2] = polygon[j];
      if ((y > point[1]) !== (y2 > point[1]) && point[0] < (x2 - x) * (point[1] - y) / (y2 - y) + x) found = !found;
    }
    return found;
  }
  function under(event) {
    const box = canvas.getBoundingClientRect(), x = event.clientX - box.left, y = event.clientY - box.top;
    for (let i = hits.length - 1; i >= 0; i--) if (Math.hypot(hits[i].x - x, hits[i].y - y) <= hits[i].r) return { node: hits[i].node, mark: true };
    const quad = view && view.quads.find(q => inside([x, y], outline(q)));
    return quad ? { node: quad.node, mark: false } : null;
  }
  const pointer = (node, type, event) => node.dispatchEvent(new PointerEvent(type, { clientX: event.clientX, clientY: event.clientY }));
  canvas.style.touchAction = "none";
  canvas.addEventListener("pointerdown", event => {
    if (event.button) return;
    drag = { x: event.clientX, y: event.clientY, yaw, tilt }; dragged = false;
    try { canvas.setPointerCapture(event.pointerId); } catch (e) { /* no such pointer */ }
  });
  const release = () => { drag = null; };
  canvas.addEventListener("pointerup", release);
  canvas.addEventListener("pointercancel", release);
  let picked = null; // the number under the first click; that click redraws the list, so the mark may move before the second
  canvas.addEventListener("dblclick", event => {
    const world = window.DemoFx && window.DemoFx.track;
    if (picked && world) world.enter(picked - 1, event.clientX, event.clientY); else reset();
  });
  canvas.addEventListener("pointermove", event => {
    if (drag) {
      const dx = event.clientX - drag.x, dy = event.clientY - drag.y;
      if (!dragged && Math.hypot(dx, dy) < 5) return;
      dragged = manual = true;
      userYaw = yaw = drag.yaw + dx * .008;
      tilt = Math.min(1.15, Math.max(.3, drag.tilt + dy * .005));
      canvas.style.cursor = "grabbing"; redraw = true; // only the angle changed: nothing to read again
      return;
    }
    const found = under(event), node = found && found.node;
    if (node !== (over && over.node)) {
      if (over) pointer(over.node, "pointerleave", event);
      if (node) pointer(node, "pointerenter", event);
      over = found;
    }
    if (node) pointer(node, "pointermove", event);
    canvas.style.cursor = found && (found.mark || view.pickable) ? "pointer" : "grab";
    redraw = true;
  });
  canvas.addEventListener("pointerleave", event => { if (over) pointer(over.node, "pointerleave", event); over = null; dirty = true; });
  canvas.addEventListener("click", event => { if (dragged) { dragged = false; return; }
    if (event.detail === 2 && picked) return; // the second half of a double click on a track
    const found = under(event), mark = found && view.marks.find(m => m.node === found.node);
    picked = mark ? parseInt(mark.text, 10) : null;
    if (found) found.node.dispatchEvent(new MouseEvent("click", { bubbles: true })); });

  // The wheel zooms towards the pointer. At the first size, turning it back scrolls the page as usual.
  canvas.addEventListener("wheel", event => {
    if (event.ctrlKey || (event.deltaY > 0 && wanted <= 1)) return;
    event.preventDefault();
    const box = canvas.getBoundingClientRect(), by = event.deltaY * (event.deltaMode === 1 ? 33 : event.deltaMode === 2 ? 400 : 1);
    focus = [event.clientX - box.left, event.clientY - box.top];
    wanted = Math.min(MOST, Math.max(1, wanted * Math.exp(-Math.max(-150, Math.min(150, by)) * .0018)));
  }, { passive: false });
  const MOST = 5;
  const reset = () => { manual = false; wanted = 1; focus = null; tilt = TILT; phase = 0; yaw = Math.atan2(Math.sin(yaw), Math.cos(yaw)); dirty = true; };
  function frame(now) {
    if (canvas.hidden || document.documentElement.classList.contains("fx-in-track")) { last = now; requestAnimationFrame(frame); return; }
    const pointed = canvas.matches(":hover");
    if (!still() && !pointed) phase += Math.min(100, now - last); // the map holds still while it is being pointed at
    const step = Math.min(100, now - last);
    last = now;
    const target = manual ? userYaw : still() ? 0 : Math.sin(phase / 3200) * .11;
    yaw += (target - yaw) * (still() ? 1 : .08);
    if (zoomed !== wanted) approach();
    const goal = manual ? 1 : 0;
    if (orbit !== goal) { orbit = still() ? goal : goal ? Math.min(1, orbit + step / 350) : Math.max(0, orbit - step / 350); redraw = true; }
    const changed = dirty || redraw;
    redraw = false;
    if (dirty) { place(); read(); }
    look = LOOK[document.documentElement.dataset.theme === "white" ? "white" : "dark"];
    if (changed || !still()) draw(now);
    requestAnimationFrame(frame);
  }

  // ---- Under the map: flat or 3D, zoom, and the first view again
  if (config.track_world) {
    const i18n = window.DemoFx && window.DemoFx.i18n, L = (en, tr) => i18n && i18n.lang === "tr" ? tr : en, bar = document.createElement("div"), buttons = {};
    const add = (id, text, act, label) => { const b = document.createElement("button"); b.type = "button"; b.textContent = text; b.onclick = act; if (label) b.setAttribute("aria-label", label); bar.append(b); buttons[id] = b; };
    const set = deep => {
      document.documentElement.classList.toggle("fx-holo", deep); canvas.hidden = !deep; dirty = true;
      buttons.flat.setAttribute("aria-pressed", String(!deep)); buttons.deep.setAttribute("aria-pressed", String(deep));
      for (const id of ["out", "in", "reset"]) buttons[id].disabled = !deep;
    };
    const zoom = k => { focus = null; wanted = Math.min(MOST, Math.max(.7, wanted * k)); if (Math.abs(wanted - 1) < .02) wanted = 1; };
    bar.className = "fx-map-bar"; bar.setAttribute("translate", "no");
    add("flat", L("2D map", "2B harita"), () => set(false)); add("deep", L("3D", "3B"), () => set(true));
    add("out", "−", () => zoom(1 / 1.2), L("Zoom out", "Uzaklaş")); add("in", "+", () => zoom(1.2), L("Zoom in", "Yakınlaş"));
    add("reset", L("Reset view", "Görünümü sıfırla"), reset);
    canvas.after(bar);
    if (BODY && document.getElementById("rows")) { // what a star says, next to the map's own notes
      const key = document.createElement("p"), warm = v => { look = LOOK[document.documentElement.dataset.theme === "white" ? "white" : "dark"]; return `rgb(${warmth(v)})`; };
      const part = text => { const n = document.createElement("span"); n.textContent = text; key.append(n); return n; }, ramp = document.createElement("i");
      key.className = "fx-star-key"; key.setAttribute("translate", "no");
      const arms = part(L("Arms of the selected star, longer is higher:", "Seçili yıldızın kolları, uzun kol yüksek değer:")), dots = [];
      [["energy", "enerji"], ["popularity", "popülerlik"], ["tempo", "tempo"], ["danceability", "dans"], ["valence", "valans"]].forEach(([en, tr], i) => { const dot = document.createElement("b"); dots.push(dot); arms.append(dot, L(en, tr)); });
      const tone = part(L("Other stars: sad", "Diğer yıldızlar: üzgün")); tone.append(ramp, L("happy", "mutlu"));
      const paint = () => { ramp.style.background = `linear-gradient(90deg, ${warm(0)}, ${warm(.5)}, ${warm(1)})`; dots.forEach((d, i) => { d.style.background = `rgb(${HUES[theme()][i]})`; }); };
      paint(); new MutationObserver(paint).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
      const notes = document.querySelector(".margin"); if (notes) notes.append(key);
      style.textContent += " .sheet .margin { width: 100% !important; } html.fx-arms .bubble { display: none; } .fx-star-key { display: none; flex-wrap: wrap; gap: 0 .9rem; } .fx-holo .fx-star-key { display: flex; } .fx-star-key i { display: inline-block; width: 3.4rem; height: .55rem; margin: 0 .4rem; border-radius: 3px; } .fx-star-key b { display: inline-block; width: .62rem; height: .62rem; margin: 0 .3rem 0 .6rem; border-radius: 2px; }";
    }
    set(true);
    style.textContent += ` .map, .margin { width: min(100%, calc((100vh - ${BODY && document.getElementById("rows") ? 10.4 : 8.7}rem) * .976)) !important; } .fx-holo-canvas[hidden] { display: none; }` +
      " .fx-map-bar { display: flex; justify-content: center; gap: .35rem; height: 1.8rem; margin-top: .2rem; } .fx-map-bar button { padding: .1rem .8rem; border-radius: 999px; font-size: .84rem; }" +
      " .fx-map-bar button[aria-pressed=true] { background: var(--text); border-color: var(--text); color: var(--bg); } .fx-map-bar button:disabled { opacity: .4; }";
  }

  const touch = () => { dirty = true; };
  new MutationObserver(touch).observe(map, { subtree: true, childList: true, attributes: true, characterData: true });
  new MutationObserver(touch).observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });
  new ResizeObserver(touch).observe(map);
  map.addEventListener("focusin", touch);
  map.addEventListener("focusout", touch);
  addEventListener("resize", touch);
  requestAnimationFrame(frame);
  (window.DemoFx = window.DemoFx || {}).holo = { canvas, render() { place(); read(); look = LOOK[document.documentElement.dataset.theme === "white" ? "white" : "dark"]; born = -1e9; yaw = manual ? userYaw : 0; draw(performance.now()); } };
})();
