// Screenshots of the v5 screens (docs/14 section 8): light and dark, 390 and 1280 px, states empty / thin / rich real-like /
// synthetic structured / synthetic null / gate-closed / wide fan / dropped target, plus the Log chips and Setup.
// Writes app_tests/shots_v5/*.png and a manifest. Checks no console errors, no network, no horizontal overflow on every shot.
// "Real-like" data is made from the in-page synthetic generator but stored as ordinary data (it exercises the real-data path); it is still SYNTHETIC.
// Run: node app_tests/visual_v5.mjs [filter]
import { createRequire } from "module"; import fs from "fs"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v5_proposed.html");
const OUT = path.join(here, "shots_v5"); fs.mkdirSync(OUT, { recursive: true });
const filter = process.argv[2] || "";
const browser = await chromium.launch();
let problems = 0; const manifest = [];

async function newPage(opts) {
  const ctx = await browser.newContext({ viewport: { width: opts.w, height: opts.w < 700 ? 844 : 900 }, colorScheme: opts.dark ? "dark" : "light" });
  // docs/15d D4: the app compares the last log with today; fixed-date fixtures get a page clock two days after their last entry (setFixedTime keeps timers
  // running). opts.today = "real" keeps the real clock (used for the stale state).
  if (opts.D && opts.D.entries && opts.D.entries.length && opts.today !== "real") { const ds = opts.D.entries.map(e => e.date).sort(); await ctx.clock.setFixedTime(new Date(Date.parse(ds[ds.length - 1] + "T12:00:00Z") + 2 * 864e5)); }
  const page = await ctx.newPage(); const errs = [], net = [];
  if (opts.init) await page.addInitScript(opts.init);
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!u.startsWith("file:") && !u.startsWith("data:") && !u.startsWith("blob:")) net.push(u); });
  if (opts.D) await page.addInitScript(d => { try { if (!localStorage.getItem("aiclasslog.v5proposed")) localStorage.setItem("aiclasslog.v5proposed", d); } catch (e) { /* ignore */ } }, JSON.stringify(opts.D));
  await page.goto(APP);
  return { ctx, page, errs, net };
}
const waitDone = async (page) => { await page.waitForTimeout(600); await page.waitForFunction(() => { const A = window.RCLApp && window.RCLApp.analysis; if (!A) return false; return Object.keys(A.cache).every(k => A.cache[k].status !== "running"); }, null, { timeout: 120000 }); await page.waitForTimeout(150); };

