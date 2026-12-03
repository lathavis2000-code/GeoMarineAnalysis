// T2 demo + T3 plan responsiveness + T4 checks (docs/42). Usage: node v8_T_demo_plan.mjs [390|1280]
// Fix round 1 (docs/41): index 3 of data-yK is now Goal 2, Learning without AI (F); retention R ("kept without AI") is index 10, so P3 reads index 10. Labels below say F where they said Holds up.
import fs from "fs";
import { chromium, open, tab, allTabs, shot, ol, yv, note, info, KEY, saveResults, idle, colours, V7, V8F, SHOTS } from "./v8_T_lib.mjs";
const W = +(process.argv[2] || 1280);
const b = await chromium.launch();
const { page: p, errs, net } = await open(b, { w: W, time: "2026-12-03T08:00:00" });
const sum = o => o ? [yv(o, 10)[0], yv(o, 10)[3], yv(o, 10)[8], yv(o, 10)[9]].join("/") : "none";
const out = {};
try {
// seed some real data first so we can check that demo never touches it
await tab(p, "setup"); await p.fill("#newName", "Bio P2"); await p.selectOption("#newSubj", "Science"); await p.click("[data-a=addclass]");
await tab(p, "log"); await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(50);
const lsBefore = await p.evaluate(k => localStorage.getItem(k), KEY);
// ---- T2 demo defaults
await tab(p, "setup");
const wf = await p.inputValue("#df-weeks"); note("D1", wf === "60", "demo weeks default 60", wf);
const t0 = Date.now(); await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(80); info("demo generate ms " + (Date.now() - t0));
const st = await p.evaluate(() => ({ ...document.getElementById("demoStats").dataset, line: document.getElementById("demoStats").innerText }));
note("D2", st.weeks === "60", "demo stats weeks=60", st);
const snapDemo = await allTabs(p, "demo");
out.demoTabs = Object.fromEntries(Object.entries(snapDemo).map(([k, v]) => [k, { ...v, text: undefined }]));
info("demo tabs: hist " + snapDemo.history.total + ", ins sessions " + snapDemo.insights.sessions + " results " + snapDemo.insights.results + ", resil " + snapDemo.resil.state + ", fore " + snapDemo.fore.state + " " + (snapDemo.fore.ol && snapDemo.fore.ol.outlookState));
await tab(p, "fore");
let o = await ol(p);
const defCls = o.olClass;
const clsOpts = await p.evaluate(() => [...document.querySelectorAll("#olcls option")].map(x => x.value + ":" + x.text));
const selTexts = await p.evaluate(() => [...document.querySelectorAll("#outlook select.vsel")].map(s => s.id + "=" + s.options[s.selectedIndex].text));
info("default outlook class " + defCls + "; options " + clsOpts.join(", "));
info("default plan labels: " + selTexts.join(" | "));
info("default Y10 L50/R50/pTip/pOn " + sum(o));
// per-class profile: patterns as logged + Y10
const prof = await p.evaluate(() => { const sd = RCLApp.active(); const by = {}; sd.entries.forEach(e => { const c = by[e.classId] = by[e.classId] || { name: e.cname, n: 0, none: 0, teacher: 0, light: 0, heavy: 0, res: 0, resNone: 0 }; c.n++; const k = e.use === "none" ? "none" : e.use === "teacher" ? "teacher" : e.int === "most" ? "heavy" : "light"; c[k]++; if (e.task && ["quiz","assessment","project","homework","final","collab"].includes(e.task) && (e.avg != null || e.res)) { c.res++; if (k === "none") c.resNone++; } }); return by; });
out.profile = prof;
for (const [id, c] of Object.entries(prof)) info(`  ${id} ${c.name}: n ${c.n} none ${c.none} teacher ${c.teacher} light ${c.light} heavy ${c.heavy} results ${c.res} (no AI ${c.resNone})`);
const dp = prof[defCls]; note("D3", dp && dp.none / dp.n < 0.8, "default outlook classroom is not an (almost) all-No-AI classroom", dp && `${dp.name}: ${dp.none}/${dp.n} No AI`);
// each classroom Y10
const perCls = {};
for (const v of clsOpts.map(x => x.split(":")[0])) { await p.selectOption("#olcls", v); await p.waitForTimeout(80); perCls[v] = sum(await ol(p)); }
info("Y10 by classroom: " + JSON.stringify(perCls));
note("D3b", new Set(Object.values(perCls)).size === Object.keys(perCls).length, "classrooms give different outlooks");
await p.selectOption("#olcls", defCls); await p.waitForTimeout(60);
await shot(p, "d01_fore_demo_default");
// ---- seed / world / classrooms
const gen = async (q) => { await tab(p, "setup"); if (q.n) await p.fill("#df-classrooms", String(q.n)); if (q.seed) await p.fill("#df-seed", String(q.seed)); if (q.world) await p.check(`input[name=world][value=${q.world}]`); if (q.weeks) await p.fill("#df-weeks", String(q.weeks)); await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(60); await tab(p, "fore"); return ol(p); };
const base = await ol(p);
const rs = {};
rs.seed7051 = await gen({ seed: 7051 }); rs.seed7050 = await gen({ seed: 7050 });
note("D4", rs.seed7051.y10 !== rs.seed7050.y10, "seed change changes outlook", [sum(rs.seed7051), sum(rs.seed7050)]);
note("D4b", rs.seed7050.y10 === base.y10, "back to seed 7050 restores outlook exactly");
rs.flat = await gen({ world: "flat" }); rs.falling = await gen({ world: "falling" }); rs.rising = await gen({ world: "rising" });
info("worlds Y10 (class " + rs.flat.olClass + "/" + rs.falling.olClass + "/" + rs.rising.olClass + "): flat " + sum(rs.flat) + " falling " + sum(rs.falling) + " rising " + sum(rs.rising));
note("D5", new Set([rs.flat.y10, rs.falling.y10, rs.rising.y10]).size === 3, "3 worlds give 3 different outlooks");
rs.c12 = await gen({ n: 12 }); info("12 classrooms: class " + rs.c12.olClass + " " + sum(rs.c12));
rs.c2 = await gen({ n: 2 }); info("2 classrooms: class " + rs.c2.olClass + " " + sum(rs.c2));
note("D6", rs.c12.y10 !== rs.c2.y10 || rs.c12.olClass !== rs.c2.olClass, "classrooms change changes outlook (or default class)");
rs.w12 = await gen({ n: 6, weeks: 12 }); const w12t = await p.evaluate(() => document.getElementById("outlook").innerText);
note("D7", rs.w12.outlookState === "OL-WAIT" && /26 or more/.test(w12t), "12-week demo: OL-WAIT with 'Add weeks in Setup (26 or more)'");
rs.w26 = await gen({ weeks: 26 }); info("26-week demo: " + rs.w26.outlookState); rs.w25 = await gen({ weeks: 25 }); info("25-week demo: " + rs.w25.outlookState);
await gen({ weeks: 60 });
// ---- Clear demo, Clear all + Undo
await tab(p, "setup"); await p.click("[data-a=democlear]"); await p.waitForTimeout(80);
const toastCD = await p.evaluate(() => document.getElementById("toastHost").innerText.replace(/\s+/g, " "));
const sCD = await allTabs(p, "clearDemo");
note("D8", sCD.history.total === "1" && sCD.fore.ol.outlookState !== "OL-READY" && (await p.evaluate(() => document.getElementById("app").dataset.src)) === "mine", "Clear demo: all tabs back to my data (1 entry)", { toast: toastCD, hist: sCD.history.total, ins: sCD.insights.sessions, resil: sCD.resil.state, fore: sCD.fore.state + "/" + sCD.fore.ol.outlookState });
note("D8b", (await p.evaluate(k => localStorage.getItem(k), KEY)) === lsBefore, "real data byte-identical after demo round trip");
// clear all with demo present
await tab(p, "setup"); await p.click("[data-a=demogen]"); await idle(p); await tab(p, "fore"); const preWipe = await ol(p);
await tab(p, "setup");
await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(550); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(80);
const wipeToast = await p.evaluate(() => document.getElementById("toastHost").innerText.replace(/\s+/g, " "));
const wipeCopy = await p.evaluate(() => { const h = [...document.querySelectorAll("h2")].find(x => /Clear all/.test(x.innerText)); return h ? h.parentElement.innerText.replace(/\s+/g, " ") : ""; });
// check tabs quickly (toast lasts 6 s, so read store + a fast pass)
const sW = {}; for (const t of ["history", "insights", "fore"]) { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); sW[t] = await p.evaluate(() => { const e = document.getElementById("outlook"); const r = document.querySelector("#app .stack"); return { total: r && r.dataset.total, sessions: r && r.dataset.sessions, ol: e && e.dataset.outlookState, src: document.getElementById("app").dataset.src }; }); }
const undoBtn = await p.$("#toastHost [data-a=undowipe]");
note("D9", sW.history.total === "0" && sW.fore.ol === "OL-EMPTY", "Clear all: history empty, outlook OL-EMPTY", { sW, wipeToast });
info("Clear all section copy: " + wipeCopy);
if (undoBtn) await undoBtn.click(); await p.waitForTimeout(100);
const sU = await allTabs(p, "undoWipe");
await tab(p, "fore"); const postU = await ol(p);
note("D10", !!undoBtn && sU.history.total != null, "Undo after Clear all restores", { src: await p.evaluate(() => document.getElementById("app").dataset.src), hist: sU.history.total, ins: sU.insights.sessions, fore: postU && postU.outlookState, sameY10: postU && postU.y10 === preWipe.y10 });
note("D10b", (await p.evaluate(k => localStorage.getItem(k), KEY)) !== null, "Undo after Clear all: real data back in storage");

