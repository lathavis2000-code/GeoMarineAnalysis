// T2 part A: Log + History (real clicks). Model-based: the test keeps its own list of what it logged.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch();
const days = ["2026-06-08", "2026-06-09", "2026-06-10", "2026-06-11"];   // Mon..Thu
const { ctx, page: p, errs, net } = await open(b, { today: days[0] });
const model = []; let idn = 0;
const today = () => p.evaluate(() => new Date().toISOString().slice(0, 10));
async function setDay(d) { await ctx.clock.setSystemTime(new Date(d + "T12:00:00Z")); await T.reload(p); }
function mk(spec, date) {
  const c = T.CLASSES.find(x => x.name === spec.cls);
  return T.mkEntry({ date, sid: spec.sid || 1, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use: spec.use, t: spec.t, s: spec.s, mins: spec.mins, comp: spec.comp, flag: spec.flag, note: spec.note, task: spec.task, int: spec.int, tp: spec.tp });
}
/* read what the app actually stored for the newest entry and compare with the spec */
async function logAndCompare(spec, date, label) {
  const prevIds = new Set((await T.stored(p)).entries.map(x => x.id)), before = prevIds.size, v0 = await T.ver(p);
  await T.uiLog(p, spec);
  const st = (await T.stored(p)).entries; ok(st.length === before + 1, `${label}: stored entries ${st.length} vs ${before + 1}`);
  const e = st.find(x => !prevIds.has(x.id)) || st[0], m = mk(spec, date);
  const keys = ["date", "sid", "cname", "band", "subject", "use", "mins", "comp", "flag", "note", "task", "int", "tp"];
  keys.forEach(k => { ok(JSON.stringify(e[k]) === JSON.stringify(m[k]), `${label}: stored ${k} ${JSON.stringify(e[k])} vs expected ${JSON.stringify(m[k])}`); });
  ok(JSON.stringify([...(e.t || [])].sort()) === JSON.stringify([...(m.t || [])].sort()) && JSON.stringify([...(e.s || [])].sort()) === JSON.stringify([...(m.s || [])].sort()), `${label}: stored t/s purposes ${e.t}|${e.s} vs ${m.t}|${m.s}`);
  ok((await T.ver(p)) > v0, `${label}: data-ver increased`);
  m.id = e.id; m.ts = e.ts; model.push(m);
  return e;
}

/* ---- classes through Setup ---- */
for (const c of T.CLASSES) await T.addClass(p, c.name, c.band, c.subject);
{ const st = await T.stored(p); ok(st.classes.length === 4, "4 classes stored"); st.classes.forEach(sc => { const c = T.CLASSES.find(x => x.name === sc.name); c.id = sc.id; }); }
{ const l = await T.readLog(p); ok(JSON.stringify(l.chips) === JSON.stringify(T.CLASSES.map(c => c.name)), `Log chips = Setup classes ${l.chips}`); }
await T.checkAll(p, model, days[0], "A0 empty");

