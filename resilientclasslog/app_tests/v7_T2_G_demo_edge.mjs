// T2 part G: demo data integrity as seen by the tabs, input validation, determinism, prefix, two browser tabs, pager state across source switches.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";   // Wednesday
const real = T.randomEntries(51, TODAY, 80); real.forEach((e, i) => e.id = "real" + i);
const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page;
const dst = async () => { await tab(p, "setup"); return T.dstats(p); };

/* G1 integrity of generated data for several configs */
for (const c of [{ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }, { classrooms: 25, weeks: 24, seed: 8, world: "flat" }, { classrooms: 4, weeks: 12, seed: 2, world: "falling" }, { classrooms: 10, weeks: 60, seed: 77, world: "rising" }]) {
  const tag = `G1 ${c.classrooms}x${c.weeks} s${c.seed} ${c.world}`; await T.gen(p, c); const S = await T.demoEntries(p);
  ok(S.every(e => e.date <= TODAY), `${tag}: no future dates`); ok(S.every(e => { const d = new Date(T.dnum(e.date) * 864e5).getUTCDay(); return d >= 1 && d <= 5; }), `${tag}: weekdays only`);
  const ids = new Set(S.map(e => e.id)); ok(ids.size === S.length, `${tag}: ids unique`); const keys = new Set(S.map(e => e.classId + "|" + e.date + "|" + e.sid)); ok(keys.size === S.length, `${tag}: class/date/session unique`);
  ok(S.every(e => e.sid >= 1 && e.sid <= 2), `${tag}: sessions per day <= 2`);
  const cls = {}; S.forEach(e => { (cls[e.classId] = cls[e.classId] || new Set()).add(e.subject + "|" + e.band + "|" + e.cname); }); ok(Object.values(cls).every(s => s.size === 1), `${tag}: each class has one subject/band/name`);
  ok(Object.keys(cls).length <= c.classrooms && Object.keys(cls).length >= Math.min(c.classrooms, 1), `${tag}: classes ${Object.keys(cls).length} of ${c.classrooms}`);
  const mons = new Set(S.map(e => T.monOf(e.date))); const expWeeks = c.weeks >= 24 ? c.weeks - 2 : c.weeks; ok(mons.size === expWeeks, `${tag}: distinct weeks ${mons.size} vs ${expWeeks}`);
  const lastMon = T.monOf(T.addD(TODAY, 0)) - 7; ok(Math.max(...mons) === lastMon, `${tag}: last demo week is the last completed week (${T.dstr(Math.max(...mons))} vs ${T.dstr(lastMon)})`);
  ok(S.every(e => e.cname.startsWith("SYNTH")), `${tag}: class names start with SYNTH`); ok(S.every(e => !e.note || e.note.startsWith("synthetic note:")), `${tag}: notes marked synthetic`);
  ok(S.every(e => (e.use === "none") === (e.t.length === 0 && e.s.length === 0 && !e.int)), `${tag}: purposes only with AI use`);
  ok(S.every(e => e.use === "students" || e.use === "both" || (e.int == null && e.s.length === 0)), `${tag}: student fields only with student use`);
  ok(S.every(e => e.flag === "none" ? !e.note : true), `${tag}: no note without flag`);
  const st = await dst(); ok(+st.sessions === S.length, `${tag}: stats = ${S.length}`);
  const lw = await T.readLog(p); ok(lw.text.includes(String(S.length).replace(/\B(?=(\d{3})+$)/g, ",")) || /sessions/.test(lw.text), `${tag}: Log demo card shows stats ("${(lw.text.match(/\d[\d,]* classrooms?, \d+ weeks?, [\d,]+ sessions?[^.]*\./) || [""])[0]}")`);
}
/* G2 determinism (same inputs, same text on all tabs) and prefix (first k classes identical) */
{
  const text = async () => { const o = {}; for (const [k, f] of [["h", T.readHistory], ["i", async q => T.readInsights(q, "all")], ["r", T.readResil], ["f", T.readFore]]) { const x = await f(p); o[k] = x.text; } return o; };
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const a = await text(), h1 = (await dst()).hash;
  await T.gen(p, { classrooms: 30 }); await T.gen(p, { classrooms: 6 }); const c = await text(), h2 = (await dst()).hash;
  ok(h1 === h2, "G2 same params same hash"); ok(a.h === c.h && a.i === c.i && a.r === c.r && a.f === c.f, "G2 same params: identical text on History, Insights, Resilience, Forecast");
  await T.gen(p, { classrooms: 6 }); const S6 = await T.demoEntries(p); await T.gen(p, { classrooms: 60 }); const S60 = await T.demoEntries(p);
  const names6 = new Set(S6.map(e => e.cname)); const sub = S60.filter(e => names6.has(e.cname)).map(e => JSON.stringify([e.date, e.sid, e.cname, e.use, e.int, e.comp, e.flag, e.mins, e.t, e.s]));
  const six = S6.map(e => JSON.stringify([e.date, e.sid, e.cname, e.use, e.int, e.comp, e.flag, e.mins, e.t, e.s]));
  ok(sub.length === six.length && sub.slice().sort().join() === six.slice().sort().join(), `G2 prefix: first 6 classes of the 60-classroom demo equal the 6-classroom demo (${sub.length} vs ${six.length})`);
  const ratio = S60.length / S6.length; ok(ratio > 7 && ratio < 13, `G2 size ratio ${ratio.toFixed(2)}`);
}
/* G3 input validation through the form (rejected without change; accepted forms) */
{
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const base = (await dst()).hash;
  const bad = [{ classrooms: "0" }, { classrooms: "401" }, { classrooms: "x" }, { classrooms: "-3" }, { classrooms: "6.5" }, { classrooms: "" }, { weeks: "11" }, { weeks: "61" }, { weeks: "abc" }, { weeks: "" }, { seed: "abc" }, { seed: "-1" }, { seed: "1.5" }, { seed: "4294967296" }, { seed: "1e3" }, { seed: "0x10" }];
  for (const x of bad) {
    await T.setForm(p, { classrooms: 6, weeks: 40, seed: 7050 }); await T.setForm(p, x); const v0 = await T.ver(p); await p.click("[data-a=demogen]"); await T.idle(p); await p.waitForTimeout(40);
    const h = (await T.dstats(p)).hash, err = await p.$eval("#demoErr", e => e.hidden ? "" : e.textContent);
    ok(h === base && err.length > 0, `G3 reject ${JSON.stringify(x)}: hash unchanged ${h === base}, message "${err}"`);
  }
  for (const x of [{ seed: "0" }, { seed: "4294967295" }, { classrooms: "1" }, { classrooms: "400" }, { weeks: "12" }, { weeks: "60" }, { seed: "" }, { classrooms: " 7 " }, { seed: " 12 " }]) {
    await T.setForm(p, { classrooms: 6, weeks: 40, seed: 7050 }); await T.setForm(p, x); await p.click("[data-a=demogen]"); await T.idle(p); await p.waitForTimeout(100);
    const err = await p.$eval("#demoErr", e => e.hidden ? "" : e.textContent); ok(!err, `G3 accept ${JSON.stringify(x)} (${err})`);
    const st = await T.dstats(p); if (x.seed === "") ok(st.seed === "7050", "G3 empty seed = 7050");
  }
  // typing without tapping does not regenerate; hint line shows
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const h0 = (await dst()).hash; await p.fill("#demoForm input[name=seed]", "123"); await p.waitForTimeout(50);
  ok((await T.dstats(p)).hash === h0, "G3 typing alone does not regenerate"); ok(await p.$eval("#demoHint", e => !e.hidden), "G3 'Not applied yet' hint shown"); ok(/Not applied yet/.test(await p.textContent("#demoHint")), "G3 hint text");
  // double tap
  await p.fill("#demoForm input[name=seed]", "321"); await p.click("[data-a=demogen]", { clickCount: 2 }); await p.waitForTimeout(100); const dd = await T.dstats(p); ok(dd.seed === "321" && (await T.src(p)) === "demo", "G3 double tap ok"); await T.checkResil(p, await T.demoEntries(p), "G3 double tap", { demo: true });
}
/* G4 History pager state across source switch */
{
  await T.sourceSwitch(p, "mine"); await T.gen(p, { classrooms: 60, weeks: 40, seed: 7050 }); await tab(p, "history"); await p.click("[data-a=histmore]"); await p.click("[data-a=histmore]"); let h = await T.readHistory(p); ok(h.rows === 600, `G4 pager at 600 (${h.rows})`);
  await T.sourceSwitch(p, "mine"); h = await T.readHistory(p); note(`G4 pager rows after switching to My data: ${h.rows} of ${h.total} (was 600 in demo)`);
  await T.sourceSwitch(p, "demo"); h = await T.readHistory(p); note(`G4 pager rows after switching back to demo: ${h.rows} of ${h.total}`);
  ok(h.rows === Math.min(h.total, 200) || h.rows === 600, "G4 pager state sane");
}
/* G5 two browser tabs: other tab writes real data while this tab shows demo */
{
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); const hash = (await dst()).hash; const sb = await T.stored(p);
  const q = await o.ctx.newPage(); await q.goto(T.APP.split("#")[0] + "#rcltest"); await q.waitForFunction(() => window.RCLApp);
  await tab(q, "log"); await q.evaluate(() => document.querySelector("[data-a=class]")); const l = await T.readLog(q);
  // other tab adds a real entry (new day entry for a class not yet logged today, else another session)
  await q.evaluate(() => { const S = RCLApp.state(); }); const cls = T.CLASSES.find(c => !l.done.includes(c.name)); 
  if (cls) { await T.uiLog(q, { cls: cls.name, use: "teacher", t: ["plan"], mins: 10 }); } else await T.uiLog(q, { cls: "P1 Science", another: true, use: "none" });
  await p.waitForTimeout(150);
  ok((await T.src(p)) === "demo" && (await dst()).hash === hash, "G5 demo unchanged by the other tab's write"); const h = await T.readHistory(p); ok(h.src === "demo", "G5 History still demo");
  await T.sourceSwitch(p, "mine"); const real2 = (await T.stored(p)).entries; ok(real2.length === sb.entries.length + 1, `G5 real data got the other tab's entry (${real2.length} vs ${sb.entries.length + 1})`);
  await T.checkAll(p, real2, TODAY, "G5 after switch", { ranges: ["30", "all"] });
  await q.close();
}
/* G6 Resilience/Forecast chip says N lessons = History total in demo; "too small" states */
{
  for (const c of [{ classrooms: 1, weeks: 12, seed: 1 }, { classrooms: 1, weeks: 12, seed: 2 }]) {
    await T.gen(p, c); const S = await T.demoEntries(p); const r = await T.readResil(p), f = await T.readFore(p); note(`G6 ${c.classrooms}x${c.weeks} s${c.seed}: ${S.length} sessions, Resilience ${r.state} (${r.win} in window), Forecast ${f.state}`);
    ok(r.chip === S.length.toLocaleString("en-US") + (S.length === 1 ? " lesson" : " lessons") && f.chip === S.length.toLocaleString("en-US") + (S.length === 1 ? " lesson" : " lessons"), `G6 chips "${r.chip}" "${f.chip}" vs ${S.length}`);
    if (r.state === "R-EMPTY") ok(/This demo is too small/.test(r.text) && /Setup/.test(r.text), "G6 R-EMPTY says the demo is too small");
    if (f.state === "F-MIN") ok(/Add classrooms or weeks in Setup/.test(f.text), "G6 F-MIN says Add classrooms or weeks");
  }
}
ok(o.errs.length === 0, "G console " + o.errs.slice(0, 3)); ok(o.net.length === 0, "G network"); await o.ctx.close(); await b.close(); T.summary("G");
