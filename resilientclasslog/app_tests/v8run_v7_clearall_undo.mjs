// docs/37: Clear all data has an Undo; with the round-2 double-tap guards (docs/36) a quick double tap still clears or deletes nothing.
import * as L from "./v8run_v7_V_lib.mjs";
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log("FAIL:", m); } };
const b = await L.chromium.launch();
const { page: p, errs } = await L.open(b, { time: "2026-12-02T10:00:00" });
const stored = () => p.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed") || "null"));
const toastText = () => p.evaluate(() => document.getElementById("toastHost").innerText);
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
await L.story20(p);
ok((await stored()).entries.length === 20, "setup: 20 entries");
// D1: double taps
await L.tab(p, "setup"); await p.locator("[data-a=confirm][data-v=wipe]").dblclick(); await p.waitForTimeout(150);
ok((await stored()).entries.length === 20 && (await stored()).classes.length === 2, "double tap on Clear all clears nothing");
ok(/Tap again/.test(await p.textContent("[data-v=wipe]")), "double tap on Clear all leaves it armed");
await L.tab(p, "log"); await L.tab(p, "setup");
const rc = p.locator("[data-a=confirm][data-v^='delc:']").first(); await rc.dblclick(); await p.waitForTimeout(150);
ok((await stored()).classes.length === 2, "double tap on Remove class removes nothing");
await L.tab(p, "history"); const del = p.locator("[data-a=del]").first(); await del.dblclick(); await p.waitForTimeout(150);
ok((await stored()).entries.length === 20, "double tap on Delete removes nothing");
await p.waitForTimeout(700); await del.click(); await p.waitForTimeout(100);
ok((await stored()).entries.length === 19, "a deliberate second tap still deletes");
// Clear all with two deliberate taps, then Undo
await L.tab(p, "setup"); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(700); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(100);
ok((await stored()).entries.length === 0 && (await stored()).classes.length === 0, "two deliberate taps clear all");
ok(/All data cleared/.test(await toastText()) && !!(await p.$("[data-a=undowipe]")), "Clear all toast has Undo");
await p.locator("[data-a=undowipe]").dblclick(); await p.waitForTimeout(150);
const back = await stored();
ok(back.entries.length === 19 && back.classes.length === 2, "Undo brings back 19 entries and 2 classes (double tap on Undo is safe)");
await L.tab(p, "history"); ok(/19 entries/.test(await L.txt(p)), "History shows 19 after Undo");
await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length); await L.tab(p, "history");
ok(/19 entries/.test(await L.txt(p)), "Undo is saved (19 after reload)");
// Undo expires
await L.tab(p, "setup"); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(700); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(6300);
ok(!(await p.$("[data-a=undowipe]")) && (await stored()).entries.length === 0, "Undo disappears after 6 s and the data stay cleared");
// Clear all from Demo source, then Undo restores the demo too
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA"); await L.story20(p);
await L.demo(p, { n: 20, w: 12, seed: 5, world: "flat" });
const statsBefore = await p.evaluate(() => document.getElementById("demoStats").innerText);
await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(700); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(100);
ok(!(await p.$("#demoStats")), "Clear all from demo removes the demo");
await p.click("[data-a=undowipe]"); await p.waitForTimeout(150); await L.tab(p, "setup");
ok((await p.evaluate(() => (document.getElementById("demoStats") || {}).innerText)) === statsBefore && (await stored()).entries.length === 20, "Undo restores the demo and my 20 entries");
// D2: double tap on Undo after Clear demo does not clear again
await p.waitForTimeout(700); await p.click("[data-a=democlear]"); await p.waitForTimeout(100);
await p.locator("[data-a=undodemo]").dblclick(); await p.waitForTimeout(150); await L.tab(p, "setup");
ok(!!(await p.$("#demoStats")) && (await p.evaluate(() => document.querySelector("[data-a=src][aria-pressed=true]").innerText)) === "Demo", "double tap on Undo restores the demo once");
ok(errs.length === 0, "no console errors " + errs);
await b.close();
console.log(`v7_clearall_undo: ${pass} passed, ${fail} failed`); process.exit(fail ? 1 : 0);
