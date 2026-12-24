// recommend.html: what the page does not already animate when the mood filter changes. Marks that leave shrink away
// instead of vanishing, the "left the list" shapes fade in, and the lit area gets an outline that draws once.
// (The area shading, the moving marks and the sliding rows are the page's own.) Flag: anim_mood.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).anim_mood) return;
  if (new URLSearchParams(location.search).get("anim") === "off") return;
  const map = document.getElementById("map");
  if (!map || !map.animate || typeof window.render !== "function") return;

  const calm = matchMedia("(prefers-reduced-motion: reduce)");
  const ease = "cubic-bezier(.23,1,.32,1)";
  const pageRender = window.render;
  let mood = state.mood;

  const clear = () => map.querySelectorAll(".fx-gone, .fx-lit").forEach(n => n.remove());
  const once = (node, frames, options) => { node.animate(frames, options).onfinish = () => node.remove(); };

  function play(before) {
    for (const old of before) {
      if (old.isConnected) continue;
      // A copy without the class "mark", so that it never counts as a track of the list.
      const copy = old.cloneNode(true), source = [...old.classList].find(c => c !== "mark" && c !== "sel" && c !== "hot");
      copy.setAttribute("class", "fx-gone " + source); copy.setAttribute("aria-hidden", "true");
      copy.firstElementChild.replaceChildren(); // the selection ring
      layer.marks.before(copy);
      const at = copy.style.transform;
      once(copy, [{ opacity: 1, transform: `${at} scale(1)` }, { opacity: 0, transform: `${at} scale(.3)` }], { duration: 480, easing: ease, fill: "forwards" });
    }
    for (const ghost of layer.ghosts.children) ghost.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 420, delay: 220, easing: ease, fill: "backwards" });
    const quad = state.mood === "any" ? null : layer.quads.querySelector(`.quad[data-mood="${state.mood}"]`);
    if (!quad) return;
    const x = +quad.getAttribute("x"), y = +quad.getAttribute("y"), w = +quad.getAttribute("width"), h = +quad.getAttribute("height");
    const line = Demo.svg("rect", { x: x + 3, y: y + 3, width: w - 6, height: h - 6, pathLength: 1, class: "fx-lit", "aria-hidden": "true" });
    layer.quads.after(line);
    once(line, [{ strokeDashoffset: 1, opacity: 1 }, { strokeDashoffset: 0, opacity: 1, offset: .5 }, { strokeDashoffset: 0, opacity: 1, offset: .75 }, { strokeDashoffset: 0, opacity: 0 }], { duration: 1400, easing: "ease-out", fill: "forwards" });
  }

  window.render = function () {
    const changed = state.mood !== mood && !calm.matches;
    mood = state.mood;
    const before = changed ? [...map.querySelectorAll(".mark")] : [];
    clear();
    const out = pageRender.apply(this, arguments);
    if (changed) play(before);
    return out;
  };

  (window.DemoFx = window.DemoFx || {}).anim_mood = { clear };
})();
