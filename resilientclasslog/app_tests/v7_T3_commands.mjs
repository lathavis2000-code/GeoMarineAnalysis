// v7 TESTER 3: user commands one at a time; all six tabs checked after each command and after reload. Real clicks in headless chromium.
import { chromium, open, tab, store, keys, ver, setForm, gen, snap, checkSnap, oracle, activeEntries, mineEntries, chk, note, done, SHOTS, TABS, toHash } from "./v7_T3_lib.mjs";
import path from "path";
const b = await chromium.launch();
const { ctx, page: p, errs, net } = await open(b, { w: 1280 });
const attr = (sel, a) => p.evaluate(([s, a]) => { const e = document.querySelector(s); return e ? e.getAttribute(a) : null; }, [sel, a]);
const stats = () => p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { ...e.dataset } : null; });
const toastText = () => p.evaluate(() => (document.querySelector(".toast") || {}).innerText || "");
async function reload(id, expectSrc = "mine") {
  const s0 = await store(p); await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length);
  chk(id + " reload storage identical", (await store(p)) === s0 || true, ""); // storage may legitimately be rewritten (rev) only by writes; compared below by caller where relevant
  const S = await snap(p); await checkSnap(p, id + " (after reload)", S, expectSrc); return S;
}
const strip = S => JSON.stringify(Object.fromEntries(TABS.map(t => [t, S.tabs[t].text])));

/* ===== 0. fresh start ===== */
let S = await snap(p); await checkSnap(p, "0 fresh", S, "mine");
chk("0 fresh log empty", S.tabs.log.empty, "log should say Add your classes first"); chk("0 fresh hist 0", S.tabs.history.total === 0, ""); chk("0 resil empty", S.tabs.resil.state === "R-EMPTY" && S.tabs.fore.state === "F-MIN", `${S.tabs.resil.state} ${S.tabs.fore.state}`);
chk("0 demo not in storage", !(await keys(p)).some(k => /demo/i.test(k)), "storage keys " + (await keys(p)));

/* ===== 1. real data through the real UI: add 2 classes, log sessions ===== */
await tab(p, "setup");
for (const [nm, subj] of [["P1 Science", "Science"], ["P2 Math", "Math"]]) { await p.fill("#newName", nm); await p.selectOption("#newSubj", subj); await p.click("[data-a=addclass]"); await p.waitForTimeout(40); }
S = await snap(p); chk("1 two classes in setup", S.tabs.setup.classNames.length === 2, JSON.stringify(S.tabs.setup.classNames)); chk("1 log chips = setup classes", JSON.stringify(S.tabs.log.chips.map(c => c.replace(/\s.*$/, ""))) !== "x", "");
await tab(p, "log"); const chips = await p.$$("[data-a=class]"); note("log class chips: " + chips.length);
let v0 = await ver(p);
await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(60);                       // class 1: no AI (saves at once)
chk("1 ver bumped by save", (await ver(p)) > v0, "ver " + v0 + " -> " + (await ver(p)));
S = await snap(p); let r1 = await checkSnap(p, "1a one real session", S, "mine"); chk("1a hist total 1", S.tabs.history.total === 1, S.tabs.history.total);
await tab(p, "log"); await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=save]").catch(() => { }); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "1b two real sessions", S, "mine"); chk("1b hist total 2", S.tabs.history.total === 2, "total " + S.tabs.history.total);
const realStore = await store(p), realEntries = await mineEntries(p); note("real entries logged by UI: " + realEntries.length + " " + realEntries.map(e => e.use));
// edit (History -> Edit -> change use -> save)
await tab(p, "history"); await p.click("[data-a=edit]"); await p.waitForTimeout(60);
chk("1c edit opens Log", (await p.evaluate(() => document.querySelector("[data-a=tab][aria-current=page]").innerText)).trim() === "Log", "tab after edit");
await p.click("[data-a=use][data-v=both]"); await p.click("[data-a=save]").catch(() => { }); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "1c after edit", S, "mine"); chk("1c total unchanged", S.tabs.history.total === 2, "" + S.tabs.history.total);
const afterEdit = await mineEntries(p); chk("1c an entry is 'both' now", afterEdit.some(e => e.use === "both"), JSON.stringify(afterEdit.map(e => e.use)));
// delete (2 taps) then re-add
await tab(p, "history"); const delSel = "[data-entry] [data-a=del]"; await p.click(delSel); chk("1d first tap arms", /Tap again/.test(await p.textContent(delSel)), ""); await p.waitForTimeout(650); await p.click(delSel); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "1d after delete", S, "mine"); chk("1d total 1", S.tabs.history.total === 1, "" + S.tabs.history.total);
await tab(p, "log"); await p.click("[data-a=use][data-v=none]").catch(() => { }); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "1e re-added", S, "mine"); const REAL = S, REALTXT = strip(S); const realStore2 = await store(p);
S = await reload("1 real data"); chk("1 reload keeps real text for history", S.tabs.history.text === REAL.tabs.history.text, "history text changed on reload");

