// Top bar on every page: language and colour theme as icon buttons with a small menu. Flag: toolbar.
// The choice is kept by features/i18n.js and features/theme.js, so it holds on all three pages.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {};
  const nav = document.querySelector("nav");
  if (!config.toolbar || !nav) return;
  const fx = window.DemoFx = window.DemoFx || {};
  const me = document.currentScript;
  const style = document.createElement("link");
  style.rel = "stylesheet";
  style.href = me.src.replace(/[^/]*$/, "") + "toolbar.css";
  document.head.append(style);

  const bar = document.createElement("div");
  bar.className = "fx-bar";
  nav.append(bar);
  document.documentElement.classList.add("fx-has-bar");

  const svg = body => `<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="1.7">${body}</svg>`;
  const GLOBE = svg('<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3c3 3 3 15 0 18M12 3c-3 3-3 15 0 18"/>');
  const PALETTE = svg('<circle cx="12" cy="12" r="9"/><path d="M12 3a9 9 0 0 1 0 18z" fill="currentColor" stroke="none"/>');
  const menus = [];
  const closeAll = () => { for (const m of menus) { m.list.hidden = true; m.button.setAttribute("aria-expanded", "false"); } };

  function menu(label, icon, options, current, choose) {
    const box = document.createElement("div"), button = document.createElement("button"), list = document.createElement("div");
    box.className = "fx-drop";
    button.type = "button";
    button.innerHTML = icon;
    button.title = label;
    button.setAttribute("aria-label", label);
    button.setAttribute("aria-expanded", "false");
    list.className = "fx-menu";
    list.hidden = true;
    const items = options.map(([value, text, name]) => {
      const item = document.createElement("button");
      item.type = "button";
      item.textContent = text;
      if (name) item.setAttribute("translate", "no");
      item.onclick = () => { closeAll(); choose(value); };
      list.append(item);
      return [value, item];
    });
    button.onclick = () => {
      const show = list.hidden;
      closeAll();
      if (!show) return;
      for (const [value, item] of items) item.setAttribute("aria-pressed", String(value === current()));
      list.hidden = false;
      button.setAttribute("aria-expanded", "true");
    };
    box.append(button, list);
    bar.append(box);
    menus.push({ button, list });
  }

  if (config.i18n) menu("Language", GLOBE, [["en", "English", true], ["tr", "Türkçe", true]],
    () => document.documentElement.lang === "tr" ? "tr" : "en",
    lang => {
      try { localStorage.setItem("demo_lang", lang); } catch (e) { /* private window */ }
      const q = new URLSearchParams(location.search);
      q.set("lang", lang);
      location.search = "?" + q; // reload, so that every text on the page is in the chosen language
    });
  if (fx.theme) menu("Colour theme", PALETTE, [["white", "White"], ["dark", "Dark"]], () => fx.theme.name, fx.theme.set);

  document.addEventListener("click", e => { if (!bar.contains(e.target)) closeAll(); });
  document.addEventListener("keydown", e => { if (e.key === "Escape") closeAll(); });
  fx.toolbar = { bar };
})();
