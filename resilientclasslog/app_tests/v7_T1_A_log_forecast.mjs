// T1 piece (A): Log + Forecast with REAL data logged through the Log UI over simulated weeks (device clock moved with Playwright's fake clock).
// usage: node v7_T1_A_log_forecast.mjs [rising|falling|flat|sparse|all]
import * as L from "./v7_T1_lib.mjs";
const { check, near } = L;
const WHICH = process.argv[2] || "all";
const b = await L.chromium.launch();
const START = "2026-01-05";                                     // a Monday = week 0
const A = { name: "Bio 9", band: "9-12", subject: "Science" }, B = { name: "Art 7", band: "6-8", subject: "Arts" };
const day = (wk, d = 0) => L.addDays(START, wk * 7 + d);
const mk = (cls, use, int, comp) => ({ cls: cls.name, use, int: int || null, comp: comp || null });
const toEntry = (s, date) => { const c = s.cls === A.name ? A : B; return { date, cname: c.name, band: c.band, subject: c.subject, use: s.use, int: s.int, comp: s.comp }; };

/* ---------- compare one Forecast screen with the oracle ---------- */
async function compare(p, id, logged, nowIso, opt = {}) {
  await L.tab(p, "fore"); const fr = await L.readFore(p), o = L.oracleFore(logged, nowIso);
  check(id + " state", fr.state === o.state, `state ${fr.state} vs oracle ${o.state} (W ${o.W} S8 ${o.S8} R12 ${o.R12} fresh ${o.fresh})`, { fr: fr.state, o: o.state });
  check(id + " total", fr.total === o.M.list.length, `lessons total ${fr.total} vs ${o.M.list.length}`);
  const pg = Object.fromEntries(fr.prog.map(x => [x.key, x]));
  if (fr.state === "F-MIN") {
    check(id + " progress weeks", pg.weeks && pg.weeks.now === Math.min(o.W, 10), `weeks have ${pg.weeks && pg.weeks.now} vs ${o.W}`, { pg });
    check(id + " progress lessons", pg.lessons && pg.lessons.now === Math.min(o.S8, 15), `lessons last 8 weeks have ${pg.lessons && pg.lessons.now} vs ${o.S8}`, { pg });
    check(id + " progress ratings", pg.rated && pg.rated.now === Math.min(o.R12, 15), `ratings last 12 weeks have ${pg.rated && pg.rated.now} vs ${o.R12}`, { pg });
    check(id + " progress needs 10/15/15", pg.weeks.max === 10 && pg.lessons.max === 15 && pg.rated.max === 15, "frozen minimums shown", pg);
    check(id + " no forecast marks", fr.fc4 === null && !fr.hasRange, "no forecast drawn while the gate is closed");
  } else {
    check(id + " marks", fr.dots.length === o.logged.length && fr.loggedWeeks === o.logged.length, `logged points ${fr.dots.length}/${fr.loggedWeeks} vs ${o.logged.length}`);
    check(id + " logged lessons", fr.loggedLessons === o.logged.reduce((a, x) => a + x.n, 0), `data-logged-lessons ${fr.loggedLessons} vs ${o.logged.reduce((a, x) => a + x.n, 0)}`);
    const tips = o.logged.map(x => `${x.off === 0 ? "Now" : "Week " + x.off}: ${Math.round(100 * x.share)}% of ${x.n} lessons`);
    const got = fr.hits.filter(t => /^(Now|Week -?\d+):/.test(t));
    check(id + " point tips", JSON.stringify(got) === JSON.stringify(tips), "logged point tips (week, share, lessons) equal the log", { got, tips });
    if (fr.dots.length > 1) { const step = (fr.dots[fr.dots.length - 1].cx - fr.dots[0].cx) / (o.logged[o.logged.length - 1].off - o.logged[0].off); const badx = o.logged.filter((x, i) => Math.abs(fr.dots[i].cx - (fr.dots[fr.dots.length - 1].cx + (x.off - 0) * step)) > 0.8); check(id + " dot x positions follow the week offsets", badx.length === 0, "dots are spaced by their week numbers (gaps show)", badx.slice(0, 3)); }
    if (fr.yy) { const bad = o.logged.filter((x, i) => !fr.dots[i] || Math.abs(fr.dots[i].cy - (fr.yy.y0 - (fr.yy.y0 - fr.yy.y100) * x.share)) > 0.8); check(id + " dot heights", bad.length === 0, "every plotted dot sits at its logged share", bad.slice(0, 3)); }
    if (fr.view === "avg") {
      check(id + " recent avg q10/q50/q90 (h4)", fr.fc4 && fr.fc4.every((v, i) => near(v, o.h4[i], 6e-5)), `page ${fr.fc4} vs hand ${o.h4.map(v => v.toFixed(4))} (6 wk: ${o.recent.Y} of ${o.recent.N6}, block size ${o.recent.nExp})`, { page: fr.fc4, hand: o.h4, rec: o.recent });
      check(id + " real data has no 8-week block", fr.fc8 === null && fr.ha === "4", "real-data forecast is h4 only", { fc8: fr.fc8, ha: fr.ha });
      { const ys = fr.fline ? [...fr.fline.matchAll(/[ML]([\d.]+) ([\d.]+)/g)].map(m => m[2]) : []; check(id + " recent avg line is flat", ys.length >= 2 && ys.every(v => v === ys[0]), "registered line has one height", { d: fr.fline }); }
    }
    check(id + " tag", fr.tags.some(t => /experimental/i.test(t)) || fr.view === "trend", "Experimental tag on real forecast", fr.tags);
    if (fr.state === "F-PARTIAL") { check(id + " ratings waiting", pg.rated && pg.rated.now === Math.min(o.R12, 15), `ratings progress ${pg.rated && pg.rated.now} vs ${o.R12}`, pg); }
    if (fr.state === "F-RICH") {
      const lg = fr.seemTable && fr.seemTable[0], sum = o.c8[0] + o.c8[1] + o.c8[2];
      if (sum >= 8 && lg) { check(id + " ratings logged row", [0, 1, 2].every(j => near(parseInt(lg[1 + j]), Math.round(100 * o.c8[j] / sum), 1)) && +lg[4] === sum, `Logged row ${lg} vs counts ${o.c8}`, { lg, c8: o.c8 }); }
    }
  }
  return { fr, o };
}