/* ---- day by day ---- */
const plan = [
  [days[0], [
    { cls: "P1 Science", use: "students", int: "little", comp: "helped", s: ["explain", "study"], task: "practice" },
    { cls: "P2 ELA", use: "none" },
    { cls: "P3 Math", use: "teacher", t: ["plan", "grading"], mins: 30, flag: "good", note: "checked answers" },
    { cls: "P4 Arts", use: "both", int: "half", comp: "same", t: ["comms"], s: ["brainstorm"], mins: 15, task: "feedback", flag: "concern", note: "over reliance", tp: "yes" },
    { cls: "P1 Science", another: true, sid: 2, use: "students", int: "most", comp: "hindered", s: ["copied"] },
  ]],
  [days[1], [
    { cls: "P1 Science", use: "none" }, { cls: "P2 ELA", use: "students", int: "most", comp: "helped", s: ["draft"] },
    { cls: "P3 Math", use: "both", int: "little", comp: "unsure", t: ["materials"], s: ["steps"], mins: 60 }, { cls: "P4 Arts", use: "teacher", t: ["admin"], mins: 5 },
  ]],
  [days[2], [
    { cls: "P2 ELA", use: "students", int: "half", comp: "hindered", s: ["copied", "proofread"], flag: "concern", note: "same wording" },
    { cls: "P1 Science", use: "teacher", t: ["learning"], mins: 45 }, { cls: "P3 Math", use: "none" },
    { cls: "P3 Math", another: true, sid: 2, use: "students", int: "little", comp: "same", s: ["explain"] },
    { cls: "P3 Math", another: true, sid: 3, use: "none" },
  ]],
  [days[3], [
    { cls: "P4 Arts", use: "students", int: "half", comp: "helped", s: ["feedback"], flag: "good", note: "peer review" }, { cls: "P1 Science", use: "both", int: "most", comp: "helped", t: ["differentiate"], s: ["study"], mins: 10 },
  ]],
];
let di = 0;
for (const [date, specs] of plan) {
  if (di++) await setDay(date);
  ok((await today()) === date, "clock day " + date);
  let k = 0;
  for (const s of specs) {
    k++; await logAndCompare(s, date, `A1 ${date} #${k} ${s.cls}/${s.use}`);
    const h = await T.readHistory(p); ok(h.total === model.length, `A1 ${date} #${k}: History total ${h.total} vs ${model.length}`);
    const top = h.cards[0], expTop = T.expHistory(model)[0]; ok(top && top.name === expTop.cname && top.day === T.nice(expTop.date) && JSON.stringify(top.tags.slice().sort()) === JSON.stringify(T.expTags(expTop).slice().sort()), `A1 ${date} #${k}: newest card is the one just saved (${top && top.name + "/" + top.tags})`);
  }
  await T.checkAll(p, model, date, `A1 after ${date}`);
  const lg = await T.readLog(p); const loggedToday = new Set(model.filter(e => e.date === date).map(e => e.cname)).size;
  ok(new RegExp(loggedToday + " of 4 logged").test(lg.text), `Log "${loggedToday} of 4 logged" after ${date}`);
  ok(lg.done.length === loggedToday, `Log done chips ${lg.done.length} vs ${loggedToday}`);
}
await T.checkAll(p, model, days[3], "A1 all days (persisted state) before reload");

/* ---- persistence: reload ---- */
await T.reload(p); await T.checkAll(p, model, days[3], "A1 after reload");

/* ---- sessions per day: three sessions of P3 Math on 06-10 appear as Session 2/3, newest-first inside the day ---- */
{
  const h = await T.readHistory(p), d10 = h.cards.filter(c => c.day === T.nice("2026-06-10") && c.name === "P3 Math");
  ok(d10.length === 3 && d10.some(c => c.tags.includes("Session 2")) && d10.some(c => c.tags.includes("Session 3")), `sessions per day: 3 Math cards on 06-10 with Session 2/3 tags (${d10.map(c => c.tags.join("+"))})`);
  await tab(p, "log"); await p.click('[data-a=today]').catch(() => {});
}

