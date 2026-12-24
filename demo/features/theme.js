// Optional look features. Each one is off unless its flag in window.DemoFxConfig is true:
//   theme: white (the default) or dark, chosen with ?theme=white|dark and kept in localStorage "demo_theme".
//   fit:   tighter layout for short screens such as a 1366x768 projector (features/fit.css).
// The stylesheets are added from here, so with both flags off the pages are exactly as before.
// Load after style.css and fx_config.js, preferably in <head> to avoid a flash of the dark look.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {};
  if (!config.theme && !config.fit) return;
  const fx = window.DemoFx = window.DemoFx || {};
  const me = document.currentScript, base = me ? me.src.replace(/[^/]*$/, "") : "features/";

  function addStyle(file) {
    const link = document.createElement("link");
    link.rel = "stylesheet";
    link.href = base + file;
    document.head.append(link);
  }

  if (config.fit) { addStyle("fit.css"); fx.fit = { on: true }; }
  if (!config.theme) return;

  const KEY = "demo_theme", NAMES = ["white", "dark"]; // both are drawn by theme.css; the first is the default
  const meta = document.querySelector('meta[name="theme-color"]'), META = { white: "#ffffff", dark: "#0d0f12" };
  let current = NAMES[0];

  function stored() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function store(name) { try { localStorage.setItem(KEY, name); } catch (e) { /* private window */ } }

  function apply(name) {
    current = name;
    document.documentElement.dataset.theme = name;
    if (meta) meta.content = META[name];
  }

  // For a settings control: DemoFx.theme.set("white" | "dark").
  function set(name) {
    if (!NAMES.includes(name)) return;
    store(name);
    apply(name);
    // A ?theme= left in the address would win over the new choice on reload.
    const q = new URLSearchParams(location.search);
    if (!q.has("theme")) return;
    q.delete("theme");
    try { history.replaceState(null, "", "?" + q); } catch (e) { /* some browsers refuse this for local files */ }
  }

  const asked = new URLSearchParams(location.search).get("theme"), saved = stored();
  if (NAMES.includes(asked)) store(asked);
  addStyle("theme.css");
  apply(NAMES.includes(asked) ? asked : NAMES.includes(saved) ? saved : NAMES[0]);
  fx.theme = { set, get name() { return current; } };
})();