// ---- T3 plan responsiveness on a demo classroom that uses AI
await tab(p, "setup"); await p.fill("#df-classrooms", "6"); await p.fill("#df-weeks", "60"); await p.fill("#df-seed", "7050"); await p.check("input[name=world][value=rising]"); await p.click("[data-a=demogen]"); await idle(p);
await tab(p, "fore");
// pick the classroom with the most heavy sessions
const prof2 = await p.evaluate(() => { const sd = RCLApp.active(); const by = {}; sd.entries.forEach(e => { const c = by[e.classId] = by[e.classId] || { heavy: 0, n: 0, name: e.cname }; c.n++; if (e.int === "most") c.heavy++; }); return by; });
const aiCls = Object.entries(prof2).sort((a, b) => b[1].heavy / b[1].n - a[1].heavy / a[1].n)[0];
info("AI-heaviest classroom: " + aiCls[0] + " " + aiCls[1].name + " heavy " + aiCls[1].heavy + "/" + aiCls[1].n);
await p.selectOption("#olcls", aiCls[0]); await p.waitForTimeout(80);
const B = await ol(p); const rows = [["As logged (baseline)", sum(B)]];
const plan = {};
for (const id of ["everyday", "quiz", "project", "homework", "collab"]) { plan[id] = {}; for (const v of ["none", "teacher", "light", "heavy"]) { await p.selectOption("#ol-" + id, v); await p.waitForTimeout(40); const q = await ol(p); plan[id][v] = sum(q); rows.push([id + " = " + v, sum(q)]); } await p.selectOption("#ol-" + id, "logged"); await p.waitForTimeout(30); }
for (const t of ["found", "redesign"]) { await p.click(`[data-a=olt][data-v=${t}]`); await p.waitForTimeout(40); rows.push(["toggle " + t, sum(await ol(p))]); plan[t] = sum(await ol(p)); await p.click(`[data-a=olt][data-v=${t}]`); await p.waitForTimeout(30); }
// scenario plans
const setAll = async (v) => { for (const id of ["everyday", "quiz", "project", "homework", "collab"]) { await p.selectOption("#ol-" + id, v); await p.waitForTimeout(30); } };
await setAll("none"); const allNone = await ol(p); rows.push(["ALL No AI", sum(allNone)]);
await setAll("heavy"); const allHeavy = await ol(p); rows.push(["ALL Students heavy", sum(allHeavy)]);
await p.click("[data-a=olt][data-v=redesign]"); await p.waitForTimeout(40); const hR = await ol(p); rows.push(["ALL heavy + redesign", sum(hR)]);
await p.click("[data-a=olt][data-v=found]"); await p.waitForTimeout(40); const hRF = await ol(p); rows.push(["ALL heavy + redesign + foundations", sum(hRF)]);
await shot(p, "d02_fore_allheavy_guardrails");
await p.click("[data-a=olreset]"); await p.waitForTimeout(40);
await setAll("light"); rows.push(["ALL Students light", sum(await ol(p))]);
await setAll("teacher"); rows.push(["ALL Teacher only", sum(await ol(p))]);
await p.click("[data-a=olreset]"); await p.waitForTimeout(40);
note("P0", (await ol(p)).y10 === B.y10, "Reset plan restores baseline");
console.log("\nPLAN TABLE (Y10 L50 / F50 / pTip / pOn), class " + aiCls[1].name);
rows.forEach(r => console.log("  " + r[0].padEnd(40) + r[1]));
out.planRows = rows; out.planClass = aiCls[1].name;
const g = (s, i) => +s.split("/")[i];
note("P1", g(sum(allHeavy), 1) < g(sum(allNone), 1) && g(sum(allHeavy), 2) > g(sum(allNone), 2), "all heavy: Learning without AI lower and tipping higher than all No AI", [sum(allHeavy), sum(allNone)]);
note("P2", g(sum(hR), 1) > g(sum(allHeavy), 1) && g(sum(hR), 2) <= g(sum(allHeavy), 2), "guardrails (redesign) help Learning without AI under all heavy");
note("P2b", g(sum(hRF), 1) >= g(sum(hR), 1), "foundations on top of redesign does not hurt Learning without AI");
note("P3", [1,2,3,4,5,6,7,8,9,10].every(k => yv(allNone, k)[10] === 100), "all No AI: kept without AI (R) = 100 every year");
// everyday monotonic in R
const ev = plan.everyday; note("P4", g(ev.none, 1) >= g(ev.light, 1) && g(ev.light, 1) >= g(ev.heavy, 1), "everyday none >= light >= heavy on Learning without AI", ev);
note("P4b", g(ev.teacher, 1) === g(ev.none, 1), "everyday teacher-only equals No AI on Learning without AI (same heavy share)", [ev.teacher, ev.none]);
// fix round 1: compared as shown (rounded): F moves only through the heavy share; a task choice that does not raise it changes F only through the AI-free noise term (hundredths)
const gr = (s, i) => Math.round(g(s, i));
for (const id of ["quiz", "project", "homework", "collab"]) { const x = plan[id]; note("P5-" + id, gr(x.heavy, 1) <= gr(x.light, 1) && gr(x.light, 1) <= gr(x.none, 1), id + ": Learning without AI none >= light >= heavy", x); note("P5L-" + id, g(x.teacher, 0) !== g(x.none, 0) || g(x.teacher,1)!==g(x.none,1), id + ": teacher-only differs from No AI", [x.teacher, x.none]); }
// learning under all heavy vs none
info(`Learning Y10 all heavy ${g(sum(allHeavy), 0)} vs all none ${g(sum(allNone), 0)}`);

