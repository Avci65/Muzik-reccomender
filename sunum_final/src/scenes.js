"use strict";
// ---- shared pieces of the scenes
const HV = DATA.listeners.repeat_heavy, W = c => c.world;
const head = (c, title, sub) => { const a = h("h1", "name", title), b = sub && h("div", "sub", sub); c.add(a); if (b) c.add(b); c.in([a, b].filter(Boolean), { y: 18, delay: 150, gap: 90, dur: 700 }); return b; };
const put2 = (c, o, ...a) => { const e = txt(...a); c.add(e); c.in(e, { y: 14, ...o }); return e; };
const show2 = (c, o, x, y, w, ...kids) => { const e = box(x, y, w, null, "", ...kids); c.add(e); c.in(e, { y: 14, ...o }); return e; };
const mid = (x, y, w, size, str, cls, style = "") => txt(x - w / 2, y, size, str, "mid " + (cls || ""), `width:${w}px;${style}`);
const spread = (list, gap = .055) => { const out = []; list.forEach((m, i) => { let [u, v] = m.at; for (let k = 0; k < 14 && out.some(q => Math.hypot(q.at[0] - u, q.at[1] - v) < gap); k++) { u -= .024 * (k % 2 ? 1 : .4); v -= .03; } out.push({ ...m, at: [u, v], n: i + 1 }); }); return out; };
const flagged = list => spread(list, .09).map(f => f.n === 2 ? { ...f, len: 18 } : f); // places 2 and 10 are close on the map: 2 gets a short pole
const landDots = (col, r = 2.1, a = .85) => PLAYS.map(([u, v]) => [u, v, col, r, a, "land"]);
const bar = (c, L, x, base, w, hh, col, value, name, delay) => { const r = s("rect", { x, y: base - hh, width: w, height: hh, fill: col }), a = mid(x + w / 2, base - hh - 46, 130, 35, value, "b"); L.append(r); c.add(a); c.anim(r, [{ transform: "scaleY(0)", transformOrigin: `0 ${base}px` }, { transform: "none", transformOrigin: `0 ${base}px` }], { delay, dur: 900 }); c.in(a, { delay: delay + 600 }); if (name) { const b = mid(x + w / 2, base + 24, 150, 30, name, "dim"); c.add(b); c.in(b, { delay }); } };
const shortest = pts => { // a short open line through all stops that starts in the west
  const p = [...pts].sort((a, b) => a[0] - b[0]), d = (a, b) => a && b ? Math.hypot(a[0] - b[0], a[1] - b[1]) : 0; for (let again = true; again;) { again = false; for (let i = 1; i < p.length - 1; i++) for (let j = i + 1; j < p.length; j++) if (d(p[i - 1], p[j]) + d(p[i], p[j + 1]) < d(p[i - 1], p[i]) + d(p[j], p[j + 1]) - .01) { p.splice(i, j - i + 1, ...p.slice(i, j + 1).reverse()); again = true; } } return p; };
const lane = (x0, x1, y) => [[x0, y], [x1, y]];
const TITLE_VIEW = { cx: 1420, cy: 640, S: 880, H: 330, p: .6, yaw: -.28, sway: .05 };

