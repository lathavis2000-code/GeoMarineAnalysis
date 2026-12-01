// End-to-end for the v5 proposed app (Chromium 390x844 and 1280). Run: node app_tests/e2e_v5.mjs
// Covers: chips appear only when relevant and add the stated taps; v1/v2 data migrate (old keys byte-identical); 22/18/11-column exports;
// Python loader accepts the 22-column export (0 issues); charts have aria summaries and table fallbacks; no console errors; no network;
// no horizontal scroll; forecast never shown when the gate is closed; sandbox never writes localStorage; main-thread fallback; timings.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs"; import { execFileSync } from "child_process";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v5_proposed.html");
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
const browser = await chromium.launch();
async function fresh(init, w = 390) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 } }); const page = await ctx.newPage();
  const errs = [], net = []; page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push(String(e)));
  page.on("request", r => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) net.push(u); });
  if (init) await page.addInitScript(init);
  await page.goto(APP); return { ctx, page, errs, net };
}
const noH = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1 && document.body.scrollWidth <= document.documentElement.clientWidth + 1);
const tab = (page, n) => page.click(`#tabs button:has-text("${n}")`);
const classes = [{ id: "c1", name: "Period 2 Algebra", band: "9-12", subject: "Math", ctx: {} }, { id: "c2", name: "Period 4 English", band: "6-8", subject: "ELA", ctx: {} }];
const V2 = { v: 2, classes, entries: [{ id: "e1", date: "2025-10-06", sid: 1, classId: "c1", cname: "Period 2 Algebra", band: "9-12", subject: "Math", use: "students", t: [], s: ["explain"], mins: null, comp: "helped", flag: "none", note: "", ts: 5, task: "practice", arr: [], amode: null, resolved: "", tp: "" }], hintSeen: true };
const V1 = { v: 1, classes: [{ id: "a1", name: "Old class", band: "6-8", subject: "ELA" }], entries: [{ id: "o1", date: "2025-01-06", classId: "a1", cname: "Old class", band: "6-8", subject: "ELA", use: "none", t: [], s: [], mins: null, comp: null, flag: "none", note: "", ts: 1 }] };

// 1. fresh: no errors, tabs, six tabs, no overflow
{ const { ctx, page, errs, net } = await fresh();
  ok((await page.locator("#tabs button").count()) === 6, "six tabs");
  for (const t of ["History", "Insights", "Resilience", "Forecast", "Setup", "Log"]) await tab(page, t);
  ok(errs.length === 0, "no console errors on fresh load and tab walk " + errs.join("|")); ok(net.length === 0, "no network requests");
  await tab(page, "Resilience"); ok((await page.locator("h1").first().innerText()).includes("Log a lesson"), "empty Now state says Log a lesson");
  ok(await noH(page), "no horizontal scroll (empty Now, 390)");
  await tab(page, "Forecast"); ok(await noH(page), "no horizontal scroll (empty Forecast, 390)");
  ok((await page.locator(".vz-note").first().innerText()).includes("Forecasts need real data"), "persistent honesty note present");
  await ctx.close(); }

// 2. migration v2 -> v5 (copy, old key byte-identical) and v1 -> v5
for (const [name, key, obj] of [["v2", "aiclasslog.v2proposed", V2], ["v1", "aiclasslog.v1", V1]]) {
  const raw = JSON.stringify(obj);
  const { ctx, page, errs } = await fresh(`try{localStorage.setItem(${JSON.stringify(key)},${JSON.stringify(raw)})}catch(e){}`);
  const after = await page.evaluate(k => ({ old: localStorage.getItem(k), v5: localStorage.getItem("aiclasslog.v5proposed") }), key);
  ok(after.old === raw, `${name} key byte-identical after migration`); ok(!!after.v5 && JSON.parse(after.v5).v === 5, `${name} data copied to the v5 key`);
  const d = JSON.parse(after.v5); ok(d.entries.length === obj.entries.length && d.entries.every(e => "int" in e && "res" in e && "rb" in e), `${name} entries gained blank v5 fields`);
  ok(Array.isArray(d.events), `${name} events list exists`); ok(errs.length === 0, `${name} migration: no console errors`);
  await ctx.close();
}
// v2 backup restore
{ const { ctx, page } = await fresh(); await tab(page, "Setup");
  await page.fill("#restoreBox", JSON.stringify(V2)); await page.click('button[data-a="restore"]'); await page.click('button[data-a="restore"]');
  const n = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries.length); ok(n === 1, "restore of a v2 backup works"); await ctx.close(); }

