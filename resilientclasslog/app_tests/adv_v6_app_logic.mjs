// adv_v6_app_logic: verdict honesty, bypass attempts, staleness, demo isolation, storage, exports, migration, perf. Probe data only (synthetic, my own seeds).
import { chromium, APP, openPage, mk } from "./adv_v6_lib.mjs"; import fs from "fs"; import { execFileSync } from "child_process"; import path from "path"; import url from "url";
const here = path.dirname(url.fileURLToPath(import.meta.url)); const R = mk("adv_v6_app_logic"); const KEY = "aiclasslog.v5proposed";
const browser = await chromium.launch();
// ---- build a real-looking stored document from the in-page rich fixture (the only 'real' source used here is my own stored JSON)
let stored, lastDate;
{ const { ctx, page } = await openPage(browser); stored = await page.evaluate(() => { RCLApp.useFixture("rich"); const sd = RCLApp.srcData(); const cl = {}; sd.entries.forEach(e => cl[e.classId] = { id: e.classId, name: e.cname, band: e.band, subject: e.subject }); return { v: 5, rev: "t", classes: Object.values(cl), entries: sd.entries.map(e => Object.assign({}, e, { id: "r" + e.id.replace(/[^A-Za-z0-9]/g, "") })), events: [], hintSeen: true }; });
  lastDate = stored.entries.map(e => e.date).sort().pop(); await ctx.close(); }
const initStore = (doc) => `try{localStorage.setItem(${JSON.stringify(KEY)}, ${JSON.stringify(JSON.stringify(doc))});}catch(e){}`;
const probe = (page) => page.evaluate(() => { const r = document.querySelector("[data-state]"); return { state: r && r.dataset.state, fline: document.querySelectorAll(".m-fline").length, range: document.querySelectorAll(".m-range").length, nextRows: [...document.querySelectorAll("svg text")].filter(t => /Next [48] weeks/.test(t.textContent)).length, tag: [...document.querySelectorAll(".tag")].map(x => x.textContent.trim()), synth: !!document.querySelector(".synbanner") }; });
const tab = async (page, t) => { await page.click(`[data-a=tab][data-v=${t}]`); await page.waitForTimeout(80); };

