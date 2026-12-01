// E2E at 390px for the Resilience tab and the older flows. Run: node app_tests/e2e_resilience.mjs
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v2_proposed.html");
let fails = 0; const ok = (c, m) => { console.log((c ? "PASS " : "FAIL ") + m); if (!c) fails++; };

// deterministic data
let seed = 7; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647; const pick = a => a[Math.floor(rnd() * a.length)];
const T = ["plan", "materials", "differentiate", "feedback", "grading", "comms", "admin", "learning"], S = ["explain", "steps", "study", "proofread", "brainstorm", "feedback", "draft", "copied", "translate"];
const day = (n) => { const d = new Date(); d.setDate(d.getDate() - n); return d.getFullYear() + "-" + String(d.getMonth() + 1).padStart(2, "0") + "-" + String(d.getDate()).padStart(2, "0"); };
function dataset(withPlant) {
  const classes = [{ id: "c1", name: "Period 2 Algebra", band: "9-12", subject: "Math" }, { id: "c2", name: "Period 4 English", band: "6-8", subject: "ELA" }, { id: "c3", name: "Period 6 Bio", band: "9-12", subject: "Science" }];
  const entries = []; let n = 0;
  for (const c of classes) for (let k = 1; k <= 70; k++) {
    const use = pick(["none", "teacher", "students", "both"]), tOn = use === "teacher" || use === "both", sOn = use === "students" || use === "both";
    const s = sOn ? [...new Set([pick(S), pick(["copied", "explain", "steps"])])] : [];
    const bad = withPlant && c.id === "c1" && s.indexOf("copied") > -1;
    entries.push({ id: "e" + n++, date: day(k), sid: 1, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use, t: tOn ? [pick(T), pick(T)].filter((x, i, a) => a.indexOf(x) === i) : [], s,
      mins: tOn ? pick([5, 10, 15, 30, 45, 60]) : null, comp: sOn ? (bad ? pick(["hindered", "hindered", "hindered", "same"]) : pick(["helped", "helped", "same", "unsure"])) : null, flag: "none", note: "", ts: 1, task: null, arr: [], amode: null, resolved: "", tp: "" });
  }
  return { v: 2, classes: classes.map(c => ({ ...c, ctx: {} })), entries, hintSeen: true };
}
const V1 = { v: 1, classes: [{ id: "a1", name: "Old class", band: "6-8", subject: "ELA" }], entries: [{ id: "o1", date: "2025-01-06", classId: "a1", cname: "Old class", band: "6-8", subject: "ELA", use: "teacher", t: ["plan"], s: [], mins: 15, comp: null, flag: "none", note: "", ts: 1 }], hintSeen: true };

const browser = await chromium.launch();
async function fresh(init) {
  const ctx = await browser.newContext({ viewport: { width: 390, height: 844 } }); const page = await ctx.newPage();
  const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push(String(e)));
  page.on("request", r => { if (!r.url().startsWith("file:") && !r.url().startsWith("data:")) net.push(r.url()); });
  if (init) await page.addInitScript(init);
  await page.goto(APP); return { ctx, page, errs, net };
}
const noHScroll = (page) => page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth && document.body.scrollWidth <= document.documentElement.clientWidth);
const tab = async (page, name) => { await page.click(`#tabs button:has-text("${name}")`); };
const BAD = /avoidance|resistance|recovery|resilience score|\bban\b.*(should|must)/i;

// 1. fresh, no data
{ const { ctx, page, errs, net } = await fresh();
  ok((await page.$$("#tabs button")).length === 5, "5 tabs");
  const boxes = await page.$$eval("#tabs button", bs => bs.map(b => { const r = b.getBoundingClientRect(); return [r.left, r.right, b.scrollWidth, b.clientWidth]; }));
  ok(boxes.every(b => b[0] >= 0 && b[1] <= 390 && b[2] <= b[3] + 1), "tab buttons inside 390px, labels not clipped");
  await tab(page, "Resilience"); const t = await page.innerText("#app");
  ok(/Not enough data yet/.test(t) && /Based only on your own logs on this device\. Not validated on real classrooms\. Impressions, not measures of learning\. Small samples are noisy\./.test(t), "empty state + honest panel");
  ok(!BAD.test(t), "no ARR labels / resilience score text"); ok(await noHScroll(page), "no horizontal scroll (empty)");
  ok(errs.length === 0, "no console errors " + errs.join(";")); ok(net.length === 0, "no network " + net.join(",")); await ctx.close(); }

// 2. thin data: one class, 12 entries
{ const d = dataset(false); d.entries = d.entries.filter(e => e.classId === "c2").slice(0, 12); d.classes = [d.classes[1]];
  const { ctx, page, errs, net } = await fresh(`localStorage.setItem("aiclasslog.v2proposed", ${JSON.stringify(JSON.stringify(d))})`);
  await tab(page, "Resilience"); const t = await page.innerText("#app");
  ok(/Not enough data yet/.test(t) && !/Nothing stands out/.test(t), "thin data: not-enough-data state for watch list and portfolio");
  ok(/Closest/.test(t) || /No sessions with student AI/.test(t), "thin data: progress hint"); ok(await noHScroll(page), "no hscroll (thin)"); ok(errs.length === 0 && net.length === 0, "thin: clean console/network"); await page.screenshot({ path: path.join(here, "shot_thin.png"), fullPage: true }); await ctx.close(); }