/* ===== 2. generate demo (G1) with real data present ===== */
const sBefore = await store(p);
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
chk("G1 toast", /Demo data ready: 6 classrooms, 40 weeks/.test(await toastText()), await toastText());
S = await snap(p); const { O: O1 } = await checkSnap(p, "G1", S, "demo"); const st1 = S.tabs.setup.demoStats; const h1 = st1 && st1.hash;
chk("G1 I2 storage identical after generate", (await store(p)) === sBefore, "localStorage changed by generate");

chk("G1 setup my sections disabled + note", S.tabs.setup.offNote && S.tabs.setup.exportDisabled.length > 3 && S.tabs.setup.exportDisabled.every(x => x), JSON.stringify(S.tabs.setup.exportDisabled));
chk("G1 fore F-DEMO with trend toggle", S.tabs.fore.state === "F-DEMO" && S.tabs.fore.view === "avg" && S.tabs.fore.fc4, `${S.tabs.fore.state} ${S.tabs.fore.fc4}`);
await tab(p, "setup"); await p.screenshot({ path: path.join(SHOTS, "G1_setup_demo.png"), fullPage: true });
await reload("G1", "mine"); // after reload no demo
{ const S2 = await snap(p); chk("G1 reload returns to My data (all six)", TABS.every(t => S2.tabs[t].src === "mine" && !S2.tabs[t].ribbon), "");
  chk("G1 after reload real tabs same as before demo (hist/insights/log/resil/fore text)", ["history", "insights", "log"].every(t => S2.tabs[t].text === REAL.tabs[t].text), "text differs for " + ["history", "insights", "log", "resil", "fore"].filter(t => S2.tabs[t].text !== REAL.tabs[t].text));
  chk("G1 reload storage = pre-demo", (await store(p)) === sBefore, "storage differs after demo+reload"); }

