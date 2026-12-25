// One continuous world behind every scene, drawn on two 2D canvases, no WebGL needed:
//   land   a relief model of stacked map layers, built from the songs of a real listener (west to east: sad to happy, south to north: calm to energetic)
//   dots   3,421 dots, one for each play of a real listener, which take a new shape in every scene
//   routes four lines, one for each recommendation method, which bend from one scene to the next
// Rule of light: night is the listener's world, day (paper) is evidence.
"use strict";
const PAL = {
  night: { bg: "#10302d", ink: "#f4eddb", dim: "#a8c0b3", cf: "#74b3ff", taste: "#f2a54e", content: "#63d39c", repeat: "#c7a1f7", stone: "#4f716a", sand: "#e3c98f" },
  day: { bg: "#f3eddd", ink: "#12322f", dim: "#4a625b", cf: "#1f5fc4", taste: "#b9540a", content: "#1b7747", repeat: "#7a3fc0", stone: "#a9b7a7", sand: "#a8792f" }
};
const rgb = c => [1, 3, 5].map(i => parseInt(c.slice(i, i + 2), 16)), css = q => `rgb(${q.map(v => v | 0).join()})`, mixc = (a, b, p) => a.map((v, i) => lerp(v, b[i], p));
const N = DATA.listeners.repeat_heavy.plays, GOLD = Math.PI * (3 - Math.sqrt(5));
// Every play sits around the real mood of its song.
const PLAYS = (() => { const r = rng(5), o = []; DATA.listeners.repeat_heavy.history.forEach(([v, e], s1) => { for (let k = 0; k < DATA.plays[s1]; k++) { const q = .0036 * Math.sqrt(k), a = k * GOLD + r(); o.push([v + Math.cos(a) * q, e + Math.sin(a) * q]); } }); return o; })();

