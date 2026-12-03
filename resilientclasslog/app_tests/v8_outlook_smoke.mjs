// v8 10-year outlook smoke test (docs/40 section 10, condensed). Playwright + local chromium, headless, no network.
// Page: starter/ai_class_log_v8_proposed.html#rcltest. Drives the UI only (no model hooks) except where noted.
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html") + "#rcltest";
let fails = 0, passes = 0;
function ok(c, m) { if (c) passes++; else { fails++; console.log("FAIL:", m); } }

const b = await chromium.launch();
const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
const p = await ctx.newPage(); const errs = [], net = [];
p.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.type() + ": " + m.text()); });
p.on("pageerror", e => errs.push("PAGEERR " + e));
p.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
await p.goto(APP); await p.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
const idle = () => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 60000 });
const tab = async t => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(); await p.waitForTimeout(60); };
const ol = () => p.evaluate(() => { const e = document.getElementById("outlook"); return e ? { ...e.dataset } : null; });

// 1. My data, empty: the outlook is there and empty
await tab("fore");
let o = await ol(); ok(o && o.outlookState === "OL-EMPTY", "empty start: OL-EMPTY " + JSON.stringify(o));
const planDefault = o.olPlan;
ok(planDefault === "everyday:logged|quiz:logged|project:logged|homework:logged|collab:logged|found:0|redesign:0", "default plan key " + planDefault);

// 2. Make demo data with the defaults (expect 60 weeks)
await tab("setup");
ok((await p.inputValue("#demoForm input[name=weeks]")) === "60", "weeks field defaults to 60");
await p.click("[data-a=demogen]"); await idle(); await p.waitForTimeout(100);
const st = await p.evaluate(() => ({ ...document.getElementById("demoStats").dataset }));
ok(st.weeks === "60" && st.classrooms === "6" && st.seed === "7050" && st.world === "rising", "demo defaults " + JSON.stringify(st));

// 3. Forecast: drawn state, data-y1..y10
await tab("fore");
o = await ol();
ok(o && o.outlookState === "OL-READY", "demo default: OL-READY " + (o && o.outlookState));
let allIn = true, pOk = true;
for (let k = 0; k <= 10; k++) {
  const v = (o["y" + k] || "").split(",").map(Number);
  ok(v.length === 13 && v.every(Number.isFinite), `data-y${k} has 13 numbers (fix round 1: L, F, chances, then retention R)`);
  if (v.slice(0, 6).concat(v.slice(10)).some(x => x < 0 || x > 100)) allIn = false;
  if (v[8] + v[9] > 1 + 1e-9) pOk = false;
}
ok(allIn, "all L, F and R in [0, 100]"); ok(pOk, "pOn + pTip <= 1");
ok(+o.olN === 1000 && o.olLearned != null && o.olAsis10, "seed, n, learned and as-logged present");
ok(!!(await p.$("#outlook [data-chart=ol-learn] svg [data-mark=median]")) && !!(await p.$("#outlook [data-chart=ol-free] svg [data-mark=range]")) && !!(await p.$("#outlook [data-chart=ol-odds] svg")), "outlook charts drawn");
ok(/Not tested/.test(await p.textContent("#outlook")) && !!(await p.$("#outlook .synbanner")), "Not tested tag and SYNTHETIC ribbon");
ok(!!(await p.$("#outlook [data-chart=ol-how] details.olhow")), "How this forecast works card");
const y10a = o.y10;

// 4. Change one plan selector: Year 10 median changes immediately, focus is kept, and going back restores the numbers exactly
await p.selectOption("#ol-homework", "heavy"); await p.waitForTimeout(80);
o = await ol();
ok(o.olPlan.includes("homework:heavy"), "plan key follows the select " + o.olPlan);
const L10a = +y10a.split(",")[0], L10b = +o.y10.split(",")[0], F10a = +y10a.split(",")[3], F10b = +o.y10.split(",")[3];
ok(L10a !== L10b, `Year 10 Learning median changes (${L10a} -> ${L10b})`);
console.log(`homework heavy: L50 Y10 ${L10a} -> ${L10b}, Learning without AI F50 Y10 ${F10a} -> ${F10b}`);
ok(await p.evaluate(() => document.activeElement && document.activeElement.id === "ol-homework"), "focus kept on the select");
await p.click("[data-a=olt][data-v=redesign]"); await p.waitForTimeout(80);
const o2 = await ol(); ok(o2.olPlan.endsWith("redesign:1") && o2.y10 !== o.y10, "Redesigned assessments toggle changes the outlook");
await p.click("[data-a=olt][data-v=redesign]"); await p.selectOption("#ol-homework", "logged"); await p.waitForTimeout(80);
ok((await ol()).y10 === y10a, "back to the default plan restores data-y10 exactly");

// 5. Clear demo data: the outlook resets to My data (empty), plan back to defaults
await p.selectOption("#ol-quiz", "none"); await p.waitForTimeout(50);
await tab("setup"); await p.click("[data-a=democlear]"); await p.waitForTimeout(100);
await tab("fore");
o = await ol();
ok(o.outlookState === "OL-EMPTY" && o.olPlan === planDefault && o.y10 === undefined, "after Clear demo: OL-EMPTY and default plan " + JSON.stringify(o));
ok(await p.evaluate(() => document.getElementById("app").dataset.src) === "mine", "source back to mine");

ok(errs.length === 0, "no console errors or warnings: " + errs.join(" | "));
ok(net.length === 0, "no network: " + net.join(" | "));
await b.close();
console.log(`v8 outlook smoke: ${passes} passed, ${fails} failed`); process.exit(fails ? 1 : 0);
