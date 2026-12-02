// v7 fix log 34: one check per fixed defect (not covered by the tester suites). Playwright, headless, fake clock 2026-06-17 (a Wednesday), UTC.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";
const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 60000 });
const txt = (p, sel) => p.evaluate(s => { const e = document.querySelector(s); return e ? e.innerText : null; }, sel);
const real = T.randomEntries(71, TODAY, 100); real.forEach((e, i) => e.id = "real" + i);

/* F1 every two-tap button: tap 1 arms (text changes, nothing removed), tap 2 removes. delete entry, remove class, remove rule change, clear all, restore */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page;
  await tab(p, "history"); const first = p.locator("[data-a=del]").first(); const id = await first.getAttribute("data-v");
  await first.click(); ok((await first.textContent()).trim() === "Tap again to delete", "F1 delete entry arms");
  ok((await T.stored(p)).entries.length === real.length, "F1 delete entry: nothing removed on tap 1");
  await p.waitForTimeout(500); await first.click(); await p.waitForTimeout(50); ok((await T.stored(p)).entries.length === real.length - 1 && !(await T.stored(p)).entries.some(e => e.id === id), "F1 delete entry removed on tap 2");
  await tab(p, "setup"); const rc = p.locator("[data-a=confirm][data-v^='delc:']").first(); const nc = (await T.stored(p)).classes.length;
  await rc.click(); ok(/Tap again/.test(await rc.textContent()), "F1 remove class arms"); await p.waitForTimeout(500); await rc.click(); await p.waitForTimeout(50);
  ok((await T.stored(p)).classes.length === nc - 1, "F1 remove class removed on tap 2");
  await p.click("[data-a=addevent][data-v=ban]"); await p.waitForTimeout(40); const de = p.locator("[data-a=delevent]").first();
  await de.click(); ok(/Tap again/.test(await de.textContent()), "F1 rule change arms"); ok((await T.stored(p)).events.length === 1, "F1 rule kept after tap 1");
  await p.waitForTimeout(500); await de.click(); await p.waitForTimeout(50); ok((await T.stored(p)).events.length === 0, "F1 rule change removed on tap 2");
  // a different button between the taps disarms (tap 1 of rule, then another action, then tap 2 only re-arms)
  await p.click("[data-a=addevent][data-v=ban]"); await p.waitForTimeout(40); const de2 = p.locator("[data-a=delevent]").first(); await de2.click(); await p.click("[data-a=tab][data-v=setup]"); await p.waitForTimeout(30);
  await p.locator("[data-a=delevent]").first().click(); ok((await T.stored(p)).events.length === 1, "F1 another action between the taps disarms (rule kept)");
  const rs = await p.evaluate(() => document.querySelector("[data-a=exportjson]") && true); await p.click("[data-a=exportjson]"); await p.waitForTimeout(40);
  const backup = await p.evaluate(() => document.getElementById("exportBox").value); await p.fill("#restoreBox", backup);
  await p.click("[data-a=restore]"); ok(/Tap again/.test(await p.locator("[data-a=restore]").textContent()), "F1 restore arms"); await p.waitForTimeout(500); await p.click("[data-a=restore]"); await p.waitForTimeout(60);
  ok((await T.stored(p)).entries.length === real.length - 1, "F1 restore done on tap 2");
  await p.click("[data-a=confirm][data-v=wipe]"); ok((await T.stored(p)).entries.length === real.length - 1, "F1 clear all: nothing on tap 1"); await p.waitForTimeout(500); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(60);
  ok((await T.stored(p)).entries.length === 0, "F1 clear all done on tap 2"); ok(o.errs.length === 0, "F1 console " + o.errs); await o.ctx.close();
}

