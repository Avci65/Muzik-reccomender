"use strict";
const HV = DATA.listeners.repeat_heavy, TAU = Math.PI * 2, RGB = { cf: [94, 168, 255], taste: [255, 159, 67], content: [79, 216, 150], repeat: [189, 140, 255], ink: [244, 243, 238], lime: [214, 233, 178], sage: [120, 157, 144], calm: [64, 190, 180], warm: [255, 238, 190], bad: [255, 141, 116] };
const rgba = (c, a) => `rgba(${c[0]},${c[1]},${c[2]},${a})`, blend = (a, b, p) => a.map((v, i) => Math.round(lerp(v, b[i], p)));
const head = (c, title, sub) => { const t = h("h1", "name", title), u = h("div", "sub", sub); c.root.append(t, u); return t; };
const M = (tag, x) => h(tag, "", x), math = (...k) => h("span", "math", ...k);
// Soft light: one picture per colour, drawn many times. Much cheaper than a canvas shadow.
const lights = {}; const light = (g, x, y, r, col, a = 1) => { const key = col.join(); if (!lights[key]) { const q = document.createElement("canvas"); q.width = q.height = 64; const z = q.getContext("2d"), f = z.createRadialGradient(32, 32, 0, 32, 32, 32); f.addColorStop(0, rgba(col, 1)); f.addColorStop(.25, rgba(col, .45)); f.addColorStop(1, rgba(col, 0)); z.fillStyle = f; z.fillRect(0, 0, 64, 64); lights[key] = q; } g.globalAlpha = a; g.drawImage(lights[key], x - r, y - r, r * 2, r * 2); g.globalAlpha = 1; };
const bez = (p, q) => { const m = (p[0] + q[0]) / 2; return t => { const u = 1 - t; return [u ** 3 * p[0] + 3 * u * u * t * m + 3 * u * t * t * m + t ** 3 * q[0], u ** 3 * p[1] + 3 * u * u * t * p[1] + 3 * u * t * t * q[1] + t ** 3 * q[1]]; }; };
const wire = (g, p, q, col, a, w = 2) => { const m = (p[0] + q[0]) / 2; g.beginPath(); g.moveTo(...p); g.bezierCurveTo(m, p[1], m, q[1], ...q); g.strokeStyle = rgba(col, a); g.lineWidth = w; g.stroke(); };
// A canvas that keeps moving. With reduced motion it is drawn once more after every change.
const living = (c, fn) => { const g = canvas(c.root); let t = 0; c.loop((now, dt) => { t = now; g.clearRect(0, 0, 1920, 1080); fn(g, now, dt); }); return () => { if (calm) { g.clearRect(0, 0, 1920, 1080); fn(g, t, 0); } }; };

