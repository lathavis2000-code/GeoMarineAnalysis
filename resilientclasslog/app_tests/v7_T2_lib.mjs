// v7 TESTER 2 shared library. Playwright + local chromium, headless, no network.
// Oracle rule: every expected number is computed HERE from a test-side list of entries (the "model"), never read from the page.
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
export const { chromium } = require("playwright");
export const here = path.dirname(url.fileURLToPath(import.meta.url));
export const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
export const SHOTS = path.join(here, "shots_v7_T2"); fs.mkdirSync(SHOTS, { recursive: true });
export const KEY = "aiclasslog.v5proposed";
export const TODAY0 = "2026-06-17";      // a Wednesday

/* ---------- reporting ---------- */
export const R = { pass: 0, fail: 0, fails: [], notes: [] };
export function ok(c, m) { if (c) R.pass++; else { R.fail++; R.fails.push(m); console.log("FAIL:", m); } }
export function note(m) { R.notes.push(m); console.log("NOTE:", m); }
export function summary(name) { console.log(`${name}: ${R.pass} passed, ${R.fail} failed`); fs.writeFileSync(path.join(here, `v7_T2_${name}.result.json`), JSON.stringify(R, null, 1)); }

/* ---------- browser ---------- */
export async function launch() { return chromium.launch(); }
export async function open(b, { w = 1280, dark = false, today = TODAY0, store = null, hash = "#rcltest" } = {}) {
  const ctx = await b.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, colorScheme: dark ? "dark" : "light", locale: "en-US", timezoneId: "UTC" });
  await ctx.clock.install({ time: new Date(today + "T12:00:00Z") });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  await page.goto(APP.split("#")[0] + hash);
  if (store) { await page.evaluate(([k, s]) => localStorage.setItem(k, s), [KEY, JSON.stringify(store)]); await page.reload(); }
  await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
export async function reload(page) { await page.reload(); await page.waitForFunction(() => document.getElementById("app") && document.getElementById("app").children.length); }
export const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });   // fix log 34: big demos are made in slices, the first big Forecast is drawn after a Working frame
export const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(40); };
export const ver = p => p.evaluate(() => +document.getElementById("app").dataset.ver);
export const src = p => p.evaluate(() => document.getElementById("app").dataset.src);
export const stored = p => p.evaluate(k => { try { const s = localStorage.getItem(k); return s ? JSON.parse(s) : null; } catch (e) { return null; } }, KEY);
export const allStore = p => p.evaluate(() => JSON.stringify(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)])));

/* ---------- seeded PRNG for test data ---------- */
export function rng(seed) { let a = seed >>> 0; return () => { a = (a + 0x6D2B79F5) >>> 0; let t = a; t = Math.imul(t ^ (t >>> 15), t | 1); t ^= t + Math.imul(t ^ (t >>> 7), t | 61); return ((t ^ (t >>> 14)) >>> 0) / 4294967296; }; }

/* ---------- label tables (copied from the spec / UI text, independent of the page's functions) ---------- */
export const L = {
  use: { none: "No AI", teacher: "Teacher used AI", students: "Students used AI", both: "Teacher and students" },
  task: { lesson_prep: "Lesson prep", differentiation: "Differentiation", practice: "Practice", brainstorming: "Brainstorming", feedback: "Feedback", assessment: "Assessment", foundational_work: "Foundational work", quiz: "Quiz / test", project: "Project" },
  int: { little: "A little", half: "About half", most: "Most of it" },
  comp: { helped: "Helped", same: "No difference", hindered: "Got in the way", unsure: "Can't tell" },
  arr: { ai_free_by_design: "AI-free on purpose", redesigned_assessment: "Redesigned assessment", tried_new_workflow: "Tried a new workflow" },
  t: { plan: "Lesson planning", materials: "Making worksheets, quizzes, slides", differentiate: "Adapting work for different learners", feedback: "Feedback on student work", grading: "Grading or scoring", comms: "Emails or parent messages", admin: "Paperwork or reports", learning: "Learning a topic myself", other: "Other" },
  s: { explain: "Explaining a concept", steps: "Step-by-step help", study: "Studying or practice questions", proofread: "Spelling or grammar check", brainstorm: "Brainstorming ideas", feedback: "Feedback on their own work", draft: "Drafting, then editing", copied: "Answers copied into work", translate: "Translating or language support", other: "Other" },
};

