// v7 TESTER 3 helpers. Own code, own oracle (does not reuse v7_smoke or the coder's counters).
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APPFILE = process.env.T3_APP || path.resolve(here, "../starter/ai_class_log_v7_proposed.html");
export const APP = "file://" + APPFILE + "#rcltest";
export const APP_PLAIN = "file://" + APPFILE;
export const SHOTS = path.join(here, "shots_v7_T3"); fs.mkdirSync(SHOTS, { recursive: true });
export const TABS = ["log", "history", "insights", "resil", "fore", "setup"];
export const T3 = { fails: [], passes: 0, notes: [] };
export function chk(id, cond, msg) { if (cond) T3.passes++; else { T3.fails.push(id + ": " + msg); console.log("FAIL " + id + ": " + msg); } }
export function note(m) { T3.notes.push(m); console.log("  note: " + m); }
export function done(name) { console.log(`${name}: ${T3.passes} passed, ${T3.fails.length} failed`); T3.fails.forEach(f => console.log("  " + f)); return T3.fails.length; }
export async function open(b, o = {}) {
  const ctx = o.ctx || await b.newContext({ viewport: { width: o.w || 1280, height: o.h || ((o.w || 1280) < 700 ? 844 : 900) }, colorScheme: o.dark ? "dark" : "light", ...(o.ctxOpts || {}) });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  if (o.init) await page.addInitScript(o.init);
  await page.goto(o.plain ? APP_PLAIN : APP); await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length, null, { timeout: 15000 });
  return { ctx, page, errs, net };
}
export const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });   // fix log 34: big demos are made in slices, the first big Forecast is drawn after a Working frame
export const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(40); };
export const store = p => p.evaluate(() => { try { return JSON.stringify(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)])); } catch (e) { return "ERR"; } });
export const keys = p => p.evaluate(() => Object.keys(localStorage).sort());
export const ver = p => p.evaluate(() => +document.getElementById("app").dataset.ver);
export async function setForm(p, f) {
  await tab(p, "setup");
  for (const k of ["classrooms", "weeks", "seed"]) if (f[k] != null) await p.fill(`#demoForm input[name=${k}]`, String(f[k]));
  if (f.world) await p.check(`#demoForm input[name=world][value=${f.world}]`);
}
export async function gen(p, f) { await setForm(p, f); await p.click("[data-a=demogen]"); await p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 }); await p.waitForTimeout(60); }

/* ---------- independent oracle (own week model) ---------- */
const BANDS = ["6-8", "9-12"], SUBJ = ["ELA", "Math", "Science", "Social studies", "World languages", "Arts", "CTE", "Special ed", "Other"];
const dnum = s => { const [y, m, d] = s.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 86400000); };
const monOf = n => n - ((n + 3) % 7);     // 1970-01-01 was a Thursday: (n+3)%7 = 0 for Monday
export function oracle(entries) {
  const valid = entries.filter(e => BANDS.includes(e.band) && SUBJ.includes(e.subject) && ["none", "teacher", "students", "both"].includes(e.use));
  if (!valid.length) return { n: entries.length, lessons: 0, tNow: -1, N: 0, ai: 0, wk: {}, classes: new Set(entries.map(e => e.cname)).size, mondays: 0 };
  const ref = Math.min(...valid.map(e => monOf(dnum(e.date))));
  const L = valid.map(e => ({ e, wk: Math.round((monOf(dnum(e.date)) - ref) / 7), stu: e.use === "students" || e.use === "both" }));
  const tNow = Math.max(...L.map(l => l.wk)), win = L.filter(l => l.wk > tNow - 8);
  const wk = {}; L.forEach(l => { const w = wk[l.wk] || (wk[l.wk] = { n: 0, s: 0 }); w.n++; if (l.stu) w.s++; });
  const last12 = []; for (let w = tNow - 11; w <= tNow; w++) if (wk[w]) last12.push([w - tNow, wk[w].s / wk[w].n, wk[w].n]);
  return { n: entries.length, lessons: L.length, tNow, N: win.length, ai: win.filter(l => l.stu).length, wk, last12, loggedLessons: last12.reduce((a, r) => a + r[2], 0),
    classes: new Set(entries.map(e => e.cname)).size, mondays: new Set(entries.map(e => monOf(dnum(e.date)))).size, anyAI: entries.filter(e => e.use !== "none").length };
}
export const activeEntries = p => p.evaluate(() => RCLApp.active().entries);
export const mineEntries = p => p.evaluate(() => RCLApp.state().entries);