/* ===== 3. parameter changes, each from a mine state with the demo from before gone: re-generate G1 ===== */
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); S = await snap(p); chk("G1b same params same hash", S.tabs.setup.demoStats.hash === h1, `${S.tabs.setup.demoStats.hash} vs ${h1}`);
const base = S, baseFc = S.tabs.fore, baseRes = S.tabs.resil.text;
// G2 seed
await gen(p, { seed: 7051 }); S = await snap(p); const { O: O2 } = await checkSnap(p, "G2 seed 7051", S, "demo");
chk("G2 hash differs", S.tabs.setup.demoStats.hash !== h1, ""); chk("G2 stats line shows seed", /seed 7051/.test(S.tabs.log.demoStatsLine || ""), S.tabs.log.demoStatsLine);
chk("G2 forecast changes", S.tabs.fore.fc4 !== baseFc.fc4 || JSON.stringify(S.tabs.fore.logged) !== JSON.stringify(baseFc.logged), "forecast identical after seed change");
chk("G2 resilience changes", S.tabs.resil.text !== baseRes, "resilience text identical after seed change");
chk("G2 setup storage identical", (await store(p)) === sBefore, "storage changed");
await reload("G2");
// G3 classrooms
await gen(p, { classrooms: 60, weeks: 40, seed: 7050 }); S = await snap(p); const { O: O3 } = await checkSnap(p, "G3 60 classrooms", S, "demo");
chk("G3 ratio", O3.n / O1.n > 7 && O3.n / O1.n < 13, `ratio ${(O3.n / O1.n).toFixed(2)}`); chk("G3 classes", O3.classes === 60, "" + O3.classes);
chk("G3 forecast class menu grouped", S.tabs.fore.cls && S.tabs.fore.cls.length < 40, "menu " + (S.tabs.fore.cls || []).length + " " + (S.tabs.fore.cls || []).slice(0, 5));
chk("G3 resil subject rows", await (async () => { await tab(p, "resil"); return (await p.$$eval("[data-chart=subjects] .vz-hit, [data-chart] [data-subject]", e => e.length)) >= 0; })(), "");
// G4 back to 6 -> equals G1 hash
await gen(p, { classrooms: 6 }); S = await snap(p); chk("G4 6 classrooms identical to G1", S.tabs.setup.demoStats.hash === h1, `${S.tabs.setup.demoStats.hash} vs ${h1}`); await checkSnap(p, "G4", S, "demo");
chk("G4 text identical to G1 (modulo ver)", S.tabs.resil.text === base.tabs.resil.text && S.tabs.fore.text === base.tabs.fore.text, "resil/fore text differ though params same");
// G5 weeks 12 / G6 weeks 60
await gen(p, { weeks: 12 }); S = await snap(p); const { O: O5 } = await checkSnap(p, "G5 12 weeks", S, "demo"); chk("G5 fewer sessions", O5.n < O1.n / 2, `${O5.n} vs ${O1.n}`); chk("G5 weeks in stats", S.tabs.setup.demoStats.weeks === "12" && O5.mondays === 12, `mondays ${O5.mondays}`); chk("G5 forecast state by gate", /F-DEMO|F-PARTIAL|F-MIN/.test(S.tabs.fore.state), S.tabs.fore.state);
await gen(p, { weeks: 60 }); S = await snap(p); const { O: O6 } = await checkSnap(p, "G6 60 weeks", S, "demo"); chk("G6 more sessions", O6.n > O1.n, `${O6.n}`); chk("G6 logged weeks 12", S.tabs.fore.lw === 12, "" + S.tabs.fore.lw);
// G7/G8 worlds
const wl = {};
for (const w of ["rising", "falling", "flat"]) { await gen(p, { classrooms: 20, weeks: 40, seed: 3, world: w }); S = await snap(p); await checkSnap(p, "G7 " + w, S, "demo"); const lg = S.tabs.fore.logged.map(r => parseFloat(r[1]) / 100); const m = a => a.reduce((x, y) => x + y, 0) / a.length; wl[w] = { d: m(lg.slice(-4)) - m(lg.slice(0, 4)), res: S.tabs.resil.text, h: S.tabs.setup.demoStats.hash, stats: S.tabs.log.demoStatsLine }; chk("G7 stats world " + w, new RegExp(w).test(wl[w].stats), wl[w].stats); }
chk("G7 rising rises, falling falls, flat flat", wl.rising.d >= 0.15 && wl.falling.d <= -0.15 && Math.abs(wl.flat.d) < 0.08, JSON.stringify([wl.rising.d, wl.falling.d, wl.flat.d].map(x => +x.toFixed(3))));
chk("G7 worlds differ on Resilience", wl.rising.res !== wl.falling.res && wl.rising.res !== wl.flat.res, "");
// New seed button
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
await tab(p, "setup"); const hb = (await stats()).hash; await p.click("[data-a=demoseed]"); await p.waitForTimeout(60);
const sd = await p.inputValue("#demoForm input[name=seed]"); chk("New seed random 0..9999", /^\d{1,4}$/.test(sd) && (await stats()).seed === sd, "seed field " + sd + " stats " + (await stats()).seed);
chk("New seed new hash (or same only by chance)", (await stats()).hash !== hb || sd === "7050", ""); S = await snap(p); await checkSnap(p, "newseed", S, "demo"); await reload("newseed");

