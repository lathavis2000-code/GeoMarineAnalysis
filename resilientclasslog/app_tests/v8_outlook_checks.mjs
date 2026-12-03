// v8 outlook acceptance checks (docs/40 section 10: A2-A10, A12-A16, A19, A20). Playwright, headless, no network.
// Uses the #rcltest hooks for speed (RCLApp.demo.generate, RCLApp.outlook.*); plan changes go through the real selects.
// Prints numbers; thresholds marked [design] are the designer's, reported as they come out.
// Fix round 1 (docs/40 section 12, docs/41): data-yK = L50,L10,L90,F50,F10,F90,pL,pF,pTip,pOn,R50,R10,R90 (Goal 2 is now Learning without AI, F; retention R is appended).
// A8: the pooled beta test (A8a) and gamma sign (A8b) are checks; the precision-weighted mean, per-class coverage and the pooled-g band (A8c) are report-only lines;
// A8d and A9 are removed; A8-SBC (simulation-based calibration) is added. A16 is split: full parity on the flat and falling worlds, and use/date/sid + AI-use forecast parity on the rising world (its heavy share changed on purpose).
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const V8 = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html") + "#rcltest";
const V7 = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
let fails = 0, passes = 0; const out = [];
function ok(c, m) { if (c) passes++; else { fails++; console.log("FAIL:", m); } }
function note(m) { out.push(m); console.log(m); }
const b = await chromium.launch();
async function open(app) {
  const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage(); const errs = [];
  p.on("console", m => { if (m.type() === "error" || m.type() === "warning") errs.push(m.text()); }); p.on("pageerror", e => errs.push("PAGEERR " + e));
  await p.goto(app); await p.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length); return { p, errs };
}
const { p, errs } = await open(V8);
const idle = () => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 120000 });
const tab = async t => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(); await p.waitForTimeout(40); };
const ol = () => p.evaluate(() => { const e = document.getElementById("outlook"); return e ? { ...e.dataset } : null; });
const y = (o, k) => (o["y" + k] || "").split(",").map(Number);
const gen = async (q) => { await p.evaluate(q => RCLApp.demo.generate(q), q); await tab("fore"); };
const sel = async (id, v) => { await p.selectOption("#" + id, v); await p.waitForTimeout(30); return ol(); };

