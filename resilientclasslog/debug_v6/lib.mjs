// debug_v6 helpers (debugger). Uses only fixtures and the shipped test hooks. Never touches data_v6/eval or seeds 7101-7105/7199.
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = process.env.DBG_APP ? "file://" + process.env.DBG_APP : "file://" + path.resolve(here, "../starter/ai_class_log_v6_proposed.html") + "#rcltest";
export async function open(browser, { w = 390, dark = false } = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 844 : 800 }, colorScheme: dark ? "dark" : "light" });
  const page = await ctx.newPage(); const errs = [];
  page.on("pageerror", e => errs.push(String(e)));
  await page.goto(APP); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  return { ctx, page, errs };
}
// what the screen shows: visible text lines with class flags, counted under several rules
export const SNAP = () => {
  const vis = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { const c = getComputedStyle(e); if (c.display === "none" || c.visibility === "hidden" || parseFloat(c.opacity) === 0 || e.hidden) return false; } return true; };
  const root = document.querySelector("[data-state]"); if (!root) return null;
  const lines = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) { const n = tw.currentNode, el = n.parentElement; const t = n.textContent.replace(/\s+/g, " ").trim(); if (!t || !el) continue;
    if (el.closest("nav.tabs, [aria-hidden='true'], .sr, .sr-only, title, desc, script, style, option, #vzTip, .toast, .vz-tw")) continue;
    if (el.closest("details:not([open])") && !el.closest("summary")) continue; if (!vis(el)) continue;
    lines.push({ t, ax: !!el.closest(".ax") }); }
  const W = s => s.split(" ").filter(w => /\p{L}/u.test(w));
  const isTick = l => l.ax && (!/\p{L}/u.test(l.t) || /^Now$/.test(l.t));   // numeric axis ticks and the printed "Now" tick
  const need = lines.filter(l => /^Need \d+ more lessons$/.test(l.t));
  const all = lines.flatMap(l => W(l.t));
  const noax = lines.filter(l => !l.ax).flatMap(l => W(l.t));
  const strict = lines.filter(l => !isTick(l)).flatMap(l => W(l.t));            // every visible word except axis ticks
  const dedupe = strict.length - Math.max(0, need.length - 1) * 3;               // repeated template counted once (coder's rule on top of strict)
  const sel = [...root.querySelectorAll("select")].map(s => s.selectedOptions[0] && s.selectedOptions[0].textContent.trim()).filter(Boolean).flatMap(W);
  return { state: root.dataset.state, strict: strict.length, strictPlusSelect: strict.length + sel.length, noax: noax.length, all: all.length, coderRule: noax.length - Math.max(0, need.length - 1) * 3, needLines: need.length, lines: lines.map(l => (l.ax ? "[ax]" : "") + l.t) };
};
export async function reach(page, { tab, fixture, verdict, demo, world, today, mins }) {
  await page.evaluate(([f, v, w, t, m]) => { RCLApp.clearDemo(); RCLApp.setMins(m || null); RCLApp.setDemoWorld(w || "rising"); RCLApp.setVerdict(v); RCLApp.setToday(t || null); RCLApp.useFixture(f); }, [fixture, verdict, world, today, mins]);
  await page.click(`[data-a=tab][data-v=${tab}]`);
  if (demo) { await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner"); }
  await page.waitForTimeout(120);
}
