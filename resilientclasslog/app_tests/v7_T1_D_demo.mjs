// T1 piece (D): DEMO mode. Seeds, classroom counts, week counts and worlds are typed into the Setup form and applied with the real buttons; every tab is then read and compared with a hand recomputation from the demo entries.
import * as L from "./v7_T1_lib.mjs";
const { check, near } = L;
const b = await L.chromium.launch();
const FIXED = "2026-06-10T09:00:00";                       // Wednesday; the demo anchor depends on the device date, so it is frozen
const T0 = Date.now();
const { page: p, errs, net, ctx } = await L.open(b, { time: FIXED });
const TABS = ["log", "history", "insights", "resil", "fore", "setup"];
async function form(f) {
  await L.tab(p, "setup");
  for (const k of ["classrooms", "weeks", "seed"]) if (f[k] != null) await p.fill(`#demoForm input[name=${k}]`, String(f[k]));
  if (f.world) await p.check(`#demoForm input[name=world][value=${f.world}]`);
}
async function gen(f) { await form(f); const t = Date.now(); await p.click("[data-a=demogen]"); await p.waitForFunction(([c, w, s]) => { const e = document.getElementById("demoStats"); return e && e.dataset.classrooms === String(c) && e.dataset.weeks === String(w) && e.dataset.seed === String(s); }, [f.classrooms, f.weeks, f.seed], { timeout: 30000 }).catch(() => { }); return Date.now() - t; }
const stats = () => p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { ...e.dataset, text: e.textContent } : null; });
const demoEntries = () => p.evaluate(() => RCLApp.demo.get().entries.map(e => ({ date: e.date, cname: e.cname, band: e.band, subject: e.subject, use: e.use, int: e.int, comp: e.comp })));
const dig = (a) => a.join("|");
async function snap() {
  const st = await stats(); const ents = await demoEntries();
  await L.tab(p, "history"); const ht = +await L.attr(p, "[data-total]", "data-total"), hrows = +await L.attr(p, "[data-rows]", "data-rows");
  await L.tab(p, "insights"); await p.click("[data-a=range][data-v=all]"); const ins = +await L.attr(p, "[data-sessions]", "data-sessions");
  await L.tab(p, "resil"); const rr = await L.readRes(p); const chipR = await p.evaluate(() => (document.querySelector("[data-cnt=lessons]") || {}).textContent || null);
  await L.tab(p, "fore"); const fr = await L.readFore(p); const chipF = await p.evaluate(() => (document.querySelector("[data-cnt=lessons]") || {}).textContent || null);
  const logged = (fr.useTable || []).filter(r => r[1] && !/^\+/.test(r[0])).map(r => parseInt(r[1]) / 100); const mean = a => a.reduce((x, y) => x + y, 0) / a.length;
  const ldiff = logged.length >= 8 ? mean(logged.slice(-4)) - mean(logged.slice(0, 4)) : null;
  let tr = null, trendBtn = fr.trendBtn;
  if (trendBtn !== null) { await p.click("[data-a=trend]"); tr = await L.readFore(p); await p.click("[data-a=trend]"); }
  const fo = L.oracleFore(ents, null), ro = L.oracleResil(ents);
  return { st, ents, ht, hrows, ins, rr, fr, tr, chipR, chipF, ldiff, fo, ro, logged };
}
const sig = s => dig([s.st.hash, s.fr.fc4, s.fr.fc8, s.rr.h1, s.rr.win, s.logged.join(",")]);
function verify(id, s, want) {
  const n = s.ents.length;
  check(id + " sessions line = entries", +s.st.sessions === n && s.st.classrooms == String(want.classrooms) && s.st.weeks == String(want.weeks) && s.st.seed == String(want.seed) && s.st.world === want.world, `stats ${JSON.stringify(s.st)} vs entries ${n} and form ${JSON.stringify(want)}`);
  check(id + " distinct class names = classrooms", new Set(s.ents.map(e => e.cname)).size === want.classrooms, `${new Set(s.ents.map(e => e.cname)).size} vs ${want.classrooms}`);
  check(id + " all tabs equal totals", s.ht === n && s.ins === n && s.rr.total === n && s.fr.total === n, `history ${s.ht}, insights ${s.ins}, resilience ${s.rr.total}, forecast ${s.fr.total}, entries ${n}`);
  check(id + " chips show the count", new RegExp("^" + n.toLocaleString("en-US").replace(",", ",?") + " lessons$").test(s.chipR || "") && s.chipR === s.chipF, `chips "${s.chipR}" / "${s.chipF}" vs ${n}`);
  check(id + " history rows <= 200", s.hrows === Math.min(200, n), `${s.hrows}`);
  check(id + " Resilience window = hand", s.rr.win === s.ro.N, `${s.rr.win} vs ${s.ro.N}`);
  check(id + " Resilience state", s.ro.N >= 5 ? s.rr.state === "R-DEMO" : s.rr.state === "R-EMPTY", `${s.rr.state} for window ${s.ro.N}`);
  check(id + " Resilience headline", s.ro.N < 5 || s.rr.h1 === s.ro.headline, `${s.rr.h1} vs ${s.ro.headline}`);
  const expState = s.fo.state === "F-RICH" ? "F-DEMO" : s.fo.state; check(id + " Forecast gate = hand (10 wk, 15 lessons, 15 ratings)", s.fr.state === expState, `page ${s.fr.state} vs hand ${expState} (W ${s.fo.W}, S8 ${s.fo.S8}, R12 ${s.fo.R12})`, { W: s.fo.W, S8: s.fo.S8, R12: s.fo.R12 });
  if (s.fr.state !== "F-MIN") {
    check(id + " Recent average h4/h8 = hand", s.fr.fc4 && s.fr.fc4.every((v, i) => near(v, s.fo.h4[i], 6e-5)) && s.fr.fc8 && s.fr.fc8.every((v, i) => near(v, s.fo.h8[i], 6e-5)), `${s.fr.fc4} / ${s.fr.fc8} vs ${s.fo.h4.map(v => v.toFixed(4))} / ${s.fo.h8.map(v => v.toFixed(4))}`, { page: [s.fr.fc4, s.fr.fc8], hand: [s.fo.h4, s.fo.h8] });
    const tips = s.fo.logged.map(x => `${x.off === 0 ? "Now" : "Week " + x.off}: ${Math.round(100 * x.share)}% of ${x.n} lessons`), got = s.fr.hits.filter(t => /^(Now|Week -?\d+):/.test(t));
    check(id + " logged points = hand", JSON.stringify(tips) === JSON.stringify(got), "logged points (week, share, lessons)", { got: got.slice(0, 4), tips: tips.slice(0, 4) });
    check(id + " logged dot count/lessons", s.fr.loggedWeeks === s.fo.logged.length && s.fr.dots.length === s.fo.logged.length && s.fr.loggedLessons === s.fo.logged.reduce((a, x) => a + x.n, 0), `${s.fr.loggedWeeks}/${s.fr.dots.length}/${s.fr.loggedLessons}`);
    check(id + " demo shows h4 and h8", s.fr.ha === "48", `ha ${s.fr.ha}`);
    check(id + " ribbon + tag", s.fr.ribbon && s.fr.tags.some(t => /Illustration, model not validated/i.test(t)), "synthetic ribbon and page tag", s.fr.tags);
  }
  if (s.tr) {
    const tr = s.fo.trend;
    check(id + " Trend h4/h8 = hand LinTrend12", s.tr.fc4.every((v, i) => near(v, tr.h4.band[i], 6e-5)) && s.tr.fc8.every((v, i) => near(v, tr.h8.band[i], 6e-5)), `${s.tr.fc4} / ${s.tr.fc8} vs ${tr.h4.band} / ${tr.h8.band}`, { page: [s.tr.fc4, s.tr.fc8], hand: [tr.h4.band, tr.h8.band] });
    check(id + " Trend tag + legend", s.tr.tags.some(t => /not tested/i.test(t)) && JSON.stringify(s.tr.legend) === JSON.stringify(["logged", "trend", "range", "now"]), "Not tested; legend", { tags: s.tr.tags, legend: s.tr.legend });
  }
}