const scenes = {
  // 1. Plays fall into place and become a land.
  title(c) {
    W(c).to({ land: "repeat_heavy", view: TITLE_VIEW, dots: landDots("#fff8e2"), dotDur: 2600, dur: 3000 }, c.instant);
    c.root.append(h("h1", { class: "serif", style: "position:absolute;left:92px;top:112px;font-size:176px;line-height:.95;letter-spacing:-.035em" }, "Beyond", h("br"), "Listening", h("br"), "Counts"), txt(100, 652, 50, "A Journey Through Musical Taste"));
    const e = [h("div", { class: "cap", style: "position:absolute;left:100px;top:752px" }, `Each light: one of the ${fmt(N)} plays of one real listener.`, h("br"), "High land: many songs of the same mood."), h("div", { style: "position:absolute;left:100px;top:904px;font-size:32px;line-height:1.4" }, h("span", "dim", "Group A  "), "Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman")]; c.root.append(...e); c.in(e, { y: 16, delay: 1500, gap: 250, dur: 900 });
  },

  // 2. Most plays are repeats. Two lists at the two ends.
  problem(c) {
    const C = PAL.night, first = HV.tracks, rep = N - first, sub = head(c, "Plays are not ratings", "Share of plays that are repeats");
    W(c).to({ dots: [...disc(860, 620, first, C.sand, 7.6), ...disc(1440, 600, rep, C.repeat, 6.5)] }, c.instant);
    const L = SETS.map((d, i) => show2(c, { x: -30, y: 0, delay: 300 + i * 150 }, 100, 270 + i * 218, 520, h("div", { class: "big", style: "font-size:150px;color:var(--repeat)" }, pct(d.replay_share)), h("div", { style: "font-size:34px;margin-top:4px" }, SHORT[d.key])));
    const T = [mid(860, 772, 420, 50, fmt(first), "b"), mid(860, 830, 420, 32, "first plays", "dim"), mid(1440, 980, 700, 34, h("span", "", h("b", "", fmt(rep)), h("span", "dim", " repeats, one listener"))) ]; c.root.append(...T); c.in(T, { delay: 1100, gap: 110 });
    const side = (x, k, name, score, fresh) => { const e = h("div", { style: `position:absolute;left:${x}px;top:694px;width:800px` }, h("div", { class: "serif", style: `font-size:62px;color:var(--${k})` }, name), h("div", { style: "display:flex;gap:90px;margin-top:20px" }, [["Score, NDCG@10", score], ["New songs", fresh]].map(([a, b]) => h("div", "", h("div", { class: "big", style: "font-size:104px" }, b), h("div", { class: "dim", style: "font-size:31px" }, a))))); c.add(e); c.in([...e.children], { y: 18, delay: 500, gap: 120 }); };
    const ring = ringOf(400, 460, 150, 62, 1710, C.repeat, 3, 2.7), out = field2(1010, 270, 800, 400, 1711, C.cf, 8, 2.7);
    c.step(() => { [...L, ...T].forEach(e => e.remove()); sub.textContent = "Two lists of ten, tested on Music4All (dots: illustration)"; W(c).to({ dots: ring, spin: { x: 400, y: 460 } }, c.instant); side(100, "repeat", "Only favourites", M4.favourites.ndcg.toFixed(2), pct(M4.favourites.disc)); });
    c.step(() => { W(c).to({ dots: [...ring, ...out], spin: { x: 400, y: 460 } }, c.instant); side(1010, "cf", "Only new songs", M4.mixed.base_cf.ndcg.toFixed(2), "100%"); put2(c, { delay: 1200 }, 100, 962, 46, "We want one list with both.", "acc b"); });
  },

  // 3. Four separate lines, then one interchange and four questions.
  paths(c) {
    const Y = [330, 500, 670, 840], names = ["Play counts", "Taste", "Content", "Repeats"], sub = head(c, "Four ideas, studied apart", "Each line is an idea, each stop a study"), L = layer(); c.add(L);
    const apart = Y.map((y, i) => ({ pts: lane(100, 1160, y), w: 16, delay: 200 + i * 120, dur: 1100 })); W(c).to({ day: 1, routes: apart }, c.instant);
    SOURCES.forEach((k, i) => { const e = h("div", { class: k, style: `position:absolute;left:100px;top:${Y[i] - 62}px;display:flex;gap:14px;align-items:center;font-size:36px;font-weight:600;color:var(--c)` }, mark(k, 32), names[i]); c.add(e); c.in(e, { delay: 250 + i * 120 }); });
    const st = [["Hu et al.", 2008, 480, [0]], ["Sánchez-Moreno et al.", 2016, 800, [0]], ["Schedl & Hauger", 2015, 480, [1]], ["Kowald et al.", 2021, 710, [1, 2]], ["Moscati et al.", 2022, 870, [2]], ["Tamm et al.", 2026, 1040, [2]], ["Tran et al.", 2024, 800, [3]]].map(([who, year, x, on], n) => { const g = s("g", null, on.length > 1 ? s("rect", { x: x - 17, y: Y[on[0]] - 17, width: 34, height: Y[on.at(-1)] - Y[on[0]] + 34, rx: 17, fill: "var(--bg)", stroke: "var(--ink)", "stroke-width": 7 }) : s("circle", { cx: x, cy: Y[on[0]], r: 15, fill: "var(--bg)", stroke: "var(--ink)", "stroke-width": 7 })); L.append(g); const t1 = mid(x, Y[on[0]] - 84, 330, 28, h("span", "", who, h("br"), h("span", "dim", year)), "", "line-height:1.15"); c.add(t1); c.in([g, t1], { y: -14, delay: 800 + n * 90 }); return [g, t1]; });
    L.append(...Y.map(y => { const e = s("path", { d: `M1168 ${y - 26}V${y + 26}`, stroke: "var(--ink)", "stroke-width": 8 }); c.in(e, { delay: 1300 }); return e; })); const ends = [...L.children].slice(-4), gap = show2(c, { delay: 1500 }, 1300, 452, 560, h("div", { class: "serif", style: "font-size:64px;line-height:1.1" }, "No study here", h("br"), "covers all four."));
    c.step(() => {
      [...ends, gap].forEach(e => e.remove()); sub.textContent = "Our study: every line gets a question, and all four meet"; c.root.querySelector(".name").textContent = "One test for all four"; const D = [300, 485, 670, 855], B = i => 560 + i * 18;
      W(c).to({ day: 1, routes: Y.map((y, i) => ({ pts: [[100, y], [1118, y], [1196, B(i)], [1310, B(i)], [1400, D[i]], [1452, D[i]]], w: 16 })) }, c.instant);
      const cap = s("rect", { x: 1222, y: 536, width: 46, height: 102, rx: 23, fill: "var(--bg)", stroke: "var(--acc)", "stroke-width": 9 }); L.append(cap); c.in(cap, { delay: 900, z: .4, ease: "back" }); cap.style.transformOrigin = "1245px 587px";
      SOURCES.forEach((k, i) => { const e = h("div", { class: k, style: `position:absolute;left:1474px;top:${D[i] - 48}px;font-size:40px;line-height:1.12;width:400px;text-wrap:balance` }, h("div", { style: "font-size:30px;font-weight:600;color:var(--c)" }, ASK[k][0]), ASK[k][1]); c.add(e); c.in(e, { x: 30, delay: 900 + i * 130 }); });
    });
  },

  // 4. Three collections, one dot size.
  data(c) {
    const all = SETS.reduce((a, d) => a + d.plays, 0), n = SETS.map(d => Math.round(d.plays / all * N)), col = ["#2f7377", "#a8792f", "#8a3b12"], at = [[400, 668], [1090, 390], [1090, 770]]; head(c, "Three public datasets", `One dot: about ${fmt(Math.round(all / N / 1000) * 1000)} plays`); n[2] = N - n[0] - n[1];
    W(c).to({ day: 1, dots: at.flatMap(([x, y], i) => disc(x, y, n[i], col[i], 5.5, 2.6)) }, c.instant);
    SETS.forEach((d, i) => { const x = i ? 1270 : 100, y = [250, 268, 640][i], e = h("div", { style: `position:absolute;left:${x}px;top:${y}px;font-size:32px;line-height:1.35;white-space:nowrap` }, h("div", { class: "serif", style: "font-size:52px;line-height:1.15" }, d.name), i ? [h("div", { class: "big", style: `font-size:96px;color:${col[i]};margin:4px 0` }, (d.plays / 1e6).toFixed(1), h("span", { style: "font-size:36px" }, " million plays")), h("div", "", `${fmt(d.listeners)} listeners, ${fmt(d.tracks)} tracks`), h("div", "dim", ABOUT[d.key])] : ""); c.add(e); c.in(e, { y: 18, delay: 600 + i * 180 });
      if (!i) { const q = h("div", { style: "position:absolute;left:100px;top:314px;font-size:32px;line-height:1.35;white-space:nowrap" }, h("div", "dim", ABOUT[d.key])), z = h("div", { style: "position:absolute;left:210px;top:572px;width:380px;text-align:center;color:#fff;padding:18px 0 22px;background:#2f7377;border-radius:12px" }, h("div", { class: "big", style: "font-size:112px" }, (d.plays / 1e6).toFixed(1)), h("div", { style: "font-size:34px" }, "million plays")), f = txt(100, 980, 32, `${fmt(d.listeners)} listeners, ${fmt(d.tracks)} tracks`); c.root.append(q, z, f); c.in([q, z, f], { delay: 700, gap: 120 }); } });
  },

  // 5. One history, sorted by time, cut, filtered, and then the full catalogue.
  protocol(c) {
    const C = PAL.day, cols = 110, cut = 88, gx = 15.3, y0 = 344, X = k => 100 + k * gx, sub = head(c, "First cut, then learn", "One listener's history, one dot for each play");
    const band = (split, late, drop) => range(N).map(i => { const k = Math.floor(i / N * cols), j = i - Math.ceil(k * N / cols), test = k >= cut; return [X(k) + (test && split ? 34 : 0), y0 + j * gx, test ? late : C.cf, 5.7, test && split ? .45 : 1]; });
    W(c).to({ day: 1, dots: band(0, C.cf) }, c.instant);
    const old = put2(c, { delay: 700 }, 100, y0 + 490, 30, "Oldest play", "dim"), nw = put2(c, { delay: 700 }, 1626, y0 + 490, 30, "Newest play", "dim", "width:190px;text-align:right");
    const a = put2(c, { delay: 1100 }, 100, 252, 48, "First 80%: learning", "b", "color:var(--cf)"), b = put2(c, { delay: 1300 }, X(cut) + 38, 252, 48, "Last 20%: test", "b acc");
    const wall = box(X(cut) + 9, 246, 7, 590, "", ""); wall.style.background = "var(--ink)"; c.add(wall); c.anim(wall, [{ transform: "scaleY(0)", transformOrigin: "0 0" }, { transform: "none", transformOrigin: "0 0" }], { delay: 1100, dur: 700, ease: "inout" });
    if (c.instant) W(c).to({ day: 1, dots: band(1, "#8a3b12") }, true); else c.wait(1000).then(() => W(c).to({ day: 1, dots: band(1, "#8a3b12"), dotDur: 800 }, false));
    c.step(() => { sub.textContent = "Steps 2 and 3 use only the learning part, never the test"; [["1", "Cut by time"], ["2", "Remove songs and listeners", h("br"), "with fewer than 5 plays"], ["3", "Compute popularity", h("br"), "and taste"]].forEach(([n, ...t1], i) => { const e = h("div", { style: `position:absolute;left:${[100, 560, 1240][i]}px;top:890px;display:flex;gap:20px;align-items:center;font-size:36px;line-height:1.2;white-space:nowrap` }, h("span", { class: "big acc", style: "font-size:92px" }, n), h("div", "", t1)); c.add(e); c.in(e, { x: -30, delay: i * 260 }); }); [old, nw].forEach(e => e.remove()); });
    c.step(() => {
      [...c.root.children].forEach(e => { if (!e.matches(".name, .sub")) e.remove(); }); sub.textContent = `Every model ranks all ${fmt(M4.tracks)} songs of Music4All`;
      const n = 90, hit = 9 * n + 57, grid = range(N).map(i => i === hit ? [100 + (i % n) * 19.3, 262 + Math.floor(i / n) * 13.2, C.taste, 13, 1] : [100 + (i % n) * 19.3, 262 + Math.floor(i / n) * 13.2, C.cf, 3.5, .62]); W(c).to({ day: 1, dots: grid }, c.instant); const q = grid[hit], L = layer(); L.append(s("path", { d: `M${q[0]} ${q[1] + 14}V${q[1] + 76}`, stroke: "var(--taste)", "stroke-width": 5 })); const t = h("div", { style: `position:absolute;left:${q[0] - 480}px;top:${q[1] + 72}px;width:960px;padding:18px 28px 22px;background:var(--bg);text-align:center;border:4px solid var(--taste);border-radius:8px` }, h("div", { class: "b", style: "font-size:42px" }, "The ten recommended songs fit inside this dot"), h("div", { class: "dim", style: "font-size:30px;margin-top:6px" }, `One dot is about ${Math.round(M4.tracks / N)} songs`)); c.root.append(L, t); c.in([L, t], { delay: 1300 });
      [["12", "settings tried on validation data"], ["5", "random seeds in the final test"], ["1 : 1", "same listener, two models"]].forEach(([a1, t1], i) => { const e = h("div", { style: `position:absolute;left:${[100, 740, 1290][i]}px;top:838px;font-size:33px;white-space:nowrap` }, h("div", { class: "big acc", style: "font-size:98px" }, a1), h("div", { style: "margin-top:4px" }, t1)); c.add(e); c.in(e, { y: 24, delay: 700 + i * 150 }); });
    });
  },

  // 6. Two listeners, two lands.
  listener(c) {
    const V = { cx: 1335, cy: 610, S: 790, H: 240, sway: .05 }; head(c, "A listener is a landscape", "High land: many songs of this mood"); const songs = l => l.history.map(([u, v]) => [u, v, "#fff8e2", 4.2, .95, "land"]);
    const card = k => { c.root.querySelectorAll(".now").forEach(e => e.remove()); const l = DATA.listeners[k], e = h("div", { class: "now", style: "position:absolute;left:100px;top:300px;width:560px;font-size:34px" }, h("div", { class: "serif", style: "font-size:66px;line-height:1.05;color:var(--acc)" }, l.label), h("div", { style: "display:flex;gap:64px;margin-top:34px" }, [[l.tracks, "songs"], [l.plays, "plays"]].map(([a, b]) => h("div", "", h("div", { class: "big", style: "font-size:104px" }, fmt(a)), h("div", "dim", b)))), h("div", { class: "dim", style: "margin-top:34px" }, "Popularity of these songs, 0 to 1"), h("div", { class: "big", style: "font-size:78px" }, l.popularity.toFixed(2)), h("div", { class: "dim", style: "margin-top:28px" }, "Most common genres"), h("div", { style: "font-size:42px;margin-top:4px" }, l.genres.slice(0, 3).map(g => g.name).join(", "))); c.add(e); c.in([...e.children], { x: -24, y: 0, gap: 90, delay: 200 }); W(c).to({ land: k, view: V, axes: 1, dots: songs(l), dur: 1600 }, c.instant); };
    c.add(txt(100, 972, 30, "Real, anonymous profiles from Music4All-Onion", "cap")); card("mainstream"); c.step(() => card("niche"));
  },

  // 7. Every engine is a line through the ten songs that it would play next.
  engines(c) {
    head(c, "Four engines, four routes", "Each stop is one of the engine's ten best songs, at its own mood"); const V = { cx: 1330, cy: 640, S: 860, H: 90, p: .78, yaw: 0, sway: 0 }, Y = [274, 446, 618, 790]; W(c).to({ land: "niche", view: V }, c.instant);
    const stops = k => WHO.lists[k].map(t => ({ at: t.at, source: k })), done = [];
    const show = i => { const k = SOURCES[i]; done.push(k); const pts = q => shortest(stops(q).map(f => W(c).at(...f.at)));
      const routes = SOURCES.map((q, j) => { if (!done.includes(q)) return null; const o = (j - 1.5) * 9, p = pts(q); return { pts: [[100, Y[j] + 92], [650, Y[j] + 92], ...p.map(([x, y]) => [x + o * .4, y + o])], w: q === k ? 13 : 8, a: q === k ? 1 : .42, dur: 1700, rad: 16 }; });
      W(c).to({ land: "niche", view: V, routes, flags: stops(k).map((f, n) => ({ ...f, len: 0, r: 17, t: 700 + n * 110 })) }, c.instant);
      c.root.querySelectorAll(".eng").forEach(e => { e.style.opacity = .5; }); const e = h("div", { class: "eng " + k, style: `position:absolute;left:100px;top:${Y[i] - 34}px;width:600px;transition:opacity .4s` }, h("div", { style: "display:flex;gap:18px;align-items:center;font-size:52px;font-weight:600;color:var(--c)" }, mark(k, 42), NAMES[k]), h("div", { style: "font-size:36px;margin-top:4px" }, ENGINE[k][1])); c.add(e); c.in(e, { x: -30, y: 0 }); };
    c.add(txt(100, 976, 30, "The line only joins the stops, it is not their rank", "cap")); show(0); [1, 2, 3].forEach(i => c.step(() => show(i)));
  },

  // 8. Four routes run into one line of ten stops. The order is the real one of the demo's niche listener.
  merge(c) {
    head(c, "The mixed hybrid: they take turns"); const TX = 640, YR = [308, 488, 668, 848], SY = i => 270 + i * 72, V = { cx: 1545, cy: 600, S: 620, H: 190, p: .66, yaw: -.18, sway: 0 }, F = spread(MIX, .1).map(f => ({ ...f, len: 40, r: 20 })), used = [];
    const routes = SOURCES.map((k, i) => ({ pts: lane(-40, TX, YR[i]), w: 16, a: .4, delay: i * 90 })), set = i => W(c).to({ land: "niche", view: V, routes, flags: used, dots: [] }, i); set(c.instant);
    const L = layer(); L.append(s("path", { d: `M${TX} ${SY(0) - 26}V${SY(9) + 26}`, stroke: "var(--ink)", "stroke-width": 20, "stroke-linecap": "round" })); c.add(L); c.draw(L.firstChild, { delay: 700, dur: 900 });
    const stops = range(10).map(i => { const rep = i === 3 || i === 7, e = s("circle", { cx: TX, cy: SY(i), r: 19, fill: "var(--bg)", stroke: rep ? "var(--repeat)" : "var(--ink)", "stroke-width": 7 }); L.append(e); return e; }); c.in(stops, { delay: 900, gap: 40 });
    const cards = {}; SOURCES.forEach((k, i) => { const nm = h("div", { style: "display:flex;gap:14px;align-items:center;font-size:32px;color:var(--c);font-weight:600" }, mark(k, 32), NAMES[k]), now = h("div", { style: "font-size:41px;margin-top:6px;white-space:nowrap" }, plain(WHO.lists[k][0].title)), e = h("div", { class: k, style: `position:absolute;left:100px;top:${YR[i] - 112}px;width:500px;transition:opacity .2s;opacity:.62` }, nm, now); c.add(e); c.in(e, { x: -30, delay: 500 + i * 90 }); cards[k] = { e, now, at: 0 }; });
    const turn = k => { SOURCES.forEach(q => { cards[q].e.style.opacity = !k || q === k ? 1 : .62; }); W(c).dim(SOURCES.map(q => !k || q === k ? 1 : .4), c.instant); };
    const place = async (n, z) => { const skip = () => c.rushed >= z, rest = ms => skip() ? 0 : c.wait(ms); // S and an early key finish this step at once
      const m = MIX[n], k = m.source, card = cards[k], list = WHO.lists[k], slow = n < 3; turn(k); await rest(slow ? 350 : 120);
      for (const t of m.skipped) { const at = list.findIndex(z => z.title === t); if (at < card.at) continue; card.now.textContent = plain(t); card.now.style.textDecoration = "line-through"; const on = c.root.querySelector(`[data-song="${CSS.escape(t)}"]`); if (on) c.anim(on, [{ color: "var(--acc)" }, { color: "var(--ink)" }], { dur: slow ? 800 : 300 }); await rest(slow ? 750 : 260); card.at = at + 1; }
      card.now.style.textDecoration = ""; card.now.textContent = plain(m.title); card.at = list.findIndex(z => z.title === m.title) + 1; await rest(slow ? 350 : 100);
      const y = YR[SOURCES.indexOf(k)], d1 = TX - 100, d2 = Math.abs(SY(n) - y), pod = s("g", { class: k }, s("rect", { x: -34, y: -17, width: 68, height: 34, rx: 17, fill: "var(--c)", stroke: "var(--bg)", "stroke-width": 5 })); L.append(pod);
      if (skip()) pod.remove(); else await new Promise(done => { c.tween(slow ? 900 : 560, p => { const q = p * (d1 + d2), side = q < d1; pod.setAttribute("transform", side ? `translate(${100 + q} ${y})` : `translate(${TX} ${y + Math.sign(SY(n) - y) * (q - d1)}) rotate(90)`); if (p >= 1) { pod.remove(); done(); } }, { ease: "inout" }); });
      stops[n].setAttribute("fill", `var(--${k})`); stops[n].setAttribute("stroke", "var(--ink)"); const e = h("div", { style: `position:absolute;left:${TX + 46}px;top:${SY(n) - 27}px;font-size:42px;white-space:nowrap`, "data-song": m.title }, h("span", { class: "dim", style: "display:inline-block;width:56px;font-size:34px" }, n + 1), h("span", m.source === "repeat" ? "repeat c" : "", plain(m.title))); c.add(e); c.in(e, { x: 24, dur: 380 });
      const f = { ...F[n] }; used.push(f); W(c).flag(f, c.instant); const nx = list[card.at]; card.now.textContent = nx ? plain(nx.title) : "";
    }, go = async z => { for (const n of STAGES[z]) await place(n, z); };
    let chain = c.wait(1700).then(() => go(0)); const then = z => { chain = chain.then(() => go(z)); return chain; };
    put2(c, { delay: 900 }, 1290, 236, 32, "Where these songs lie", "cap");
    c.step(() => then(1)); c.step(() => then(2)); c.step(async () => { await then(3); turn(); put2(c, {}, 1290, 884, 48, h("span", "", "8 new, 2 familiar,", h("br"), "a reason for each"), "acc b", "line-height:1.12"); });
  },

  // ---- 9 to 12: evidence. The line of the engine in question becomes the zero line of its chart.
  rq1(c) {
    const C = PAL.day, base = 850, H1 = v => v / .15 * 470, X = (i, n) => 100 + i * 600 + n * 132, ks = [...COUNT.map(q => q[0]), "item_knn"], nm = ["Raw", "Log", "Yes / no", "ItemKNN"], col = ["#8db0e4", C.cf, "#5688d6", C.ink]; head(c, "Question 1: how should we use the count?", "NDCG@10 on new songs, higher is better");
    W(c).to({ day: 1, routes: [{ pts: lane(-40, 1960, base + 5), w: 10 }] }, c.instant); const L = layer(); c.add(L);
    const lay = (n, d0) => SETS.forEach((d, i) => bar(c, L, X(i, n), base, 104, H1(d.rq1[ks[n]].ndcg), col[n], f4(d.rq1[ks[n]].ndcg), nm[n], d0 + i * 110)); SETS.forEach((d, i) => put2(c, { delay: 200 }, X(i, 0), 926, 40, d.name, "b")); [0, 1, 2].forEach(n => lay(n, 400 + n * 200));
    const e = put2(c, { delay: 1500 }, 100, 240, 50, "The raw count is the weakest of the three.", "acc b"); c.step(() => { lay(3, 0); e.textContent = "ItemKNN is a strong rival: best recall on all three."; c.in(e, { y: 14 }); });
  },
  rq23(c) {
    head(c, "Questions 2 and 3: taste and content", "Each engine alone, against the model without it"); const C = PAL.day, L = layer(), zero = x => ({ pts: [[x + 135, 1100], [x + 135, 436]], w: 10 }); c.add(L); const lines = [null, zero(100), null, null]; W(c).to({ day: 1, routes: lines }, c.instant);
    const side = (x, k, name, claim, rows, d0) => { put2(c, { delay: d0 }, x, 246, 50, name, "serif", `color:var(--${k})`); put2(c, { delay: d0 + 1100 }, x, 318, 40, claim, "b"); rows.forEach(([t1, a, b, f, full], j) => { const y = 432 + j * 262; put2(c, { delay: d0 + 200 }, x + 152, y, 34, t1); [[a, "var(--stone)", "without"], [b, `var(--${k})`, "with"]].forEach(([v, q, w1], n) => { const yy = y + 54 + n * 76, r = s("rect", { x: x + 140, y: yy, width: v / full * 460, height: 58, fill: q }); L.append(r); c.anim(r, [{ transform: "scaleX(0)", transformOrigin: `${x + 140}px 0` }, { transform: "none", transformOrigin: `${x + 140}px 0` }], { delay: d0 + 300 + n * 180 + j * 200, dur: 900 }); put2(c, { delay: d0 + 300 }, x, yy + 10, 31, w1, "dim"); put2(c, { delay: d0 + 900 + j * 200 }, x + 160 + v / full * 460, yy + 4, 42, f(v), "b"); }); }); };
    side(100, "taste", "Taste, LFM-BeyMS", "Less mainstream, same accuracy", [["Popularity of the list, 0 to 1", LF.base.pop, LF.components.taste.pop, f3, 1], ["Accuracy, NDCG@10", LF.base.ndcg, LF.components.taste.ndcg, f4, .11]], 200);
    c.step(() => { W(c).to({ day: 1, routes: [null, lines[1], zero(1010), null] }, c.instant); side(1010, "content", "Content, Music4All-Onion", "Other songs, same accuracy", [["Popularity of the list, 0 to 1", M4.base.pop, M4.components.content.pop, f3, 1], ["Accuracy, NDCG@10", M4.base.ndcg, M4.components.content.ndcg, f4, .13]], 0); });
  },
  rq4(c) {
    const sub = head(c, "Question 4: how many familiar songs?", "From no familiar songs in the list to only familiar songs"); const base = 880, L = layer(), top = 400, tone = { yambda: "#5b2aa0", lfm: "#8d5fd0", m4a: "#b98be8" }; c.add(L); W(c).to({ day: 1, routes: [null, null, null, { pts: lane(-40, 900, base), w: 10 }] }, c.instant);
    const plot = (x0, name, key, max, ticks, f, d0) => { const X = d => x0 + d * 560, Y = v => base - v / max * (base - top); put2(c, { delay: d0 }, x0 - 96, 262, 46, name, "b"); ticks.forEach(v => { if (!v) return; L.append(s("path", { d: `M${x0} ${Y(v)}H${x0 + 560}`, stroke: "var(--line)", "stroke-width": 2 })); const e = txt(x0 - 96, Y(v) - 18, 30, f(v), "dim", "width:80px;text-align:right"); c.add(e); }); [0, .5, 1].forEach(d => c.add(mid(X(d), base + 20, 120, 30, pct(d), "dim"))); c.add(mid(X(.5), base + 62, 560, 30, "familiar songs in the list", "dim"));
      ["yambda", "lfm", "m4a"].forEach((k, i) => { const d = DATA.sets[k].delta, p = s("path", { d: line(d.map(q => [X(q.d), Y(q[key])])), fill: "none", stroke: tone[k], "stroke-width": 9, "stroke-linejoin": "round" }); L.append(p); c.draw(p, { delay: d0 + 200 + i * 160, dur: 1300 }); d.forEach(q => { const o = s("circle", { cx: X(q.d), cy: Y(q[key]), r: 9, fill: tone[k] }); L.append(o); c.in(o, { delay: d0 + 300 + q.d * 1300 }); }); const e = d.at(-1); if (key === "ndcg") put2(c, { delay: d0 + 1500 }, X(1) + 26, Y(e.ndcg) - 20 + (k === "m4a" ? 22 : k === "lfm" ? -10 : 0), 34, `${f3(e.ndcg)} ${SHORT[k]}`, "b", `color:${{ yambda: "#5b2aa0", lfm: "#7443bd", m4a: "#8a4fc9" }[k]}`); }); if (key === "disc") put2(c, { delay: d0 + 1500 }, X(1) + 26, base - 58, 34, `${pct(Math.max(...SETS.map(d => d.delta.at(-1).disc)))} or less`, "b", "color:#5b2aa0"); };
    plot(196, "Accuracy, NDCG@10", "ndcg", .45, [0, .1, .2, .3, .4], v => v.toFixed(1), 300); c.step(() => { W(c).to({ day: 1, routes: [null, null, null, { pts: lane(-40, 1960, base), w: 10 }] }, c.instant); plot(1106, "New songs in the list", "disc", 1, [0, .5, 1], pct, 0); sub.textContent = "The score climbs while the new songs go away."; sub.className = "sub acc b"; c.in(sub, { y: 14 }); });
  },
  mixed(c) {
    const C = PAL.day, base = 850, H1 = v => v / .3 * 480, X = (i, n) => 100 + i * 600 + n * 132, col = [C.cf, C.ink, C.stone, C.repeat]; head(c, "What the mixed hybrid really gives", "NDCG@10 over all songs, higher is better");
    W(c).to({ day: 1, routes: SOURCES.map((k, i) => ({ pts: lane(-40, 1960, base + 3 + i * 7), w: 5 })) }, c.instant); const L = layer(); c.add(L);
    const lay = (n, d0) => SETS.forEach((d, i) => bar(c, L, X(i, n), base, 104, H1(d.mixed[VARIANTS[n][0]].ndcg), col[n], f3(d.mixed[VARIANTS[n][0]].ndcg), "", d0 + i * 110)); SETS.forEach((d, i) => { put2(c, { delay: 300 }, X(i, 0), 892, 40, d.name, "b"); const e = put2(c, { delay: 1300 + i * 120 }, X(i, 1) - 8, base - H1(d.mixed.mixed_hybrid.ndcg) - 128, 58, gainText(d), "acc big"); e.dataset.gain = 1; });
    const key = VARIANTS.map(([, t1], n) => { const e = h("div", { style: `position:absolute;left:${[100, 452, 740, 1210][n]}px;top:958px;display:flex;gap:14px;align-items:center;font-size:33px;white-space:nowrap` }, h("i", { style: `width:32px;height:32px;background:${col[n]}` }), t1); c.add(e); if (n > 1) c.off(e); return e; }); lay(0, 300); lay(1, 600); const say = t1 => { c.root.querySelectorAll(".say").forEach(e => e.remove()); put2(c, { delay: 600 }, 100, 236, 48, t1, "acc b say"); };
    c.step(() => { lay(2, 0); c.in(key[2]); say("Without the repeat places, the gain is gone."); }); c.step(() => { lay(3, 0); c.in(key[3]); say("With the same repeats, the plain model scores higher."); });
    c.step(() => { [...c.root.children].forEach(e => e.remove()); W(c).to({ land: "niche", view: { cx: 1400, cy: 640, S: 830, H: 260 }, flags: flagged(MIX).map((f, i) => ({ ...f, t: 1100 + i * 80 })) }, c.instant); const a = h("div", { class: "serif", style: "position:absolute;left:96px;top:150px;font-size:112px;line-height:1.02;letter-spacing:-.025em;color:var(--dim)" }, "Not a more", h("br"), "accurate model."), b = h("div", { class: "serif", style: "position:absolute;left:96px;top:440px;font-size:112px;line-height:1.02;letter-spacing:-.025em" }, "A balanced list,", h("br"), "with a reason", h("br"), "for every place."); c.root.append(a, b); c.in([a, b], { y: 30, delay: 200, gap: 600 }); });
  },

  // 13. The first flag of the list is the door to the real program.
  demo(c) {
    const V = { cx: 1390, cy: 640, S: 840, H: 260 }, F = flagged(MIX); W(c).to({ land: "niche", view: { ...V, sway: 0 }, flags: F.map((f, i) => i ? { ...f, a: .55 } : { ...f, r: 34, len: 86 }) }, c.instant); head(c, "Live demo", "The same merge rule, on a real listener"); const [gx, gy] = W(c).flagAt({ ...F[0], len: 86 }); Deck.gate = [gx, gy]; c.leave(() => { Deck.gate = null; });
    DEMO_STEPS.forEach((t1, i) => { const e = h("div", { style: `position:absolute;left:100px;top:${286 + i * 88}px;font-size:47px;white-space:nowrap` }, h("span", { class: "acc big", style: "display:inline-block;width:58px" }, i + 1), t1); c.add(e); c.in(e, { x: -24, y: 0, delay: 250 + i * 90 }); }); const b = h("button", { class: "keep go", style: "position:absolute;left:100px;top:776px", onclick: () => Deck.openDemo() }, "Open the demo"); c.add(b); c.in(b, { delay: 800 }); put2(c, { delay: 1000 }, 100, 896, 32, h("span", "", "Slider, added songs and uploads:", h("br"), "demo features, not evaluated"), "cap");
    const L = layer(), o = s("circle", { cx: gx, cy: gy, r: 52, fill: "none", stroke: "var(--cf)", "stroke-width": 5 }); L.append(o); c.add(L); if (!calm) c.leave((a => () => a.cancel())(o.animate([{ r: "40px", opacity: 1 }, { r: "92px", opacity: 0 }], { duration: 2200, iterations: Infinity, easing: EASE.out })));
  },

  // 14. The same land, but only as dashed lines: not surveyed yet.
  limits(c) {
    W(c).to({ land: "repeat_heavy", view: { cx: 1550, cy: 610, S: 660, H: 220, sway: 0 }, alpha: 0, ghost: 1 }, c.instant); head(c, "Where our map ends"); LIMITS.forEach(([a, b], i) => show2(c, { x: -24, y: 0, delay: 250 + i * 160 }, 100, 262 + i * 176, 860, h("div", { class: "acc", style: "font-size:34px;font-weight:600" }, a), h("div", { style: "font-size:46px;line-height:1.15;margin-top:4px;white-space:nowrap" }, b)));
  },

  // 15. The land of the opening, now with the four routes across it.
  close(c) {
    const V = { ...TITLE_VIEW, sway: 0 }, U = [-.02, .16, .34, .52, .7, .88, 1.04], lanes = instant => { W(c).to({ land: "repeat_heavy", view: V, dots: landDots("#fff8e2", 1.9, .6) }, instant); const pts = SOURCES.map((k, j) => ({ pts: [[2000, 250 + j * 24], ...[...U].reverse().map((u, n) => { const [x, y] = W(c).at(u, .62 - j * .13 + Math.sin(n * 1.3 + j) * .05); return [x, y - 6]; })], w: 11, delay: 900 + j * 200, dur: 1700 })); W(c).to({ land: "repeat_heavy", view: V, dots: "keep", routes: pts }, instant); }; lanes(c.instant); const t0 = head(c, "What to remember");
    const A = REMEMBER.map(([a, b], i) => show2(c, { x: -24, y: 0, delay: 300 + i * 260 }, 100, 246 + i * 218, 700, h("div", { class: "serif", style: "font-size:56px;line-height:1.08;white-space:nowrap" }, a), h("div", { class: "dim", style: "font-size:34px;margin-top:8px;white-space:nowrap" }, b)));
    c.step(() => { A.forEach(e => e.remove()); c.root.querySelector(".name").textContent = "Where the routes go next"; NEXT.forEach((t1, i) => { const k = ["cf", "repeat", "acc"][i]; show2(c, { x: -24, y: 0, delay: 150 + i * 160 }, 100, 260 + i * 118, 760, h("div", { class: k === "acc" ? "" : k, style: "display:flex;gap:24px;align-items:center;font-size:46px;white-space:nowrap" }, h("span", { style: "width:46px;height:12px;border-radius:6px;background:var(--c, var(--acc))" }), t1)); }); show2(c, { delay: 800 }, 96, 690, 800, h("div", { class: "serif", style: "font-size:82px;line-height:1.06;letter-spacing:-.02em" }, "A play count", h("br"), "is where taste starts,", h("br"), "not where it ends.")); });
  },

  questions(c) {
    W(c).to({ land: "mainstream", view: { cx: 1330, cy: 750, S: 1000, H: 320, yaw: .3, sway: .12 } }, c.instant); const a = h("h1", { class: "serif", style: "position:absolute;left:88px;top:92px;font-size:216px;line-height:1;letter-spacing:-.035em" }, "Questions?"), b = txt(100, 334, 34, "Another listener, another land", "cap"); c.root.append(a, b); c.in([a, b], { y: 30, delay: 200, gap: 200 });
    [["Answers", () => Deck.board(true)], ["Research questions", () => Deck.jump("paths")], ["Results", () => Deck.jump("mixed")], ["Demo", () => Deck.openDemo()]].forEach(([t1, act], i) => { const e = h("button", { class: "keep go" + (i ? " line" : ""), style: `position:absolute;left:100px;top:${470 + i * 112}px`, onclick: act }, t1); c.add(e); c.in(e, { x: -20, y: 0, delay: 600 + i * 90 }); });
  }
};
Deck.start({ world, scenes });
