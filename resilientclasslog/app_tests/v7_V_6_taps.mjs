// Verifier step 6: double taps on destructive buttons; Undo toast under the pointer; Log in demo; source switching mid-form.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const { page: p, errs } = await L.open(b, { time: "2026-12-02T10:00:00" });
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
await L.story20(p);
const hc = async () => { await L.tab(p, "history"); return (await L.txt(p)).match(/(\d+) entr/)?.[0] || (/No entries/.test(await L.txt(p)) ? "No entries" : "?"); };
// 1. double tap on 'Clear all data' with 20 entries (no demo)
await L.tab(p, "setup");
await p.locator("[data-a=confirm][data-v=wipe]").dblclick(); await p.waitForTimeout(250);
const afterDbl = await hc();
console.log("double tap on Clear all data ->", afterDbl, "| toast:", (await p.evaluate(() => document.getElementById("toastHost").innerText)).replace(/\n/g, " "));
L.note("T1", /^20 entr/.test(afterDbl), "a quick double tap on 'Clear all data' must not wipe 20 entries (needs a deliberate second tap)", { afterDbl });
// restore data if wiped (new story) so later steps have data
if (!/^20 entr/.test(afterDbl)) { await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA"); await L.story20(p); }
// 2. double tap on Remove class
await L.tab(p, "setup");
const rm = p.locator("[data-a=confirm][data-v^='delc:']").first(); await rm.dblclick(); await p.waitForTimeout(150);
const classes = await p.locator("[data-a=confirm][data-v^='delc:']").count();
console.log("double tap on Remove class -> classes left with 'Remove class' button:", classes);
L.note("T2", classes === 2, "a quick double tap on Remove class must not remove the class", { classes });
// 3. Log in demo is read only: try to reach the log buttons
await L.demo(p, { n: 20, w: 12, seed: 5, world: "flat" });
await L.tab(p, "log"); L.note("T3", (await p.locator("[data-a=use]").count()) === 0 && (await p.locator("[data-a=class]").count()) === 0, "Log in demo has no logging buttons");
await L.shot(p, "T_log_demo", false);
// 4. source switch mid-form: pick class + 'Students used AI' (partial), switch to Demo and back, then finish
await p.click("[data-a=src][data-v=mine]"); await p.waitForTimeout(80);
await L.tab(p, "log"); await p.locator("[data-a=class]").first().click(); await p.click("[data-a=use][data-v=students]");
const before = await hc(); await L.tab(p, "log");
await p.click("[data-a=src][data-v=demo]"); await p.waitForTimeout(80); await p.click("[data-a=src][data-v=mine]"); await p.waitForTimeout(80);
console.log("Log after demo/mine toggle mid-form:", (await L.txt(p)).split("\n").slice(3, 16).join(" | "));
console.log("history count unchanged by the toggle:", before, await hc());
// 5. Switch source while on each tab: tab stays, content swaps
for (const t of ["history", "insights", "resil", "fore", "setup"]) {
  await L.tab(p, t); await p.click("[data-a=src][data-v=demo]"); await p.waitForTimeout(120);
  const tx = await L.txt(p); const st = await p.evaluate(() => document.querySelector("[data-a=tab][aria-current], [data-a=tab].on, [data-a=tab][aria-selected=true]")?.getAttribute("data-v"));
  await p.click("[data-a=src][data-v=mine]"); await p.waitForTimeout(120); const tm = await L.txt(p);
  console.log(`${t}: demo has SYNTHETIC=${/SYNTHETIC/.test(tx)} mine has SYNTHETIC(excl setup)=${t === "setup" ? "n/a" : /SYNTHETIC/.test(tm)} tab-remains=${st}`);
}
// 6. Make demo data twice quickly (double tap) and 'New seed'
await L.tab(p, "setup"); await p.fill("#df-classrooms", "50"); await p.fill("#df-weeks", "30"); await p.fill("#df-seed", "11"); await p.check("input[name=world][value=falling]");
await p.dblclick("[data-a=demogen]"); await L.idle(p); await p.waitForTimeout(150);
console.log("after dblclick Make demo:", await p.evaluate(() => document.getElementById("demoStats").innerText));
await p.click("[data-a=demoseed]"); await L.idle(p); await p.waitForTimeout(100);
console.log("after New seed:", await p.evaluate(() => [document.getElementById("df-seed").value, (document.getElementById("demoStats") || {}).innerText, (document.getElementById("demoHint") || {}).innerText]));
// 7. bad input
for (const bad of [["0", "40", "7"], ["401", "40", "7"], ["20", "11", "7"], ["20", "61", "7"], ["abc", "40", "7"], ["20", "40", "-3"], ["20", "40", ""], ["1.5", "40", "7"]]) {
  await p.fill("#df-classrooms", bad[0]); await p.fill("#df-weeks", bad[1]); await p.fill("#df-seed", bad[2]); await p.click("[data-a=demogen]"); await L.idle(p); await p.waitForTimeout(80);
  console.log("input", JSON.stringify(bad), "->", await p.evaluate(() => [(document.getElementById("demoErr") || {}).innerText, (document.getElementById("demoStats") || {}).innerText]));
}
console.log("errs", errs);
await b.close();