/* ---------- dates (UTC arithmetic, independent of the app) ---------- */
export const dnum = s => { const [y, m, d] = s.split("-").map(Number); return Math.round(Date.UTC(y, m - 1, d) / 864e5); };
export const dstr = n => new Date(n * 864e5).toISOString().slice(0, 10);
export const addD = (s, n) => dstr(dnum(s) + n);
export const monOf = s => { const n = dnum(s); return n - ((new Date(n * 864e5).getUTCDay() + 6) % 7); };
export const nice = s => new Date(dnum(s) * 864e5).toLocaleDateString("en-US", { weekday: "long", month: "short", day: "numeric", timeZone: "UTC" });
export const short = s => new Date(dnum(s) * 864e5).toLocaleDateString("en-US", { month: "short", day: "numeric", timeZone: "UTC" });

/* ---------- entry factory ---------- */
let uidn = 0;
export function mkEntry(o) {
  const use = o.use || "none", stu = use === "students" || use === "both", tea = use === "teacher" || use === "both", none = use === "none";
  return {
    id: o.id || ("t" + (++uidn) + "x" + Math.floor(Math.random() * 1e6)), date: o.date, sid: o.sid || 1, classId: o.classId, cname: o.cname, band: o.band, subject: o.subject, use,
    t: tea ? (o.t || []) : [], s: stu ? (o.s || []) : [], mins: none ? null : (o.mins == null ? null : o.mins), comp: none ? null : (o.comp || null),
    flag: none ? "none" : (o.flag || "none"), note: !none && o.flag && o.flag !== "none" ? (o.note || "") : "", ts: o.ts == null ? 1000 + uidn : o.ts,
    task: o.task || null, arr: o.arr || [], amode: o.task === "assessment" ? (o.amode || null) : null, int: stu ? (o.int || null) : null,
    res: null, rb: null, resolved: "", tp: o.tp || ""
  };
}
export const CLASSES = [
  { id: "c1", name: "P1 Science", band: "9-12", subject: "Science" }, { id: "c2", name: "P2 ELA", band: "6-8", subject: "ELA" },
  { id: "c3", name: "P3 Math", band: "9-12", subject: "Math" }, { id: "c4", name: "P4 Arts", band: "6-8", subject: "Arts" },
];
export const docOf = (entries, classes = CLASSES) => ({ v: 5, classes: classes.map(c => ({ ...c, ctx: {} })), entries, events: [], hintSeen: true });
/* a varied random log: weekdays going back `days` days from today (a few weekends too), 4 classes, some second sessions */
export function randomEntries(seed, today, days, opts = {}) {
  const r = rng(seed), out = []; const pick = a => a[Math.floor(r() * a.length)]; let k = 0;
  for (let d = 0; d < days; d++) {
    const date = addD(today, -d), dow = new Date(dnum(date) * 864e5).getUTCDay();
    if ((dow === 0 || dow === 6) && r() > (opts.weekends || 0.1)) continue;
    for (const c of CLASSES) {
      if (r() > 0.75) continue;
      const n = r() < 0.12 ? 2 : 1;
      for (let sid = 1; sid <= n; sid++) {
        const use = pick(["none", "none", "teacher", "students", "students", "both"]);
        const stu = use === "students" || use === "both", tea = use === "teacher" || use === "both";
        const flag = use === "none" ? "none" : pick(["none", "none", "none", "good", "concern"]);
        out.push(mkEntry({
          date, sid, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use,
          t: tea ? [pick(Object.keys(L.t)), pick(Object.keys(L.t))].filter((x, i, a) => a.indexOf(x) === i) : [],
          s: stu ? [pick(Object.keys(L.s)), pick(Object.keys(L.s))].filter((x, i, a) => a.indexOf(x) === i) : [],
          mins: use === "none" ? null : pick([null, 5, 10, 15, 30, 45, 60]), comp: use === "none" ? null : pick(["helped", "same", "hindered", "unsure", null]),
          flag, note: flag !== "none" ? "n" + (++k) + " " + pick(["checked units", "group work", "lab"]) : "", task: use === "none" ? null : pick([null, "practice", "feedback", "lesson_prep", "quiz"]),
          arr: r() < 0.1 ? ["ai_free_by_design"] : [], int: stu ? pick(["little", "half", "most", null]) : null, tp: use !== "none" && r() < 0.05 ? "yes" : "", ts: 1e6 + (opts.tsBase || 0) + Math.floor(r() * 1e6)
        }));
      }
    }
  }
  return out;
}