function world(host) {
  const ground = canvas(host), top = canvas(host); let g = top; const G = 84, A = -.3, B = 1.3, sp = (B - A) / (G - 1), LV = 19, w = {};
  const HOME = { cx: 1310, cy: 610, S: 900, p: .6, H: 300, yaw: -.28, sway: .05, sea: .08, alpha: 0, ghost: 0, axes: 0, day: 0 };
  const kde = (pts, q) => { const o = new Float32Array(G * G); let m = 0; for (let j = 0; j < G; j++) for (let i = 0; i < G; i++) { let a = 0; for (const p of pts) { const d = ((A + i * sp - p[0]) ** 2 + (A + j * sp - p[1]) ** 2) / (2 * q * q); if (d < 9) a += Math.exp(-d); } o[j * G + i] = a; m = Math.max(m, a); } return o.map(v => v / m); };
  const cache = {}, field = k => cache[k] || (cache[k] = kde(DATA.listeners[k].history, DATA.listeners[k].history.length > 200 ? .062 : .078));
  // Closed outlines of the field at every level (marching squares).
  const CASES = [[], [[3, 0]], [[0, 1]], [[3, 1]], [[1, 2]], [[3, 0], [1, 2]], [[0, 2]], [[3, 2]], [[2, 3]], [[2, 0]], [[0, 1], [2, 3]], [[2, 1]], [[1, 3]], [[1, 0]], [[0, 3]], []];
  const outlines = (f, levels) => {
    const next = levels.map(() => new Map()), at = levels.map(() => new Map());
    for (let j = 0; j < G - 1; j++) for (let i = 0; i < G - 1; i++) {
      const n = j * G + i, a = f[n], b = f[n + 1], c = f[n + G + 1], d = f[n + G], lo = Math.min(a, b, c, d), hi = Math.max(a, b, c, d); if (hi < levels[0]) continue;
      for (let l = 0; l < levels.length && levels[l] < hi; l++) { const z = levels[l]; if (z <= lo) continue; const x = A + i * sp, y = A + j * sp;
        const edge = e => { const id = e === 0 ? n : e === 2 ? n + G : e === 3 ? G * G + n : G * G + n + 1; if (!at[l].has(id)) at[l].set(id, e === 0 ? [x + sp * (z - a) / (b - a), y] : e === 2 ? [x + sp * (z - d) / (c - d), y + sp] : e === 3 ? [x, y + sp * (z - a) / (d - a)] : [x + sp, y + sp * (z - b) / (c - b)]); return id; };
        for (const [p, q] of CASES[(a > z) | (b > z) << 1 | (c > z) << 2 | (d > z) << 3]) next[l].set(edge(p), edge(q)); } }
    return levels.map((_, l) => { const out = [], m = next[l]; while (m.size) { const s0 = m.keys().next().value, loop = []; let k = s0; while (m.has(k)) { loop.push(at[l].get(k)); const q = m.get(k); m.delete(k); k = q; } if (loop.length > 3) out.push(loop); } return out; });
  };
  const levelsOf = sea => [sea * .35, sea * .65, ...range(LV).map(k => sea + (1 - sea) * k / LV)];
  let fFrom = null, fTo = null, name = null, lines = null, linesKey = "", V0 = { ...HOME }, V1 = { ...HOME }, V = { ...HOME }, t0 = -1e9, dur = 1, dirty = true, flags = [], spin = null, flying = false, swing = 0, swungAt = 0;
  const cur = new Float32Array(G * G);
  const proj = (Q, u, v, z = 0) => { const x = u - .5, y = .5 - v, co = Math.cos(Q.ang ?? Q.yaw), si = Math.sin(Q.ang ?? Q.yaw); return [Q.cx + (x * co - y * si) * Q.S, Q.cy + (x * si + y * co) * Q.S * Q.p - z * Q.H]; };
  const zAt = (f, sea, u, v) => { if (!f) return 0; const x = clamp((u - A) / sp, 0, G - 1.001), y = clamp((v - A) / sp, 0, G - 1.001), i = x | 0, j = y | 0, a = x - i, b = y - j, n = j * G + i; return Math.max(0, (f[n] * (1 - a) + f[n + 1] * a) * (1 - b) + (f[n + G] * (1 - a) + f[n + G + 1] * a) * b - sea); };
  w.at = (u, v) => proj({ ...V1, ang: V1.yaw }, u, v, zAt(fTo, V1.sea, u, v));

  // ---- dots
  const r0 = rng(11), sprite = {}, P = range(N).map(() => { const x = r0() * 1920, y = r0() * 1010; return { a: [x, y, 0], b: [x, y, 0], x, y, c: PAL.night.ink, d: PAL.night.ink, fr: 1.8, tr: 1.8, fa: .5, ta: .5, r: 1.8, o: .5, t0: -1e9, dur: 1, k: r0(), arc: (r0() - .5) * .5 }; });
  const spr = c => sprite[c] || (sprite[c] = (() => { const e = h("canvas", { width: 32, height: 32 }), q = e.getContext("2d"); q.fillStyle = c; q.arc(16, 16, 14.5, 0, 7); q.fill(); return e; })());
  // In flight a dot is two small rectangles, which look round at this size and are far cheaper than 3,421 circles. Landed dots are true circles.
  const drawDots = t => { let busy = false; const fast = P.some(p => t < p.t0 + p.dur && (p.ta || p.o)); for (const p of P) { const u = clamp((t - p.t0) / p.dur); if (u < 1) busy = true; if (p.ta === 0 && u >= 1) { p.o = 0; continue; } const e = curve.inout(u), to = p.b[2] ? proj(V, p.b[0], p.b[1], zAt(cur, V.sea, p.b[0], p.b[1])) : p.b, dx = to[0] - p.a[0], dy = to[1] - p.a[1], q = Math.sin(Math.PI * e) * p.arc; p.x = p.a[0] + dx * e - dy * q; p.y = p.a[1] + dy * e + dx * q; if (spin && p.b[3]) { const a = .3 * Math.max(0, t - spin.t0) / 1000 * e, X = p.x - spin.x, Y = p.y - spin.y; p.x = spin.x + X * Math.cos(a) - Y * Math.sin(a); p.y = spin.y + X * Math.sin(a) + Y * Math.cos(a); } p.r = lerp(p.fr, p.tr, e); p.o = lerp(p.fa, p.ta, e); if (p.o < .02) continue; g.globalAlpha = p.o; if (fast) { const c = u > .5 ? p.d : p.c, z = p.r, n = z * .62; if (g.fillStyle !== c) g.fillStyle = c; g.fillRect(p.x - z, p.y - n, z * 2, n * 2); g.fillRect(p.x - n, p.y - z, n * 2, z * 2); continue; } const z = p.r * 1.1; g.drawImage(spr(u > .5 ? p.d : p.c), p.x - z, p.y - z, z * 2, z * 2); } g.globalAlpha = 1; return busy; };
  const aim = (p, q, now, instant, d, delay) => { p.a = [p.x, p.y]; p.fr = p.r; p.fa = p.o; p.c = p.d; if (q) { p.b = [q[0], q[1], q[5] === "land", q[5] === "spin"]; p.d = q[2]; p.tr = q[3] || 3; p.ta = q[4] ?? 1; } else { p.b = [p.x, p.y]; p.ta = 0; p.tr = p.r; } if (instant || calm) { p.t0 = -1e9; p.dur = 1; } else { p.t0 = now + delay + p.k * d * .4; p.dur = d * (.6 + p.k * .35); } };
  w.part = (pairs, instant, d = 700) => { const now = performance.now(); pairs.forEach(([i, q]) => aim(P[i], q, now, instant, d, 0)); dirty = true; if (instant) frame(now, true); };

  // ---- routes: polylines with rounded corners, all padded to the same number of points so that they can bend into each other
  const M = 14, pad = pts => pts.length >= M ? pts.slice(0, M) : [...pts, ...Array(M - pts.length).fill(pts.at(-1))];
  const R = SOURCES.map(k => ({ k, from: pad([[0, 0]]), to: pad([[0, 0]]), pts: pad([[0, 0]]), a: 0, fa: 0, ta: 0, w: 14, fw: 14, tw: 14, q: 1, grow: false, rad: 46, t0: -1e9, dur: 1 }));
  const clean = pts => pts.filter((p, i) => !i || Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) > 1.5);
  const trace = (pts, rad) => { const p = clean(pts); g.beginPath(); g.moveTo(...p[0]); for (let i = 1; i < p.length - 1; i++) { const [a, b, c] = [p[i - 1], p[i], p[i + 1]], la = Math.hypot(a[0] - b[0], a[1] - b[1]), lc = Math.hypot(c[0] - b[0], c[1] - b[1]), q = Math.min(rad, la / 2, lc / 2); g.lineTo(b[0] + (a[0] - b[0]) * q / la, b[1] + (a[1] - b[1]) * q / la); g.quadraticCurveTo(...b, b[0] + (c[0] - b[0]) * q / lc, b[1] + (c[1] - b[1]) * q / lc); } g.lineTo(...p.at(-1)); };
  const total = pts => pts.reduce((a, p, i) => i ? a + Math.hypot(p[0] - pts[i - 1][0], p[1] - pts[i - 1][1]) : 0, 0);
  const drawRoutes = (t, bg) => { let busy = false; for (const e of R) { const u = clamp((t - e.t0) / e.dur), p = curve.inout(u); if (u < 1) busy = true; e.pts = e.to.map((b, i) => e.grow ? b : [lerp(e.from[i][0], b[0], p), lerp(e.from[i][1], b[1], p)]); e.a = e.grow ? e.ta : lerp(e.fa, e.ta, p); e.w = lerp(e.fw, e.tw, p); if (e.a < .02 || e.w < .5) continue; const len = total(e.pts); if (len < 2) continue; g.save(); g.lineJoin = "round"; g.lineCap = "round"; g.setLineDash([e.grow ? Math.max(.1, len * p) : len + 9, 1e5]); g.globalAlpha = Math.min(1, e.a * 1.2) * .9; g.strokeStyle = bg; g.lineWidth = e.w + (e.w < 7 ? 1 : 9); trace(e.pts, e.rad); g.stroke(); g.globalAlpha = e.a; g.strokeStyle = css(mixc(rgb(PAL.night[e.k]), rgb(PAL.day[e.k]), V.day)); g.lineWidth = e.w; g.stroke(); g.restore(); } return busy; };
  w.route = k => clean(R[SOURCES.indexOf(k)].to);

  // ---- land
  const RAMP = [[.0, "#2b6259", "#cfd8c2"], [.3, "#3f7f69", "#a9c3ab"], [.6, "#86a878", "#7da892"], [.82, "#d3bf87", "#4b8279"], [1, "#f6ecd2", "#245a55"]].map(([z, a, b]) => [z, rgb(a), rgb(b)]);
  const tint = z => { let i = 0; while (i < RAMP.length - 2 && z > RAMP[i + 1][0]) i++; const p = clamp((z - RAMP[i][0]) / (RAMP[i + 1][0] - RAMP[i][0])); return mixc(mixc(RAMP[i][1], RAMP[i + 1][1], p), mixc(RAMP[i][2], RAMP[i + 1][2], p), V.day); };
  const shape = (loops, z) => { const co = Math.cos(V.ang), si = Math.sin(V.ang), pr = p => { const x = p[0] - .5, y = .5 - p[1]; return [V.cx + (x * co - y * si) * V.S, V.cy + (x * si + y * co) * V.S * V.p - z * V.H]; }, o = new Path2D(); for (const l of loops) { let a = pr(l.at(-1)), b = pr(l[0]); o.moveTo((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); for (let i = 0; i < l.length; i++) { const c = pr(l[(i + 1) % l.length]); o.quadraticCurveTo(b[0], b[1], (b[0] + c[0]) / 2, (b[1] + c[1]) / 2); b = c; } o.closePath(); } return o; };
  const drawLand = () => {
    const lv = levelsOf(V.sea), step = (1 - V.sea) / LV, ink = css(mixc(rgb("#08201e"), rgb("#12322f"), V.day)), coast = css(mixc(rgb("#7fb0a4"), rgb("#5f8f88"), V.day)); g.lineJoin = "round";
    if (V.ghost > .02) { g.save(); g.setLineDash([12, 11]); g.lineWidth = 2.6; g.strokeStyle = css(mixc(rgb(PAL.night.dim), rgb(PAL.day.dim), V.day)); lines.forEach((L, i) => { if (i < 2 || (i - 2) % 3) return; g.globalAlpha = V.ghost * .8; g.stroke(shape(L, lv[i] - V.sea)); }); g.restore(); }
    if (V.alpha < .02) return; g.globalAlpha = V.alpha; g.strokeStyle = coast; [0, 1].forEach(i => { g.globalAlpha = V.alpha * (.4 + i * .3); g.lineWidth = 2; g.stroke(shape(lines[i], 0)); }); g.globalAlpha = V.alpha;
    for (let i = 2; i < lv.length; i++) { const L = lines[i]; if (!L.length) continue; const o = shape(L, lv[i] - V.sea), col = tint((i - 2) / (LV - 1)), rise = step * V.H; g.globalAlpha = V.alpha * .2; g.fillStyle = ink; g.translate(9, 7); g.fill(o); g.translate(-9, -7); g.globalAlpha = V.alpha; g.fillStyle = css(mixc(col, rgb("#0b2623"), .42)); const n = Math.max(1, Math.ceil(rise / 7)); for (let k = 0; k < n; k++) { g.fill(o); g.translate(0, -rise / n); } g.fillStyle = css(col); g.fill(o); g.lineWidth = 1.3; g.strokeStyle = css(mixc(col, [255, 252, 238], .42)); g.stroke(o); g.translate(0, rise); }
    g.globalAlpha = 1;
  };
  const icon = (k, x, y, r) => { g.beginPath(); if (k === "cf") g.arc(x, y, r, 0, 7); else if (k === "taste") { g.moveTo(x, y - r * 1.25); g.lineTo(x + r * 1.25, y); g.lineTo(x, y + r * 1.25); g.lineTo(x - r * 1.25, y); } else if (k === "content") g.rect(x - r * .95, y - r * .95, r * 1.9, r * 1.9); else range(6).forEach(i => g[i ? "lineTo" : "moveTo"](x + Math.cos(i * Math.PI / 3) * r * 1.18, y + Math.sin(i * Math.PI / 3) * r * 1.18)); g.closePath(); };
  const drawTop = t => { let busy = false;
    if (V.axes > .02) { g.globalAlpha = V.axes; g.font = 'italic 32px "Sitka Text", Sitka, Constantia, Georgia, serif'; g.fillStyle = css(mixc(rgb(PAL.night.dim), rgb(PAL.day.dim), V.day)); g.textAlign = "center"; [["sad", -.2, .5], ["happy", 1.13, .5], ["energetic", -.04, 1.3], ["calm", .5, -.17]].forEach(([s1, u, v]) => { const q = proj(V, u, v); g.fillText(s1, q[0], q[1] + 8); }); g.globalAlpha = 1; }
    flags.map(f => [f, proj(V, f.at[0], f.at[1], zAt(cur, V.sea, ...f.at))]).sort((a, b) => a[1][1] - b[1][1]).forEach(([f, [x, y]]) => { const u = f.t ? clamp((t - f.t) / 520) : 1, q = curve.out(u), up = (1 - q) * 200, L = f.len ?? 58, C = PAL[V.day > .5 ? "day" : "night"]; if (u < 1) busy = true; if (u <= 0) return; g.globalAlpha = clamp(q * 3) * (f.a ?? 1); if (L) { g.strokeStyle = C.ink; g.lineWidth = 4; g.beginPath(); g.moveTo(x, y - up); g.lineTo(x, y - L - up); g.stroke(); } g.fillStyle = C[f.source]; icon(f.source, x, y - L - up, f.r || 22); g.fill(); g.strokeStyle = C.bg; g.lineWidth = 3.5; g.stroke(); if (f.n) { g.fillStyle = V.day > .5 ? "#fff" : "#0c2421"; g.font = "700 26px Bahnschrift, Arial, sans-serif"; g.textAlign = "center"; g.fillText(f.n, x, y - L - up + 9); } g.globalAlpha = 1; });
    return busy; };

  let groundAt = 0, bg = PAL.night.bg, settled = false;
  function frame(t, force) {
    const u = clamp((t - t0) / dur), moving = u < 1, swaying = V1.alpha > 0 && V1.sway > 0 && !calm && !flying;
    // The ground is redrawn at most 30 times a second while it changes, 15 times while it only sways. Dots and lines run at full speed over it.
    if (force || moving && t - groundAt > (flying ? 48 : 32) || !moving && !settled || swaying && t - groundAt > 64) {
      groundAt = t; settled = !moving; const p = curve.inout(u); for (const k in V1) V[k] = lerp(V0[k], V1[k], p); if (swaying) swing += Math.min(.08, (t - swungAt) / 1000); swungAt = t; V.ang = V.yaw + Math.sin(swing / 5.2) * V.sway;
      g = ground; bg = css(mixc(rgb(PAL.night.bg), rgb(PAL.day.bg), V.day)); g.globalAlpha = 1; g.fillStyle = bg; g.fillRect(0, 0, 1920, 1080);
      if (fTo && (V.alpha > .02 || V.ghost > .02 || P[0].b[2])) { const key = moving && fFrom !== fTo ? "" : `${name}|${V.sea.toFixed(4)}`; for (let i = 0; i < cur.length; i++) cur[i] = fFrom === fTo ? fTo[i] : lerp(fFrom[i], fTo[i], p); if (!key || key !== linesKey) { lines = outlines(cur, levelsOf(V.sea)); linesKey = key; } drawLand(); }
      g = top; dirty = true;
    }
    if (!dirty) return; top.clearRect(0, 0, 1920, 1080); const a = drawRoutes(t, bg), b = flying = drawDots(t), c = drawTop(t); dirty = a || b || c || !!spin && !calm;
  }
  // o: { day, land, view, alpha, ghost, axes, dots, routes, flags, spin, dur }. What is left out leaves the stage.
  w.to = (o, instant) => {
    const now = performance.now(), still = instant || calm; V0 = { ...V }; V1 = { ...HOME, ...(o.land ? {} : { cx: V.cx, cy: V.cy, S: V.S, p: V.p, H: V.H, yaw: V.yaw, sea: V.sea, sway: 0 }), ...o.view, day: o.day ? 1 : 0, alpha: o.land ? o.alpha ?? 1 : 0, ghost: o.land ? o.ghost || 0 : 0, axes: o.axes ? 1 : 0 };
    if (o.land) { const f = field(o.land); if (V.alpha < .02 && V.ghost < .02 || !fTo) { fFrom = fTo = f; V0 = { ...V1, H: 0, alpha: 0, ghost: 0, day: V.day, axes: 0 }; } else { fFrom = moved(now) ? fTo : Float32Array.from(cur); fTo = f; } name = o.land; linesKey = ""; }
    t0 = still ? -1e9 : now; dur = o.dur || 1300; flags = (o.flags || []).map(f => ({ ...f, t: still || !f.t ? 0 : now + f.t })); spin = o.spin ? { ...o.spin, t0: now } : null;
    if (o.dots !== "keep") { const d = o.dots || []; P.forEach((p, i) => aim(p, d[i], now, still, d[i] ? o.dotDur || 1500 : 500, 0)); }
    R.forEach((e, i) => { const q = o.routes && o.routes[i]; e.from = e.pts; e.fa = e.a; e.fw = e.w; if (q) { e.to = pad(q.pts); e.ta = q.a ?? 1; e.tw = q.w || 14; e.grow = e.fa < .02; if (e.grow) { e.fw = e.tw; } } else { e.to = e.from; e.ta = 0; e.grow = false; } e.t0 = still ? -1e9 : now + (q && q.delay || 0); e.dur = q && q.dur || 1200; if (q) e.rad = q.rad || 46; });
    document.body.dataset.light = o.day ? "day" : "night"; w.day = !!o.day; w.col = PAL[o.day ? "day" : "night"]; dirty = true; settled = false; frame(now, true);
  };
  const moved = now => now - t0 >= dur;
  w.dim = (a, instant) => { const now = performance.now(); R.forEach((e, i) => { e.from = e.pts; e.to = e.to; e.fa = e.a; e.fw = e.w; e.ta = a[i]; e.tw = e.w; e.grow = false; e.t0 = instant || calm ? -1e9 : now; e.dur = 260; }); dirty = true; if (instant) frame(now, true); };
  w.flag = (f, instant) => { flags.push({ ...f, t: instant || calm ? 0 : performance.now() + (f.t || 0) }); dirty = true; if (instant) frame(performance.now(), true); };
  w.flagAt = f => { const [x, y] = w.at(...f.at); return [x, y - (f.len ?? 58)]; };
  w.col = PAL.night; const loop = t => { frame(t); requestAnimationFrame(loop); }; requestAnimationFrame(loop); w.debug = () => ({ dirty, moving: performance.now() - t0 < dur }); return w;
}
// Shapes for the dots: lists of [x, y, colour, radius, opacity, "land" | "spin"]
const disc = (x, y, n, col, gap = 6, r = gap * .5, a) => range(n).map(i => { const q = gap * Math.sqrt(i + .5); return [x + Math.cos(i * GOLD) * q, y + Math.sin(i * GOLD) * q, col, r, a]; });
const ringOf = (x, y, Rr, wide, n, col, seed = 3, r = 3) => { const z = rng(seed); return range(n).map(i => { const a = i / n * 6.2832 * 7, q = Rr + (z() + z() - 1) * wide; return [x + Math.cos(a) * q, y + Math.sin(a) * q, col, r, 1, "spin"]; }); };
const field2 = (x, y, wd, hh, n, col, seed = 8, r = 3, a = 1) => { const z = rng(seed); return range(n).map(() => [x + z() * wd, y + z() * hh, col, r, a]); };