// The 3,421 plays of one real listener arrive one by one and build a ring: one ray per song, calm to energetic, length = plays.
// o: { cx, cy, r, k: pixels per play, spin: turns with time, aim: fixed angle of the most played song, onCount }
function ring(c, o) {
  const { cx, cy, r: R0, k: K } = o, songs = PLAYS.map((n, i) => ({ n, e: HV.history[i][1], name: DATA.songs[i] })).sort((a, b) => a.e - b.e), N = songs.length, sum = songs.reduce((a, q) => a + q.n, 0), top = songs.reduce((m, q, i) => q.n > songs[m].n ? i : m, 0), rnd = rng(8);
  const col = i => i < N / 2 ? blend(RGB.calm, RGB.lime, i * 2 / N) : blend(RGB.lime, RGB.warm, i * 2 / N - 1), plays = songs.flatMap((q, i) => range(q.n).map(k => ({ i, k, o: rnd() }))).sort((a, b) => a.o - b.o); plays.forEach((p, j) => { p.at = j / sum; p.from = rnd() * 1.1 - .55; p.far = 620 + rnd() * 380; });
  const S = { p: 0, i: top }, FLY = .14, start = o.aim == null ? -Math.PI / 2 : o.aim - top / N * TAU;
  const paint = living(c, (g, t) => { const run = S.p * (1 + FLY), have = new Uint16Array(N), A = i => i / N * TAU + start + (o.spin && !calm ? t * .035 : 0); let first = plays.length, got = 0; const picked = S.i !== top, dim = picked ? .34 : 1;
    for (let j = 0; j < plays.length; j++) { if (run >= plays[j].at + FLY) { have[plays[j].i]++; got++; } else { first = j; break; } }
    g.globalCompositeOperation = "lighter"; light(g, cx, cy, R0 * 3.3, RGB.calm, .1 + .2 * S.p); g.lineWidth = 1.5; g.strokeStyle = rgba(RGB.sage, .4); g.beginPath(); g.arc(cx, cy, R0 - 10, 0, TAU); g.stroke(); g.lineCap = "round";
    for (let i = 0; i < N; i++) { const a = A(i), x = Math.cos(a), y = Math.sin(a), L = 3 + have[i] * K, hot = i === S.i, cc = hot ? RGB.lime : col(i); g.lineWidth = (hot ? picked ? 9 : 6 : 4) * Math.min(1, R0 / 210); g.strokeStyle = rgba(cc, hot ? 1 : dim * (.72 + .28 * Math.sin(t * 1.5 - i / N * TAU * 3))); g.beginPath(); g.moveTo(cx + x * R0, cy + y * R0); g.lineTo(cx + x * (R0 + L), cy + y * (R0 + L)); g.stroke(); if (have[i] > 18 || (hot && picked)) light(g, cx + x * (R0 + L), cy + y * (R0 + L), hot ? picked ? 62 : 34 : 14 + have[i] * .3, cc, hot ? 1 : .95 * dim); }
    for (let j = first; j < plays.length; j++) { const p = plays[j], q = (run - p.at) / FLY; if (q <= 0) break; const e = q * q * (3 - 2 * q), r = lerp(p.far, R0 + p.k * K, e), a = A(p.i) + p.from * (1 - e) ** 2; light(g, cx + Math.cos(a) * r, cy + Math.sin(a) * r, 9, col(p.i), Math.min(1, q * 3)); }
    if (o.onCount) o.onCount(got); g.globalCompositeOperation = "source-over"; });
  // The mouse lights the nearest ray; away from the ring the most played song comes back.
  if (o.onSong) { const seg = (px, py, i) => { const a = i / N * TAU + start, x = Math.cos(a), y = Math.sin(a), d = clamp(px * x + py * y, R0, R0 + 3 + songs[i].n * K); return Math.hypot(px - x * d, py - y * d); };
    const show = i => { if (i === S.i) return; S.i = i; o.onSong(songs[i]); paint(); }, move = e => { if (S.p < 1) return; const r = Deck.stage.getBoundingClientRect(), x = (e.clientX - r.left) / Deck.k - cx, y = (e.clientY - r.top) / Deck.k - cy, d = Math.hypot(x, y); if (d < R0 * .7 || d > R0 + 210) return show(top); let best = 0, m = 1e9; for (let i = 0; i < N; i++) { const q = seg(x, y, i); if (q < m) { m = q; best = i; } } show(best); };
    addEventListener("pointermove", move); c.leave(() => removeEventListener("pointermove", move)); o.onSong(songs[top]); }
  c.tween(o.dur || 3400, p => { S.p = p; paint(); }, { delay: o.delay || 250 }); return { songs: N, sum, most: songs[top].n, tip: R0 + 3 + songs[top].n * K };
}

