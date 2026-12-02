// v7 fix round 2 (verify doc 35: D7, D8, "chart explains the flat line"). Checks the caption under the AI-use chart and that the Trend view follows the data.
// Usage: node v7_fix2_caption.mjs [app.html] [shotsDir]   (defaults: the v7 file, no screenshots)
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(process.argv[2] || path.resolve(here, "../starter/ai_class_log_v7_proposed.html"));
const SHOTS = process.argv[3] || null; if (SHOTS) fs.mkdirSync(SHOTS, { recursive: true });
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log("FAIL:", m); } };
const b = await chromium.launch();
async function open(w, dark) {
  const ctx = await b.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, colorScheme: dark ? "dark" : "light" });
  const p = await ctx.newPage(); const errs = []; p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await p.clock.install({ time: new Date("2026-12-02T10:00:00") });
  await p.goto(APP); await p.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);
  return { p, errs };
}
const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });
const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(60); };
async function demo(p, n, world) {
  await tab(p, "setup"); await p.fill("#df-classrooms", String(n)); await p.fill("#df-weeks", "40"); await p.fill("#df-seed", "7");
  await p.check(`input[name=world][value=${world}]`); await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(100);
}
const setTrend = async (p, on) => { const cur = await p.getAttribute("[data-a=trend]", "aria-pressed"); if ((cur === "true") !== on) { await p.click("[data-a=trend]"); await idle(p); await p.waitForTimeout(80); } };
const read = p => p.evaluate(() => { const r = document.querySelector("[data-fc4]"), c = document.querySelector("[data-msg=fc-caption]"); const sh = r ? r.getAttribute("data-fc4").split(",").map(Number) : null;

  const lg = [...document.querySelectorAll("[data-chart=use] [data-legend]")].map(e => e.textContent.trim()); return { fc4: sh, lg, cap: c ? c.textContent : null, view: r && r.getAttribute("data-view") }; });
const shot = async (p, name) => { if (!SHOTS) return; const el = await p.$("[data-chart=use]"); await (el || p).screenshot({ path: path.join(SHOTS, name + ".png") }); };
const expectAvg = { rising: /^Held flat; ignores the rise\.$/, falling: /^Held flat; ignores the fall\.$/, flat: /^Held flat\.$/ };
for (const cfg of [{ w: 390, dark: false }, { w: 1280, dark: true }]) {
  const { p, errs } = await open(cfg.w, cfg.dark); const tag = `${cfg.w}${cfg.dark ? "d" : "l"}`;
  for (const n of [1, 20, 200]) for (const world of ["rising", "flat", "falling"]) {
    await demo(p, n, world); await tab(p, "fore"); await setTrend(p, false);
    const a = await read(p); if (n === 200) await shot(p, `${tag}_${world}_avg`);
    await setTrend(p, true); const t = await read(p); if (n === 200) await shot(p, `${tag}_${world}_trend`); await setTrend(p, false);
    console.log(`${tag} n=${n} ${world}: avg q50 ${(100 * a.fc4[1]).toFixed(1)} "${a.cap}" | trend q50 ${(100 * t.fc4[1]).toFixed(1)} "${t.cap}"`);
    if (!SHOTS || !/before/.test(SHOTS)) {
      ok(a.view === "avg" && t.view === "trend", `${tag} ${n} ${world}: views`);
      if (n >= 20) ok(expectAvg[world].test(a.cap || ""), `${tag} ${n} ${world}: avg caption "${a.cap}"`);
      else ok(/^Held flat/.test(a.cap || ""), `${tag} ${n} ${world}: avg caption "${a.cap}"`);
      ok(a.lg.includes("6-week average") && t.lg.includes("12-week trend"), `${tag} ${n} ${world}: legends ${a.lg} / ${t.lg}`);
      ok(t.cap === null, `${tag} ${n} ${world}: trend caption "${t.cap}"`);
    }
    // the Trend view follows the data: above the recent average when rising, below when falling, close to it when flat
    if (world === "rising") ok(t.fc4[1] > a.fc4[1] + 0.05, `${tag} ${n} rising: trend ${t.fc4[1]} above avg ${a.fc4[1]}`);
    if (world === "falling") ok(t.fc4[1] < a.fc4[1] - 0.05, `${tag} ${n} falling: trend ${t.fc4[1]} below avg ${a.fc4[1]}`);
    if (world === "flat" && n >= 20) ok(Math.abs(t.fc4[1] - a.fc4[1]) < 0.06, `${tag} ${n} flat: trend ${t.fc4[1]} near avg ${a.fc4[1]}`);
  }
  ok(!(await p.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1)), `${tag}: no horizontal overflow`);
  ok(errs.length === 0, `${tag}: no console errors ${errs}`);
  await p.context().close();
}
await b.close();
console.log(`v7_fix2_caption: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
