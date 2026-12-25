// Shared by the three screens: helpers, the map and the selected listener.
(function () {
  "use strict";
  const params = new URLSearchParams(location.search);
  const users = (window.DEMO_DATA && window.DEMO_DATA.users) || {};
  const $ = id => document.getElementById(id);

  function el(tag, text, cls) {
    const node = document.createElement(tag);
    if (text !== undefined && text !== null) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  }
  function svg(tag, attrs, text) {
    const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
    for (const k in attrs) node.setAttribute(k, attrs[k]);
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function tip(text) {
    const b = el("button", "?", "tip");
    b.type = "button"; b.dataset.tip = text; b.setAttribute("aria-label", text);
    return b;
  }

  // ---- The atlas: valence runs left to right, energy bottom to top. One side is SIZE units long.
  const SIZE = 600;
  const px = v => v * SIZE, py = e => (1 - e) * SIZE;
  if ((window.DemoFxConfig || {}).map_grid === false) {
    const off = document.createElement("style");
    off.textContent = ".map .grid, .map .ref, .fx-cell { display: none !important; }";
    document.head.append(off);
  }
  const cell = t => "ABCDE"[Math.min(4, Math.floor(t.valence * 5))] + (5 - Math.min(4, Math.floor(t.energy * 5)));

  // One symbol per method, so the methods can be told apart without colour.
  function shape(source, r) {
    if (source === "taste") return svg("path", { d: `M0 ${-r * 1.22}L${r * 1.22} 0 0 ${r * 1.22} ${-r * 1.22} 0Z` });
    if (source === "content") return svg("rect", { x: -r * .92, y: -r * .92, width: r * 1.84, height: r * 1.84, rx: r * .12 });
    if (source === "repeat") return svg("path", { d: `M${-r * .58} ${-r}H${r * .58}L${r * 1.12} 0 ${r * .58} ${r}H${-r * .58}L${-r * 1.12} 0Z` });
    return svg("circle", { r });
  }
  function symbol(source, cls) {
    const s = svg("svg", { viewBox: "-17 -17 34 34", class: `${cls || "sym"} ${source}`, "aria-hidden": "true" });
    s.append(shape(source, 13.5));
    return s;
  }
  function method(source, name, tag) { const n = el(tag || "span", null, "method " + source); n.append(symbol(source), name); return n; }

  // Terrain: a Gaussian density (bandwidth 0.07) of the listener's known tracks, cut at ten shares of its peak.
  // Contours are lit from the upper left, as on a relief map: the ink of a line depends only on the slope there.
  const LEVELS = [.05, .12, .2, .29, .38, .48, .58, .68, .79, .9], INKS = 9;
  function terrain(known, n) {
    const h = 1 / n, k = 1 / (2 * .07 * .07), z = [];
    let peak = 0;
    for (let j = 0; j <= n; j++) for (let i = 0; i <= n; i++) {
      let d = 0;
      for (const [v, e] of known) d += Math.exp(-((v - i * h) ** 2 + (e - j * h) ** 2) * k);
      z.push(d); if (d > peak) peak = d;
    }
    if (!known.length) return svg("g", { class: "terrain", "aria-hidden": "true" });
    const g = svg("g", { class: "terrain", "aria-hidden": "true" }), P = v => (v * SIZE).toFixed(1), at = m => `${P(m[0])} ${P(1 - m[1])}`;
    LEVELS.forEach((share, l) => {
      const level = share * peak, lines = Array(INKS).fill("");
      let area = "";
      for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) {
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [a * h, b * h, z[b * (n + 1) + a]]), poly = [], cuts = [];
        for (let q = 0; q < 4; q++) {
          const a = c[q], b = c[(q + 1) % 4];
          if (a[2] >= level) poly.push(a);
          if ((a[2] >= level) !== (b[2] >= level)) { const f = (level - a[2]) / (b[2] - a[2]), m = [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]; poly.push(m); cuts.push(m); }
        }
        if (poly.length) area += "M" + poly.map(at).join("L") + "Z";
        if (cuts.length > 1) {
          const gx = c[1][2] + c[2][2] - c[0][2] - c[3][2], gy = c[2][2] + c[3][2] - c[0][2] - c[1][2], lit = (gx - gy) / (Math.hypot(gx, gy) * Math.SQRT2 || 1);
          const ink = Math.min(INKS - 1, Math.floor((lit + 1) / 2 * INKS));
          for (let q = 0; q + 1 < cuts.length; q += 2) lines[ink] += `M${at(cuts[q])}L${at(cuts[q + 1])}`;
        }
      }
      const tint = `var(--band${l}, color-mix(in oklab, var(--high) ${Math.round((l + 1) / LEVELS.length * 100)}%, var(--low)))`;
      g.append(svg("path", { d: area, class: "band-fill", style: `fill:${tint};stroke:${tint}` }));
      lines.forEach((d, ink) => { if (d) g.append(svg("path", { d, class: "contour", style: `stroke:color-mix(in oklab, var(--lit) ${[0, 4, 10, 20, 38, 66, 84, 94, 100][ink]}%, var(--shade));stroke-width:${(1.1 + Math.abs(ink - 4) * .18).toFixed(2)}` })); });
    });
    return g;
  }

  const MOODS = [["energetic_intense", "Intense", 0, 1], ["energetic_bright", "Happy and energetic", 1, 1], ["calm_melancholic", "Melancholic", 0, 0], ["calm_bright", "Relaxed", 1, 0]];
  // Draws the frame once and returns the layers that a page fills. Names and axes stay outside the data.
  function plate(node, labelled) {
    node.setAttribute("viewBox", labelled ? "-46 -34 656 672" : "0 0 600 600");
    const layer = { land: svg("g", {}), quads: svg("g", {}), roads: svg("g", {}), ghosts: svg("g", {}), marks: svg("g", {}), names: svg("g", {}), regions: {} }, over = svg("g", {});
    node.replaceChildren(svg("rect", { width: SIZE, height: SIZE, class: "sea" }), layer.land);
    if (labelled) {
      for (let i = 1; i < 5; i++) over.append(svg("path", { d: `M${i * 120} 0V600M0 ${i * 120}H600`, class: "grid" }));
      for (let i = 0; i < 5; i++) over.append(svg("text", { x: 8 + i * 120, y: 15, class: "ref" }, "ABCDE"[i]), svg("text", { x: 8, y: 32 + i * 120, class: "ref" }, i + 1));
      over.append(svg("path", { d: "M300 0V600M0 300H600", class: "border" }), svg("rect", { width: SIZE, height: SIZE, class: "frame" }));
      over.append(svg("text", { x: 300, y: -9, "text-anchor": "middle", class: "half" }, "0.5"), svg("text", { x: -7, y: 305, "text-anchor": "end" }, "0.5"));
      over.append(svg("text", { x: 318, y: 625, "text-anchor": "middle" }, "Valence, sad to happy"), svg("text", { x: -14, y: 470, "text-anchor": "middle", transform: "rotate(-90 -14 470)" }, "Energy, calm to energetic"));
      for (const [id, label, right, top] of MOODS) { const text = svg("text", { x: right ? 600 : 0, y: top ? -10 : 628, "text-anchor": right ? "end" : "start", class: "region" }, label); layer.regions[id] = text; over.append(text); }
    }
    node.append(over, layer.quads, layer.roads, layer.ghosts, layer.marks, layer.names);
    return layer;
  }
  // A new landscape fades in over the old one, so a change of listener reads as a change of place.
  function land(layer, known, dots) {
    const g = terrain(known, dots ? 64 : 30), old = [...layer.land.children], calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (dots) for (const [v, e] of known) g.append(svg("circle", { cx: px(v), cy: py(e), r: 2.1, class: "known" }));
    layer.land.append(g);
    const clear = () => old.forEach(o => o.remove());
    if (!old.length || calm || !g.animate) return clear();
    g.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 520, easing: "cubic-bezier(.23,1,.32,1)" }).onfinish = clear;
  }

  let bubble;
  function showBubble(event, lines) {
    if (!bubble) { bubble = el("div", null, "bubble"); document.body.append(bubble); }
    bubble.hidden = false;
    bubble.replaceChildren(...lines.map((l, i) => el(i ? "div" : "b", l)));
    bubble.style.left = Math.min(event.clientX + 14, innerWidth - bubble.offsetWidth - 8) + "px";
    bubble.style.top = Math.min(event.clientY + 14, innerHeight - bubble.offsetHeight - 8) + "px";
  }
  function hover(node, lines) {
    node.addEventListener("pointermove", e => showBubble(e, typeof lines === "function" ? lines() : lines));
    node.addEventListener("pointerleave", () => { if (bubble) bubble.hidden = true; });
  }
  // Keeps the address in step with the settings, so a view can be reloaded or shared.
  function remember(values) {
    const q = new URLSearchParams(location.search);
    for (const k in values) if (values[k] === null) q.delete(k); else q.set(k, values[k]);
    try { history.replaceState(null, "", "?" + q); } catch (e) { /* some browsers refuse this for local files */ }
  }
  const hideBubble = () => { if (bubble) bubble.hidden = true; };

  // The listener travels in the address, so it also works when the files are opened by double click.
  let user = [params.get("user"), stored("demo_user"), "history", "playlist", Object.keys(users)[0]].find(u => u && users[u]);
  function stored(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }
  function link(href) {
    const [page, query] = href.split("?"), q = new URLSearchParams(query);
    if (user) q.set("user", user);
    const fx = window.DemoFxConfig || {};
    if (params.get("anim") === "off" && (fx.anim_replay || fx.anim_mood || fx.anim_charts || fx.intro || fx.profile_cta)) q.set("anim", "off");
    return page + "?" + q;
  }
  function setUser(id) { user = id; store("demo_user", id); remember({ user: id }); decorate(); }
  function listenerSelect(select, onChange) {
    for (const [id, u] of Object.entries(users)) { const o = el("option", u.label); o.value = id; select.append(o); }
    select.value = user;
    select.onchange = () => { user = select.value; store("demo_user", user); remember({ user }); decorate(); onChange(user); };
  }

  if (!user) {
    const box = el("div", null, "error");
    box.append(el("h1", "The demo data did not load"), el("p", "Keep demo_data.js in the same folder as this page, then reload."));
    document.querySelector("main").replaceWith(box);
    throw new Error("demo_data.js is missing");
  }
  function decorate() {
    document.querySelectorAll("nav a").forEach(a => { a.href = link(a.getAttribute("href").split("?")[0]); });
  }
  function button(text, onclick, cls) { const b = el("button", text, cls); b.type = "button"; b.onclick = onclick; return b; }

  decorate();
  const main = document.querySelector("main"), skip = el("a", "Skip to content", "skip");
  main.id = "content"; main.tabIndex = -1; skip.href = "#content"; document.body.prepend(skip);
  // Measured features. The band is the middle half of the listener's known tracks; the marker is one track.
  // [name, label, low, high, method that uses it, explanation]
  const FEATURES = [
    ["popularity", "Popularity", 0, 1, "taste", "How many listeners the track has, from 0 to 1. The taste step takes points off popular tracks."],
    ["energy", "Energy", 0, 1, "", "From calm to energetic. It places the track on the map and drives the mood filter. Sound match also uses it."],
    ["valence", "Valence", 0, 1, "", "From sad to happy. It places the track on the map and drives the mood filter."],
    ["danceability", "Danceability", 0, 1, "", "How easy it is to dance to. Only the experimental Sound match uses it."],
    ["tempo", "Tempo", 50, 210, "", "Beats per minute. Only the experimental Sound match uses it."]
  ];
  function features(profile, t) {
    const ul = el("ul", null, "features");
    for (const [name, label, low, high, method, tip] of FEATURES) {
      const range = profile.usual[name], v = t ? t[name] : range && range[1], show = x => name === "tempo" ? `${Math.round(x)}` : x.toFixed(2), at = x => Math.min(100, Math.max(0, (x - low) / (high - low) * 100));
      const li = el("li"), head = el("span", label), bar = svg("svg", { "aria-hidden": "true" });
      if (method) head.append(" ", symbol(method, ""));
      bar.append(svg("line", { x1: 0, x2: "100%", y1: 7, y2: 7, class: "ruler" }));
      if (range) bar.append(svg("rect", { x: at(range[0]) + "%", width: at(range[2]) - at(range[0]) + "%", y: 3, height: 8, class: "usual" }));
      if (v !== null && v !== undefined) bar.append(svg("rect", { x: at(v) + "%", width: 4, y: 0, height: 14, class: "at", transform: "translate(-2 0)" }));
      li.append(head, el("b", v === null || v === undefined ? "Unknown" : show(v) + (name === "tempo" ? " BPM" : "")), bar);
      hover(li, [label, tip].concat(range ? `Usual for this listener: ${show(range[0])} to ${show(range[2])}` : []));
      if (range) li.append(el("span", `Usual: ${show(range[0])} to ${show(range[2])}`, "unseen"));
      ul.append(li);
    }
    return ul;
  }

  window.Demo = { $, el, svg, tip, hover, symbol, shape, method, plate, land, features, cell, px, py, MOODS, hideBubble, remember, users, params, stored, store, link, listenerSelect, setUser, button, get user() { return user; } };
})();