// 3. rich data with planted weak-understanding use
{ const d = dataset(true);
  const { ctx, page, errs, net } = await fresh(`localStorage.setItem("aiclasslog.v2proposed", ${JSON.stringify(JSON.stringify(d))})`);
  await tab(page, "Resilience"); const t = await page.innerText("#app");
  const js = await page.evaluate(() => { const r = window.RCLRes.compute(JSON.parse(localStorage.getItem("aiclasslog.v2proposed")).entries, {}); return { fl: r.flagged.map(c => c.key), sel: r.selected.length, K: r.K, nt: r.testable.length, ready: r.ready }; });
  ok(js.fl.some(k => k === "s:copied|Math|9-12"), "planted weak-understanding cell is flagged: " + js.fl.join(","));
  ok(/Watch list/.test(t) && /extra support may help/i.test(t) && /Answers copied into work/.test(t), "watch list renders flagged use");
  ok(js.ready && /Practices worth a closer look/.test(t) && new RegExp("Showing " + js.sel + " of " + js.nt).test(t), `portfolio renders ${js.sel} of ${js.nt} (K=${js.K})`);
  ok(!BAD.test(t) && !/\bevaluat(e|ion) of (you|teachers?)\b.*is\b/i.test("") , "no forbidden labels"); ok(await noHScroll(page), "no hscroll (rich)");
  for (const n of ["Log", "History", "Insights", "Setup"]) { await tab(page, n); ok(await noHScroll(page), "no hscroll on " + n); }
  await page.screenshot({ path: path.join(here, "shot_rich_setup.png") }); await tab(page, "Resilience"); await page.screenshot({ path: path.join(here, "shot_rich.png"), fullPage: true });
  ok(errs.length === 0, "rich: no console errors " + errs.join(";")); ok(net.length === 0, "rich: no network"); await ctx.close(); }

// 4. older flows: v1 migration, v1 restore, two sessions/day, exports
{ const { ctx, page, errs, net } = await fresh(`if(!localStorage.getItem("aiclasslog.v2proposed")&&!sessionStorage.getItem("seeded")){localStorage.setItem("aiclasslog.v1", ${JSON.stringify(JSON.stringify(V1))});sessionStorage.setItem("seeded","1")}`);
  const before = await page.evaluate(() => localStorage.getItem("aiclasslog.v1"));
  ok(/v1 data was copied/.test(await page.innerText("#app")), "v1 migrated"); await tab(page, "Resilience"); ok(/Not enough data yet/.test(await page.innerText("#app")), "v1 data in Resilience tab: low-data state");
  // v1 backup restore
  await tab(page, "Setup"); await page.fill("#restoreBox", JSON.stringify({ ...V1, classes: [...V1.classes, { id: "a2", name: "Second", band: "9-12", subject: "Math" }] }));
  await page.click('[data-a="restore"]'); await page.click('[data-a="restore"]');
  ok(await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v2proposed")).classes.length) === 2, "v1 backup restored (2 classes)");
  // two sessions on one day
  await tab(page, "Log"); await page.click('.chip:has-text("Second")'); await page.click('[data-a="use"][data-v="students"]');
  await page.click('[data-a="tog-s"][data-v="explain"]'); await page.click('[data-a="comp"][data-v="helped"]'); await page.click('[data-a="save"]');
  await page.click('.chip:has-text("Second")'); await page.click('[data-a="sess"][data-v="new"]'); await page.click('[data-a="use"][data-v="none"]');
  const ents = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v2proposed")).entries.filter(e => e.cname === "Second").map(e => e.sid).sort());
  ok(JSON.stringify(ents) === "[1,2]", "two sessions same day saved: " + ents);
  // exports
  await tab(page, "Setup"); await page.click('[data-a="exportcore"]'); const core = await page.inputValue("#exportBox");
  ok(core.split("\n")[0] === "date,class,grades,subject,ai_use,teacher_purposes,student_purposes,teacher_minutes_saved,student_understanding,flag,note" && core.split("\n").length === 3, "core CSV (header + 2 rows, extra session left out)");
  await page.click('[data-a="exportcsv"]'); const ext = await page.inputValue("#exportBox"); ok(/schema_version/.test(ext) && /v2-proposed-1/.test(ext), "extended CSV");
  await page.click('[data-a="exportctx"]'); ok((await page.inputValue("#exportBox")).startsWith("class,ctx_class_size"), "context CSV");
  await page.click('[data-a="exportjson"]'); ok(JSON.parse(await page.inputValue("#exportBox")).entries.length === 3, "JSON backup");
  ok(await page.evaluate(() => localStorage.getItem("aiclasslog.v1")) === before, "v1 key untouched");
  await tab(page, "Resilience"); ok(/Not enough data yet/.test(await page.innerText("#app")) && await noHScroll(page), "Resilience still fine after flows");
  ok(errs.length === 0, "flows: no console errors " + errs.join(";")); ok(net.length === 0, "flows: no network"); await ctx.close(); }

await browser.close(); console.log(fails ? "FAILED " + fails : "ALL PASSED"); process.exit(fails ? 1 : 0);
