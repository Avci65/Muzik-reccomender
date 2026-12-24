// recommend.html: makes the page's own "Replay the selection" easier to follow. For the place being filled it marks
// the method whose turn it is, the cell the track was read from and the cells that were skipped, and it adds
// Back / Pause / Next. The list, the order and the sentences all stay the page's own. Flag: anim_replay.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).anim_replay) return;
  if (!window.Demo || typeof window.renderBuilt !== "function" || typeof window.render !== "function" || !Demo.$("replay")) return;
  if (new URLSearchParams(location.search).get("anim") === "off") document.documentElement.classList.add("fx-still");

  const { $, el, button } = Demo;
  const pageBuilt = window.renderBuilt, pageRender = window.render;
  let active = false, running = false, step = 0, total = 0;

  const bar = el("div", null, "fx-steps"), count = el("span", null, "fx-count");
  const back = button("Back", () => go(step - 1)), play = button("Pause", toggle), next = button("Next", () => go(step + 1));
  bar.hidden = true; bar.append(back, play, next, count);
  $("replay").after(bar);

  // "replay" is the page's timer. render() clears it, so a change of settings also stops a replay started here.
  function stop() { clearInterval(replay); running = false; }
  function update() {
    bar.hidden = !active || !total;
    play.textContent = running ? "Pause" : "Continue";
    back.disabled = step <= 1; next.disabled = step >= total;
    count.textContent = `Step ${step} of ${total}`;
  }
  function go(to) {
    stop(); step = Math.min(total, Math.max(1, to));
    window.renderBuilt(compute(), step); update();
  }
  function toggle() {
    if (running) { stop(); return update(); }
    if (step >= total) step = 0;
    running = true;
    const tick = () => {
      if (step >= total) { stop(); window.renderBuilt(compute()); }
      else window.renderBuilt(compute(), step + 1);
      update();
    };
    tick(); if (running) replay = setInterval(tick, 900);
  }

  function mark(c, upto) {
    const t = c.now[upto - 1], table = $("draft"), S = Object.keys(SOURCE);
    if (!t) return;
    const col = S.indexOf(t.source) + 1, cellAt = (row, column) => table.rows[row] && table.rows[row].cells[column] && table.rows[row].cells[column].firstElementChild;
    table.rows[0].cells[col].classList.add("fx-turn");
    const from = cellAt(t.from, col);
    if (from) from.classList.add("fx-from");
    S.forEach((s, j) => c.lists[s].forEach((x, i) => {
      if (!t.skipped.includes(`${x.title} (${SOURCE[s]})`)) return;
      const cell = cellAt(i + 1, j + 1);
      if (cell && cell.classList.contains("dup")) cell.classList.add("fx-skip");
    }));
    const slot = $("slots").children[upto - 1];
    if (slot) slot.classList.add("fx-now");
  }

  window.renderBuilt = function (c, upto) {
    const out = pageBuilt.apply(this, arguments);
    total = c.now.length;
    if (Number.isFinite(upto)) { active = true; step = upto; mark(c, upto); }
    else if (active) { step = total; running = false; } // the replay reached the finished list
    update();
    return out;
  };
  // Any change of listener or settings ends the replay.
  window.render = function () {
    active = false; running = false; step = 0;
    return pageRender.apply(this, arguments);
  };
  // Runs after the page's own click handler, which has already shown the first place and started its timer.
  $("replay").addEventListener("click", () => { running = total > 0; update(); });

  (window.DemoFx = window.DemoFx || {}).anim_replay = { go, toggle };
})();