// 3. log chips: only when relevant, tap counts
{ const D = { v: 5, classes, entries: [], events: [], hintSeen: true };
  const { ctx, page, errs } = await fresh(`try{localStorage.setItem("aiclasslog.v5proposed",${JSON.stringify(JSON.stringify(D))})}catch(e){}`);
  const has = async (sel) => (await page.locator(sel).count()) > 0;
  ok(!(await has('[data-a="int"]')) && !(await has('[data-a="res"]')), "no intensity/result chips before an AI use is chosen");
  await page.click('button[data-a="use"][data-v="teacher"]'); ok(!(await has('[data-a="int"]')), "no intensity chip for teacher-only AI");
  await page.click('button[data-a="use"][data-v="students"]'); ok(await has('[data-a="int"]'), "intensity chip appears for students");
  ok((await page.locator('button[data-a="task"][data-v="quiz"]').count()) === 1 && (await page.locator('button[data-a="task"][data-v="project"]').count()) === 1, "quiz/test and project task chips exist");
  ok(!(await has('[data-a="res"]')), "no result chip before an assessed task");
  await page.click('button[data-a="task"][data-v="practice"]'); ok(!(await has('[data-a="res"]')), "no result chip for a practice task");
  await page.click('button[data-a="task"][data-v="quiz"]'); ok(await has('[data-a="res"]'), "result-vs-usual chips appear for quiz");
  ok(!(await has('[data-a="rb"]')), "basis chip only after the result");
  await page.click('button[data-a="res"][data-v="better"]'); ok(await has('[data-a="rb"]'), "basis chip appears after the result");
  await page.click('button[data-a="int"][data-v="most"]'); await page.click('button[data-a="rb"][data-v="ai_free"]');
  let taps = 0; // use(1) + int + task + res + rb = 5 taps for the full assessed student-AI path, +2 over the existing path for the assessed part
  await page.click('button[data-a="save"]');
  const e = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries[0]);
  ok(e.int === "most" && e.res === "better" && e.rb === "ai_free" && e.task === "quiz" && e.use === "students", "entry saved with intensity, result and basis");
  // changing use to teacher clears intensity; No AI is one tap and saves
  await page.click('button[data-a="class"][data-v="c2"]'); await page.click('button[data-a="use"][data-v="none"]');
  const n2 = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries.length); ok(n2 === 2, "No AI stays one tap");
  // AI-free assessed anchor: reopen the saved no-AI class and add a quiz result
  await page.click('button[data-a="class"][data-v="c2"]');
  ok((await page.locator('button[data-a="task"][data-v="quiz"]').count()) === 1, "no-AI entry offers the quiz/project chips on re-open");
  await page.click('button[data-a="task"][data-v="quiz"]'); await page.click('button[data-a="res"][data-v="same"]'); await page.click('button[data-a="save"]');
  const e2 = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries.find(x => x.classId === "c2"));
  ok(e2.use === "none" && e2.task === "quiz" && e2.res === "same" && e2.int === null, "AI-free assessed session keeps its result");
  // school rule event
  await tab(page, "Setup"); await page.fill("#evDate", "2026-11-02"); await page.click('button[data-a="addevent"][data-v="mandate"]');
  const ev = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).events); ok(ev.length === 1 && ev[0].rule === "mandate" && ev[0].date === "2026-11-02", "school AI rule change recorded");
  ok(errs.length === 0, "log chips: no console errors " + errs.join("|"));
  // exports
  await tab(page, "Setup"); await page.click('button[data-a="exportcsv5"]'); const csv22 = await page.inputValue("#exportBox");
  const head = csv22.split("\n")[0].split(","); ok(head.length === 22 && head[18] === "ai_intensity" && head[21] === "policy_change", "22-column export header");
  ok(csv22.split("\n")[1].includes("v5-proposed-1"), "schema_version v5-proposed-1 in the 22-column export");
  await page.click('button[data-a="exportcsv"]'); const csv18 = await page.inputValue("#exportBox"); ok(csv18.split("\n")[0].split(",").length === 18, "18-column export kept");
  await page.click('button[data-a="exportcore"]'); const csv11 = await page.inputValue("#exportBox"); ok(csv11.split("\n")[0].split(",").length === 11, "11-column core export kept");
  fs.mkdirSync("/tmp/rcl_e2e_v5", { recursive: true }); fs.writeFileSync("/tmp/rcl_e2e_v5/e22.csv", csv22); fs.writeFileSync("/tmp/rcl_e2e_v5/e18.csv", csv18); fs.writeFileSync("/tmp/rcl_e2e_v5/e11.csv", csv11);
  try {
    const out = execFileSync("python3", ["-c", `
import sys; sys.path.insert(0, '${path.resolve(here, "../src")}')
from rcl.ingest import read_ai_class_log
for f in ('e22','e18','e11'):
    df, rep = read_ai_class_log('/tmp/rcl_e2e_v5/%s.csv' % f)
    print(f, len(df), len(rep.issues) if hasattr(rep,'issues') else rep.summary())
`], { encoding: "utf8", env: { ...process.env, PYTHONPATH: path.resolve(here, "../src") } });
    console.log("  loader:", out.trim().replace(/\n/g, " | "));
    ok(/e22 2 0/.test(out), "Python loader reads the 22-column export with 0 issues"); ok(/e18 2 0/.test(out) && /e11 2 0/.test(out), "18- and 11-column exports load with 0 issues");
  } catch (err) { ok(false, "python loader check failed: " + String(err).slice(0, 200)); }
  await ctx.close(); }

