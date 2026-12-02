// T1 piece (B): Log + Resilience with REAL data logged through the Log UI. Every number on the Resilience screen is recomputed from the list of sessions that were logged.
// usage: node v7_T1_B_log_resilience.mjs
import * as L from "./v7_T1_lib.mjs";
const { check, near } = L;
const b = await L.chromium.launch();
const START = "2026-01-05";
const CL = { S9: { name: "Sci Nine", band: "9-12", subject: "Science" }, S7: { name: "Sci Seven", band: "6-8", subject: "Science" }, AR: { name: "Art Seven", band: "6-8", subject: "Arts" }, EL: { name: "ELA Nine", band: "9-12", subject: "ELA" }, MA: { name: "Math Seven", band: "6-8", subject: "Math" } };
const toEntry = (s, date) => { const c = Object.values(CL).find(x => x.name === s.cls); return { date, cname: c.name, band: c.band, subject: c.subject, use: s.use, int: s.int || null, comp: s.comp || null }; };
let seed = 12345; const rnd = () => (seed = (seed * 1664525 + 1013904223) >>> 0) / 4294967296;
const pick = a => a[Math.floor(rnd() * a.length)];
const pct = (c, n) => Math.round(100 * c / n);
const numOf = s => parseInt(String(s).replace(/[^\d-]/g, ""), 10);

/* ---------- compare the whole Resilience screen with the oracle ---------- */
async function compareRes(p, id, logged) {
  await L.tab(p, "resil"); const r = await L.readRes(p), o = L.oracleResil(logged);
  check(id + " total", r.total === o.total, `lessons total ${r.total} vs ${o.total}`);
  check(id + " window", r.win === o.N, `lessons in the 8-week window ${r.win} vs ${o.N}`);
  if (o.N < 5) {
    check(id + " state R-EMPTY", r.state === "R-EMPTY", `state ${r.state}, window ${o.N}`);
    const pgs = await p.evaluate(() => [...document.querySelectorAll("[data-chart=empty] .pg")].map(e => ({ now: +e.getAttribute("aria-valuenow"), max: +e.getAttribute("aria-valuemax"), text: e.getAttribute("aria-valuetext") })));
    check(id + " empty progress", pgs[0] && pgs[0].now === o.N && pgs[0].max === 5 && (o.N === 0 ? /^5 more lessons$/ : new RegExp("^" + (5 - o.N) + " more lessons?$")).test(pgs[0].text), `progress ${JSON.stringify(pgs)} for ${o.N} lessons`, pgs);
    return { r, o };
  }
  check(id + " state R-RICH", r.state === "R-RICH", `state ${r.state}`);
  check(id + " headline", r.h1 === o.headline, `headline "${r.h1}" vs "${o.headline}" (${o.ai} of ${o.N})`);
  const [tLv, tSj, tEf, tSg] = r.tables;
  // levels
  const expLv = [["No AI", o.cnt.u0], ["Teacher", o.cnt.ut], ["A little", o.cnt.u1], ["Half", o.cnt.u2], ["Most", o.cnt.u3]]; if (o.cnt.ux) expLv.push(["Unknown", o.cnt.ux]);
  const gotLv = tLv.rows.map(x => [x[0], numOf(x[1]), numOf(x[2])]);
  check(id + " levels table rows", expLv.every((e, i) => gotLv[i] && gotLv[i][0] === e[0] && gotLv[i][1] === e[1] && gotLv[i][2] === pct(e[1], o.N)), `levels ${JSON.stringify(gotLv)} vs ${JSON.stringify(expLv)}`, { gotLv, expLv });
  check(id + " levels table: no duplicate row", gotLv.length === expLv.length, `rows ${gotLv.length} vs ${expLv.length} (Unknown listed twice?)`, gotLv);
  check(id + " levels counts add up", expLv.reduce((a, x) => a + x[1], 0) === o.N, "oracle sums to window");
  const lvPct = r.svgText.levels.filter(t => /^\d+%$/.test(t)).map(numOf);
  check(id + " levels visible percents", JSON.stringify(lvPct) === JSON.stringify(expLv.map(e => pct(e[1], o.N))), `bars ${lvPct} vs ${expLv.map(e => pct(e[1], o.N))}`);
  const rects = (await L.readSvgRects(p, "levels")).filter(x => /^k-u[0-3t]$/.test(x.cls)); const scale = 298;
  { const ks = ["u0", "ut", "u1", "u2", "u3"].filter(k => o.cnt[k] > 0); check(id + " levels bar widths", rects.length === ks.length && ks.every((k, i) => near(rects[i].w, scale * o.cnt[k] / o.N, 0.6)), `widths ${rects.map(x => x.w)} vs ${ks.map(k => (scale * o.cnt[k] / o.N).toFixed(1))}`); }
  // subjects
  const exSj = o.subjects.slice().sort((a, c) => c.n - a.n || (a.name < c.name ? -1 : 1));
  const gotSj = Object.fromEntries(tSj.rows.map(x => [x[0], x.slice(1)]));
  check(id + " subjects table", exSj.length === tSj.rows.length && exSj.every(s => { const g = gotSj[s.name]; return g && +g[0] === s.n && +g[1] === s.k && (s.need ? g[2] === `Need ${s.need} more lesson${s.need === 1 ? "" : "s"}` : numOf(g[2]) === pct(s.k, s.n)); }), `subjects ${JSON.stringify(tSj.rows)} vs ${JSON.stringify(exSj)}`, { got: tSj.rows, exp: exSj });
  check(id + " subjects: 'Need N' exact (N = 5 - lessons)", exSj.filter(s => s.need).every(s => gotSj[s.name] && gotSj[s.name][2] === `Need ${5 - s.n} more lesson${5 - s.n === 1 ? "" : "s"}`) && exSj.filter(s => !s.need).every(s => !/Need/.test(gotSj[s.name][2])), "thresholds at 5 lessons");
  const sjTxt = r.svgText.subjects; const drawn = exSj.slice(0, 5);
  check(id + " subjects bars", drawn.every(s => s.need ? sjTxt.includes("Need " + s.need) : sjTxt.includes(s.name) && sjTxt.includes(pct(s.k, s.n) + "%")), `drawn texts ${sjTxt.join("|")} vs ${drawn.map(s => s.name + ":" + (s.need ? "Need " + s.need : pct(s.k, s.n) + "%")).join(",")}`);
  const sjRects = (await L.readSvgRects(p, "subjects")).filter(x => /^k-sj-/.test(x.cls || "") && x.w > 0 && x.y !== undefined);
  const wanted = drawn.filter(s => !s.need).map(s => scale * s.share); const gotW = sjRects.map(x => x.w).filter(w => w > 0);
  check(id + " subjects bar widths", wanted.every(w => gotW.some(g => near(g, w, 0.6))), `widths ${gotW} vs ${wanted.map(w => w.toFixed(1))}`);
  // how it seemed
  const exEf = o.eff;
  check(id + " effect table", exEf.every((e, i) => { const g = tEf.rows[i]; if (!g || g[0] !== e.label || +g[1] !== e.n) return false; if (e.need) return g[2] === `Need ${e.need} more lesson${e.need === 1 ? "" : "s"}`; return [0, 1, 2].every(j => numOf(g[2 + j].split(" ")[0]) === e.c[j] && near(numOf(g[2 + j].split("(")[1]), pct(e.c[j], e.n), 1)); }), `effect ${JSON.stringify(tEf.rows)} vs ${JSON.stringify(exEf)}`, { got: tEf.rows, exp: exEf });
  const segs = r.svgText.seemed.filter(t => /^\d+%$/.test(t) || /^Need \d+$/.test(t));
  for (const e of exEf) if (e.need) check(id + ` effect row ${e.label}: Need ${e.need}`, r.svgText.seemed.includes("Need " + e.need), `bar text for ${e.label}`, r.svgText.seemed);
  // subject x grade
  const exSg = o.groups; const gotSg = tSg ? tSg.rows : [];
  check(id + " subject-grade table", exSg.length === gotSg.length && exSg.every(g => { const row = gotSg.find(x => x[0] === g.subject && x[1] === g.band); if (!row || +row[2] !== g.n) return false; if (g.need) return row[3] === `Need ${g.need} more lesson${g.need === 1 ? "" : "s"}`; return [0, 1, 2].every(j => numOf(row[3 + j].split(" ")[0]) === g.c[j]); }), `groups ${JSON.stringify(gotSg)} vs ${JSON.stringify(exSg)}`, { got: gotSg, exp: exSg });
  return { r, o };
}

