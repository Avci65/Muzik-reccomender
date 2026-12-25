// Shared drawing helpers and the example that every deck shows: one real listener of the demo.
"use strict";
const px = v => typeof v === "number" ? v + "px" : v;
const box = (x, y, w, hh, cls, ...kids) => h("div", { class: cls || "", style: `position:absolute;left:${px(x)};top:${px(y)};${w != null ? `width:${px(w)};` : ""}${hh != null ? `height:${px(hh)};` : ""}` }, ...kids);
const txt = (x, y, size, str, cls, style = "") => h("div", { class: "txt " + (cls || ""), style: `position:absolute;left:${px(x)};top:${px(y)};font-size:${size}px;${style}` }, str);
const layer = (cls, ...kids) => s("svg", { class: "layer " + (cls || ""), viewBox: "0 0 1920 1080", width: 1920, height: 1080, style: "position:absolute;left:0;top:0;overflow:visible;pointer-events:none" }, ...kids);
const line = pts => pts.map((p, i) => (i ? "L" : "M") + p[0].toFixed(1) + " " + p[1].toFixed(1)).join("");
const smooth = pts => pts.map((p, i) => { if (!i) return `M${p[0]} ${p[1]}`; const q = pts[i - 1], m = (q[0] + p[0]) / 2; return `C${m} ${q[1]} ${m} ${p[1]} ${p[0]} ${p[1]}`; }).join("");
// The listener of the merge example and the four moments of the merge: first song, a skip, the repeat places, the finished list.
const WHO = DATA.listeners.niche, MIX = WHO.mixed, STAGES = [[0], [1, 2], [3, 4, 5, 6, 7], [8, 9]];
const plain = t => t.replace(/ \(.*\)$/, "");
const M4 = DATA.sets.m4a, LF = DATA.sets.lfm, YA = DATA.sets.yambda;
const COUNT = [["als_raw", "Raw count"], ["als_log", "Logarithm"], ["als_binary", "Played or not"]];
const gainText = x => "+" + Math.round(x.mixed.gain * 100) + "%";
const VARIANTS = [["base_cf", "Collaborative only"], ["mixed_hybrid", "Mixed hybrid"], ["mixed_no_repeat", "Mix without repeat places"], ["repeat_delta_matched", "Collaborative with the same repeats"]];
const canvas = (host, w = 1920, hh = 1080) => { const c = h("canvas", { width: w, height: hh, style: `position:absolute;left:0;top:0;width:${w}px;height:${hh}px;pointer-events:none` }); host.append(c); return c.getContext("2d"); };
