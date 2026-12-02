// v7 TESTER 1 shared library. Playwright + local chromium (headless), no network. App under test (read only): starter/ai_class_log_v7_proposed.html
// Everything the tests compare against is recomputed HERE from the entries that were logged (or from the demo entries the page itself holds), never read back from the page's own model.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
export const APP_PLAIN = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html");
export const SHOTS = path.join(here, "shots_v7_T1"); fs.mkdirSync(SHOTS, { recursive: true });

/* ---------- result recorder ---------- */
export const R = { pass: 0, fail: 0, rows: [] };
export function check(id, cond, msg, extra) {
  if (cond) R.pass++; else { R.fail++; console.log("FAIL", id, "-", msg, extra !== undefined ? JSON.stringify(extra).slice(0, 400) : ""); }
  R.rows.push({ id, pass: !!cond, msg, extra: cond ? undefined : extra });
}
export const near = (a, b, tol) => Math.abs(a - b) <= tol;
export function summary(tag) { console.log(`\n== ${tag}: ${R.pass} passed, ${R.fail} failed ==`); return R; }

/* ---------- browser helpers ---------- */
export async function open(browser, o = {}) {
  const w = o.w || 1280, h = o.h || (w < 700 ? 844 : 900);
  const ctx = await browser.newContext({ viewport: { width: w, height: h }, colorScheme: o.dark ? "dark" : "light" });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  if (o.time) await page.clock.install({ time: new Date(o.time) });
  await page.goto(o.plain ? APP_PLAIN : APP);
  await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
export const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });   // fix log 34: big demos are made in slices, the first big Forecast is drawn after a Working frame
export const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(30); };
export const attr = (p, sel, a) => p.evaluate(([s, a]) => { const e = document.querySelector(s); return e ? e.getAttribute(a) : null; }, [sel, a]);
export const ver = p => p.evaluate(() => +document.getElementById("app").dataset.ver);
export const store = p => p.evaluate(() => JSON.stringify(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)])));
export const text = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); return e ? e.innerText : null; }, sel);

/* ---------- real Log UI ---------- */
export async function addClass(p, name, band, subject) {
  await tab(p, "setup");
  await p.fill("#newName", name); await p.selectOption("#newBand", band); await p.selectOption("#newSubj", subject);
  await p.click("[data-a=addclass]"); await p.waitForTimeout(30);
}
/* the date control of the app is the device clock ("Today"); we move the (fake) clock and fire the focus event the app listens to */
export async function setDay(p, iso) {
  await p.clock.setSystemTime(new Date(iso + "T10:00:00"));
  await p.evaluate(() => window.dispatchEvent(new Event("focus")));
  await p.waitForTimeout(20);
}
/* s = {cls, use:none|teacher|students|both, int:little|half|most|null, comp:helped|same|hindered|unsure|null, flag:good|concern|null, note} */
export async function logSession(p, s) {
  await tab(p, "log");
  await p.locator("[data-a=class]", { hasText: s.cls }).first().click();
  await p.click(`[data-a=use][data-v=${s.use}]`);
  if (s.use === "none") { await p.waitForTimeout(15); return; }       // one tap saves
  if (s.int && (s.use === "students" || s.use === "both")) await p.click(`[data-a=int][data-v=${s.int}]`);
  if (s.comp) await p.click(`[data-a=comp][data-v=${s.comp}]`);
  if (s.flag) { await p.click(`[data-a=flag][data-v=${s.flag}]`); if (s.note) await p.fill("#flagNote", s.note); }
  await p.click("[data-a=save]"); await p.waitForTimeout(15);
  if (await p.$("[data-a=resolved]")) { await p.click("[data-a=resolved][data-v=skip]"); await p.waitForTimeout(15); }   // "Resolved the earlier concern?" prompt after a Good moment following a Concern
}
export async function addSessionsOnDay(p, iso, sessions) { await setDay(p, iso); for (const s of sessions) await logSession(p, s); }