/* ---------- the gate scenario (weeks 0..9, boundary by boundary) + world weeks 10..21 ---------- */
async function runWorld(world) {
  const { page: p, errs, net, ctx } = await L.open(b, { time: START + "T09:00:00" });
  const logged = []; let nowIso = START;
  const go = async (iso, sessions) => { nowIso = iso; await L.setDay(p, iso); for (const s of sessions) { await L.logSession(p, s); logged.push(toEntry(s, iso)); } };
  await L.addClass(p, A.name, A.band, A.subject); await L.addClass(p, B.name, B.band, B.subject);
  const id = (x) => `A-${world}-${x}`;
  // weeks 0..8
  const plan = [
    [mk(A, "students", "little", "helped")],
    [mk(A, "students", "little", "same")],
    [mk(A, "teacher"), mk(B, "students", "half", "helped")],
    [mk(A, "students", "little", "same"), mk(B, "students", "most", "hindered")],
    [mk(A, "students", "half", "helped"), mk(B, "none")],
    [mk(A, "students", "little", "unsure"), mk(B, "students", "half", "same")],
    [mk(A, "students", "little", "helped"), mk(B, "students", "most", "same")],
    [mk(A, "students", "half", "hindered"), mk(B, "students", "little", "helped")],
    [mk(A, "students", "little", "same")]
  ];
  for (let w = 0; w < plan.length; w++) {
    await go(day(w), plan[w]);
    if (w === 2 || w === 5) await compare(p, id("wk" + w), logged, nowIso);
  }
  let r = await compare(p, id("after wk8 (W=9)"), logged, nowIso);
  check(id("gate closed at 9 weeks"), r.fr.state === "F-MIN" && r.o.W === 9, `9 weeks of lessons keep the gate closed, state ${r.fr.state}`, { W: r.o.W });
  // week 9: three lessons, one at a time
  await go(day(9), [mk(A, "students", "half", "helped")]);
  r = await compare(p, id("wk9 l1 (W=10,S8=14)"), logged, nowIso);
  check(id("10 weeks but 14 lessons stays closed"), r.fr.state === "F-MIN" && r.o.W === 10 && r.o.S8 === 14, `W=10, S8=14 must stay closed; state ${r.fr.state}`, { o: [r.o.W, r.o.S8] });
  await go(day(9), [mk(B, "students", "little", "same")]);
  r = await compare(p, id("wk9 l2 (S8=15)"), logged, nowIso);
  check(id("opens exactly at 15 lessons"), r.o.S8 === 15 && r.fr.state === "F-PARTIAL", `S8=15, R12=14: AI-use chart opens, ratings wait; state ${r.fr.state}`, { o: [r.o.S8, r.o.R12] });
  await go(day(9, 1), [mk(A, "students", "most", "same")]);
  r = await compare(p, id("wk9 l3 (R12=15)"), logged, nowIso);
  check(id("opens exactly at 15 ratings"), r.o.R12 === 15 && r.fr.state === "F-RICH", `R12=15: both charts open; state ${r.fr.state}`, { o: [r.o.S8, r.o.R12] });
  // weeks 10..21, 4 lessons per week; k = number of student-AI lessons in the week
  const K = { rising: [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3], risingX: [0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 4, 4], falling: [3, 3, 3, 2, 2, 2, 1, 1, 1, 0, 0, 0], flat: [2, 1, 2, 3, 2, 2, 1, 2, 3, 2, 2, 2] }[world];
  const INTS = ["little", "half", "most"], COMPS = ["helped", "same", "hindered"]; let q = 0;
  const week4 = (k) => { const out = []; const slots = [[A, 0], [A, 1], [B, 0], [B, 1]]; slots.forEach(([c, dd], i) => { const stu = i < k; out.push([c, dd, stu ? mk(c, "students", INTS[q % 3], COMPS[(q++ + 1) % 3]) : mk(c, i % 2 ? "teacher" : "none")]); }); return out; };
  for (let i = 0; i < 12; i++) {
    const w = 10 + i, items = week4(K[i]);
    for (const dd of [0, 1]) await go(day(w, dd), items.filter(x => x[1] === dd).map(x => x[2]));
    if (i === 5 || i === 11) await compare(p, id("wk" + w), logged, nowIso);
  }
  // end state, tNow = week 21
  r = await compare(p, id("end"), logged, nowIso); const o = r.o;
  const fr = r.fr; check(id("state F-RICH at end"), fr.state === "F-RICH", `state ${fr.state}`);
  check(id("trend toggle shown (12 of 12 weeks)"), fr.trendBtn === "false" && o.trend.weeksLogged12 === 12, "toggle present, off by default", { btn: fr.trendBtn });
  check(id("Trend off after load"), fr.view === "avg", "default view is the registered Recent average");
  check(id("legend avg"), JSON.stringify(fr.legend) === JSON.stringify(["logged", "forecast", "range", "now"]), "legend marks of the Recent-average view", fr.legend);
  // ---- Trend view ----
  const avg4 = fr.fc4.slice(); await p.click("[data-a=trend]"); await p.waitForTimeout(40);
  const tv = await L.readFore(p), tr = o.trend;
  check(id("trend on"), tv.view === "trend" && tv.trendBtn === "true", "toggle switches the view", { view: tv.view });
  check(id("trend band = hand LinTrend12 (h4)"), tv.fc4 && tv.fc4.every((v, i) => near(v, tr.h4.band[i], 6e-5)), `page ${tv.fc4} vs hand ${tr.h4.band.map(v => v.toFixed(4))}`, { page: tv.fc4, hand: tr.h4.band });
  check(id("trend real data h4 only"), tv.fc8 === null, "no weeks 5-8 trend on real data", { fc8: tv.fc8 });
  const wk = (tv.useTable || []).filter(r => /^\+/.test(r[0])).map(r => parseInt(r[2]));
  check(id("trend weekly values"), wk.length === 4 && wk.every((v, i) => near(v, Math.round(100 * tr.h4.weekly[i]), 1)), `table ${wk} vs hand ${tr.h4.weekly.map(v => Math.round(100 * v))}`, { wk });
  if (tv.lineD && tv.yy) { const m = tv.lineD.match(/^M[\d.]+ ([\d.]+)/); const sh = (tv.yy.y0 - +m[1]) / (tv.yy.y0 - tv.yy.y100); check(id("trend line starts at the fitted value"), near(sh, 1 / (1 + Math.exp(-tr.b0)), 0.01), `start ${sh.toFixed(3)} vs ${(1 / (1 + Math.exp(-tr.b0))).toFixed(3)}`); }
  check(id("trend tag/legend"), tv.tags.some(t => /not tested/i.test(t)) && JSON.stringify(tv.legend) === JSON.stringify(["logged", "trend", "range", "now"]), "tag Not tested; legend Logged, Trend, Likely range, Now", { tags: tv.tags, legend: tv.legend });
  check(id("trend headline"), /trend/i.test(tv.h1), "headline names the trend", tv.h1);
  const tips = await p.evaluate(() => [...document.querySelectorAll("[data-chart=use] .vz-hit")].map(e => e.dataset.tip).join(" "));
  check(id("trend text honesty"), /A trend often does not continue/.test(tips) && /Not tested/.test(tips) && /Not a prediction of AI's effect/.test(tips) && !/\b(rise|rising|fall|falling|increase|decrease|predicts|will rise|will fall)\b/i.test(tips), "tap text keeps the caveats and no direction words", tips.slice(0, 300));
  const hd = await p.evaluate(() => document.querySelector("[data-chart=seem]").dataset.trendEffect); check(id("ratings unchanged by trend"), hd === "none", "ratings chart marked no trend effect", hd);
  const sameSeem = JSON.stringify(tv.seemTable) === JSON.stringify(fr.seemTable); check(id("ratings table identical in both views"), sameSeem, "ratings rows equal in both views");
  const slope = tr.b1, dq = tv.fc4[1] - avg4[1];
  console.log(`  [${world}] hand slope b1=${slope.toFixed(3)} trend q50 ${tv.fc4[1].toFixed(3)} avg q50 ${avg4[1].toFixed(3)} diff ${dq.toFixed(3)}; trend band width ${(tv.fc4[2] - tv.fc4[0]).toFixed(3)} vs avg ${(avg4[2] - avg4[0]).toFixed(3)}; weekly ${wk}`);
  if (world === "rising" || world === "risingX") check(id("rising: slope up, trend above average"), slope > 0 && wk[3] > wk[0] && dq > 0.03, `slope ${slope.toFixed(3)}, weekly ${wk}, diff ${dq.toFixed(3)}`, { wk, dq });
  if (world === "falling") check(id("falling: slope down, trend below average"), slope < 0 && wk[3] < wk[0] && dq < -0.03, `slope ${slope.toFixed(3)}, weekly ${wk}, diff ${dq.toFixed(3)}`, { wk, dq });
  if (world === "flat") check(id("flat: nearly horizontal"), Math.abs(wk[3] - wk[0]) <= 8 && Math.abs(dq) < 0.08, `weekly ${wk}, diff ${dq.toFixed(3)}`, { wk, dq });
  check(id("trend band not narrower"), tv.fc4[2] - tv.fc4[0] >= 0.9 * (avg4[2] - avg4[0]) - 1e-9, "trend band width >= 0.9 x registered width");
  await p.click("[data-a=trend]"); await p.waitForTimeout(30); const back = await L.readFore(p);
  check(id("toggle back restores registered numbers"), back.view === "avg" && JSON.stringify(back.fc4) === JSON.stringify(avg4), "numbers equal the original view", { back: back.fc4, avg4 });
  await L.tab(p, "log"); await L.tab(p, "fore"); const af = await L.readFore(p); check(id("trend choice survives tab switch only if on"), af.view === "avg", "view still avg after tab switch");

  /* ---------- add / edit / delete a session: Forecast must change at once ---------- */
  const v0 = await L.ver(p), before = await L.readFore(p);
  await L.setDay(p, day(21, 2)); nowIso = day(21, 2);
  const extra = mk(A, "students", "most", "hindered"); await L.logSession(p, extra); logged.push(toEntry(extra, nowIso));
  const v1 = await L.ver(p); check(id("data-ver bumps on save"), v1 > v0, `ver ${v0} -> ${v1}`);
  r = await compare(p, id("after add"), logged, nowIso);
  check(id("add: total +1, Now point recomputed"), r.fr.total === before.total + 1 && r.fr.loggedLessons === before.loggedLessons + 1, `total ${before.total}->${r.fr.total}; logged lessons ${before.loggedLessons}->${r.fr.loggedLessons}`);
  check(id("add: forecast numbers changed or equal oracle"), JSON.stringify(r.fr.fc4) !== JSON.stringify(before.fc4) || JSON.stringify(L.oracleFore(logged.slice(0, -1), nowIso).h4) === JSON.stringify(r.o.h4), "forecast reacts (or the added lesson cannot move the quantised band)", { before: before.fc4, after: r.fr.fc4 });
  // edit through History > Edit > Log form > Update
  await L.tab(p, "history"); await p.locator("[data-entry]").first().locator("[data-a=edit]").click(); await p.waitForTimeout(40);
  const logTxt = await L.text(p, "#app"); check(id("edit opens the Log form"), /Update entry/.test(logTxt), "edit form visible");
  await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(40);
  logged[logged.length - 1] = toEntry(mk(A, "none"), nowIso);
  r = await compare(p, id("after edit to No AI"), logged, nowIso);
  check(id("edit: total unchanged"), r.fr.total === before.total + 1, `total ${r.fr.total}`);
  // delete newest (two taps)
  await L.tab(p, "history"); const hv = await L.ver(p); const d1 = p.locator("[data-entry]").first().locator("[data-a=del]"); await d1.click(); const vm = await L.ver(p); await p.waitForTimeout(650); await d1.click(); await p.waitForTimeout(40);
  logged.pop(); check(id("delete arm does not bump ver"), vm === hv, `ver ${hv} -> ${vm} after first tap`); check(id("delete bumps ver"), (await L.ver(p)) > vm, "ver bumps on delete");
  r = await compare(p, id("after delete"), logged, nowIso);
  check(id("delete: back to original totals"), r.fr.total === before.total && r.fr.loggedLessons === before.loggedLessons && JSON.stringify(r.fr.fc4) === JSON.stringify(before.fc4), `total ${r.fr.total} vs ${before.total}; fc4 ${r.fr.fc4} vs ${before.fc4}`);

  /* ---------- freshness: gap of 1 week keeps it open, 2 weeks pauses; one lesson resumes ---------- */
  if (world === "rising") {
    await L.setDay(p, day(22, 1)); nowIso = day(22, 1);
    r = await compare(p, id("gap 1 week (Mon wk22)"), logged, nowIso); check(id("1 empty week still fresh"), r.fr.state === "F-RICH" && r.o.fresh, `state ${r.fr.state}`);
    console.log("  [rising] gap1 chart Now label week:", r.fr.hits.filter(t => /^Now/.test(t)), "oracle logged-now:", r.o.logged.slice(-1)[0].off, " forecast tNow week", r.o.tNow, "vs logged tNow", r.o.tLogged);
    await L.setDay(p, day(23, 0)); nowIso = day(23, 0);
    r = await compare(p, id("gap 2 weeks (wk23)"), logged, nowIso); check(id("2 empty weeks pause the forecast"), r.fr.state === "F-MIN" && !r.o.fresh, `state ${r.fr.state}`);
    check(id("stale message"), /Log a lesson this week or last week/.test(r.fr.progText || ""), "message names the fix", r.fr.progText);
    check(id("stale: Log a lesson button"), !!(await p.$("[data-chart=progress] [data-a=tab][data-v=log]")), "button to Log");
    const st = mk(A, "students", "half", "same"); await L.logSession(p, st); logged.push(toEntry(st, nowIso));
    r = await compare(p, id("resume after 1 lesson"), logged, nowIso); check(id("one lesson resumes"), r.fr.state === "F-RICH", `state ${r.fr.state}`);
    // Resilience of the same data (smoke): lessons total equals forecast total
    await L.tab(p, "resil"); const rs = await L.readRes(p); check(id("Resilience total equals Forecast total"), rs.total === r.fr.total, `${rs.total} vs ${r.fr.total}`);
  }
  check(id("no console errors"), errs.length === 0, errs.join("|")); check(id("no network"), net.length === 0, net.join("|"));
  await L.tab(p, "fore"); await p.screenshot({ path: `${L.SHOTS}/A_${world}_forecast_end.png` });
  await ctx.close();
}

/* ---------- sparse weeks: toggle absent below 8 of the last 12 weeks, present at exactly 8 ---------- */
async function runSparse() {
  const { page: p, errs, ctx } = await L.open(b, { time: START + "T09:00:00" });
  const logged = []; let nowIso = START; const id = x => "A-sparse-" + x;
  await L.addClass(p, A.name, A.band, A.subject); await L.addClass(p, B.name, B.band, B.subject);
  const INTS = ["little", "half", "most"], COMPS = ["helped", "same", "hindered"]; let q = 0;
  const back = async () => { nowIso = day(22, 1); await L.setDay(p, nowIso); };          // the app has no date picker: after back-dating a session the device date goes back to "now"
  const logWeek = async (w) => {
    for (const dd of [0, 1]) { nowIso = day(w, dd); await L.setDay(p, nowIso); for (const c of [A, B]) { const stu = (q++ % 2) === 0; const s = stu ? mk(c, "students", INTS[q % 3], COMPS[q % 3]) : mk(c, "none"); await L.logSession(p, s); logged.push(toEntry(s, nowIso)); } }
  };
  for (let w = 0; w <= 22; w += 2) await logWeek(w);                          // 12 logged weeks, every second week
  let r = await compare(p, id("12 logged weeks, 6 in the last 12"), logged, nowIso);
  check(id("gate open"), r.fr.state === "F-RICH" || r.fr.state === "F-PARTIAL", `state ${r.fr.state}`, { o: [r.o.W, r.o.S8, r.o.R12] });
  check(id("toggle hidden with 6 of 12 weeks"), r.fr.trendBtn === null && r.o.trend.weeksLogged12 === 6, `weeks in window ${r.o.trend.weeksLogged12}, button ${r.fr.trendBtn}`);
  await logWeek(21); await back(); r = await compare(p, id("7 of 12"), logged, nowIso);
  check(id("toggle hidden with 7 of 12 weeks"), r.fr.trendBtn === null && r.o.trend.weeksLogged12 === 7, `weeks ${r.o.trend.weeksLogged12}, button ${r.fr.trendBtn}`);
  // last logged week is 21 -> next calendar week keeps tNow at 21
  await logWeek(19); await back(); r = await compare(p, id("8 of 12"), logged, nowIso);
  check(id("toggle shown at exactly 8 of 12 weeks"), r.fr.trendBtn !== null && r.o.trend.weeksLogged12 === 8, `weeks ${r.o.trend.weeksLogged12}, button ${r.fr.trendBtn}`);
  await logWeek(17); await back();
  r = await compare(p, id("9 of 12"), logged, nowIso);
  check(id("toggle shown with >= 8 of 12 weeks"), r.fr.trendBtn !== null && r.o.trend.weeksLogged12 >= 8, `weeks ${r.o.trend.weeksLogged12}, button ${r.fr.trendBtn}`);
  check(id("no console errors"), errs.length === 0, errs.join("|")); await ctx.close();
}

if (WHICH === "all" || WHICH === "rising") await runWorld("rising");
if (WHICH === "all" || WHICH === "risingX") await runWorld("risingX");
if (WHICH === "all" || WHICH === "falling") await runWorld("falling");
if (WHICH === "all" || WHICH === "flat") await runWorld("flat");
if (WHICH === "all" || WHICH === "sparse") await runSparse();
await b.close();
const s = L.summary("A Log+Forecast"); process.exit(0);
