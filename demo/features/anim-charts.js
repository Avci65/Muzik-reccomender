// results.html: bars grow from their zero line and the points of RQ4 appear one after another, when a set of charts
// is first shown. Only transforms and opacity are animated: every attribute, number and label is the page's own, and
// a dataset without a run stays "not evaluated". Flag: anim_charts.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).anim_charts) return;
  if (new URLSearchParams(location.search).get("anim") === "off") return;
  const view = document.getElementById("view");
  if (!view || !view.animate) return;

  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const ease = "cubic-bezier(.23,1,.32,1)";
  let shown = "";

  // All bars grow together: at every moment their lengths keep the same ratios as the measured values.
  const grow = (bar, origin) => bar.animate(
    [{ transform: "scaleX(0)", transformOrigin: origin }, { transform: "scaleX(1)", transformOrigin: origin }],
    { duration: 700, easing: ease, fill: "backwards" });
  const appear = (node, delay) => node.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 260, delay, fill: "backwards" });

  function draw() {
    // Not again for a change of language or of the chosen RQ4 point.
    const now = state.tab + "|" + state.all;
    if (now === shown) return;
    shown = now;
    if (calm.matches) return;
    // Bar charts: each row is a <g> with a hit area, the bar and the standard deviation line. Zero is at x = 0.
    view.querySelectorAll(".charts svg").forEach(chart => {
      chart.querySelectorAll(":scope > g:not(.delta)").forEach(row => {
        const bar = row.querySelector('rect:not([fill="transparent"])'), spread = row.querySelector("line");
        if (bar) grow(bar, "0px 0px");
        if (spread) appear(spread, 700);
      });
      chart.querySelectorAll(":scope > g.delta").forEach((point, i) => appear(point, 90 * i));
    });
    // Change bars (RQ2, RQ3): zero is the middle line, at x = 125.
    view.querySelectorAll(".changes svg rect").forEach(bar => grow(bar, "125px 0px"));
  }

  new MutationObserver(draw).observe(view, { childList: true });
  draw();

  (window.DemoFx = window.DemoFx || {}).anim_charts = { draw: () => { shown = ""; draw(); } };
})();