/* ---------- dates, weeks (independent of the page) ---------- */
export const dn = s => { const [y, m, d] = s.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 86400000); };
export const mon = d => d - ((new Date(d * 86400000).getUTCDay() + 6) % 7);
export const iso = n => new Date(n * 86400000).toISOString().slice(0, 10);
export const addDays = (s, n) => iso(dn(s) + n);
const BANDS = ["6-8", "9-12"], SUBJ = ["ELA", "Math", "Science", "Social studies", "World languages", "Arts", "CTE", "Special ed", "Other"];
export function lessonList(entries) {
  const tmp = []; let ref = Infinity;
  for (const e of entries) {
    if (!BANDS.includes(e.band) || !SUBJ.includes(e.subject) || !/^\d{4}-\d{2}-\d{2}$/.test(e.date) || !["none", "teacher", "students", "both"].includes(e.use)) continue;
    const m = mon(dn(e.date)); if (m < ref) ref = m; tmp.push([e, m]);
  }
  const list = tmp.map(([e, m]) => {
    const stu = e.use === "students" || e.use === "both";
    const lv = e.use === "none" ? "u0" : e.use === "teacher" ? "ut" : e.int === "little" ? "u1" : e.int === "half" ? "u2" : e.int === "most" ? "u3" : "ux";
    const cat = stu ? (e.comp === "helped" ? 0 : e.comp === "same" ? 1 : e.comp === "hindered" ? 2 : -1) : -1;
    return { wk: Math.round((m - ref) / 7), subject: e.subject, band: e.band, cname: e.cname, lv, stu, cat, date: e.date };
  });
  let tMax = -1; list.forEach(l => { if (l.wk > tMax) tMax = l.wk; });
  return { list, ref, tMax };
}

/* ---------- Resilience oracle (docs/31 and v6 rules: window = last 8 weeks up to the last LOGGED week) ---------- */
export function oracleResil(entries) {
  const M = lessonList(entries), tNow = M.tMax, win = M.list.filter(l => l.wk > tNow - 8), N = win.length;
  const cnt = { u0: 0, ut: 0, u1: 0, u2: 0, u3: 0, ux: 0 }, sj = {}, eff = [[0, 0, 0], [0, 0, 0], [0, 0, 0], [0, 0, 0]], sg = {}; let ai = 0;
  for (const l of win) {
    cnt[l.lv]++; if (l.stu) ai++;
    const s = sj[l.subject] || (sj[l.subject] = { name: l.subject, n: 0, k: 0 }); s.n++; if (l.stu) s.k++;
    if (l.cat > -1) {
      eff[0][l.cat]++; const r = { u1: 1, u2: 2, u3: 3 }[l.lv]; if (r) eff[r][l.cat]++;
      const g = sg[l.subject] || (sg[l.subject] = {}), b = g[l.band] || (g[l.band] = [0, 0, 0]); b[l.cat]++;
    }
  }
  const subjects = Object.values(sj).map(s => ({ ...s, share: s.k / s.n, need: Math.max(0, 5 - s.n) }));
  const effRows = ["All", "A little", "Half", "Most"].map((label, i) => { const t = eff[i][0] + eff[i][1] + eff[i][2]; return { label, c: eff[i], n: t, need: Math.max(0, 8 - t) }; });
  const groups = []; Object.keys(sg).forEach(s => Object.keys(sg[s]).forEach(b => { const c = sg[s][b], t = c[0] + c[1] + c[2]; groups.push({ subject: s, band: b, c, n: t, need: Math.max(0, 8 - t) }); }));
  const ten = Math.round(10 * ai / N) || 1;
  return { total: M.list.length, N, cnt, ai, headline: N < 5 ? null : ai === 0 ? "No AI in lessons" : "AI in " + ten + " of 10 lessons", subjects, eff: effRows, groups, tNow, ref: M.ref };
}

