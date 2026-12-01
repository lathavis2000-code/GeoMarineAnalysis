// TESTER: P6 benchmark (8 cells x 52 weeks), responsiveness, Worker / fallback paths. SYNTHETIC fixture (adv_v5_cases/fx_rich8x52.json, own generator).
// Run: node app_tests/adv_v5_app_perf.mjs   Prints a JSON result block at the end.
import { chromium, newPage, tab, waitDone, fx, sleep } from "./adv_v5_lib.mjs";
const browser = await chromium.launch(); const R = {}; let fails = 0;
const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
const med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const D = fx("rich8x52");
// ---- 1. P6 in-page compute at 1x and 4x
for (const thr of [1, 4]) {
  const { page, ctx } = await newPage(browser, { D, w: 1280 });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: thr });
  const out = await page.evaluate(() => {
    const F = window.RCLFore, A = window.RCLApp, table = A.tableOf(A.srcData()); const cells = new Set(table.map(r => r.cell)).size, weeks = Math.max(...table.map(r => r.week)) + 1;
    const T = (fn) => { const t = performance.now(); fn(); return performance.now() - t; };
    const o = { cells, weeks, rows: table.length, fitBoot: [], fitBootUA: [], full: [] };
    for (let i = 0; i < 5; i++) {
      o.fitBootUA.push(T(() => { const f = F.fitUsage(table, "HLC", "U-A"); F.bootstrap(f, 200); }));
      o.fitBoot.push(T(() => { for (const [t, m] of [["U-A", "HLC"], ["U-B", "HLC"]]) { const f = F.fitUsage(table, m, t); F.bootstrap(f, 200); } const f = F.fitEffect(table, "HOD", "E-IMP"); F.bootstrap(f, 200); }));
    }
    for (let i = 0; i < 3; i++) o.full.push(T(() => F.analyze(table, { targets: ["U-A", "U-B", "E-IMP"], B: 200, horizonWeeks: 8 })));
    return o;
  });
  R["inpage_" + thr + "x"] = { cells: out.cells, weeks: out.weeks, rows: out.rows, fitBoot_UA_med_s: med(out.fitBootUA) / 1000, fitBoot_UA_max_s: Math.max(...out.fitBootUA) / 1000, fitBoot_3targets_med_s: med(out.fitBoot) / 1000, fitBoot_3targets_max_s: Math.max(...out.fitBoot) / 1000, fullAnalysis_med_s: med(out.full) / 1000, fullAnalysis_max_s: Math.max(...out.full) / 1000 };
  console.log(thr + "x", JSON.stringify(R["inpage_" + thr + "x"]));
  await ctx.close();
}
// ---- 2. end-to-end worker time in the UI at 4x and responsiveness (long tasks on main thread)
for (const thr of [1, 4]) {
  const runs = [];
  for (let rep = 0; rep < 3; rep++) {
    const { page, ctx, errs } = await newPage(browser, { D, w: 390 });
    const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: thr });
    await page.evaluate(() => { window.__lt = []; window.__gap = 0; let last = performance.now(); setInterval(() => { const n = performance.now(); window.__gap = Math.max(window.__gap, n - last - 20); last = n; }, 20); try { new PerformanceObserver(l => l.getEntries().forEach(e => window.__lt.push(e.duration))).observe({ entryTypes: ["longtask"] }); } catch (e) { /* ignore */ } });
    const t0 = Date.now(); await tab(page, "Forecast");
    await page.waitForFunction(() => { const A = window.RCLApp.analysis; return Object.keys(A.cache).length && Object.keys(A.cache).every(k => A.cache[k].status === "done"); }, null, { timeout: 180000 });
    const t = (Date.now() - t0) / 1000;
    const m = await page.evaluate(() => { const A = window.RCLApp.analysis, k = Object.keys(A.cache)[0]; return { mode: A.cache[k].mode, ms: A.cache[k].ms, fallbacks: A.fallbacks, maxGap: window.__gap, longtasks: window.__lt.length, maxLong: Math.max(0, ...window.__lt) }; });
    runs.push({ wall_s: t, ...m, errs: errs.length }); await ctx.close();
  }
  R["ui_worker_" + thr + "x"] = runs; console.log("UI worker " + thr + "x", JSON.stringify(runs));
}
const w4 = R.ui_worker_4x; ok(w4.every(r => r.mode === "worker"), "4x throttle: worker path not spuriously replaced by fallback (watchdog 4 s)");
ok(w4.every(r => r.maxGap < 250), "4x: main thread stays responsive with Worker (max timer gap " + Math.max(...w4.map(r => r.maxGap)).toFixed(0) + " ms)");
R.p6_verdict = { budget_median_s: 3, budget_p95_s: 6, fitBoot_3targets_4x_med_s: R.inpage_4x.fitBoot_3targets_med_s, fitBoot_3targets_4x_max_s: R.inpage_4x.fitBoot_3targets_max_s, full_4x_med_s: R.inpage_4x.fullAnalysis_med_s, full_4x_max_s: R.inpage_4x.fullAnalysis_max_s };
ok(R.inpage_4x.fitBoot_3targets_med_s <= 3, "P6 (fit + B=200 for U-A, U-B, E-IMP; 8 cells x 52 wk; 4x): median " + R.inpage_4x.fitBoot_3targets_med_s.toFixed(2) + " s <= 3");
ok(R.inpage_4x.fitBoot_3targets_max_s <= 6, "P6 max-of-5 " + R.inpage_4x.fitBoot_3targets_max_s.toFixed(2) + " s <= 6");
ok(R.inpage_4x.fullAnalysis_med_s <= 3, "full app analysis (with G2) 4x median " + R.inpage_4x.fullAnalysis_med_s.toFixed(2) + " s <= 3 (informational for P6; app job includes G2)");
// ---- 3. fallback paths
async function fallbackCase(name, init, expectMode, expectStatus = "done") {
  const { page, ctx, errs } = await newPage(browser, { D: fx("struct40"), w: 390, init });
  await page.evaluate(() => { window.__gap = 0; let last = performance.now(); setInterval(() => { const n = performance.now(); window.__gap = Math.max(window.__gap, n - last - 20); last = n; }, 20); });
  const t0 = Date.now(); await tab(page, "Forecast");
  await page.waitForFunction(() => { const A = window.RCLApp.analysis; return Object.keys(A.cache).length && Object.keys(A.cache).every(k => A.cache[k].status !== "running"); }, null, { timeout: 60000 });
  const m = await page.evaluate(() => { const A = window.RCLApp.analysis, k = Object.keys(A.cache)[0], e = A.cache[k]; return { status: e.status, mode: e.mode, fallbacks: A.fallbacks, maxGap: window.__gap, svg: document.querySelectorAll("svg.vz-svg").length, text: document.getElementById("fcStatus") ? document.getElementById("fcStatus").textContent : "" }; });
  const wall = (Date.now() - t0) / 1000;
  ok(m.status === expectStatus && m.mode === expectMode, `${name}: finished via ${m.mode} in ${wall.toFixed(1)} s (status ${m.status}); errors ${errs.length}`);
  if (expectStatus === "done") ok(m.svg > 0, name + ": charts rendered"); else R["errtext_" + name] = await page.evaluate(() => document.body.innerText.slice(0, 400)); ok(m.maxGap < 400, `${name}: longest event-loop gap ${m.maxGap.toFixed(0)} ms`);
  R["fallback_" + name] = { wall_s: wall, ...m, errs: errs.slice(0, 2) }; await ctx.close();
}
await fallbackCase("no_Worker", "window.Worker = undefined;", "main-thread");
await fallbackCase("Worker_throws", "window.Worker = function(){ throw new Error('blocked'); };", "main-thread");
await fallbackCase("Worker_silent", "window.Worker = function(){ this.postMessage=function(){}; this.terminate=function(){}; };", "main-thread");
await fallbackCase("Worker_onerror", "window.Worker = function(){ var s=this; this.postMessage=function(){ setTimeout(function(){ s.onerror && s.onerror(new Event('error')); },50); }; this.terminate=function(){}; };", "main-thread");
await fallbackCase("no_Blob_URL", "URL.createObjectURL = function(){ throw new Error('no blob'); };", "main-thread");
// worker that posts an error message
await fallbackCase("Worker_posts_error", "window.Worker = function(){ var s=this; this.postMessage=function(m){ setTimeout(function(){ s.onmessage && s.onmessage({data:{id:m.id,type:'error',message:'boom'}}); },30); }; this.terminate=function(){}; };", "worker", "error");
// ---- 4. rapid interaction while computing: switch tabs / source repeatedly
{
  const { page, ctx, errs } = await newPage(browser, { D: fx("rich8x52"), w: 390 });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await tab(page, "Forecast");
  for (let i = 0; i < 6; i++) { await tab(page, i % 2 ? "Resilience" : "Forecast"); await page.click('button:has-text("8 wk")').catch(() => {}); await page.click('button:has-text("4 wk")').catch(() => {}); }
  await tab(page, "Forecast"); await waitDone(page, 120000);
  const st = await page.evaluate(() => ({ n: document.querySelectorAll("svg.vz-svg").length, run: !!window.RCLApp.analysis.run }));
  ok(errs.length === 0 && st.n > 0 && !st.run, "rapid tab/horizon switching at 4x: no errors, charts present, no dangling run " + errs.join("|")); await ctx.close();
}
console.log("RESULT_JSON " + JSON.stringify(R)); console.log(fails ? "FAILURES " + fails : "ALL PASSED"); await browser.close(); process.exit(fails ? 1 : 0);
