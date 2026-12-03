// v8 outlook screenshots (390 and 1280 wide, light and dark) and the true word count of the Forecast tab. Playwright, headless, no network.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html") + "#rcltest";
const SHOTS = path.join(here, "shots_v8"); fs.mkdirSync(SHOTS, { recursive: true });
// same counting rule as the v7 tests (v7_smoke.mjs WC), applied to the whole Forecast root and to #outlook alone
const SKIP = 'nav.tabs, [aria-hidden="true"], .sr, title, desc, [hidden], .toast, #vzTip, #toastHost, script, style, option';
const WC = sel => `(() => { const root = document.querySelector(${JSON.stringify(sel)}); if (!root) return null; const SKIP = ${JSON.stringify(SKIP)}; const words = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) { const n = tw.currentNode, t = n.textContent.replace(/\\s+/g, " ").trim(); if (!t) continue; const el = n.parentElement; if (!el || el.closest(SKIP)) continue;
    if (el.closest(".ax") && /^Now$/.test(t)) continue; const det = el.closest("details"); if (det && !det.open && !el.closest("summary")) continue;
    const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue; t.split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); }
  root.querySelectorAll("select").forEach(s => { if (s.selectedOptions[0]) s.selectedOptions[0].textContent.trim().split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); });
  return words.length; })()`;
const b = await chromium.launch(); const counts = {}; const errs = [];
// the outlook section alone. Test-only: a temporary style tag hides the fixed tab bar during the capture (otherwise it is painted over the section); the app is not changed
async function shotOutlook(p, file) { const hs = await p.addStyleTag({ content: "nav.tabs{display:none !important}" }); await p.waitForTimeout(150); await p.locator("#outlook").screenshot({ path: file });
  await hs.evaluate(e => e.remove()); await p.waitForTimeout(100); }
for (const [w, dark] of [[390, false], [390, true], [1280, false], [1280, true]]) {
  const ctx = await b.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, colorScheme: dark ? "dark" : "light" });
  const p = await ctx.newPage(); p.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.text()); }); p.on("pageerror", e => errs.push("PAGEERR " + e));
  await p.goto(APP); await p.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  const tag = `${w}${dark ? "d" : "l"}`;
  // fix round 1: the Log form with the always-visible "Result today?" row (one class, Quiz chosen, average typed, before the AI choice)
  await p.evaluate(() => RCLApp.loadMine({ entries: [], classes: [{ id: "c1", name: "Bio P2", band: "9-12", subject: "Science", ctx: {} }] }));
  await p.click("[data-a=tab][data-v=log]"); await p.waitForTimeout(80); await p.click("[data-a=task][data-v=quiz]"); await p.fill("#avgIn", "71"); await p.waitForTimeout(80);
  await p.screenshot({ path: path.join(SHOTS, `log_result_row_${tag}.png`), fullPage: false });
  // My data, empty (OL-EMPTY) and a teacher's first two results (OL-WAIT)
  await p.click("[data-a=tab][data-v=fore]"); await p.waitForTimeout(100);
  counts["F-MIN+OL-EMPTY@" + tag] = [await p.evaluate(WC("[data-state]")), await p.evaluate(WC("#outlook"))];
  await shotOutlook(p, path.join(SHOTS, `outlook_empty_${tag}.png`));
  // default demo (6 x 60, seed 7050, rising): OL-READY
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }));
  await p.click("[data-a=tab][data-v=fore]"); await p.waitForTimeout(200);
  counts["F-DEMO+OL-READY@" + tag] = [await p.evaluate(WC("[data-state]")), await p.evaluate(WC("#outlook"))];
  await shotOutlook(p, path.join(SHOTS, `outlook_demo_${tag}.png`));
  await p.screenshot({ path: path.join(SHOTS, `forecast_demo_full_${tag}.png`), fullPage: true });
  // a plan with tipping risk, How-this-works open
  for (const id of ["everyday", "homework", "project"]) await p.selectOption("#ol-" + id, "heavy");
  await p.click("#outlook details.olhow summary"); await p.waitForTimeout(80);      /* opened by a click, so it stays open (S.open) across the plan change below */
  await p.selectOption("#ol-quiz", "heavy"); await p.waitForTimeout(80);
  counts["F-DEMO+OL-READY-howopen@" + tag] = [await p.evaluate(WC("[data-state]")), await p.evaluate(WC("#outlook"))];
  await shotOutlook(p, path.join(SHOTS, `outlook_demo_heavyplan_howopen_${tag}.png`));
  // 12-week demo: OL-WAIT
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 6, weeks: 12, seed: 7050, world: "rising" }));
  await p.click("[data-a=tab][data-v=fore]"); await p.waitForTimeout(150);
  await shotOutlook(p, path.join(SHOTS, `outlook_wait12_${tag}.png`));
  const sw = await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1); if (!sw) errs.push("horizontal scroll at " + tag);
  await ctx.close();
}
console.log("WORD COUNTS [whole Forecast root, #outlook only]", JSON.stringify(counts, null, 1));
console.log("errors/warnings:", errs.length ? errs.join(" | ") : "none");
await b.close();
