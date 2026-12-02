// adv_v6: independent tester helpers (do not reuse the coder's counters or data-mark analysis)
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = process.env.ADV_APP ? "file://" + process.env.ADV_APP : "file://" + path.resolve(here, "../starter/ai_class_log_v6_proposed.html") + "#rcltest";
export const SHOTS = path.join(here, "shots_adv_v6"); fs.mkdirSync(SHOTS, { recursive: true });
export async function openPage(browser, { w = 390, h, dark = false, init, reduced = false } = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: h || (w < 700 ? 844 : 800) }, colorScheme: dark ? "dark" : "light", reducedMotion: reduced ? "reduce" : "no-preference" });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.type() + ": " + m.text()); });
  page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  if (init) await page.addInitScript(init);
  await page.goto(APP); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
// own state reachability (via the shipped test hooks; each recipe is my own)
export const RECIPES = {
  "R-RICH": { tab: "resil", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" },
  "R-DEMO": { tab: "resil", fixture: "empty", verdict: "DROP-FORECAST", demo: true },
  "R-EMPTY": { tab: "resil", fixture: "empty", verdict: null },
  "F-RICH-KEEP": { tab: "fore", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" },
  "F-RICH-ADOPT": { tab: "fore", fixture: "rich", verdict: "ADOPT" },
  "F-DEMO-DROP": { tab: "fore", fixture: "empty", verdict: "DROP-FORECAST", demo: true },
  "F-DEMO-KEEP": { tab: "fore", fixture: "empty", verdict: "KEEP-EXPERIMENTAL", demo: true },
  "F-DEMO-NULLVERDICT": { tab: "fore", fixture: "empty", verdict: null, demo: true },
  "F-DEMO-NULLWORLD": { tab: "fore", fixture: "empty", verdict: "KEEP-EXPERIMENTAL", demo: true, world: "null" },
  "F-HISTORY": { tab: "fore", fixture: "rich", verdict: "DROP-FORECAST" },
  "F-HISTORY-NULL": { tab: "fore", fixture: "rich", verdict: null },
  "F-MIN": { tab: "fore", fixture: "min", verdict: "KEEP-EXPERIMENTAL" },
  "F-PARTIAL": { tab: "fore", fixture: "partial", verdict: "KEEP-EXPERIMENTAL" },
  "F-NULLFIX": { tab: "fore", fixture: "null", verdict: "KEEP-EXPERIMENTAL" },
};
export async function reach(page, name) {
  const s = RECIPES[name];
  await page.evaluate(([s]) => { RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setDemoWorld(s.world || "rising"); RCLApp.setVerdict(s.verdict); RCLApp.useFixture(s.fixture); }, [s]);
  await page.click(`[data-a=tab][data-v=${s.tab}]`);
  if (s.demo) { await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner"); }
  await page.waitForTimeout(120);
  return page.evaluate(() => (document.querySelector("[data-state]") || {}).dataset?.state || null);
}
export function mk(name) { const R = { name, pass: 0, fail: 0, lines: [] }; R.ok = (c, m) => { if (c) R.pass++; else { R.fail++; R.lines.push("FAIL " + m); } }; R.info = m => R.lines.push("  " + m); R.done = () => { console.log(`${name}: ${R.pass} passed, ${R.fail} failed`); R.lines.forEach(l => console.log(l)); return R.fail; }; return R; }
// colour maths (own implementation)
const lin = v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
const gam = v => { v = Math.min(1, Math.max(0, v)); return v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; };
export const parseCss = c => { const m = c && c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[,\s/]+/).filter(Boolean).map(Number); return { rgb: p.slice(0, 3).map(v => v / 255), a: p.length > 3 ? p[3] : 1 }; };
export const MACH = { protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]], deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]], tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]] };
export const sim = (rgb, k) => { if (k === "normal") return rgb; const L = rgb.map(lin); return MACH[k].map(r => gam(r[0] * L[0] + r[1] * L[1] + r[2] * L[2])); };
export const lab = rgb => { const [r, g, b] = rgb.map(lin); const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b); return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s]; };
export const dist = (a, b, k) => { const A = lab(sim(a, k)), B = lab(sim(b, k)); return 100 * Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]); };
export const relLum = rgb => { const [r, g, b] = rgb.map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const x = relLum(a), y = relLum(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