/* ---------- Scenario 1: ramp. After EVERY saved session the whole screen is recomputed (thresholds are crossed one lesson at a time) ---------- */
async function ramp() {
  const { page: p, errs, net, ctx } = await L.open(b, { time: START + "T09:00:00" }); const logged = [];
  for (const c of [CL.S9, CL.AR, CL.MA]) await L.addClass(p, c.name, c.band, c.subject);
  const USE = ["students", "students", "none", "teacher", "both"], INT = ["little", "half", "most"], COMP = ["helped", "same", "hindered", "unsure", null];
  let fails0 = L.R.fail;
  await compareRes(p, "B-ramp-0", logged);
  for (let i = 0; i < 46; i++) {
    const cls = i >= 8 && i % 6 === 0 ? CL.MA : (i % 3 === 0 ? CL.AR : CL.S9), use = USE[i % 5];
    const stu = use === "students" || use === "both", s = { cls: cls.name, use, int: stu ? INT[(i >> 1) % 3] : null, comp: stu ? COMP[(i >> 1) % 5] : null };
    const iso = L.addDays(START, i); await L.setDay(p, iso); await L.logSession(p, s); logged.push(toEntry(s, iso));
    await compareRes(p, `B-ramp-${i + 1}`, logged);
  }
  // crossing points reported for the record
  const o = L.oracleResil(logged); console.log("  [ramp] final window", o.N, "subjects", o.subjects.map(s => `${s.name}:${s.n}`).join(","), "eff", o.eff.map(e => `${e.label}:${e.n}`).join(","));
  check("B-ramp no console errors", errs.length === 0, errs.join("|")); check("B-ramp no network", net.length === 0, net.join("|"));
  await p.screenshot({ path: `${L.SHOTS}/B_ramp_resilience.png`, fullPage: true });
  console.log("  [ramp] failures in ramp:", L.R.fail - fails0); await ctx.close();
}

