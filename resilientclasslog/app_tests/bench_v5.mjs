// Timing of the on-device model in Chromium (desktop, and with 4x CPU throttle as a stand-in for a mid-range phone).
// Table = the in-page synthetic demo (6 classes x 44 weeks). Run: node app_tests/bench_v5.mjs
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v5_proposed.html");
const browser = await chromium.launch();
for (const thr of [1, 4]) {
  const page = await (await browser.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
  await page.goto(APP); await page.click('#tabs button:has-text("Setup")'); await page.click('button[data-a="sb5gen"]');
  if (thr > 1) { const c = await page.context().newCDPSession(page); await c.send("Emulation.setCPUThrottlingRate", { rate: thr }); }
  const r = await page.evaluate(() => {
    const F = window.RCLFore, A = window.RCLApp, table = A.tableOf(A.srcData()), o = {};
    let t = performance.now(); const f = F.fitUsage(table, "HLC", "U-A"); o.mapUsage = performance.now() - t;
    t = performance.now(); F.bootstrap(f, 200); o.boot200Usage = performance.now() - t;
    t = performance.now(); const fe = F.fitEffect(table, "HOD", "E-IMP"); o.mapEffect = performance.now() - t;
    t = performance.now(); F.bootstrap(fe, 200); o.boot200Effect = performance.now() - t;
    t = performance.now(); F.analyze(table, { targets: ["U-A", "U-B", "E-IMP"], B: 200 }); o.fullAnalysis = performance.now() - t;
    o.rows = table.length; return o;
  });
  console.log(`CPU throttle ${thr}x:`, Object.entries(r).map(([k, v]) => `${k}=${Math.round(v)}${k === "rows" ? "" : " ms"}`).join("  "));
  await page.close();
}
await browser.close();
