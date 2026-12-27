// Prints the first script errors of a deck: node qa/err.js <deck>
const { chromium } = require(process.env.PLAYWRIGHT || "playwright-core"), path = require("path");
(async () => { const b = await chromium.launch(), p = await b.newPage(); p.on("pageerror", e => console.log(e.stack.split("\n").slice(0, 4).join("\n"))); p.on("console", m => m.type() === "error" && console.log(m.text())); await p.goto("file:///" + path.resolve(__dirname, "..", process.argv[2] + ".html").replace(/\\/g, "/")); await p.waitForTimeout(600); await b.close(); })();