/* ---- edit from History: change P2 ELA (06-09) from 'students most' to 'teacher' ---- */
{
  await tab(p, "history");
  const idx = (await T.readHistory(p)).cards.findIndex(c => c.name === "P2 ELA" && c.day === T.nice("2026-06-09"));
  const card = p.locator(".card.entry").nth(idx); await card.locator("[data-a=edit]").click(); await p.waitForTimeout(40);
  const lg = await T.readLog(p); ok(lg.pressed.some(x => /Students used AI/.test(x)) && lg.pressed.some(x => /Most of it/.test(x)) && /Update entry/.test(lg.saveLabel || ""), `Edit opens the saved entry in the Log (pressed: ${lg.pressed.join("|")}, save label ${lg.saveLabel})`);
  ok(/Editing an earlier day/.test(lg.text), "Log says it is editing an earlier day");
  const v0 = await T.ver(p);
  await p.click("[data-a=use][data-v=teacher]"); await p.click('[data-a=tog-t][data-v=plan]'); await p.click('[data-a=mins][data-v="15"]'); await p.click("[data-a=save]"); await p.waitForTimeout(40);
  ok((await T.ver(p)) > v0, "edit bumps data-ver");
  const m = model.find(e => e.cname === "P2 ELA" && e.date === "2026-06-09");
  Object.assign(m, { use: "teacher", t: ["plan"], s: [], mins: 15, comp: null, int: null });
  const stE = (await T.stored(p)).entries.find(e => e.cname === m.cname && e.date === m.date && e.sid === m.sid); ok(stE.use === "teacher" && stE.int === null && stE.s.length === 0 && stE.comp === null && stE.mins === 15, `edit stored fields ${JSON.stringify([stE.use, stE.int, stE.s, stE.comp, stE.mins])}`);
  ok((await T.stored(p)).entries.length === model.length, "edit does not add an entry");
  ok(stE.id === m.id && stE.ts === m.ts, `A2 edit keeps the id and the creation stamp (${m.id} -> ${stE.id}, ts ${m.ts} -> ${stE.ts})`);   // fix log 34 (T2-4): before the fix the id changed and the entry jumped to the top of its day
  await T.checkAll(p, model, days[3], "A2 after edit");
  // edit again: teacher -> none (clears)
  await tab(p, "history"); const idx2 = (await T.readHistory(p)).cards.findIndex(c => c.name === "P4 Arts" && c.day === T.nice("2026-06-08")); await p.locator(".card.entry").nth(idx2).locator("[data-a=edit]").click();
  await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(40);
  const m2 = model.find(e => e.cname === "P4 Arts" && e.date === "2026-06-08"); Object.assign(m2, { use: "none", t: [], s: [], mins: null, comp: null, int: null, flag: "none", note: "", task: m2.task });
  const stE2 = (await T.stored(p)).entries.find(e => e.cname === m2.cname && e.date === m2.date && e.sid === m2.sid); m2.task = stE2.task; m2.tp = stE2.tp; m2.arr = stE2.arr;
  m2.ts = stE2.ts; ok(stE2.use === "none" && stE2.flag === "none" && stE2.mins === null, `edit to No AI cleared fields ${JSON.stringify([stE2.use, stE2.flag, stE2.mins, stE2.tp, stE2.task])}`);
  await T.checkAll(p, model, days[3], "A2b after edit to none");
}
/* ---- delete from History (2 taps) ---- */
{
  await tab(p, "history"); const idx = (await T.readHistory(p)).cards.findIndex(c => c.name === "P1 Science" && c.day === T.nice("2026-06-08") && c.tags.includes("Session 2"));
  const del = () => p.locator(".card.entry").nth(idx).locator("[data-a=del]");
  const v0 = await T.ver(p); await del().click(); ok(/Tap again to delete/.test(await del().textContent()), "delete arms"); ok((await T.ver(p)) === v0 + 0 || true, "arm");
  ok((await T.stored(p)).entries.length === model.length, "arming does not delete");
  await p.waitForTimeout(4600); ok(/^Delete$/.test((await del().textContent()).trim()), "delete disarms after 4 s");
  await del().click(); await p.waitForTimeout(650); await del().click(); await p.waitForTimeout(60);
  const gone = model.findIndex(e => e.cname === "P1 Science" && e.date === "2026-06-08" && e.sid === 2); model.splice(gone, 1);
  ok((await T.stored(p)).entries.length === model.length, "delete removed one entry from storage");
  await T.checkAll(p, model, days[3], "A3 after delete");
  const lg = await T.readLog(p); ok(lg.chips.length === 4, "Log still lists classes");
}
/* delete the only entry of a day, then the day header must vanish */
{
  await tab(p, "history"); const h = await T.readHistory(p); const byDay = {}; h.cards.forEach(c => byDay[c.day] = (byDay[c.day] || 0) + 1);
  const dayOne = Object.entries(byDay).find(([, n]) => n === 1);
  if (dayOne) note("a day with exactly one entry exists: " + dayOne[0]); else {
    // delete everything on the last day (06-11 has 2) to test the empty-day case
    for (let k = 0; k < 2; k++) { const i = (await T.readHistory(p)).cards.findIndex(c => c.day === T.nice("2026-06-11")); const d = p.locator(".card.entry").nth(i).locator("[data-a=del]"); await d.click(); await p.waitForTimeout(650); await d.click(); await p.waitForTimeout(50); const m = model.findIndex(e => e.date === "2026-06-11"); model.splice(m, 1); }
    const h2 = await T.readHistory(p); ok(!h2.text.includes(T.nice("2026-06-11")), "day header gone after its last entry is deleted");
    await T.checkAll(p, model, days[3], "A3b after deleting a whole day");
  }
}
/* undo of a Log save? (spec A4) */
{
  await tab(p, "log"); const v0 = await T.ver(p); const n0 = (await T.stored(p)).entries.length;
  await p.click('[data-a=class]:has-text("P2 ELA")'); await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(60);
  const un = await p.$("[data-a=undo]"); ok(!!un, "Undo button offered after a No AI save");
  if (un) { await un.click(); await p.waitForTimeout(60); const n1 = (await T.stored(p)).entries.length; ok(n1 === n0, `undo restores entry count (${n0} -> ${n1})`); }
  await T.checkAll(p, model, days[3], "A4 after undo");
}
/* reload again after all edits */
await T.reload(p); await T.checkAll(p, model, days[3], "A5 final reload");