/* ---------- READERS (DOM) ---------- */
export async function readHistory(p) {
  await tab(p, "history");
  return p.evaluate(() => {
    const root = document.querySelector("[data-total]"); if (!root) return null;
    const cards = []; let day = "";
    root.querySelectorAll(".day, .card.entry").forEach(el => {
      if (el.classList.contains("day")) day = el.textContent.trim();
      else cards.push({ id: el.dataset.entry, day, name: el.querySelector("b").textContent.trim(), tags: [...el.querySelectorAll(".tags .tag")].map(t => t.textContent.trim()), note: (el.querySelector(".small.muted") || {}).textContent || "", edit: !!el.querySelector("[data-a=edit]"), del: !!el.querySelector("[data-a=del]") });
    });
    return { total: +root.dataset.total, rows: +root.dataset.rows, src: root.dataset.src, line: (root.querySelector("[data-hist-total]") || {}).textContent, text: root.textContent, cards, more: !!root.querySelector("[data-a=histmore]"), empty: !!root.querySelector(".empty") };
  });
}
export async function readInsights(p, range) {
  await tab(p, "insights"); if (range) { await p.click(`[data-a=range][data-v="${range}"]`); await p.waitForTimeout(30); }
  return p.evaluate(() => {
    const root = document.querySelector("[data-range]"); if (!root) return null;
    const o = { range: root.dataset.range, sessions: +root.dataset.sessions, src: root.dataset.src, empty: !!root.querySelector(".card.empty"), cards: {} };
    const cards = [...root.querySelectorAll(".card")];
    cards.forEach(c => { const h = c.querySelector("h3"); if (h) o.cards[h.textContent.trim().replace(/\s*\(.*$/, "")] = c; });
    const stats = root.querySelectorAll(".stat"); if (stats.length) { o.statN = stats[0].querySelector("b").textContent; o.statLabel0 = stats[0].querySelector("span").textContent; o.statAny = stats[1].querySelector("b").textContent; o.statMins = stats[2].querySelector("b").textContent; o.statSmall = stats[0].closest(".card").querySelector(".small.muted").textContent; }
    const bars = c => c ? [...c.querySelectorAll(".bar")].map(b => [b.querySelector(".t").textContent.trim(), b.querySelector(".n").textContent.trim()]) : null;
    const wk = root.querySelector(".weeks"); o.weeks = wk ? [...wk.querySelectorAll(".wk")].map(w => [w.querySelector(".w").textContent.trim(), +w.querySelector(".v").textContent]) : null;
    o.teachers = bars(o.cards["What teachers use AI for"]); o.tasks = bars(o.cards["Task types"]); o.students = bars(o.cards["What students use AI for"]); o.comp = bars(o.cards["Did it seem to help understanding?"]); o.subject = bars(o.cards["AI use by subject"]);
    const fl = o.cards["Flagged moments"]; if (fl) { o.good = fl.querySelector(".tag.good").textContent; o.concern = fl.querySelector(".tags .tag.bad").textContent; o.flagList = [...fl.querySelectorAll("div.small")].map(x => x.textContent.trim().replace(/\s+/g, " ")); o.flagNone = !!fl.querySelector("p.small.muted"); }
    const fp = [...root.querySelectorAll("p.small.muted")].pop(); o.footer = fp ? fp.textContent : ""; o.banner = !!root.querySelector(".synbanner"); o.text = root.textContent;
    delete o.cards; return o;
  });
}
export async function readResil(p) {
  await tab(p, "resil");
  return p.evaluate(() => {
    const root = document.querySelector("[data-state]"); if (!root) return null;
    const tbl = cap => { const t = [...root.querySelectorAll("table")].find(x => x.querySelector("caption").textContent.startsWith(cap)); return t ? [...t.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) : null; };
    return { state: root.dataset.state, src: root.dataset.src, total: +root.dataset.lessonsTotal, win: +root.dataset.lessonsWindow, head: root.querySelector(".vh1").textContent, chip: (root.querySelector("[data-cnt]") || {}).textContent || null, ribbon: !!root.querySelector(".synbanner"),
      levels: tbl("AI in lessons"), subj: tbl("Student AI use by subject"), seemed: tbl("How lessons seemed (rated"), grade: tbl("How lessons seemed by subject"), text: root.textContent };
  });
}
export async function readFore(p) {
  await tab(p, "fore");
  return p.evaluate(() => {
    const root = document.querySelector("[data-state]"); if (!root) return null; const d = root.dataset;
    const t = [...root.querySelectorAll("table")][0];
    const rows = t ? [...t.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) : [];
    const t2 = [...root.querySelectorAll("table")][1]; const rowsB = t2 ? [...t2.querySelectorAll("tbody tr")].map(r => [...r.children].map(c => c.textContent.trim())) : [];
    const sel = root.querySelector("#v6cls"); const menu = sel ? [...sel.options].map(o => o.value) : [];
    return { rowsB, menu, state: d.state, src: d.src, total: +d.lessonsTotal, lw: d.loggedWeeks == null ? null : +d.loggedWeeks, ll: d.loggedLessons == null ? null : +d.loggedLessons, view: d.view, fc4: d.fc4 || null, fc8: d.fc8 || null, head: root.querySelector(".vh1").textContent, chip: (root.querySelector("[data-cnt]") || {}).textContent || null, ribbon: !!root.querySelector(".synbanner"), rows, a: d.a, b: d.b, trendBtn: !!root.querySelector("[data-a=trend]"), text: root.textContent };
  });
}
export async function readLog(p) {
  await tab(p, "log");
  return p.evaluate(() => ({ text: document.getElementById("app").textContent, chips: [...document.querySelectorAll("[data-a=class]")].map(c => c.textContent.trim()), done: [...document.querySelectorAll("[data-a=class].done")].map(c => c.textContent.trim()), progress: (document.querySelector(".small.muted.right, .row.between .small.muted") || {}).textContent, save: !!document.querySelector("[data-a=save]"), use: !!document.querySelector("[data-a=use]"), demoCard: /Demo data is on/.test(document.getElementById("app").textContent), ribbon: !!document.querySelector(".synbanner"), src: document.getElementById("app").dataset.src, heading: (document.querySelector("h2") || {}).textContent, saveLabel: (document.querySelector("[data-a=save]") || {}).textContent || null, pressed: [...document.querySelectorAll("[aria-pressed=true]")].map(e => e.textContent.trim()) }));
}

/* ---------- ORACLES (independent re-implementations) ---------- */
const pct = (n, d) => Math.round(100 * n / d);
export function expHistory(entries) {   // order: date desc, then ts desc (spec: newest first)
  return entries.slice().sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : b.ts - a.ts);
}
export function expTags(e) {
  const t = [L.use[e.use]];
  if (e.sid > 1) t.push("Session " + e.sid);
  if (e.task) t.push(L.task[e.task] + (e.amode ? ", " + e.amode : ""));
  e.arr.forEach(a => t.push(L.arr[a]));
  if (e.resolved) t.push("Earlier concern " + (e.resolved === "yes" ? "resolved" : "not resolved"));
  if (e.tp === "yes") t.push("Tool problem hurt learning");
  if (e.int) t.push("Students: " + L.int[e.int].toLowerCase());
  if (e.mins) t.push("Saved ~" + (e.mins >= 60 ? "1 hr+" : e.mins + " min"));
  if (e.comp) t.push(L.comp[e.comp]);
  if (e.flag === "good") t.push("Good moment"); if (e.flag === "concern") t.push("Concern");
  return t;
}
export function expInsights(entries, range, today) {
  const all = entries.filter(e => range === "all" || (e.date >= addD(today, -(+range - 1)) && e.date <= today));   // fix log 34: Last 7/30 days never include a later date
  const o = { n: all.length };
  if (!all.length) return o;
  const ai = all.filter(e => e.use !== "none"), tu = all.filter(e => e.use === "teacher" || e.use === "both"), su = all.filter(e => e.use === "students" || e.use === "both");
  let mins = 0, minsN = 0; ai.forEach(e => { mins += e.mins || 0; if (e.mins) minsN++; });
  o.any = pct(ai.length, all.length) + "%"; o.tpct = pct(tu.length, all.length); o.spct = pct(su.length, all.length); o.mins = mins;
  o.minsLabel = mins >= 60 ? (Math.round(mins / 6) / 10) + " h" : mins + " m"; o.avg = minsN ? Math.round(mins / minsN) : null;
  const cnt = (list, f) => { const m = {}; list.forEach(e => f(e).forEach(k => m[k] = (m[k] || 0) + 1)); return m; };
  o.teachers = cnt(tu, e => e.t); o.students = cnt(su, e => e.s); o.tasks = cnt(ai, e => e.task ? [e.task] : []); o.comp = cnt(ai, e => e.comp ? [e.comp] : []);
  const subj = {}; all.forEach(e => { const k = e.subject || "Other"; subj[k] = subj[k] || { n: 0, ai: 0 }; subj[k].n++; if (e.use !== "none") subj[k].ai++; }); o.subj = subj;
  const fl = all.filter(e => e.flag !== "none"); o.good = fl.filter(e => e.flag === "good").length; o.concern = fl.length - o.good; o.flags = fl;
  // weekly minutes: last 6 Mondays up to this week, only weeks >= the first week with data in range
  const cur = monOf(today), first = monOf(all.reduce((m, e) => e.date < m ? e.date : m, all[0].date)), wk = {};
  ai.forEach(e => { const w = monOf(e.date); wk[w] = (wk[w] || 0) + (e.mins || 0); });
  o.weeks = []; for (let i = 5; i >= 0; i--) { const w = cur - 7 * i; if (w >= first) o.weeks.push([short(dstr(w)), wk[w] || 0]); }
  return o;
}
export const barsToMap = (bars, labels) => { const m = {}; (bars || []).forEach(([t, n]) => { const k = Object.keys(labels).find(k => labels[k] === t) || t; m[k] = +n; }); return m; };
/* lesson model: same validity rules as the spec (band, subject, use, date) */
export function expLessons(entries) {
  const v = entries.filter(e => ["6-8", "9-12"].includes(e.band) && ["ELA", "Math", "Science", "Social studies", "World languages", "Arts", "CTE", "Special ed", "Other"].includes(e.subject));
  if (!v.length) return { total: 0, win: [], tNow: -1 };
  const ref = Math.min(...v.map(e => monOf(e.date))), L2 = v.map(e => ({ e, wk: Math.round((monOf(e.date) - ref) / 7) })), tNow = Math.max(...L2.map(x => x.wk));
  return { total: v.length, all: L2, tNow, win: L2.filter(x => x.wk > tNow - 8), ref };
}
export function expResil(entries) {
  const m = expLessons(entries), N = m.win.length, o = { total: m.total, win: N };
  if (!N) return o;
  const lv = { u0: 0, ut: 0, u1: 0, u2: 0, u3: 0, ux: 0 }; let eff = [0, 0, 0];
  m.win.forEach(({ e }) => {
    const stu = e.use === "students" || e.use === "both";
    const k = e.use === "none" ? "u0" : e.use === "teacher" ? "ut" : e.int === "little" ? "u1" : e.int === "half" ? "u2" : e.int === "most" ? "u3" : "ux"; lv[k]++;
    if (stu) { const c = e.comp === "helped" ? 0 : e.comp === "same" ? 1 : e.comp === "hindered" ? 2 : -1; if (c > -1) eff[c]++; }
  });
  const gr = {}; m.win.forEach(({ e }) => { if (!(e.use === "students" || e.use === "both")) return; const c = e.comp === "helped" ? 0 : e.comp === "same" ? 1 : e.comp === "hindered" ? 2 : -1; if (c < 0) return; const k = e.subject + "|" + e.band; gr[k] = gr[k] || [0, 0, 0]; gr[k][c]++; }); o.gr = gr;
  o.lv = lv; o.eff = eff; o.ai = m.win.filter(({ e }) => e.use === "students" || e.use === "both").length;
  const sj = {}; m.win.forEach(({ e }) => { sj[e.subject] = sj[e.subject] || { n: 0, k: 0 }; sj[e.subject].n++; if (e.use === "students" || e.use === "both") sj[e.subject].k++; }); o.subj = sj;
  return o;
}
export function expForeWeeks(entries) {          // per week (offset from tNow) share of student-AI lessons, last 12 weeks
  const m = expLessons(entries); if (!m.total) return { total: 0, rows: [] };
  const by = {}; m.all.forEach(({ e, wk }) => { by[wk] = by[wk] || { n: 0, y: 0 }; by[wk].n++; if (e.use === "students" || e.use === "both") by[wk].y++; });
  const rows = []; for (let w = Math.max(0, m.tNow - 11); w <= m.tNow; w++) if (by[w]) rows.push({ off: w - m.tNow, n: by[w].n, pct: Math.round(100 * by[w].y / by[w].n) });
  return { total: m.total, rows, lw: rows.length, ll: rows.reduce((a, r) => a + r.n, 0) };
}

