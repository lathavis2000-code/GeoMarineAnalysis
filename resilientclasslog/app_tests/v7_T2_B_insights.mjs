// T2 part B: Log + Insights. Hand-computed fixture (numbers below are worked out by hand in docs/33) + random fixtures vs the oracle, boundaries of the 7/30/all chips.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch();
const C = Object.fromEntries(T.CLASSES.map(c => [c.id, c]));
const E = (date, c, o) => T.mkEntry({ date, classId: c, cname: C[c].name, band: C[c].band, subject: C[c].subject, ...o });
const TODAY = "2026-06-17";
const fixture = [
  E("2026-06-17", "c1", { use: "students", int: "little", comp: "helped", s: ["explain"], ts: 1 }),
  E("2026-06-17", "c2", { use: "teacher", t: ["plan"], mins: 30, ts: 2 }),
  E("2026-06-16", "c3", { use: "both", int: "half", comp: "same", t: ["grading"], s: ["steps"], mins: 15, task: "practice", flag: "good", note: "a", ts: 3 }),
  E("2026-06-11", "c1", { use: "none", ts: 4 }),
  E("2026-06-10", "c1", { use: "students", int: "most", comp: "hindered", s: ["copied"], flag: "concern", note: "b", ts: 5 }),
  E("2026-06-08", "c2", { use: "teacher", t: ["plan", "comms"], mins: 60, ts: 6 }),
  E("2026-06-07", "c3", { use: "none", ts: 7 }),
  E("2026-05-19", "c1", { use: "teacher", t: ["admin"], mins: 45, ts: 8 }),
  E("2026-05-18", "c2", { use: "students", int: "little", comp: "unsure", s: ["study"], ts: 9 }),
  E("2026-04-01", "c3", { use: "both", int: "most", comp: "helped", t: ["materials"], s: ["draft"], mins: 5, task: "quiz", ts: 10 }),
  E("2026-06-17", "c1", { sid: 2, use: "none", ts: 11 }),
];
// HAND-COMPUTED expectations (see docs/33 section B for the working)
const HAND = {
  "7": { n: 5, any: "60%", mins: "45 m", t: 40, s: 40, avg: 23, weeks: [["Jun 8", 0], ["Jun 15", 45]], tmap: { plan: 1, grading: 1 }, smap: { explain: 1, steps: 1 }, task: { practice: 1 }, comp: { helped: 1, same: 1 }, subj: { Science: [3, 33], ELA: [1, 100], Math: [1, 100] }, good: 1, concern: 0 },
  "30": { n: 9, any: "67%", mins: "2.5 h", t: 44, s: 33, avg: 38, weeks: [["May 18", 45], ["May 25", 0], ["Jun 1", 0], ["Jun 8", 60], ["Jun 15", 45]], tmap: { plan: 2, grading: 1, comms: 1, admin: 1 }, smap: { explain: 1, steps: 1, copied: 1 }, task: { practice: 1 }, comp: { helped: 1, same: 1, hindered: 1 }, subj: { Science: [5, 60], ELA: [2, 100], Math: [2, 50] }, good: 1, concern: 1 },
  "all": { n: 11, any: "73%", mins: "2.6 h", t: 45, s: 45, avg: 31, weeks: [["May 11", 0], ["May 18", 45], ["May 25", 0], ["Jun 1", 0], ["Jun 8", 60], ["Jun 15", 45]], tmap: { plan: 2, grading: 1, comms: 1, admin: 1, materials: 1 }, smap: { explain: 1, steps: 1, copied: 1, study: 1, draft: 1 }, task: { practice: 1, quiz: 1 }, comp: { helped: 2, same: 1, hindered: 1, unsure: 1 }, subj: { Science: [5, 60], ELA: [3, 100], Math: [3, 67] }, good: 1, concern: 1 },
};
const sorted = o => JSON.stringify(Object.fromEntries(Object.keys(o).sort().map(k => [k, o[k]])));
{
  const { ctx, page: p, errs, net } = await open(b, { today: TODAY, store: T.docOf(fixture) });
  for (const r of ["7", "30", "all"]) {
    const i = await T.readInsights(p, r), h = HAND[r], tag = `B1 hand[${r}]`;
    ok(i.sessions === h.n && +i.statN === h.n, `${tag}: sessions ${i.sessions}/${i.statN} vs ${h.n}`);
    ok(i.statAny === h.any, `${tag}: any AI ${i.statAny} vs ${h.any}`); ok(i.statMins === h.mins, `${tag}: teacher time ${i.statMins} vs ${h.mins}`);
    ok(i.statSmall.includes(`Teacher AI use in ${h.t}% of sessions. Student AI use in ${h.s}%`), `${tag}: "${i.statSmall}" vs ${h.t}/${h.s}`); ok(i.statSmall.includes(`averaging ${h.avg} min`), `${tag}: avg min "${i.statSmall}" vs ${h.avg}`);
    ok(JSON.stringify(i.weeks) === JSON.stringify(h.weeks), `${tag}: weeks ${JSON.stringify(i.weeks)} vs ${JSON.stringify(h.weeks)}`);
    ok(sorted(T.barsToMap(i.teachers, T.L.t)) === sorted(h.tmap), `${tag}: teachers ${sorted(T.barsToMap(i.teachers, T.L.t))} vs ${sorted(h.tmap)}`);
    ok(sorted(T.barsToMap(i.students, T.L.s)) === sorted(h.smap), `${tag}: students ${sorted(T.barsToMap(i.students, T.L.s))} vs ${sorted(h.smap)}`);
    ok(sorted(T.barsToMap(i.tasks, T.L.task)) === sorted(h.task), `${tag}: tasks`); ok(sorted(T.barsToMap(i.comp, T.L.comp)) === sorted(h.comp), `${tag}: understanding ${sorted(T.barsToMap(i.comp, T.L.comp))} vs ${sorted(h.comp)}`);
    const sm = {}; i.subject.forEach(([t, n]) => { const m = /^(.*) \((\d+) sessions?\)$/.exec(t); sm[m[1]] = [+m[2], parseInt(n)]; });
    ok(sorted(sm) === sorted(h.subj), `${tag}: by subject ${sorted(sm)} vs ${sorted(h.subj)}`);
    ok(i.good === h.good + " good" && i.concern === h.concern + " concern", `${tag}: flags ${i.good} ${i.concern}`);
    // the oracle must agree with the hand numbers too (guards the oracle)
    const x = T.expInsights(fixture, r, TODAY); ok(x.n === h.n && x.any === h.any && x.minsLabel === h.mins && x.avg === h.avg && JSON.stringify(x.weeks) === JSON.stringify(h.weeks), `${tag}: oracle equals hand`);
  }
  await T.checkInsights(p, fixture, TODAY, "B1 oracle", ["7", "30", "all"]);
  // singular label for a single session
  await ctx.close();
  const o2 = await open(b, { today: TODAY, store: T.docOf([fixture[0]]) }); const i1 = await T.readInsights(o2.page, "all"); ok(/Class session logged$/.test(i1.statLabel0) && /Based on 1 entry stored/.test(i1.footer), `B1 singular labels "${i1.statLabel0}" / "${i1.footer}"`);
  await o2.page.screenshot({ path: T.SHOTS + "/B_insights_1entry_1280l.png", fullPage: true }); await o2.ctx.close();
  ok(errs.length === 0, "B1 console " + errs); ok(net.length === 0, "B1 network");
}

