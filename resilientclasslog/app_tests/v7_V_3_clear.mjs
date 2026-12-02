// Verifier step 3/4: the user's clear commands and the tab sync, replayed with real clicks.
import * as L from "./v7_V_lib.mjs";
import fs from "fs";
const b = await L.chromium.launch();
const { page: p, errs, net } = await L.open(b, { time: "2026-12-02T10:00:00" });
const show = o => console.log(JSON.stringify(o.sum, null, 0));
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
await L.story20(p);
const lsBefore = await L.ls(p);
let o = await L.observe(p, "A1 my data (20 sessions)"); show(o); const mineSum = o.sum;
// generate demo 200 -> what source is active?
await L.demo(p, { n: 200, w: 40, seed: 7, world: "rising" });
o = await L.observe(p, "A2 after Make demo data (200)", { shots: "A2" }); show(o);
const lsDemo = await L.ls(p); L.note("A2-ls", JSON.stringify(lsBefore) === JSON.stringify(lsDemo), "demo never written to localStorage", { lsBefore, lsDemo });
// Log read-only in demo?
await L.tab(p, "log"); console.log("LOG in demo:\n" + (await L.txt(p)));
L.note("A2-log", !(await p.$("[data-a=class]")), "Log offers no class buttons in demo");
// switch to My data with the switch
await p.click("[data-a=src][data-v=mine]"); await p.waitForTimeout(100);
o = await L.observe(p, "A3 switch to My data"); show(o);
L.note("A3-same", ["log","history","insights","resil","fore"].every(k => o.sum[k] === mineSum[k]), "My data identical to before the demo (all tabs)", { now: o.sum, was: mineSum });
// switch back to demo (still held?) 
await p.click("[data-a=src][data-v=demo]"); await p.waitForTimeout(100);
o = await L.observe(p, "A4 switch to Demo again"); show(o);
// Clear demo data from Setup (single tap?)
await L.tab(p, "setup");
const before = await L.txt(p);
await p.click("[data-a=democlear]"); await p.waitForTimeout(150);
console.log("TOAST after Clear demo:", await p.evaluate(() => (document.getElementById("toastHost") || {}).innerText));
// Undo straight away (it lasts about 6 s), double tapped
const undo = p.locator("[data-a=undodemo]");
await undo.click(); await p.waitForTimeout(200);
o = await L.observe(p, "A6 Undo (one tap)"); show(o);
L.note("A6", o.sum.srcPressed === "Demo" && o.sum.demoStats && /33,229/.test(o.sum.demoStats) && o.sum.insights.startsWith("33,229"), "Undo (double tap) brings the same demo back, source Demo", o.sum);
await L.tab(p, "setup"); await p.click("[data-a=democlear]"); await p.waitForTimeout(150);
console.log("waiting for the undo toast to expire..."); await p.waitForTimeout(7000);
console.log("undo buttons after 7 s:", await p.locator("[data-a=undodemo]").count());
o = await L.observe(p, "A5 after Clear demo data"); show(o);
L.note("A5-same", ["log","history","insights","resil","fore"].every(k => o.sum[k] === mineSum[k]) && o.sum.setupDemo === "no demo" && o.sum.srcPressed === "My data" && o.sum.ribbons === "------", "Clear demo: My data back, no ribbon, no demo card", { now: o.sum });
console.log("LS after clear demo", JSON.stringify(await L.ls(p)));
// History in demo (need a demo again)
await L.demo(p, { n: 20, w: 40, seed: 7, world: "rising" });
await L.tab(p, "history"); console.log("HISTORY demo:\n" + (await L.txt(p)).split("\n").slice(0, 30).join("\n"));
// A7: double tap on Make demo data, double tap on Clear demo
await L.tab(p, "setup");
await p.dblclick("[data-a=democlear]"); await p.waitForTimeout(200);
o = await L.observe(p, "A7 double tap Clear demo"); show(o);
L.note("A7", o.sum.srcPressed === "My data" && o.sum.history === "20 entries", "double tap on Clear demo clears once, My data intact", o.sum);
// regenerate then Clear all data
await L.demo(p, { n: 20, w: 12, seed: 3, world: "falling" });
o = await L.observe(p, "B1 new demo 20x12 falling"); show(o);
await L.tab(p, "setup");
const wipe = p.locator("[data-a=confirm][data-v=wipe]");
await wipe.click(); await p.waitForTimeout(100);
console.log("after tap 1:", await p.evaluate(() => document.getElementById("wipeLine").innerText), "| button:", await wipe.innerText());
o = await L.observe(p, "B2 after ONE tap on Clear all"); show(o);
L.note("B2", o.sum.history === "20 entries" || o.sum.srcPressed === "Demo", "one tap on Clear all removes nothing", o.sum);
await L.tab(p, "setup");
await p.locator("[data-a=confirm][data-v=wipe]").click(); await p.waitForTimeout(80);
const w2 = await p.locator("[data-a=confirm][data-v=wipe]").innerText(); console.log("button text armed:", w2);
await p.locator("[data-a=confirm][data-v=wipe]").dblclick(); await p.waitForTimeout(250);
console.log("TOAST after wipe:", await p.evaluate(() => (document.getElementById("toastHost") || {}).innerText));
console.log("LS after Clear all", JSON.stringify(await L.ls(p)), await p.evaluate(() => JSON.stringify(Object.keys(localStorage).map(k => [k, localStorage.getItem(k).slice(0, 150)]))));
o = await L.observe(p, "B3 after Clear all", { shots: "B3" }); show(o);
for (const t of ["log","history","insights","resil","fore"]) console.log("--- " + t + ":\n" + o.r[t]);
await L.tab(p, "setup"); console.log("--- setup top:\n" + (await L.txt(p)).split("\n").slice(0, 40).join(" | "));
// reload persistence
await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length); 
o = await L.observe(p, "B4 after reload"); show(o);
console.log("errs", errs, "net", net);
await b.close();
