// results.html: topic bar on top, the measured number beside every answer, and a small chart in each card of the
// overview. Flag: evidence_look. Every number and sentence comes from the page's own functions and results_data.js.
// Load after features/i18n.js and before features/anim-charts.js.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).evidence_look || typeof window.render !== "function") return;
  const style = el("link"), root = document.documentElement, METHODS = ["cf", "taste", "content", "repeat"];
  style.rel = "stylesheet";
  style.href = document.currentScript.src.replace(/[^/]*$/, "") + "evidence.css";
  document.head.append(style);
  root.classList.add("fx-evidence");

  // Bars start at zero, like the page's own charts, so small differences look small.
  function bars(title, rows, color) {
    const box = el("div", null, "fx-mini"), max = Math.max(...rows.map(r => r[1]));
    box.append(el("div", title, "sub small"));
    for (const [name, value] of rows) {
      const line = el("div", null, "fx-mini-row"), track = el("span", null, "fx-mini-track"), bar = el("i");
      bar.style.cssText = `width:${value / max * 100}%;background:${color}`;
      track.append(bar);
      line.append(el("span", name), track, el("b", fmt(value)));
      box.append(line);
    }
    return box;
  }
  function columns(title, rows, color) {
    const box = el("div", null, "fx-mini"), plot = el("div", null, "fx-mini-cols"), max = Math.max(...rows.map(r => r[1]));
    box.append(el("div", title, "sub small"));
    for (const [name, value] of rows) {
      const col = el("div"), bar = el("i");
      bar.style.cssText = `height:${value / max * 100}%;background:${color}`;
      const room = el("span");
      room.append(bar);
      col.append(room, el("small", name));
      plot.append(col);
    }
    box.append(plot);
    return box;
  }
  const largest = (keys, value) => keys.reduce((a, k) => value(k) > value(a) ? k : a);
  function minis() {
    const als = ["als_binary", "als_raw", "als_log"], ndcg = (k, m) => D[k].rq1[m]["ndcg@10"].mean;
    const gap = k => { const v = als.map(m => ndcg(k, m)); return Math.max(...v) - Math.min(...v); }, one = largest(ORDER, gap);
    const three = largest(contentSets(), k => Math.abs(change(D[k].components.content, D[k].base, "ndcg@10"))), L = D.lfm_beyms, M = D.music4all_onion;
    return [
      bars(`${D[one].label}, NDCG@10`, als.map(m => [NAMES[m], ndcg(one, m)]), COLOR.cf),
      bars(`${L.label}, AvgNormPop@10`, [[t("base"), L.base["avg_norm_pop@10"].mean], [t("method"), L.components.taste["avg_norm_pop@10"].mean]], COLOR.taste),
      bars(`${D[three].label}, NDCG@10`, [[t("base"), D[three].base["ndcg@10"].mean], [t("method"), D[three].components.content["ndcg@10"].mean]], COLOR.content),
      columns(`${M.label}, NDCG@10`, DELTAS.map(x => [pct(Math.round(x * 100)), M.rq4.delta[x]["ndcg@10"].mean]), COLOR.repeat)
    ];
  }

  const pageOverview = VIEWS.overview;
  VIEWS.overview = () => {
    const v = pageOverview(), charts = minis();
    [...v.sheet[0].children].forEach((li, i) => { li.dataset.method = METHODS[i]; li.append(charts[i]); });
    return v;
  };

  const pageRender = window.render;
  window.render = function () {
    const out = pageRender.apply(this, arguments), n = TABS.indexOf(state.tab);
    root.dataset.topic = state.tab;
    [...$("tabs").children].forEach((b, i) => { if (METHODS[i - 1]) b.prepend(Demo.symbol(METHODS[i - 1])); });
    if (METHODS[n - 1]) { // the number of this question, from the page's own overview
      const key = pageOverview().sheet[0].children[n - 1].querySelector(".key"), box = el("div", null, "fx-ev-key");
      box.dataset.method = METHODS[n - 1];
      box.append(...[...key.children].slice(0, 2));
      $("lead").append(box);
    }
    return out;
  };
  window.render();
  (window.DemoFx = window.DemoFx || {}).evidence = { minis };
})();