// ---- A2: every select value and toggle changes the plan key and Year 10; going back restores it exactly
await gen({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" });
const base = await ol(); let a2 = 0, a2n = 0;
for (const id of ["everyday", "quiz", "project", "homework", "collab"]) for (const v of ["none", "teacher", "light", "half", "heavy"]) {
  const o = await sel("ol-" + id, v); a2n++;
  const ch = o.olPlan !== base.olPlan && (y(o, 10)[0] !== y(base, 10)[0] || y(o, 10)[3] !== y(base, 10)[3]);
  if (ch) a2++; else note(`A2 no change for ${id}=${v}`);
  const back = await sel("ol-" + id, "logged"); ok(back.y10 === base.y10, `A2 restore ${id}=${v}`);
}
for (const v of ["found", "redesign"]) { await p.click(`[data-a=olt][data-v=${v}]`); const o = await ol(); a2n++; if (o.y10 !== base.y10 && o.olPlan !== base.olPlan) a2++; else note("A2 no change for toggle " + v); await p.click(`[data-a=olt][data-v=${v}]`); ok((await ol()).y10 === base.y10, "A2 toggle restore " + v); }
note(`A2: ${a2} of ${a2n} plan changes moved L50 or R50 at Year 10`); ok(a2 === a2n, "A2 all plan changes move the outlook");

// ---- A3 direction checks (default demo, class chosen by default)
note(`default outlook class ${base.olClass}, recent heavy share H ${base.olH}, Y10 L50 ${y(base, 10)[0]} F50 ${y(base, 10)[3]} R50 ${y(base, 10)[10]} pTip ${y(base, 10)[8]} pOn ${y(base, 10)[9]}`);
let o1 = await sel("ol-homework", "heavy"), o0 = await sel("ol-homework", "none"); await sel("ol-homework", "logged");
note(`A3 homework heavy L50 Y10 ${y(o1, 10)[0]} vs none ${y(o0, 10)[0]} (report: since fix round 1 heavy graded work also raises the heavy share, so L no longer isolates the planted +10); F50 ${y(o1, 10)[3]} vs ${y(o0, 10)[3]}`);
/* F moves only through the heavy share H (and the drag); when H does not rise (here the everyday share is already larger), the only change is the wider AI-free noise term 2 (1 - phi) z3, which moves the median by a few hundredths */
ok(y(o1, 10)[3] <= y(o0, 10)[3] + 0.25, "A3 [fix round 1] homework heavy: Learning without AI not above homework none (0.25 tolerance for the noise term)");
o1 = await sel("ol-everyday", "heavy"); o0 = await sel("ol-everyday", "none");
note(`A3 everyday heavy F50 Y10 ${y(o1, 10)[3]} vs none ${y(o0, 10)[3]}`); ok(y(o1, 10)[3] < y(o0, 10)[3], "A3 everyday heavy F < none");
for (const id of ["quiz", "project", "homework", "collab"]) await sel("ol-" + id, "none");
const allNone = await ol(); const r100 = [1, 2, 3, 4, 5, 6, 7, 8, 9, 10].every(k => y(allNone, k)[10] === 100 && y(allNone, k)[0] === y(allNone, k)[3]);
note(`A3 all-none R50 years 1-10: ${[1, 2, 3, 4, 5, 6, 7, 8, 9, 10].map(k => y(allNone, k)[10]).join(" ")} (Now: ${y(allNone, 0)[10]})`); ok(r100, "A3 all-none R50 = 100 and L = F for years 1 to 10");
// fix round 1 (docs/43 finding 3): heavy student AI on graded work with everyday "As logged" must not read as more learning without AI
await p.click("[data-a=olreset]"); await p.waitForTimeout(30);
for (const id of ["quiz", "project", "homework", "collab"]) await sel("ol-" + id, "heavy");
const tHeavy = await ol(); for (const id of ["quiz", "project", "homework", "collab"]) await sel("ol-" + id, "none"); const tNone = await ol();
note(`B tasks all heavy (everyday as logged): H ${tHeavy.olH} F50 Y10 ${y(tHeavy, 10)[3]} L50 ${y(tHeavy, 10)[0]} pTip ${y(tHeavy, 10)[8]}; tasks all none: H ${tNone.olH} F50 ${y(tNone, 10)[3]} L50 ${y(tNone, 10)[0]}`);
ok(+tHeavy.olH > +tNone.olH && y(tHeavy, 10)[3] < y(tNone, 10)[3], "B heavy graded work raises the heavy share and lowers Learning without AI");
// Goal 1 card says AI-assisted scores are counted as logged
ok(/counted as logged/.test(await p.textContent("#outlook [data-chart=ol-learn]")), "B Learning card says scores from AI work are counted as logged");
await p.click("[data-a=olreset]"); await p.waitForTimeout(30); ok((await ol()).y10 === base.y10, "Reset plan restores");

// ---- A4 redesigned assessments
const off = await ol(); await p.click("[data-a=olt][data-v=redesign]"); const on = await ol(); await p.click("[data-a=olt][data-v=redesign]");
note(`A4 redesign Y10 pTip ${y(off, 10)[8]} -> ${y(on, 10)[8]}, F50 ${y(off, 10)[3]} -> ${y(on, 10)[3]}`);
ok(y(on, 10)[8] <= y(off, 10)[8] && y(on, 10)[3] >= y(off, 10)[3], "A4 redesign: pTip not up, F50 not down");
// a plan with tipping risk: everyday heavy + all heavy
for (const id of ["everyday", "quiz", "project", "homework", "collab"]) await sel("ol-" + id, "heavy");
const hv = await ol(); await p.click("[data-a=olt][data-v=redesign]"); const hvr = await ol(); await p.click("[data-a=olreset]");
note(`A4b all heavy Y10: L50 ${y(hv, 10)[0]} F50 ${y(hv, 10)[3]} R50 ${y(hv, 10)[10]} pTip ${y(hv, 10)[8]} pOn ${y(hv, 10)[9]}; + redesign F50 ${y(hvr, 10)[3]} R50 ${y(hvr, 10)[10]} pTip ${y(hvr, 10)[8]}`);
ok(y(hvr, 10)[8] <= y(hv, 10)[8] && y(hvr, 10)[3] >= y(hv, 10)[3], "A4b redesign under all-heavy");

// ---- A5 band widens
for (const seed of [7050, 11, 222, 3333]) {
  await gen({ classrooms: 6, weeks: 60, seed, world: "rising" }); const o = await ol();
  if (o.outlookState !== "OL-READY") { note(`A5 seed ${seed}: ${o.outlookState}`); ok(false, "A5 ready " + seed); continue; }
  const w1 = y(o, 1)[2] - y(o, 1)[1], w10 = y(o, 10)[2] - y(o, 10)[1]; note(`A5 seed ${seed} class ${o.olClass}: L band Y1 ${w1.toFixed(2)} Y10 ${w10.toFixed(2)}`); ok(w10 > w1, "A5 widens " + seed);
}

// ---- A6 seed, world, classrooms (class dm0 picked in the select)
const y10For = async q => { await gen(q); await sel("olcls", "dm0"); return (await ol()).y10; };
const s50 = await y10For({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }), s51 = await y10For({ classrooms: 6, weeks: 60, seed: 7051, world: "rising" });
ok(s50 !== s51, "A6 seeds differ");
const wf = await y10For({ classrooms: 6, weeks: 60, seed: 7050, world: "flat" }), wd = await y10For({ classrooms: 6, weeks: 60, seed: 7050, world: "falling" });
ok(new Set([s50, wf, wd]).size === 3, "A6 three worlds differ");
const c12 = await y10For({ classrooms: 12, weeks: 60, seed: 7050, world: "rising" }); ok(c12 === s50, "A6 prefix: dm0 same with 12 classrooms");
note(`A6 dm0 y10 rising ${s50} | flat ${wf} | falling ${wd}`);

// ---- A7 determinism across a reload
await gen({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); const d1 = await ol();
await p.reload(); await p.waitForFunction(() => window.RCLApp); await gen({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); const d2 = await ol();
ok([0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10].every(k => d1["y" + k] === d2["y" + k]), "A7 identical after reload");

// ---- A8 recovery: 50 classrooms, 60 weeks, rising, several seeds
for (const seed of [7050, 7051, 7052, 1, 42]) {
  await p.evaluate(s => RCLApp.demo.generate({ classrooms: 50, weeks: 60, seed: s, world: "rising" }), seed);
  const r = await p.evaluate(() => { const fs = RCLApp.outlook.fitAll(50), T = RCLApp.demo.get().outcome; let sw = 0, sm = 0, neg = 0, cov = 0, ready = 0; const z = 1.2815515655446004;
    fs.forEach(f => { const w = 1 / (f.sd[13] * f.sd[13]); sw += w; sm += w * f.m[13]; if (f.m[17] < 0) neg++; if (Math.abs(f.m[17] - T.gamma) <= z * f.sd[17]) cov++; const g = f.gate; if (g.span >= 26 && g.weeks >= 20 && g.results >= 12 && g.types >= 3 && g.free >= 3) ready++; });
    const gm = fs.map(f => f.m[17]).sort((a, b) => a - b);
    /* pooled (likelihood-combined) estimate: each classroom's posterior precision minus the prior's, so the prior is counted once, not 50 times (docs/40 section 12) */
    const pool = (k, p0) => { let num = 0, den = 0; fs.forEach(f => { const P = 1 / (f.sd[k] * f.sd[k]); num += P * f.m[k]; den += P - p0; }); return { m: num / den, sd: Math.sqrt(1 / den) }; };
    const pb = pool(13, 1 / 36), pg = pool(17, 1 / 225);
    return { n: fs.length, bhw: sm / sw, neg, cov, gamma: T.gamma, gmed: gm[gm.length >> 1], ready, res: Math.round(fs.reduce((a, f) => a + f.n, 0) / fs.length), pb, pg }; });
  note(`A8 seed ${seed}: planted g ${r.gamma.toFixed(1)}, median found g ${r.gmed.toFixed(1)}; beta_hw_P3 pw-mean ${r.bhw.toFixed(2)} (planted 10); g<0 in ${r.neg}/${r.n}; g in 80% range ${r.cov}/${r.n}; ready ${r.ready}/${r.n}; mean results/class ${r.res}`);
  note(`   pooled: beta_hw_P3 ${r.pb.m.toFixed(2)} (sd ${r.pb.sd.toFixed(2)}), g ${r.pg.m.toFixed(1)} (sd ${r.pg.sd.toFixed(1)}, planted ${r.gamma.toFixed(1)})`);
  if (seed === 7050) {
    note(`   report-only (superseded, docs/40 s12): pw-mean beta_hw_P3 within 3 of 10: ${Math.abs(r.bhw - 10) <= 3 ? "yes" : "no"}; g coverage >= 32/50: ${r.cov >= 32 ? "yes" : "no"} (${r.cov}/50)`);
    ok(Math.abs(r.pb.m - 10) <= 3, "A8a pooled beta_hw_P3 within 3 of 10"); ok(r.neg >= 40, "A8b gamma negative in >= 40/50");
  }
  note(`   A8c report: pooled g within a 99% band (2 x 1.28 sd) of planted: ${Math.abs(r.pg.m - r.gamma) <= 2 * 1.2816 * r.pg.sd ? "yes" : "no"}`);
}
// the Setup line uses the same rule
await tab("setup"); await p.evaluate(() => { const d = document.querySelector('details[data-did="demo-res"]'); d.open = true; }); await p.waitForTimeout(300);
note("A8 Setup researcher lines: " + await p.evaluate(() => { const e = document.querySelector("[data-ol-research]"); return e ? e.dataset.olGcover + " | " + e.innerText.split("\n").slice(-2).join(" | ") : "missing"; }));
ok(await p.evaluate(() => !!document.querySelector("[data-ol-pooled]")), "Researcher card shows the combined-over-classrooms line");

// ---- A8-SBC (docs/43 finding 5): theta drawn from the stated prior, class averages overwritten with x.theta + N(0, 5^2), refit; every term's 80% range must cover 0.72 to 0.88
const sbc = await p.evaluate(({ reps }) => {
  RCLApp.demo.generate({ classrooms: 50, weeks: 60, seed: 7050, world: "rising" });
  const E = RCLApp.demo.get().entries, TC = { quiz: 0, assessment: 0, project: 1, homework: 2, final: 3, collab: 4 }, B0 = [5, 8, 11, -1, 14];
  const dn = s => { const q = s.split("-"); return Math.round(Date.UTC(+q[0], +q[1] - 1, +q[2]) / 864e5); }, mon = d => d - ((new Date(d * 864e5).getUTCDay() + 6) % 7);
  const pat = e => e.use === "none" ? 0 : e.use === "teacher" ? 1 : e.int === "most" ? 3 : 2;
  let st = 12345 + 7050; const u = () => { st = (st * 1103515245 + 12345) % 2147483648; return (st + 0.5) / 2147483648; }, n = () => Math.sqrt(-2 * Math.log(u())) * Math.cos(2 * Math.PI * u());
  const by = {}; E.forEach(e => (by[e.classId] = by[e.classId] || []).push(e)); const rows = {};
  Object.keys(by).forEach(cid => {
    const nK = {}, hK = {}, gK = {}; let nA = 0, hA = 0, gA = 0;
    by[cid].forEach(e => { const w = Math.floor((mon(dn(e.date)) - 4) / 7); e._w = w; nK[w] = (nK[w] || 0) + 1; nA++; const gd = e.arr.indexOf("ai_free_by_design") > -1 || e.arr.indexOf("redesigned_assessment") > -1; if (gd) { gK[w] = (gK[w] || 0) + 1; gA++; } else if ((e.use === "students" || e.use === "both") && e.int === "most") { hK[w] = (hK[w] || 0) + 1; hA++; } });
    const sh = (t, K, KA) => { let a = 0, x = 0; for (let k = t - 5; k <= t; k++) if (nK[k]) { a += nK[k]; x += K[k] || 0; } return a >= 3 ? x / a : (nA ? KA / nA : 0); };
    rows[cid] = by[cid].filter(e => TC.hasOwnProperty(e.task) && (e.avg != null || e.res)).filter(e => !(TC[e.task] === 3 && pat(e) >= 2)).map(e => { const c = TC[e.task], p = pat(e); return { e, c, p, f: p <= 1 ? 1 : 0, H: sh(e._w, hK, hA), G: sh(e._w, gK, gA) }; });
  });
  const cov = new Array(19).fill(0); let tot = 0;
  for (let r = 0; r < reps; r++) {
    const truth = {};
    Object.keys(rows).forEach(cid => { const th = []; for (let i = 0; i < 19; i++) th.push(i < 5 ? 70 + 15 * n() : i < 17 ? 6 * n() : i === 17 ? 15 * n() : 10 * n()); truth[cid] = th;
      rows[cid].forEach(R => { let x = th[R.c]; if (R.p && R.c !== 3) x += th[B0[R.c] + R.p - 1]; x += th[17] * R.f * R.H + th[18] * R.G; R.e.avg = Math.round(10 * (x + 5 * n())) / 10; R.e.res = null; }); });
    RCLApp.outlook.fitAll(50).forEach(f => { const th = truth[f.id]; tot++; for (let k = 0; k < 19; k++) if (Math.abs(f.m[k] - th[k]) <= 1.2815515655446004 * f.sd[k]) cov[k]++; });
  }
  return { tot, cov: cov.map(c => +(c / tot).toFixed(3)) };
}, { reps: 4 });
note(`A8-SBC (seed 7050, 4 reps x 50 classrooms, n = ${sbc.tot} per term) 80% coverage per term: ${sbc.cov.join(" ")}; min ${Math.min(...sbc.cov)}, max ${Math.max(...sbc.cov)}`);
ok(sbc.cov.every(c => c >= 0.72 && c <= 0.88), "A8-SBC every term's 80% coverage in [0.72, 0.88]");

// ---- A9 removed in fix round 1 (docs/43 finding 5: the flat world is not flat in H, so k cannot separate worlds). Learned k still printed for information.
const lrF = await p.evaluate(() => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "flat" }); return RCLApp.outlook.fitAll(6).map(f => +f.learned.toFixed(3)); });
const lrR = await p.evaluate(() => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); return RCLApp.outlook.fitAll(6).map(f => +f.learned.toFixed(3)); });
note(`info: learned k flat ${lrF.join(", ")} | rising ${lrR.join(", ")}`);

