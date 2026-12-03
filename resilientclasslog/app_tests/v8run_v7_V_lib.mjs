// v7 VERIFIER library (fresh, written independently). Playwright + headless chromium, no network. App is read only.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html");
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

export async function story20(p) {
const plan = [];
const mk = (w, d, cls, use, int, comp) => plan.push({ date: iso(dn("2026-09-14") + 7 * w + d), cls, use, int, comp });
const M="P1 Math", E="P2 ELA";
mk(0,0,M,"none"); mk(1,2,E,"teacher"); mk(2,0,M,"students","little","helped"); mk(3,2,E,"students","little","same");
mk(4,0,M,"none"); mk(4,2,E,"students","half","helped");
mk(5,0,M,"students","half","same"); mk(5,2,E,"students","half","helped");
mk(6,0,M,"none"); mk(6,2,E,"students","most","hindered");
mk(7,0,M,"students","most","same"); mk(7,2,E,"students","half","same");
mk(8,0,M,"students","most","same"); mk(8,2,E,"students","most","helped");
mk(9,0,M,"students","most","hindered"); mk(9,2,E,"teacher");
mk(10,0,M,"students","most","same"); mk(10,2,E,"students","most","hindered");
mk(11,0,M,"students","most","same"); mk(11,1,E,"students","most","helped");
  for (const s of plan) { await setDay(p, s.date); await logSession(p, s); }
  await setDay(p, "2026-12-02");
  return plan;
}

/* Reads the Forecast screen the way a person sees it, plus geometry of the marks (y pixel -> percent through the page's own axis labels). */
export const forecastSnap = p => p.evaluate(() => {
  const app = document.getElementById("app"), root = app.querySelector("[data-state]");
  const svg = app.querySelector("svg.vz-svg"); const o = { state: root && root.dataset.state, view: root && root.dataset.view, src: root && root.dataset.src, fc4: root && root.dataset.fc4, fc8: root && root.dataset.fc8, h1: (app.querySelector("h1") || {}).innerText, text: app.innerText };
  o.tags = [...app.querySelectorAll(".tag")].map(e => e.innerText);
  o.legend = [...app.querySelectorAll(".vz-legend")].map(e => e.innerText.replace(/\s+/g, " "));
  o.trendBtn = (() => { const b = app.querySelector("[data-a=trend]"); return b ? b.getAttribute("aria-pressed") : null; })();
  if (svg) {
    const yAt = pct => { };
    const t = [...svg.querySelectorAll("text.ax")].filter(e => /^(0|100)%$/.test(e.textContent)); const t0 = t.find(e => e.textContent === "0%"), t1 = t.find(e => e.textContent === "100%"); if (!t0 || !t1) return o; const y0 = +t0.getAttribute("y") - 4, y1 = +t1.getAttribute("y") - 4;
    const pct = y => Math.round((y0 - y) / (y0 - y1) * 1000) / 10;
    const nums = d => (d.match(/-?\d+(\.\d+)?/g) || []).map(Number);
    const ll = svg.querySelector("path.m-lline"); o.logged = ll ? (() => { const n = nums(ll.getAttribute("d")); const r = []; for (let i = 0; i < n.length; i += 2) r.push(pct(n[i + 1])); return r; })() : [];
    const fl = [...svg.querySelectorAll("path.m-fline")]; o.fline = fl.map(f => { const n = nums(f.getAttribute("d")); const r = []; for (let i = 0; i < n.length; i += 2) r.push([Math.round(n[i]), pct(n[i + 1])]); return r; });
    const rg = [...svg.querySelectorAll("path.m-range")]; o.range = rg.map(f => { const n = nums(f.getAttribute("d")); const ys = []; for (let i = 0; i < n.length; i += 2) ys.push(n[i + 1]); return [pct(Math.max(...ys)), pct(Math.min(...ys))]; });
    o.rangeRaw = rg.map(f => f.getAttribute("d"));
    o.band = rg.map(f => { const n = nums(f.getAttribute("d")); const pts = []; for (let i = 0; i < n.length; i += 2) pts.push([n[i], n[i + 1]]); const seg = (a, b) => { const q = pts.filter(q => q[0] >= a && q[0] <= b); return q.length ? [pct(Math.max(...q.map(x => x[1]))), pct(Math.min(...q.map(x => x[1])))] : null; }; return { b4: seg(0, 446), b8: seg(446.5, 9999) }; })[0] || null;
    const tl = svg.querySelector("path.m-tline"); o.tline = tl ? (() => { const n = nums(tl.getAttribute("d")); const r = []; for (let i = 0; i < n.length; i += 2) r.push(pct(n[i + 1])); return r; })() : null;
    o.tips = [...svg.querySelectorAll("circle.vz-hit")].map(c => c.getAttribute("data-tip")).filter(Boolean);
    o.val = [...svg.querySelectorAll("text.val")].map(e => e.textContent);
    o.aria = svg.getAttribute("aria-label");
    o.xlabels = [...svg.querySelectorAll("text.ax")].map(e => e.textContent).filter(s => !/%/.test(s));
  }
  o.rows = [...app.querySelectorAll(".vz-rows, .rrow, .stackbar")].length;
  return o;
});
export const setTrend = async (p, on) => { const cur = await p.getAttribute("[data-a=trend]", "aria-pressed"); if ((cur === "true") !== on) { await p.click("[data-a=trend]"); await idle(p); await p.waitForTimeout(80); } };

