// index.html: a three line introduction over the page. Any click or Esc closes it. It is shown once per browser tab
// session; add ?intro=1 to the address to see it again. Not shown with ?anim=off. Flag: intro.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).intro) return;
  const q = new URLSearchParams(location.search);
  if (q.get("anim") === "off" || !window.Demo || !document.getElementById("people")) return;
  let seen = false;
  try { seen = sessionStorage.getItem("fx_intro") === "1"; } catch (e) { /* private window */ }
  if (seen && q.get("intro") !== "1") return;

  const { el, button } = Demo;
  const box = el("dialog", null, "fx-intro");
  if (!box.showModal) return;
  const title = el("h2", "Beyond Listening Counts"), steps = el("ol"), skip = button("Skip intro", () => box.close(), "main");
  title.id = "fx-intro-title"; title.setAttribute("translate", "no"); box.setAttribute("aria-labelledby", title.id);
  steps.append(
    el("li", "Profile: what a listener plays."),
    el("li", "Recommendations: their list, and why each track is there."),
    el("li", "Evidence: offline results on three datasets.")
  );
  skip.autofocus = true;
  box.append(title, steps, skip);
  box.addEventListener("click", () => box.close());
  box.addEventListener("close", () => box.remove());
  document.body.append(box);
  box.showModal();
  try { sessionStorage.setItem("fx_intro", "1"); } catch (e) { /* private window */ }

  (window.DemoFx = window.DemoFx || {}).intro = { close: () => box.close() };
})();