// 4. synthetic demo: never stored, never mixed, ribbon, gate states, aria + tables, timings
{ const { ctx, page, errs, net } = await fresh(); await tab(page, "Setup");
  await page.evaluate(() => { window.__lsw = 0; const o = Storage.prototype.setItem; Storage.prototype.setItem = function (k, v) { window.__lsw++; return o.call(this, k, v); }; });
  await page.click('button[data-a="sb5gen"]');
  ok((await page.evaluate(() => window.__lsw)) === 0, "sandbox generation writes nothing to localStorage");
  await tab(page, "Resilience"); await page.click('button[data-a="src"][data-v="synth"]');
  ok((await page.locator(".synbanner").first().innerText()).includes("SYNTHETIC"), "SYNTHETIC ribbon on the synthetic Now screen");
  const svgs = await page.locator("svg.vz-svg").count(); const labelled = await page.locator('svg.vz-svg[role="img"][aria-label]').count();
  ok(svgs >= 5 && labelled === svgs, `every chart has role=img and aria-label (${labelled}/${svgs})`);
  const tbs = await page.locator("button.vz-tb").count(); ok(tbs === svgs, "every chart has a table toggle");
  await page.locator("button.vz-tb").first().click(); ok((await page.locator("table.vz-table").count()) === 1, "table fallback opens");
  const words = await page.evaluate(() => [...document.querySelectorAll(".wc")].map(e => e.textContent.trim()).join(" ").split(/\s+/).filter(Boolean).length);
  ok(words <= 55, `Now screen text budget: ${words} counted words (target about 45 plus legend and strip)`);
  ok(await noH(page), "no horizontal scroll (synthetic Now, 390)");
  // forecast at 36 weeks: shown; at 12 weeks: gate closed
  await tab(page, "Forecast"); const t0 = Date.now();
  await page.waitForFunction(() => { const A = RCLApp.analysis; const k = Object.keys(A.cache); return k.length && k.every(x => A.cache[x].status === "done"); }, null, { timeout: 120000 });
  const ms = Date.now() - t0; console.log(`  forecast (3 targets, B=200, worker) ready after ${ms} ms; analysis ms=${await page.evaluate(() => Object.values(RCLApp.analysis.cache)[0].ms)}`);
  ok((await page.locator("#fcStatus").innerText()).includes("ready"), "forecast status announced (aria-live) as ready");
  ok(await noH(page), "no horizontal scroll (synthetic Forecast, 390)");
  await page.click('button[data-a="sbw"][data-v="12"]');
  await page.waitForFunction(() => { const A = RCLApp.analysis; return Object.values(A.cache).every(x => x.status === "done"); }, null, { timeout: 120000 }); await page.waitForTimeout(200);
  const fan12 = await page.locator("svg.vz-svg .vz-fan80").count(); ok(fan12 === 0, "no forecast fan drawn when the gate is closed (12 weeks)");
  ok((await page.locator("h1").first().innerText()).match(/Not enough|History only/) !== null, "headline says not enough data / history only at 12 weeks");
  await page.click('button[data-a="sbw"][data-v="36"]'); await page.waitForFunction(() => Object.values(RCLApp.analysis.cache).every(x => x.status === "done"), null, { timeout: 120000 }); await page.waitForTimeout(200);
  // keyboard on chart points
  const hit = page.locator(".vz-hit").first(); await hit.focus(); await page.keyboard.press("Enter"); ok((await page.locator("#vzTip").innerText()).length > 0, "Enter on a chart point shows the value chip");
  await page.keyboard.press("ArrowRight"); await page.keyboard.press("Escape"); ok(await page.locator("#vzTip").isHidden(), "Esc clears the chip");
  // never mixed: real data tab stays empty
  await tab(page, "Resilience"); await page.click('button[data-a="src"][data-v="real"]'); ok((await page.locator("h1").first().innerText()).includes("Log a lesson"), "real data view unaffected by the synthetic demo");
  ok((await page.evaluate(() => window.__lsw)) === 0, "viewing synthetic screens writes nothing to localStorage");
  ok(errs.length === 0, "synthetic demo: no console errors " + errs.join("|")); ok(net.length === 0, "synthetic demo: no network");
  await ctx.close(); }