// ---- comp is passed to the goal formulas: a "finals only" Goal 2 is a one-line config change (docs/40 section 1)
const cmp = await p.evaluate(() => { const G = RCLApp.outlook.goals, Fm = RCLApp.outlook.formulas, keep = G[1].formula; const base = RCLApp.outlook.simulate("dm2", {});
  Fm.finalsOnly = s => s.compF.final; G[1].formula = "finalsOnly"; const alt = RCLApp.outlook.simulate("dm2", {}); G[1].formula = keep; delete Fm.finalsOnly;
  const back = RCLApp.outlook.simulate("dm2", {}); return { b: base.years[10].F50, a: alt.years[10].F50, back: back.years[10].F50, ok: alt.years.every(y => y.F50 >= 0 && y.F50 <= 100) }; });
note(`comp: Goal 2 F50 Y10 ${cmp.b.toFixed(2)}; with a finals-only formula ${cmp.a.toFixed(2)}; restored ${cmp.back.toFixed(2)}`);
ok(cmp.ok && cmp.a !== cmp.b && cmp.back === cmp.b, "goal formulas receive per-kind scores (finals-only Goal 2 works and restores)");

// ---- A10 speed 400 x 60
await p.evaluate(() => RCLApp.demo.generate({ classrooms: 400, weeks: 60, seed: 7050, world: "rising" }));
await tab("fore"); await p.waitForTimeout(200); const sp1 = await ol();
await tab("setup"); await tab("fore"); const sp2 = await ol();
const tPlan = Date.now(); await p.selectOption("#ol-homework", "heavy"); await p.waitForTimeout(10); const sp3 = await ol(); const wall = Date.now() - tPlan;
note(`A10 400x60: first outlook ${sp1.olMs} ms (state ${sp1.outlookState}, ${sp1.olClass}), cached ${sp2.olMs} ms, plan change ${sp3.olMs} ms (wall incl. render ${wall} ms)`);
ok(+sp1.olMs < 200, "A10 [design] first outlook < 200 ms"); ok(+sp3.olMs < 60, "A10 [design] plan change < 60 ms");