// 1. one synthetic world (structured seed 42 and null seed 42), read back from the page
let SYN = null, SYNN = null;
{
  const { ctx, page } = await newPage({ w: 390 });
  await page.click('#tabs button:has-text("Setup")');
  await page.click('button[data-a="sb5gen"]'); SYN = await page.evaluate(() => JSON.parse(JSON.stringify(window.RCLApp.sb5())));
  await page.click('button[data-a="sb5null"]'); SYNN = await page.evaluate(() => JSON.parse(JSON.stringify(window.RCLApp.sb5())));
  await ctx.close();
}
function toD(syn, weeks, classIdx) {
  const wk = (d) => Math.floor((Date.parse(d + "T00:00:00Z") - Date.UTC(2025, 8, 1)) / 86400000 / 7);
  const names = [...new Set(syn.entries.map(e => e.cname))].filter((n, i) => !classIdx || classIdx.includes(i));
  const classes = names.map((n, i) => { const e = syn.entries.find(x => x.cname === n); return { id: "c" + i, name: n.replace("SYNTH ", ""), band: e.band, subject: e.subject, ctx: {} }; });
  const entries = syn.entries.filter(e => wk(e.date) < weeks && names.includes(e.cname)).map((e, i) => ({ ...e, id: "r" + i, classId: "c" + names.indexOf(e.cname), cname: e.cname.replace("SYNTH ", ""), ts: 1 + i }));
  const events = syn.events.filter(e => wk(e.date) < weeks);
  return { v: 5, classes, entries, events, hintSeen: true };
}
const STATES = [
  { name: "empty", D: { v: 5, classes: [{ id: "c0", name: "Period 2 Algebra", band: "9-12", subject: "Math", ctx: {} }], entries: [], events: [], hintSeen: true }, tabs: ["resil", "fore"] },
  { name: "thin-real", D: toD(SYN, 7, [0, 1, 2]), tabs: ["resil", "fore"] },
  { name: "rich-real", D: toD(SYN, 36), tabs: ["resil", "fore"] },
  { name: "synth-structured-36", synth: { which: "structured", weeks: 36 }, tabs: ["resil", "fore"] },
  { name: "synth-structured-12-gate-closed", synth: { which: "structured", weeks: 12 }, tabs: ["resil", "fore"] },
  { name: "synth-structured-24", synth: { which: "structured", weeks: 24 }, tabs: ["fore"] },
  { name: "synth-null-36", synth: { which: "null", weeks: 36 }, tabs: ["resil", "fore"] },
  { name: "dropped-target", synth: { which: "structured", weeks: 36, verdict: { "U-A": "DROP-FORECAST", "E-IMP": "DROP-FORECAST" } }, tabs: ["fore"] },
  { name: "stale-real", D: toD(SYN, 36), today: "real", tabs: ["fore"] },
  { name: "error-state", D: toD(SYN, 36), init: "window.Worker = function(){ var s=this; this.postMessage=function(m){ setTimeout(function(){ s.onmessage && s.onmessage({data:{id:m.id,type:'error',message:'boom'}}); },30); }; this.terminate=function(){}; };", tabs: ["fore"] },
  { name: "refining-mid", D: toD(SYN, 36), throttle: 6, tabs: ["fore"], mid: true }
];
const TAB = { resil: "Resilience", fore: "Forecast" };
for (const st of STATES) for (const w of [390, 1280]) for (const dark of [false, true]) {
  const tag = `${st.name}_${w}_${dark ? "dark" : "light"}`;
  if (filter && !tag.includes(filter)) continue;
  const { ctx, page, errs, net } = await newPage({ w, dark, D: st.D, today: st.today, init: st.init });
  if (st.throttle) { const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: st.throttle }); }
  if (st.synth) {
    await page.click('#tabs button:has-text("Setup")');
    await page.click(`button[data-a="${st.synth.which === "null" ? "sb5null" : "sb5gen"}"]`);
    await page.evaluate(x => { if (x.verdict) Object.keys(x.verdict).forEach(k => window.RCLApp.setVerdict(k, x.verdict[k])); }, st.synth);
  }
  for (const tab of st.tabs) {
    await page.click(`#tabs button:has-text("${TAB[tab]}")`);
    if (st.synth) { await page.click('button[data-a="src"][data-v="synth"]'); await page.click(`button[data-a="sbw"][data-v="${st.synth.weeks}"]`).catch(() => {}); }
    if (tab === "fore" && st.mid) { await page.waitForFunction(() => { const A = window.RCLApp.analysis; return Object.keys(A.cache).some(k => A.cache[k].status === "running" && A.cache[k].partial); }, null, { timeout: 60000 }); }
    else if (tab === "fore") { await page.waitForTimeout(200); await waitDone(page); }
    await page.evaluate(() => { document.getElementById('toastHost').innerHTML = ''; });
    await page.waitForTimeout(250);
    const file = `${tab}_${tag}.png`;
    await page.screenshot({ path: path.join(OUT, file), fullPage: true });
    const info = await page.evaluate(() => {
      const de = document.documentElement, over = de.scrollWidth > de.clientWidth + 1 || document.body.scrollWidth > de.clientWidth + 1;
      const words = [...document.querySelectorAll(".wc")].map(e => e.textContent.trim()).join(" ").split(/\s+/).filter(Boolean).length;
      return { over, words, h: de.scrollHeight };
    });
    manifest.push({ file, ...info, errs: errs.length, net: net.length });
    if (info.over) { console.log("OVERFLOW", file); problems++; }
    if (errs.length) { console.log("CONSOLE", file, errs.slice(0, 3)); problems++; }
    if (net.length) { console.log("NETWORK", file, net.slice(0, 3)); problems++; }
  }
  await ctx.close();
}
// Log chips and Setup events (390 light/dark)
for (const dark of [false, true]) {
  const { ctx, page, errs } = await newPage({ w: 390, dark, D: { v: 5, classes: [{ id: "c0", name: "Period 2 Algebra", band: "9-12", subject: "Math", ctx: {} }, { id: "c1", name: "Period 4 English", band: "6-8", subject: "ELA", ctx: {} }], entries: [], events: [{ id: "e1", date: "2026-10-05", rule: "ban" }], hintSeen: true } });
  if (!filter || "log-chips".includes(filter)) {
    await page.click('button[data-a="use"][data-v="students"]'); await page.click('button[data-a="int"][data-v="half"]'); await page.click('button[data-a="task"][data-v="quiz"]'); await page.click('button[data-a="res"][data-v="better"]');
    await page.screenshot({ path: path.join(OUT, `log-chips_390_${dark ? "dark" : "light"}.png`), fullPage: true });
    await page.click('#tabs button:has-text("Setup")'); await page.screenshot({ path: path.join(OUT, `setup-events_390_${dark ? "dark" : "light"}.png`), fullPage: true });
  }
  if (errs.length) { console.log("CONSOLE log-chips", errs); problems++; }
  await ctx.close();
}
fs.writeFileSync(path.join(OUT, "manifest.json"), JSON.stringify(manifest, null, 1));
console.log(`shots: ${manifest.length} + log/setup; problems: ${problems}`);
await browser.close();
process.exit(problems ? 1 : 0);
