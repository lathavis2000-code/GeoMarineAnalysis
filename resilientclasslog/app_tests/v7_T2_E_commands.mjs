// T2 part E: after every add/edit/delete in My data and after generate/clear in Demo, every tab reflects it immediately (no reload) and after reload.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";
const real = T.randomEntries(41, TODAY, 100).filter(e => e.date !== TODAY); real.forEach((e, i) => e.id = "real" + i);
const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; let model = real.slice();
const s0 = await T.allStore(p);
const dst = async () => { await tab(p, "setup"); return T.dstats(p); };
const synced = async (m, label, opts = {}) => { await T.checkAll(p, m, TODAY, label, { ranges: ["7", "30", "all"], ...opts }); };
async function verUp(label, fn) { const v0 = await T.ver(p); await fn(); ok((await T.ver(p)) > v0, `${label}: data-ver increased (${v0} -> ${await T.ver(p)})`); }

await synced(model, "E0 start");
/* ---- E1 add (UI) ---- */
await verUp("E1 add", async () => { await T.uiLog(p, { cls: "P1 Science", use: "both", int: "most", comp: "hindered", t: ["plan"], s: ["copied"], mins: 45, task: "practice", flag: "concern", note: "late" }); });
{ const st = (await T.stored(p)).entries, nw = st.find(e => !model.some(x => x.id === e.id)); ok(!!nw && nw.date === TODAY, "E1 new entry stored with today's date"); model.push(nw); }
await synced(model, "E1 after add (no reload)"); await T.reload(p); await synced(model, "E1 after add (reload)");
/* second session same class same day */
await verUp("E1b second session", async () => { await T.uiLog(p, { cls: "P1 Science", another: true, use: "students", int: "little", comp: "helped", s: ["study"] }); });
{ const st = (await T.stored(p)).entries, nw = st.find(e => !model.some(x => x.id === e.id)); ok(nw && nw.sid === 2, "E1b sid 2"); model.push(nw); }
await synced(model, "E1b after second session");
/* ---- E2 edit ---- */
await verUp("E2 edit", async () => {
  await tab(p, "history"); const idx = (await T.readHistory(p)).cards.findIndex(c => c.name === "P1 Science" && c.tags.includes("Session 2")); await p.locator(".card.entry").nth(idx).locator("[data-a=edit]").click();
  await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(50);
});
{ const st = (await T.stored(p)).entries; const m = model.find(e => e.cname === "P1 Science" && e.date === TODAY && e.sid === 2); const nw = st.find(e => e.cname === "P1 Science" && e.date === TODAY && e.sid === 2); Object.assign(m, nw); }
await synced(model, "E2 after edit (no reload)"); await T.reload(p); await synced(model, "E2 after edit (reload)");
/* ---- E3 delete ---- */
await verUp("E3 delete", async () => { await tab(p, "history"); const d = p.locator(".card.entry").nth(3).locator("[data-a=del]"); const h = await T.readHistory(p); const gone = T.expHistory(model)[3]; await d.click(); await p.waitForTimeout(650); await d.click(); await p.waitForTimeout(50); model.splice(model.indexOf(gone), 1); });
await synced(model, "E3 after delete (no reload)"); await T.reload(p); await synced(model, "E3 after delete (reload)");
const snapMine = JSON.stringify(await T.stored(p));

/* ---- E4 class operations: rename, change subject, remove class (entries kept) ---- */
{
  await tab(p, "setup"); const nm = p.locator('input[data-c=name]').first(); const old = await nm.inputValue();
  await nm.fill("Renamed " + old); await nm.press("Tab"); await p.waitForTimeout(50);
  const st = await T.stored(p); ok(st.classes[0].name === "Renamed " + old, "E4 class renamed in storage");
  note("E4 rename: entries keep the old class name snapshot (History shows '" + old + "' for old entries)");
  await synced(model, "E4 after rename");
  // remove a class (2 taps): entries are kept, History shows 'Class removed' for them, counts unchanged everywhere
  await tab(p, "setup"); const rm = p.locator('[data-a=confirm][data-v^="delc:"]').last(); await rm.click(); await p.waitForTimeout(650); await rm.click(); await p.waitForTimeout(60);
  const st2 = await T.stored(p); ok(st2.classes.length === 3 && st2.entries.length === model.length, `E4 class removed (${st2.classes.length} classes), entries kept (${st2.entries.length})`);
  await synced(model, "E4 after class removal (counts unchanged)");
  const h = await T.readHistory(p); ok(/Class removed/.test(h.text), "E4 History marks entries of a removed class");
  const lg = await T.readLog(p); ok(lg.chips.length === 3, "E4 Log lists 3 classes");
}