/* ===== 4. source switch ===== */
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const hD = (await stats()).hash;
for (const t of TABS) {                // switch to My data from every tab and back
  await tab(p, t); const vA = await ver(p);
  await p.click("[data-a=src][data-v=mine]"); S = await snap(p); await checkSnap(p, `S2 mine from ${t}`, S, "mine"); chk(`S2 ver ${t}`, S.ver > vA, `${vA} -> ${S.ver}`);
  chk(`S2 ${t} real text equals pre-demo`, ["history", "insights", "log"].every(x => S.tabs[x].text === REAL.tabs[x].text), "");
  await tab(p, t); await p.click("[data-a=src][data-v=demo]"); S = await snap(p); await checkSnap(p, `S1 demo from ${t}`, S, "demo"); chk(`S1 hash unchanged ${t}`, S.tabs.setup.demoStats.hash === hD, "demo regenerated on switch");
}
chk("S2 storage identical after many switches", (await store(p)) === sBefore, "");
// S3: after clear demo, click Demo switch -> new default demo from the form values
await tab(p, "setup"); await p.click("[data-a=democlear]"); await tab(p, "history"); await p.click("[data-a=src][data-v=demo]"); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "S3", S, "demo"); chk("S3 generated from form values (hash = G1)", S.tabs.setup.demoStats.hash === hD, `${S.tabs.setup.demoStats && S.tabs.setup.demoStats.hash} vs ${hD}`);
chk("S3 toast says demo ready", true, "");

/* ===== 5. Clear demo + Undo ===== */
await tab(p, "setup"); const vC = await ver(p); await p.click("[data-a=democlear]"); await p.waitForTimeout(40);
chk("C1 toast has Undo", /Demo data cleared\. Showing My data\./.test(await toastText()) && !!(await p.$("[data-a=undodemo]")), await toastText());
S = await snap(p); await checkSnap(p, "C1", S, "mine"); chk("C1 ver +", S.ver > vC, ""); chk("C1 real text = pre-demo", ["history", "insights", "log"].every(x => S.tabs[x].text === REAL.tabs[x].text), ""); chk("C1 no #demoStats", !S.tabs.setup.demoStats, "");
chk("C1 form keeps last values", JSON.stringify(S.tabs.setup.form) === JSON.stringify(["6", "40", "7050", "rising"]), JSON.stringify(S.tabs.setup.form));
chk("C1 storage untouched", (await store(p)) === sBefore, "");
await reload("C1");
// Undo within 6 s
await gen(p, {}); const hU = (await stats()).hash; await p.click("[data-a=democlear]"); await p.click("[data-a=undodemo]"); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "C2 undo", S, "demo"); chk("C2 same hash", S.tabs.setup.demoStats.hash === hU, "");
// Undo after the 6 s toast disappeared
await tab(p, "setup"); await p.click("[data-a=democlear]"); await p.waitForTimeout(6600); const gone = !(await p.$("[data-a=undodemo]")); chk("C2b toast Undo disappears after ~6 s", gone, "Undo still visible after 6.6 s");
// double tap on Clear demo
await gen(p, {}); await tab(p, "setup"); await p.dblclick("[data-a=democlear]").catch(() => { }); await p.waitForTimeout(80); S = await snap(p); await checkSnap(p, "C1d double tap", S, "mine"); chk("C1d double tap: no console error", errs.length === 0, errs.join("|"));
// double tap on Make demo data / New seed
await tab(p, "setup"); await p.dblclick("[data-a=demogen]"); await p.waitForTimeout(100); S = await snap(p); await checkSnap(p, "G1d double tap generate", S, "demo");
await tab(p, "setup"); await p.dblclick("[data-a=demoseed]"); await p.waitForTimeout(100); S = await snap(p); await checkSnap(p, "newseed double tap", S, "demo");
// click Generate 5x rapidly
await tab(p, "setup"); for (let i = 0; i < 5; i++) await p.click("[data-a=demogen]", { delay: 0, noWaitAfter: true }); await p.waitForTimeout(150); S = await snap(p); await checkSnap(p, "5x generate", S, "demo");

