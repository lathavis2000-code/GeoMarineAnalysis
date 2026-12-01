// Parity test: the SAME CSVs go through (a) rcl.ingest + rcl.portfolio_real + rcl.prioritize (reference in cases/ref.json,
// made by parity_ref.py) and (b) the shipped JS (window.RCLRes in the real HTML page, run in headless chromium).
// Run: node app_tests/parity.mjs   (after: PYTHONPATH=src python3 app_tests/parity_ref.py)
import { createRequire } from "module";
import fs from "fs"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v2_proposed.html");
const ref = JSON.parse(fs.readFileSync(path.join(here, "cases/ref.json")));

function parseCSV(text) {
  const rows = []; let row = [], f = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else if (c !== "\r") f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  return rows.slice(1).filter(r => r.length > 1);
}
// CSV row -> app entry (what the app would hold for this row)
const toEntries = (rows, extra) => {
  const E = []; let n = 0;
  for (const r of rows) {
    const [date, cname, band, subject, use, tp, sp, mins, comp] = r;
    E.push({ id: "e" + n++, date, sid: 1, cname, band, subject, use, t: tp ? tp.split("|") : [], s: sp ? sp.split("|") : [], mins: mins ? +mins : null, comp: comp || null });
    if (extra && n % 5 === 0) E.push({ id: "x" + n, date, sid: 2, cname, band, subject, use: "students", t: [], s: ["copied", "explain"], mins: null, comp: "hindered" });   // extra same-day session: must be ignored with firstPerDay
  }
  return E;
};
const TOL = 1e-9; let fails = 0, checks = 0;
const bad = (m) => { fails++; if (fails < 40) console.log("FAIL", m); };
const close = (a, b) => (a == null && (b == null || Number.isNaN(b))) || (b == null && Number.isNaN(a)) || (a != null && b != null && Math.abs(a - b) <= TOL);

const browser = await chromium.launch(); const page = await browser.newPage();
await page.goto(APP);
for (const [seed, R] of Object.entries(ref)) {
  const rows = parseCSV(fs.readFileSync(path.join(here, "cases", R.csv), "utf8"));
  for (const extra of [false, true]) {
    const entries = toEntries(rows, extra);
    for (const universe of ["all", "tested"]) {
      const out = await page.evaluate(([e, u, fpd]) => {
        const r = window.RCLRes.compute(e, { universe: u, firstPerDay: fpd });
        return { cells: r.cells.map(c => ({ key: c.key, idx: c.idx, nAi: c.nAi, nTime: c.nTime, nUc: c.nUc, rHat: c.rHat, timeShrunk: c.timeShrunk, ucShrunk: c.ucShrunk, zTime: c.zTime, zUc: c.zUc, roi: c.roi, contrast: c.contrast, testable: c.testable, bleached: c.bleached, eligible: c.eligible })), sel: r.selected.map(c => c.key), ready: r.ready };
      }, [entries, universe, true]);
      const tag = `case ${seed} extra=${extra} universe=${universe}`;
      if (out.cells.length !== R.cells.length) { bad(tag + " cell count"); continue; }
      const m = { n_ai: "nAi", n_time: "nTime", n_uc: "nUc", r_hat: "rHat", time_shrunk: "timeShrunk", uc_shrunk: "ucShrunk", z_time: "zTime", z_uc: "zUc", roi: "roi", uc_contrast: "contrast" };
      R.cells.forEach((pc, i) => {
        const jc = out.cells[i], key = `${pc.purpose}|${pc.subject}|${pc.grade_band}`;
        if (jc.key !== key) return bad(`${tag} order ${jc.key} vs ${key}`);
        for (const [pk, jk] of Object.entries(m)) { checks++; if (!close(pc[pk], jc[jk])) bad(`${tag} ${key} ${pk}: py=${pc[pk]} js=${jc[jk]}`); }
        for (const k of ["testable", "bleached", "eligible"]) { checks++; if (!!pc[k] !== !!jc[k]) bad(`${tag} ${key} ${k}`); }
      });
      const want = universe === "all" ? R.sel_all : R.sel_tested;
      checks++;
      if (JSON.stringify([...want].sort()) !== JSON.stringify([...out.sel].sort())) bad(`${tag} selected set differs py=${want.length} js=${out.sel.length}`);
      // ranking order of the selected cells (roi desc, ties by cell order): same in both
      const roi = Object.fromEntries(R.cells.map(c => [`${c.purpose}|${c.subject}|${c.grade_band}`, c.roi]));
      const order = Object.fromEntries(R.cells.map((c, i) => [`${c.purpose}|${c.subject}|${c.grade_band}`, i]));
      const rank = (ks) => [...ks].sort((a, b) => roi[b] - roi[a] || order[a] - order[b]);
      checks++; if (JSON.stringify(rank(want)) !== JSON.stringify(rank(out.sel))) bad(`${tag} ranking order differs`);
    }
  }
}
await browser.close();
const nb = Object.values(ref).reduce((a, r) => a + r.n_bleached, 0);
console.log(`cases=${Object.keys(ref).length} (x2 with/without extra same-day sessions, x2 universes) checks=${checks} bleached cells flagged in total (python)=${nb} FAILURES=${fails}`);
process.exit(fails ? 1 : 0);
