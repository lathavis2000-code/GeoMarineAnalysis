// T2 part H: other commands that must reach every tab: Restore backup, school rule changes, migration from v2 storage, blocked storage, Forecast class filter vs data changes, timings at 400x60.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";
const real = T.randomEntries(71, TODAY, 100); real.forEach((e, i) => e.id = "real" + i);

/* H1 backup -> clear all -> restore: all tabs come back */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page;
  await tab(p, "setup"); await p.click("[data-a=exportjson]"); await p.waitForTimeout(60);
  const backup = await p.evaluate(() => { const t = document.getElementById("exportBox"); return t ? t.value : null; });
  ok(!!backup && backup.includes('"entries"'), "H1 backup text offered");
  await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(650); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(60); await T.checkAll(p, [], TODAY, "H1 after clear all");
  await tab(p, "setup"); await p.fill("#restoreBox", backup); const v0 = await T.ver(p); await p.click("[data-a=restore]"); await p.waitForTimeout(650); await p.click("[data-a=restore]"); await p.waitForTimeout(80);
  ok((await T.ver(p)) > v0, "H1 restore bumps ver"); const st = (await T.stored(p)).entries; ok(st.length === real.length, `H1 restored ${st.length} of ${real.length}`);
  await T.checkAll(p, st, TODAY, "H1 after restore (no reload)"); await T.reload(p); await T.checkAll(p, st, TODAY, "H1 after restore + reload");
  ok(o.errs.length === 0, "H1 console " + o.errs); await o.ctx.close();
}
/* H2 school rule change: counts everywhere unchanged; ver bumps; removal works */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; await T.checkAll(p, real, TODAY, "H2 before");
  await tab(p, "setup"); const v0 = await T.ver(p); await p.fill('[data-i=evDate]', "2026-05-01").catch(() => {}); await p.click('[data-a=addevent][data-v=ban]'); await p.waitForTimeout(60);
  const ev = (await T.stored(p)).events; ok(ev.length === 1 && ev[0].rule === "ban", `H2 rule stored ${JSON.stringify(ev)}`); ok((await T.ver(p)) > v0, "H2 ver bumped");
  await T.checkAll(p, real, TODAY, "H2 after rule change");
  const f = await T.readFore(p); note("H2 Forecast after rule change: " + f.state + " fc4 " + f.fc4);
  await tab(p, "setup"); const del = p.locator("[data-a=delevent]").first(); await del.click(); await p.waitForTimeout(650); await del.click(); await p.waitForTimeout(60); const gone2 = (await T.stored(p)).events.length === 0; await p.waitForTimeout(60);   // fix log 34 (T2-1): the second tap removes the rule; before the fix three more taps never did
  ok((await T.stored(p)).events.length === 0, `H2 rule removed by tap, tap (after 2 taps removed=${gone2})`);
  await T.checkAll(p, real, TODAY, "H2 after rule removal"); await o.ctx.close();
}
/* H3 migration from the v2 key (v2 data copied into v7), then every tab agrees */
{
  const v2 = { v: 2, classes: T.CLASSES.map(c => ({ ...c })), entries: real.map(e => ({ ...e })), hintSeen: true };
  const ctx = await b.newContext({ locale: "en-US", timezoneId: "UTC" }); await ctx.clock.install({ time: new Date(TODAY + "T12:00:00Z") }); const p = await ctx.newPage(); const errs = []; p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await ctx.addInitScript(s => { if (!localStorage.getItem("aiclasslog.v5proposed") && !localStorage.getItem("aiclasslog.v2proposed")) localStorage.setItem("aiclasslog.v2proposed", s); }, JSON.stringify(v2)); await p.goto(T.APP); await p.waitForFunction(() => document.getElementById("app").children.length);
  const st = await T.stored(p); ok(st && st.entries.length === real.length, `H3 v2 entries copied (${st && st.entries.length} of ${real.length})`);
  await T.checkAll(p, st.entries, TODAY, "H3 after v2 migration"); ok(await p.evaluate(() => localStorage.getItem("aiclasslog.v2proposed")) === JSON.stringify(v2), "H3 v2 key untouched"); ok(errs.length === 0, "H3 console " + errs); await ctx.close();
}
/* H4 localStorage blocked: the app still works and every tab follows a new entry */
{
  const ctx = await b.newContext({ locale: "en-US", timezoneId: "UTC" }); await ctx.clock.install({ time: new Date(TODAY + "T12:00:00Z") });
  await ctx.addInitScript(() => { const thrower = () => { throw new DOMException("blocked", "SecurityError"); }; Storage.prototype.getItem = thrower; Storage.prototype.setItem = thrower; Storage.prototype.removeItem = thrower; });
  const p = await ctx.newPage(); const errs = []; p.on("pageerror", e => errs.push(String(e))); await p.goto(T.APP); await p.waitForFunction(() => document.getElementById("app").children.length);
  await T.addClass(p, "P1 Science", "9-12", "Science"); await T.uiLog(p, { cls: "P1 Science", use: "students", int: "little", comp: "helped", s: ["explain"] });
  const h = await T.readHistory(p), i = await T.readInsights(p, "all"), r = await T.readResil(p), f = await T.readFore(p);
  ok(h.total === 1 && i.sessions === 1 && r.total === 1 && f.total === 1, `H4 blocked storage: tabs agree ${h.total}/${i.sessions}/${r.total}/${f.total}`); const lg = await T.readLog(p); ok(/blocking saving/.test(lg.text), "H4 warning shown");
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); const S = await T.demoEntries(p); await T.checkAll(p, S, TODAY, "H4 demo with blocked storage", { demo: true, ranges: ["30"] });
  await T.sourceSwitch(p, "mine"); const h2 = await T.readHistory(p); ok(h2.total === 1, "H4 real entry still in memory after switch"); ok(errs.length === 0, "H4 page errors " + errs); await ctx.close();
}
/* H5 Forecast class filter vs data changes (mine) */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; await tab(p, "fore"); let f = await T.readFore(p); ok(f.menu.length === 5, `H5 class menu ${f.menu}`);
  await p.selectOption("#v6cls", "P3 Math"); await p.waitForTimeout(60); f = await T.readFore(p); const exp = real.filter(e => e.cname === "P3 Math").length; ok(f.total === exp, `H5 filtered Forecast total ${f.total} vs ${exp}`);
  // add an entry for another class: filtered view must not change, then unfiltered +1
  const l = await T.readLog(p); const free = T.CLASSES.find(c => !l.done.includes(c.name) && c.name !== "P3 Math");
  if (free) { await T.uiLog(p, { cls: free.name, use: "none" }); await tab(p, "fore"); f = await T.readFore(p); ok(f.total === exp, `H5 other class entry leaves the P3 Math view at ${exp} (${f.total})`); await p.selectOption("#v6cls", "all"); await p.waitForTimeout(40); f = await T.readFore(p); ok(f.total === real.length + 1, `H5 all classes +1 (${f.total} vs ${real.length + 1})`); }
  // select a class, generate a demo: filter resets
  await p.selectOption("#v6cls", "P3 Math"); await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); f = await T.readFore(p); const S = await T.demoEntries(p); ok(f.total === S.length, `H5 filter reset by generate (${f.total} vs ${S.length})`);
  await o.ctx.close();
}
/* H6 timings at the largest demo (400 x 60) */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; const t0 = Date.now(); await T.gen(p, { classrooms: 400, weeks: 60, seed: 4294967295 }); note(`H6 generate 400x60 + render Setup: ${Date.now() - t0} ms`);
  for (const t of ["history", "insights", "resil", "fore", "log"]) { const a = Date.now(); await tab(p, t); await p.waitForFunction(() => document.getElementById("app").children.length); note(`H6 first open ${t}: ${Date.now() - a} ms`); }
  const a = Date.now(); await tab(p, "history"); await p.click("[data-a=histmore]"); note(`H6 Show 200 more at 100k rows: ${Date.now() - a} ms`);
  await T.sourceSwitch(p, "mine"); const t1 = Date.now(); await T.readHistory(p); note(`H6 switch back to My data + History: ${Date.now() - t1} ms`);
  const mem = await p.evaluate(() => performance.memory ? performance.memory.usedJSHeapSize / 1e6 : null); note(`H6 JS heap after 400x60: ${mem && mem.toFixed(0)} MB`);
  ok(o.errs.length === 0, "H6 console " + o.errs); await o.ctx.close();
}
await b.close(); T.summary("H");