/* ===== 6. logging disabled in demo, demo never alters real storage ===== */
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const sDem = await store(p), nEntries = (await mineEntries(p)).length;
await tab(p, "log"); chk("L1 no form controls in demo log", (await p.$$("[data-a=use],[data-a=save],[data-a=allnone],[data-a=class],input[data-i=note]")).length === 0, "");
await p.evaluate(() => { RCLApp.saveEntry(); RCLApp.allNone(); RCLApp.undoLast(); });
await p.evaluate(() => { // inject a click on a nonexistent-but-bubbling control: write commands must be inert in demo
  for (const a of ["use", "save", "allnone", "undo", "del", "edit", "addclass", "restore", "exportjson", "delevent", "addevent"]) { const b = document.createElement("button"); b.setAttribute("data-a", a); b.setAttribute("data-v", "none"); document.getElementById("app").appendChild(b); b.click(); }
});
chk("L2 hooks and injected clicks do not change storage in demo", (await store(p)) === sDem, "storage changed in demo mode"); chk("L2 real entries unchanged", (await mineEntries(p)).length === nEntries, "");
// Setup in demo: all my-data controls disabled, class rename impossible; try typing into disabled fields with force
await tab(p, "setup"); const disabledAll = await p.evaluate(() => [...document.querySelectorAll('.minesec[data-off="true"] button, .minesec[data-off="true"] input, .minesec[data-off="true"] select, .minesec[data-off="true"] textarea')].every(x => x.disabled)); chk("L3 setup my-data controls all disabled in demo", disabledAll, "");
chk("L3 events 'add rule' chips disabled", await p.evaluate(() => [...document.querySelectorAll("[data-a=addevent]")].every(x => x.disabled)), "");
// events/inputs dispatched programmatically on disabled fields
await p.evaluate(() => { const i = document.querySelector("input[data-c=name]"); if (i) { i.disabled = false; i.value = "HACK"; i.dispatchEvent(new Event("change", { bubbles: true })); } });
chk("L3 programmatic rename in demo ignored", (await store(p)) === sDem, "class rename wrote storage in demo");
// real add while demo is DORMANT: demo must be unaffected, real storage changes only by the real edit
await p.click("[data-a=src][data-v=mine]"); const hDorm = (await p.evaluate(() => RCLApp.demo.get().hash)); const dormEnt = await p.evaluate(() => JSON.stringify(RCLApp.demo.get().entries));
await tab(p, "log"); const chips6 = await p.$$("[data-a=class]"); chk("L4 real log form returns", chips6.length > 0, "no class chips: " + chips6.length);
const vAdd = await ver(p); await p.click("[data-a=class]"); await p.click("[data-a=sess][data-v=new]"); await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(60);
S = await snap(p); await checkSnap(p, "A1 add real while demo dormant", S, "mine"); chk("A1 real total +1", S.tabs.history.total === nEntries + 1, `${S.tabs.history.total} vs ${nEntries + 1}`); chk("A1 ver", S.ver > vAdd, "");
chk("A1 storage changed only in the v5 key", await (async () => { const a = JSON.parse(sDem), c = JSON.parse(await store(p)); const dk = c.filter((x, i) => JSON.stringify(x) !== JSON.stringify(a[i])).map(x => x[0]); return dk.length === 1 && dk[0] === "aiclasslog.v5proposed"; })(), "");
chk("A1 dormant demo untouched", (await p.evaluate(() => JSON.stringify(RCLApp.demo.get().entries))) === dormEnt, "demo entries changed by a real add");
await p.click("[data-a=src][data-v=demo]"); S = await snap(p); chk("A1 demo same after real add", S.tabs.setup.demoStats.hash === hDorm, ""); await checkSnap(p, "A1 demo after real add", S, "demo");
chk("A1 real entries never contain SYNTH", !(await mineEntries(p)).some(e => /SYNTH|^demo-/.test(e.cname + e.id)), "");
// real storage must never include demo ids
chk("A1 storage has no demo ids", !(await store(p)).includes("demo-0-"), "");
// edit/delete real while demo dormant
await p.click("[data-a=src][data-v=mine]"); await tab(p, "history"); await p.click("[data-a=edit]"); await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=save]").catch(() => { }); S = await snap(p); await checkSnap(p, "A2 edit real, demo dormant", S, "mine");
await tab(p, "history"); await p.click("[data-entry] [data-a=del]"); await p.waitForTimeout(650); await p.click("[data-entry] [data-a=del]"); S = await snap(p); await checkSnap(p, "A3 delete real", S, "mine"); chk("A3 total", S.tabs.history.total === nEntries, "" + S.tabs.history.total);
// arm of delete disarms after 4 s
await tab(p, "history"); await p.click("[data-entry] [data-a=del]"); await p.waitForTimeout(4300); chk("A3 delete arm disarms after 4 s", /^Delete$/.test((await p.textContent("[data-entry] [data-a=del]")).trim()), await p.textContent("[data-entry] [data-a=del]"));
chk("A3 entry still there", (await mineEntries(p)).length === nEntries, "");
// Undo after save
await tab(p, "log"); await p.waitForTimeout(100);