/* One line per tab: what a person reads about source and size. */
export async function observe(p, label, o = {}) {
  const r = { label };
  for (const t of TABS) {
    await tab(p, t); const x = await txt(p); r[t] = x;
    if (t === "insights") { const b = p.getByRole("button", { name: /All time/ }); if (await b.count()) { await b.click(); await p.waitForTimeout(80); r.insightsAll = await txt(p); } }
    if (o.shots) await shot(p, `${o.shots}_${t}`, false);
  }
  const pick = (s, re) => { const m = s.match(re); return m ? m[0] : null; };
  const src = await p.evaluate(() => { const e = document.querySelector("[data-a=src][aria-pressed=true]"); return e ? e.innerText : null; });
  const sum = {
    label, srcPressed: src,
    log: /Add your classes first/.test(r.log) ? "no classes" : (/demo|Demo data|read.?only|Switch to My data|Back to my data/i.test(r.log.split("\n").slice(3).join(" ")) ? "demo notice" : "classes: " + (r.log.match(/(\d+) of (\d+) logged/) || [""])[0]),
    history: pick(r.history, /\d[\d,]* entr(y|ies)/) || (/No entries yet/.test(r.history) ? "No entries yet" : "?"),
    insights: (/Nothing to show/.test(r.insights) ? "Nothing to show" : (pick(r.insightsAll || r.insights, /[\d,]+\nClass sessions? logged/) || "?").replace("\n", " ")),
    resil: r.resil.split("\n").filter(l => /^(AI in|No AI in|Not enough|Add)/.test(l))[0] || r.resil.split("\n").slice(0, 3).join(" | "),
    fore: r.fore.split("\n").filter(l => /^(If |Not enough|Paused)/.test(l))[0] || r.fore.split("\n").slice(0, 3).join(" | "),
    ribbons: TABS.slice(0, 5).map(t => /SYNTHETIC/.test(r[t]) ? "S" : "-").join("") + (/SYNTHETIC DATA|SYNTHETIC\n/.test(r.setup) && /Demo data is on|Clear demo data/.test(r.setup) ? "S" : "-"),
    setupDemo: /Clear demo data/.test(r.setup) ? "demo present" : "no demo", demoStats: pick(r.setup, /\d[\d,]* classrooms?, \d+ weeks, [\d,]+ sessions[^\n]*/),
  };
  return { sum, r };
}
