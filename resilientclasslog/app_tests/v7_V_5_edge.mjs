// Verifier step 5: edge cases, replayed through the UI.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const { page: p, errs, net, ctx } = await L.open(b, { time: "2026-12-02T10:00:00" });
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
await L.story20(p);
const histList = async () => { await L.tab(p, "history"); return (await L.txt(p)).split("\n").filter(l => /^(Mon|Tues|Wednes|Thurs|Fri|Satur|Sun)day, /.test(l)); };
const histFull = async () => { await L.tab(p, "history"); return (await L.txt(p)); };
// (a) edit keeps position
const h0 = await histFull(); const l0 = await histList();
const row = p.locator("[data-a=edit]").nth(6); await row.click(); await p.waitForTimeout(100);
const screen = await L.txt(p);
console.log("EDIT screen first lines:", screen.split("\n").slice(3, 14).join(" | "));
await L.shot(p, "E_edit_screen", false);
await p.click("[data-a=comp][data-v=hindered]"); await p.click("[data-a=save]"); await p.waitForTimeout(80);
await L.tab(p, "log"); const afterEditLog = (await L.txt(p)).split("\n").slice(3, 7).join(" | "); console.log("Log tab right after saving an edit:", afterEditLog); await L.shot(p, "E_log_after_edit", false);
const backBtn = p.locator("[data-a=today]"); if (await backBtn.count()) await backBtn.click(); await p.waitForTimeout(60);
const h1 = await histFull(); const l1 = await histList();
console.log("history dates same order after edit:", JSON.stringify(l0) === JSON.stringify(l1), "| count", l1.length, "| text changed:", h0 !== h1);
L.note("E-edit", JSON.stringify(l0) === JSON.stringify(l1) && h0 !== h1 && /entries/.test(h1), "edit keeps position, changes the text, count unchanged", { l0: l0.slice(0, 8), l1: l1.slice(0, 8) });
// (b) delete: two taps; undo (no tab switch between the taps: switching tab disarms)
await L.tab(p, "history");
const d0 = (await histList()).length; const topRow = (await histList())[0];
const firstDel = () => p.locator("[data-a=del], [data-a=confirm]").filter({ hasText: /Delete|Tap again/ }).first();
await firstDel().click(); await p.waitForTimeout(60);
const lab1 = await firstDel().innerText(); const mid = (await L.txt(p)).match(/(\d+) entr/)[0];
console.log("tap 1: button now reads:", JSON.stringify(lab1), "| count", mid);
await L.shot(p, "E_delete_armed", false);
await p.waitForTimeout(500); await firstDel().click(); await p.waitForTimeout(100);       // round 2 (D1): a second tap within 450 ms of arming is ignored
const d1 = (await L.txt(p)).match(/(\d+) entr/)[0];
console.log("tap 2: count", d1, "| toast:", (await p.evaluate(() => document.getElementById("toastHost").innerText)).replace(/\n/g, " "), await p.evaluate(() => [...document.querySelectorAll("#toastHost button")].map(b => b.getAttribute("data-a"))));
const und = p.locator("#toastHost button").first(); if (await und.count()) { await und.click(); await p.waitForTimeout(120); }
const d2 = (await L.txt(p)).match(/(\d+) entr/)[0]; console.log("after Undo:", d2, "| top row restored:", (await histList())[0] === topRow);
L.note("E-del", /^19 entr/.test(d1) && /^19 entr/.test(d2) && /^20 entr/.test(mid), "Delete: tap 1 arms (nothing removed), tap 2 removes one (the toast has no Undo for a delete, as documented in docs/35)", { d0, mid, d1, d2 });
// double tap on Delete: must remove only ONE entry
await L.tab(p, "history"); await firstDel().dblclick(); await p.waitForTimeout(150); const d3 = (await L.txt(p)).match(/(\d+) entr/)[0]; console.log("double tap on Delete ->", d3);
L.note("E-del2", /^(19|20) entr/.test(d3), "double tap on Delete removes at most one entry", { d3 });
if (/^19 entr/.test(d3)) { const u = p.locator("#toastHost button").first(); if (await u.count()) await u.click(); await p.waitForTimeout(100); }
// (c) school rule change add/remove
await L.tab(p, "setup");
await p.click("[data-a=addevent][data-v=ban], [data-a=addevent]"); await p.waitForTimeout(80);
console.log("rules:", (await L.txt(p)).split("School AI rule changed")[1].slice(0, 220).replace(/\n/g, " | "));
await L.tab(p, "resil"); const rr = await L.txt(p); console.log("Resilience with rule change (first 8 lines):", rr.split("\n").slice(0, 8).join(" | "));
await L.tab(p, "setup");
const de = p.locator("[data-a=delevent]"); console.log("delevent buttons", await de.count());
await de.first().click(); await p.waitForTimeout(500); await p.locator("[data-a=delevent]").first().click(); await p.waitForTimeout(100);
console.log("rules after remove:", (await L.txt(p)).split("School AI rule changed")[1].slice(0, 220).replace(/\n/g, " | "));
// (d) future dates + Insights ranges
await L.setDay(p, "2026-12-20"); await L.logSession(p, { cls: "P1 Math", use: "students", int: "half", comp: "helped" });   // Dec 20 entry
await L.setDay(p, "2026-12-02");
await L.tab(p, "insights");
for (const r of [/Last 7/, /Last 30/, /All time/]) { await p.getByRole("button", { name: r }).click(); await p.waitForTimeout(60); const t = await L.txt(p); console.log("INSIGHTS", String(r), "->", (t.match(/([\d,]+)\nClass sessions? logged/) || [])[1], "| notes:", (t.match(/[^\n]*dated after today[^\n]*/) || ["(none)"])[0]); }
await L.shot(p, "E_insights_future", false);
await L.tab(p, "history"); console.log("HISTORY count:", (await L.txt(p)).match(/(\d+) entr/)[0], "first row:", (await histList())[0]);
await L.tab(p, "resil"); console.log("RESIL headline with future entry:", (await L.txt(p)).split("\n").find(l => /^AI in/.test(l)));
await L.tab(p, "fore"); { const s = await L.forecastSnap(p); console.log("FORE with future entry: state", s.state, "| text:", s.text.split("\n").slice(0, 14).join(" | ")); await L.shot(p, "E_fore_future", false); }
// (e) unclassified entries: take backup, blank band/subject for 3 entries, restore
await L.tab(p, "setup"); await p.click("[data-a=exportjson]"); await p.waitForTimeout(100);
const backup = await p.inputValue("#exportBox"); const J = JSON.parse(backup);
console.log("backup keys", Object.keys(J), "entries", (J.entries || (J.data && J.data.entries) || []).length);
const ents = J.entries || J.data.entries; for (let i = 0; i < 3; i++) { delete ents[i].band; delete ents[i].subject; }
await p.fill("#restoreBox", JSON.stringify(J)); await p.click("[data-a=restore]"); await p.waitForTimeout(60); await p.click("[data-a=restore]"); await p.waitForTimeout(150);
console.log("TOAST/restore:", await p.evaluate(() => document.getElementById("toastHost").innerText));
await L.tab(p, "history"); console.log("HISTORY:", (await L.txt(p)).match(/(\d+) entr/)[0]);
await L.tab(p, "resil"); const rt = await L.txt(p); console.log("RESIL notice:", (rt.match(/[^\n]*no grade or subject[^\n]*/) || ["(none)"])[0], "| words", L.words(rt));
await L.shot(p, "E_unclassified_resil", false);
await L.tab(p, "fore"); const ft = await L.txt(p); console.log("FORE notice:", (ft.match(/[^\n]*no grade or subject[^\n]*/) || ["(none)"])[0], "| words", L.words(ft));
await L.shot(p, "E_unclassified_fore", false);
await L.tab(p, "insights"); console.log("INSIGHTS all:", (await L.txt(p)).match(/([\d,]+)\nClass sessions? logged/)[1]);
// (f) reload persistence
const keyBefore = await L.ls(p); await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length);
await L.tab(p, "history"); console.log("after reload HISTORY:", (await L.txt(p)).match(/(\d+) entr/)[0], JSON.stringify(keyBefore) === JSON.stringify(await L.ls(p)));
// (g) demo does not survive reload
await L.demo(p, { n: 5, w: 12, seed: 2, world: "rising" }); await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length);
console.log("after reload with demo on -> source:", await p.evaluate(() => document.querySelector("[data-a=src][aria-pressed=true]").innerText));
// (h) two tabs
const p2 = await ctx.newPage(); await p2.goto(p.url()); await p2.waitForFunction(() => document.getElementById("app").children.length);
await p2.clock.install({ time: new Date("2026-12-02T10:00:00") }).catch(()=>{});
await L.tab(p, "history"); const c0 = (await L.txt(p)).match(/(\d+) entr/)[0];
await L.setDay(p, "2026-12-02"); await L.logSession(p, { cls: "P2 ELA", use: "students", int: "little", comp: "same" });
await p.waitForTimeout(300);
await L.tab(p2, "history"); const c2 = (await L.txt(p2)).match(/(\d+) entr/)[0];
await L.tab(p, "history"); const c1 = (await L.txt(p)).match(/(\d+) entr/)[0];
console.log("two tabs: before", c0, "| tab A after log", c1, "| tab B", c2);
L.note("E-two", c1 === c2 && c1 !== c0, "second browser tab sees the new session", { c0, c1, c2 });
console.log("errs", errs, "net", net);
await b.close();