/* ---------- Scenario 2: 12 realistic weeks, older weeks fall out of the 8-week window; add / edit / delete ---------- */
async function weeks() {
  const { page: p, errs, net, ctx } = await L.open(b, { time: START + "T09:00:00" }); const logged = []; let now = START;
  for (const c of Object.values(CL)) await L.addClass(p, c.name, c.band, c.subject);
  const classes = Object.values(CL);
  for (let w = 0; w < 12; w++) {
    for (let d = 0; d < 5; d++) {
      const iso = L.addDays(START, w * 7 + d); now = iso; await L.setDay(p, iso);
      for (const c of classes) {
        if (rnd() > 0.55) continue;
        const pAI = 0.15 + 0.05 * w, r = rnd(), stu = r < pAI, use = stu ? (rnd() < 0.3 ? "both" : "students") : (rnd() < 0.2 ? "teacher" : "none");
        const s = { cls: c.name, use, int: stu ? pick(["little", "half", "most", null]) : null, comp: stu ? pick(["helped", "same", "hindered", "unsure", null, "helped", "same"]) : null, flag: use !== "none" && rnd() < 0.15 ? pick(["good", "concern"]) : null };
        if (s.flag) s.note = "note " + w;
        await L.logSession(p, s); logged.push(toEntry(s, iso));
      }
    }
    if (w === 0 || w === 3 || w === 7 || w === 11) {
      const { r, o } = await compareRes(p, `B-wk${w + 1}`, logged);
      console.log(`  [weeks] after week ${w + 1}: total ${o.total}, window ${o.N}, headline ${r.h1}, state ${r.state}`);
      if (w === 11) check("B window excludes older weeks", o.total > o.N, `total ${o.total} > window ${o.N}`);
    }
  }
  // total versus History and Insights
  await L.tab(p, "history"); const ht = +(await L.attr(p, "[data-total]", "data-total")); check("B history total = logged", ht === logged.length, `${ht} vs ${logged.length}`);
  await L.tab(p, "resil"); const v0 = await L.ver(p), res0 = await L.readRes(p);
  // add
  await L.setDay(p, L.addDays(START, 12 * 7)); now = L.addDays(START, 12 * 7);
  const add = { cls: CL.EL.name, use: "students", int: "most", comp: "hindered" }; await L.logSession(p, add); logged.push(toEntry(add, now));
  check("B ver bumps on save", (await L.ver(p)) > v0, "data-ver increased");
  let c = await compareRes(p, "B-after-add", logged); check("B add: lessons total +1", c.r.total === res0.total + 1, `${res0.total} -> ${c.r.total}`);
  // another new-week add moves the window (older week drops out)
  await L.setDay(p, L.addDays(START, 13 * 7)); now = L.addDays(START, 13 * 7);
  const add2 = { cls: CL.AR.name, use: "none" }; await L.logSession(p, add2); logged.push(toEntry(add2, now)); await compareRes(p, "B-after-add-new-week", logged);
  // edit the newest entry in History: No AI -> students, most, helped
  await L.tab(p, "history"); await p.locator("[data-entry]").first().locator("[data-a=edit]").click(); await p.waitForTimeout(30);
  await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=int][data-v=most]"); await p.click("[data-a=comp][data-v=helped]"); await p.click("[data-a=save]"); await p.waitForTimeout(40);
  logged[logged.length - 1] = toEntry({ cls: CL.AR.name, use: "students", int: "most", comp: "helped" }, now);
  c = await compareRes(p, "B-after-edit", logged);
  // delete two entries
  for (let k = 0; k < 2; k++) { await L.tab(p, "history"); const btn = p.locator("[data-entry]").first().locator("[data-a=del]"); await btn.click(); await p.waitForTimeout(650); await btn.click(); await p.waitForTimeout(30); logged.pop(); await compareRes(p, "B-after-delete-" + (k + 1), logged); }
  // Insights range 'all' sessions = lessons total
  await L.tab(p, "insights"); await p.click("[data-a=range][data-v=all]"); const ins = +(await L.attr(p, "[data-sessions]", "data-sessions")); check("B insights all = logged", ins === logged.length, `${ins} vs ${logged.length}`);
  // a student-AI lesson with 'Can't tell' must not count as rated; and teacher-only with a rating attempt is dropped
  await L.tab(p, "resil"); await p.screenshot({ path: `${L.SHOTS}/B_weeks_resilience_1280.png`, fullPage: true });
  check("B weeks no console errors", errs.length === 0, errs.join("|")); check("B weeks no network", net.length === 0, net.join("|"));
  await ctx.close();
}

await ramp(); await weeks();
await b.close(); L.summary("B Log+Resilience");
