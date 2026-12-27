// A small slide engine: a 1920 x 1080 stage, scenes made of steps, a clock against the plan, notes, laser and a question board.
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
  flush() { for (const j of [...this.live]) j.finish(); }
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
    this.beats = TALK.filter(b => d.scenes[b.id]); this.at = -1; this.n = 0; this.clock = null; this.busy = null;
    this.worldEl = h("div", "world"); this.frame = h("div", "frame"); this.stage.append(this.worldEl, this.frame);
    this.world = d.world ? d.world(this.worldEl) : null;
    this.hud(); this.overlays();
    addEventListener("resize", () => this.fit()); this.fit();
    addEventListener("keydown", e => this.key(e)); addEventListener("hashchange", () => { const [a, b] = this.read(); if (a !== this.at || b !== this.n) this.go(a, b, true); });
    this.stage.addEventListener("click", e => { if (!e.target.closest("button, a, .keep") && !this.open) this.next(); });
    addEventListener("pointermove", e => { if (this.laser.hidden) return; const r = this.stage.getBoundingClientRect(); this.laser.style.transform = `translate(${(e.clientX - r.left) / this.k}px,${(e.clientY - r.top) / this.k}px)`; });
    const [a, b] = this.read(); this.go(a, b, b > 0);
  },
  read() { const [a, b] = location.hash.slice(1).split("."); return [clamp((+a || 1) - 1, 0, this.beats.length - 1), +b || 0]; },
  fit() { this.k = Math.min(innerWidth / 1920, innerHeight / 1080); this.stage.style.transform = `translate(${(innerWidth - 1920 * this.k) / 2}px,${(innerHeight - 1080 * this.k) / 2}px) scale(${this.k})`; },
  async go(i, n = 0, instant = false) {
    const old = this.scene, oldEl = this.sceneEl, dir = i >= this.at ? 1 : -1, beat = this.beats[i], el = h("section", "scene " + beat.id);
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
    const total = this.beats.reduce((a, b) => a + b.sec, 0); let sum = 0;
    this.rail = h("div", "rail", this.beats.map((b, i) => { const e = h("i", { "data-who": b.who, style: `flex:${b.sec}`, title: `${b.title}, ${b.who}` }, h("b")); b.start = sum; sum += b.sec; e.onclick = ev => { ev.stopPropagation(); this.go(i); }; return e; }));
    this.time = h("span", "time", "00:00"); this.plan = h("span", "plan"); this.where = h("span", "where"); this.count = h("span", "count");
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
    this.plan.textContent = `plan ${this.clockText(b.start)}`; this.where.textContent = `${b.who}: ${b.short || b.title}`; this.count.textContent = `${this.at + 1} / ${this.beats.length}`;
    history.replaceState(null, "", `#${this.at + 1}${this.n ? "." + this.n : ""}`); this.paintTime(); this.paintNotes(); this.presenter && this.presenter.draw();
  },

  // ---- Notes, presenter window, laser, black screen, help, question board
  overlays() {
    this.notes = h("aside", { class: "notes keep", hidden: "" }); this.laser = h("div", { class: "laser", hidden: "" }); this.black = h("div", { class: "black", hidden: "" });
    this.help = h("aside", { class: "help keep", hidden: "" }, h("h2", "", "Keys"), h("dl", "", [["→ Space", "next step"], ["←", "one step back"], ["1 to 9", "scene, or question on the board"], ["Home, End", "first and last scene"], ["D", "open the live demo"], ["A", "question board"], ["N", "speaker notes"], ["W", "presenter window"], ["L", "laser pointer"], ["B", "black screen"], ["T", "start or stop the clock"], ["H", "hide the bottom bar"], ["F", "full screen"]].map(([k, v]) => [h("dt", "", k), h("dd", "", v)])));
    this.boardEl = h("div", { class: "board keep", hidden: "" }); this.stage.append(this.notes, this.boardEl, this.help, this.laser, this.black);
  },
  get open() { return !this.boardEl.hidden || !this.black.hidden || !this.help.hidden; },
  paintNotes() {
    const b = this.beats[this.at];
    this.notes.replaceChildren(h("header", "", h("b", "", b.who), ` ${b.sec} s`), ...b.say.map((t, i) => h("p", i === this.n ? "now" : i < this.n ? "past" : "", t)), h("footer", "", b.tr));
  },
  openPresenter() {
    const w = window.open("", "presenter", "width=1000,height=700"); if (!w) return;
    const D = this, doc = w.document; doc.title = "Presenter"; doc.body.innerHTML = `<style>body{margin:0;padding:28px 34px;background:#101216;color:#eef1f5;font:22px/1.45 "Segoe UI",sans-serif}#t{font:700 64px/1 Consolas,monospace}#t.late{color:#ff8a7a}small{color:#9aa3b0;font-size:18px}p{margin:.5em 0;color:#6f7885}p.now{color:#fff;font-size:28px}p.past{color:#4b525c}hr{border:0;border-top:1px solid #333}</style><div id=t></div><small id=p></small><h2 id=h></h2><div id=s></div><hr><small id=r></small><p id=n></p>`;
    const $ = id => doc.getElementById(id);
    this.presenter = {
      time() { if (w.closed) { D.presenter = null; return; } const b = D.beats[D.at]; $("t").textContent = D.clockText(D.elapsed()); $("t").className = D.bar.dataset.late ? "late" : ""; $("p").textContent = `Plan: ${D.clockText(b.start)} to ${D.clockText(b.start + b.sec)}, total ${D.clockText(D.total)}`; },
      draw() { if (w.closed) return; const b = D.beats[D.at], nx = D.beats[D.at + 1]; $("h").textContent = `${b.who}: ${b.title}`; $("s").replaceChildren(...b.say.map((t, i) => { const p = doc.createElement("p"); p.textContent = t; p.className = i === D.n ? "now" : i < D.n ? "past" : ""; return p; })); $("r").textContent = b.tr; $("n").textContent = nx ? `Next: ${nx.who}, ${nx.title}` : "Last scene"; }
    };
    w.addEventListener("keydown", e => this.key(e)); this.presenter.draw(); this.presenter.time();
  },
  board(on = this.boardEl.hidden, i = 0) {
    this.boardEl.hidden = !on; if (!on) return;
    const list = h("ol", "", BOARD.map((q, n) => h("li", n === i ? "now" : "", h("button", { onclick: () => this.board(true, n) }, h("b", "", n + 1), h("span", "", q.q))))), side = h("article", "", h("h2", "", BOARD[i].q), h("p", "lead", BOARD[i].a));
    const fig = h("div", "fig"); side.append(fig); this.boardEl.replaceChildren(h("nav", "", h("h3", "", "Questions"), list), side); BOARD[i].draw(fig);
    this.boardEl.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 180 });
  },
  openDemo() { window.open(this.d.demo || DEMO_URL, "demo"); },
  key(e) {
    if (e.ctrlKey || e.metaKey || e.altKey) return; const k = e.key;
    if (!this.boardEl.hidden) { if (k === "Escape" || k === "a" || k === "A") this.board(false); else if (/^[1-9]$/.test(k) && BOARD[k - 1]) this.board(true, k - 1); return; }
    if (k === "Escape") { this.help.hidden = this.black.hidden = this.notes.hidden = true; return; }
    const act = {
      ArrowRight: () => this.next(), " ": () => this.next(), PageDown: () => this.next(), Enter: () => this.next(), ArrowLeft: () => this.back(), PageUp: () => this.back(), Backspace: () => this.back(),
      Home: () => this.go(0), End: () => this.go(this.beats.length - 1), n: () => { this.notes.hidden = !this.notes.hidden; }, w: () => this.openPresenter(), l: () => { this.laser.hidden = !this.laser.hidden; document.body.classList.toggle("no-mouse", !this.laser.hidden); },
      b: () => { this.black.hidden = !this.black.hidden; }, ".": () => { this.black.hidden = !this.black.hidden; }, a: () => this.board(true), d: () => this.openDemo(), t: () => this.tick(), h: () => this.bar.classList.toggle("gone"), "?": () => { this.help.hidden = !this.help.hidden; },
      f: () => { document.fullscreenElement ? document.exitFullscreen() : document.documentElement.requestFullscreen(); }
    }[k.length === 1 ? k.toLowerCase() : k];
    if (act) { e.preventDefault(); act(); } else if (/^[0-9]$/.test(k)) { // two quick digits make 10 to 14
      const now = Date.now(), n = this.digit && now - this.digit.t < 700 ? this.digit.n * 10 + +k : +k; this.digit = { n, t: now }; if (n >= 1 && n <= this.beats.length) this.go(n - 1);
    }
  }
};
