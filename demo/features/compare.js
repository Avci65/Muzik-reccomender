// recommend.html, "Compare two methods": fills the panel with what helps to read the comparison. Flag: compare_panel.
//   - every pair of methods and how many tracks their first ten share (click a pair to compare it),
//   - what the lists are like next to the listener's own average,
//   - how many places change at each taste strength (click one to use it).
// Everything is counted from the lists the page already has. Nothing here is a report result.
// Load after features/i18n.js and features/feedback.js: it writes its own text in the chosen language.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {}, panel = document.getElementById("compare"), pair = document.getElementById("pair");
  if (!config.compare_panel || !panel || !pair || typeof window.renderCompare !== "function" || !window.Demo) return;
  const { el, symbol } = window.Demo;
  const i18n = window.DemoFx && window.DemoFx.i18n, turkish = !!i18n && i18n.lang === "tr";
  const L = (en, tr) => turkish ? tr : en;
  const NAMES = { cf: "Collaborative", taste: "Taste-aware", content: "Content", repeat: "Repeat" }, IDS = Object.keys(NAMES);
  const name = s => i18n ? i18n.t(NAMES[s]) : NAMES[s];
  const left = document.getElementById("left"), right = document.getElementById("right");

  const style = el("link");
  style.rel = "stylesheet";
  style.href = document.currentScript.src.replace(/[^/]*$/, "") + "compare.css";
  document.head.append(style);

  const card = title => {
    const box = el("section", null, "fx-cmp-card"), body = el("div");
    box.setAttribute("translate", "no");
    box.append(el("h3", title), body);
    return [box, body];
  };
  const [pairCard, pairs] = card(L("All pairs: shared tracks", "Tüm ikililer: ortak şarkı sayısı"));
  const [likeCard, like] = card(L("What the lists are like", "Listeler nasıl?"));
  const [tasteCard, taste] = card(L("When does the taste step change the list?", "Zevk adımı listeyi ne zaman değiştiriyor?"));
  const grid = el("div", null, "fx-cmp"), main = el("div"), aside = el("div", null, "fx-cmp-side");
  panel.append(grid);
  main.append(panel.querySelector(".choose"), document.getElementById("verdict"), document.getElementById("compare-note"), pair, tasteCard);
  aside.append(pairCard, likeCard);
  grid.append(main, aside);

  const shared = (a, b) => { const has = new Set(a.map(key)); return b.filter(t => has.has(key(t))).length; };
  const same = (a, b) => a.length === b.length && a.every((t, i) => key(t) === key(b[i]));
  const bar = (part, cls) => { const b = el("span", null, "fx-cmp-bar" + (cls ? " " + cls : "")), i = el("i"); i.style.width = 100 * part + "%"; b.append(i); return b; };
  const again = (box, make) => { // a redraw keeps the keyboard focus on the same button
    const at = [...box.querySelectorAll("button")].indexOf(document.activeElement);
    box.replaceChildren(...make());
    if (at >= 0) box.querySelectorAll("button")[at].focus();
  };

  function drawPairs(lists) {
    again(pairs, () => {
      const out = [];
      IDS.forEach((a, i) => IDS.slice(i + 1).forEach(b => {
        const n = shared(lists[a], lists[b]), row = el("button", null, "fx-cmp-pair"), who = el("span");
        row.type = "button";
        who.append(symbol(a), ` ${name(a)} · `, symbol(b), ` ${name(b)}`);
        row.append(who, bar(n / K), el("b", `${n}/${K}`), el("span", same(lists[a], lists[b]) ? L("same order", "aynı sıra") : "", "sub"));
        row.setAttribute("aria-pressed", String([a, b].includes(left.value) && [a, b].includes(right.value) && left.value !== right.value));
        row.onclick = () => { left.value = a; right.value = b; window.renderCompare(compute()); };
        out.push(row);
      }));
      out.push(el("p", L("Repeat holds only known tracks and the others only new ones, so they never share a track.",
        "Tekrar yalnızca bilinen şarkıları, diğerleri yalnızca yeni şarkıları içerir; bu yüzden hiç ortak şarkıları olmaz."), "sub"));
      return out;
    });
  }

  function drawLike(lists, profile) {
    const mean = (list, field) => { const v = list.map(t => t[field]).filter(x => typeof x === "number"); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : null; };
    const show = v => v === null || v === undefined ? "–" : v.toFixed(2);
    const table = el("table"), head = el("tr"), th = (text, node) => { const h = el("th", text); h.scope = "col"; if (node) h.prepend(node, " "); return h; };
    const on = s => s === left.value || s === right.value ? "on" : "";
    head.append(el("td"), th(L("Listener", "Dinleyici")));
    for (const s of IDS) { const h = th(name(s), symbol(s)); h.className = on(s); head.append(h); }
    table.append(head);
    for (const [label, field, own] of [[L("Popularity", "Popülerlik"), "popularity", profile.mean_popularity], [L("Energy", "Enerji"), "energy", profile.mean_energy], [L("Valence", "Valans"), "valence", profile.mean_valence]]) {
      const row = el("tr"), h = el("th", label), mine = el("td", show(own));
      h.scope = "row"; row.append(h, mine);
      for (const s of IDS) { const v = mean(lists[s], field), td = el("td", show(v), on(s)); if (v !== null) td.append(bar(v, s)); row.append(td); }
      table.append(row);
    }
    const artists = el("tr"), h = el("th", L("Artists", "Sanatçı"));
    h.scope = "row"; artists.append(h, el("td", "–"));
    for (const s of IDS) { const n = new Set(lists[s].map(t => t.artist)).size, td = el("td", String(n), on(s)); td.append(bar(n / K, s)); artists.append(td); }
    table.append(artists);
    like.replaceChildren(table, el("p", L("Averages of these ten tracks, from 0 to 1. Artists: how many different ones. Not a report result.",
      "Bu on şarkının ortalamaları, 0 ile 1 arasında. Sanatçı: kaç farklı sanatçı olduğu. Rapor sonucu değildir."), "sub"));
  }

  function drawTaste(c, listsAt) {
    again(taste, () => {
      const row = el("div", null, "fx-cmp-steps"), counts = [];
      for (const w of LAMBDAS) {
        const at = listsAt(w), moved = at.cf.filter((t, i) => !at.taste[i] || key(t) !== key(at.taste[i])).length, b = el("button", null, "fx-cmp-step");
        counts.push(moved);
        b.type = "button";
        b.append(el("span", L("Strength ", "Güç ") + w + (w === DEFAULT_LAMBDA ? L(" (report)", " (rapor)") : ""), "sub"), el("b", `${moved}/${K}`), bar(moved / K, "taste"));
        b.setAttribute("aria-pressed", String(w === state.lambda));
        b.onclick = () => { state.lambda = w; left.value = "cf"; right.value = "taste"; render(); };
        row.append(b);
      }
      const most = Math.max(...counts);
      return [row, el("p", (most ? L("Places that differ from the collaborative list. ", "İşbirlikçi listeden farklı olan sıra sayısı. ")
        : L("Even the strongest setting changes nothing for this listener. ", "Bu dinleyicide en güçlü ayar bile sırayı değiştirmiyor. "))
        + L(`The listener's mean popularity is ${c.data.profile.mean_popularity.toFixed(2)}; the closer it is to 1, the weaker the step. Only 0.2 is the report's setting.`,
          `Dinleyicinin ortalama popülerliği ${c.data.profile.mean_popularity.toFixed(2)}; bu değer 1'e yaklaştıkça adım zayıflar. Yalnızca 0.2 rapordaki ayardır.`), "sub")];
    });
  }

  // "Rank by" empties the other three rankings; a comparison needs all four.
  const whole = make => { const f = window.DemoFx.feedback; return f ? f.whole(make) : make(); };
  const pageCompare = window.renderCompare;
  window.renderCompare = function (c) {
    const listsAt = w => whole(() => needsDeep() ? pageOf(c.data, w).lists : listsFor(c.data, state.mood, w)), lists = listsAt(state.lambda);
    pageCompare({ ...c, lists });
    drawPairs(lists);
    drawLike(lists, c.data.profile);
    drawTaste(c, listsAt);
  };
  window.renderCompare(compute());
})();