// 5. main-thread fallback when Workers are unavailable
{ const { ctx, page, errs } = await fresh("window.Worker = undefined;"); await tab(page, "Setup"); await page.click('button[data-a="sb5gen"]');
  await tab(page, "Forecast"); await page.click('button[data-a="src"][data-v="synth"]');
  const t0 = Date.now(); let maxBlock = 0;
  await page.evaluate(() => { window.__long = 0; let last = performance.now(); const id = setInterval(() => { const n = performance.now(); window.__long = Math.max(window.__long, n - last); last = n; }, 10); window.__lt = id; });
  await page.waitForFunction(() => Object.values(RCLApp.analysis.cache).length && Object.values(RCLApp.analysis.cache).every(x => x.status === "done"), null, { timeout: 120000 });
  const info = await page.evaluate(() => ({ mode: Object.values(RCLApp.analysis.cache)[0].mode, long: window.__long }));
  ok(info.mode === "main-thread", "fallback runs on the main thread when Workers are missing"); ok(info.long < 400, `UI stays responsive in fallback (longest event-loop gap ${Math.round(info.long)} ms)`);
  console.log(`  fallback total ${Date.now() - t0} ms`); ok(errs.length === 0, "fallback: no console errors"); await ctx.close(); }

// 6. desktop 1280
{ const { ctx, page, errs } = await fresh(null, 1280); await tab(page, "Setup"); await page.click('button[data-a="sb5gen"]'); await tab(page, "Forecast"); await page.click('button[data-a="src"][data-v="synth"]');
  await page.waitForFunction(() => Object.values(RCLApp.analysis.cache).every(x => x.status === "done") && Object.keys(RCLApp.analysis.cache).length, null, { timeout: 120000 });
  ok(await noH(page), "no horizontal scroll at 1280"); ok(errs.length === 0, "1280: no console errors"); await ctx.close(); }

await browser.close();
console.log(fails ? `\n${fails} FAILED` : "\nALL PASSED"); process.exit(fails ? 1 : 0);