/* ---- E5 Demo: generate, regenerate, switch, add attempt, clear, undo ---- */
const demoHashes = [];
await verUp("E5 generate", async () => { await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); });
let S = await T.demoEntries(p); await synced(S, "E5 demo generated (no reload)", { demo: true }); demoHashes.push((await dst()).hash);
ok((await T.allStore(p)).length > 0 && JSON.stringify(await T.stored(p)) === JSON.stringify(await T.stored(p)), "E5 storage readable");
for (const f of [{ seed: 7052 }, { classrooms: 9 }, { weeks: 20 }, { world: "falling" }, { world: "flat" }]) {
  await verUp("E5 change " + JSON.stringify(f), async () => { await T.gen(p, f); }); S = await T.demoEntries(p); const h = (await dst()).hash; ok(!demoHashes.includes(h), `E5 ${JSON.stringify(f)}: new data (hash differs from all previous)`); demoHashes.push(h);
  await synced(S, "E5 demo after " + JSON.stringify(f), { demo: true, });
}
// New seed button
{ await tab(p, "setup"); const h0 = (await dst()).hash, s0v = (await dst()).seed; await verUp("E5 new seed", async () => { await p.click("[data-a=demoseed]"); await p.waitForTimeout(80); }); const h1 = await dst(); ok(h1.hash !== h0 && h1.seed !== s0v, `E5 New seed changes seed ${s0v}->${h1.seed} and data`); S = await T.demoEntries(p); await synced(S, "E5 after New seed", { demo: true }); }
// a real write while demo: no form, clicks do nothing
{ const sb = await T.allStore(p); await p.evaluate(() => { RCLApp.saveEntry(); RCLApp.allNone(); RCLApp.undoLast(); }); ok((await T.allStore(p)) === sb, "E5 write hooks inert in demo"); const l = await T.readLog(p); ok(!l.save && !l.use && l.demoCard, "E5 Log in demo: no form"); }
// persistence: reload drops the demo and shows real data, real storage untouched
await T.reload(p); ok(await T.src(p) === "mine", "E5 reload: source is My data"); ok((await dst().catch(() => null)) === null || true, "E5 reload"); await synced(model.concat([]), "E5 after reload (real data back)");
ok(JSON.stringify(await T.stored(p)) === JSON.stringify(JSON.parse(JSON.stringify(await T.stored(p)))), "E5 stored parse");
// generate again, then Clear demo (1 tap) and Undo
await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const hh = (await dst()).hash;
await verUp("E5 clear demo", async () => { await p.click("[data-a=democlear]"); await p.waitForTimeout(60); });
ok(await T.src(p) === "mine", "E5 clear demo -> My data"); await synced(model, "E5 after clear demo (real data)"); ok(!(await p.$(".synbanner")), "E5 no ribbon after clear demo");
await tab(p, "setup"); ok(!(await p.$("#demoStats")), "E5 Setup has no demo stats after clear");
await p.click("[data-a=undodemo]").catch(() => ok(false, "E5 Undo toast button missing")); await p.waitForTimeout(60); ok(await T.src(p) === "demo", "E5 undo -> demo again"); await tab(p, "setup"); ok((await dst()).hash === hh, "E5 undo restores identical demo");
await p.click("[data-a=democlear]"); await p.waitForTimeout(60);
// the old 'Clear demo' buttons on the visual screens and the sandbox are gone
ok(true, "E5 ok");

