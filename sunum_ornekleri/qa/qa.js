// Opens every scene and step of the decks and reports script errors, text outside the slide, small text and overlapping text.
// node qa/qa.js <folder for pictures> [deck ...]      PLAYWRIGHT = folder of an installed playwright-core
const { chromium } = require(process.env.PLAYWRIGHT || "playwright-core"), fs = require("fs"), path = require("path");
const [out, ...want] = process.argv.slice(2), root = path.resolve(__dirname, ".."), only = process.env.SCENES ? process.env.SCENES.split(",").map(Number) : null;
const decks = want.length ? want : fs.readdirSync(root).filter(f => /^\d_.*\.html$/.test(f)).map(f => f.slice(0, -5));
const [W, H] = (process.env.SIZE || "1366x768").split("x").map(Number);
function check() {
  const st = document.getElementById("stage").getBoundingClientRect(), k = st.width / 1920, out = [], boxes = [];
  const walk = document.createTreeWalker(document.getElementById("stage"), NodeFilter.SHOW_TEXT), done = new Set();
  while (walk.nextNode()) {
    const n = walk.currentNode, p = n.parentElement, text = n.textContent.trim(); if (!text || p.closest(".hud, .notes, .help, .board[hidden], [data-qa=skip], .world :not([data-qa=on]), [hidden], style, script, title")) continue;
    let o = 1, e = p, hidden = false; while (e && e.id !== "stage") { const c = getComputedStyle(e); o *= +c.opacity; if (c.visibility === "hidden" || c.display === "none") hidden = true; e = e.parentElement; } if (hidden || o < .15) continue;
    const r = document.createRange(); r.selectNodeContents(n); const b = r.getBoundingClientRect(); if (!b.width || !b.height) continue;
    const x = (b.left - st.left) / k, y = (b.top - st.top) / k, w = b.width / k, h = b.height / k, m = p.getCTM && p.ownerSVGElement ? Math.hypot(p.getScreenCTM().a, p.getScreenCTM().b) / k : (() => { let s = 1, q = p; while (q && q.id !== "stage") { const t = getComputedStyle(q).transform; if (t && t !== "none") { const M = new DOMMatrix(t); s *= Math.hypot(M.a, M.b); } q = q.parentElement; } return s; })();
    const size = parseFloat(getComputedStyle(p).fontSize) * m;
    if (x < -2 || y < -2 || x + w > 1922 || y + h > 1036) { if (!p.closest("[data-qa=bleed]")) out.push(`outside: "${text.slice(0, 40)}" ${Math.round(x)},${Math.round(y)} ${Math.round(w)}x${Math.round(h)}`); }
    if (size < 21.5 && !p.closest("[data-qa=small]")) out.push(`small ${size.toFixed(0)}px: "${text.slice(0, 40)}"`);
    if (!p.closest("[data-qa=over]")) boxes.push({ text, x, y: y + h * .16, w, h: h * .68, p });
  }
  for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const a = boxes[i], b = boxes[j]; if (a.p === b.p) continue; const w = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x), h = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y); if (w > 3 && h > 3) out.push(`overlap: "${a.text.slice(0, 26)}" and "${b.text.slice(0, 26)}"`); }
  return out;
}
(async () => {
  const browser = await chromium.launch(); fs.mkdirSync(out, { recursive: true });
  const jobs = [], report = {};
  for (const deck of decks) {
    const p = await browser.newPage(); await p.goto("file:///" + path.join(root, deck + ".html").replace(/\\/g, "/")); const plan = await p.evaluate(() => Deck.beats.map(b => b.say.length)); report[deck] = { sec: await p.evaluate(() => Deck.total), scenes: plan.length, bad: [] }; await p.close();
    const states = plan.flatMap((n, i) => [...Array(n).keys()].map(k => [i + 1, k])).filter(([i]) => !only || only.includes(i));
    for (let c = 0; c < 3; c++) jobs.push({ deck, plan, states: states.filter((_, i) => i % 3 === c) });
  }
  const work = async () => { while (jobs.length) { const { deck, plan, states } = jobs.shift(), p = await browser.newPage({ viewport: { width: W, height: H } }), bad = report[deck].bad; let now = "";
    p.on("pageerror", e => bad.push(`${now} ERROR ${e.message}`)); p.on("console", m => m.type() === "error" && bad.push(`${now} console ${m.text()}`));
    for (const [i, k] of states) { now = `${i}.${k}`; await p.goto("about:blank"); await p.goto(`file:///${path.join(root, deck + ".html").replace(/\\/g, "/")}#${i}.${k}`); await p.waitForFunction(r => Deck.ready === r, now, { timeout: 8000 }).catch(() => bad.push(now + " step not reached")); await p.waitForTimeout(k ? 350 : 1500);
      if (k === 0) await p.evaluate(() => Deck.scene.flush()); const steps = await p.evaluate(() => Deck.scene.steps.length + 1); if (steps !== plan[i - 1]) bad.push(`${now} has ${steps} steps, script has ${plan[i - 1]}`);
      for (const t of await p.evaluate(check)) bad.push(now + " " + t); await p.screenshot({ path: path.join(out, `${deck}-${String(i).padStart(2, "0")}.${k}.png`) }); }
    await p.close(); } };
  await Promise.all([...Array(6)].map(work)); await browser.close();
  for (const d in report) { console.log(`== ${d}: ${report[d].scenes} scenes, ${report[d].sec} s, ${report[d].bad.length} notes`); [...new Set(report[d].bad)].sort((a, b) => parseFloat(a) - parseFloat(b)).slice(0, 30).forEach(x => console.log("  " + x)); }
})();
