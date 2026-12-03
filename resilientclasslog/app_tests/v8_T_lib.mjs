// v8 TESTER library (docs/42). Playwright + headless chromium, no network. App is read only.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html");
export const V7 = path.resolve(here, "../starter/ai_class_log_v7_proposed.html");
export const V8F = path.resolve(here, "../starter/ai_class_log_v8_proposed.html");
export const SHOTS = path.resolve(here, "shots_v8_T"); fs.mkdirSync(SHOTS, { recursive: true });
export const KEY = "aiclasslog.v8proposed";
export const results = [];
export const note = (id, ok, msg, extra) => { results.push({ id, ok: !!ok, msg, extra }); console.log((ok ? "ok   " : "FAIL ") + id + " - " + msg + (extra !== undefined ? " :: " + (typeof extra === "string" ? extra : JSON.stringify(extra)).slice(0, 700) : "")); };
export const info = (m) => console.log("     " + m);
export async function open(browser, o = {}) {
  const w = o.w || 1280, h = w < 700 ? 844 : 900;
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, hasTouch: w < 700, isMobile: false });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.type() + ": " + m.text()); });
  page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  if (o.time) await page.clock.install({ time: new Date(o.time) });
  await page.goto(APP + (o.hash === false ? "" : "#rcltest"));
  await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);
  page._taps = 0;
  return { ctx, page, errs, net };
}
export const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });
export const tap = async (p, sel) => { p._taps++; await p.click(sel); await p.waitForTimeout(30); };
export const tab = async (p, t) => { p._taps++; await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(60); };
export const TABS = ["log", "history", "insights", "resil", "fore", "setup"];
export const txt = p => p.evaluate(() => document.getElementById("app").innerText);
export async function shot(p, name, full = true) { const w = p.viewportSize().width; const f = path.join(SHOTS, name + "_" + w + ".png"); await p.screenshot({ path: f, fullPage: full }); return f; }
export const ol = p => p.evaluate(() => { const e = document.getElementById("outlook"); return e ? { ...e.dataset } : null; });
export const yv = (o, k) => (o["y" + k] || "").split(",").map(Number);
// Snapshot of all six tabs (what a teacher sees), returns to the starting tab
export async function allTabs(p, label, opts = {}) {
  const s = {};
  for (const t of TABS) {
    await tab(p, t);
    s[t] = await p.evaluate((t) => {
      const app = document.getElementById("app"), root = app.querySelector(".stack"), T = app.innerText;
      const o = { text: T.slice(0, 4000) };
      if (t === "log") { o.logged = (T.match(/(\d+) of (\d+) logged/) || [])[0] || null; o.empty = /Add your classes first/.test(T); }
      if (t === "history") { o.total = root && root.dataset.total; o.entries = [...app.querySelectorAll(".card.entry")].map(e => e.innerText.replace(/\s+/g, " ").slice(0, 200)); }
      if (t === "insights") { o.sessions = root && root.dataset.sessions; const r = app.querySelector("[data-results]"); o.results = r ? r.dataset.results : null; o.resultsText = r ? r.innerText.replace(/\s+/g, " ") : null; }
      if (t === "resil") { const r = app.querySelector("[data-state]"); o.state = r && r.dataset.state; o.head = T.slice(0, 600).replace(/\s+/g, " "); }
      if (t === "fore") { const r = app.querySelector("[data-state]"); o.state = r && r.dataset.state; const e = document.getElementById("outlook"); o.ol = e ? { ...e.dataset } : null;
        o.pg = [...(e ? e.querySelectorAll("[data-pg]") : [])].map(x => x.getAttribute("data-pg") + ":" + x.innerText.replace(/\s+/g, " ")); o.olText = e ? e.innerText.slice(0, 1500) : null; }
      return o;
    }, t);
  }
  return s;
}
export function colours(src) { const m = src.match(/#[0-9a-fA-F]{3,8}\b|rgba?\([^)]*\)|hsla?\([^)]*\)/g) || []; const c = {}; m.forEach(x => { const k = x.toLowerCase().replace(/\s+/g, ""); c[k] = (c[k] || 0) + 1; }); return c; }
export function saveResults(name) { fs.writeFileSync(path.join(here, "shots_v8_T", name + ".json"), JSON.stringify(results, null, 1)); }