/* ---------- snapshot of all six tabs through real tab clicks ---------- */
export async function snap(p, o = {}) {
  const S = { tabs: {} };
  for (const t of TABS) {
    await tab(p, t);
    S.tabs[t] = await p.evaluate((t) => {
      const app = document.getElementById("app"), q = s => document.querySelector(s), txt = e => e ? e.innerText.replace(/\s+/g, " ").trim() : null;
      const o = { src: app.dataset.src, ver: +app.dataset.ver, ribbon: !!document.querySelector("#app .synbanner"), swMine: q("[data-a=src][data-v=mine]")?.getAttribute("aria-pressed"), swDemo: q("[data-a=src][data-v=demo]")?.getAttribute("aria-pressed"), text: txt(app) };
      if (t === "log") { o.form = !!q("[data-a=save],[data-a=use]"); o.demoCard = !!q("[data-demo-log]"); o.demoStatsLine = txt(q("[data-demo-stats]")); o.empty = /Add your classes first/.test(o.text); o.chips = [...document.querySelectorAll("[data-a=class]")].map(b => b.innerText.trim()); }
      if (t === "history") { const r = q("[data-total]"); o.total = +r.dataset.total; o.rows = +r.dataset.rows; o.cards = document.querySelectorAll("[data-entry]").length; o.demoTags = [...document.querySelectorAll("[data-entry] .tag.warn")].filter(x => x.innerText === "Demo").length; o.editBtns = document.querySelectorAll("[data-a=edit],[data-a=del]").length; o.totalLine = txt(q("[data-hist-total]")); o.moreBtn = !!q("[data-a=histmore]"); o.madeUp = /Made up\. Not saved\./.test(o.text); }
      if (t === "insights") { const r = q("[data-range]"); o.range = r.dataset.range; o.sessions = +r.dataset.sessions; o.footer = (o.text.match(/Based on [^.]*\.[^.]*\./) || [""])[0]; o.empty = /Nothing to show for this period/.test(o.text); }
      if (t === "resil") { const r = q("[data-state]"); o.state = r.dataset.state; o.total = +r.dataset.lessonsTotal; o.window = +r.dataset.lessonsWindow; o.rsrc = r.dataset.src; o.chip = txt(q("[data-cnt=lessons]")); o.h1 = txt(q("h1")); }
      if (t === "fore") { const r = q("[data-state]"); o.state = r.dataset.state; o.total = +r.dataset.lessonsTotal; o.lw = r.dataset.loggedWeeks == null ? null : +r.dataset.loggedWeeks; o.ll = r.dataset.loggedLessons == null ? null : +r.dataset.loggedLessons; o.view = r.dataset.view; o.fc4 = r.dataset.fc4 || null; o.fc8 = r.dataset.fc8 || null; o.fsrc = r.dataset.src; o.chip = txt(q("[data-cnt=lessons]")); o.h1 = txt(q("h1")); o.trendBtn = !!q("[data-a=trend]");
        o.logged = [...document.querySelectorAll("[data-chart=use] table tbody tr")].map(tr => [...tr.children].map(c => c.textContent)).filter(r => r[1]); o.cls = q("select") ? [...document.querySelectorAll("select option")].map(x => x.textContent) : null; }
      if (t === "setup") { const d = q("#demoStats"); o.demoStats = d ? { ...d.dataset, text: txt(d) } : null; o.hint = q("#demoHint") && !q("#demoHint").hidden; o.clearBtn = !!q("[data-a=democlear]"); o.offNote = /Switch to My data to change classes or export/.test(o.text);
        o.exportDisabled = [...document.querySelectorAll("[data-a^=export],[data-a=restore],[data-a=addclass]")].map(b => b.disabled); o.classNames = [...document.querySelectorAll("input[data-c=name]")].map(i => i.value); o.wipeDisabled = q("[data-v=wipe]")?.disabled; o.form = ["classrooms", "weeks", "seed"].map(k => q(`#demoForm input[name=${k}]`)?.value).concat([q("#demoForm input[name=world]:checked")?.value]); }
      return o;
    }, t);
  }
  S.ver = S.tabs.log.ver; S.src = S.tabs.log.src;
  return S;
}
/* generic consistency (I1/I11) of a snapshot against its own source entries */
export async function checkSnap(p, id, S, expectSrc) {
  const ents = await activeEntries(p), O = oracle(ents), T = S.tabs, demo = expectSrc === "demo";
  for (const t of TABS) { chk(id + " I11 src " + t, T[t].src === expectSrc, `${t} data-src=${T[t].src} expected ${expectSrc}`); chk(id + " I11 ribbon " + t, T[t].ribbon === demo, `${t} ribbon=${T[t].ribbon} expected ${demo}`); chk(id + " switch " + t, T[t].swDemo === String(demo) && T[t].swMine === String(!demo), `${t} switch pressed mine=${T[t].swMine} demo=${T[t].swDemo}`); }
  chk(id + " ver same on all tabs", new Set(TABS.map(t => T[t].ver)).size === 1, "data-ver differs: " + TABS.map(t => T[t].ver));
  chk(id + " hist total", T.history.total === O.n, `history total ${T.history.total} vs source ${O.n}`);
  chk(id + " ins all/30d", T.insights.sessions <= O.n && (T.insights.range !== "all" || T.insights.sessions === O.n), `insights ${T.insights.range} ${T.insights.sessions} vs ${O.n}`);
  chk(id + " resil total", T.resil.total === O.lessons, `resil total ${T.resil.total} vs oracle lessons ${O.lessons}`);
  chk(id + " fore total", T.fore.total === O.lessons, `fore total ${T.fore.total} vs ${O.lessons}`);
  if (T.resil.state !== "R-EMPTY") chk(id + " resil window", T.resil.window === O.N, `resil window ${T.resil.window} vs oracle ${O.N}`);
  if (T.fore.ll != null) chk(id + " fore logged lessons", T.fore.ll === O.loggedLessons, `fore logged lessons ${T.fore.ll} vs oracle ${O.loggedLessons}`);
  if (T.fore.logged && T.fore.logged.length && O.last12) {
    const bad = []; T.fore.logged.forEach((r, i) => { const o = O.last12.find(x => String(x[0]) === r[0].replace("Now", "0").replace("−", "-")); if (o && Math.abs(Math.round(100 * o[1]) - parseFloat(r[1])) > 1) bad.push(`${r[0]}: page ${r[1]} oracle ${(100 * o[1]).toFixed(1)}`); });
    chk(id + " fore weekly logged shares", bad.length === 0, bad.join("; "));
  }
  if (T.resil.state !== "R-EMPTY") { const k = Math.round(10 * O.ai / O.N); chk(id + " resil headline", (O.ai === 0 ? /^No AI in lessons$/ : new RegExp(`AI in ${k || 1} of 10 lessons`)).test(T.resil.h1), `resil headline "${T.resil.h1}" oracle ${k} of 10`); }  // test expectation corrected (T3 section 5): 0 AI lessons read "No AI in lessons", a tiny share reads "1 of 10" }
  if (demo) { const d = T.setup.demoStats; chk(id + " demoStats sessions", d && +d.sessions === O.n, `demoStats ${JSON.stringify(d)} vs n ${O.n}`); chk(id + " demoStats classrooms", d && +d.classrooms === O.classes, `demoStats classrooms ${d && d.classrooms} vs distinct names ${O.classes}`); chk(id + " log stats line = setup", T.log.demoStatsLine === (d && d.text), `${T.log.demoStatsLine} | ${d && d.text}`); chk(id + " log no form", !T.log.form && T.log.demoCard, "log shows form or no demo card"); chk(id + " hist demo tags", T.history.demoTags === T.history.cards && T.history.editBtns === 0, `demo tags ${T.history.demoTags}/${T.history.cards}, edit/del ${T.history.editBtns}`); chk(id + " chips", /lessons/.test(T.resil.chip || "") && parseInt(String(T.resil.chip).replace(/,/g, "")) === O.lessons && parseInt(String(T.fore.chip).replace(/,/g, "")) === O.lessons, `chips ${T.resil.chip} / ${T.fore.chip}`); }
  else { chk(id + " no demo chips", !T.resil.chip && !T.fore.chip, "chip in mine"); }
  return { O };
}
export const toHash = s => { let h = 0x811c9dc5; for (let i = 0; i < s.length; i++) { h ^= s.charCodeAt(i); h = Math.imul(h, 0x01000193) >>> 0; } return h >>> 0; };
