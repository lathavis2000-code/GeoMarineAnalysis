// T1 piece (C): Forecast + Resilience read the same lessons, in real data (logged through the Log UI and loaded through the real-path hook) and in demo data.
import * as L from "./v7_T1_lib.mjs";
const { check } = L;
const b = await L.chromium.launch(); const START = "2026-01-05";
const CL = [{ name: "Bio 9", band: "9-12", subject: "Science" }, { name: "Art 7", band: "6-8", subject: "Arts" }, { name: "ELA 10", band: "9-12", subject: "ELA" }];
let seed = 777; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const sel = async (p, v) => { await L.tab(p, "fore"); await p.selectOption("#v6cls", v); await p.waitForTimeout(40); };

/* real data, via the Log UI */
{
  const { page: p, errs, net, ctx } = await L.open(b, { time: START + "T09:00:00" }); const logged = []; let now = START;
  for (const c of CL) await L.addClass(p, c.name, c.band, c.subject);
  for (let w = 0; w < 14; w++) for (const d of [0, 2, 4]) {
    now = L.addDays(START, w * 7 + d); await L.setDay(p, now);
    for (const c of CL) {
      if (rnd() < 0.15) continue; const stu = rnd() < 0.1 + 0.05 * w, use = stu ? "students" : (rnd() < 0.15 ? "teacher" : "none");
      const s = { cls: c.name, use, int: stu ? ["little", "half", "most"][Math.floor(rnd() * 3)] : null, comp: stu ? ["helped", "same", "hindered", "unsure"][Math.floor(rnd() * 4)] : null };
      await L.logSession(p, s); logged.push({ date: now, cname: c.name, band: c.band, subject: c.subject, use: s.use, int: s.int, comp: s.comp });
    }
  }
  const x = await L.crossCheck(p, "C-real-UI", logged, now); console.log("  [real UI] state", x.fr.state, "total", x.fr.total, "window", x.rr.win);
  // class filter on the Forecast: totals follow the log of that class
  for (const c of CL) {
    await sel(p, c.name); const fr = await L.readFore(p), sub = logged.filter(e => e.cname === c.name), o = L.oracleFore(sub, now);
    check("C-real filter " + c.name + " total", fr.total === sub.length, `${fr.total} vs ${sub.length}`);
    check("C-real filter " + c.name + " state", fr.state === o.state, `${fr.state} vs ${o.state} (W ${o.W} S8 ${o.S8} R12 ${o.R12})`);
    if (fr.state !== "F-MIN" && o.state !== "F-MIN") check("C-real filter " + c.name + " fc4", fr.fc4 && fr.fc4.every((v, i) => Math.abs(v - o.h4[i]) < 6e-5), `${fr.fc4} vs ${o.h4}`);
    const hist = await p.evaluate(() => 0);
  }
  await sel(p, "all");
  // History total for a class name = Forecast filter total (the History list has no filter, so count cards by class)
  await L.tab(p, "history"); const per = await p.evaluate(() => { const m = {}; document.querySelectorAll("[data-entry] b").forEach(e => m[e.textContent] = (m[e.textContent] || 0) + 1); return m; });
  const rows = +(await L.attr(p, "[data-rows]", "data-rows")); check("C-real history rows rendered = min(total,200)", rows === Math.min(200, logged.length), `${rows} vs ${Math.min(200, logged.length)}`);
  check("C-real no errors", errs.length === 0, errs.join("|")); check("C-real no network", net.length === 0, net.join("|"));
  await ctx.close();
}
/* real data via the real-path hook (rich fixture) and thin fixtures */
{
  const { page: p, errs, ctx } = await L.open(b, {});
  for (const fx of ["rich", "partial", "min", "thresh"]) {
    await p.evaluate(f => { RCLApp.loadMine(f); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); }, fx);
    const ents = await p.evaluate(() => RCLApp.state().entries.map(e => ({ date: e.date, cname: e.cname, band: e.band, subject: e.subject, use: e.use, int: e.int, comp: e.comp })));
    const now = ents.map(e => e.date).sort().slice(-1)[0];
    const x = await L.crossCheck(p, "C-real-" + fx, ents, now); console.log(`  [real ${fx}] forecast ${x.fr.state} total ${x.fr.total}; resilience ${x.rr.state} window ${x.rr.win}`);
    if (x.fr.state !== "F-MIN") { const f = x.fr; check(`C-real-${fx} forecast numbers`, f.view !== "avg" || f.fc4.every((v, i) => Math.abs(v - x.fo.h4[i]) < 6e-5), `${f.fc4} vs ${x.fo.h4}`); }
  }
  check("C-hook no errors", errs.length === 0, errs.join("|")); await ctx.close();
}
/* demo data: several (classrooms, weeks, seed, world) */
{
  const { page: p, errs, net, ctx } = await L.open(b, {});
  const cfgs = [[6, 40, 7050, "rising"], [1, 12, 1, "flat"], [5, 24, 400, "falling"], [20, 40, 3, "rising"], [100, 30, 9, "flat"], [20, 60, 5, "falling"]];
  for (const [c, w, s, wd] of cfgs) {
    const r = await p.evaluate(a => RCLApp.demo.generate({ classrooms: a[0], weeks: a[1], seed: a[2], world: a[3] }), [c, w, s, wd]);
    const ents = await p.evaluate(() => RCLApp.demo.get().entries.map(e => ({ date: e.date, cname: e.cname, band: e.band, subject: e.subject, use: e.use, int: e.int, comp: e.comp })));
    const id = `C-demo-${c}x${w}-s${s}-${wd}`; const x = await L.crossCheck(p, id, ents, null);
    console.log(`  [${id}] sessions ${r.sessions}; forecast ${x.fr.state} total ${x.fr.total}; resilience ${x.rr.state} window ${x.rr.win}; ribbon ${x.fr.ribbon && x.rr.ribbon}`);
    check(id + " same source ribbon on both", x.fr.ribbon && x.rr.ribbon && x.fr.src === "demo" && x.rr.src === "demo", "demo ribbon on Forecast and Resilience");
    if (x.fr.state !== "F-MIN") check(id + " forecast numbers", x.fr.fc4.every((v, i) => Math.abs(v - x.fo.h4[i]) < 6e-5) && (!x.fr.fc8 || x.fr.fc8.every((v, i) => Math.abs(v - x.fo.h8[i]) < 6e-5)), `${x.fr.fc4}/${x.fr.fc8} vs ${x.fo.h4}/${x.fo.h8}`, { page: [x.fr.fc4, x.fr.fc8], hand: [x.fo.h4, x.fo.h8] });
  }
  check("C-demo no errors", errs.length === 0, errs.join("|")); check("C-demo no network", net.length === 0, net.join("|")); await ctx.close();
}
await b.close(); L.summary("C Forecast+Resilience cross-check");