// ---- A13 small demo waits
await gen({ classrooms: 6, weeks: 12, seed: 7050, world: "rising" }); const sm = await ol();
ok(sm.outlookState === "OL-WAIT" && /Add weeks in Setup \(26 or more\)\./.test(await p.textContent("#outlook")) && sm.y10 === undefined, "A13 12-week demo waits " + sm.outlookState);

// ---- A14 / A12 / A15 real data: load one demo class as my data, add a result in Log, delete it, stale, clear all + undo
await p.evaluate(() => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); const ents = RCLApp.demo.get().entries.filter(e => e.classId === "dm2").map(e => Object.assign({}, e, { id: e.id.replace(/[^A-Za-z0-9_-]/g, ""), cname: "P2 Algebra", classId: "c2" })); RCLApp.clearDemo(); RCLApp.loadMine({ entries: ents, classes: [{ id: "c2", name: "P2 Algebra", band: ents[0].band, subject: ents[0].subject, ctx: {} }] }); });
await tab("fore"); const m0 = await ol(); ok(m0.outlookState === "OL-READY" && m0.olClass === "c2", "A14 real class ready " + m0.outlookState);
const v0 = await p.evaluate(() => +document.getElementById("app").dataset.ver);
await tab("log"); await p.click("[data-a=class][data-v=c2]"); await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=int][data-v=most]"); await p.click("[data-a=task][data-v=quiz]");
await p.click("[data-a=res][data-v=better]"); await p.fill("#avgIn", "780"); await p.click("[data-a=save]"); await p.waitForTimeout(50);
ok(/Class average must be a number from 0 to 100\./.test(await p.textContent("#toastHost")), "A14 780 rejected with the toast");
await p.fill("#avgIn", "95"); await p.click("[data-a=save]"); await p.waitForTimeout(50);
await tab("fore"); const m1 = await ol(); const v1 = await p.evaluate(() => +document.getElementById("app").dataset.ver);
ok(v1 > v0 && m1.y10 !== m0.y10, "A14 a new result changes data-y10 without reload");
await tab("insights"); ok(/Results logged/.test(await p.textContent("#app")) && /class average/.test(await p.textContent("[data-results]")), "Insights: Results logged card");
await tab("history"); ok(/Class average 95%/.test(await p.textContent("#app")), "History: Class average tag");
await p.click("[data-a=del]"); await p.waitForTimeout(600); await p.click("[data-a=del]"); await p.waitForTimeout(60);
await tab("fore"); ok((await ol()).y10 === m0.y10, "A14 delete restores data-y10 exactly");
// fix round 1 G: History Delete has an Undo toast
const nE0 = await p.evaluate(() => RCLApp.state().entries.length);
await tab("history"); await p.click("[data-a=del]"); await p.waitForTimeout(600); await p.click("[data-a=del]"); await p.waitForTimeout(60);
const hasUndoDel = !!(await p.$("#toastHost [data-a=undodel]")), nE1 = await p.evaluate(() => RCLApp.state().entries.length);
if (hasUndoDel) await p.click("#toastHost [data-a=undodel]"); await p.waitForTimeout(60);
const nE2 = await p.evaluate(() => RCLApp.state().entries.length);
await tab("fore"); ok(hasUndoDel && nE1 === nE0 - 1 && nE2 === nE0 && (await ol()).y10 === m0.y10, `G History delete offers Undo; Undo restores the entry and data-y10 (${nE0} -> ${nE1} -> ${nE2})`);
// fix round 1 F: a No-AI quiz with class average 71: Quiz, type 71, No AI (2 taps and typing); Save label with one class
await tab("log"); await p.click("[data-a=class][data-v=c2]");
const saveLbl = await p.evaluate(() => { const b = [...document.querySelectorAll("[data-a=use]")].find(x => x.dataset.v === "teacher"); b.click(); const s = document.querySelector("[data-a=save]"); return s ? s.textContent : null; });
ok(saveLbl === "Save", "L one class: the button says Save (" + saveLbl + ")");
await p.click("[data-a=class][data-v=c2]"); await p.click("[data-a=class][data-v=c2]");
const rowVisible = await p.evaluate(() => /Result today\?/i.test(document.getElementById("app").textContent) && !!document.querySelector("[data-a=task][data-v=quiz]"));
await p.click("[data-a=task][data-v=quiz]"); await p.fill("#avgIn", "71"); await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(60);
const nq = await p.evaluate(() => { const e = RCLApp.state().entries.slice(-1)[0]; return { use: e.use, task: e.task, avg: e.avg }; });
ok(rowVisible && nq.use === "none" && nq.task === "quiz" && nq.avg === 71, "F No-AI quiz with average 71 saved from the Result today? row " + JSON.stringify(nq));
await p.click("#toastHost [data-a=undo]"); await p.waitForTimeout(60);
await tab("fore"); ok((await ol()).y10 === m0.y10, "F undo of that save restores data-y10");
await p.evaluate(() => { const m = RCLApp.state().entries.map(e => e.date).sort(); const d = new Date(m[m.length - 1] + "T12:00:00"); d.setDate(d.getDate() + 29); RCLApp.setToday(d.toISOString().slice(0, 10)); });
ok((await ol()).outlookState === "OL-STALE", "A12 29 days later: OL-STALE"); await p.evaluate(() => RCLApp.setToday(null));
await tab("setup"); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(600); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(60);
await tab("fore"); ok((await ol()).outlookState === "OL-EMPTY", "A15 clear all: OL-EMPTY");
await p.click("[data-a=undowipe]"); await p.waitForTimeout(60); await tab("fore"); ok((await ol()).y10 === m0.y10, "A15 undo brings back data-y10");
ok(await p.evaluate(() => localStorage.getItem("aiclasslog.v5proposed")) === null && await p.evaluate(() => !!localStorage.getItem("aiclasslog.v8proposed")), "A17 v8 writes only its own key");
ok(await p.evaluate(() => !Object.keys(localStorage).some(k => /outlook|olsim/.test(localStorage.getItem(k)))), "A17 no outlook value stored");
// fix round 1 C: the gate needs 8 results with a class average (chip-only class waits), and names the week the 6-month span is reached
await p.evaluate(() => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); const ents = RCLApp.demo.get().entries.filter(e => e.classId === "dm2").map(e => Object.assign({}, e, { id: e.id.replace(/[^A-Za-z0-9_-]/g, ""), cname: "P2 chips", classId: "c3", avg: null, res: e.res || (e.avg != null ? "same" : null) })); RCLApp.clearDemo(); RCLApp.loadMine({ entries: ents, classes: [{ id: "c3", name: "P2 chips", band: ents[0].band, subject: ents[0].subject, ctx: {} }] }); });
await tab("fore"); const gA = await ol(); const pgA = await p.evaluate(() => { const e = document.querySelector("#outlook [data-pg=avg]"); return e ? e.dataset.frac + " " + e.innerText : null; });
ok(gA.outlookState === "OL-WAIT" && /8 more results with a class average/.test(pgA || ""), "C chip-only class waits on the class-average bar: " + pgA);
await p.evaluate(() => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world: "rising" }); const all = RCLApp.demo.get().entries.filter(e => e.classId === "dm2"); const last = all.map(e => e.date).sort().slice(-1)[0]; const cut = new Date(last + "T12:00:00"); cut.setDate(cut.getDate() - 7 * 15); const c0 = cut.toISOString().slice(0, 10); const ents = all.filter(e => e.date >= c0).map(e => Object.assign({}, e, { id: e.id.replace(/[^A-Za-z0-9_-]/g, ""), cname: "P2 short", classId: "c4" })); RCLApp.clearDemo(); RCLApp.loadMine({ entries: ents, classes: [{ id: "c4", name: "P2 short", band: ents[0].band, subject: ents[0].subject, ctx: {} }] }); });
await tab("fore"); const spanTxt = await p.evaluate(() => { const e = document.querySelector("#outlook [data-pg=span]"); return e ? e.innerText : ""; }), typesTxt = await p.evaluate(() => { const e = document.querySelector("#outlook [data-pg=types]"); return e ? e.innerText : ""; });
note("C span text: " + spanTxt + " | types: " + typesTxt);
ok(/reached in the week of .*\d{4}/.test(spanTxt), "C the span bar names the week the 6 months are reached");