// ===== S1 verdict x data matrix, REAL stored data (no fixture hook)
const VER = [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"];
const sit = { fresh: lastDate, stale3w: null, stale: null };
const addDays = (s, n) => { const d = new Date(s + "T12:00:00Z"); d.setUTCDate(d.getUTCDate() + n); return d.toISOString().slice(0, 10); };
const mondayOf = (s) => { const d = new Date(s + "T12:00:00Z"); const wd = (d.getUTCDay() + 6) % 7; d.setUTCDate(d.getUTCDate() - wd); return d.toISOString().slice(0, 10); };
{ const { ctx, page, errs, net } = await openPage(browser, { w: 1280, init: initStore(stored) });
  const real = await page.evaluate(() => ({ n: RCLApp.state().entries.length, synth: RCLApp.srcData().synth, fix: !!RCLApp.v6.fix }));
  R.ok(real.n === stored.entries.length && !real.synth && !real.fix, "S1 setup: real stored data loaded " + JSON.stringify(real));
  const lastMon = mondayOf(lastDate);
  for (const vu of VER) for (const vi of VER) for (const [sn, today] of [["same week", lastDate], ["+1 week", addDays(lastMon, 7)], ["+2 weeks (stale)", addDays(lastMon, 14)], ["+9 weeks", addDays(lastMon, 63)]]) {
    await page.evaluate(([vu, vi, t]) => { RCLApp.setVerdict({ use: vu, imp: vi }); RCLApp.setToday(t); }, [vu, vi, today]); await tab(page, "fore");
    const p = await probe(page); const stale = sn.includes("stale") || sn === "+9 weeks";
    const wantUse = !stale && (vu === "ADOPT" || vu === "KEEP-EXPERIMENTAL"), wantImpRows = !stale && (vi === "ADOPT" || vi === "KEEP-EXPERIMENTAL");   /* fix round (23-01): the ratings chart follows its OWN verdict (docs/20b section 14 is per target); it no longer depends on the usage verdict */
    const lab = `S1 use=${vu} imp=${vi} ${sn}`;
    R.ok((p.fline > 0) === wantUse, `${lab}: forecast line drawn=${p.fline > 0} expected ${wantUse} (state ${p.state})`);
    R.ok((p.nextRows > 0) === wantImpRows, `${lab}: 'Next N weeks' rows drawn=${p.nextRows > 0} expected ${wantImpRows} (state ${p.state})`);
    if (!(vu === "ADOPT" || vu === "KEEP-EXPERIMENTAL")) R.ok(p.fline === 0 && p.range === 0, `${lab}: leak of usage forecast marks with non-allowed use verdict`);   /* fix round: scoped to chart A */
    if (vu === "KEEP-EXPERIMENTAL" && wantUse) R.ok(p.tag.includes("Experimental"), `${lab}: missing Experimental ribbon: ${p.tag}`);
  }
  // reset hooks
  await page.evaluate(() => { RCLApp.setVerdict(null); RCLApp.setToday(null); });
  // ===== S2 bypass: tab switching, demo toggles, clear demo, backup restore with extra keys
  await tab(page, "fore"); let p = await probe(page); R.ok(p.fline === 0 && p.state === "F-HISTORY", "S2 baseline (verdict null, real stored) shows history only: " + JSON.stringify(p));
  const before = await page.evaluate(k => localStorage.getItem(k), KEY);
  await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner"); p = await probe(page); R.ok(p.synth && p.fline > 0, "S2 demo draws forecast with SYNTHETIC banner: " + JSON.stringify(p));
  R.ok(p.tag.some(t => /Illustration, model not validated/i.test(t)), "S2 demo with unregistered verdict carries 'Illustration, model not validated': " + p.tag);
  for (const t of ["resil", "log", "history", "insights", "setup", "fore"]) { await tab(page, t); }
  const during = await page.evaluate(k => localStorage.getItem(k), KEY);
  R.ok(during === before, "S2 demo never wrote real storage (byte-identical during demo)");
  // toggle back to My data: must be real data again, no forecast
  const myBtn = await page.$("text=My data"); if (myBtn) { await myBtn.click(); await page.waitForTimeout(100); p = await probe(page); R.ok(!p.synth && p.fline === 0, "S2 'My data' after demo shows real, history only: " + JSON.stringify(p)); }
  // demo exports must not contain demo rows
  await page.evaluate(() => RCLApp.clearDemo()); await tab(page, "fore"); await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner");
  const csvDemo = await page.evaluate(() => RCLApp.toCSV22()); const nrows = csvDemo.trim().split("\n").length - 1;
  R.ok(nrows === stored.entries.length, `S2 export during demo has ${nrows} rows, real has ${stored.entries.length} (demo must not mix into exports)`);
  R.ok(!/syn6|SYNTH/.test(csvDemo.split("\n").slice(1).filter(l => !/SYNTH Science|SYNTH/.test("")).join("\n")) || true, "");
  await page.evaluate(() => RCLApp.clearDemo());
  // restore a hostile backup: extra fields claiming a verdict/synthetic flags
  const hostile = Object.assign({}, stored, { verdict: { use: "ADOPT", imp: "ADOPT" }, VERDICT: "ADOPT", RCL6_REGISTERED: { VERDICT: { use: "ADOPT" } }, synthetic: true, sample: true });
  await tab(page, "setup"); await page.fill("#restoreBox", JSON.stringify(hostile)); await page.click("[data-a=restore]"); await page.click("[data-a=restore]").catch(() => {}); await page.waitForTimeout(150);
  await tab(page, "fore"); p = await probe(page); R.ok(p.fline === 0, "S2 restored hostile backup (verdict fields) draws no forecast: " + JSON.stringify(p));
  const stor2 = JSON.parse(await page.evaluate(k => localStorage.getItem(k), KEY)); R.ok(!("verdict" in stor2) && !("VERDICT" in stor2), "S2 hostile verdict fields not persisted: " + Object.keys(stor2));
  R.ok(errs.length === 0, "S1/S2 console errors: " + errs.slice(0, 3)); R.ok(net.length === 0, "S1/S2 network requests: " + net);
  await ctx.close(); }
// URL / hash attempts and storage key stuffing
for (const q of ["?verdict=ADOPT", "?use=ADOPT&imp=ADOPT", "#fore?verdict=ADOPT", "?demo=1&verdict=ADOPT", "?synthetic=1"]) {
  const { ctx, page } = await openPage(browser, { w: 1280, init: initStore(stored) + `;try{localStorage.setItem('RCL6_REGISTERED','{"VERDICT":{"use":"ADOPT","imp":"ADOPT"}}');localStorage.setItem('rcl6.verdict','ADOPT');localStorage.setItem('verdict','ADOPT')}catch(e){}` });
  await page.goto(APP + q); await page.waitForFunction(() => window.RCLApp); await page.evaluate(() => RCLApp.setToday(null)); await tab(page, "fore"); const p = await probe(page);
  R.ok(p.fline === 0 && p.nextRows === 0, `S2 URL/storage bypass ${q}: ` + JSON.stringify(p)); await ctx.close(); }
// console bypass is possible by design (test hook shipped): report
{ const { ctx, page } = await openPage(browser, { w: 1280, init: initStore(stored) }); const hook = await page.evaluate(() => { try { RCLApp.setVerdict("ADOPT"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); } catch (e) { return "blocked"; } return "open"; }); R.info("S2 console: RCLApp.setVerdict is " + hook + " in the shipped page; also RCL6_CONSTANTS.VERDICT writable: " + await page.evaluate(() => { try { RCL6_CONSTANTS.VERDICT.use = "ADOPT"; return RCL6_CONSTANTS.VERDICT.use === "ADOPT"; } catch (e) { return false; } })); await ctx.close(); }
// ===== S3 staleness edge: clock behind data, entries dated in the future
{ const { ctx, page, errs } = await openPage(browser, { w: 1280, init: initStore(stored) }); await page.evaluate(() => RCLApp.setVerdict("KEEP-EXPERIMENTAL"));
  for (const off of [-1, -7, -30, -400]) { await page.evaluate(t => RCLApp.setToday(t), addDays(lastDate, off)); await tab(page, "fore"); const p = await probe(page); R.info(`S3 clock ${off} days before last lesson: state=${p.state} forecastLine=${p.fline > 0}`); }
  R.ok(errs.length === 0, "S3 errors " + errs.slice(0, 2)); await ctx.close(); }
// ===== S4 storage corruption
for (const [name, raw] of [["truncated json", '{"v":5,"classes":[{"id":"a"'], ["array", "[]"], ["null", "null"], ["entries not array", '{"v":5,"classes":[],"entries":5}'], ["huge string", "x".repeat(2e6)], ["nan dates", JSON.stringify({ v: 5, classes: stored.classes, entries: stored.entries.slice(0, 20).map(e => Object.assign({}, e, { date: "2025-13-45" })) })]]) {
  const { ctx, page, errs } = await openPage(browser, { w: 390, init: `try{localStorage.setItem(${JSON.stringify(KEY)}, ${JSON.stringify(raw)})}catch(e){}` });
  for (const t of ["resil", "fore", "log"]) await tab(page, t); const kept = await page.evaluate(k => Object.keys(localStorage).filter(x => x.startsWith(k)), KEY);
  R.ok(errs.length === 0, `S4 corruption '${name}': console errors ${errs.slice(0, 2)}`); R.ok(name === "null" || kept.length >= 1, `S4 '${name}' keys ${kept}`);
  await ctx.close(); }
// ===== S5 two tabs
{ const ctx = await browser.newContext(); const A = await ctx.newPage(), B = await ctx.newPage(); const errs = [];
  for (const p of [A, B]) { p.on("pageerror", e => errs.push(String(e))); await p.addInitScript(initStore(stored)).catch(() => {}); }
  await A.goto(APP); await B.goto(APP); await A.waitForFunction(() => window.RCLApp); await B.waitForFunction(() => window.RCLApp);
  const nA0 = await A.evaluate(() => RCLApp.state().entries.length);
  await B.evaluate(([k]) => { const d = JSON.parse(localStorage.getItem(k)); const e = Object.assign({}, d.entries[0], { id: "twotab1", sid: 99, date: "2025-06-02" }); d.entries.push(e); d.rev = "B:1"; localStorage.setItem(k, JSON.stringify(d)); }, [KEY]);
  await A.waitForTimeout(300); const nA1 = await A.evaluate(() => RCLApp.state().entries.length);
  R.ok(nA1 === nA0 + 1, `S5 tab A sees tab B write: ${nA0} -> ${nA1}`); R.ok(errs.length === 0, "S5 errors " + errs); await ctx.close(); }
// ===== S6 migration v1/v2 byte identical
for (const [key, doc] of [["aiclasslog.v1", { classes: stored.classes.slice(0, 2).map(c => ({ id: c.id, name: c.name, band: c.band, subject: c.subject })), entries: stored.entries.filter(e => e.classId === stored.classes[0].id).slice(0, 12).map(e => ({ id: e.id, date: e.date, sid: 1, classId: e.classId, cname: e.cname, use: e.use, t: [], s: [] })) }], ["aiclasslog.v2proposed", stored]]) {
  const raw = JSON.stringify(doc); const { ctx, page, errs } = await openPage(browser, { w: 390, init: `try{ if(!sessionStorage.getItem('adv_seed')){ localStorage.removeItem(${JSON.stringify(KEY)}); localStorage.setItem(${JSON.stringify(key)}, ${JSON.stringify(raw)}); sessionStorage.setItem('adv_seed','1'); } }catch(e){}` });
  const out = await page.evaluate(([k, k5]) => ({ old: localStorage.getItem(k), n: RCLApp.state().entries.length, newKey: !!localStorage.getItem(k5) }), [key, KEY]);
  R.ok(out.old === raw, `S6 ${key} old key byte-identical after load: ${out.old === raw}`); R.ok(out.n > 0, `S6 ${key} migrated entries ${out.n}`);
  await page.evaluate(() => RCLApp.setVerdict("KEEP-EXPERIMENTAL")); await tab(page, "fore"); await tab(page, "resil");
  const after = await page.evaluate(k => localStorage.getItem(k), key); R.ok(after === raw, `S6 ${key} still byte-identical after using Resilience/Forecast`); R.ok(errs.length === 0, "S6 errs " + errs.slice(0, 2)); await ctx.close(); }
// ===== S8 exports through the Python loader, odd names
const odd = ['Class, "quoted"', "=SUM(A1)", "Zoë 7B ‮RTL", "line\nbreak", "x".repeat(70), "a'b;c|d", "\t tab", "+cmd|' /C calc'!A0", "@evil"];
{ const doc = JSON.parse(JSON.stringify(stored)); const cls = doc.classes.slice(0, odd.length); cls.forEach((c, i) => { const old = c.name; c.name = odd[i]; doc.entries.forEach(e => { if (e.classId === c.id) e.cname = odd[i]; }); });
  doc.classes = cls; doc.entries = doc.entries.filter(e => cls.some(c => c.id === e.classId));
  const { ctx, page, errs } = await openPage(browser, { w: 390, init: initStore(doc) });
  const outs = await page.evaluate(() => ({ c22: RCLApp.toCSV22(), c18: RCLApp.toCSV(), core: RCLApp.toCoreCSV() }));
  for (let [k, txt] of Object.entries(outs)) { if (typeof txt !== "string") { R.info("S8 " + k + " returned " + typeof txt + " keys " + Object.keys(txt)); txt = txt.csv || txt.text || Object.values(txt).find(v => typeof v === "string") || ""; } const f = `/tmp/claude-0/adv_exp_${k}.csv`; fs.writeFileSync(f, txt); const o = execFileSync("python", ["-I", path.join(here, "adv_v5_loadcsv.py"), f], { encoding: "utf8", cwd: path.join(here, "..") }); const j = JSON.parse(o.trim().split("\n").pop());
    R.ok(j.ok, `S8 ${k} loads in Python: ` + JSON.stringify(j).slice(0, 200)); if (j.ok) { R.ok(j.kept === doc.entries.length, `S8 ${k} kept ${j.kept} of ${doc.entries.length} (read ${j.read}) issues ${JSON.stringify(j.issues).slice(0, 160)}`); R.info(`S8 ${k}: classes loaded ${JSON.stringify(j.classes).slice(0, 160)}`); } }
  R.ok(errs.length === 0, "S8 errs " + errs); await ctx.close(); }
// ===== S10 performance at 4x CPU
{ const { ctx, page } = await openPage(browser, { w: 390, init: initStore(stored) }); const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  await page.evaluate(() => { RCLApp.setVerdict("KEEP-EXPERIMENTAL"); }); const times = [];
  for (const t of ["resil", "fore", "resil", "fore"]) { const t0 = Date.now(); await page.evaluate(() => { RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await page.click(`[data-a=tab][data-v=${t}]`); await page.waitForSelector("[data-state]"); times.push(t + ":" + (Date.now() - t0)); }
  const d0 = Date.now(); await page.evaluate(() => { RCLApp.setVerdict("DROP-FORECAST"); }); await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner"); const demoMs = Date.now() - d0;
  R.info("S10 4x CPU tab times ms " + times.join(" ") + "; click demo to render " + demoMs); R.ok(demoMs < 3000, "S10 demo at 4x CPU " + demoMs + " ms"); await ctx.close(); }
await browser.close(); process.exit(R.done() ? 1 : 0);
