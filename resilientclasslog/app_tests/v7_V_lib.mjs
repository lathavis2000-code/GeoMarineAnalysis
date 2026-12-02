// v7 VERIFIER library (fresh, written independently). Playwright + headless chromium, no network. App is read only.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html");
export const SHOTS = "/tmp/claude-0/-home-user-GeoMarineAnalysis/5be1362a-3052-58c8-ab69-ae3adc068b39/scratchpad/shots_V";
fs.mkdirSync(SHOTS, { recursive: true });
export const findings = [];
export const note = (id, ok, msg, extra) => { findings.push({ id, ok: !!ok, msg, extra }); console.log((ok ? "ok   " : "FAIL ") + id + " - " + msg + (extra !== undefined && !ok ? " :: " + JSON.stringify(extra).slice(0, 500) : "")); };
export async function open(browser, o = {}) {
  const ctx = o.ctx || await browser.newContext({ viewport: { width: o.w || 1280, height: o.h || (o.w && o.w < 700 ? 844 : 900) }, colorScheme: o.dark ? "dark" : "light" });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  if (o.time) await page.clock.install({ time: new Date(o.time) });
  await page.goto(APP);
  await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
export const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });
export const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(60); };
export const TABS = ["log", "history", "insights", "resil", "fore", "setup"];
export const txt = p => p.evaluate(() => document.getElementById("app").innerText);
export const words = s => (s.match(/[A-Za-z0-9%’'.,+-]+/g) || []).filter(w => /[A-Za-z0-9]/.test(w)).length;
let shotN = 0;
export async function shot(p, name, full = true) { shotN++; const f = path.join(SHOTS, String(shotN).padStart(3, "0") + "_" + name + ".png"); await p.screenshot({ path: f, fullPage: full }); return f; }
export async function addClass(p, name, band, subject) {
  await tab(p, "setup");
  await p.fill("#newName", name); await p.selectOption("#newBand", band); await p.selectOption("#newSubj", subject);
  await p.click("[data-a=addclass]"); await p.waitForTimeout(40);
}
export async function setDay(p, iso) { await p.clock.setSystemTime(new Date(iso + "T10:00:00")); await p.evaluate(() => window.dispatchEvent(new Event("focus"))); await p.waitForTimeout(20); }
export async function logSession(p, s) {
  await tab(p, "log");
  await p.locator("[data-a=class]", { hasText: s.cls }).first().click();
  await p.click(`[data-a=use][data-v=${s.use}]`);
  if (s.use === "none") { await p.waitForTimeout(20); return; }
  if (s.int && (s.use === "students" || s.use === "both")) await p.click(`[data-a=int][data-v=${s.int}]`);
  if (s.comp) await p.click(`[data-a=comp][data-v=${s.comp}]`);
  await p.click("[data-a=save]"); await p.waitForTimeout(25);
  if (await p.$("[data-a=resolved]")) await p.click("[data-a=resolved][data-v=skip]");
}
export async function demo(p, { n, w, seed, world }) {
  await tab(p, "setup");
  await p.fill("#df-classrooms", String(n)); await p.fill("#df-weeks", String(w)); await p.fill("#df-seed", String(seed));
  await p.check(`input[name=world][value=${world}]`);
  await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(100);
}
export const ls = p => p.evaluate(() => Object.fromEntries(Object.keys(localStorage).map(k => [k, localStorage.getItem(k).length])));
export const dn = s => { const [y, m, d] = s.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 86400000); };
export const iso = n => new Date(n * 86400000).toISOString().slice(0, 10);
export const mon = d => d - ((new Date(d * 86400000).getUTCDay() + 6) % 7);
