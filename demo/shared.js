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

  // ---- The landscape: valence runs left to right, energy bottom to top.
  const W = 900, H = 600, SPILL = .2; // SPILL: how far the smoothing is drawn past the ends of the scales
  const px = v => v * W, py = e => (1 - e) * H;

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
  // The smoothing runs past the ends of the scales and fades there, so the landscape has no hard edge.
  const LEVELS = [.04, .1, .18, .27, .37, .48, .59, .7, .81, .91];
  function terrain(known, n, spill) {
    const step = 1 / n, k = 1 / (2 * .07 * .07), m = Math.round(n * (1 + 2 * spill)), at = i => i * step - spill, z = [];
    let peak = 0;
    for (let j = 0; j <= m; j++) for (let i = 0; i <= m; i++) {
      let d = 0;
      for (const [v, e] of known) d += Math.exp(-((v - at(i)) ** 2 + (e - at(j)) ** 2) * k);
      z.push(d); if (d > peak) peak = d;
    }
    const g = svg("g", { class: "terrain", "aria-hidden": "true" }), P = c => `${px(c[0]).toFixed(1)} ${py(c[1]).toFixed(1)}`;
    LEVELS.forEach((share, l) => {
      const level = share * peak;
      let area = "", line = "";
      for (let j = 0; j < m; j++) for (let i = 0; i < m; i++) {
        const c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]].map(([a, b]) => [at(a), at(b), z[b * (m + 1) + a]]), poly = [], cuts = [];
        for (let q = 0; q < 4; q++) {
          const a = c[q], b = c[(q + 1) % 4];
          if (a[2] >= level) poly.push(a);
          if ((a[2] >= level) !== (b[2] >= level)) { const f = (level - a[2]) / (b[2] - a[2]), x = [a[0] + f * (b[0] - a[0]), a[1] + f * (b[1] - a[1])]; poly.push(x); cuts.push(x); }
        }
        if (poly.length) area += "M" + poly.map(P).join("L") + "Z";
        for (let q = 0; q + 1 < cuts.length; q += 2) line += `M${P(cuts[q])}L${P(cuts[q + 1])}`;
      }
      const tint = `color-mix(in oklab, var(--high) ${Math.round((l + 1) / LEVELS.length * 100)}%, var(--low))`;
      g.append(svg("path", { d: area, class: "layer", style: `fill:${tint};stroke:${tint}` }), svg("path", { d: line, class: "contour" }));
    });
    return g;
  }

  const MOODS = [["energetic_intense", "Intense", 0, 1], ["energetic_bright", "Happy and energetic", 1, 1], ["calm_melancholic", "Melancholic", 0, 0], ["calm_bright", "Relaxed", 1, 0]];
  // Draws the scales once and returns the layers that a page fills. Names and scales stay outside the data.
  function plate(node, labelled) {
    node.setAttribute("viewBox", labelled ? "-40 -50 980 704" : `0 0 ${W} ${H}`);
    const layer = { land: svg("g", {}), quads: svg("g", {}), roads: svg("g", {}), ghosts: svg("g", {}), marks: svg("g", {}), names: svg("g", {}), regions: {} }, over = svg("g", {});
    node.replaceChildren(layer.land);
    if (labelled) {
      over.append(svg("path", { d: `M${W / 2} 0V${H}M0 ${H / 2}H${W}`, class: "border" }), svg("rect", { width: W, height: H, class: "frame" }));
      for (const [v, anchor] of [[0, "start"], [.5, "middle"], [1, "end"]]) over.append(svg("text", { x: px(v), y: H + 17, "text-anchor": anchor, class: "tick" }, v));
      for (const e of [0, .5, 1]) over.append(svg("text", { x: -8, y: Math.max(11, py(e) + (e ? 4 : 0)), "text-anchor": "end", class: "tick" }, e));
      over.append(svg("text", { x: W / 2, y: H + 39, "text-anchor": "middle" }, "Valence, sad to happy"), svg("text", { x: -14, y: H * .75, "text-anchor": "middle", transform: `rotate(-90 -14 ${H * .75})` }, "Energy, calm to energetic"));
      for (const [id, label, right, top] of MOODS) { const text = svg("text", { x: right ? W : 0, y: top ? -14 : H + 46, "text-anchor": right ? "end" : "start", class: "region" }, label); layer.regions[id] = text; over.append(text); }
    }
    node.append(layer.quads, over, layer.roads, layer.ghosts, layer.marks, layer.names);
    return layer;
  }
  // A new landscape fades in over the old one, so a change of listener reads as a change of place.
  function land(layer, known, dots) {
    const g = terrain(known, dots ? 60 : 30, dots ? SPILL : 0), old = [...layer.land.children], calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
    if (dots) for (const [v, e] of known) g.append(svg("circle", { cx: px(v), cy: py(e), r: 2, class: "known" }));
    layer.land.append(g);
    const clear = () => old.forEach(o => o.remove());
    if (!old.length || calm || !g.animate) return clear();
    for (const o of old) o.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 520, fill: "forwards", easing: "cubic-bezier(.23,1,.32,1)" });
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
  let user = [params.get("user"), stored("demo_user"), "playlist", Object.keys(users)[0]].find(u => u && users[u]);
  function stored(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* private window */ } }
  function link(href) {
    const [page, query] = href.split("?"), q = new URLSearchParams(query);
    if (user) q.set("user", user);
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
  // The experimental profiles give these audio values to the content step; the main ones give it genre and MFCC.
  const FEATURES = [
    ["popularity", "Popularity", 0, 1, "taste", p => (p.popularity_note || "How many listeners the track has, from 0 to 1.") + " The taste step takes points off popular tracks."],
    ["energy", "Energy", 0, 1, "", p => `From calm to energetic. It places the track on the map and drives the mood filter. ${p.audio_in_content ? "The content step and Sound match also use it." : "Sound match also uses it."}`],
    ["valence", "Valence", 0, 1, "", p => "From sad to happy. It places the track on the map and drives the mood filter." + (p.audio_in_content ? " The content step and Sound match also use it." : "")],
    ["danceability", "Danceability", 0, 1, "", p => `How easy it is to dance to. ${p.audio_in_content ? "The content step and Sound match use it." : "Only the experimental Sound match uses it."}`],
    ["tempo", "Tempo", 50, 210, "", p => `Beats per minute. ${p.audio_in_content ? "The content step and Sound match use it." : "Only the experimental Sound match uses it."}`]
  ];
  function features(profile, t) {
    const ul = el("ul", null, "features");
    for (const [name, label, low, high, method, tip] of FEATURES) {
      const range = profile.usual[name], v = t ? t[name] : range && range[1], show = x => name === "tempo" ? `${Math.round(x)}` : x.toFixed(2), at = x => Math.min(100, Math.max(0, (x - low) / (high - low) * 100));
      const li = el("li"), head = el("span", label), bar = svg("svg", { "aria-hidden": "true" });
      const used = method || (profile.audio_in_content ? "content" : "");
      if (used) head.append(" ", symbol(used, ""));
      bar.append(svg("line", { x1: 0, x2: "100%", y1: 7, y2: 7, class: "ruler" }));
      if (range) bar.append(svg("rect", { x: at(range[0]) + "%", width: at(range[2]) - at(range[0]) + "%", y: 3, height: 8, rx: 4, class: "usual" }));
      if (v !== null && v !== undefined) bar.append(svg("rect", { x: at(v) + "%", width: 4, y: 0, height: 14, rx: 2, class: "at", transform: "translate(-2 0)" }));
      li.append(head, el("b", v === null || v === undefined ? "Unknown" : show(v) + (name === "tempo" ? " BPM" : "")), bar);
      hover(li, [label, tip(profile)].concat(range ? `Usual for this listener: ${show(range[0])} to ${show(range[2])}` : []));
      if (range) li.append(el("span", `Usual: ${show(range[0])} to ${show(range[2])}`, "unseen"));
      ul.append(li);
    }
    return ul;
  }

  window.Demo = { $, el, svg, tip, hover, symbol, shape, method, plate, land, features, px, py, W, H, SPILL, MOODS, hideBubble, remember, users, params, stored, store, link, listenerSelect, setUser, button, get user() { return user; } };
})();