/* F2 editing keeps id, timestamp (place in the day) and moves nothing; two same-day entries keep their order */
{
  const base = T.randomEntries(5, TODAY, 20).filter(e => e.date === TODAY || e.date === T.addD(TODAY, -1)); const same = base.filter(e => e.date === TODAY);
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page;
  const day = real.filter(e => e.date === TODAY).length ? TODAY : real[0].date; const ents = (await T.stored(p)).entries.filter(e => e.date === day);
  await tab(p, "history"); const order0 = await p.evaluate(d => [...document.querySelectorAll("[data-entry]")].map(e => e.dataset.entry), day);
  const target = ents.slice().sort((a, b2) => a.ts - b2.ts)[0]; // the oldest entry of that day: after an edit it must not jump to the top of its day
  await p.click(`[data-entry="${target.id}"] [data-a=edit]`); await p.waitForTimeout(60);
  await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(60);       // "No AI" saves at once (edit of the same slot)
  const st = (await T.stored(p)).entries, after = st.find(e => e.classId === target.classId && e.date === target.date && e.sid === target.sid);
  ok(!!after && after.id === target.id, `F2 id kept (${target.id} -> ${after && after.id})`); ok(after && after.ts === target.ts, "F2 ts (creation stamp) kept"); ok(after && after.use === "none", "F2 the edit was applied");
  ok(st.length === real.length, "F2 same number of entries"); await tab(p, "history");
  const order1 = await p.evaluate(() => [...document.querySelectorAll("[data-entry]")].map(e => e.dataset.entry)); ok(JSON.stringify(order0) === JSON.stringify(order1), "F2 History order unchanged by the edit");
  ok(o.errs.length === 0, "F2 console " + o.errs); await o.ctx.close();
}

/* F3 entries without band or subject: a plain note with the count on Resilience and Forecast, a way to fix it, no silent drop */
{
  const ents = real.map(e => ({ ...e })); const bad = ents.slice(0, 12); bad.forEach((e, i) => { if (i % 2) e.band = ""; else e.subject = ""; });
  const o = await open(b, { today: TODAY, store: T.docOf(ents) }), p = o.page;
  for (const t of ["resil", "fore"]) { await tab(p, t); const n = await p.evaluate(() => { const e = document.querySelector("[data-unclassified]"); return e ? { n: +e.dataset.unclassified, t: e.innerText } : null; });
    ok(n && n.n === 12, `F3 ${t}: note with the count 12 (${JSON.stringify(n)})`); ok(n && /12 entries/.test(n.t) && /Setup/.test(n.t), `F3 ${t}: plain words "${n && n.t.replace(/\s+/g, " ")}"`); }
  await tab(p, "history"); ok(+(await p.getAttribute("[data-total]", "data-total")) === real.length, "F3 History still counts all");
  // fix: the entries belong to classes c1..c4; give the first bad entry's class a band and subject in Setup
  const cid = bad[0].classId; await tab(p, "setup");
  const stored0 = (await T.stored(p)); const badLeft = () => p.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries.filter(e => !e.band || !e.subject).length);
  const before = await badLeft(); const sel = p.locator(`[data-c=band][data-id="${cid}"], select[data-c=band][data-id="${cid}"]`).first();
  if (await sel.count()) { const cl = stored0.classes.find(c => c.id === cid); await sel.selectOption(cl.band); const sel2 = p.locator(`[data-c=subject][data-id="${cid}"]`).first(); await sel2.selectOption(cl.subject); await p.waitForTimeout(60);
    const after = await badLeft(); ok(after < before, `F3 setting the class fills its old entries (${before} -> ${after})`); } else note("F3 class band select not found");
  ok(o.errs.length === 0, "F3 console " + o.errs); await o.ctx.close();
}

