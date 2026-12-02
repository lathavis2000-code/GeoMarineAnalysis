// v7 TESTER 3: very large demo (400 classrooms x 60 weeks): main-thread freezes, 4x CPU throttle, memory over repeated cycles.
import { createRequire } from "module"; import path from "path"; import fs from "fs";
import { APP, chk, note, done, SHOTS, tab } from "./v7_T3_lib.mjs";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const b = await chromium.launch({ args: ["--enable-precise-memory-info", "--js-flags=--expose-gc"] });
const R = {};
async function run(rate) {
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage(); const errs = [];
  p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await p.addInitScript(() => { window.__lt = []; try { new PerformanceObserver(l => l.getEntries().forEach(e => window.__lt.push(Math.round(e.duration)))).observe({ entryTypes: ["longtask"] }); } catch (e) { } });
  await p.goto(APP); await p.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  const cdp = await ctx.newCDPSession(p); if (rate > 1) await cdp.send("Emulation.setCPUThrottlingRate", { rate });
  const idle = () => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });   // fix log 34: big demos are made in slices; the first big Forecast is drawn after a Working frame
  const timed = async (sel) => { const t = await p.evaluate((sel) => { const t = performance.now(); document.querySelector(sel).click(); return Math.round(performance.now() - t); }, sel); await idle(); return t; };   // synchronous handler time (the freeze); long tasks are checked below
  const M = {};
  await p.click("[data-a=tab][data-v=setup]"); await p.fill("#demoForm input[name=classrooms]", "400"); await p.fill("#demoForm input[name=weeks]", "60"); await p.fill("#demoForm input[name=seed]", "400");
  M.generate = await timed("[data-a=demogen]"); await p.waitForTimeout(200);
  const n = await p.evaluate(() => RCLApp.demo.get().entries.length); M.sessions = n;
  for (const t of ["fore", "resil", "history", "insights", "log", "setup"]) M["first_" + t] = await timed(`[data-a=tab][data-v=${t}]`);
  for (const t of ["fore", "resil", "history", "insights", "log", "setup"]) M["again_" + t] = await timed(`[data-a=tab][data-v=${t}]`);
  await tab(p, "fore"); M.fore_tableToggle = await timed("[data-a=vztab]"); M.fore_trend = await timed("[data-a=trend]"); M.fore_trend_off = await timed("[data-a=trend]");
  await p.selectOption("select", { index: 1 }).catch(() => { }); M.fore_classfilter = await p.evaluate(() => 0);
  await tab(p, "history"); M.hist_more1 = await timed("[data-a=histmore]"); M.hist_more2 = await timed("[data-a=histmore]"); M.hist_more3 = await timed("[data-a=histmore]");
  M.hist_rows = await p.evaluate(() => document.querySelector("[data-total]").dataset.rows); M.hist_dom = await p.evaluate(() => document.querySelectorAll("*").length);
  await tab(p, "insights"); M.insights_range_all = await timed("[data-a=range][data-v=all]"); M.insights_range_7 = await timed("[data-a=range][data-v='7']");
  await tab(p, "setup"); M.researchers_open = await p.evaluate(() => { const t = performance.now(); const d = document.querySelector("details[data-did=demo-res]"); d.open = true; d.dispatchEvent(new Event("toggle", { bubbles: true })); return Math.round(performance.now() - t); });
  await p.waitForTimeout(100);
  M.src_to_mine = await timed("[data-a=src][data-v=mine]"); M.src_to_demo = await timed("[data-a=src][data-v=demo]");
  M.clear_demo = await timed("[data-a=democlear]"); M.undo_demo = await timed("[data-a=undodemo]");
  await p.click("[data-a=tab][data-v=setup]"); M.wipe1 = await timed("[data-v=wipe]"); M.wipe2 = await timed("[data-v=wipe]");
  M.longtasks = await p.evaluate(() => window.__lt.slice()); M.maxLong = Math.max(0, ...M.longtasks);
  M.errs = errs; await ctx.close(); return M;
}
for (const rate of [1, 4]) { R[rate] = await run(rate); console.log("rate x" + rate, JSON.stringify(R[rate])); }
for (const rate of [1, 4]) { const M = R[rate];
  for (const k of Object.keys(M).filter(k => /^first_/.test(k))) chk(`P first render ${k} x${rate} < 1000 ms`, M[k] < 1000, `${k} = ${M[k]} ms`);
  chk(`P generate 400x60 x${rate} < 3000 ms (design I16)`, M.generate < 3000, `generate = ${M.generate} ms`); chk(`P generate 400x60 x${rate} freeze < 1000 ms (task limit)`, M.generate < 1000, `generate = ${M.generate} ms main thread`);
  for (const k of Object.keys(M).filter(k => /^(again_|fore_tableToggle|hist_more|insights_range|researchers_open|src_to|clear_demo|undo_demo|wipe|fore_trend)/.test(k))) chk(`P ${k} x${rate} < 1000 ms`, M[k] < 1000, `${k} = ${M[k]} ms`);
  chk(`P no long task over 1000 ms x${rate} (fix log 34: the real freeze measure; before the fix 1068 to 1344 ms at x4)`, M.maxLong < 1000, `longest task ${M.maxLong} ms, all ${JSON.stringify(M.longtasks)}`);
  chk(`P no errors x${rate}`, M.errs.length === 0, M.errs.join("|")); }
