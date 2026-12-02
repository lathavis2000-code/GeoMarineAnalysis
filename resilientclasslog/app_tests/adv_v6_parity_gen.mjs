// adv_v6_parity_gen: NEW random lesson logs (not the golden ones); JS app results to JSON. Seeds 7501+ are my own probe seeds (not evidence).
import { chromium, APP } from "./adv_v6_lib.mjs"; import fs from "fs";
const OUT = process.argv[2]; const N = +process.argv[3] || 60; const SEED = +process.argv[4] || 7501;
function rng(s) { return () => { s |= 0; s = s + 0x6D2B79F5 | 0; let t = Math.imul(s ^ s >>> 15, 1 | s); t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t; return ((t ^ t >>> 14) >>> 0) / 4294967296; }; }
const r = rng(SEED); const ri = (a, b) => a + Math.floor(r() * (b - a + 1));
const SUBJ = ["Math", "Science", "ELA", "Arts"], BANDS = ["6-8", "9-12"];
function monday(d) { const x = new Date(Date.UTC(2025, 0, 6)); x.setUTCDate(x.getUTCDate() + 7 * d); return x; }
function mkLog() {
  const nc = ri(1, 4), weeks = ri(2, 36), kind = ri(0, 4), classes = [];
  for (let c = 0; c < nc; c++) classes.push({ id: "c" + c, name: "Cls" + c + "xé", subject: SUBJ[c % 4], band: BANDS[ri(0, 1)], p: 0.1 + 0.8 * r(), q: r() * 0.9, rate: ri(1, 6) });
  const breaks = new Set(); if (kind === 1) for (let k = 0; k < 3; k++) breaks.add(ri(1, weeks - 1)); if (kind === 2) for (let w = ri(3, weeks); w < weeks; w++) breaks.add(w);
  const entries = []; let id = 0;
  for (let w = 0; w < weeks; w++) { if (breaks.has(w)) continue; for (const c of classes) { const nl = kind === 3 ? ri(0, 1) : ri(0, c.rate); for (let i = 0; i < nl; i++) {
    const d = monday(w); d.setUTCDate(d.getUTCDate() + ri(0, 4)); const date = d.toISOString().slice(0, 10);
    const stu = r() < c.p * (kind === 4 ? Math.min(1, w / weeks + 0.2) : 1); const use = stu ? (r() < 0.2 ? "both" : "students") : (r() < 0.3 ? "teacher" : "none");
    const e = { id: "e" + (id++), date, sid: 1 + i, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use, t: [], s: [], mins: null, comp: null, flag: "none", note: "", ts: 0, task: null, arr: [], amode: null, resolved: "", tp: "", int: null, res: null, rb: null };
    if (stu) { e.int = ["little", "half", "most"][ri(0, 2)]; if (r() < 0.7) e.comp = r() < c.q ? "helped" : ["same", "hindered", "unsure"][ri(0, 2)]; }
    entries.push(e); } } }
  return { entries, weeks, kind };
}
const b = await chromium.launch(); const ctx = await b.newContext(); const page = await ctx.newPage(); const errs = [];
page.on("pageerror", e => errs.push(String(e)));
await page.goto(APP); await page.waitForFunction(() => window.RCLApp);
const cases = [];
for (let i = 0; i < N; i++) {
  const L = mkLog(); if (!L.entries.length) continue;
  const res = await page.evaluate(({ entries }) => {
    const table = RCLFore.tableFromEntries(entries, {}); let mx = -1; table.forEach(x => { if (x.week > mx) mx = x.week; });
    const out = { maxWeek: mx, runs: [] };
    for (const off of [0, 1, 2, 3, 9]) for (const syn of [false, true]) {
      if (syn && off) continue;
      const f = RCLFore6.forecast(table, { verdict: { use: "KEEP-EXPERIMENTAL", imp: "KEEP-EXPERIMENTAL", heavy: "KEEP-EXPERIMENTAL" }, synthetic: syn, nowWeek: syn ? undefined : mx + off });
      out.runs.push({ off, syn, f: JSON.parse(JSON.stringify(f)) });
    }
    return out;
  }, { entries: L.entries });
  cases.push({ entries: L.entries, kind: L.kind, ...res });
}
await b.close(); fs.writeFileSync(OUT, JSON.stringify({ cases, errs })); console.log("cases", cases.length, "errs", errs.length);
