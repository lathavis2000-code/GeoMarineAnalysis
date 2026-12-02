// Shared helpers for the v6 UI tests (docs/21 section 11). Playwright + local chromium, no network. Page under test: starter/ai_class_log_v6_proposed.html
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v6_proposed.html") + "#rcltest";   // D-c: the test hook works only with this hash
export const SHOTS = path.join(here, "shots_v6"); fs.mkdirSync(SHOTS, { recursive: true });
export const VIEWPORTS = [{ w: 390, h: 844 }, { w: 1280, h: 800 }];
export const THEMES = ["light", "dark"];

/* the eight states of docs/21 section 3.3: how each is reached through the test hooks */
export const STATES = {
  "R-RICH": { tab: "resil", fixture: "rich", verdict: "ADOPT" },
  "R-DEMO": { tab: "resil", fixture: "empty", verdict: "ADOPT", demo: true },
  "R-EMPTY": { tab: "resil", fixture: "empty", verdict: "ADOPT" },
  "F-RICH": { tab: "fore", fixture: "rich", verdict: "ADOPT" },
  "F-DEMO": { tab: "fore", fixture: "min", verdict: "DROP-FORECAST", demo: true },
  "F-HISTORY": { tab: "fore", fixture: "rich", verdict: "DROP-FORECAST" },
  "F-MIN": { tab: "fore", fixture: "min", verdict: "ADOPT" },
  "F-PARTIAL": { tab: "fore", fixture: "partial", verdict: "ADOPT" },
};
export const EXPECT_WORDS = { "R-RICH": 49, "R-DEMO": 52, "R-EMPTY": 19, "F-RICH": 39, "F-DEMO": 45, "F-HISTORY": 41, "F-MIN": 30, "F-PARTIAL": 32 };   // STRICT rule (fix round D-a, includes the class menu value); R-DEMO stays 2 over 50 and is reported as such

export async function launch() { return chromium.launch(); }
export async function open(browser, o = {}) {
  const w = o.w || 390, h = o.h || (w < 700 ? 844 : 800);
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, colorScheme: o.dark ? "dark" : "light" });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) net.push(u); });
  if (o.init) await page.addInitScript(o.init);
  await page.goto(APP); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
export async function gotoState(page, name) {
  const s = STATES[name];
  await page.evaluate(([s]) => { RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setVerdict(s.verdict); RCLApp.useFixture(s.fixture); }, [s]);
  await page.click(`[data-a=tab][data-v=${s.tab}]`);
  if (s.demo) { await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner.rb"); }
  await page.waitForTimeout(80);
  return page.evaluate(() => (document.querySelector("[data-state]") || {}).dataset?.state);
}

/* ---- the counting rule of docs/21 section 3.1, run inside the page ---- */
export const WC_SRC = `(() => {
  const root = document.querySelector("[data-state]"); if (!root) return null;
  const SKIP = 'nav.tabs, [aria-hidden="true"], .sr, title, desc, [hidden], .toast, #vzTip, #toastHost, script, style, option';
  const items = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) {
    const n = tw.currentNode, t = n.textContent.replace(/\\s+/g, " ").trim(); if (!t) continue;
    const el = n.parentElement; if (!el || el.closest(SKIP)) continue;
    if (el.closest(".ax") && /^Now$/.test(t)) continue;      // fix round (D-a): STRICT rule, every visible word counts except numeric axis ticks (tokens without a letter) and the printed "Now" tick
    const det = el.closest("details"); if (det && !det.open && !el.closest("summary")) continue;
    const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue;
    items.push(t);
  }
  root.querySelectorAll("select").forEach(s => { if (s.selectedOptions[0]) items.push(s.selectedOptions[0].textContent.trim()); });
  const seen = new Set(), words = [], lines = [];
  for (const t of items) {
    const norm = t.replace(/\\d+/g, "#");
    // fix round (D-a): no de-duplication; a repeated template is read again by the reader
    lines.push(t);
    t.split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); });
  }
  return { count: words.length, words, lines, state: root.dataset.state };
})()`;
export const wordCount = (page) => page.evaluate(WC_SRC);

/* ---- colour maths: WCAG contrast, OKLab distance, Machado 2009 matrices at severity 1.0 in linear RGB ---- */
export const hex2rgb = h => { h = h.replace("#", ""); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16) / 255); };
export const css2rgb = c => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(",").map(s => parseFloat(s)); return { rgb: p.slice(0, 3).map(v => v / 255), a: p.length > 3 ? p[3] : 1 }; };
const lin = v => v <= 0.04045 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4);
const gam = v => { v = Math.min(1, Math.max(0, v)); return v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055; };
export const lum = rgb => { const [r, g, b] = rgb.map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
export const contrast = (a, b) => { const la = lum(a), lb = lum(b); return (Math.max(la, lb) + 0.05) / (Math.min(la, lb) + 0.05); };
export const MACHADO = {
  protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]],
  deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]],
  tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]],
};
export const simulate = (rgb, kind) => { if (kind === "normal") return rgb; const L = rgb.map(lin), M = MACHADO[kind]; return M.map(row => gam(row[0] * L[0] + row[1] * L[1] + row[2] * L[2])); };
export const oklab = rgb => {
  const [r, g, b] = rgb.map(lin);
  const l = Math.cbrt(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b), m = Math.cbrt(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b), s = Math.cbrt(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b);
  return [0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s, 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s, 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s];
};
export const dE = (a, b, kind = "normal") => { const A = oklab(simulate(a, kind)), B = oklab(simulate(b, kind)); return 100 * Math.hypot(A[0] - B[0], A[1] - B[1], A[2] - B[2]); };
export const minDE = (cols, kinds = ["normal", "protan", "deutan", "tritan"]) => { let best = Infinity, who = ""; for (let i = 0; i < cols.length; i++) for (let j = i + 1; j < cols.length; j++) for (const k of kinds) { const d = dE(cols[i][1], cols[j][1], k); if (d < best) { best = d; who = cols[i][0] + " vs " + cols[j][0] + " (" + k + ")"; } } return { d: best, who }; };

/* the design tokens as the page computes them (works in light and dark) */
export const tokens = (page) => page.evaluate(() => { const cs = getComputedStyle(document.documentElement), o = {}; ["--surface", "--bg", "--ink", "--muted", "--line", "--accent", "--accent-ink", "--accent-edge", "--accent-fill", "--eh", "--es", "--ex", "--seg-ink", "--ai-t-fill", "--ai-t-line", "--ai1", "--ai2", "--ai3", "--ai-ink", "--s-ela", "--s-math", "--s-science", "--s-social-studies", "--s-world-languages", "--s-arts", "--s-cte", "--s-special-ed", "--s-other", "--g68", "--g912", "--warn", "--warn-soft", "--bad"].forEach(k => o[k] = cs.getPropertyValue(k).trim()); return o; });

/* tiny test runner */
export function mk(name) {
  const R = { name, pass: 0, fail: 0, lines: [] };
  R.ok = (cond, msg) => { if (cond) R.pass++; else { R.fail++; R.lines.push("FAIL " + msg); } };
  R.info = (msg) => R.lines.push("  " + msg);
  R.done = () => { console.log(`${name}: ${R.pass} passed, ${R.fail} failed`); R.lines.forEach(l => console.log(l)); return R.fail; };
  return R;
}