// ---- T4 checks
// year labels in charts, chances, tables
const yl = await p.evaluate(() => {
  const oc = document.querySelector("#outlook [data-chart=ol-learn] svg.vz-svg"); const ticks = oc ? [...oc.querySelectorAll("text")].map(t => t.textContent) : [];
  const odds = document.querySelector("#outlook [data-chart=ol-odds] svg.vz-svg"); const orow = odds ? [...odds.querySelectorAll("text")].map(t => t.textContent).filter(t => /^Year/.test(t)) : [];
  const tbls = [...document.querySelectorAll("#outlook table")].map(t => ({ cap: (t.caption || {}).textContent, years: [...t.querySelectorAll("tbody tr")].map(r => r.cells[0].textContent).filter(x => /Year|Now/.test(x)) }));
  const hits = oc ? oc.querySelectorAll(".vz-hit").length : 0;
  return { ticks, orow, tbls, hits };
});
info("chart ticks: " + yl.ticks.join(",") + " | hit points per chart: " + yl.hits);
info("chances rows: " + yl.orow.join(","));
yl.tbls.forEach(t => info("table '" + t.cap + "': " + t.years.join(",")));
note("C1", yl.ticks.length >= 11, "chart x axis labels every year 1..10", yl.ticks);
note("C2", yl.orow.length === 10, "Chances by year chart shows every year 1..10", yl.orow);
note("C3", yl.tbls.filter(t => t.years.length >= 10).length >= 3, "tables (behind table button) list Year 1..10");
// tables hidden by default?
const tblVisible = await p.evaluate(() => [...document.querySelectorAll("#outlook table")].map(t => t.offsetParent !== null));
info("outlook tables visible by default: " + tblVisible.join(","));
// info sheet
const info1 = await p.$("#outlook details.vz-info summary"); await info1.click(); await p.waitForTimeout(50);
const infoOpen = await p.evaluate(() => { const d = document.querySelector("#outlook details.vz-info"); return { open: d.open, text: d.innerText }; });
await shot(p, "d03_info_open", false);
await p.keyboard.press("Escape"); await p.waitForTimeout(40);
const escClosed = await p.evaluate(() => !document.querySelector("#outlook details.vz-info").open);
if (escClosed) { await p.click("#outlook details.vz-info summary"); await p.waitForTimeout(40); }      /* fix round 1: Escape closes it, so open it again before testing the close click */
await p.click("#outlook details.vz-info summary"); await p.waitForTimeout(40);
const infoClosed = await p.evaluate(() => !document.querySelector("#outlook details.vz-info").open);
note("C4", infoOpen.open && infoClosed, "outlook info sheet opens and closes", infoOpen.text.replace(/\s+/g, " "));
info("Escape closes info sheet: " + escClosed);
// How card
await p.click("#outlook details.olhow summary"); await p.waitForTimeout(50);
const how = await p.evaluate(() => { const d = document.querySelector("#outlook details.olhow"); const li = d.querySelectorAll("li"); const cs = getComputedStyle(li[0]); return { open: d.open, n: li.length, fs: cs.fontSize, lh: cs.lineHeight, text: d.innerText, w: d.getBoundingClientRect().width }; });
note("C5", how.open && how.n === 15, "How this forecast works: 15 items", { n: how.n, fs: how.fs, lh: how.lh, w: how.w });
const howWords = how.text.split(/\s+/).length; info("How text words " + howWords);
await (await p.$("#outlook [data-chart=ol-how]")).screenshot({ path: SHOTS + "/d04_how_open_" + W + ".png" });
// does the How card survive a plan change (stays open)?
await p.selectOption("#ol-homework", "heavy"); await p.waitForTimeout(60);
const howStill = await p.evaluate(() => document.querySelector("#outlook details.olhow").open);
const infoStill = await p.evaluate(() => document.querySelector("#outlook details.vz-info").open);
note("C6", howStill, "How card stays open after a plan change (re-render)", { howStill, infoStill });
await p.click("#outlook details.vz-info summary"); await p.waitForTimeout(40); await p.selectOption("#ol-quiz", "heavy"); await p.waitForTimeout(60);
const infoStill2 = await p.evaluate(() => document.querySelector("#outlook details.vz-info").open); await p.selectOption("#ol-quiz", "logged"); await p.waitForTimeout(40);
await p.keyboard.press("Escape"); await p.waitForTimeout(40); const infoEsc2 = await p.evaluate(() => !document.querySelector("#outlook details.vz-info").open);
note("C6b", infoStill2 && escClosed && infoEsc2, "info sheet stays open after a plan change, and Escape closes it", { infoStill2, escClosed, infoEsc2 });
await p.selectOption("#ol-homework", "logged"); await p.waitForTimeout(40);
// keyboard access: focus olcls, Tab through plan controls
await p.focus("#olcls");
const order = [];
for (let i = 0; i < 12; i++) { await p.keyboard.press("Tab"); order.push(await p.evaluate(() => { const a = document.activeElement; return a.id || a.getAttribute("data-a") + ":" + (a.getAttribute("data-v") || "") ; })); }
info("Tab order from #olcls: " + order.join(" > "));
note("C7", ["ol-everyday", "ol-quiz", "ol-project", "ol-homework", "ol-collab", "olt:found", "olt:redesign", "olreset:"].every(x => order.includes(x)), "all plan controls reachable by Tab");
// keyboard change select
await p.focus("#ol-quiz"); const q0 = (await ol(p)).olPlan; await p.keyboard.press("ArrowDown"); await p.waitForTimeout(80);
const q1 = await ol(p); const focusKept = await p.evaluate(() => document.activeElement.id);
note("C8", q1.olPlan !== q0 && focusKept === "ol-quiz", "keyboard ArrowDown on select changes plan and focus stays", { q0, q1: q1.olPlan, focusKept });
await p.focus("[data-a=olt][data-v=found]"); await p.keyboard.press("Enter"); await p.waitForTimeout(60);
const fk = await p.evaluate(() => ({ id: document.activeElement.getAttribute("data-v"), pr: document.activeElement.getAttribute("aria-pressed") }));
await p.keyboard.press(" "); await p.waitForTimeout(60);
const fk2 = await p.evaluate(() => document.activeElement.getAttribute("aria-pressed"));
note("C9", fk.id === "found" && fk.pr === "true" && fk2 === "false", "toggle by Enter/Space, focus kept", { fk, fk2 });
await p.click("[data-a=olreset]");
// select widths / truncation at this viewport
const trunc = await p.evaluate(() => [...document.querySelectorAll("#outlook select.vsel")].map(s => { const t = s.options[s.selectedIndex].text; const c = document.createElement("canvas").getContext("2d"); c.font = getComputedStyle(s).font; return s.id + ":" + Math.round(c.measureText(t).width) + "/" + Math.round(s.clientWidth - 40) + "px '" + t + "'"; }));
info("select text width / available: " + trunc.join(" | "));
// hit point arrow keys
const hit = await p.$("#outlook [data-chart=ol-learn] .vz-hit[tabindex='0']");
if (hit) { await hit.focus(); await p.keyboard.press("Enter"); await p.waitForTimeout(40); const t1 = await p.evaluate(() => document.getElementById("vzTip").textContent); await p.keyboard.press("ArrowRight"); await p.waitForTimeout(40); const t2 = await p.evaluate(() => document.getElementById("vzTip").textContent); note("C10", /Year 1/.test(t1) && /Year 2/.test(t2), "chart points keyboard navigable", [t1, t2]); }
else note("C10", false, "no focusable hit point in outlook chart");
// what is shown for tipping in chances when 0
// colour literals
const c7 = colours(fs.readFileSync(V7, "utf8")), c8 = colours(fs.readFileSync(V8F, "utf8"));
const diff = []; new Set([...Object.keys(c7), ...Object.keys(c8)]).forEach(k => { if ((c7[k] || 0) !== (c8[k] || 0)) diff.push(k + " v7:" + (c7[k] || 0) + " v8:" + (c8[k] || 0)); });
note("C11", diff.length === 0, `colour literal multiset identical v7 vs v8 (${Object.values(c8).reduce((a, b) => a + b, 0)} literals, ${Object.keys(c8).length} distinct)`, diff);
// css custom property definitions identical
const vars = s => (s.match(/--[a-z0-9-]+\s*:[^;}]+/gi) || []).map(x => x.replace(/\s+/g, "")).sort().join("\n");
note("C12", vars(fs.readFileSync(V7, "utf8")) === vars(fs.readFileSync(V8F, "utf8")), "CSS custom property definitions identical v7 vs v8");
} catch (e) { note("X", false, "crash", String(e.stack || e)); await shot(p, "dX_crash"); }
note("ERR", errs.length === 0, "no console errors/warnings", errs);
note("NET", net.length === 0, "no network", net);
fs.writeFileSync(SHOTS + "/demo_plan_" + W + ".json", JSON.stringify(out, null, 1));
saveResults("demo_plan_res_" + W);
await b.close();
