// shared helpers for the TESTER's adv_v5_*.mjs scripts (SYNTHETIC fixtures only)
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v5_proposed.html");
export const KEY = "aiclasslog.v5proposed";
export const fx = (n) => JSON.parse(fs.readFileSync(path.join(here, "adv_v5_cases", "fx_" + n + ".json"), "utf8"));
export async function newPage(browser, { w = 390, dark = false, D = null, raw = null, init = null, reduced = false, extra = null, ctxOpts = {}, today = undefined } = {}) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, colorScheme: dark ? "dark" : "light", reducedMotion: reduced ? "reduce" : "no-preference", ...ctxOpts });
  // docs/15d D4: the app now compares the last log with TODAY. Fixtures have fixed dates, so by default the page clock is fixed to two days after the
  // fixture's last entry; today = 'real' keeps the real clock, today = 'YYYY-MM-DD' fixes it to that day. Timers are not affected (setFixedTime).
  let day = today;
  if (day === undefined) { try { const st = D || (raw ? JSON.parse(raw) : null); const ds = st && st.entries ? st.entries.map(e => e.date).sort() : []; if (ds.length) day = new Date(Date.parse(ds[ds.length - 1] + "T12:00:00Z") + 2 * 864e5).toISOString().slice(0, 10); } catch (e) { day = undefined; } }
  if (day && day !== "real") await ctx.clock.setFixedTime(new Date(day + "T12:00:00"));
  const page = await ctx.newPage(); const errs = [], net = [], dialogs = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("dialog", d => { dialogs.push(d.message()); d.dismiss(); });
  page.on("request", r => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) net.push(u); });
  if (D || raw) await page.addInitScript(([k, v]) => { try { if (!localStorage.getItem(k)) localStorage.setItem(k, v); } catch (e) { /* ignore */ } }, [KEY, raw != null ? raw : JSON.stringify(D)]);
  if (init) await page.addInitScript(init);
  if (extra) await extra(page);
  await page.goto(APP);
  return { ctx, page, errs, net, dialogs };
}
export const tab = (page, n) => page.click(`#tabs button:has-text("${n}")`);
export const waitDone = async (page, to = 120000) => { await page.waitForTimeout(500); await page.waitForFunction(() => { const A = window.RCLApp && window.RCLApp.analysis; if (!A) return false; return Object.keys(A.cache).every(k => A.cache[k].status !== "running"); }, null, { timeout: to }); await page.waitForTimeout(200); };
export const sleep = ms => new Promise(r => setTimeout(r, ms));
