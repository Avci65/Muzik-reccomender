// recommend.html: the selected track opens inside the list, with its reason, its features and "Enter the track", which
// shows it as a 3D world (features/world.js, features/world-gl.js). Flag: track_world.
// It reads the page's own compute(), why() and spread(); no list, rank or number is changed.
// Load after features/feedback.js and features/view.js.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {}, $ = id => document.getElementById(id), root = document.documentElement;
  const stop = $("stop"), list = $("rows"), headline = document.querySelector(".headline"), main = document.querySelector("main");
  if (!config.track_world || !stop || !list || !headline || typeof window.compute !== "function" || !window.Demo) return;
  const { el, button, symbol } = window.Demo, i18n = window.DemoFx && window.DemoFx.i18n;
  const turkish = !!i18n && i18n.lang === "tr", L = (en, tr) => turkish ? tr : en, T = text => i18n ? i18n.t(text) : text;
  const still = matchMedia("(prefers-reduced-motion: reduce)"), quiet = () => still.matches || new URLSearchParams(location.search).get("anim") === "off";

  const style = el("link");
  style.rel = "stylesheet";
  style.href = document.currentScript.src.replace(/[^/]*$/, "") + "track.css";
  document.head.append(style);

  // ---- How many of the ten come from each method
  const counts = el("p", null, "fx-counts");
  counts.setAttribute("translate", "no");
  list.before(counts);
  function drawCounts() {
    const now = compute().now;
    counts.replaceChildren(...Object.keys(SOURCE).map(s => { const n = el("span"); n.append(symbol(s), ` ${T(SOURCE[s])} `, el("b", now.filter(t => t.source === s).length)); return n; }));
  }

  // ---- The details of the selected track move from above the list into its row, and back before the page redraws.
  let features = null; // null: shown in the detailed view when there is room
  let home = null;
  function unfold() {
    const li = list.querySelector("li.sel");
    if (!li || sel.gone) return;
    const t = compute().now[sel.i], story = stop.querySelector(".story"), badge = stop.querySelector(".by > span"), strip = stop.querySelector(".strip");
    if (!t || !story) return;
    const foot = el("div", null, "fx-foot"), shown = () => features === null ? !root.classList.contains("fx-simple") && innerHeight >= 840 : features;
    const more = button(L("Track features", "Şarkı özellikleri"), () => { features = !shown(); show(); });
    const show = () => { more.setAttribute("aria-pressed", String(shown())); stop.classList.toggle("fx-features", shown()); };
    if (window.Worlds) foot.append(button(L("Enter the track", "Şarkıya gir"), () => open(t, sel.i), "main fx-enter"));
    if (strip) foot.append(more);
    if (badge) { home = { badge, parent: badge.parentNode, next: badge.nextSibling }; foot.append(badge); }
    story.after(foot);
    show();
    li.append(stop);
    stop.classList.add("fx-in-row");
  }
  function fold() {
    stop.classList.remove("fx-in-row", "fx-features");
    if (home && stop.contains(home.badge)) home.parent.insertBefore(home.badge, home.next);
    home = null;
    const foot = stop.querySelector(".fx-foot");
    if (foot) foot.remove();
    if (stop.parentNode !== headline.parentNode) headline.before(stop);
  }
  stop.addEventListener("click", e => { if (stop.classList.contains("fx-in-row")) e.stopPropagation(); });
  const pageRender = window.render;
  window.render = function () {
    const inside = stop.contains(document.activeElement);
    fold();
    const out = pageRender.apply(this, arguments);
    unfold();
    drawCounts();
    if (inside) { const b = list.querySelector("li.sel .name button"); if (b) b.focus({ preventScroll: true }); }
    return out;
  };

  // ---- The 3D world: a layer over the page, under the top bar.
  let scene = null, theme = null, box = null, parts = null, failed = false;
  function build() {
    box = el("div", null, "fx-world");
    box.hidden = true;
    box.setAttribute("translate", "no");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", L("Track world", "Şarkının dünyası"));
    const trail = el("nav", null, "fx-crumbs"), crumbs = el("ol"), lens = el("div", null, "fx-lens"), labels = el("div", null, "tags3d"), panel = el("section", null, "fx-world-panel");
    trail.setAttribute("aria-label", L("Where you are", "Neredesin"));
    trail.append(button(L("Back", "Geri"), () => scene.back()), crumbs);
    const small = (text, label, act) => { const b = button(text, act); b.setAttribute("aria-label", label); return b; };
    lens.append(small("−", L("Zoom out", "Uzaklaş"), () => scene.zoom(1.25)), small("+", L("Zoom in", "Yakınlaş"), () => scene.zoom(.8)), button(L("Reset view", "Görünümü sıfırla"), () => scene.reset()));
    box.append(labels, trail, panel, lens);
    document.body.append(box);
    parts = { labels, crumbs, panel };
  }
  function create() {
    if (scene) scene.destroy();
    const before = box.querySelector("canvas"), canvas = el("canvas");
    if (before) before.remove();
    canvas.tabIndex = 0;
    canvas.setAttribute("role", "img");
    canvas.setAttribute("aria-label", L("3D view of the track. Arrow keys turn it, plus and minus zoom.", "Şarkının 3B görünümü. Ok tuşları çevirir, artı ve eksi yakınlaştırır."));
    box.prepend(canvas);
    theme = root.dataset.theme;
    scene = window.Worlds.create({
      canvas, ...parts, theme, still: quiet(), method: s => T(LONG[s]), explain: t => why(compute(), t).map(T), linked: window.linked,
      spotify: t => { const a = window.spotify(t, "listen"); a.append(L("Open in Spotify", "Spotify'da aç")); return a; },
      onClose: close, onLost: () => { failed = true; close(); }
    });
    return !!scene;
  }
  function open(t, i) {
    if (failed) return;
    if (!box) build();
    if (window.DemoFx.view) window.DemoFx.view.close();
    box.hidden = false;
    root.classList.add("fx-in-track");
    main.inert = true;
    if ((!scene || theme !== root.dataset.theme) && !create()) {
      failed = true;
      close();
      const b = stop.querySelector(".fx-enter");
      if (b) { b.disabled = true; b.textContent = L("3D is not available in this browser", "Bu tarayıcıda 3B açılamıyor"); }
      return;
    }
    const c = compute(), shown = c.now.map((x, n) => ({ x, n })).filter(o => known(o.x)), pos = spread(shown.map(o => o.x)), places = [];
    shown.forEach((o, n) => { places[o.n] = [pos[n].x / 600, 1 - pos[n].y / 600]; });
    scene.update({ data: c.data, tracks: c.now, places, sel: i, mood: null, only: null });
    scene.start();
    scene.open(t, i);
  }
  // From the map: the screen opens out of the star that was double-clicked, while the camera flies to the track.
  function enter(i, x, y) {
    const t = compute().now[i];
    if (!t) return;
    if (sel.gone || sel.i !== i) { sel = { i }; window.render(); }
    open(t, i);
    if (box.hidden || quiet() || !box.animate) return;
    const r = box.getBoundingClientRect(), at = `at ${x - r.left}px ${y - r.top}px`;
    box.animate([{ clipPath: `circle(14px ${at})` }, { clipPath: `circle(${Math.hypot(r.width, r.height)}px ${at})` }], { duration: 750, easing: "cubic-bezier(.6,0,.3,1)" });
  }
  function close() {
    if (scene) scene.stop();
    if (box) box.hidden = true;
    root.classList.remove("fx-in-track");
    main.inert = false;
    const b = stop.querySelector(".fx-enter");
    if (b) b.focus({ preventScroll: true });
  }
  const leave = () => { if (box && !box.hidden) { scene.close(); close(); } };
  document.querySelector("nav").addEventListener("click", e => { if (e.target.closest(".fx-tabs, .fx-flip")) leave(); }, true);
  new MutationObserver(() => { // the colours belong to the scene, so a new theme starts it again on the same track
    if (box && !box.hidden && theme !== root.dataset.theme) { const t = compute().now[sel.i]; if (t) open(t, sel.i); }
  }).observe(root, { attributes: true, attributeFilter: ["data-theme"] });

  (window.DemoFx = window.DemoFx || {}).track = { fold, enter, open: () => { const t = compute().now[sel.i]; if (t && !sel.gone) open(t, sel.i); }, close: leave, get scene() { return scene; } };
  window.render();
  if (new URLSearchParams(location.search).get("track") === "open") addEventListener("load", () => window.DemoFx.track.open()); // for rehearsal
})();