/* F4 future-dated entries are not counted in Last 7/30 days and the page says so; All time counts them; History counts them */
{
  const ents = real.map(e => ({ ...e })); const fut = [T.mkEntry({ date: T.addD(TODAY, 1), classId: "c1", cname: "P1 Science", band: "9-12", subject: "Science", use: "students", int: "little", id: "fut1" }), T.mkEntry({ date: T.addD(TODAY, 7), classId: "c2", cname: "P2 ELA", band: "6-8", subject: "ELA", use: "none", id: "fut2" })];
  const o = await open(b, { today: TODAY, store: T.docOf(ents.concat(fut)) }), p = o.page; await tab(p, "insights");
  const cnt = async r => { await p.click(`[data-a=range][data-v="${r}"]`); await p.waitForTimeout(40); return p.evaluate(() => ({ n: +document.querySelector("[data-sessions]").dataset.sessions, note: (document.querySelector("[data-future-note]") || {}).innerText || null })); };
  const exp = r => ents.filter(e => e.date <= TODAY && (r === "all" || e.date >= T.addD(TODAY, -(+r - 1)))).length;
  const c7 = await cnt("7"), c30 = await cnt("30"), ca = await cnt("all");
  ok(c7.n === exp("7"), `F4 last 7 days ${c7.n} vs ${exp("7")}`); ok(c30.n === exp("30"), `F4 last 30 days ${c30.n} vs ${exp("30")}`); ok(ca.n === ents.length + 2, `F4 all time counts everything ${ca.n}`);
  ok(c7.note && /2 entries/.test(c7.note) && c30.note && /2 entries/.test(c30.note), `F4 note says how many: "${c7.note}"`); ok(!ca.note, "F4 no note for All time");
  ok(o.errs.length === 0, "F4 console " + o.errs); await o.ctx.close();
}

/* F5 demo viewed on Friday..Sunday: Last 7 days is relative to the last demo day and is not empty */
for (const today of ["2026-06-19", "2026-06-20", "2026-06-21", "2026-06-22"]) {
  const o = await open(b, { today, store: null }), p = o.page;
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" })); await tab(p, "insights"); await p.click('[data-a=range][data-v="7"]'); await p.waitForTimeout(40);
  const r = await p.evaluate(() => ({ n: +document.querySelector("[data-sessions]").dataset.sessions, ref: (document.querySelector("[data-ref-day]") || {}).dataset ? document.querySelector("[data-ref-day]").dataset.refDay : null }));
  const ents = await p.evaluate(() => RCLApp.demo.get().entries.map(e => e.date)); const last = ents.reduce((m, d) => d > m ? d : m, ""); const exp = ents.filter(d => d >= T.addD(last, -6) && d <= last).length;
  ok(r.n > 0 && r.n === exp && r.ref === last, `F5 ${today} (${new Date(T.dnum(today) * 864e5).toUTCString().slice(0, 3)}): last 7 days ${r.n} vs ${exp}, ref ${r.ref} vs ${last}`); await o.ctx.close();
}

/* F6 Clear all resets the Demo form: the Demo switch then makes the default demo, not the old one */
{
  const o = await open(b, { today: TODAY, store: T.docOf(real) }), p = o.page; await tab(p, "setup");
  await p.fill("#demoForm input[name=classrooms]", "9"); await p.fill("#demoForm input[name=weeks]", "30"); await p.fill("#demoForm input[name=seed]", "11"); await p.check("#demoForm input[name=world][value=falling]"); await p.click("[data-a=demogen]"); await p.waitForTimeout(80);
  const h1 = await p.getAttribute("#demoStats", "data-hash"); await p.click("[data-a=src][data-v=mine]");
  await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(60);
  const form = await p.evaluate(() => ({ c: document.querySelector("#demoForm input[name=classrooms]").value, w: document.querySelector("#demoForm input[name=weeks]").value, s: document.querySelector("#demoForm input[name=seed]").value, wd: document.querySelector("#demoForm input[name=world]:checked").value }));
  ok(JSON.stringify(form) === JSON.stringify({ c: "6", w: "40", s: "7050", wd: "rising" }), "F6 form back to defaults " + JSON.stringify(form));
  await p.locator("[data-a=src][data-v=demo]").first().click(); await p.waitForTimeout(100); const st = await p.evaluate(() => ({ ...document.getElementById("demoStats").dataset }));
  ok(st.classrooms === "6" && st.weeks === "40" && st.seed === "7050" && st.world === "rising" && st.hash !== h1, "F6 Demo after Clear all is the default demo " + JSON.stringify(st)); ok(o.errs.length === 0, "F6 console " + o.errs); await o.ctx.close();
}