const scenes = {
  // 1. Title. The ring is real data, but it is explained in the next scene, not here.
  title(c) {
    ring(c, { cx: 1386, cy: 516, r: 232, k: 1.92, spin: true });
    const lines = ["Beyond", "Listening", "Counts"].map(w => h("span", { style: "display:block" }, w)), sub = txt(98, 660, 42, h("span", "", "A multi-dataset study of", h("br"), "taste-aware hybrid music recommendation"), "dim"), who = txt(98, 836, 31, h("span", "", h("b", "", "Group A"), h("br"), "Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman"));
    c.root.append(h("h1", "hero", lines), sub, who, txt(98, 962, 26, "The ring is drawn from real listening data.", "dim")); c.in(lines, { x: -60, dur: 900, gap: 110 }); c.in([sub, who], { dur: 700, delay: 600, gap: 150 });
  },

  // 2. The same ring, now explained; then the two easy lists that both miss something.
  problem(c) {
    head(c, "Plays are not ratings", "One real listener: a ray is a song, its length is the number of plays, calm to energetic around the ring");
    const aim = -.62, cx = 456, cy = 592, count = h("b", ""), most = h("div", "most"), core = h("div", { class: "core", style: `left:${cx - 150}px;top:${cy - 62}px;width:300px` }, count, h("span", "", "plays")); c.root.append(core);
    const R = ring(c, { cx, cy, r: 172, k: 1.32, aim, dur: 2400, delay: 150, onCount: n => { count.textContent = fmt(n); }, onSong: q => { most.replaceChildren(h("b", "", q.n), h("span", "", q.n === 1 ? "play" : "plays"), h("p", "", q.name[0]), h("em", "", q.name[1])); } }); most.setAttribute("style", `left:${Math.round(cx + Math.cos(aim) * R.tip + 24)}px;top:${Math.round(cy + Math.sin(aim) * R.tip - 62)}px`); c.root.append(most, txt(98, 962, 26, `${R.songs} different songs. Point at a ray to see its song.`, "dim")); c.in(most, { delay: 2300, dur: 400 });
    const X = 1040, shares = SETS.map(d => d.replay_share), lo = Math.round(Math.min(...shares) * 100), hi = Math.round(Math.max(...shares) * 100), big = h("div", { class: "share", style: `left:${X}px;top:212px` }, h("b", "", `${lo} to ${hi}%`), h("span", "", "of all plays are repeats", h("br"), SETS.map(d => `${d.name} ${Math.round(d.replay_share * 100)}%`).join(", "))); c.root.append(big); c.in(big, { delay: 900, dur: 600, y: 20 });
    const row = (y, name, kinds, a, b, cls = "") => { const marks = kinds.map(k => mark(k, 36)), e = h("div", { class: "pick " + cls, style: `left:${X}px;top:${y}px` }, h("h2", "", name), h("p", "", marks), a && h("b", { style: "left:488px" }, a), b && h("b", { style: "left:652px" }, b)); c.root.append(e); c.in(e, { dur: 400 }); c.in(marks, { x: -40, z: .5, dur: 450, gap: 45, delay: 150 }); };
    const heads = () => { const e = [txt(X + 488, 486, 26, "NDCG@10", "dim"), txt(X + 652, 486, 26, "New songs", "dim"), txt(X, 962, 26, `Music4All-Onion, ${fmt(M4.mixed.listeners)} listeners`, "dim")]; c.root.append(...e); c.in(e, { dur: 300 }); }, all = k => Array(10).fill(k);
    c.step(() => { heads(); row(528, "Only favourites", all("repeat"), f3(M4.favourites.ndcg), pct(M4.favourites.disc)); });
    c.step(() => { row(676, "Only new songs", all("cf"), f3(M4.mixed.base_cf.ndcg), pct(M4.mixed.base_cf.disc)); row(824, "We want both in one list", range(10).map(i => i === 3 || i === 7 ? "repeat" : "cf"), null, null, "want"); });
  },

  // 8. The merge as a running machine. Input, candidate lists, order, duplicates and places are the real ones of the niche listener.
  merge(c) {
    head(c, "Mixed hybrid: four rankings feed one list", "One real listener of Music4All-Onion. No trained weights: a fixed turn order we can explain");
    const LY = range(4).map(i => 306 + i * 170), END = 1212, HUB = [1326, 561], X1 = 1440, Y0 = 212, RH = 64, PT = WHO.history.map(([v, e]) => [104 + v * 216, 690 - e * 260]);
    const FORM = { cf: math("s", M("sub", "ui"), " = ", M("b", "x"), M("sub", "u"), M("sup", "⊤"), M("b", "y"), M("sub", "i")), taste: math("s̃", M("sub", "ui"), " − λ (1 − t", M("sub", "u"), ") pop", M("sub", "i")), content: math("(1 − γ) s̃", M("sub", "ui"), " + γ c", M("sub", "ui")), repeat: math("s", M("sub", "ui"), ",  i ∈ played", M("sub", "u")) };
    const S = { arm: 0, lane: -1, comets: [], sparks: [], flash: 0, done: 0 };
    const paint = living(c, (g, t, dt) => {
      g.globalCompositeOperation = "lighter"; light(g, HUB[0], HUB[1], 330, RGB.sage, .2);
      PT.forEach((p, i) => { light(g, p[0], p[1], 13 + 3 * Math.sin(t * 1.7 + i), RGB.lime, .75); });
      SOURCES.forEach((k, i) => { const cc = RGB[k], on = S.lane === i, a = [330, 561], b = [402, LY[i]], q = [END + 14, LY[i]], o = [HUB[0] - 62, HUB[1] + (i - 1.5) * 26]; wire(g, a, b, cc, .5); wire(g, q, o, cc, on ? 1 : .4, on ? 5 : 2.5); g.fillStyle = rgba(cc, .1); g.fillRect(402, LY[i] - 34, END - 390, 68); g.fillStyle = rgba(cc, on ? .95 : .4); g.fillRect(END + 10, LY[i] - 34, 4, 68);
        const f = bez(a, b); for (let n = 0; n < 2; n++) { const u = (t * .45 + n / 2 + i * .13) % 1, p = f(u); light(g, p[0], p[1], 12, cc, Math.sin(u * Math.PI)); } });
      const [hx, hy] = HUB, cc = S.lane >= 0 ? RGB[SOURCES[S.lane]] : RGB.lime; g.lineWidth = 3; g.strokeStyle = rgba(RGB.ink, .75); g.beginPath(); g.arc(hx, hy, 58, 0, TAU); g.stroke(); SOURCES.forEach((k, i) => { g.lineWidth = 9; g.strokeStyle = rgba(RGB[k], S.lane === i ? 1 : .55); g.beginPath(); g.arc(hx, hy, 72, i * TAU / 4 + .1 - TAU * 3 / 8, (i + 1) * TAU / 4 - .1 - TAU * 3 / 8); g.stroke(); });
      const ang = S.arm * TAU / 4 - TAU / 4; light(g, hx + Math.cos(ang) * 40, hy + Math.sin(ang) * 40, 34 + 4 * Math.sin(t * 4), cc, 1); g.lineWidth = 7; g.lineCap = "round"; g.strokeStyle = rgba(cc, 1); g.beginPath(); g.moveTo(hx, hy); g.lineTo(hx + Math.cos(ang) * 44, hy + Math.sin(ang) * 44); g.stroke();
      for (const q of S.comets) { for (let n = 0; n < 26; n++) { const u = q.p - n * .014; if (u <= 0) break; const p = q.f(u); light(g, p[0], p[1], 30 - n, q.col, (1 - n / 26) * .5); } }
      S.sparks = S.sparks.filter(q => (q.a -= dt * 1.7) > 0); for (const q of S.sparks) { q.x += q.vx * dt; q.y += q.vy * dt; q.vy += 520 * dt; light(g, q.x, q.y, 8, q.col, q.a); }
      g.globalCompositeOperation = "source-over"; });
    c.root.append(txt(98, 372, 30, h("span", "", h("b", "n", WHO.tracks), " songs, ", h("b", "n", WHO.plays), " plays"), ""), txt(98, 712, 25, "calm to energetic (up)", "dim"), txt(98, 744, 25, "sad to happy (right)", "dim"));

    const E = {}; SOURCES.forEach((k, i) => { const tag = h("em"), lane = h("div", { class: "lane " + k, style: `left:404px;top:${LY[i] - 88}px;width:${END - 400}px` }, mark(k, 32), h("h2", "", NAMES[k]), FORM[k], tag); c.root.append(lane); E[k] = { i, tag, at: 0, skipped: 0, toks: WHO.lists[k].map(q => { const e = h("div", { class: "tok " + k, "data-title": q.title }, plain(q.title)); c.root.append(e); return e; }) }; seat(E[k]); });
    function seat(e) { e.toks.forEach((el, n) => { if (el.gone) return; const d = n - e.at; el.style.transform = `translate(${END - 266 - d * 274}px,${LY[e.i] - 29}px)`; el.style.opacity = d < 3 ? 1 - d * .27 : 0; }); }
    const F = range(10).map(i => { const held = i === 3 || i === 7, m = mark("repeat", 30); m.classList.add("held"); return h("li", held ? "repeat" : "", h("b", "", i + 1), held && m, held && h("em", "", "kept for a repeat")); }); c.root.append(h("ol", { class: "out", style: `left:${X1}px;top:${Y0}px;width:384px` }, F));
    const fact = (x, b, t) => { const e = h("div", { class: "fact", style: `left:${x}px;top:934px` }, h("b", "", b), h("span", "", t)); c.root.append(e); return e; };
    fact(98, "Take turns", "one song each, top to bottom"); fact(560, "Skip duplicates", "the method offers its next song"); fact(1040, "Keep repeat places", "4, 8 of 10; Yambda-50M 3, 6, 9");

    const finished = z => c.instant || calm || c.rushed >= z, turnTo = (i, now) => { const from = S.arm, goal = i < 0 ? from : from + ((i - from) % 4 + 4) % 4; S.lane = i; if (now) S.arm = goal; else if (i >= 0) c.tween(260, p => { S.arm = lerp(from, goal, p); }); };
    const place = async (n, z) => { const m = MIX[n], e = E[m.source], slow = n < 3, rest = ms => finished(z) ? 0 : c.wait(ms), cc = RGB[m.source], yl = LY[e.i]; turnTo(e.i, finished(z)); await rest(slow ? 380 : 120);
      while (e.toks[e.at].dataset.title !== m.title) { const el = e.toks[e.at], had = MIX.findIndex(q => q.title === el.dataset.title); el.classList.add("dup"); if (!finished(z)) { const f = F[had].appendChild(h("i")); c.anim(f, [{ opacity: 0 }, { opacity: .38 }, { opacity: 0 }], { dur: slow ? 700 : 380 }); setTimeout(() => f.remove(), 800); } e.tag.textContent = `${++e.skipped} skipped`; e.tag.classList.add("on"); await rest(slow ? 520 : 150);
        el.gone = true; el.style.transform = `translate(${END - 266}px,${yl + 46}px) rotate(5deg)`; el.style.opacity = 0; if (!finished(z)) range(16).forEach(k => S.sparks.push({ x: END - 250 + k * 16, y: yl + 20, vx: (k - 8) * 14, vy: -60 - 12 * (k % 5), a: 1, col: RGB.bad })); e.at++; seat(e); await rest(slow ? 260 : 60); }
      const el = e.toks[e.at], li = F[n], y1 = Y0 + n * RH + RH / 2; el.classList.add("hot"); await rest(slow ? 260 : 50); el.gone = true; el.style.transition = "none"; el.style.opacity = 0; e.at++; seat(e);
      if (!finished(z)) { const f1 = bez([END - 133, yl], HUB), f2 = bez(HUB, [X1 + 180, y1]), f = u => u < .5 ? f1(clamp(u * 2)) : f2(clamp(u * 2 - 1)), chip = h("div", "tok hot fly " + m.source, plain(m.title)), q = { p: 0, f, col: cc }; c.add(chip); S.comets.push(q);
        await new Promise(done => c.tween(slow ? 900 : 440, p => { q.p = p; const [x, y] = f(p), k = 1 - .45 * Math.sin(p * Math.PI); chip.style.transform = `translate(${x - 133}px,${y - 29}px) scale(${k})`; if (p >= 1) { chip.remove(); S.comets = S.comets.filter(w => w !== q); done(); } })); }
      li.className = "full " + m.source; const glow = h("i"); li.replaceChildren(glow, h("b", "", n + 1), mark(m.source, 30), h("span", "", plain(m.title))); if (!finished(z)) c.anim(glow, [{ opacity: .8 }, { opacity: 0 }], { dur: 700 }); paint(); await rest(slow ? 220 : 40); };
    const go = async z => { for (const n of STAGES[z]) await place(n, z); S.lane = -1; paint(); }; let chain = c.wait(900).then(() => go(0)); const then = z => (chain = chain.then(() => go(z)));
    c.step(() => then(1)); c.step(() => then(2)); c.step(async () => { await then(3); const e = c.add(h("div", { class: "fact", style: "left:1440px;top:872px;font-size:33px;font-weight:600;color:var(--lime)" }, "8 new songs, 2 familiar")); c.in(e, { y: 14, dur: 400 }); });
  },

  // 12. Every cell is 0.01 of NDCG@10. Purple is what the repeat places add, measured against the same mix without them.
  mixed(c) {
    const SAY = ["The mix lifts NDCG by 52 to 56%", "Without the repeat places, the gain is gone", "With the same repeats, plain CF scores higher", "A balanced list we can explain, not a more accurate model"], title = head(c, SAY[0], "NDCG@10 over all songs, five seeds, hidden test part. One cell is 0.01"); title.style.fontSize = "70px";
    const say = i => { title.textContent = SAY[i]; c.in(title, { y: 16, dur: 450 }); if (i === 3) title.style.color = "var(--lime)"; };
    const GX = i => 96 + i * 598, W = 108, P = 134, BASE = 772, K = 1540, bars = [], falls = [];
    const KEYS = ["base_cf", "mixed_hybrid", "mixed_no_repeat", "repeat_delta_matched"], MARKS = [["cf"], SOURCES, ["cf", "taste", "content"], ["cf", "repeat"]], LAB = [["CF only"], ["Mixed", "hybrid"], ["Mix without", "repeats"], ["CF + same", "repeats"]];
    const paint = living(c, (g, t) => { g.globalCompositeOperation = "lighter";
      SETS.forEach((d, i) => { const x = GX(i), y = BASE - d.mixed.base_cf.ndcg * K; light(g, x + 270, BASE, 380, RGB.sage, .1); g.fillStyle = rgba(RGB.ink, .5); g.fillRect(x - 4, BASE + 3, P * 3 + W + 8, 2); g.setLineDash([3, 9]); g.strokeStyle = rgba(RGB.cf, .85); g.lineWidth = 2; g.beginPath(); g.moveTo(x, y); g.lineTo(x + P * 3 + W, y); g.stroke(); g.setLineDash([]); });
      for (const b of bars) { const cells = Math.ceil(b.v * 100 - 1e-9), lit = b.p * b.v * 100, beat = (t * 9 + b.x * .01) % 46; // a light runs up the lit cells
        for (let n = 0; n < cells; n++) { const lo = n / 100, hi = Math.min(b.v, (n + 1) / 100), part = (a, z, col, live) => { if (z <= a) return; const y1 = BASE - z * K, H = (z - a) * K; const run = Math.max(0, 1 - Math.abs(n - beat) / 3); g.fillStyle = rgba(col, live ? .74 + .26 * run : .07); g.fillRect(b.x, y1 + 1.5, W, Math.max(1, H - (z === (n + 1) / 100 ? 3 : 1.5))); if (live) { const mir = BASE + 8 + a * K * .3; if (mir < BASE + 46) { g.fillStyle = rgba(col, .1 * (1 - (mir - BASE) / 46)); g.fillRect(b.x, mir, W, H * .3 - 1); } } };
          const live = n < lit, split = b.split; if (split == null || hi <= split) part(lo, hi, b.col, live); else if (lo >= split) part(lo, hi, RGB.repeat, live && b.gain > (n - Math.floor(split * 100)) / (cells - Math.floor(split * 100)) - 1e-9); else { part(lo, split, b.col, live); part(split, hi, RGB.repeat, live && b.gain > 0); } }
        const tip = Math.min(b.v, b.p * b.v), shown = b.split != null && b.gain <= 0 ? Math.min(tip, b.split) : tip; if (shown > 0) light(g, b.x + W / 2, BASE - shown * K, 90, b.split != null && shown > b.split ? RGB.repeat : b.col, .42); }
      for (const q of falls) { g.fillStyle = rgba(RGB.repeat, q.a); g.save(); g.translate(q.x + W / 2, q.y); g.rotate(q.r); g.fillRect(-W / 2, -q.h / 2, W, q.h); g.restore(); }
      g.globalCompositeOperation = "source-over"; });
    SETS.forEach((d, i) => { const e = h("div", { class: "set", style: `left:${GX(i)}px;top:196px` }, d.name, h("small", "", `${fmt(d.mixed.listeners)} listeners`)); c.root.append(e); });
    const col = (r, delay) => SETS.forEach((d, i) => { const v = d.mixed[KEYS[r]].ndcg, x = GX(i) + r * P, b = { x, v, p: 0, gain: 1, col: r === 0 || r === 3 ? RGB.cf : RGB.ink, split: r === 1 ? d.mixed.mixed_no_repeat.ndcg : r === 3 ? d.mixed.base_cf.ndcg : null }; bars.push(b);
      const val = h("div", { class: "val", style: `left:${x - 10}px;top:${BASE - v * K - 54}px` }, f3(v)), lab = h("div", { class: "bar", style: `left:${x - 16}px;top:${BASE + 20}px` }, h("p", "", MARKS[r].filter(k => k !== "content" || d.mixed.order.includes("content")).map(k => mark(k, 24))), LAB[r].flatMap((w, n) => n ? [h("br"), w] : [w])); c.root.append(val, lab); c.in(lab, { delay, dur: 400 }); c.in(val, { delay: delay + 850, dur: 300 }); b.val = val;
      c.tween(1100, p => { b.p = p; paint(); }, { ease: "out", delay: delay + i * 120 });
      if (r === 1) { const g = h("div", { class: "gain", style: `left:${x - 56}px;top:${BASE - v * K - 158}px` }); c.root.append(g); c.num(g, d.mixed.gain * 100, { delay: delay + 500 + i * 120, dur: 1000, f: q => "+" + Math.round(q) + "%" }); c.in(g, { delay: delay + 500 + i * 120, dur: 300 }); b.g = g; } });
    const sign = q => (q < 0 ? "−" : "+") + Math.abs(q).toFixed(4), ci = (key, y, cls, text, delay = 0) => SETS.forEach((d, i) => { const [m, lo, hi] = d.mixed[key], e = h("div", { class: "ci " + cls, style: `left:${GX(i)}px;top:${y}px` }, h("b", "", sign(m)), `[${sign(lo)}, ${sign(hi)}] ${text}`); c.root.append(e); c.in(e, { delay: delay + i * 90, dur: 400 }); });
    col(0, 100); col(1, 900);
    c.step(async () => { say(1); // the purple cells break off, fall, and the same mix stands beside it without them
      SETS.forEach((d, i) => { const b = bars[3 + i], n0 = Math.floor(b.split * 100), n = Math.ceil(b.v * 100) - n0; if (c.instant || calm) return; const mine = range(n).map(k => { const lo = Math.max(b.split, (n0 + k) / 100), hi = Math.min(b.v, (n0 + k + 1) / 100); return { x: b.x, y: BASE - (lo + hi) / 2 * K, h: (hi - lo) * K - 3, a: 0, r: 0 }; }); falls.push(...mine); const Y = mine.map(q => q.y);
        c.tween(1300, p => { mine.forEach((q, k) => { const u = clamp(p * 1.6 - (n - 1 - k) / n * .6); q.x = b.x + P * 2 * Math.min(1, u * 1.3); q.y = Y[k] - 70 * Math.sin(Math.min(1, u * 1.4) * Math.PI) + u * u * (BASE - Y[k]); q.r = u * .22; q.a = u > 0 && u < 1 ? .85 * (1 - u ** 3) : 0; }); }, { ease: "linear" }); });
      col(2, 250); ci("ci_repeat", 884, "repeat", "from the repeats", 900); });
    c.step(() => { say(2); col(3, 100); ci("ci_matched", 924, "cf", "vs CF + repeats", 900); });
    c.step(() => { say(3); });
    c.root.append(txt(98, 972, 25, "Brackets: 95% interval of the paired difference. All shown differences are significant (Wilcoxon, Holm). Yambda-50M has no content data.", "dim"));
  }
};

Deck.start({ scenes, tone: { title: "dark", problem: "dark", merge: "dark", mixed: "dark" } });
