// T1 Teacher morning walkthrough (docs/42). Usage: node v8_T_walkthrough.mjs [390|1280]
// Fix round 1 (docs/41): session 2 now uses the always-visible "Result today?" row (Quiz, type 71, then No AI); W5 checks that row is visible
// before the AI choice; W8 looks for the Delete Undo button (data-a=undodel); R50 is read from index 10 of data-yK (index 3 is now Learning without AI).
import { chromium, open, tab, tap, allTabs, shot, ol, yv, note, info, KEY, saveResults, idle } from "./v8_T_lib.mjs";
const W = +(process.argv[2] || 390);
const b = await chromium.launch();
const { page: p, errs, net } = await open(b, { w: W, time: "2026-12-03T08:00:00" });
const snaps = {};
try {
// --- 0. fresh
const t0 = await p.evaluate(() => document.getElementById("app").innerText);
note("W0", /Add your classes first/.test(t0), "fresh start shows 'Add your classes first'");
await shot(p, "w00_fresh");
// --- 1. Setup: add class
p._taps = 0;
await tap(p, "[data-a=tab][data-v=setup]");
await p.fill("#newName", "Bio P2"); p._taps++;
await p.selectOption("#newBand", "9-12"); p._taps++;
await p.selectOption("#newSubj", "Science"); p._taps++;
await tap(p, "[data-a=addclass]");
info("taps to add a class: " + p._taps);
await shot(p, "w01_setup_added", false);
// --- 2. Log session 1: students used AI, light, homework, better, avg 78
p._taps = 0;
await tab(p, "log");
const preSel = await p.evaluate(() => { const c = document.querySelector("[data-a=class][aria-pressed=true]"); return c ? c.innerText : null; });
note("W1", preSel && /Bio P2/.test(preSel), "Log preselects the only class", preSel);
await tap(p, "[data-a=use][data-v=students]");
await tap(p, "[data-a=int][data-v=little]");
await tap(p, "[data-a=task][data-v=homework]");
const hasAvg = !!(await p.$("#avgIn"));
note("W2", hasAvg, "Class average field appears for Homework");
await tap(p, "[data-a=res][data-v=better]");
const rbShown = !!(await p.$("[data-a=rb]"));
info("'Compared with' (rb) chips shown after Better: " + rbShown);
await p.fill("#avgIn", "78"); p._taps++;
// geometry of the Save button: how far down the page?
const saveY = await p.evaluate(() => { const b = document.querySelector("[data-a=save]"); const r = b.getBoundingClientRect(); return Math.round(r.top + window.scrollY); });
info("Save button y = " + saveY + " px (viewport h " + p.viewportSize().height + ")");
await shot(p, "w02_log_form_filled");
await tap(p, "[data-a=save]");
const toast1 = await p.evaluate(() => document.getElementById("toastHost").innerText);
info("taps for session 1 (incl. Log tab): " + p._taps + "; toast: " + toast1.replace(/\s+/g, " "));
const st1 = await p.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
const e1 = st1.entries[0];
note("W3", st1.entries.length === 1 && e1.avg === 78 && e1.task === "homework" && e1.res === "better" && e1.int === "little" && e1.use === "students", "stored entry 1", { avg: e1.avg, task: e1.task, res: e1.res, rb: e1.rb, int: e1.int });
info("rb stored for entry 1 (teacher did not tap Compared with): " + e1.rb);
await shot(p, "w03_log_after_save1");
snaps.after1 = await allTabs(p, "after1");
// --- 3. Session 2: No AI, quiz, 71
p._taps = 0;
await tab(p, "log");
const afterSaveLog = await p.evaluate(() => document.getElementById("app").innerText.slice(0, 1500));
info("Log after session 1: " + afterSaveLog.replace(/\s+/g, " ").slice(0, 300));
await tap(p, "[data-a=class]");
const hasNew = !!(await p.$("[data-a=sess][data-v=new]"));
note("W4", hasNew, "'+ Another session' chip offered for a second session");
if (hasNew) await tap(p, "[data-a=sess][data-v=new]");
// the "Result today?" row is on the form before the AI choice
const beforeNo = await p.evaluate(() => ({ t: document.getElementById("app").innerText.slice(0, 1500), res: !!document.querySelector("[data-a=task][data-v=quiz]") }));
note("W5", beforeNo.res, "the 'Result today?' chips are visible on the class form before the AI choice (no extra tap)", beforeNo.t.replace(/\s+/g, " ").slice(0, 400));
await tap(p, "[data-a=task][data-v=quiz]");
await p.fill("#avgIn", "71"); p._taps++;
await shot(p, "w04_log_noai_quiz");
await tap(p, "[data-a=use][data-v=none]");
const toastNo = await p.evaluate(() => document.getElementById("toastHost").innerText);
info("toast after No AI: " + toastNo.replace(/\s+/g, " "));
info("taps for session 2: " + p._taps);
const st2 = await p.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
const e2 = st2.entries.find(e => e.use === "none");
note("W6", st2.entries.length === 2 && e2 && e2.task === "quiz" && e2.avg === 71 && e2.sid === 2, "stored entry 2 (No AI, quiz, 71, session 2)", e2 && { task: e2.task, avg: e2.avg, sid: e2.sid, n: st2.entries.length });
snaps.after2 = await allTabs(p, "after2");
// invalid avg check
await tab(p, "log"); await tap(p, "[data-a=class]");
await p.click("[data-a=sess][data-v='1']"); await p.fill("#avgIn", "780"); await p.click("[data-a=save]"); await p.waitForTimeout(50);
const tInv = await p.evaluate(() => document.getElementById("toastHost").innerText);
const st2b = await p.evaluate(k => JSON.parse(localStorage.getItem(k)), KEY);
note("W7", /0 to 100/.test(tInv) && st2b.entries.find(e => e.sid === 1).avg === 78, "avg 780 rejected with toast, stored value unchanged", tInv);
await p.fill("#avgIn", "78");  // restore form (not saved)
// --- 4. Delete one entry (History) and look for Undo
await tab(p, "history");
const delBtns = await p.$$("[data-a=del]");
await delBtns[0].click(); await p.waitForTimeout(550);
await p.click("[data-a=del].armed"); await p.waitForTimeout(80);
const delToast = await p.evaluate(() => document.getElementById("toastHost").innerText);
const undoAfterDel = !!(await p.$("#toastHost [data-a=undodel]"));
note("W8", undoAfterDel, "Delete in History offers Undo", delToast.replace(/\s+/g, " "));
snaps.afterDel = await allTabs(p, "afterDel");
await shot(p, "w05_after_delete");
// restore: since no Undo after delete, re-log via Log (what a teacher would have to do)
let restoredBy = "undo";
if (undoAfterDel) { await p.click("#toastHost [data-a=undodel]"); await p.waitForTimeout(60); const nU = await p.evaluate(k => JSON.parse(localStorage.getItem(k)).entries.length, KEY); note("W8b", nU === 2, "Undo after Delete brings the entry back (" + nU + " entries)"); }
else {
  restoredBy = "re-log";
  const left = await p.evaluate(k => JSON.parse(localStorage.getItem(k)).entries.map(e => e.sid + ":" + e.use), KEY);
  info("left after delete: " + left);
  await tab(p, "log"); await tap(p, "[data-a=class]");
  const missing = left[0].startsWith("1:") ? 2 : 1;
  if (await p.$("[data-a=sess][data-v=new]")) await p.click("[data-a=sess][data-v=new]");
  if (missing === 1) { await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=int][data-v=little]"); await p.click("[data-a=task][data-v=homework]"); await p.click("[data-a=res][data-v=better]"); await p.fill("#avgIn", "78"); await p.click("[data-a=save]"); }
  else { await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(40); if (!(await p.$("[data-a=task][data-v=quiz]"))) { await p.click("[data-a=class]"); const sx = await p.$$("[data-a=sess]"); await sx[sx.length - 2].click(); } await p.click("[data-a=task][data-v=quiz]"); await p.fill("#avgIn", "71"); await p.click("[data-a=save]"); }
  await p.waitForTimeout(60);
}
// Undo of a save: log a third session then Undo from the toast
await tab(p, "log"); await p.click("[data-a=class]"); if (await p.$("[data-a=sess][data-v=new]")) await p.click("[data-a=sess][data-v=new]");
await p.click("[data-a=use][data-v=teacher]"); await p.click("[data-a=save]"); await p.waitForTimeout(60);
const nBefore = await p.evaluate(k => JSON.parse(localStorage.getItem(k)).entries.length, KEY);
const und = await p.$("#toastHost [data-a=undo]");
if (und) { await und.click(); await p.waitForTimeout(80); }
const nAfter = await p.evaluate(k => JSON.parse(localStorage.getItem(k)).entries.length, KEY);
note("W9", und && nBefore === 3 && nAfter === 2, `Undo on the save toast removes the just-saved session (${nBefore} -> ${nAfter})`);
const undoLog = await p.evaluate(() => document.getElementById("app").innerText.slice(0, 900).replace(/\s+/g, " "));
info("Log after Undo of a save: " + undoLog.slice(0, 300));
snaps.afterRestore = await allTabs(p, "afterRestore");
info("restored by: " + restoredBy);
// --- 5. Seed ~28 weeks of history for Bio P2 and reload
const seeded = await p.evaluate((KEY) => {
  const D = JSON.parse(localStorage.getItem(KEY)); const c = D.classes[0];
  let s = 12345; const r = () => { s = (s * 1103515245 + 12345) % 2147483648; return s / 2147483648; };
  const iso = d => d.toISOString().slice(0, 10);
  const start = new Date(Date.UTC(2026, 4, 18)); // Mon 18 May 2026
  const out = []; let n = 0;
  for (let w = 0; w < 29; w++) {
    const mon = new Date(start.getTime() + w * 7 * 864e5);
    if (mon.getUTCMonth() === 6 || (mon.getUTCMonth() === 7 && mon.getUTCDate() < 17)) continue; // summer break July to mid Aug
    for (const dOff of [0, 2, 4]) {
      const d = new Date(mon.getTime() + dOff * 864e5); const ds = iso(d); if (ds >= "2026-12-03") continue;
      const late = w > 18; // more AI later in the term
      const u = r(); const use = u < (late ? 0.3 : 0.5) ? "none" : u < 0.6 ? "teacher" : "students";
      const int = use === "students" ? (r() < (late ? 0.5 : 0.2) ? "most" : r() < 0.5 ? "half" : "little") : null;
      let task = null, avg = null, res = null;
      if (dOff === 4) task = "homework"; if (dOff === 2 && w % 2 === 1) task = "quiz"; if (dOff === 0 && w % 3 === 2) task = "collab"; if (dOff === 0 && w % 6 === 5) task = "project";
      if (w === 15 && dOff === 2) task = "final";
      const finalNoAI = task === "final";
      const useF = finalNoAI ? "none" : use;
      if (task) { const base = { homework: 76, quiz: 70, collab: 79, project: 80, final: 66 }[task]; const lift = int === "most" ? 8 : int ? 4 : 0; avg = Math.round(10 * Math.min(100, base + lift + (r() - 0.5) * 10 - (late && !int ? 3 : 0))) / 10; res = avg > base + 4 ? "better" : avg < base - 4 ? "worse" : "same"; }
      out.push({ id: "seed" + (n++), date: ds, sid: 1, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use: useF, t: useF === "teacher" ? ["lesson_prep"] : [], s: useF === "students" ? ["explain"] : [], mins: useF === "teacher" ? 15 : null, comp: useF === "students" ? "same" : null, flag: "none", note: "", ts: Date.parse(ds + "T09:00:00Z"), task, arr: [], amode: null, resolved: "", tp: "", int: useF === "students" ? int : null, res: task ? res : null, rb: task ? "usual" : null, avg });
    }
  }
  D.entries = D.entries.concat(out); localStorage.setItem(KEY, JSON.stringify(D));
  return { added: out.length, results: out.filter(e => e.task).length, first: out[0].date, last: out[out.length - 1].date };
}, KEY);
info("seeded: " + JSON.stringify(seeded));
await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length);
snaps.seeded = await allTabs(p, "seeded");
await tab(p, "fore");
let o = await ol(p);
note("W10", o && o.outlookState === "OL-READY", "seeded real class (28 weeks): outlook OL-READY", o && { state: o.outlookState, cls: o.olClass, pg: snaps.seeded.fore.pg });
if (o && o.outlookState === "OL-READY") {
  const ys = []; for (let k = 1; k <= 10; k++) ys.push(yv(o, k)[0]);
  note("W11", ys.every(Number.isFinite), "Year 1..10 values drawn for Bio P2", "L50 " + ys.join(" "));
  info("F50 (Learning without AI): " + [1,2,3,4,5,6,7,8,9,10].map(k => yv(o, k)[3]).join(" ") + " | R50 (kept without AI): " + [1,2,3,4,5,6,7,8,9,10].map(k => yv(o, k)[10]).join(" "));
  const optText = await p.evaluate(() => [...document.querySelectorAll("#outlook select.vsel")].map(s => s.id + "=" + s.options[s.selectedIndex].text));
  info("plan selects (as logged): " + optText.join(" | "));
  info("recent heavy share H (as logged): " + o.olH);
  const base = o.y10;
  const mv = {};
  for (const [id, v] of [["everyday", "heavy"], ["everyday", "none"], ["homework", "heavy"], ["quiz", "heavy"], ["project", "none"], ["collab", "heavy"]]) {
    await p.selectOption("#ol-" + id, v); await p.waitForTimeout(60); const q = await ol(p); mv[id + "=" + v] = [yv(q, 10)[0], yv(q, 10)[3], yv(q, 10)[8]]; await p.selectOption("#ol-" + id, "logged"); await p.waitForTimeout(40);
  }
  info("Bio P2 Y10 [L50,F50,pTip] base " + JSON.stringify([yv(o,10)[0], yv(o,10)[3], yv(o,10)[8]]) + " " + JSON.stringify(mv));
  note("W12", Object.values(mv).some(x => x[0] !== yv(o,10)[0] || x[1] !== yv(o,10)[3]), "real class outlook responds to plan changes");
  note("W12b", (await ol(p)).y10 === base, "back to As logged restores exactly");
  await shot(p, "w06_fore_seeded_ready");
  const el = await p.$("#outlook"); await el.screenshot({ path: (await import("path")).resolve((await import("./v8_T_lib.mjs")).SHOTS, "w07_outlook_section_" + W + ".png") });
  // add one more result today in Log and confirm the outlook moves (sync)
  await tab(p, "log"); await p.click("[data-a=class]"); if (await p.$("[data-a=sess][data-v=new]")) await p.click("[data-a=sess][data-v=new]");
  await p.click("[data-a=use][data-v=students]"); await p.click("[data-a=int][data-v=most]"); await p.click("[data-a=task][data-v=quiz]"); await p.fill("#avgIn", "92"); await p.click("[data-a=save]"); await p.waitForTimeout(60);
  await tab(p, "fore"); const o2 = await ol(p);
  note("W13", o2.y10 !== base, "a new result logged today changes the outlook without reload", [base.split(",").slice(0,4), o2.y10.split(",").slice(0,4)]);
  const u2 = await p.$("#toastHost [data-a=undo]"); info("Undo toast still visible after tab switch: " + !!u2);
}
// stale check: what does a teacher see for a class with a gap > 28 days? (move clock 40 days)
} catch (e) { note("WX", false, "walkthrough crashed", String(e.stack || e)); await shot(p, "wX_crash"); }
note("W-ERR", errs.length === 0, "no console errors/warnings", errs);
note("W-NET", net.length === 0, "no network", net);
const fs = await import("fs");
fs.writeFileSync(new URL("./shots_v8_T/walk_snaps_" + W + ".json", import.meta.url), JSON.stringify(snaps, null, 1));
saveResults("walk_" + W);
await b.close();
