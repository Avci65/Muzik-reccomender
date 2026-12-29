// recommend.html: "Not for me" and "Rank by", with a line that says what changed. Flag: feedback.
// Demo features, not evaluated: nothing is retrained. A disliked track is only left out, and "Rank by" only picks
// which of the four rankings fill the list. The page's own merge, mood filter and settings stay as they are.
(function () {
  "use strict";
  const config = window.DemoFxConfig || {}, head = document.querySelector(".headline"), reset = document.getElementById("reset");
  if (!config.feedback || !head || !reset || typeof window.compute !== "function" || !window.Demo) return;
  const { el, button } = window.Demo;
  const turkish = !!(window.DemoFx && window.DemoFx.i18n && window.DemoFx.i18n.lang === "tr");
  const L = (en, tr) => turkish ? tr : en;
  const NAMES = { cf: L("Similar listeners", "Benzer dinleyiciler"), taste: L("Your taste", "Zevkin"), content: L("Content (genre)", "İçerik (tür)"), repeat: L("Already known", "Zaten bildiklerin") };
  const disliked = new Set();
  let focus = "all", owner = state.user;
  const active = () => disliked.size > 0 || focus !== "all";

  const pageDeep = window.deepLists, pageNeeds = window.needsDeep, pageCompute = window.compute, pageWhy = window.whyRemovedBySlots, pageRender = window.render;
  // The longer rankings of the page fill the places again, and every track keeps its real rank.
  window.needsDeep = () => active() || pageNeeds();
  window.deepLists = function () {
    const lists = pageDeep.apply(this, arguments), out = {};
    for (const s in lists) out[s] = focus === "all" || focus === s ? lists[s].filter(t => !disliked.has(key(t))) : [];
    return out;
  };
  window.compute = function () {
    const c = pageCompute.apply(this, arguments);
    if (active()) { c.custom = true; c.adjusted = !state.page; }
    return c;
  };
  window.whyRemovedBySlots = function (t) {
    if (disliked.has(key(t))) return L("You marked it as not for you.", "Beğenmediğini işaretledin.");
    if (focus !== "all" && t.source !== focus) return L(`Only "${NAMES[focus]}" is shown now.`, `Şu an yalnızca "${NAMES[focus]}" gösteriliyor.`);
    return pageWhy.apply(this, arguments);
  };

  const style = el("style");
  style.textContent = ".fx-fb { display: flex; flex-wrap: wrap; align-items: center; justify-content: flex-end; gap: .35rem; }" +
    ".fx-fb button, .fx-fb select { padding: .2rem .55rem; font-size: .86rem; white-space: nowrap; }" +
    ".fx-fb-note { margin: .25rem 0 0; max-width: none; font-size: .84rem; line-height: 1.3; }";
  document.head.append(style);

  const note = el("p", "", "fx-fb-note sub");
  note.setAttribute("translate", "no");
  note.setAttribute("role", "status");
  // Runs one change and says which tracks left and which came in.
  function change(action) {
    const before = compute().now;
    action();
    sel = { i: 0 };
    render();
    const now = compute().now, had = new Set(before.map(key)), has = new Set(now.map(key));
    const out = before.filter(t => !has.has(key(t))), came = now.filter(t => !had.has(key(t)));
    const some = list => list.slice(0, 3).map(t => `${t.title} (${NAMES[t.source]})`).join(", ") + (list.length > 3 ? L(` and ${list.length - 3} more`, ` ve ${list.length - 3} şarkı daha`) : "");
    const parts = [];
    if (out.length) parts.push(L("Out: ", "Çıkan: ") + some(out));
    if (came.length) parts.push(L("In: ", "Giren: ") + some(came));
    if (!parts.length) parts.push(L("The list did not change.", "Liste değişmedi."));
    if (now.length < 10) parts.push(L(`No more candidates in the demo data, so only ${now.length} are shown.`, `Demo verisinde başka aday kalmadığı için ${now.length} şarkı gösteriliyor.`));
    note.textContent = parts.join(" · ") + L(" (demo feature, model not retrained)", " (demo özelliği, model yeniden eğitilmez)");
  }

  const no = button(L("Not for me", "Beğenmedim"), () => {
    const t = compute().now[sel.gone ? 0 : sel.i];
    if (t) change(() => disliked.add(key(t)));
  });
  no.title = L("Leave out the selected track", "Seçili şarkıyı listeden çıkar");
  const by = el("select");
  by.setAttribute("aria-label", L("Rank by", "Neye göre"));
  for (const [value, text] of [["all", L("All methods", "Tüm yöntemler")], ...Object.entries(NAMES)]) { const o = el("option", text); o.value = value; by.append(o); }
  by.onchange = () => change(() => { focus = by.value; });
  const box = el("div", null, "fx-fb");
  box.setAttribute("translate", "no");
  box.append(no, by);
  reset.before(box);
  head.after(note);

  // For the comparison panel: the four rankings without "Rank by", still without the disliked tracks.
  (window.DemoFx = window.DemoFx || {}).feedback = { whole(make) { const was = focus; focus = "all"; try { return make(); } finally { focus = was; } } };

  const clear = () => { disliked.clear(); focus = "all"; by.value = "all"; note.textContent = ""; };
  reset.addEventListener("click", () => { clear(); render(); });
  window.render = function () {
    if (state.user !== owner) { owner = state.user; clear(); } // what one listener disliked says nothing about another
    const out = pageRender.apply(this, arguments);
    if (active()) reset.disabled = false;
    return out;
  };
})();
