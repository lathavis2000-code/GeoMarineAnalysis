// D3 reproduction and what-if timings (SYNTHETIC fixture app_tests/adv_v5_cases/fx_rich8x52.json). Main thread, CDP CPU throttle 1x / 4x.
// Run: node debug_v5/d3_perf.mjs   (needs the tester's helper lib; nothing in src/ or starter/ is edited)
import { chromium, newPage, fx } from "../app_tests/adv_v5_lib.mjs";
const browser = await chromium.launch(); const D = fx("rich8x52");
const med = a => { const s = [...a].sort((x, y) => x - y); return s[Math.floor(s.length / 2)]; };
const R = {};
for (const thr of [1, 4]) {
  const { page, ctx } = await newPage(browser, { D, w: 1280 });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: thr });
  R[thr + "x"] = await page.evaluate(() => {
    const F = window.RCLFore, A = window.RCLApp, table = A.tableOf(A.srcData());
    const T = fn => { const t = performance.now(); fn(); return performance.now() - t; };
    const reps = 5, o = {};
    const three = B => { for (const [t, m] of [["U-A", "HLC"], ["U-B", "HLC"]]) { const f = F.fitUsage(table, m, t); F.bootstrap(f, B); } const f = F.fitEffect(table, "HOD", "E-IMP"); F.bootstrap(f, B); };
    for (const B of [200, 100]) { o["fit+boot3_B" + B] = []; for (let i = 0; i < reps; i++) o["fit+boot3_B" + B].push(T(() => three(B))); }
    const parts = { map_UA: () => F.fitUsage(table, "HLC", "U-A"), };
    o.map_UA = []; o.boot_UA200 = []; o.boot_UB200 = []; o.boot_EIMP200 = [];
    for (let i = 0; i < reps; i++) {
      let f; o.map_UA.push(T(() => { f = F.fitUsage(table, "HLC", "U-A"); })); o.boot_UA200.push(T(() => F.bootstrap(f, 200)));
      const fb = F.fitUsage(table, "HLC", "U-B"); o.boot_UB200.push(T(() => F.bootstrap(fb, 200)));
      const fe = F.fitEffect(table, "HOD", "E-IMP"); o.boot_EIMP200.push(T(() => F.bootstrap(fe, 200)));
    }
    for (const [lab, opts] of [["analyze_B200_G2", { B: 200 }], ["analyze_B200_noG2", { B: 200, skipG2: true }], ["analyze_B100_G2", { B: 100 }], ["analyze_B100_noG2", { B: 100, skipG2: true }], ["analyze_UA_only_B100_G2", { B: 100, targets: ["U-A"] }]]) {
      o[lab] = []; for (let i = 0; i < 3; i++) o[lab].push(T(() => F.analyze(table, Object.assign({ targets: ["U-A", "U-B", "E-IMP"], horizonWeeks: 8 }, opts))));
    }
    return o;
  });
  R[thr + "x"] = Object.fromEntries(Object.entries(R[thr + "x"]).map(([k, v]) => [k, { med_s: +(med(v) / 1000).toFixed(2), max_s: +(Math.max(...v) / 1000).toFixed(2) }]));
  console.log(thr + "x", JSON.stringify(R[thr + "x"], null, 1)); await ctx.close();
}
await browser.close();