// ---- A19 clean() of avg, A20 CSV headers
const cl = await p.evaluate(() => { const mk = (task, avg) => ({ id: "x" + Math.random().toString(36).slice(2, 8), date: "2026-11-02", classId: "c", use: "none", task, avg }); const r = RCLApp.clean({ classes: [], entries: [mk("quiz", 78.25), mk("quiz", -1), mk("quiz", 101), mk("quiz", "78"), mk("quiz", NaN), mk("lesson_prep", 70), mk("homework", 81)] }); return r.entries.map(e => e.avg); });
ok(JSON.stringify(cl) === JSON.stringify([78.3, null, null, null, null, null, 81]), "A19 clean avg " + JSON.stringify(cl));
const csv = await p.evaluate(() => { const e = [{ id: "h1", date: "2026-11-02", sid: 1, classId: "c", cname: "P2", band: "9-12", subject: "Math", use: "none", t: [], s: [], mins: null, comp: null, flag: "none", note: "", ts: 0, task: "homework", arr: [], amode: null, resolved: "", tp: "", int: null, res: "same", rb: "usual", avg: 81 }]; return { v8: RCLApp.toCSV23(e, []) }; });
const [h8, r8] = csv.v8.split("\n"); ok(h8.split(",").length === 23 && h8.endsWith(",class_avg_pct") && r8.includes("v8-proposed-1") && r8.endsWith(",81.0") && r8.includes(",homework,"), "A20 v8 CSV " + r8);

