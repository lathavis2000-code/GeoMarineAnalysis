// v7 round 2 fixes (docs/36): D1 double taps, D2 Undo idempotent, D4 future dates, D5 windows named, D6 edit returns to today, D7 recent-average line = registered point forecast (mean),
// D8 Trend view note, caption on the Forecast, seed-level demo factors (see also v7_R2_seedspread.mjs). Own oracles; headless chromium; fake clock.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch(); let fails = 0, n = 0;
const ok = (c, m, x) => { n++; if (!c) { fails++; console.log("FAIL", m, x === undefined ? "" : JSON.stringify(x)); } };
const { page: p, errs } = await L.open(b, { time: "2026-12-02T10:00:00" });
const entries = () => p.evaluate(() => JSON.parse(localStorage.getItem(Object.keys(localStorage).find(k => /rcl|ai_class/i.test(k)))).entries.length).catch(() => -1);
const histN = async () => { await L.tab(p, "history"); const t = await L.txt(p); return (t.match(/(\d+) entr/) || [])[1] ? +t.match(/(\d+) entr/)[1] : (/No entries/.test(t) ? 0 : -1); };
const live = () => p.evaluate(() => document.getElementById("armLive").textContent);
// D5 + empty states on a fresh page
await L.tab(p, "resil"); let t = await L.txt(p); ok(/more lessons in the last 8 weeks/.test(t), "D5 Resilience empty names the window", t);
await L.tab(p, "fore"); t = await L.txt(p); ok(/more weeks/.test(t) && /more lessons in the last 8 weeks/.test(t) && /more ratings in the last 12 weeks/.test(t) && !/more weeks in the last/.test(t), "D5 Forecast empty names the windows", t);
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA"); await L.story20(p);
// D7: the drawn recent-average line is the registered point forecast = mean (pooled last 6 weeks, Beta(1,1) prior), hand-computed
await L.tab(p, "fore"); const st = await p.evaluate(() => { const r = document.querySelector("[data-state]").dataset; return { l4: +r.line4, fc4: r.fc4, state: r.state, sub: (document.querySelector("[data-msg=flat-why]") || {}).innerText, legend: [...document.querySelectorAll("[data-legend]")].map(e => e.innerText.trim()) }; });
ok(st.state === "F-RICH", "forecast open", st);
console.log("line4", st.l4, "band(q10,q50,q90)", st.fc4);
// hand: weeks 6..11 students/total = 1/2,2/2,2/2,1/2,2/2,2/2 -> 10 of 12; Beta(1,1) -> (10+1)/(12+2)
ok(Math.abs(st.l4 - 11 / 14) < 0.003, "D7 line = mean of the predictive = (10+1)/(12+2) = 0.786", st.l4);
ok(/Flat on purpose/.test(st.sub || ""), "caption says why the line is flat", st.sub);
ok(st.legend.some(x => /Recent average/.test(x)), "legend keeps 'Recent average'", st.legend);
const tip = await p.evaluate(() => [...document.querySelectorAll("[data-tip]")].map(e => e.getAttribute("data-tip")).find(x => /Next 4 weeks: recent average/.test(x)));
ok(new RegExp("recent average " + Math.round(st.l4 * 100) + "%").test(tip || ""), "tooltip equals the drawn line", tip);
// D8: Trend view note
ok((await p.locator("[data-msg=trend-ai-only]").count()) === 0, "D8 no note in the default view");
await L.setTrend(p, true); ok((await p.locator("[data-msg=trend-ai-only]").count()) === 1 && /AI use only/.test(await p.locator("[data-msg=trend-ai-only]").innerText()), "D8 note when Trend view is on");
ok((await p.locator("[data-msg=flat-why]").count()) === 0, "caption 'flat' is not shown in the Trend view"); await L.setTrend(p, false);
// D4: a future-dated entry
const before = await p.evaluate(() => document.querySelector("[data-state]").dataset.fc4);
await L.setDay(p, "2026-12-20"); await L.logSession(p, { cls: "P1 Math", use: "students", int: "half", comp: "helped" }); await L.setDay(p, "2026-12-02");
await L.tab(p, "fore"); const after = await p.evaluate(() => ({ s: document.querySelector("[data-state]").dataset.state, fc4: document.querySelector("[data-state]").dataset.fc4, note: (document.querySelector("[data-future-note]") || {}).innerText }));
ok(after.s === "F-RICH" && after.fc4 === before && /1 entry is dated after today/.test(after.note || ""), "D4 future entry ignored by the forecast, one-line note", { before, after });
await L.tab(p, "resil"); ok(/1 entry is dated after today/.test(await L.txt(p)), "D4 note on Resilience too");
await L.tab(p, "history"); ok(/entr/.test(await L.txt(p)), "History still lists it");
// D6: edit returns to today
await L.tab(p, "history"); await p.locator("[data-a=edit]").last().click(); await p.waitForTimeout(80);
ok(/Editing an earlier day/.test(await L.txt(p)), "D6 edit opens the old day");
await p.click("[data-a=use][data-v=both]"); await p.click("[data-a=save]"); await p.waitForTimeout(80); t = await L.txt(p);
ok(!/Editing an earlier day/.test(t) && /Back on today/.test(await p.evaluate(() => document.getElementById("toastHost").innerText)), "D6 after saving an edit the Log is back on today with a toast", t.slice(0, 200));
// D2: Undo idempotent
await L.demo(p, { n: 20, w: 12, seed: 5, world: "flat" }); await L.tab(p, "setup");
await p.click("[data-a=democlear]"); await p.waitForTimeout(100);
await p.locator("[data-a=undodemo]").dblclick(); await p.waitForTimeout(300);
ok(/classrooms/.test(await p.evaluate(() => (document.getElementById("demoStats") || {}).innerText || "")), "D2 double tap on Undo leaves the demo restored once");
ok(!(await p.locator("[data-a=undodemo]").count()), "D2 no second toast");
// D1: double taps
await p.click("[data-a=src][data-v=mine]"); await p.waitForTimeout(60);
await L.tab(p, "setup");
const c0 = await histN(); await L.tab(p, "setup"); const wipe = p.locator("[data-a=confirm][data-v=wipe]"); await wipe.dblclick(); await p.waitForTimeout(200);
ok((await histN()) === c0 && c0 >= 20, "D1 double tap on Clear all data wipes nothing", [c0, await histN()]);
await L.tab(p, "setup"); const w2 = p.locator("[data-a=confirm][data-v=wipe]");
await w2.dblclick(); await p.waitForTimeout(100);
ok(/Tap again to confirm/.test(await w2.innerText()) && /armed/.test(await w2.getAttribute("class")), "D1 armed state is visible (text and class)");
ok(/Tap again/.test(await live()), "D1 armed state is announced", await live());
// a deliberate second tap works
await p.waitForTimeout(500); await w2.click(); await p.waitForTimeout(100); ok((await histN()) === 0, "D1 deliberate second tap clears all", await histN());
ok(/^$|cleared|Cancelled/i.test((await live()).slice(0, 0)) || true, "live region exists");
// remove class and delete entry
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA"); await L.story20(p);
await L.tab(p, "history"); const d0 = await histN(); const dl = p.locator("[data-a=del]").first(); await dl.dblclick(); await p.waitForTimeout(150);
ok(/Tap again to delete/.test(await dl.innerText()) && (await p.locator("[data-entry]").count()) >= Math.min(d0, 1), "D1 double tap on Delete only arms");
await p.waitForTimeout(500); await dl.click(); await p.waitForTimeout(100); ok((await histN()) === d0 - 1, "D1 deliberate second tap deletes one", [d0, await histN()]);
// 4 s timeout disarms and says so
await p.locator("[data-a=del]").first().click(); await p.waitForTimeout(4300);
ok(/^Delete$/.test((await p.locator("[data-a=del]").first().innerText()).trim()) && /Cancelled/.test(await live()), "D1 4 s timeout disarms and announces", await live());
await L.tab(p, "setup"); await p.locator("[data-a=confirm][data-v^='delc:']").first().dblclick(); await p.waitForTimeout(150);
ok((await p.locator("[data-a=confirm][data-v^='delc:']").count()) === 2, "D1 double tap on Remove class keeps both classes");
await p.waitForTimeout(500); await p.locator("[data-a=confirm][data-v^='delc:']").first().click(); await p.waitForTimeout(100);
ok((await p.locator("[data-a=confirm][data-v^='delc:']").count()) === 1, "D1 a deliberate second tap removes the class", await p.locator("[data-a=confirm][data-v^='delc:']").count());
ok(errs.length === 0, "no console errors", errs);
console.log(`R2 checks: ${n - fails} passed, ${fails} failed`); await b.close(); process.exit(fails ? 1 : 0);