/* ---- B2 boundaries of the date ranges, one entry at a time ---- */
{
  // 7-day: today-6 = 06-11 in, 06-10 out. 30-day: today-29 = 05-19 in, 05-18 out. today itself in. tomorrow: in? (no upper bound in code)
  const cases = [["2026-06-17", "7", 1], ["2026-06-11", "7", 1], ["2026-06-10", "7", 0], ["2026-05-19", "30", 1], ["2026-05-18", "30", 0], ["2026-06-18", "7", 0, "future"], ["2026-06-24", "30", 0, "future"], ["2020-01-01", "all", 1]];
  for (const [date, range, expN, kind] of cases) {
    const ent = [E(date, "c1", { use: "teacher", t: ["plan"], mins: 10, ts: 1 })];
    const o = await open(b, { today: TODAY, store: T.docOf(ent) }); const i = await T.readInsights(o.page, range);
    if (kind === "future") { ok(i.sessions === 0, `B2 future-dated entry ${date} is not counted in Insights ${range}`); const fn = await o.page.evaluate(() => (document.querySelector("[data-future-note]") || {}).innerText || ""); ok(/1 entry is dated after today and not counted/.test(fn), `B2 the page says so: "${fn}"`); }   // fix log 34 (T2-5): before the fix the entry was COUNTED
    ok(i.sessions === expN, `B2 boundary ${date} in range ${range}: sessions ${i.sessions} vs ${expN}`);
    await o.ctx.close();
  }
  // Same entries through a day-boundary: set clock to 06-18 and reload: the 06-11 entry must drop out of the 7-day chip
  const ent = [E("2026-06-11", "c1", { use: "teacher", t: ["plan"], mins: 10, ts: 1 })];
  const o = await open(b, { today: "2026-06-17", store: T.docOf(ent) }); ok((await T.readInsights(o.page, "7")).sessions === 1, "B2 06-11 inside on 06-17");
  await o.ctx.clock.setSystemTime(new Date("2026-06-18T12:00:00Z")); await T.reload(o.page); ok((await T.readInsights(o.page, "7")).sessions === 0, "B2 06-11 outside on 06-18 after reload");
  // the app open across midnight (visibilitychange refreshDay)
  await o.ctx.clock.setSystemTime(new Date("2026-06-17T12:00:00Z")); await T.reload(o.page);
  await o.ctx.clock.setSystemTime(new Date("2026-06-18T12:00:00Z")); await o.page.evaluate(() => document.dispatchEvent(new Event("visibilitychange")));
  await o.page.waitForTimeout(80); const live = await T.readInsights(o.page, "7"); ok(live.sessions === 0, `B2 midnight rollover while open: sessions ${live.sessions} (0 expected after the day changes)`);
  await o.ctx.close();
}

