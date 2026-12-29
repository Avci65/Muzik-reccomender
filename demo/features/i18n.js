// Optional Turkish layer. Load after features/i18n.tr.js and after the page's own inline script.
// It only rewrites text that is already on the page; it never touches the model, the lists or the numbers.
// With language "en" the page is left as it is.
(function () {
  "use strict";
  const fx = window.DemoFx;
  if (!(window.DemoFxConfig && window.DemoFxConfig.i18n) || !fx || !fx.i18nTr || fx.i18n) return;
  const dict = fx.i18nTr, root = document.documentElement, has = (o, k) => Object.prototype.hasOwnProperty.call(o, k);

  // ---- Which language: ?lang= first, then the key that results.html already uses, then English.
  const stored = () => { try { return localStorage.getItem("demo_lang"); } catch (e) { return null; } };
  const store = l => { try { localStorage.setItem("demo_lang", l); } catch (e) { /* private window */ } };
  const asked = new URLSearchParams(location.search).get("lang");
  let lang = asked === "tr" || asked === "en" ? asked : stored() === "tr" ? "tr" : "en";
  if (lang === asked) store(lang);

  // ---- Looking a string up. Returns null when there is no Turkish for it, so the English stays.
  const part = s => { const out = find(s); return out === null ? s : out; };
  function apply(rules, s) {
    for (const [re, fn] of rules) { const m = re.exec(s); if (m) { const out = fn(m, part); if (out !== null) return out; } }
    return null;
  }
  function find(s) {
    if (has(dict.exact, s)) return dict.exact[s];
    const whole = apply(dict.patterns, s);
    if (whole !== null) return whole;
    const out = [];
    for (let rest = s; rest; ) {
      const rule = dict.sentences.find(([re]) => re.test(rest));
      if (!rule) return null;
      const m = rule[0].exec(rest);
      out.push(rule[1](m, part)); rest = rest.slice(m[0].length).trimStart();
    }
    return out.length ? out.join(" ") : null;
  }
  // Keeps the spaces around a string, which the layout relies on.
  function turn(value, look) {
    const [, before, core, after] = /^(\s*)([\s\S]*?)(\s*)$/.exec(value);
    const out = core ? (look || find)(core.replace(/\s+/g, " ")) : null;
    return out === null ? null : before + out + after;
  }

  // ---- Where not to translate: track, artist and genre names, and anything marked translate="no".
  const NAME_TEXT = ["#rows .name button", "#rows .name > span", "#stop h1", "#stop .by", "#map .place", "#pair li b", "#pair li > span.sub",
    "#slots span.t", "#draft .cell .t", "#removed li > b", "#stop .tags > span:first-child > b", "#stop .tags > span:first-child > span",
    "#artists li > span:first-child", "#artists li span.sub", "#tracks li > span:first-child", "#tracks li span.sub", "#genres li > span:first-child", "[translate=no]"].join();
  const NAME_ATTR = ["#rows .name button", "#rows .name > span", "#stop h1", "#pair li", "#slots span.t", "#artists li span", "#tracks li span", "#genres li span", "[translate=no]"].join();
  const ATTRS = ["aria-label", "title", "data-tip", "aria-valuetext"];
  const texts = new WeakMap(), attrs = new WeakMap(); // node -> what was there and what was written

  const english = node => { const r = texts.get(node); return r && r.to === node.nodeValue ? r.from : node.nodeValue; };
  // A tooltip about one track has the track title and the artist in its first two lines.
  function bubbleLook(line) {
    const lines = line.parentNode.children, third = lines[2] && lines[2].firstChild;
    if (!third || !/^(Energy [\d.]+, valence [\d.]+|Energy or valence is missing)$/.test(english(third))) return find;
    if (line === lines[0]) return s => apply([dict.special.leftTheList], s);
    return line === lines[1] ? () => null : find;
  }
  function text(node) {
    const parent = node.parentElement, record = texts.get(node);
    if (!parent || (record && record.to === node.nodeValue) || parent.closest("script,style") || parent.matches(NAME_TEXT) || parent.closest("[translate=no]")) return;
    const look = parent.parentElement && parent.parentElement.classList.contains("bubble") ? bubbleLook(parent) : find;
    const out = turn(node.nodeValue, look);
    if (out === null || out === node.nodeValue) return;
    texts.set(node, { from: node.nodeValue, to: out }); node.nodeValue = out;
  }
  function attribute(node, name) {
    const value = node.getAttribute(name), records = attrs.get(node) || {};
    if (value === null || (records[name] && records[name].to === value)) return;
    let look = find;
    if (name === "title" && node.matches("#draft .cell .t")) look = s => apply([dict.special.cellTitle], s);
    else if ((name === "title" && node.matches(NAME_ATTR)) || node.closest("[translate=no]")) return;
    const out = turn(value, look);
    if (out === null || out === value) return;
    records[name] = { from: value, to: out }; attrs.set(node, records); node.setAttribute(name, out);
  }
  function walk(node, onText, onElement) {
    if (node.nodeType === 3) return onText(node);
    if (node.nodeType !== 1) return;
    onElement(node);
    for (const child of node.childNodes) walk(child, onText, onElement);
  }
  const translate = node => walk(node, text, n => { for (const name of ATTRS) if (n.hasAttribute(name)) attribute(n, name); });
  const restore = node => walk(node, n => { const r = texts.get(n); if (r && r.to === n.nodeValue) n.nodeValue = r.from; },
    n => { const records = attrs.get(n); for (const name in records) if (n.getAttribute(name) === records[name].to) n.setAttribute(name, records[name].from); });

  // ---- The language also travels in the nav links, for browsers that keep storage per file.
  function links() {
    for (const a of document.querySelectorAll("nav a")) {
      const [page, query] = a.getAttribute("href").split("?"), q = new URLSearchParams(query);
      if ((q.get("lang") === "tr") === (lang === "tr")) continue;
      if (lang === "tr") q.set("lang", "tr"); else q.delete("lang");
      const rest = String(q);
      a.setAttribute("href", rest ? page + "?" + rest : page);
    }
  }

  const title = document.title;
  const observer = new MutationObserver(changes => {
    for (const c of changes) {
      if (!c.target.isConnected) continue;
      if (c.type === "characterData") text(c.target);
      else if (c.type === "childList") c.addedNodes.forEach(n => { if (n.isConnected) translate(n); });
      else if (c.attributeName === "href") links();
      else attribute(c.target, c.attributeName);
    }
    observer.takeRecords(); // what this layer wrote itself
  });
  function show() {
    observer.disconnect();
    if (lang === "tr") {
      root.lang = "tr";
      document.title = find(title) || title;
      translate(document.body); links();
      observer.observe(document.body, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ATTRS.concat("href") });
    } else {
      root.lang = "en";
      document.title = title;
      restore(document.body); links();
    }
  }

  // ---- results.html keeps its own dictionary (T), state.lang and EN/TR buttons; this follows them.
  const results = typeof T === "object" && typeof state === "object" && typeof render === "function" && T.en && T.tr && "lang" in state;
  if (results) {
    for (const k in T.en) if (!has(T.tr, k)) T.tr[k] = T.en[k]; // a missing key falls back to English
    if (state.lang !== lang) { state.lang = lang; render(); }
    new MutationObserver(() => {
      const now = root.lang === "tr" ? "tr" : "en";
      if (now === lang) return;
      lang = now;
      if (window.Demo) window.Demo.remember({ lang: lang === "tr" ? "tr" : null });
      show();
    }).observe(root, { attributes: true, attributeFilter: ["lang"] });
  }
  if (lang === "tr") show();

  // For other features: the current language, a lookup that falls back to the English, and a way to add strings.
  // Text they add to the page is translated by itself when its English is in the dictionary.
  fx.i18n = {
    get lang() { return lang; },
    t: s => lang === "tr" ? part(s) : s,
    add: entries => { Object.assign(dict.exact, entries); if (lang === "tr") translate(document.body); }
  };
})();