/* ---------- Forecast oracle ---------- */
function lgamma(x) { const c = [76.18009172947146, -86.50532032941677, 24.01409824083091, -1.231739572450155, 0.1208650973866179e-2, -0.5395239384953e-5]; let y = x, t = x + 5.5; t -= (x + 0.5) * Math.log(t); let s = 1.000000000190015; for (const k of c) s += k / ++y; return -t + Math.log(2.5066282746310005 * s / x); }
export function bbQuant(n, a, b, qs) {
  n = Math.round(n); const lp = []; for (let k = 0; k <= n; k++) lp.push(lgamma(n + 1) - lgamma(k + 1) - lgamma(n - k + 1) + lgamma(a + k) + lgamma(b + n - k) - lgamma(a + b + n) - (lgamma(a) + lgamma(b) - lgamma(a + b)));
  const mx = Math.max(...lp), p = lp.map(v => Math.exp(v - mx)), s = p.reduce((x, y) => x + y, 0); let c = 0; const cdf = p.map(v => (c += v / s));
  return qs.map(q => { let k = 0; while (k < cdf.length && cdf[k] < q - 1e-12) k++; return k / n; });
}
const sig = x => 1 / (1 + Math.exp(-x));
const median = a => { const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
/* nowIso = device date for real data (null for demo: the model then ends at the last logged week) */
export function oracleFore(entries, nowIso, o = {}) {
  const M = lessonList(entries), maxW = M.tMax; if (maxW < 0) return { empty: true };
  const nowW = nowIso && isFinite(M.ref) ? Math.floor((mon(dn(nowIso)) - M.ref) / 7) : -1, tNow = nowW - maxW >= 2 ? nowW : maxW;   // fix log 34 (D3): Now = the last logged week; the device week only counts when the last lesson is 2 or more weeks old (stale)
  const n = [], y = [], rated = [], cat = []; for (let t = 0; t <= tNow; t++) { n.push(0); y.push(0); rated.push(0); cat.push([0, 0, 0]); }
  for (const l of M.list) { n[l.wk]++; if (l.stu) y[l.wk]++; if (l.cat > -1) { rated[l.wk]++; cat[l.wk][l.cat]++; } }
  let W = 0; n.forEach(v => { if (v > 0) W++; });
  let S8 = 0; for (let t = Math.max(0, tNow - 7); t <= tNow; t++) S8 += n[t];
  let R12 = 0; for (let t = Math.max(0, tNow - 11); t <= tNow; t++) R12 += rated[t];
  const fresh = !!(n[tNow] > 0 || (tNow >= 1 && n[tNow - 1] > 0));
  const need = { W: 10, S8: 15, R12: 15 };
  const usageOk = W >= need.W && S8 >= need.S8 && fresh, mixOk = usageOk && R12 >= need.R12;
  const out = { M, tNow, tLogged: maxW, n, y, rated, W, S8, R12, fresh, usageOk, mixOk, state: !usageOk ? "F-MIN" : !mixOk ? "F-PARTIAL" : "F-RICH" };
  // logged points: last 12 weeks up to the last LOGGED week, only weeks with a lesson
  out.logged = []; const ln = new Array(maxW + 2).fill(0), ly = new Array(maxW + 2).fill(0);
  for (const l of M.list) { ln[l.wk]++; if (l.stu) ly[l.wk]++; }
  for (let w = Math.max(0, maxW - 11); w <= maxW; w++) if (ln[w]) out.logged.push({ off: w - maxW, share: ly[w] / ln[w], n: ln[w], y: ly[w] });
  // recent average: last 6 weeks up to tNow, Dirichlet(1 + counts), concentration cap, expected block size = median weekly lessons x 4
  let Y = 0, N6 = 0, units = []; for (let t = Math.max(0, tNow - 5); t <= tNow; t++) { Y += y[t]; N6 += n[t]; units.push(n[t]); }
  const nExp = Math.max(1, Math.round(median(units.slice(-6)) * 4)); out.recent = { Y, N6, nExp, mu: (1 + Y) / (2 + N6) };
  const cap = (a, phi) => { const s = a[0] + a[1]; return s > phi ? [a[0] * phi / s, a[1] * phi / s] : a; };
  const a0 = [1 + Y, 1 + N6 - Y];
  out.h4 = bbQuant(nExp, ...cap(a0, 32), [0.1, 0.5, 0.9]); out.h8 = bbQuant(nExp, ...cap(a0, 16), [0.1, 0.5, 0.9]);
  // ratings "Logged" row (chart B): rated lessons in the 8 weeks ending at the last logged week
  const c8 = [0, 0, 0]; for (const l of M.list) if (l.wk > maxW - 8 && l.cat > -1) c8[l.cat]++; out.c8 = c8;
  // Trend view: logistic ridge fit (ridge 0.1) to the last 12 weeks ending at tNow, x = t - tNow
  const lo = Math.max(0, tNow - 11), xs = [], ys = [], ns = []; for (let t = lo; t <= tNow; t++) { xs.push(t - tNow); ys.push(y[t]); ns.push(n[t]); }
  let b0 = 0, b1 = 0; const rg = 0.1; const ysum = ys.reduce((x, y2) => x + y2, 0), nsum = ns.reduce((x, y2) => x + y2, 0);
  const hess = (c0, c1) => { let h00 = rg, h01 = 0, h11 = rg; xs.forEach((x, i) => { const p = sig(c0 + c1 * x), w = ns[i] * p * (1 - p); h00 += w; h01 += w * x; h11 += w * x * x; }); return [h00, h01, h11]; };
  let c00, c01, c11;
  if (ysum === 0 || ysum === nsum) {      // fix log 34: no variation, slope fixed at 0, only the level is fitted
    for (let it = 0; it < 100; it++) { let g = -rg * b0, h = rg; xs.forEach((x, i) => { const p = sig(b0); g += ys[i] - ns[i] * p; h += ns[i] * p * (1 - p); }); const st = g / h; b0 += Math.max(-1, Math.min(1, st)); if (Math.abs(st) < 1e-11) break; }
    let h = rg; xs.forEach((x, i) => { const p = sig(b0); h += ns[i] * p * (1 - p); }); c00 = 1 / h; c01 = 0; c11 = 0;
  } else {
    for (let it = 0; it < 50; it++) {
      let g0 = -rg * b0, g1 = -rg * b1; xs.forEach((x, i) => { const r = ys[i] - ns[i] * sig(b0 + b1 * x); g0 += r; g1 += r * x; });
      const H = hess(b0, b1), det = H[0] * H[2] - H[1] * H[1], s0 = (H[2] * g0 - H[1] * g1) / det, s1 = (-H[1] * g0 + H[0] * g1) / det; b0 += s0; b1 += s1; if (Math.max(Math.abs(s0), Math.abs(s1)) < 1e-11) break;
    }
    const Hf = hess(b0, b1), dt = Hf[0] * Hf[2] - Hf[1] * Hf[1]; c00 = Hf[2] / dt; c01 = -Hf[1] / dt; c11 = Hf[0] / dt;
  }
  // fix log 34 band rule (docs/34): weekly values clamped to [0.02, 0.98]; union of the beta-binomial band and the line's own 80 % interval (logit SE); never narrower than the registered band; q50 inside [0.02, 0.98]
  const block = (h, phi, reg) => {
    const ks = [h - 3, h - 2, h - 1, h], raw = ks.map(k => sig(b0 + b1 * k)), pl = raw.map(v => Math.min(0.98, Math.max(0.02, v))); const mu = pl.reduce((a, b) => a + b, 0) / 4;
    let g0 = 0, g1 = 0; raw.forEach((p, i) => { const d = p * (1 - p); g0 += d; g1 += d * ks[i]; }); g0 /= 4; g1 /= 4;
    const vr = g0 * (c00 * g0 + c01 * g1) + g1 * (c01 * g0 + c11 * g1); let conc = vr > 0 ? mu * (1 - mu) / vr - 1 : Infinity; conc = Math.min(Math.max(conc, 1), phi); conc = Math.min(conc, 1e9);
    const bb = bbQuant(nExp, mu * conc, (1 - mu) * conc, [0.1, 0.5, 0.9]), x = h - 1.5, seL = Math.sqrt(Math.max(0, c00 + 2 * x * c01 + x * x * c11)), Lg = Math.log(mu / (1 - mu));
    let lo = Math.max(0, Math.min(bb[0], sig(Lg - 1.2816 * seL))), hi = Math.min(1, Math.max(bb[2], sig(Lg + 1.2816 * seL)));
    let def = (reg[2] - reg[0]) - (hi - lo);
    if (def > 0) { const dl = Math.min(lo, def / 2), dh = Math.min(1 - hi, def / 2); lo -= dl; hi += dh; def -= dl + dh; if (def > 1e-12) { const more = Math.min(lo, def); if (more > 0) { lo -= more; def -= more; } if (def > 1e-12) hi = Math.min(1, hi + def); } }
    const q50 = Math.min(0.98, Math.max(0.02, bb[1]));
    return { weekly: pl, mu, band: [Math.min(lo, q50), q50, Math.max(hi, q50)] };
  };
  out.trend = { b0, b1, h4: block(4, 32, out.h4), h8: block(8, 16, out.h8), weeksLogged12: (() => { let c = 0; for (let t = lo; t <= tNow; t++) if (n[t] > 0) c++; return c; })() };
  return out;
}

/* ---------- reading the Forecast / Resilience DOM ---------- */
export async function readFore(p) {
  return p.evaluate(() => {
    const root = document.querySelector("[data-state]"); if (!root) return null;
    const d = root.dataset, q = s => [...document.querySelectorAll(s)];
    const gl = q("[data-chart=use] path.gridl").map(e => +e.getAttribute("d").match(/M[\d.]+ ([\d.]+)/)[1]), ax = q("[data-chart=use] path.axl").map(e => +e.getAttribute("d").match(/M[\d.]+ ([\d.]+)/)[1]);
    const yy = ax.length && gl.length ? { y0: ax[0], y100: Math.min(...gl) } : null;
    const trendBtn = document.querySelector("[data-a=trend]");
    const prog = q("[data-chart=progress] .pg, [data-chart=seem] .pg").map(e => ({ key: e.dataset.pg, now: +e.getAttribute("aria-valuenow"), max: +e.getAttribute("aria-valuemax"), text: e.getAttribute("aria-valuetext") }));
    const hit = q("[data-chart=use] .vz-hit").map(e => e.dataset.tip);
    const tbl = s => { const t = document.querySelector(s + " table"); return t ? [...t.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) : null; };
    const lineD = (document.querySelector("[data-chart=use] path.m-tline") || {}).getAttribute?.("d") || null;
    const fline = (document.querySelector("[data-chart=use] path.m-fline") || {}).getAttribute?.("d") || null;
    return {
      state: d.state, a: d.a, b: d.b, ha: d.ha, hb: d.hb, total: d.lessonsTotal == null ? null : +d.lessonsTotal, src: d.src, view: d.view,
      loggedWeeks: d.loggedWeeks == null ? null : +d.loggedWeeks, loggedLessons: d.loggedLessons == null ? null : +d.loggedLessons,
      fc4: d.fc4 ? d.fc4.split(",").map(Number) : null, fc8: d.fc8 ? d.fc8.split(",").map(Number) : null,
      dots: q("[data-chart=use] circle.m-ldot[data-mark=logged]").map(e => ({ cx: +e.getAttribute("cx"), cy: +e.getAttribute("cy") })), yy,
      hits: hit, useTable: tbl("[data-chart=use]"), seemTable: tbl("[data-chart=seem]"),
      legend: q("[data-chart=use] [data-legend]").map(e => e.dataset.legend), tags: q(".tag").map(e => e.textContent.trim()),
      h1: (document.querySelector("h1") || {}).textContent, trendBtn: trendBtn ? trendBtn.getAttribute("aria-pressed") : null, prog, lineD, fline,
      hasRange: !!document.querySelector("[data-chart=use] path.m-range"), progText: (document.querySelector("[data-chart=progress]") || {}).innerText || null,
      seemSegs: q("[data-chart=seem] svg.vz-svg .segt").map(e => e.textContent), ribbon: !!document.querySelector(".synbanner"), chip: (document.querySelector(".vchip, .vcount, .chipcount") || {}).textContent || null
    };
  });
}
export async function readRes(p) {
  return p.evaluate(() => {
    const root = document.querySelector("[data-state]"); if (!root) return null; const d = root.dataset, q = s => [...document.querySelectorAll(s)];
    const tbl = s => { const t = document.querySelector(s); return t ? [...t.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) : null; };
    const tables = q("table").map(t => ({ cap: (t.querySelector("caption") || {}).textContent || "", rows: [...t.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) }));
    return {
      state: d.state, src: d.src, total: +d.lessonsTotal, win: +d.lessonsWindow, h1: (document.querySelector("h1") || {}).textContent,
      tables, svgText: { levels: q("[data-chart=levels] svg.vz-svg text").map(e => e.textContent), subjects: q("[data-chart=subjects] svg.vz-svg text").map(e => e.textContent), seemed: q("[data-chart=seemed] svg.vz-svg text").map(e => e.textContent) },
      ribbon: !!document.querySelector(".synbanner"), progText: (document.querySelector("[data-chart=empty]") || {}).innerText || null
    };
  });
}
export async function readSvgRects(p, chart) {
  return p.evaluate(c => [...document.querySelectorAll(`[data-chart=${c}] svg.vz-svg rect`)].map(e => ({ cls: e.getAttribute("class"), w: +e.getAttribute("width"), x: +e.getAttribute("x"), y: +e.getAttribute("y") })), chart);
}

/* ---------- independent visible-word counter (not the app's / v6 suite's) ---------- */
export async function countWords(p) {
  return p.evaluate(() => {
    const root = document.querySelector("[data-state]"); if (!root) return null;
    const words = [];
    const visible = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.display === "none" || cs.visibility === "hidden" || e.hidden || e.getAttribute("aria-hidden") === "true") return false; if (e.tagName === "DETAILS" && !e.open && el.closest("summary") == null) { if (!(el.parentElement && el.closest("summary"))) return false; } } return true; };
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const n = w.currentNode, t = n.textContent.replace(/\s+/g, " ").trim(); if (!t) continue; const el = n.parentElement; if (!el) continue;
      if (el.closest("nav, .tabs, title, desc, script, style, .toast, #vzTip, option, .sr")) continue;
      if (el.closest(".ax") && /^Now$/.test(t)) continue;
      // closed <details>: only the summary shows
      const det = el.closest("details"); if (det && !det.open && !el.closest("summary")) continue;
      // CSS-hidden tables (closed table toggles)
      const r = el.getBoundingClientRect(); if (el.closest("svg") ? false : (r.width === 0 && r.height === 0)) continue;
      if (!visible(el)) continue;
      t.split(" ").forEach(x => { if (/\p{L}/u.test(x)) words.push(x); });
    }
    root.querySelectorAll("select").forEach(s => { if (s.selectedOptions[0]) s.selectedOptions[0].textContent.trim().split(" ").forEach(x => { if (/\p{L}/u.test(x)) words.push(x); }); });
    return { count: words.length, words };
  });
}

