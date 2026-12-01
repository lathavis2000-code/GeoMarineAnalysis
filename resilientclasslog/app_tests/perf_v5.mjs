// D3 / P6 for the progressive app pipeline (docs/15d section 4; amendment A3a): MAIN-THREAD time at 1x and 4x CDP CPU throttle (a throttled
// Web Worker is NOT slowed by CDP, so the throttled main thread is the P6 stand-in, docs/15b D3). 8 cells x 52 weeks, 5 repetitions.
//   first   = MAP fits + B = 100 bootstrap (U-A, U-B, E-IMP) + all summaries: what the first paint needs. Target (P6): median <= 3 s, max <= 6 s at 4x.
//   g2 U-A  = the usage fan can be drawn;  g2 E-IMP = the effect fan can be drawn;  full = refined to B = 200.
// Run: node app_tests/perf_v5.mjs
import { chromium, newPage, fx } from "./adv_v5_lib.mjs";
const browser = await chromium.launch(); const D = fx("rich8x52"); let fails = 0; const R = {};
const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };
const med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
for (const thr of [1, 4]) {
  const { page, ctx } = await newPage(browser, { D, w: 1280 });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: thr });
  const reps = await page.evaluate(() => {
    const F = window.RCLFore, A = window.RCLApp, table = A.tableOf(A.srcData()), out = [];
    for (let i = 0; i < 5; i++) {
      const g = F.analyzeGen(table, { targets: ["U-A", "U-B", "E-IMP"], B: 200, firstB: 100, progressive: true, g2Targets: ["U-A", "E-IMP"], priority: ["U-A", "E-IMP"], horizonWeeks: 8, cache: { ens: {}, g2: {} } });
      const t0 = performance.now(), o = {}; let r = g.next(), maxChunk = 0, last = t0;
      while (!r.done) { const now = performance.now(); maxChunk = Math.max(maxChunk, now - last); last = now; const st = r.value.stage; if (!(st in o) && (st === "first" || st.indexOf("g2done:") === 0 || st === "refined")) o[st] = performance.now() - t0; r = g.next(); }
      o.full = performance.now() - t0; o.maxChunk = maxChunk; o.B_now = r.value.B_now; o.refining = r.value.refining; out.push(o);
    }
    return out;
  });
  const m = k => med(reps.map(r => r[k])) / 1000;
  R[thr + "x"] = { first_med_s: m("first"), first_max_s: Math.max(...reps.map(r => r.first)) / 1000, g2_UA_med_s: m("g2done:U-A"), g2_EIMP_med_s: m("g2done:E-IMP"), full_med_s: m("full"), full_max_s: Math.max(...reps.map(r => r.full)) / 1000, maxChunk_ms: Math.max(...reps.map(r => r.maxChunk)) };
  console.log(thr + "x", JSON.stringify(R[thr + "x"])); ok(reps.every(r => r.B_now === 200 && r.refining === false), thr + "x: pipeline ends at B = 200, refining false");
  await ctx.close();
}
ok(R["4x"].first_med_s <= 3, `P6 (first result, B = 100, 8 cells x 52 wk, 4x main thread): median ${R["4x"].first_med_s.toFixed(2)} s <= 3`);
ok(R["4x"].first_max_s <= 6, `P6 max of 5: ${R["4x"].first_max_s.toFixed(2)} s <= 6`);
console.log("RESULT_JSON " + JSON.stringify(R)); console.log(fails ? "FAILURES " + fails : "ALL PASSED"); await browser.close(); process.exit(fails ? 1 : 0);
