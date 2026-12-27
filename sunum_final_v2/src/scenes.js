"use strict";
const HV = DATA.listeners.repeat_heavy;
const head = (c, title, sub) => { const e = [h("h1", "name", title), sub && h("div", "sub", sub)].filter(Boolean); c.root.append(...e); return e[1]; };
const after = (c, node) => { c.add(node); return node; };

const scenes = {
  // 1. One listener as counted plays: each bar is a song, its height is the real number of plays. It is not an audio signal, and the caption says so.
  title(c) {
    c.root.append(h("h1", { style: "position:absolute;left:84px;top:52px;font-size:216px;font-weight:600;line-height:.96;letter-spacing:-.052em" }, "Beyond", h("br"), "Listening Counts"), txt(98, 506, 45, "A multi-dataset study of taste-aware hybrid music recommendation", "dim"));
    const songs = PLAYS.map((n, i) => ({ n, e: HV.history[i][1] })).sort((a, b) => a.e - b.e), mid0 = 768, k = 1.5, X = i => 96 + i * 1728 / (songs.length - 1), top = songs.reduce((m, q, i) => q.n > songs[m].n ? i : m, 0);
    const L = layer(), all = s("path", { stroke: "var(--ink)", "stroke-width": 3.1, fill: "none" }), one = s("path", { stroke: "var(--lime)", "stroke-width": 7, fill: "none" }); L.append(all, one); c.add(L);
    const bar = (i, p) => { const q = Math.max(1.5, songs[i].n * k * p); return `M${X(i).toFixed(1)} ${(mid0 - q).toFixed(1)}V${(mid0 + q).toFixed(1)}`; };
    c.tween(1500, p => { const grow = i => clamp(p * 1.7 - i / songs.length * .7); all.setAttribute("d", songs.map((q, i) => i === top ? "" : bar(i, grow(i))).join("")); one.setAttribute("d", bar(top, grow(top))); }, { ease: "out", delay: 200 });
    const note = [txt(X(top) + (X(top) > 1300 ? -330 : 22), mid0 - 190, 31, h("span", "", h("b", "n", songs[top].n), " plays of one song"), "", X(top) > 1300 ? "width:308px;text-align:right" : "")]; note[0].style.color = "var(--lime)"; c.root.append(...note); c.in(note, { delay: 1300, dur: 400 });
    c.root.append(txt(98, 966, 30, h("span", "", h("b", "", "Group A"), "  Merve Selçuk, Abdullah Avcı, Aslıgül Tercüman")), h("div", { class: "dim", style: "position:absolute;right:96px;top:966px;font-size:27px;white-space:nowrap" }, `${songs.length} songs of one real listener, calm to energetic. Bar height is plays, not sound.`));
  },

  // 8. The merge as a diagram: four ranked candidate lists, one rule, one list of ten. Everything on it is the real list of the niche listener.
  merge(c) {
    head(c, "Mixed hybrid: four rankings, one list", `A real listener from Music4All-Onion with ${WHO.tracks} songs and ${WHO.plays} plays`);
    const X = [96, 410, 724, 1038], HOW = { cf: "Similar listeners", taste: "Fewer very popular songs", content: "Genre and audio features", repeat: "Ranked by the same model" }, T0 = 224;
    [["Candidates: songs new to this listener", 96, 920], ["Songs already played", 1038, 336], ["Final list", 1420, 404]].forEach(([t, x, w]) => c.root.append(h("div", { class: "pool", style: `left:${x}px;top:${T0}px;width:${w}px` }, t)));
    const E = {}; SOURCES.forEach((k, i) => { const rows = WHO.lists[k].slice(0, 8).map((q, n) => h("li", { class: "row", "data-title": q.title }, h("i", "", n + 1), plain(q.title))); E[k] = { el: h("section", { class: "engine " + k, style: `left:${X[i]}px;top:${T0 + 68}px;${k === "repeat" ? "width:336px" : ""}` }, h("h2", "", mark(k, 32), NAMES[k]), h("p", "", HOW[k]), h("ol", "", rows)), rows, at: 0 }; c.root.append(E[k].el); });
    const F = range(10).map(i => { const held = i === 3 || i === 7; const m = mark("repeat", 30); m.classList.add("held"); return h("li", held ? "repeat" : "", h("b", "", i + 1), held && m, held && h("em", "", "kept for a familiar song")); }), list = h("ol", { class: "final", style: `top:${T0 + 68}px` }, F); c.root.append(list);
    const slot = (name, at) => h("div", "slots", h("span", { class: "dim", style: "width:330px" }, name), range(10).map(i => at.includes(i + 1) ? mark("repeat", 27) : h("u")));
    c.root.append(h("div", { class: "rule", style: "left:96px" }, h("b", "", h("i", "", 1), "Take turns"), h("span", "", "From left to right, one song each")), h("div", { class: "rule", style: "left:560px" }, h("b", "", h("i", "", 2), "Skip duplicates"), h("span", "", "The method offers its next song")), h("div", { class: "rule", style: "left:1038px" }, h("b", "", h("i", "", 3), "Keep places for familiar songs"), h("div", { style: "margin-top:7px;display:grid;gap:5px" }, slot("Music4All, LFM-BeyMS", [4, 8]), slot("Yambda-50M", [3, 6, 9]))));

    const turn = k => SOURCES.forEach(q => E[q].el.classList.toggle("rest", !!k && q !== k));
    const place = async (n, z) => { const skip = () => c.instant || c.rushed >= z, rest = ms => skip() ? 0 : c.wait(ms), m = MIX[n], e = E[m.source], slow = n < 3; // S finishes this step at once
      turn(m.source); await rest(slow ? 380 : 140);
      for (; e.rows[e.at].dataset.title !== m.title; e.at++) { e.rows[e.at].classList.add("no"); await rest(slow ? 420 : 170); }
      const row = e.rows[e.at++], li = F[n]; row.classList.add("yes");
      if (!skip()) { const i = e.at - 1, x0 = X[SOURCES.indexOf(m.source)], y0 = T0 + 68 + row.offsetTop, x1 = 1420 + 50, y1 = T0 + 68 + li.offsetTop, chip = h("div", "chip " + m.source, plain(m.title)); c.add(chip); await new Promise(done => c.tween(slow ? 620 : 380, p => { chip.style.transform = `translate(${lerp(x0, x1, p)}px,${lerp(y0, y1, p)}px)`; if (p >= 1) { chip.remove(); done(); } })); }
      li.replaceChildren(h("b", "", n + 1), mark(m.source, 30), plain(m.title)); await rest(slow ? 250 : 60); };
    const go = async z => { for (const n of STAGES[z]) await place(n, z); turn(); }; let chain = c.wait(700).then(() => go(0)); const then = z => (chain = chain.then(() => go(z)));
    c.step(() => then(1)); c.step(() => then(2)); c.step(async () => { await then(3); const e = after(c, h("div", { style: "position:absolute;left:1420px;top:846px;width:404px;height:46px;display:flex;align-items:center;justify-content:center;background:var(--lime);font-size:29px;font-weight:600;white-space:nowrap" }, "8 new songs, 2 familiar")); c.in(e, { dur: 300 }); });
  },

  // 12. Four rows, three datasets, one common scale from zero. The thin line repeats the baseline through all rows.
  mixed(c) {
    head(c, "The gain comes from the repeat places", "NDCG@10 over all songs, higher is better. Percentages: against collaborative filtering"); const X = i => 640 + i * 410, K = 880, Y = r => 312 + r * 124, H = 66;
    const ROWS = [["base_cf", "Collaborative filtering", ["cf"], "Baseline, 10 new songs"], ["mixed_hybrid", "Mixed hybrid", SOURCES, "2 familiar songs in ten, 3 on Yambda"], ["mixed_no_repeat", "Mix without repeats", ["cf", "taste", "content"], "10 new songs"], ["repeat_delta_matched", "Collaborative + repeats", ["cf", "repeat"], "As many familiar songs as the mix"]];
    const L = layer(); c.add(L); SETS.forEach((d, i) => { c.root.append(txt(X(i), 226, 37, d.name, "b")); const x = X(i) + d.mixed.base_cf.ndcg * K; L.append(s("path", { d: `M${X(i)} ${Y(0) - 16}V${Y(3) + H + 16}`, stroke: "var(--ink)", "stroke-width": 3 }), s("path", { d: `M${x} ${Y(0) - 16}V${Y(3) + H + 16}`, stroke: "var(--cf)", "stroke-width": 2.5, "stroke-dasharray": "3 8" })); });
    const row = (r, delay = 0) => { const [key, name, src, sub] = ROWS[r], col = src.length > 2 ? "var(--ink)" : "var(--cf)", lab = h("div", { class: "who", style: `top:${Y(r) - 8}px` }, h("b", "", name, h("span", { style: "display:flex;gap:7px;margin:0 0 0 8px" }, src.map(k => mark(k, 25)))), h("span", "", sub)); c.add(lab); c.in(lab, { delay, dur: 350 });
      SETS.forEach((d, i) => { const v = d.mixed[key].ndcg, b = s("rect", { x: X(i), y: Y(r), width: v * K, height: H, fill: col }), t = txt(X(i) + v * K + 14, Y(r) + 9, 40, f3(v), "n b"); L.append(b); c.add(t); c.anim(b, [{ transform: "scaleX(0)", transformOrigin: `${X(i)}px 0` }, { transform: "none", transformOrigin: `${X(i)}px 0` }], { delay: delay + i * 70, dur: 650 }); c.in(t, { delay: delay + 450 + i * 70, dur: 250 });
        if (key === "mixed_hybrid") { const g = txt(X(i) + 13, Y(r) + 14, 33, gainText(d), "n b"); g.style.color = "var(--lime)"; c.add(g); c.in(g, { delay: delay + 650, dur: 250 }); } }); };
    row(0, 100); row(1, 500); c.step(() => row(2)); c.step(() => row(3));
    c.step(() => { const e = after(c, h("div", "claim", h("span", "", "A balanced list we can explain."), h("span", "", "Not a more accurate model."))); c.in(e, { dur: 350 }); });
    c.root.append(h("div", { class: "dim", style: "position:absolute;left:98px;top:784px;font-size:27px;line-height:1.36;white-space:nowrap" }, "Dotted line: collaborative filtering. The mix differs from both collaborative rows significantly on all three datasets.", h("br"), "Yambda-50M has no content data, so its mix has three methods."));
  }
};

Deck.start({ scenes, tone: { title: "graphite" } });