/* ---------- cross-tab check: the lessons behind Resilience, the Forecast points, History and Insights (docs/31 5.2) ---------- */
export async function crossCheck(p, id, entries, nowIso) {
  const fo = oracleFore(entries, nowIso), ro = oracleResil(entries), out = {};
  await tab(p, "history"); const ht = +(await attr(p, "[data-total]", "data-total"));
  await tab(p, "insights"); await p.click("[data-a=range][data-v=all]"); const ins = +(await attr(p, "[data-sessions]", "data-sessions"));
  await tab(p, "fore"); const fr = await readFore(p);
  await tab(p, "resil"); const rr = await readRes(p);
  const valid = ro.total;
  check(id + " X totals equal (History, Insights, Resilience, Forecast, hand count)", ht === ins && ins === rr.total && rr.total === fr.total && fr.total === valid, `history ${ht}, insights ${ins}, resilience ${rr.total}, forecast ${fr.total}, hand ${valid}`, { ht, ins, res: rr.total, fore: fr.total, valid });
  if (fr.hits && fr.dots.length && rr.state !== "R-EMPTY") {
    const pts = fr.hits.filter(t => /^(Now|Week -?\d+):/.test(t)).map(t => { const m = t.match(/^(Now|Week (-?\d+)): (\d+)% of (\d+) lessons/); return { off: m[1] === "Now" ? 0 : +m[2], pct: +m[3], n: +m[4] }; });
    const inWin = pts.filter(x => x.off > -8), nPage = inWin.reduce((a, x) => a + x.n, 0);
    check(id + " X lessons behind Resilience = lessons behind the Forecast points of the same 8 weeks", nPage === rr.win && rr.win === ro.N, `forecast points (last 8 weeks) ${nPage}, resilience window ${rr.win}, hand ${ro.N}`, { nPage, win: rr.win, hand: ro.N });
    const k = inWin.reduce((a, x) => a + Math.round(x.pct * x.n / 100), 0), kRes = rr.tables[1] ? rr.tables[1].rows.reduce((a, r) => a + (+r[2] || 0), 0) : null;
    check(id + " X student-AI lessons: Forecast points (rounded) vs Resilience subject table", kRes !== null && Math.abs(k - kRes) <= inWin.reduce((a, x) => a + 0.005 * x.n, 1), `forecast-derived ${k} vs resilience ${kRes} (exact hand ${ro.ai})`, { k, kRes, hand: ro.ai });
    check(id + " X Resilience student-AI count = hand", kRes === ro.ai, `${kRes} vs ${ro.ai}`);
    const lg = fr.seemTable && fr.seemTable[0], all = rr.tables[2] && rr.tables[2].rows[0];
    if (lg && all && lg[0] === "Logged") { const rated = +lg[4]; check(id + " X Forecast ratings 'Logged' row = Resilience 'All' row", rated === +all[1] && [0, 1, 2].every(j => Math.abs(parseInt(lg[1 + j]) - parseInt(all[2 + j].split("(")[1])) <= 1), `forecast ${JSON.stringify(lg)} vs resilience ${JSON.stringify(all)}`, { lg, all }); }
  }
  out.fr = fr; out.rr = rr; out.ht = ht; out.ins = ins; out.fo = fo; out.ro = ro; return out;
}