/* ---- B3 random fixtures at awkward 'today' values (Mon, Sun, month and year boundary, DST-free UTC) ---- */
for (const [today, seed] of [["2026-06-15", 11], ["2026-06-14", 12], ["2026-03-01", 13], ["2027-01-03", 14], ["2026-12-31", 15], ["2024-02-29", 16]]) {
  const ents = T.randomEntries(seed, today, 120); ents.push(...T.randomEntries(seed + 50, T.addD(today, -200), 60, { tsBase: 5 }));
  const o = await open(b, { today, store: T.docOf(ents) });
  await T.checkInsights(o.page, ents, today, `B3 ${today} n=${ents.length}`);
  ok(o.errs.length === 0, `B3 ${today} console`); await o.ctx.close();
}

/* ---- B4 a real session logged through the UI changes every Insights figure; delete changes it back ---- */
{
  const today = "2026-06-17", ents = T.randomEntries(77, today, 60).filter(e => e.date !== today); ents.forEach((e, i) => e.id = "r" + i);
  const o = await open(b, { today, store: T.docOf(ents) }), p = o.page; const model = ents.slice();
  await T.checkInsights(p, model, today, "B4 before");
  // log a teacher session today for a class not yet logged today (chips marked done are skipped)
  const l0 = await T.readLog(p); const free = T.CLASSES.find(c => !l0.done.includes(c.name)); ok(!!free, "B4 free class");
  const v0 = await T.ver(p);
  await T.uiLog(p, { cls: free.name, use: "both", int: "half", comp: "helped", t: ["plan", "grading"], s: ["explain"], mins: 30, task: "practice", flag: "good", note: "z" });
  const st = (await T.stored(p)).entries, nw = st.find(e => !ents.some(x => x.id === e.id)); model.push(nw);
  await T.checkInsights(p, model, today, "B4 after add"); ok((await T.ver(p)) > v0, "B4 ver");
  // delete it again from History
  await tab(p, "history"); await p.locator(".card.entry").first().locator("[data-a=del]").click(); await p.waitForTimeout(650); await p.locator(".card.entry").first().locator("[data-a=del]").click(); await p.waitForTimeout(50);
  const top = model.sort((a, b) => b.ts - a.ts).shift(); // newest entry (the one just added) is first in History
  const hh = await T.readHistory(p); ok(hh.total === model.length, `B4 History after delete ${hh.total} vs ${model.length}`);
  await T.checkInsights(p, model, today, "B4 after delete");
  // switching ranges does not change data-ver; chip persists across tab switches
  const v1 = await T.ver(p); await tab(p, "insights"); await p.click('[data-a=range][data-v="7"]'); await tab(p, "log"); await tab(p, "insights"); ok((await p.$eval("[data-range]", e => e.dataset.range)) === "7", "B4 range chip persists across tabs");
  ok(errsOk(o), "B4 console"); await o.ctx.close();
}
function errsOk(o) { return o.errs.length === 0 && o.net.length === 0; }

/* ---- B5 visuals: Insights at 390 and 1280, light and dark ---- */
for (const [w, dark] of [[390, false], [390, true], [1280, false], [1280, true]]) {
  const ents = T.randomEntries(5, TODAY, 90); const o = await open(b, { w, dark, today: TODAY, store: T.docOf(ents) }); await T.readInsights(o.page, "30");
  const sw = await o.page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1); ok(sw, `B5 no horizontal scroll ${w}${dark ? "d" : "l"}`);
  await o.page.screenshot({ path: `${T.SHOTS}/B_insights_${w}${dark ? "d" : "l"}.png`, fullPage: true }); await o.ctx.close();
}
await b.close(); T.summary("B");