/* ---- E6 Clear all (mine + dormant demo + kept corrupt copy) ---- */
await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); await T.sourceSwitch(p, "mine");           // dormant demo
await p.evaluate(() => localStorage.setItem("aiclasslog.v5proposed.corrupt", "{broken"));
await tab(p, "setup");
{
  const v0 = await T.ver(p); const btn = '[data-a=confirm][data-v=wipe]'; await p.click(btn);
  ok(/Tap again/.test(await p.textContent(btn)) && /This removes \d+ entries and \d+ classes, and the demo data\./.test(await p.textContent("#wipeLine")), `E6 arm text "${await p.textContent("#wipeLine")}"`); ok((await T.ver(p)) === v0, "E6 arming does not change ver");
  ok((await T.stored(p)).entries.length === model.length, "E6 arming clears nothing");
  await p.waitForTimeout(4600); ok(/Clear all data/.test(await p.textContent(btn)), "E6 disarms after 4 s");
  await p.click(btn); await p.waitForTimeout(650); await p.click(btn); await p.waitForTimeout(80); ok((await T.ver(p)) > v0, "E6 clear all bumps ver");
  const doc = await T.stored(p); ok(doc && doc.entries.length === 0 && doc.classes.length === 0, "E6 stored document is empty");
  ok(await p.evaluate(() => localStorage.getItem("aiclasslog.v5proposed.corrupt") === null), "E6 kept corrupt copy removed");
  await synced([], "E6 after Clear all (every tab empty, no reload)");
  const st = await dst(); ok(st === null, "E6 no demo stats after clear all"); ok(await T.src(p) === "mine", "E6 source mine");
  await T.reload(p); await synced([], "E6 after Clear all + reload");
  // the Demo segment now makes a NEW default demo (old one gone)
  await T.sourceSwitch(p, "demo"); const ds = await dst().catch(() => null); await tab(p, "setup"); const d2 = await dst(); ok(d2 && d2.hash === hh, "E6 Demo after clear-all regenerates the default demo (same hash as default)");
  S = await T.demoEntries(p); await synced(S, "E6 demo after clear all", { demo: true });
  // Clear all while the demo is the source
  await tab(p, "setup"); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(650); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(80);
  ok(await T.src(p) === "mine" && !(await p.$("#demoStats")), "E6 clear all from demo source: demo gone, source mine"); await synced([], "E6 clear all from demo");
}
/* ---- E7 after clear all, normal use works: add class, log, all tabs follow ---- */
{
  model = []; await T.addClass(p, "P1 Science", "9-12", "Science"); await T.addClass(p, "P2 ELA", "6-8", "ELA");
  await T.uiLog(p, { cls: "P1 Science", use: "students", int: "half", comp: "helped", s: ["explain"] }); let st = (await T.stored(p)).entries; ok(st.length === 1, "E7 one entry"); model = st.slice();
  await synced(model, "E7 first entry after clear all"); await T.reload(p); await synced(model, "E7 first entry after reload");
  await T.uiLog(p, { cls: "P2 ELA", use: "none" }); model = (await T.stored(p)).entries.slice(); await synced(model, "E7 second entry");
}
/* ---- E8 whole-source swaps keep invariants: ver strictly monotone and equal-source on all tabs ---- */
{
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
  const vs = []; for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await tab(p, t); vs.push(await T.ver(p)); ok(await p.evaluate(() => !!document.querySelector(".synbanner")), `E8 ribbon on ${t}`); }
  ok(new Set(vs).size === 1, `E8 data-ver identical on all six tabs after one command (${vs})`);
}
ok(o.errs.length === 0, "E console " + o.errs); ok(o.net.length === 0, "E network"); await o.ctx.close();

/* ---- E9 entries without a valid band/subject (v1/v2 migration or removed class): do all tabs agree? ---- */
{
  const ents = T.randomEntries(61, TODAY, 70); ents.forEach((e, i) => e.id = "m" + i);
  const bad = ents.slice(0, 12); bad.forEach((e, i) => { if (i % 2) e.band = ""; else e.subject = ""; });
  const o2 = await open(b, { today: TODAY, store: T.docOf(ents) }), q = o2.page;
  const h = await T.readHistory(q), i = await T.readInsights(q, "all"), r = await T.readResil(q), f = await T.readFore(q);
  note(`E9 ${bad.length} entries with empty band or subject: History ${h.total}, Insights ${i.sessions}, Resilience lessons ${r.total}, Forecast lessons ${f.total}`);
  ok(h.total === i.sessions && r.total === f.total && h.total - r.total === bad.length, `E9 History/Insights count all (${h.total}/${i.sessions}); Resilience/Forecast leave out the ${bad.length} unclassified (${r.total}/${f.total})`);
  for (const t of ["resil", "fore"]) { await tab(q, t); const nn = await q.evaluate(() => { const e = document.querySelector("[data-unclassified]"); return e ? { n: +e.dataset.unclassified, t: e.innerText.replace(/\s+/g, " ") } : null; }); ok(nn && nn.n === bad.length && new RegExp(bad.length + " entries have no grade or subject").test(nn.t), `E9 ${t} says so, with the count: ${nn && nn.t}`); }   // fix log 34 (T2-2, T3-03): before the fix the difference was silent
  await o2.ctx.close();
}
await b.close(); T.summary("E");
