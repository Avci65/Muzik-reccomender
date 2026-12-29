// recommend.html, "How this list was built": the four rankings deal cards into the list, one by one. Flag: card_deal.
// It draws what the page's own compute() and merge() return, so it follows mood, familiar tracks and taste strength.
// Load after features/i18n.js: it writes its own text in the chosen language and holds track names.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {};
  const panel = document.getElementById("built"), removed = document.getElementById("removed");
  if (!config.card_deal || !panel || !removed || typeof compute !== "function" || !window.Demo) return;
  const { el, button, method } = window.Demo;
  const i18n = window.DemoFx && window.DemoFx.i18n;
  const turkish = !!i18n && i18n.lang === "tr";
  const L = (en, tr) => turkish ? tr : en;
  const T = text => i18n ? i18n.t(text) : text;
  const NAMES = { cf: "Collaborative", taste: "Taste-aware", content: "Content", repeat: "Repeat" };
  const still = () => matchMedia("(prefers-reduced-motion: reduce)").matches || new URLSearchParams(location.search).get("anim") === "off";

  const style = el("link");
  style.rel = "stylesheet";
  style.href = document.currentScript.src.replace(/[^/]*$/, "") + "deal.css";
  document.head.append(style);
  document.documentElement.classList.add("fx-dealing"); // the older table and replay button are hidden by deal.css

  const box = el("div", null, "fx-deal");
  box.setAttribute("translate", "no");
  const bar = el("div", null, "fx-deal-bar"), say = el("p", "", "sub");
  say.setAttribute("aria-live", "polite");
  const grid = el("div", null, "fx-deal-grid");
  bar.append(button(L("Play again", "Baştan oynat"), () => play(), "main"), say);
  box.append(bar, grid);
  removed.before(box);

  // The notes under the list: the text is the page's own, shown one at a time under a short title.
  const block = panel.querySelector("#removed ~ .block"), items = block ? [...block.querySelectorAll(".notes > li")] : [];
  const TITLES = [ // in the order of the page's notes
    L("Is this the report's list?", "Bu, rapordaki liste mi?"), L("What was not evaluated?", "Ne değerlendirilmedi?"),
    L("Taste score", "Zevk puanı"), L("Content features", "İçerik özellikleri"), L("Which feature is used where?", "Hangi özellik nerede?"),
    L("Sound match", "Ses eşleşmesi"), L("List 2 and 3, artist limit", "Liste 2 ve 3, sanatçı sınırı"), L("Demo model", "Demo modeli"), L("Map contours", "Haritadaki çizgiler")
  ];
  let notes = null;
  if (items.length === TITLES.length) {
    notes = block;
    notes.classList.add("fx-deal-notes");
    const chips = el("div", null, "fx-deal-chips"), order = [1, 0, 7, 2, 3, 4, 5, 6, 8];
    const pick = n => { items.forEach((li, i) => { li.hidden = i !== n; }); order.forEach((i, at) => chips.children[at].setAttribute("aria-pressed", String(i === n))); };
    for (const i of order) chips.append(button(TITLES[i], () => pick(i)));
    notes.querySelector(".notes").before(chips);
    pick(order[0]);
  }

  let timers = [];
  const stop = () => { timers.forEach(clearTimeout); timers = []; };

  function card(t, source, tag) {
    const c = el(tag || "div", null, "fx-card " + source);
    c.append(el("b", t.title), el("span", t.artist, "sub"));
    c.title = `${t.title} · ${t.artist}`;
    return c;
  }

  // The order of the deal, read back from what merge() reports: how far down each ranking every place was found.
  function stepsOf(now) {
    const read = { cf: 0, taste: 0, content: 0, repeat: 0 }, steps = [];
    now.forEach((t, place) => {
      for (let i = read[t.source]; i < t.from - 1; i++) steps.push({ source: t.source, i, place: null });
      steps.push({ source: t.source, i: t.from - 1, place });
      read[t.source] = t.from;
    });
    return steps;
  }

  function play() {
    stop();
    const { lists, now } = compute(), steps = stepsOf(now), columns = {};
    const list = el("ol", null, "fx-deal-final");
    grid.replaceChildren();
    for (const source in NAMES) {
      const col = el("div"), depth = Math.max(5, ...steps.filter(s => s.source === source).map(s => s.i + 1));
      const cards = lists[source].slice(0, depth).map(t => card(t, source));
      col.append(method(source, T(NAMES[source]), "h3"), ...cards);
      columns[source] = cards;
      grid.append(col);
    }
    for (let i = 0; i < now.length; i++) list.append(el("li", `${i + 1}.`, "fx-card fx-empty"));
    const final = el("div", null, "fx-deal-last");
    final.append(el("h3", L("The list", "Liste")), list);
    grid.append(final);
    if (notes) grid.append(notes);
    say.textContent = "";

    const move = !still();
    const deal = step => {
      const from = columns[step.source][step.i], t = lists[step.source][step.i], name = T(NAMES[step.source]);
      if (!from) return;
      if (step.place === null) {
        from.classList.add("fx-dup");
        say.textContent = state.varied ? L(`${t.title}: already in the list or artist limit reached, so ${name} moves on.`, `${t.title}: zaten listede ya da sanatçı sınırı doldu, ${name} bir sonrakine geçiyor.`) : L(`${t.title}: already in the list, so ${name} moves on.`, `${t.title}: zaten listede, ${name} bir sonrakine geçiyor.`);
        if (move) from.animate([{ transform: "none" }, { transform: "translateX(12px)" }, { transform: "translateX(-8px)" }, { transform: "none" }], { duration: 340 });
        return;
      }
      const placed = card(now[step.place], step.source, "li"), slot = list.children[step.place];
      say.textContent = L(`Place ${step.place + 1}: from ${name}.`, `${step.place + 1}. sıra: ${name} yönteminden.`);
      const a = from.getBoundingClientRect();
      slot.replaceWith(placed);
      from.classList.add("fx-used");
      const b = placed.getBoundingClientRect();
      if (move) placed.animate([{ transform: `translate(${a.left - b.left}px, ${a.top - b.top}px)` }, { transform: "none" }], { duration: 480, easing: "cubic-bezier(.3,.9,.3,1)" });
    };
    if (!move) steps.forEach(deal);
    else steps.forEach((step, n) => timers.push(setTimeout(() => deal(step), 350 + 520 * n)));
  }

  panel.addEventListener("toggle", () => { if (panel.open) play(); else stop(); });
  if (panel.open) play();
  (window.DemoFx = window.DemoFx || {}).deal = { play };
})();