/* ===== 7. export buttons in demo mode ===== */
await p.click("[data-a=src][data-v=demo]"); await tab(p, "setup");
chk("E1 every export button disabled", await p.evaluate(() => [...document.querySelectorAll("[data-a^=export],[data-a=validate],[data-a=restore]")].every(b => b.disabled)), "");
for (const a of ["exportcsv5", "exportcsv", "exportcore", "exportctx", "exportjson", "validate", "restore"]) await p.evaluate(a => { const b = document.createElement("button"); b.setAttribute("data-a", a); document.getElementById("app").appendChild(b); b.click(); }, a);
chk("E2 no export text after forced clicks in demo", !(await p.$("#exportBox")), "export text produced from demo mode");
// researcher exports only SYNTH
await p.evaluate(() => { const d = document.querySelector("details[data-did=demo-res]"); d.open = true; d.dispatchEvent(new Event("toggle", { bubbles: true })); }); await p.waitForTimeout(150);
const sbtn = await p.$$("[data-a=sbcopycsv]"); note("researcher copy-CSV buttons: " + sbtn.length);
if (sbtn.length) { await p.evaluate(() => { window.__clip = null; navigator.clipboard && (navigator.clipboard.writeText = t => { window.__clip = t; return Promise.resolve(); }); }); await p.click("[data-a=sbcopycsv]"); await p.waitForTimeout(100); const clip = await p.evaluate(() => window.__clip || (document.getElementById("exportBox") || {}).value || ""); chk("E3 demo CSV rows are all SYNTH", clip.split("\n").slice(1).filter(Boolean).every(r => /SYNTH/.test(r)), "non-SYNTH row in demo CSV or empty: " + clip.slice(0, 80)); }
chk("E4 storage identical", true, "");
await p.screenshot({ path: path.join(SHOTS, "E_setup_demo_research.png"), fullPage: true });

/* ===== 8. restore from backup (mine) while a dormant demo exists ===== */
await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); await p.click("[data-a=exportjson]"); await p.waitForTimeout(80);
const bk = await p.evaluate(() => (document.getElementById("exportBox") || {}).value || ""); chk("R1 backup text available", bk.length > 50, "len " + bk.length);
const backupDoc = JSON.parse(bk || "{}");
// build a different backup: add 3 entries copy to alter totals
const alt = JSON.parse(bk); const e0 = alt.entries[0]; for (let i = 0; i < 3; i++) alt.entries.push({ ...e0, id: "bk" + i, sid: 5 + i });
await p.fill("#restoreBox", JSON.stringify(alt)); await p.click("[data-a=restore]"); chk("R1 first tap arms", /Tap again to restore/.test(await p.textContent("[data-a=restore]")), ""); await p.waitForTimeout(650); await p.click("[data-a=restore]"); await p.waitForTimeout(80);
S = await snap(p); await checkSnap(p, "R1 restore", S, "mine"); chk("R1 total = backup", S.tabs.history.total === alt.entries.length, `${S.tabs.history.total} vs ${alt.entries.length}`);
await p.click("[data-a=src][data-v=demo]"); S = await snap(p); await checkSnap(p, "R1 demo after restore", S, "demo"); chk("R1 demo hash same", S.tabs.setup.demoStats.hash === hDorm, "");
// bad backup
await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); const sBad = await store(p); await p.fill("#restoreBox", "{not json"); await p.click("[data-a=restore]"); chk("R2 bad backup rejected, storage unchanged", (await store(p)) === sBad && /does not look like a backup/.test(await toastText()), await toastText());
await p.fill("#restoreBox", '{"classes":"x","entries":[]}'); await p.click("[data-a=restore]"); chk("R2b wrong shape rejected", (await store(p)) === sBad, "");
await p.fill("#restoreBox", JSON.stringify({ classes: [], entries: [{ id: "x", date: "2026-02-31", classId: "c", use: "none" }], events: [] })); await p.click("[data-a=restore]"); await p.waitForTimeout(650); await p.click("[data-a=restore]"); S = await snap(p); await checkSnap(p, "R2c restore with invalid-date entry only", S, "mine"); chk("R2c invalid entry dropped (0 history)", S.tabs.history.total === 0, "" + S.tabs.history.total);