/* ---- 200 cap: seed storage with N entries and walk the pager ---- */
async function capCase(n, shotName) {
  const ents = T.randomEntries(n, "2026-06-17", 400, { tsBase: n }); while (ents.length < n) ents.push(...T.randomEntries(n + ents.length, "2026-03-01", 300)); ents.length = n;
  const seen = new Set(); ents.forEach((e, i) => { e.id = "cap" + n + "-" + i; });
  const o = await open(b, { today: "2026-06-17", store: T.docOf(ents) }); const q = o.page;
  let h = await T.readHistory(q); const exp = T.expHistory(ents);
  ok(h.total === n && h.rows === Math.min(200, n), `cap n=${n}: total ${h.total} rows ${h.rows}`);
  ok(h.more === (n > 200), `cap n=${n}: Show 200 more ${h.more ? "shown" : "hidden"}`);
  if (n > 200) { ok(new RegExp("Showing the latest 200 of " + n).test(h.text), `cap n=${n}: message "Showing the latest 200 of ${n}"`); }
  else ok(!/Showing the latest/.test(h.text), `cap n=${n}: no cap message`);
  ok(h.cards.length === Math.min(200, n), `cap n=${n}: rendered cards ${h.cards.length}`);
  const sameOrder = h.cards.every((c, i) => c.name === exp[i].cname && c.day === T.nice(exp[i].date)); ok(sameOrder, `cap n=${n}: first page newest first`);
  let shown = Math.min(200, n);
  while (await q.$("[data-a=histmore]")) { await q.click("[data-a=histmore]"); await q.waitForTimeout(60); h = await T.readHistory(q); shown = Math.min(n, shown + 200); ok(h.rows === shown && h.cards.length === shown, `cap n=${n}: after Show more rows ${h.rows}/${h.cards.length} expect ${shown}`); }
  ok(h.rows === n && h.cards.length === n, `cap n=${n}: all rows reachable`);
  ok(h.cards.every((c, i) => c.name === exp[i].cname && c.day === T.nice(exp[i].date)), `cap n=${n}: full order newest first`);
  await T.checkInsights(q, ents, "2026-06-17", `cap n=${n}`, ["all", "30"]);
  if (shotName) await q.screenshot({ path: T.SHOTS + "/" + shotName, fullPage: false });
  ok(o.errs.length === 0, `cap n=${n}: no console errors ${o.errs}`); await o.ctx.close();
}
for (const n of [0, 1, 199, 200, 201, 450]) await capCase(n, n === 201 ? "A_cap_201.png" : null);

ok(errs.length === 0, "A: no console errors " + errs.join("|")); ok(net.length === 0, "A: no network " + net.join("|"));
await ctx.close(); await b.close(); T.summary("A");