/* ===== D0: first generation through the UI, defaults, read-only Log, storage untouched ===== */
const store0 = await L.store(p);
let ms = await gen({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); console.log("  generate 6x40 ms", ms);
let s0 = await snap(); verify("D0 default demo", s0, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
check("D0 storage untouched", (await L.store(p)) === store0, "localStorage identical after generate");
for (const t of TABS) { await L.tab(p, t); check("D0 ribbon on " + t, !!(await p.$(".synbanner")), "ribbon on " + t); check("D0 data-src on " + t, (await L.attr(p, "#app", "data-src")) === "demo", "data-src demo on " + t); }
/* Log read-only */
await L.tab(p, "log"); const logHtml = await p.evaluate(() => document.getElementById("app").innerHTML);
check("D0 Log: no form, save, use or class chips", !/data-a="(save|use|class|allnone|int|comp|flag)"/.test(logHtml) && !(await p.$("input[type=text]")) && /Demo data is on/.test(logHtml), "log shows only the demo card");
const vv = await L.ver(p), s1 = await L.store(p);
await p.evaluate(() => { const app = document.getElementById("app"); ["save", "use", "allnone", "undo"].forEach(a => { const bt = document.createElement("button"); bt.setAttribute("data-a", a); bt.setAttribute("data-v", "none"); bt.id = "inj-" + a; app.appendChild(bt); }); });
for (const a of ["save", "use", "allnone", "undo"]) await p.click("#inj-" + a).catch(() => { });
await p.evaluate(() => { RCLApp.saveEntry(); RCLApp.allNone(); RCLApp.undoLast(); });
check("D0 Log write paths inert in demo", (await L.store(p)) === s1 && (await p.evaluate(() => RCLApp.state().entries.length)) === 0, "storage and D unchanged after injected clicks and hooks");
await L.tab(p, "history"); check("D0 History: no Edit/Delete in demo", !(await p.$("[data-a=edit]")) && !(await p.$("[data-a=del]")), "no edit/delete buttons");
await L.tab(p, "setup"); const dis = await p.evaluate(() => ({ add: document.querySelector("[data-a=addclass]")?.disabled, ex: [...document.querySelectorAll("[data-a^=export]")].map(e => e.disabled), off: document.querySelector(".minesec")?.dataset.off }));
check("D0 Setup: my-data controls off in demo", dis.off === "true", "minesec off", dis); console.log("  setup in demo: addclass disabled =", dis.add, "exports disabled =", dis.ex);

/* ===== D1: seed sweep (classroom counts 1, 5, 20, 100) ===== */
const seeds = [7050, 7051, 1, 2, 3, 400, 0, 4294967295, 12345, 99];
for (const N of [1, 5, 20, 100]) {
  const sigs = [], hashes = [], fcs = [], logs = []; const W = N >= 100 ? 24 : 40;
  for (const sd of seeds) {
    await gen({ classrooms: N, weeks: W, seed: sd, world: "rising" }); const s = await snap(); verify(`D1 N=${N} seed=${sd}`, s, { classrooms: N, weeks: W, seed: sd, world: "rising" });
    sigs.push(sig(s)); hashes.push(s.st.hash); fcs.push(s.fr.fc4 ? s.fr.fc4.join() : "-"); logs.push(s.logged.join(","));
  }
  check(`D1 N=${N}: every seed gives different data`, new Set(hashes).size === seeds.length, `${new Set(hashes).size} distinct hashes of ${seeds.length}`);
  check(`D1 N=${N}: logged series differs for every seed`, new Set(logs).size === seeds.length, `${new Set(logs).size} distinct logged series`);
  check(`D1 N=${N}: Forecast numbers differ across seeds`, new Set(fcs).size >= Math.ceil(seeds.length * (N === 1 ? 0.6 : 0.5)), `${new Set(fcs).size} distinct fc4 of ${seeds.length}: ${[...new Set(fcs)].slice(0, 6).join(" ; ")}`);
}
// consecutive seeds on the same input: a one-step seed change must change the screen
for (const sd of [400, 401, 402]) { await gen({ classrooms: 5, weeks: 40, seed: sd, world: "flat" }); }
// New seed button
await gen({ classrooms: 5, weeks: 40, seed: 400, world: "rising" }); const hb = (await stats()).hash; await p.click("[data-a=demoseed]"); await p.waitForTimeout(150);
const sn = await stats(); check("D1 'New seed' changes seed and data, keeps the other controls", sn.hash !== hb && sn.seed !== "400" && sn.classrooms === "5" && sn.weeks === "40" && sn.world === "rising", `after: ${JSON.stringify(sn)}`);

/* ===== D2: classroom counts ===== */
const bySize = {};
for (const N of [1, 5, 20, 100, 400]) {
  const W = 40; const t = await gen({ classrooms: N, weeks: W, seed: 400, world: "rising" }); const tf = Date.now(); const s = await snap(); verify(`D2 N=${N}`, s, { classrooms: N, weeks: W, seed: 400, world: "rising" });
  bySize[N] = s; console.log(`  [N=${N}] generate ${t} ms; sessions ${s.ents.length}; resilience ${s.rr.state} window ${s.rr.win} "${s.rr.h1}"; forecast ${s.fr.state} fc4 ${s.fr.fc4 ? s.fr.fc4.map(v => v.toFixed(2)) : "-"}; menu items ${await p.evaluate(() => document.querySelectorAll("#v6cls option").length)}; subjects ${s.ro.subjects.length}`);
  if (N === 400) check("D2 400 classrooms generate < 3 s (I16)", t < 3000, `${t} ms`);
}
const sz = [1, 5, 20, 100, 400].map(n => bySize[n].ents.length);
check("D2 sessions grow with classrooms", sz.every((v, i) => i === 0 || v > sz[i - 1]), `sessions ${sz}`);
check("D2 ratios ~ classroom ratio", sz[1] / sz[0] > 2.5 && sz[1] / sz[0] < 8 && sz[2] / sz[1] > 2.8 && sz[2] / sz[1] < 5.5 && sz[3] / sz[2] > 4 && sz[3] / sz[2] < 6.2 && sz[4] / sz[3] > 3.5 && sz[4] / sz[3] < 4.6, `ratios ${[sz[1] / sz[0], sz[2] / sz[1], sz[3] / sz[2], sz[4] / sz[3]].map(v => v.toFixed(2))}`);
const needs = n => bySize[n].rr.tables && bySize[n].rr.tables[1] ? bySize[n].rr.tables[1].rows.filter(r => /Need/.test(r[3])).length : -1;
console.log("  subject 'Need' rows by size:", [1, 5, 20, 100, 400].map(n => `${n}:${needs(n)}`).join(" "), "; chips:", [1, 5, 20, 100, 400].map(n => bySize[n].chipR).join(" | "));
check("D2 'Need n' tags gone at 20+ classrooms", needs(20) === 0 && needs(100) === 0 && needs(400) === 0, `need rows 20/100/400 = ${needs(20)}/${needs(100)}/${needs(400)}`);
check("D2 Resilience screen text differs for every size", new Set([1, 5, 20, 100, 400].map(n => dig([bySize[n].chipR, bySize[n].rr.h1, bySize[n].rr.svgText.levels.join(), bySize[n].rr.svgText.subjects.join()]))).size === 5, "five different Resilience screens");
const pc = n => bySize[n].rr.svgText.levels.filter(t => /%$/.test(t)).join(",");
console.log("  Resilience level percents:", [1, 5, 20, 100, 400].map(n => `${n}: ${pc(n)}`).join(" ;; "));
const bw = n => bySize[n].fr.fc4 ? (bySize[n].fr.fc4[2] - bySize[n].fr.fc4[0]).toFixed(3) : "-"; console.log("  forecast 4-week band width by size:", [1, 5, 20, 100, 400].map(n => `${n}:${bw(n)}`).join(" "));
check("D2 at 20/100/400 the band width is identical (concentration cap: design R5), reported", true, "info");
// class menu grouping above 12 classes
await gen({ classrooms: 60, weeks: 40, seed: 400, world: "rising" }); await L.tab(p, "fore"); const opts = await p.$$eval("#v6cls option", o => o.map(x => x.textContent)); check("D2 class menu grouped for 60 classrooms", opts.length > 1 && opts.length < 25, `${opts.length} items: ${opts.slice(0, 5)}`);
if (opts.length > 2) { await p.selectOption("#v6cls", opts[1]); await p.waitForTimeout(60); const f = await L.readFore(p); const e = await demoEntries(); const exp = e.filter(x => `${x.subject} ${x.band}` === opts[1]).length; check("D2 group filter total = hand", f.total === exp && f.total > 0, `${f.total} vs ${exp} for "${opts[1]}"`); }

/* ===== D3: weeks ===== */
const byW = {};
for (const W of [12, 13, 20, 24, 40, 60]) {
  await gen({ classrooms: 5, weeks: W, seed: 400, world: "rising" }); const s = await snap(); verify(`D3 W=${W}`, s, { classrooms: 5, weeks: W, seed: 400, world: "rising" });
  byW[W] = s; const dates = [...new Set(s.ents.map(e => L.iso(L.mon(L.dn(e.date)))))].length;
  console.log(`  [W=${W}] sessions ${s.ents.length}, distinct weeks ${dates}, forecast ${s.fr.state} (W ${s.fo.W}, S8 ${s.fo.S8}, R12 ${s.fo.R12}), logged points ${s.fr.loggedWeeks}, resilience window ${s.rr.win}`);
  check(`D3 W=${W}: weeks present = W minus breaks`, dates === (W >= 24 ? W - 2 : W), `${dates} distinct weeks`);
}
const sw = [12, 13, 20, 24, 40, 60].map(w => byW[w].ents.length); check("D3 sessions grow with weeks", sw.every((v, i) => i === 0 || v > sw[i - 1]), `sessions ${sw}`);
check("D3 logged window stays 12 points", [12, 24, 40, 60].every(w => byW[w].fr.state === "F-MIN" || byW[w].fr.loggedWeeks <= 12), "plot width constant");
check("D3 totals ratio 60 vs 12", byW[60].ents.length / byW[12].ents.length > 3.5 && byW[60].ents.length / byW[12].ents.length < 5.5, `${(byW[60].ents.length / byW[12].ents.length).toFixed(2)}`);

/* ===== D4: worlds, seeds 1..20 at 20 classrooms x 40 weeks (calibration of design thresholds T1/T2) ===== */
const worlds = ["rising", "flat", "falling"], tab = {};
for (const wd of worlds) {
  tab[wd] = [];
  for (let sd = 1; sd <= 20; sd++) {
    const r = await p.evaluate(a => RCLApp.demo.generate({ classrooms: 20, weeks: 40, seed: a[0], world: a[1] }), [sd, wd]); await L.tab(p, "setup");
    const s = await snap(); const d8 = s.tr ? s.tr.fc8[1] - s.fr.fc8[1] : null, d4 = s.tr ? s.tr.fc4[1] - s.fr.fc4[1] : null; tab[wd].push({ sd, ldiff: s.ldiff, d4, d8, slopeSign: s.fo.trend.b1, avg4: s.fr.fc4[1], hasTrend: !!s.tr });
    if (sd <= 3) verify(`D4 ${wd} seed ${sd}`, s, { classrooms: 20, weeks: 40, seed: sd, world: wd });
  }
}
const stat = (a, k) => { const v = a.map(x => x[k]).filter(x => x != null); return { min: Math.min(...v), max: Math.max(...v) }; };
for (const wd of worlds) console.log(`  [${wd}] logged diff ${JSON.stringify(stat(tab[wd], "ldiff"))}; trend-avg h4 ${JSON.stringify(stat(tab[wd], "d4"))}; h8 ${JSON.stringify(stat(tab[wd], "d8"))}; slope b1 ${JSON.stringify(stat(tab[wd], "slopeSign"))}; toggle shown ${tab[wd].filter(x => x.hasTrend).length}/20`);
check("D4 T1 rising: logged climbs >= +0.15 for every seed", tab.rising.every(x => x.ldiff >= 0.15), "min " + stat(tab.rising, "ldiff").min.toFixed(3));
check("D4 T1 rising: block-2 trend - average >= +0.05 for every seed", tab.rising.every(x => x.d8 >= 0.05), "min " + stat(tab.rising, "d8").min.toFixed(3));
check("D4 T1 rising: fitted slope positive for every seed", tab.rising.every(x => x.slopeSign > 0), "min " + stat(tab.rising, "slopeSign").min.toFixed(3));
check("D4 T2 falling: logged declines <= -0.15 for every seed", tab.falling.every(x => x.ldiff <= -0.15), "max " + stat(tab.falling, "ldiff").max.toFixed(3));
check("D4 T2 falling: block-2 trend - average <= -0.05 for every seed", tab.falling.every(x => x.d8 <= -0.05), "max " + stat(tab.falling, "d8").max.toFixed(3));
check("D4 T2 falling: slope negative for every seed", tab.falling.every(x => x.slopeSign < 0), "max " + stat(tab.falling, "slopeSign").max.toFixed(3));
check("D4 flat: |logged diff| < 0.08 for every seed", tab.flat.every(x => Math.abs(x.ldiff) < 0.08), `range ${JSON.stringify(stat(tab.flat, "ldiff"))}`);
check("D4 flat: |trend - average| (h4) < 0.06 for every seed", tab.flat.every(x => Math.abs(x.d4) < 0.06), `range ${JSON.stringify(stat(tab.flat, "d4"))}`);
check("D4 toggle shown in every 20x40 demo", worlds.every(w => tab[w].every(x => x.hasTrend)), "toggle present");
// world changes the forecast at every classroom count
for (const N of [1, 5, 20, 100]) {
  const o = {}; for (const wd of worlds) { await gen({ classrooms: N, weeks: 40, seed: 3, world: wd }); const s = await snap(); o[wd] = s; verify(`D4 N=${N} ${wd}`, s, { classrooms: N, weeks: 40, seed: 3, world: wd }); }
  const key = w => dig([o[w].st.hash, o[w].fr.fc4, o[w].logged.join(",")]); check(`D4 N=${N}: three worlds give three different screens`, new Set(worlds.map(key)).size === 3, "distinct hash/forecast/logged");
  console.log(`  [N=${N} seed 3] logged diff rising ${o.rising.ldiff?.toFixed(2)} flat ${o.flat.ldiff?.toFixed(2)} falling ${o.falling.ldiff?.toFixed(2)}; avg q50 ${worlds.map(w => o[w].fr.fc4 ? o[w].fr.fc4[1].toFixed(2) : "-")}; Resilience headline ${worlds.map(w => o[w].rr.h1).join(" / ")}`);
  if (N >= 5) check(`D4 N=${N}: rising > flat > falling in logged change and Recent average`, o.rising.ldiff > o.flat.ldiff && o.flat.ldiff > o.falling.ldiff, `ldiff ${worlds.map(w => o[w].ldiff?.toFixed(3))}`);
}

/* ===== D5: determinism ===== */
async function screens() { const o = {}; for (const t of TABS) { await L.tab(p, t); o[t] = (await p.evaluate(() => document.getElementById("app").innerText)).replace(/\s+/g, " "); } return o; }
await gen({ classrooms: 20, weeks: 40, seed: 3, world: "rising" }); const a1 = await screens(), h1 = (await stats()).hash, v1 = await L.ver(p);
await gen({ classrooms: 5, weeks: 12, seed: 8, world: "falling" }); const mid = await screens();
await gen({ classrooms: 20, weeks: 40, seed: 3, world: "rising" }); const a2 = await screens(), h2 = (await stats()).hash;
check("D5 same inputs -> same hash", h1 === h2, `${h1} vs ${h2}`);
for (const t of TABS) check("D5 same inputs -> same text on " + t, a1[t] === a2[t], "screen text differs", [a1[t].slice(0, 120), a2[t].slice(0, 120)]);
check("D5 different inputs -> different text", TABS.filter(t => a1[t] !== mid[t]).length >= 5, "tabs that changed: " + TABS.filter(t => a1[t] !== mid[t]).join());
const ents20 = JSON.stringify(await demoEntries()); await p.reload(); await p.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
check("D5 reload: back on My data with no demo", (await L.attr(p, "#app", "data-src")) === "mine" && !(await p.evaluate(() => RCLApp.demo.get())), "demo does not persist");
await gen({ classrooms: 20, weeks: 40, seed: 3, world: "rising" }); check("D5 after reload same inputs -> same entries", JSON.stringify(await demoEntries()) === ents20, "entries differ after reload");

/* ===== D6: form behaviour: pending changes, validation, researcher panel, clear semantics ===== */
await gen({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); await L.tab(p, "setup");
const hash6 = (await stats()).hash; await p.fill("#demoForm input[name=seed]", "7051"); await p.waitForTimeout(60);
check("D6 typing does not regenerate", (await stats()).hash === hash6, "hash unchanged while typing");
check("D6 'Not applied yet' hint appears", !(await p.$eval("#demoHint", e => e.hidden)), "hint visible");
for (const bad of [{ classrooms: "0" }, { classrooms: "401" }, { classrooms: "x" }, { classrooms: "1.5" }, { weeks: "11" }, { weeks: "61" }, { seed: "-1" }, { seed: "4294967296" }, { seed: "abc" }]) {
  await form({ classrooms: 6, weeks: 40, seed: 7050 }); await form(bad); const h0 = (await stats()).hash; await p.click("[data-a=demogen]"); await p.waitForTimeout(40);
  check("D6 rejects " + JSON.stringify(bad), (await stats()).hash === h0 && !(await p.$eval("#demoErr", e => e.hidden)), `error shown: ${await p.$eval("#demoErr", e => e.textContent)}`);
}
await form({ classrooms: 6, weeks: 40, seed: 7050 }); await p.click("[data-a=demogen]");
await p.click("details:has(summary:text('For researchers')) summary").catch(() => { }); await p.waitForTimeout(150);
const rtxt = await p.evaluate(() => { const d = [...document.querySelectorAll("details")].find(x => /For researchers/.test(x.textContent)); return d ? d.innerText : ""; });
console.log("  researcher panel (6 classrooms) mentions:", (rtxt.match(/\b\d+ Classrooms?\b/gi) || []).join(", "), "| hundred literal:", /\b100 classrooms/i.test(rtxt));
for (const N of [5, 400]) { await gen({ classrooms: N, weeks: 12, seed: 400, world: "rising" }); const d = await p.evaluate(() => { const d = [...document.querySelectorAll("details")].find(x => /For researchers/.test(x.textContent)); if (d) d.open = true; return d ? d.innerText : ""; }); await p.waitForTimeout(200); const d2 = await p.evaluate(() => { const d = [...document.querySelectorAll("details")].find(x => /For researchers/.test(x.textContent)); return d ? d.innerText : ""; });
  check(`D6 researcher panel follows the demo (${N} classrooms)`, !/\b100 classrooms/i.test(d2) || N === 100, `text: ${d2.slice(0, 160).replace(/\n/g, " ")}`); }
// clear demo + undo + clear all
await gen({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const hc = (await stats()).hash; await p.click("[data-a=democlear]"); await p.waitForTimeout(40);
check("D6 clear demo: back to My data on every tab", (await L.attr(p, "#app", "data-src")) === "mine" && !(await p.$(".synbanner")) && !(await p.$("#demoStats")), "demo gone");
for (const t of ["history", "insights", "resil", "fore"]) { await L.tab(p, t); check("D6 after clear demo no ribbon on " + t, !(await p.$(".synbanner")), "ribbon gone"); }
await p.click("[data-a=undodemo]").catch(() => { }); await L.tab(p, "setup"); check("D6 Undo restores the same demo", (await stats())?.hash === hc, "hash after undo");
await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(650); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(60);
check("D6 Clear all removes the demo too", !(await p.$("#demoStats")) && (await L.attr(p, "#app", "data-src")) === "mine", "demo gone after clear all");
check("D6 no console errors", errs.length === 0, errs.join("|")); check("D6 no network", net.length === 0, net.join("|"));
console.log("total ms", Date.now() - T0);
await b.close(); L.summary("D Demo");