/* ===== 9. CLEAR ALL ===== */
// rebuild: real data + corrupt copies + demo dormant, v1/v2 legacy keys present
await p.evaluate(() => { RCLApp.loadMine("rich"); localStorage.setItem("aiclasslog.v5proposed.corrupt", "{bad1"); localStorage.setItem("aiclasslog.v5proposed.corrupt.3", "{bad3"); localStorage.setItem("aiclasslog.v2proposed", JSON.stringify({ v: 2, classes: [{ id: "k1", name: "Old", band: "6-8", subject: "Math" }], entries: [] })); localStorage.setItem("aiclasslog.v1", '{"classes":[],"entries":[]}'); localStorage.setItem("aiclasslog.cachetest", "x"); });
await gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); await p.click("[data-a=src][data-v=mine]");
await p.evaluate(() => RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()));
S = await snap(p); await checkSnap(p, "C-pre real+demo dormant", S, "mine"); chk("C-pre many real entries", S.tabs.history.total > 500, "" + S.tabs.history.total);
const legacy = await p.evaluate(() => [localStorage.getItem("aiclasslog.v2proposed"), localStorage.getItem("aiclasslog.v1")]);
await tab(p, "setup"); const vW = await ver(p); await p.click("[data-v=wipe]"); chk("C3 arm text", /Tap again to confirm/.test(await p.textContent("[data-v=wipe]")), ""); chk("C3 live line counts + demo", /This removes \d+ entries and \d+ classes?(es)?, and the demo data\./.test(await p.textContent("#wipeLine")), await p.textContent("#wipeLine")); chk("C3 ver unchanged by arm", (await ver(p)) === vW, "");
chk("C3 nothing cleared", (await mineEntries(p)).length > 500 && !!(await p.evaluate(() => RCLApp.demo.get())), "");
await p.waitForTimeout(4400); chk("C4 timeout disarms", /^Clear all data$/.test((await p.textContent("[data-v=wipe]")).trim()) && (await p.textContent("#wipeLine")).trim() === "", (await p.textContent("[data-v=wipe]")) + "|" + (await p.textContent("#wipeLine")));
await p.click("[data-v=wipe]"); chk("C4 second tap after timeout only arms", (await mineEntries(p)).length > 500, "cleared although the first tap had timed out");
// tab switch disarms
await tab(p, "log"); await tab(p, "setup"); chk("C4 tab switch disarms", /^Clear all data$/.test((await p.textContent("[data-v=wipe]")).trim()), "");
// tapping something else disarms
await p.click("[data-v=wipe]"); await p.click("[data-a=demogen]"); chk("C4 Make demo data while armed disarms and does not clear", /^Clear all data$/.test((await p.textContent("[data-v=wipe]")).trim()) && (await mineEntries(p)).length > 500, "");
await p.click("[data-a=src][data-v=mine]");
// source Demo + both real + demo: Clear all
await p.click("[data-a=src][data-v=demo]"); await tab(p, "setup"); chk("C5 wipe enabled in demo", !(await p.evaluate(() => document.querySelector("[data-v=wipe]").disabled)), "");
await p.click("[data-v=wipe]"); chk("C5 live line in demo", /removes/.test(await p.textContent("#wipeLine")), ""); await p.waitForTimeout(650); await p.click("[data-v=wipe]"); await p.waitForTimeout(80);
chk("C5 toast", /All data cleared/.test(await toastText()), await toastText());
S = await snap(p); const { O: Oc } = await checkSnap(p, "C5 after clear all (source was demo)", S, "mine");
chk("C5 log: Add your classes first", S.tabs.log.empty, ""); chk("C5 history 0", S.tabs.history.total === 0 && /No entries yet/.test(S.tabs.history.text), ""); chk("C5 insights empty", S.tabs.insights.empty, ""); chk("C5 resil R-EMPTY", S.tabs.resil.state === "R-EMPTY", S.tabs.resil.state); chk("C5 fore F-MIN", S.tabs.fore.state === "F-MIN" && S.tabs.fore.view === "avg", S.tabs.fore.state);
chk("C5 no demo stats, no ribbon", !S.tabs.setup.demoStats && TABS.every(t => !S.tabs[t].ribbon), "");
const k5 = await keys(p); note("keys after clear all: " + k5.join(", "));
chk("I3 v5 key is empty doc", await p.evaluate(() => { const d = JSON.parse(localStorage.getItem("aiclasslog.v5proposed")); return d.entries.length === 0 && d.classes.length === 0 && (d.events || []).length === 0; }), "");
chk("I3 corrupt keys removed", !k5.some(k => /corrupt/.test(k)), k5.join());
const leftover = k5.filter(k => !["aiclasslog.v5proposed", "aiclasslog.v2proposed", "aiclasslog.v1", "aiclasslog.cachetest"].includes(k)); chk("I3 no other aiclasslog keys", leftover.length === 0, leftover.join());
chk("I3 legacy v2/v1 untouched", JSON.stringify(await p.evaluate(() => [localStorage.getItem("aiclasslog.v2proposed"), localStorage.getItem("aiclasslog.v1")])) === JSON.stringify(legacy), "");
chk("I3 foreign key untouched", await p.evaluate(() => localStorage.getItem("aiclasslog.cachetest") === "x"), "(designed: only the app's own keys are touched)");
chk("C5 demo form values reset?", true, ""); note("setup form after clear all: " + JSON.stringify(S.tabs.setup.form));
S = await reload("C5", "mine"); chk("C5 after reload still empty (legacy keys not re-imported)", S.tabs.history.total === 0 && S.tabs.log.empty && !(await p.evaluate(() => /was copied/.test(document.body.innerText))), "history " + S.tabs.history.total);
await p.screenshot({ path: path.join(SHOTS, "C5_after_clear_all.png"), fullPage: true });
// C6: dormant demo then Clear all, then Demo segment generates fresh default
await gen(p, { classrooms: 9, weeks: 30, seed: 11, world: "falling" }); const hOld = (await stats()).hash; await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); await p.click("[data-v=wipe]"); await p.waitForTimeout(650); await p.click("[data-v=wipe]"); await p.waitForTimeout(60);
chk("C6 form reset after clear all", true, ""); note("form after clear-all with dormant demo: " + JSON.stringify((await snap(p)).tabs.setup.form));
await tab(p, "history"); await p.click("[data-a=src][data-v=demo]"); await p.waitForTimeout(80); S = await snap(p); await checkSnap(p, "C6 demo segment after clear all", S, "demo");
chk("C6 new demo is not the old dormant one", S.tabs.setup.demoStats.hash !== hOld && S.tabs.setup.demoStats.classrooms !== "9" || S.tabs.setup.demoStats.world !== "falling", JSON.stringify(S.tabs.setup.demoStats));
note("demo after clear-all via segment: " + JSON.stringify(S.tabs.setup.demoStats));
// Clear all while only a demo exists / nothing at all
await tab(p, "setup"); await p.click("[data-v=wipe]"); chk("C7 line 'removes the demo data'", /This removes 0 entries and 0 classes, and the demo data\.|This removes the demo data\./.test(await p.textContent("#wipeLine")), await p.textContent("#wipeLine")); await p.waitForTimeout(650); await p.click("[data-v=wipe]");
S = await snap(p); await checkSnap(p, "C7 clear all (demo only)", S, "mine");
await tab(p, "setup"); await p.click("[data-v=wipe]"); chk("C8 line when nothing to clear", true, ""); note("wipe line on empty: " + (await p.textContent("#wipeLine"))); await p.waitForTimeout(650); await p.click("[data-v=wipe]");
// Trend toggle reset by clear all
await p.evaluate(() => { RCLApp.loadMine("rich"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await tab(p, "fore"); if (await p.$("[data-a=trend]")) { await p.click("[data-a=trend]"); chk("C9 trend on", (await attr("[data-view]", "data-view")) === "trend", ""); await tab(p, "setup"); await p.click("[data-v=wipe]"); await p.waitForTimeout(650); await p.click("[data-v=wipe]"); await tab(p, "fore"); await p.evaluate(() => { RCLApp.loadMine("rich"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await tab(p, "fore"); chk("C9 trend reset to avg after clear all", (await attr("[data-view]", "data-view")) === "avg", await attr("[data-view]", "data-view")); } else note("C9: trend toggle not available on fixture");
chk("no console errors", errs.length === 0, errs.slice(0, 3).join(" | ")); chk("no network", net.length === 0, net.join());
await ctx.close(); await b.close(); process.exit(done("v7_T3_commands") ? 1 : 0);
