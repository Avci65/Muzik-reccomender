// The slide engine of the samples (sunum_ornekleri/src/deck.js) with a scene list, a demo inside the slides and a quiet bar for the audience.
// Final styles are set at once and motion is laid over them, so jumping back or opening #scene.step shows the finished state.
"use strict";
const SVG = "http://www.w3.org/2000/svg", calm = matchMedia("(prefers-reduced-motion: reduce)").matches;
const put = (node, attrs, kids) => {
  if (typeof attrs === "string") node.setAttribute("class", attrs);
  else for (const k in attrs || {}) { const v = attrs[k]; if (v == null || v === false) continue; if (k === "html") node.innerHTML = v; else if (k.startsWith("on")) node[k] = v; else node.setAttribute(k, v); }
  node.append(...kids.flat(3).filter(x => x != null && x !== false)); return node;
};
const h = (tag, attrs, ...kids) => put(document.createElement(tag), attrs, kids);
const s = (tag, attrs, ...kids) => put(document.createElementNS(SVG, tag), attrs, kids);
const EASE = { out: "cubic-bezier(.16,1,.3,1)", inout: "cubic-bezier(.7,0,.2,1)", back: "cubic-bezier(.34,1.5,.5,1)", linear: "linear", in: "cubic-bezier(.5,0,.8,.3)" };
const curve = { out: p => 1 - (1 - p) ** 3, inout: p => p < .5 ? 4 * p ** 3 : 1 - (2 - 2 * p) ** 3 / 2, linear: p => p };
const lerp = (a, b, p) => a + (b - a) * p, clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x)), range = n => [...Array(n).keys()];
const fmt = n => Math.round(n).toLocaleString("en-US"), f3 = n => n.toFixed(3), f4 = n => n.toFixed(4), pct = n => Math.round(n * 100) + "%";
function rng(seed) { return () => { seed |= 0; seed = seed + 0x6D2B79F5 | 0; let t = Math.imul(seed ^ seed >>> 15, 1 | seed); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
// The four sources keep the colours and shapes of the demo: circle, diamond, square, hexagon.
const SOURCES = ["cf", "taste", "content", "repeat"], NAMES = { cf: "Collaborative", taste: "Taste-aware", content: "Content", repeat: "Repeat" };
function mark(source, size = 28, text) {
  const shape = { cf: s("circle", { cx: 16, cy: 16, r: 14 }), taste: s("path", { d: "M16 0 32 16 16 32 0 16Z" }), content: s("rect", { x: 3, y: 3, width: 26, height: 26 }), repeat: s("path", { d: "M8 2h16l8 14-8 14H8L0 16Z" }) }[source];
  return s("svg", { class: "mark " + source, viewBox: "0 0 32 32", width: size, height: size, "aria-hidden": "true" }, shape, text != null && s("text", { x: 16, y: 17, "text-anchor": "middle", "dominant-baseline": "central" }, String(text)));
}

class Scene {
  constructor(root, instant, world) { Object.assign(this, { root, instant, world, steps: [], live: new Set(), offs: [], dead: false }); }
  add(node, parent = this.root) { parent.append(node); return node; }
  step(fn) { this.steps.push(fn); }
  off(...els) { els.flat(3).forEach(e => e.classList.add("off")); return els[0]; }
  track(finish) { const job = { finish: () => { this.live.delete(job); finish(); } }; this.live.add(job); return job; }
  flush() { this.rushed = Deck.n; for (const j of [...this.live]) j.finish(); }
  anim(el, frames, { dur = 600, delay = 0, ease = "out", fill = "backwards" } = {}) {
    if (this.instant || calm) return;
    const a = el.animate(frames, { duration: dur, delay, easing: EASE[ease] || ease, fill }), job = this.track(() => a.cancel());
    a.onfinish = () => this.live.delete(job); return a;
  }
  in(els, { x = 0, y = 0, z = 1, dur = 600, delay = 0, gap = 0, ease = "out", from } = {}) { // show, with a move from (x, y) and scale z
    [els].flat(3).forEach((el, i) => { el.classList.remove("off"); const base = getComputedStyle(el).transform; this.anim(el, [{ opacity: 0, transform: `translate(${x}px,${y}px) ${base === "none" ? "" : base} scale(${z})`, offset: 0, ...from }], { dur, delay: delay + i * gap, ease }); });
  }
  out(els, { dur = 350, delay = 0 } = {}) { [els].flat(3).forEach(el => { if (el.classList.contains("off")) return; el.classList.add("off"); this.anim(el, [{ opacity: 1, visibility: "visible" }, { opacity: 0, visibility: "visible" }], { dur, delay }); }); }
  css(el, to, opts = {}) { // move from the present style to a new one
    const from = getComputedStyle(el), old = {}; for (const k in to) old[k] = from[k];
    for (const k in to) el.style[k] = to[k];
    return this.anim(el, [{ ...old, offset: 0 }], { dur: 800, ease: "inout", ...opts });
  }
  draw(els, { dur = 900, delay = 0, gap = 0, ease = "inout" } = {}) { // draw a line from its start
    [els].flat(3).forEach((el, i) => { el.classList.remove("off"); if (this.instant || calm) return; const n = el.getTotalLength ? el.getTotalLength() : 0; if (n) this.anim(el, [{ strokeDasharray: `0 ${n + 1}` }, { strokeDasharray: `${n + 1} 0` }], { dur, delay: delay + i * gap, ease }); });
  }
  tween(dur, fn, { ease = "inout", delay = 0 } = {}) {
    if (this.instant || calm) return fn(1);
    fn(0); let start = null, id; const c = curve[ease] || curve.out;
    const job = this.track(() => { cancelAnimationFrame(id); fn(1); });
    const tick = t => { if (this.dead) return; start ??= t + delay; const p = clamp((t - start) / dur); if (t >= start) fn(c(p)); if (p < 1) id = requestAnimationFrame(tick); else { this.live.delete(job); } };
    id = requestAnimationFrame(tick);
  }
  num(el, to, { from = 0, dur = 1100, delay = 0, f = fmt } = {}) { this.tween(dur, p => { el.textContent = f(lerp(from, to, p)); }, { ease: "out", delay }); }
  wait(ms) { return new Promise(done => { if (this.instant || calm) return done(); const id = setTimeout(() => { this.live.delete(job); if (!this.dead) done(); }, ms), job = this.track(() => { clearTimeout(id); done(); }); }); }
  loop(fn) { let id, t0 = performance.now(), last = t0; const tick = t => { if (this.dead) return; fn((t - t0) / 1000, Math.min(.05, (t - last) / 1000)); last = t; if (!calm) id = requestAnimationFrame(tick); }; tick(t0); this.leave(() => cancelAnimationFrame(id)); }
  leave(fn) { this.offs.push(fn); }
  end() { this.dead = true; this.live.clear(); this.offs.forEach(f => f()); }
}

const Deck = {
  // d: { theme, demo, world(host) -> object, scenes: { beat: scene => void }, transition(old, new, dir, scene) }
  start(d) {
    this.d = d; this.stage = document.getElementById("stage"); document.body.className = d.theme || "";
    this.beats = TALK.filter(b => d.scenes[b.id]); this.find = id => this.beats.findIndex(b => b.id === id); this.at = -1; this.n = 0; this.clock = null; this.busy = null;
    this.worldEl = h("div", "world"); this.frame = h("div", "frame"); this.stage.append(this.worldEl, this.frame);
    this.world = d.world ? d.world(this.worldEl) : null;
    this.hud(); this.overlays();
    addEventListener("resize", () => this.fit()); this.fit();
    addEventListener("keydown", e => this.key(e)); addEventListener("hashchange", () => { const [a, b] = this.read(); if (a !== this.at || b !== this.n) this.go(a, b, true); });
    this.stage.addEventListener("click", e => { if (!e.target.closest("button, a, .keep") && !this.open) this.next(); }); addEventListener("pointermove", () => { this.steer.classList.add("on"); clearTimeout(this.away); this.away = setTimeout(() => this.steer.classList.remove("on"), 1800); });
    addEventListener("pointermove", e => { if (this.laser.hidden) return; const r = this.stage.getBoundingClientRect(); this.laser.style.transform = `translate(${(e.clientX - r.left) / this.k}px,${(e.clientY - r.top) / this.k}px)`; });
    const [a, b] = this.read(); this.go(a, b, b > 0);
  },
  read() { const [a, b] = location.hash.slice(1).split("."); return [clamp((+a || 1) - 1, 0, this.beats.length - 1), +b || 0]; },
  fit() { this.k = Math.min(innerWidth / 1920, innerHeight / 1080); this.stage.style.transform = `translate(${(innerWidth - 1920 * this.k) / 2}px,${(innerHeight - 1080 * this.k) / 2}px) scale(${this.k})`; },
  async go(i, n = 0, instant = false) {
    document.body.dataset.tone = (this.d.tone || {})[this.beats[i].id] || "paper"; const old = this.scene, oldEl = this.sceneEl, dir = i >= this.at ? 1 : -1, beat = this.beats[i], el = h("section", "scene " + beat.id);
    const run = this.busy = {}; if (old) { old.flush(); old.end(); }
    this.at = i; this.n = 0; this.sceneEl = el; this.frame.append(el);
    const scene = this.scene = new Scene(el, instant, this.world); scene.beat = beat;
    if (oldEl) { if (instant || calm) oldEl.remove(); else if (this.d.transition) this.d.transition(oldEl, el, dir); else { oldEl.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 260, fill: "forwards" }).onfinish = () => oldEl.remove(); el.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 420, delay: 120, fill: "backwards" }); } }
    await this.d.scenes[beat.id](scene);
    for (const stale of [...this.frame.children]) if (stale !== el && (instant || stale !== oldEl)) stale.remove();
    n = Math.min(n, scene.steps.length); this.n = n; this.paint();
    for (let k = 0; k < n && this.busy === run; k++) await scene.steps[k]();
    if (this.busy === run) { scene.instant = false; this.ready = `${i + 1}.${n}`; }
  },
  next() {
    if (!this.clock && this.at === 0) this.tick(true);
    if (this.scene.live.size && this.n) this.scene.flush();
    if (this.n < this.scene.steps.length) { this.scene.steps[this.n++](); this.paint(); this.ready = `${this.at + 1}.${this.n}`; }
    else if (this.at < this.beats.length - 1) this.go(this.at + 1);
  },
  back() { if (this.n > 0) this.go(this.at, this.n - 1, true); else if (this.at > 0) this.go(this.at - 1, 99, true); },

  // ---- Bottom bar: clock, plan, progress coloured by speaker
  hud() {
    const total = TALK.reduce((a, b) => a + b.sec, 0); let sum = 0;
    this.rail = h("div", "rail", this.beats.map((b, i) => { b.no = TALK.indexOf(b) + 1; sum = TALK.slice(0, b.no - 1).reduce((a, q) => a + q.sec, 0); const e = h("i", { "data-who": b.who, style: `flex:${b.sec}`, title: `${b.title}, ${b.who}` }, h("b")); b.start = sum; sum += b.sec; e.onclick = ev => { ev.stopPropagation(); this.go(i); }; return e; }));
    this.time = h("span", "time", "00:00"); this.plan = h("span", "plan"); this.where = h("span", "where"); this.count = h("span", "count");
    const pic = d => s("svg", { viewBox: "0 0 24 24", "aria-hidden": "true" }, s("path", { d })), btn = (label, act, kid) => h("button", { "aria-label": label, title: label, onclick: () => { act(); document.activeElement.blur(); } }, kid || label);
    this.steer = h("nav", { class: "steer keep", "aria-label": "Slides" }, btn("Previous", () => this.back(), pic("M15 5l-7 7 7 7")), btn("Next", () => this.next(), pic("M9 5l7 7-7 7")), btn("Scenes", () => this.list()), btn("Results", () => this.jump("mixed")), btn("Demo", () => this.openDemo()), btn("Full screen", () => this.full(), pic("M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"))); this.stage.append(this.steer);
    this.bar = h("footer", "hud keep", this.time, this.plan, this.rail, this.where, this.count); this.total = total; this.stage.append(this.bar);
    setInterval(() => this.clock && this.paintTime(), 250);
  },
  clockText: t => `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(Math.floor(t % 60)).padStart(2, "0")}`,
  elapsed() { return this.clock ? (this.clock.stop || Date.now()) / 1000 - this.clock.from / 1000 : 0; },
  tick(on) { if (on || !this.clock) this.clock = { from: Date.now() }; else if (this.clock.stop) this.clock = { from: Date.now() - (this.clock.stop - this.clock.from) }; else this.clock.stop = Date.now(); this.paintTime(); },
  paintTime() {
    const t = this.elapsed(), b = this.beats[this.at], late = t - (b.start + b.sec); this.time.textContent = this.clockText(t); this.bar.dataset.late = late > 15 ? "yes" : ""; this.presenter && this.presenter.time();
  },
  paint() {
    const b = this.beats[this.at], steps = this.scene.steps.length;
    [...this.rail.children].forEach((e, i) => { e.className = i < this.at ? "done" : i === this.at ? "now" : ""; e.firstChild.style.transform = `scaleX(${i < this.at ? 1 : i > this.at ? 0 : (this.n + 1) / (steps + 1)})`; });
    this.plan.textContent = `plan ${this.clockText(b.start)}`; this.where.textContent = `${b.who}: ${b.short || b.title}`; this.count.textContent = `${b.no} / ${TALK.length}`;
    history.replaceState(null, "", `#${this.at + 1}${this.n ? "." + this.n : ""}`); this.paintTime(); this.paintNotes(); this.presenter && this.presenter.draw();
  },

  // ---- Notes, presenter window, laser, black screen, help, question board
  overlays() {
    this.notes = h("aside", { class: "notes keep", hidden: "" }); this.laser = h("div", { class: "laser", hidden: "" }); this.black = h("div", { class: "black", hidden: "" });
    this.help = h("aside", { class: "help keep", hidden: "" }, h("h2", "", "Keys"), h("dl", "", [["→ Space", "next step (also finishes a running animation)"], ["←", "one step back"], ["S", "finish the animation now"], ["C", "play this scene again"], ["G", "all scenes"], ["1 to 16", "go to a scene"], ["D", "live demo"], ["R", "results of the mixed hybrid"], ["Q", "research questions"], ["A", "answers for the question time"], ["W", "presenter window"], ["N", "speaker notes on this screen"], ["H", "clock in the bar"], ["L, B", "laser pointer, black screen"], ["T", "start or stop the clock"], ["F", "full screen"], ["Shift+R", "start again from the first scene"]].map(([k, v]) => [h("dt", "", k), h("dd", "", v)])));
    this.listEl = h("div", { class: "scenes keep", hidden: "" }); this.stage.append(this.listEl);
    this.boardEl = h("div", { class: "board keep", hidden: "" }); this.stage.append(this.notes, this.boardEl, this.help, this.laser, this.black);
  },
  get open() { return !this.boardEl.hidden || !this.black.hidden || !this.help.hidden || !this.listEl.hidden; },
  full() { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); },
  jump(id) { if (this.find(id) < 0) return; this.board(false); this.listEl.hidden = true; this.go(this.find(id)); },
  reset() { this.clock = null; this.time.textContent = "00:00"; this.go(0); },
  list(on = this.listEl.hidden) {
    this.listEl.hidden = !on; if (on) { this.listEl.replaceChildren(h("h2", "", "Scenes"), h("ol", "", this.beats.map((b, i) => h("li", i === this.at ? "now" : "", h("button", { onclick: () => { this.list(false); this.go(i); } }, h("b", "", b.no), b.title, h("small", "", this.clockText(b.start))))))); this.listEl.querySelector(".now button").focus({ preventScroll: true }); }
  },
  paintNotes() {
    const b = this.beats[this.at];
    this.notes.replaceChildren(h("header", "", h("b", "", b.who), ` ${b.sec} s`), ...b.say.map((t, i) => h("p", i === this.n ? "now" : i < this.n ? "past" : "", t)), h("footer", "", b.tr, (b.cue || []).map(x => h("div", "", x))));
  },
  openPresenter() {
    const w = window.open("", "presenter", "width=1000,height=700"); if (!w) return;
    const D = this, doc = w.document; doc.title = "Presenter"; doc.body.innerHTML = `<style>body{margin:0;padding:28px 34px;background:#101216;color:#eef1f5;font:22px/1.45 "Segoe UI",sans-serif}#t{font:700 64px/1 Consolas,monospace}#t.late{color:#ff8a7a}small{color:#9aa3b0;font-size:18px}p{margin:.5em 0;color:#6f7885}p.now{color:#fff;font-size:28px}p.past{color:#4b525c}#l{font:600 26px/1.5 Bahnschrift,sans-serif;color:#e9c777}li{margin:.25em 0}hr{border:0;border-top:1px solid #333}</style><div id=t></div><small id=p></small><div id=l></div><h2 id=h></h2><div id=s></div><hr><small id=r></small><ul id=c></ul><p id=n></p>`;
    const $ = id => doc.getElementById(id);
    this.presenter = {
      time() { if (w.closed) { D.presenter = null; return; } const b = D.beats[D.at]; $("t").textContent = D.clockText(D.elapsed()); $("t").className = D.bar.dataset.late ? "late" : ""; $("p").textContent = `Plan: ${D.clockText(b.start)} to ${D.clockText(b.start + b.sec)}, total ${D.clockText(D.total)}`; const left = D.total - D.elapsed(), here = b.start + b.sec - D.elapsed(); $("l").textContent = D.clock ? `${D.clockText(Math.max(0, left))} left in all, ${here < 0 ? "late by " + D.clockText(-here) : D.clockText(here) + " left in this scene"}` : "The clock starts with the first step (or T)"; },
      draw() { if (w.closed) return; const b = D.beats[D.at], nx = D.beats[D.at + 1]; $("h").textContent = `${b.who}: ${b.title}`; $("s").replaceChildren(...b.say.map((t, i) => { const p = doc.createElement("p"); p.textContent = t; p.className = i === D.n ? "now" : i < D.n ? "past" : ""; return p; })); $("r").textContent = b.tr; $("c").replaceChildren(...(b.cue || []).map(x => { const q = doc.createElement("li"); q.textContent = x; return q; })); $("n").textContent = nx ? `Next: ${nx.who}, ${nx.title}` : "Last scene"; }
    };
    w.addEventListener("keydown", e => this.key(e)); this.presenter.draw(); this.presenter.time();
  },
  board(on = this.boardEl.hidden, i = 0) {
    this.boardEl.hidden = !on; if (!on) return;
    const list = h("ol", "", BOARD.map((q, n) => h("li", n === i ? "now" : "", h("button", { onclick: () => this.board(true, n) }, h("b", "", n + 1), h("span", "", q.q))))), side = h("article", "", h("h2", "", BOARD[i].q), h("p", "lead", BOARD[i].a));
    const fig = h("div", "fig"); side.append(fig); this.boardEl.replaceChildren(h("nav", "", h("h3", "", "Questions"), list), side); BOARD[i].draw(fig);
    this.boardEl.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180 });
  },
  // The real demo opens inside the slides. It stays open behind the slides when it is closed.
  openDemo() {
    if (!this.live) {
      const wait = h("p", "", "Loading the demo"), frame = h("iframe", { src: DEMO_URL, title: "Live demo", style: "visibility:hidden", onload: () => { wait.remove(); frame.style.visibility = ""; } });
      this.liveTime = h("span"); this.live = h("div", { class: "live", hidden: "" }, frame, h("nav", "", h("button", { onclick: () => this.closeDemo() }, "Back to the slides"), h("button", { class: "line", onclick: () => window.open(DEMO_URL, "demo") }, "Open in its own window"), this.liveTime), wait); document.body.append(this.live);
      setInterval(() => { if (!this.live.hidden) this.liveTime.textContent = this.clock ? `${this.clockText(this.elapsed())}, back at ${this.clockText(this.demoEnd)}` : ""; }, 500);
    }
    const b = TALK.find(q => q.id === "demo"); b.start ??= TALK.slice(0, TALK.indexOf(b)).reduce((a, q) => a + q.sec, 0); this.demoEnd = b.start + b.sec; if (!this.live.hidden) return; this.live.hidden = false; this.scene.flush();
    if (!calm) this.live.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: "ease-out" });
  },
  closeDemo() { if (!this.live || this.live.hidden) return; this.live.hidden = true; window.focus(); document.activeElement.blur(); },
  key(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return; const k = e.key;
    if (this.live && !this.live.hidden) { if (k === "Escape" || k === "d" || k === "D") this.closeDemo(); return; }
    if (!this.listEl.hidden) { if (k === "Escape" || k === "g" || k === "G") this.list(false); return; }
    if (e.target.closest && e.target.closest("button") && (k === "Enter" || k === " ")) return;
    if (e.shiftKey && k === "R") return this.reset();
    if (!this.boardEl.hidden) { if (k === "Escape" || k === "a" || k === "A") this.board(false); else if (/^[0-9]$/.test(k) && BOARD[(+k || 10) - 1]) this.board(true, (+k || 10) - 1); return; } // 0 opens the tenth question
    if (k === "Escape") { this.help.hidden = this.black.hidden = this.notes.hidden = true; return; }
    const act = {
      ArrowRight: () => this.next(), " ": () => this.next(), PageDown: () => this.next(), Enter: () => this.next(), ArrowLeft: () => this.back(), PageUp: () => this.back(), Backspace: () => this.back(),
      Home: () => this.go(0), End: () => this.go(this.beats.length - 1), n: () => { this.notes.hidden = !this.notes.hidden; }, w: () => this.openPresenter(), l: () => { this.laser.hidden = !this.laser.hidden; document.body.classList.toggle("no-mouse", !this.laser.hidden); },
      b: () => { this.black.hidden = !this.black.hidden; }, ".": () => { this.black.hidden = !this.black.hidden; }, a: () => this.board(true), d: () => this.openDemo(), t: () => this.tick(), h: () => this.bar.classList.toggle("full"), s: () => this.scene.flush(), c: () => this.go(this.at), g: () => this.list(true), r: () => this.jump("mixed"), q: () => this.jump("paths"), "?": () => { this.help.hidden = !this.help.hidden; },
      f: () => this.full()
    }[k.length === 1 ? k.toLowerCase() : k];
    if (act) { e.preventDefault(); act(); } else if (/^[0-9]$/.test(k)) { // two quick digits make 10 to 16
      const now = Date.now(), n = this.digit && now - this.digit.t < 700 ? this.digit.n * 10 + +k : +k; this.digit = { n, t: now }; if (n >= 1 && n <= this.beats.length) this.go(n - 1);
    }
  }
};