/* ---------- UI actions (real clicks) ---------- */
export async function addClass(p, name, band, subject) {
  await tab(p, "setup"); await p.fill("#newName", name); await p.selectOption("#newBand", band); await p.selectOption("#newSubj", subject); await p.click("[data-a=addclass]"); await p.waitForTimeout(30);
}
/* log one session through the real Log form. spec: {cls, sid2?, use, int, task, t[], s[], mins, comp, flag, note, tp} */
export async function uiLog(p, spec) {
  await tab(p, "log");
  await p.click(`[data-a=class]:has-text("${spec.cls}")`);
  if (spec.another) await p.click("[data-a=sess][data-v=new]");
  if (spec.use === "none") { await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(40); return; }
  await p.click(`[data-a=use][data-v=${spec.use}]`);
  if (spec.int) await p.click(`[data-a=int][data-v=${spec.int}]`);
  if (spec.task) await p.click(`[data-a=task][data-v=${spec.task}]`);
  for (const k of spec.t || []) await p.click(`[data-a=tog-t][data-v=${k}]`);
  for (const k of spec.s || []) await p.click(`[data-a=tog-s][data-v=${k}]`);
  if (spec.mins && (spec.use === "teacher" || spec.use === "both")) await p.click(`[data-a=mins][data-v="${spec.mins}"]`);
  if (spec.comp) await p.click(`[data-a=comp][data-v=${spec.comp}]`);
  if (spec.flag) { await p.click(`[data-a=flag][data-v=${spec.flag}]`); if (spec.note) await p.fill("#flagNote", spec.note); }
  if (spec.tp) await p.click(`[data-a=tp][data-v=${spec.tp}]`);
  await p.click("[data-a=save]"); await p.waitForTimeout(40);
  if (await p.$("[data-a=resolved]")) { await p.click(`[data-a=resolved][data-v=${spec.resolved || "skip"}]`); await p.waitForTimeout(40); }
}
export async function pageTextHasError(p) { return p.evaluate(() => /undefined|NaN|\[object/.test(document.getElementById("app").textContent)); }

/* ---------- CROSS CHECK: every tab against the model (list of entries the test believes the source holds) ---------- */
const srt = v => Array.isArray(v) ? v.map(srt) : v && typeof v === "object" ? Object.fromEntries(Object.keys(v).sort().map(k => [k, srt(v[k])])) : v;
const eqA = (a, b) => JSON.stringify(srt(a)) === JSON.stringify(srt(b));
export async function checkHistory(p, model, label, { demo = false, today = TODAY0 } = {}) {
  const h = await readHistory(p), exp = expHistory(model);
  if (!model.length) { ok(h && h.total === 0 && h.empty && /No entries yet|no entries/i.test(h.text), `${label}: History empty state (${h && h.total})`); return h; }
  ok(h.total === model.length, `${label}: History total ${h.total} vs model ${model.length}`);
  ok(h.rows === Math.min(200, model.length), `${label}: History rows ${h.rows}`);
  ok(h.line && h.line.replace(/,/g, "").startsWith(String(model.length)), `${label}: History total line "${h.line}"`);
  const n = Math.min(h.cards.length, exp.length); let bad = 0, first = "";
  for (let i = 0; i < n; i++) {
    const c = h.cards[i], e = exp[i]; const expT = expTags(e).slice().sort(); const tagsT = c.tags.filter(t => t !== "Demo").slice().sort();
    if (c.name !== e.cname || c.day !== nice(e.date) || !eqA(expT, tagsT) || (e.note && !c.note.includes(e.note))) { if (!bad) first = `#${i} page ${c.day}/${c.name}/${c.tags.join("+")} vs model ${nice(e.date)}/${e.cname}/${expTags(e).join("+")}`; bad++; }
  }
  ok(bad === 0, `${label}: History cards differ in ${bad} of ${n} (first ${first})`);
  if (demo) { ok(h.cards.every(c => c.tags.includes("Demo")) && h.cards.every(c => !c.edit && !c.del), `${label}: demo cards tagged, no edit/delete`); }
  else ok(h.cards.every(c => c.del), `${label}: real cards have Delete`);
  return h;
}
export async function checkInsights(p, model, today, label, ranges = ["7", "30", "all"], { demo = false } = {}) {
  if (demo) today = model.reduce((m, e) => e.date > m ? e.date : m, "");       // fix log 34 (T3-07): a demo counts back from its own last day
  for (const r of ranges) {
    const i = await readInsights(p, r), x = expInsights(model, r, today), tag = `${label} Insights[${r}]`;
    ok(i.sessions === x.n, `${tag}: sessions ${i.sessions} vs ${x.n}`);
    ok(i.banner === demo && i.src === (demo ? "demo" : "mine"), `${tag}: source/banner (${i.src}, ${i.banner})`);
    if (!x.n) { ok(i.empty, `${tag}: empty state shown`); continue; }
    ok(+String(i.statN).replace(/,/g, "") === x.n, `${tag}: big count ${i.statN}`);      // fix log 34: thousands separators
    ok(i.statAny === x.any, `${tag}: any AI ${i.statAny} vs ${x.any}`);
    ok(i.statMins === x.minsLabel, `${tag}: teacher time ${i.statMins} vs ${x.minsLabel} (${x.mins} min)`);
    const m1 = /Teacher AI use in (\d+)% of sessions\. Student AI use in (\d+)%\./.exec(i.statSmall); ok(m1 && +m1[1] === x.tpct && +m1[2] === x.spct, `${tag}: teacher/student pct "${i.statSmall}" vs ${x.tpct}/${x.spct}`);
    const m2 = /averaging (\d+) min/.exec(i.statSmall); ok((x.avg == null && !m2) || (m2 && +m2[1] === x.avg), `${tag}: average minutes "${i.statSmall}" vs ${x.avg}`);
    ok(eqA(i.weeks, x.weeks), `${tag}: weekly bars ${JSON.stringify(i.weeks)} vs ${JSON.stringify(x.weeks)}`);
    ok(eqA(barsToMap(i.teachers, L.t), x.teachers), `${tag}: teacher uses ${JSON.stringify(i.teachers)} vs ${JSON.stringify(x.teachers)}`);
    ok(eqA(barsToMap(i.students, L.s), x.students), `${tag}: student uses ${JSON.stringify(i.students)} vs ${JSON.stringify(x.students)}`);
    ok(eqA(barsToMap(i.tasks, L.task), x.tasks), `${tag}: task types`);
    ok(eqA(barsToMap(i.comp, L.comp), x.comp), `${tag}: understanding`);
    const sm = {}; (i.subject || []).forEach(([t, n]) => { const mm = /^(.*) \(([\d,]+) sessions?\)$/.exec(t); sm[mm ? mm[1] : t] = [mm ? +mm[2].replace(/,/g, "") : -1, parseInt(n)]; /* fix log 34: thousands separators */ });
    const xs = {}; Object.entries(x.subj).forEach(([k, v]) => xs[k] = [v.n, Math.round(100 * v.ai / v.n)]);
    ok(eqA(Object.keys(sm).sort().map(k => [k, sm[k]]), Object.keys(xs).sort().map(k => [k, xs[k]])), `${tag}: by subject ${JSON.stringify(sm)} vs ${JSON.stringify(xs)}`);
    ok(i.good === x.good + " good" && i.concern === x.concern + " concern", `${tag}: flag counts ${i.good}/${i.concern} vs ${x.good}/${x.concern}`);
    const fl = x.flags.slice().sort((a, b) => a.date < b.date ? 1 : a.date > b.date ? -1 : 0).slice(0, 6);
    ok(i.flagList ? i.flagList.length === fl.length && i.flagList.every((s, k) => s.startsWith(short(fl[k].date))) : (fl.length === 0 && i.flagNone), `${tag}: flagged list dates ${JSON.stringify(i.flagList)} vs ${JSON.stringify(fl.map(f => short(f.date)))}`);
    if (demo) ok(/made-up/.test(i.footer) && new RegExp("Based on " + x.n.toLocaleString("en-US") + " made-up").test(i.footer), `${tag}: demo footer "${i.footer}"`);
    else ok(new RegExp("Based on " + x.n.toLocaleString("en-US") + " " + (x.n === 1 ? "entry" : "entries") + " stored on this device").test(i.footer), `${tag}: footer "${i.footer}"`);
  }
}
export async function checkResil(p, model, label, { demo = false } = {}) {
  const r = await readResil(p), x = expResil(model), tag = `${label} Resilience`;
  ok(r.total === x.total, `${tag}: lessons total ${r.total} vs ${x.total}`); ok(r.win === x.win, `${tag}: window ${r.win} vs ${x.win}`);
  ok(r.ribbon === demo && r.src === (demo ? "demo" : "mine"), `${tag}: ribbon/src (${r.src},${r.ribbon})`);
  if (demo) ok(r.chip === r.total.toLocaleString("en-US") + (r.total === 1 ? " lesson" : " lessons"), `${tag}: count chip "${r.chip}"`);
  if (x.win >= 5) {
    ok(r.state === (demo ? "R-DEMO" : "R-RICH"), `${tag}: state ${r.state}`);
    const lab = { u0: "No AI", ut: "Teacher", u1: "A little", u2: "Half", u3: "Most", ux: "Unknown" }, got = {}; r.levels.forEach(row => { got[row[0]] = +row[1]; });
    Object.keys(lab).forEach(k => { if (k === "ux" && !x.lv.ux) return; ok((got[lab[k]] || 0) === x.lv[k], `${tag}: level ${lab[k]} ${got[lab[k]]} vs ${x.lv[k]}`); });
    const mm = /AI in (\d+) of 10 lessons/.exec(r.head); const exp10 = x.ai === 0 ? null : (Math.round(10 * x.ai / x.win) || 1);
    ok(x.ai === 0 ? /No AI in lessons/.test(r.head) : mm && +mm[1] === exp10, `${tag}: headline "${r.head}" vs ${x.ai}/${x.win} -> ${exp10}`);
    if (r.levels.some(q => q[0] === "Unknown") && !globalThis.__unkSeen) { globalThis.__unkSeen = 1; ok(r.levels.filter(q => /^Unknown/.test(q[0])).length === 1, `${tag}: levels table lists the Unknown group once (${JSON.stringify(r.levels.map(q => q[0]))})`); }
    r.levels.forEach(row => { const k = Object.keys(lab).find(kk => lab[kk] === row[0]); if (k) ok(row[2] === Math.round(100 * x.lv[k] / x.win) + "%", `${tag}: level share ${row[0]} ${row[2]} vs ${Math.round(100 * x.lv[k] / x.win)}%`); });
    r.subj.forEach(row => { const v = x.subj[row[0]]; if (v) ok(row[3] === (v.n < 5 ? "Need " + (5 - v.n) + (5 - v.n === 1 ? " more lesson" : " more lessons") : Math.round(100 * v.k / v.n) + "%"), `${tag}: subject share ${row[0]} "${row[3]}" vs ${v.k}/${v.n}`); });
    const sj = {}; r.subj.forEach(row => { sj[row[0]] = [+row[1], +row[2]]; }); const xs = {}; Object.entries(x.subj).forEach(([k, v]) => xs[k] = [v.n, v.k]);
    ok(eqA(Object.keys(sj).sort().map(k => [k, sj[k]]), Object.keys(xs).sort().map(k => [k, xs[k]])), `${tag}: subjects ${JSON.stringify(sj)} vs ${JSON.stringify(xs)}`);
    (r.grade || []).forEach(row => { const g = x.gr[row[0] + "|" + row[1]]; if (!g) { ok(false, `${tag}: grade row ${row[0]}/${row[1]} has no rated lessons in oracle`); return; } const t = g[0] + g[1] + g[2]; ok(+row[2] === t, `${tag}: grade rated ${row[0]} ${row[1]} ${row[2]} vs ${t}`); if (t >= 8) ok([0, 1, 2].every(j => row[3 + j] === g[j] + " (" + Math.round(100 * g[j] / t) + "%)"), `${tag}: grade cells ${row[0]} ${row[1]} ${JSON.stringify(row.slice(3))} vs ${g}`); else ok(/^Need \d+ more lessons?$/.test(row[3]) && row[3] === "Need " + (8 - t) + (8 - t === 1 ? " more lesson" : " more lessons"), `${tag}: grade need ${row[0]} ${row[1]} ${row[3]}`); });
    ok((r.grade || []).length >= 1 || Object.keys(x.gr).length === 0, `${tag}: grade table present`);
    const all = r.seemed[0]; const rated = x.eff[0] + x.eff[1] + x.eff[2];
    if (rated >= 8) ok(+all[1] === rated && all[2].startsWith(String(x.eff[0])) && all[3].startsWith(String(x.eff[1])) && all[4].startsWith(String(x.eff[2])), `${tag}: How it seemed All ${JSON.stringify(all)} vs ${x.eff}`);
    else ok(+all[1] === rated && all[2] === "Need " + (8 - rated) + (8 - rated === 1 ? " more lesson" : " more lessons"), `${tag}: rated<8 row ${JSON.stringify(all)} vs rated ${rated}`);
  } else ok(r.state === "R-EMPTY", `${tag}: expected R-EMPTY got ${r.state} (window ${x.win})`);
  return r;
}
export async function checkFore(p, model, label, { demo = false } = {}) {
  const f = await readFore(p), x = expForeWeeks(model), tag = `${label} Forecast`;
  ok(f.total === x.total, `${tag}: lessons total ${f.total} vs ${x.total}`);
  ok(f.ribbon === demo && f.src === (demo ? "demo" : "mine"), `${tag}: ribbon/src (${f.src},${f.ribbon})`);
  if (demo) ok(f.chip === f.total.toLocaleString("en-US") + (f.total === 1 ? " lesson" : " lessons"), `${tag}: count chip "${f.chip}"`);
  if (f.lw != null) {
    ok(f.lw === x.lw && f.ll === x.ll, `${tag}: logged weeks/lessons ${f.lw}/${f.ll} vs ${x.lw}/${x.ll}`);
    const got = f.rows.filter(r => r[1]).map(r => [r[0] === "Now" ? 0 : +r[0], parseInt(r[1])]), exp = x.rows.map(r => [r.off, r.pct]);
    ok(eqA(got, exp), `${tag}: weekly shares ${JSON.stringify(got)} vs ${JSON.stringify(exp)}`);
  } else if (f.state !== "F-MIN") ok(false, `${tag}: state ${f.state} has no logged-week attributes`);
  return f;
}
export async function checkAll(p, model, today, label, { demo = false, ranges } = {}) {
  await checkHistory(p, model, label, { demo, today });
  await checkInsights(p, model, today, label, ranges || ["7", "30", "all"], { demo });
  await checkResil(p, model, label, { demo });
  await checkFore(p, model, label, { demo });
  ok(!(await pageTextHasError(p)), `${label}: no undefined/NaN in last tab`);
}

/* ---------- demo helpers (real UI path: Setup form + Make demo data) ---------- */
export async function setForm(p, f) {
  await tab(p, "setup");
  for (const k of ["classrooms", "weeks", "seed"]) if (f[k] != null) await p.fill(`#demoForm input[name=${k}]`, String(f[k]));
  if (f.world) await p.check(`#demoForm input[name=world][value=${f.world}]`);
}
export async function gen(p, f) { await setForm(p, f); await p.click("[data-a=demogen]"); await p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 }); await p.waitForTimeout(60); }
export const dstats = p => p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { ...e.dataset, text: e.textContent } : null; });
export const demoEntries = p => p.evaluate(() => RCLApp.demo.get() ? RCLApp.demo.get().entries : null);
export const sourceSwitch = async (p, v) => { await p.click(`[data-a=src][data-v=${v}]`); await p.waitForTimeout(60); };
