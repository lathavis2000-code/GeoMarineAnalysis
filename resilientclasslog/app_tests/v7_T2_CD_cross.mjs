// T2 parts C + D: History + Insights invariants, and pairs History/Resilience, History/Forecast, Insights/Resilience, Insights/Forecast, in My data and in Demo (several seeds, sizes, worlds)
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";
const eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);

async function pairs(p, S, label, demo) {
  // gather the raw numbers each tab shows and check the pairwise invariants (independent of the oracle)
  const h = await T.readHistory(p), i = await T.readInsights(p, "all"), r = await T.readResil(p), f = await T.readFore(p);
  ok(h.total === i.sessions, `${label}: History total ${h.total} = Insights(all) sessions ${i.sessions}`);
  ok(h.total === r.total, `${label}: History total ${h.total} = Resilience lessons ${r.total}`);
  ok(h.total === f.total, `${label}: History total ${h.total} = Forecast lessons ${f.total}`);
  ok(i.sessions === r.total && i.sessions === f.total, `${label}: Insights = Resilience = Forecast`);
  ok(S.length === h.total, `${label}: source list length ${S.length} = History ${h.total}`);
  if (f.ll != null) { const exp = T.expForeWeeks(S); ok(f.ll === exp.ll, `${label}: Forecast logged-point lessons ${f.ll} vs ${exp.ll}`); ok(f.ll <= f.total, `${label}: logged points <= total`); }
  // Insights all-time 'any AI' = 1 - No AI share over ALL lessons; Resilience No-AI share is over the 8-week window
  const x = T.expInsights(S, "all", TODAY); ok(i.statAny === x.any, `${label}: Insights any-AI ${i.statAny} vs ${x.any}`);
  // Insights by-subject session counts add up to Insights sessions
  const sum = (i.subject || []).reduce((a, [t]) => a + +String((/\(([\d,]+) session/.exec(t) || [0, 0])[1]).replace(/,/g, ""), 0); ok(sum === i.sessions, `${label}: Insights subject sessions ${sum} = ${i.sessions}`);
  // Resilience window = History entries in the last 8 week-indices (test recomputation)
  const rx = T.expResil(S); ok(r.win === rx.win, `${label}: Resilience window ${r.win} vs History-derived ${rx.win}`);
  // headline numerator: History tags Students/Both within window
  if (rx.win >= 5 && !/No AI in/.test(r.head)) { const ten = Math.round(10 * rx.ai / rx.win) || 1; ok(new RegExp("AI in " + ten + " of 10").test(r.head), `${label}: headline ${r.head} vs ${rx.ai}/${rx.win}`); }
  // Forecast chart B logged row vs Resilience 'All' row (same 8-week window, same ratings)
  const bl = f.rowsB && f.rowsB[0], ra = r.seemed && r.seemed[0];
  if (bl && ra && !/Need/.test(bl[1]) && !/Need/.test(ra[2])) { const rp = [2, 3, 4].map(k => parseInt(ra[k].replace(/.*\((\d+)%\)/, "$1"))); const fp = [1, 2, 3].map(k => parseInt(bl[k])); ok(eq(rp, fp) && ra[1] === bl[4], `${label}: Forecast logged ratings ${bl} vs Resilience All ${ra}`); }
  // History newest date's week = Forecast Now (last logged row labelled Now)
  if (f.rows && f.rows.length) ok(f.rows.some(rw => rw[0] === "Now" && rw[1]), `${label}: Forecast has a Now point`);
  return { h, i, r, f };
}

/* ---------- C/D in My data ---------- */
for (const [name, today, ents] of [
  ["mine thin 3 weeks", TODAY, T.randomEntries(21, TODAY, 18)],
  ["mine 12 weeks", TODAY, T.randomEntries(22, TODAY, 90)],
  ["mine 30 weeks", TODAY, T.randomEntries(23, TODAY, 215)],
  ["mine one entry", TODAY, T.randomEntries(24, TODAY, 3).slice(0, 1)],
  ["mine stale 4 months old", TODAY, T.randomEntries(25, "2026-02-10", 90)],
]) {
  const o = await open(b, { today, store: T.docOf(ents) }); const p = o.page;
  await T.checkAll(p, ents, today, "CD " + name); await pairs(p, ents, "CD " + name, false);
  const f = await T.readFore(p); note(`${name}: ${ents.length} entries -> Forecast ${f.state}, Resilience ${(await T.readResil(p)).state}`);
  ok(o.errs.length === 0 && o.net.length === 0, `CD ${name} console/net ${o.errs}`); await o.ctx.close();
}

/* ---------- C/D in Demo: several seeds, sizes, worlds, via the real Setup form ---------- */
const real = T.randomEntries(31, TODAY, 100); real.forEach((e, i) => e.id = "real" + i);
const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; const s0 = await T.allStore(p);
const configs = [
  { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }, { classrooms: 6, weeks: 40, seed: 7051, world: "rising" }, { classrooms: 6, weeks: 40, seed: 7050, world: "falling" }, { classrooms: 6, weeks: 40, seed: 7050, world: "flat" },
  { classrooms: 1, weeks: 12, seed: 1, world: "rising" }, { classrooms: 2, weeks: 12, seed: 5, world: "falling" }, { classrooms: 3, weeks: 13, seed: 0, world: "flat" }, { classrooms: 12, weeks: 24, seed: 99, world: "rising" }, { classrooms: 13, weeks: 30, seed: 100, world: "falling" },
  { classrooms: 20, weeks: 40, seed: 3, world: "rising" }, { classrooms: 60, weeks: 24, seed: 11, world: "flat" }, { classrooms: 200, weeks: 60, seed: 400, world: "rising" }, { classrooms: 400, weeks: 60, seed: 4294967295, world: "falling" },
];
const seenHash = new Set(); let prevHash = null;
for (const c of configs) {
  const label = `CD demo ${c.classrooms}x${c.weeks} seed ${c.seed} ${c.world}`;
  const t0 = Date.now(); await T.gen(p, c); const ms = Date.now() - t0;
  const st = await T.dstats(p); ok(!!st && +st.classrooms === c.classrooms && +st.weeks === c.weeks && +st.seed === c.seed && st.world === c.world, `${label}: demoStats ${JSON.stringify(st && [st.classrooms, st.weeks, st.seed, st.world])}`);
  ok(await T.src(p) === "demo", `${label}: source is demo`);
  const S = await T.demoEntries(p); ok(+st.sessions === S.length, `${label}: demoStats sessions ${st.sessions} = entries ${S.length}`);
  ok(new Set(S.map(e => e.cname)).size === Math.min(c.classrooms, S.length ? 1e9 : 0) || new Set(S.map(e => e.cname)).size <= c.classrooms, `${label}: distinct classes <= ${c.classrooms}`);
  note(`${label}: ${S.length} sessions, ${new Set(S.map(e => e.cname)).size} distinct class names, generated in ${ms} ms`);
  seenHash.add(st.hash); 
  if (c.classrooms >= 200) { // heavy: spot-check fewer ranges
    await T.checkHistory(p, S, label, { demo: true }); await T.checkInsights(p, S, TODAY, label, ["7", "all"], { demo: true }); await T.checkResil(p, S, label, { demo: true }); await T.checkFore(p, S, label, { demo: true });
  } else await T.checkAll(p, S, TODAY, label, { demo: true });
  const pr = await pairs(p, S, label, true);
  ok(pr.i.sessions > 0, `${label}: Insights all > 0`);
  // demo says so, on History and Insights
  ok(/demo entries/.test(pr.h.line) && /Made up\. Not saved\./.test(pr.h.text) && pr.h.cards.every(c => c.tags.includes("Demo")), `${label}: History says demo ("${pr.h.line}")`);
  ok(pr.i.banner && /made-up/.test(pr.i.footer), `${label}: Insights says demo`);
  const i7 = await T.readInsights(p, "7"), i30 = await T.readInsights(p, "30"); ok(i7.sessions > 0 && i30.sessions >= i7.sessions, `${label}: Insights 7=${i7.sessions} 30=${i30.sessions} (demo is anchored to the present)`);
  await T.readInsights(p, "30");
  ok((await T.allStore(p)) === s0, `${label}: localStorage byte-identical (demo never persisted)`);
  const log = await T.readLog(p); ok(log.demoCard && !log.save && !log.use, `${label}: Log read-only in demo`);
}
ok(seenHash.size === configs.length, `different configs gave ${seenHash.size} different hashes of ${configs.length}`);
{ // class filter pair: Forecast class menu vs History counts
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const S = await T.demoEntries(p);
  await tab(p, "fore"); const f = await T.readFore(p); ok(f.menu.length === 7 && f.menu[0] === "all", `class menu has all + 6 (${f.menu.length})`);
  for (const cl of f.menu.slice(1, 4)) { await p.selectOption("#v6cls", cl); await p.waitForTimeout(60); const ff = await T.readFore(p); const exp = S.filter(e => e.cname === cl).length; ok(ff.total === exp, `Forecast class "${cl}": lessons ${ff.total} vs History count ${exp}`); }
  await p.selectOption("#v6cls", "all"); await T.gen(p, { classrooms: 20 }); const S2 = await T.demoEntries(p); await tab(p, "fore"); const f2 = await T.readFore(p); ok(f2.menu.length < 25 && f2.menu.some(x => /^(ELA|Math|Science|Social studies|World languages|Arts|CTE|Special ed|Other) (6-8|9-12)$/.test(x)), `20 classrooms: menu grouped (${f2.menu.length} items)`);
  const grp = f2.menu[1]; await p.selectOption("#v6cls", grp); await p.waitForTimeout(60); const ff = await T.readFore(p); ok(ff.total === S2.filter(e => e.subject + " " + e.band === grp).length, `Forecast group "${grp}" lessons ${ff.total}`);
}
/* source switch: demo <-> mine on every tab; real data again */
{
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const hash = (await T.dstats(p)).hash;
  for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) {
    await tab(p, t); await T.sourceSwitch(p, "mine"); ok(await T.src(p) === "mine", `switch to My data on ${t}`);
    if (t !== "setup") { const m = t === "log" ? null : null; }
    await T.checkAll(p, real, TODAY, `CD back to My data via ${t}`, { ranges: ["30", "all"] });
    ok((await T.allStore(p)) === s0, `switch via ${t}: storage unchanged`);
    await tab(p, t); await T.sourceSwitch(p, "demo"); ok(await T.src(p) === "demo", `switch to Demo on ${t}`);
    await tab(p, "setup"); ok((await T.dstats(p)).hash === hash, `switch via ${t}: same demo (no regeneration)`);
  }
  await tab(p, "history"); await T.sourceSwitch(p, "mine"); const lg = await T.readLog(p); ok(lg.chips.length === 4 && !lg.demoCard, "Log shows the real classes again " + JSON.stringify([lg.chips, lg.demoCard, lg.heading]));
}
ok(o.errs.length === 0, "CD console " + o.errs); ok(o.net.length === 0, "CD network"); await o.ctx.close();
await b.close(); T.summary("CD");