// ---- A16 parity with v7 (6, 40, 7050). Fix round 1 changed the rising world's heavy share on purpose (docs/42 F1), so:
//   flat and falling worlds: full parity (use, int, comp, date, sid; data-fc4/fc8; Resilience tables);
//   rising world: use, date, sid and data-fc4/fc8 equal; int and comp differ by design (counts reported); Resilience tables reported.
const pick = (q, world) => q.evaluate(w => { RCLApp.demo.generate({ classrooms: 6, weeks: 40, seed: 7050, world: w }); return RCLApp.demo.get().entries.map(e => [e.id, e.use, e.int, e.comp, e.date, e.sid, e.task, e.amode, e.res || null, e.rb || null, e.avg == null ? null : e.avg]); }, world);
const { p: p7 } = await open(V7);
const fcOf = async q => { await q.click("[data-a=tab][data-v=fore]"); await q.waitForTimeout(100); const [f, d] = await q.evaluate(() => { const r = document.querySelector("[data-state]").dataset; const tb = [...document.querySelectorAll("[data-state] table")].filter(t => !t.closest("#outlook")).map(t => t.innerText).join("\n"); return [r.fc4 + "/" + r.fc8, ["state", "a", "b", "ha", "hb", "line4", "line8"].map(k => k + "=" + r[k]).join(" ") + "\n" + tb]; }); await q.click("[data-a=tab][data-v=resil]"); await q.waitForTimeout(100); const r = await q.evaluate(() => document.querySelector("[data-chart=levels] table").innerText + "\n" + document.querySelector("[data-chart=seemed] table").innerText); await q.click("[data-a=tab][data-v=setup]"); await q.waitForTimeout(50); return { f, r, d }; };
for (const world of ["flat", "falling", "rising"]) {
  const e7 = await pick(p7, world), e8 = await pick(p, world);
  let sameCore = e7.length === e8.length, sameAll = sameCore, diffOther = 0, hosts = 0, dInt = 0, dComp = 0;
  for (let i = 0; sameCore && i < e7.length; i++) {
    if ([1, 4, 5].some(k => e7[i][k] !== e8[i][k]) || e7[i][0] !== e8[i][0]) sameCore = false;
    if (e7[i][2] !== e8[i][2]) dInt++; if (e7[i][3] !== e8[i][3]) dComp++;
    if (e7[i].slice(6).join("|") !== e8[i].slice(6).join("|")) { if (e8[i][10] == null && e8[i][8] == null) diffOther++; else hosts++; }
  }
  sameAll = sameCore && dInt === 0 && dComp === 0;
  const f7 = await fcOf(p7), f8 = await fcOf(p);
  note(`A16 ${world}: ${e8.length} entries; use/date/sid ${sameCore ? "identical" : "DIFFER"}; int differs on ${dInt}, comp on ${dComp}; ${hosts} result hosts differ, ${diffOther} non-host differences; fc4/fc8 ${f7.f === f8.f ? "equal" : "DIFFER (" + f7.f + " vs " + f8.f + ")"}; Resilience tables ${f7.r === f8.r ? "equal" : "differ"}`);
  if (world !== "rising") { ok(sameAll && diffOther === 0, `A16 ${world}: use/int/comp/date/sid identical`); ok(f7.f === f8.f && f7.r === f8.r, `A16 ${world}: data-fc4/fc8 and Resilience tables equal to v7`); }
  else { ok(sameCore && diffOther === 0, "A16 rising: use/date/sid identical (int, comp differ by design)"); ok(f7.f === f8.f, "A16 rising: data-fc4/fc8 (AI-use forecast) equal to v7");
    if (f7.r !== f8.r) { const a7 = f7.r.split("\n"), a8 = f8.r.split("\n"); a7.forEach((l, i) => { if (l !== a8[i]) note(`   rising Resilience row v7: ${l.replace(/\t/g, " | ")}  ->  v8: ${(a8[i] || "").replace(/\t/g, " | ")}`); }); }
  }
  if (f7.d !== f8.d) { const a7 = f7.d.split("\n"), a8 = f8.d.split("\n"); a7.forEach((l, i) => { if (l !== a8[i]) note(`   ${world} short-term Forecast v7: ${l.replace(/\t/g, " | ")}  ->  v8: ${(a8[i] || "").replace(/\t/g, " | ")}`); }); }
  else note(`   ${world}: short-term Forecast attributes and both card tables equal to v7`);
}
await p7.context().close();

ok(errs.length === 0, "no console errors or warnings " + errs.join(" | "));
await b.close();
console.log(`v8 outlook checks: ${passes} passed, ${fails} failed`); process.exit(fails ? 1 : 0);
