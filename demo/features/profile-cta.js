// index.html: a button under the listener's description that opens the recommendations of the same listener.
// Flag: profile_cta.
(function () {
  "use strict";
  if (!(window.DemoFxConfig || {}).profile_cta) return;
  const people = document.getElementById("people"), about = document.getElementById("about");
  if (!window.Demo || !people || !about) return;
  const off = new URLSearchParams(location.search).get("anim") === "off";
  if (off) document.documentElement.classList.add("fx-still");

  const link = Demo.el("a", "See recommendations for this listener", "fx-cta");
  const update = () => { link.href = Demo.link("recommend.html"); };
  update();
  people.addEventListener("click", update); // runs after the button has changed the listener
  link.addEventListener("click", update);
  about.parentElement.after(link);

  (window.DemoFx = window.DemoFx || {}).profile_cta = { update };
})();