/* F7 plurals and thousands separators */
{
  const o = await open(b, { today: TODAY, store: null }), p = o.page;
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 100, weeks: 60, seed: 3, world: "rising" })); await tab(p, "resil"); await idle(p);
  const chip = await txt(p, "[data-cnt=lessons]"); ok(/^\d{1,3}(,\d{3})+ lessons$/.test(chip), `F7 chip with separators "${chip}"`);
  await tab(p, "setup"); await p.click("[data-a=democlear]"); await p.waitForTimeout(40);
  // a 1-rating gap: build real data with 14 ratings, 1 short of 15
  const ents = []; const cls = T.CLASSES[0]; let k = 0;
  for (let w = 0; w < 12; w++) for (let j = 0; j < 2; j++) { const d = T.addD("2026-03-02", 7 * w + j); const rated = k < 14; ents.push(T.mkEntry({ id: "p" + k, date: d, classId: cls.id, cname: cls.name, band: cls.band, subject: cls.subject, use: "students", int: "little", s: ["explain"], comp: rated ? "helped" : null })); k++; }
  await p.evaluate(([e]) => { RCLApp.loadMine({ entries: e }); RCLApp.setToday("2026-05-20"); }, [ents]); await tab(p, "fore");
  const prog = await p.evaluate(() => [...document.querySelectorAll("[data-pg] .pg-txt")].map(e => e.textContent.trim()));
  note("F7 progress texts " + JSON.stringify(prog)); ok(!prog.some(x => /\b1 more (ratings|lessons|weeks)\b/.test(x)), "F7 no '1 more ratings/lessons/weeks'");
  ok(prog.some(x => /^1 more (rating|lesson|week)( in the last \d+ weeks)?$/.test(x)) || !prog.some(x => /^1 more/.test(x)), "F7 singular where it is 1");
  ok(o.errs.length === 0, "F7 console " + o.errs); await o.ctx.close();
}

/* F8 Working state and no recompute: big demo is made in slices, Trend toggle and Undo reuse the memo */
{
  const o = await open(b, { today: TODAY, store: null }), p = o.page; await tab(p, "setup");
  await p.fill("#demoForm input[name=classrooms]", "300"); await p.fill("#demoForm input[name=weeks]", "40"); await p.fill("#demoForm input[name=seed]", "5");
  await p.click("[data-a=demogen]"); const busy = await p.evaluate(() => document.getElementById("app").hasAttribute("data-busy") && /Working/.test(document.getElementById("app").innerText)); ok(busy, "F8 Working card right after the tap");
  const ign = await p.evaluate(() => { const e = document.querySelector("[data-a=democlear]"); return !e; }); ok(ign, "F8 no other controls while working");
  await idle(p); const st = await p.evaluate(() => ({ ...document.getElementById("demoStats").dataset })); ok(+st.sessions > 40000 && st.classrooms === "300", "F8 demo made " + JSON.stringify(st));
  // same hash as the synchronous hook
  const hh = await p.evaluate(() => RCLApp.demo.generate({ classrooms: 300, weeks: 40, seed: 5, world: "rising" }).hash); ok(hh === st.hash, `F8 sliced demo = single-run demo (hash ${st.hash} vs ${hh})`);
  await p.click("[data-a=tab][data-v=fore]"); await idle(p); await p.waitForTimeout(50); ok(!!(await p.$("[data-state]")), "F8 Forecast drawn after the Working frame");
  const t = await p.evaluate(async () => { const t0 = performance.now(); document.querySelector("[data-a=trend]").click(); const t1 = performance.now() - t0; document.querySelector("[data-a=trend]").click(); return t1; });
  note("F8 Trend toggle handler ms (unthrottled) " + Math.round(t)); ok(t < 120, `F8 Trend toggle is not a recompute (${Math.round(t)} ms)`);
  await tab(p, "setup"); await p.click("[data-a=democlear]"); const u0 = await p.evaluate(() => performance.now()); await p.click(".toast button"); const ud = await p.evaluate(() => ({ ...document.getElementById("demoStats").dataset })); ok(ud.hash === st.hash, "F8 Undo restores the same demo");
  ok(o.errs.length === 0, "F8 console " + o.errs); await o.ctx.close();
}
T.summary("fix_misc"); await b.close(); process.exit(T.R.fail ? 1 : 0);
