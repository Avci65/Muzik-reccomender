// recommend.html: a simple view for a listener (default) and a "How it works" view with every detail.
// In the detailed view the sections from the bottom of the page open as panels from buttons in the top bar.
// Only what is visible changes: no list, number or setting is touched. Flag: views. ?view=explain starts detailed.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {};
  const nav = document.querySelector("nav"), rows = document.getElementById("rows"), title = nav && nav.querySelector("b");
  if (!config.views || !nav || !rows || !title) return;
  const root = document.documentElement, me = document.currentScript;
  const style = document.createElement("link");
  style.rel = "stylesheet";
  style.href = me.src.replace(/[^/]*$/, "") + "view.css";
  document.head.append(style);

  const make = (tag, text, cls) => {
    const node = document.createElement(tag);
    if (tag === "button") node.type = "button";
    if (text) node.textContent = text;
    if (cls) node.className = cls;
    return node;
  };

  rows.after(make("p", "What you change here is a demo feature and was not evaluated. The report covers only list 1 with the standard settings.", "fx-note sub small"));

  const tabs = make("div", "", "fx-tabs");
  title.after(tabs);
  const PANELS = [["compare", "Compare"], ["built", "How it was built"]];
  const buttons = new Map();
  let shown = null;

  function close() {
    if (!shown) return;
    const panel = document.getElementById(shown);
    buttons.get(shown).setAttribute("aria-pressed", "false");
    shown = null;
    panel.classList.remove("fx-open");
    panel.open = false;
  }
  function open(id) {
    const panel = document.getElementById(id);
    if (!panel) return;
    close();
    if (!panel.querySelector(":scope > .fx-close")) {
      const i18n = window.DemoFx && window.DemoFx.i18n;
      const x = make("button", i18n ? i18n.t("Close") : "Close", "fx-close");
      x.onclick = () => { close(); buttons.get(id).focus(); };
      panel.querySelector("summary").after(x);
      panel.querySelector("summary").addEventListener("click", e => {
        if (!panel.classList.contains("fx-open")) return;
        e.preventDefault();
        close();
      });
    }
    panel.classList.add("fx-open");
    panel.open = true;
    panel.scrollTop = 0;
    shown = id;
    buttons.get(id).setAttribute("aria-pressed", "true");
  }
  for (const [id, text] of PANELS) {
    const button = make("button", text);
    button.setAttribute("aria-pressed", "false");
    button.onclick = () => shown === id ? close() : open(id);
    buttons.set(id, button);
    tabs.append(button);
  }

  const flip = make("button", "", "fx-flip");
  const bar = nav.querySelector(".fx-bar");
  if (bar) bar.prepend(flip); else nav.append(flip);

  let view = "simple";
  function set(name) {
    view = name;
    close();
    root.classList.toggle("fx-simple", name === "simple");
    root.classList.toggle("fx-explain", name === "explain");
    flip.textContent = name === "simple" ? "How it works" : "Simple view";
    if (window.Demo) window.Demo.remember({ view: name === "explain" ? "explain" : null });
  }
  flip.onclick = () => set(view === "simple" ? "explain" : "simple");
  document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });

  const query = new URLSearchParams(location.search);
  set(query.get("view") === "explain" ? "explain" : "simple");
  const wanted = query.get("panel"); // for rehearsal: ?view=explain&panel=compare|built
  if (view === "explain" && buttons.has(wanted)) addEventListener("load", () => open(wanted));
  (window.DemoFx = window.DemoFx || {}).view = { set, open, close };
})();