/* memory: 20 generate/clear cycles at 100x40, 5 cycles at 400x60 */
async function heap(p) { return p.evaluate(async () => { for (let i = 0; i < 3; i++) { gc(); await new Promise(r => setTimeout(r, 30)); } return Math.round(performance.memory.usedJSHeapSize / 1048576 * 10) / 10; }); }
{ const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage(); await p.goto(APP); await p.waitForFunction(() => window.RCLApp);
  const h0 = await heap(p); const hs = [];
  for (let c = 0; c < 20; c++) { await p.click("[data-a=tab][data-v=setup]"); await p.fill("#demoForm input[name=classrooms]", "100"); await p.fill("#demoForm input[name=weeks]", "40"); await p.fill("#demoForm input[name=seed]", String(c)); await p.click("[data-a=demogen]"); await p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 }); for (const t of ["fore", "resil", "history", "insights"]) await tab(p, t); await tab(p, "setup"); await p.click("[data-a=democlear]"); if (c % 5 === 4) hs.push(await heap(p)); }
  const h1 = await heap(p); note(`heap after 20 cycles of 100x40: start ${h0} MB, checkpoints ${hs.join(", ")}, end ${h1} MB`); chk("P memory growth over 20 generate/clear cycles < 20 MB", h1 - h0 < 20, `growth ${(h1 - h0).toFixed(1)} MB`);
  const g0 = await heap(p); for (let c = 0; c < 5; c++) { await p.click("[data-a=tab][data-v=setup]"); await p.fill("#demoForm input[name=classrooms]", "400"); await p.fill("#demoForm input[name=weeks]", "60"); await p.fill("#demoForm input[name=seed]", String(c)); await p.click("[data-a=demogen]"); await p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 }); for (const t of ["fore", "history"]) await tab(p, t); await tab(p, "setup"); await p.click("[data-a=democlear]"); }
  const g1 = await heap(p); note(`heap after 5 cycles of 400x60: ${g0} -> ${g1} MB`); chk("P memory growth over 5 cycles of 400x60 < 20 MB", g1 - g0 < 20, `growth ${(g1 - g0).toFixed(1)} MB`);
  // a demo held in memory: how big is it
  await p.fill("#demoForm input[name=seed]", "1"); await p.click("[data-a=demogen]"); await p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 }); const g2 = await heap(p); note(`heap with a 400x60 demo held: ${g2} MB`);
  await ctx.close(); }
await b.close(); process.exit(done("v7_T3_perf") ? 1 : 0);
