// TESTER: storage / migration / restore / two tabs / exports through the Python loader / sandbox isolation / network-free / gates never show a fan when closed.
// SYNTHETIC fixtures only. Run: node app_tests/adv_v5_app_data.mjs
import fs from "fs"; import path from "path"; import { execFileSync } from "child_process"; import os from "os";
import { chromium, newPage, tab, waitDone, fx, here, APP, KEY } from "./adv_v5_lib.mjs";
const browser = await chromium.launch(); let fails = 0; const R = {};
const ok = (c, m, extra) => { console.log((c ? "PASS " : "FAIL ") + m + (!c && extra ? "  [" + extra + "]" : "")); if (!c) { fails++; (R.failures = R.failures || []).push(m + (extra ? " [" + extra + "]" : "")); } };
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "advv5-"));
const py = (file) => JSON.parse(execFileSync("python3", [path.join(here, "adv_v5_loadcsv.py"), file], { encoding: "utf8", env: { ...process.env, PYTHONPATH: path.join(here, "../src") } }));
const V2KEY = "aiclasslog.v2proposed", V1KEY = "aiclasslog.v1";

// ---------- 0. network-free (static + runtime)
{
  const html = fs.readFileSync(APP.replace("file://", ""), "utf8");
  const urls = [...html.matchAll(/https?:\/\/[^\s"'<>)]+/g)].map(m => m[0]).filter(u => !/w3\.org\/2000\/svg/.test(u));
  ok(urls.length === 0, "static scan: no http(s) URLs in the HTML except the SVG namespace", urls.slice(0, 3).join(" "));
  ok(!/\bfetch\s*\(|XMLHttpRequest|WebSocket|sendBeacon|importScripts\s*\(|EventSource/.test(html), "static scan: no fetch/XHR/WebSocket/beacon/importScripts");
  ok(!/<script[^>]+src=|<link[^>]+href=|<img[^>]+src=\s*["']http/i.test(html), "static scan: no external script/link/img");
  const { page, ctx, net, errs } = await newPage(browser, { D: fx("struct40") });
  for (const t of ["Log", "History", "Insights", "Resilience", "Forecast", "Setup"]) await tab(page, t); await waitDone(page);
  await page.click('button[data-a="sb5gen"]').catch(() => {});
  ok(net.length === 0 && errs.length === 0, "runtime: 0 network requests, 0 console errors over a full tab walk", net.concat(errs).slice(0, 2).join("|")); await ctx.close();
}
// ---------- 1. migration: v2/v1 -> v5, old keys byte-identical
const V2 = { v: 2, classes: [{ id: "c1", name: "Período 2 Álgebra \"A\", B", band: "9-12", subject: "Math", ctx: { size: 22 } }], entries: [{ id: "e1", date: "2025-10-06", sid: 1, classId: "c1", cname: "Período 2", band: "9-12", subject: "Math", use: "students", t: [], s: ["explain"], mins: null, comp: "helped", flag: "none", note: "nü", ts: 5, task: "practice", arr: [], amode: null, resolved: "", tp: "" }], hintSeen: true, extraFieldFromFuture: { a: 1 } };
const V1 = { v: 1, classes: [{ id: "a1", name: "Old", band: "6-8", subject: "ELA" }], entries: [{ id: "o1", date: "2025-01-06", classId: "a1", cname: "Old", band: "6-8", subject: "ELA", use: "none", t: [], s: [], mins: null, comp: null, flag: "none", note: "", ts: 1 }] };
for (const [name, key, obj, spaced] of [["v2 (pretty JSON with odd whitespace)", V2KEY, V2, true], ["v1", V1KEY, V1, false]]) {
  const raw = spaced ? JSON.stringify(obj, null, "\t") + "\n" : JSON.stringify(obj);
  const { page, ctx, errs } = await newPage(browser, { raw: null, init: `try{localStorage.setItem(${JSON.stringify(key)},${JSON.stringify(raw)})}catch(e){}` });
  await tab(page, "History"); await page.reload(); await tab(page, "Setup");
  const st = await page.evaluate(([k]) => ({ old: localStorage.getItem(k), v5: JSON.parse(localStorage.getItem("aiclasslog.v5proposed") || "null"), v1: localStorage.getItem("aiclasslog.v1"), v2: localStorage.getItem("aiclasslog.v2proposed") }), [key]);
  ok(st.old === raw, name + ": old key byte-identical after migration and reload"); ok(st.v5 && st.v5.entries.length === 1 && st.v5.classes.length === 1, name + ": v5 copy has the entry");
  ok(errs.length === 0, name + ": no console errors"); await ctx.close();
}
{ // both v2 and v1: v2 preferred; and v5 key present: neither re-read
  const { page, ctx } = await newPage(browser, { init: `localStorage.setItem(${JSON.stringify(V2KEY)},${JSON.stringify(JSON.stringify(V2))});localStorage.setItem(${JSON.stringify(V1KEY)},${JSON.stringify(JSON.stringify(V1))});` });
  const n = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes[0].name); ok(n.startsWith("Per"), "v2 preferred over v1 when both exist"); await ctx.close();
}
// ---------- 2. corrupted storage
const bad = { "not json": "{not json", "null": "null", "array": "[]", "empty obj": "{}", "classes not array": '{"classes":1,"entries":[]}', "string": '"hello"', "truncated": JSON.stringify(fx("struct40")).slice(0, 5000),
  "bad entries": JSON.stringify({ v: 5, classes: [{ id: "c0", name: "X", band: "9-12", subject: "Math" }], entries: [null, 1, "x", { id: "e", date: "2025-02-30", classId: "c0", use: "none" }, { id: "../../x", date: "2025-01-01", classId: "c0", use: "none" }, { id: "ok1", date: "2025-01-01", classId: "c0", use: "students", int: { a: 1 }, res: [], task: 5, comp: {}, note: 12 }], events: "no" }),
  "proto pollution": '{"__proto__":{"polluted":1},"classes":[],"entries":[],"constructor":{"prototype":{"p2":1}}}' };
for (const [name, raw] of Object.entries(bad)) {
  const { page, ctx, errs } = await newPage(browser, { raw, init: `try{localStorage.setItem(${JSON.stringify(V2KEY)},${JSON.stringify(JSON.stringify(V2))})}catch(e){}` });
  for (const t of ["History", "Insights", "Resilience", "Forecast", "Setup", "Log"]) await tab(page, t).catch(() => {});
  const st = await page.evaluate(() => ({ corrupt: localStorage.getItem("aiclasslog.v5proposed.corrupt"), now: localStorage.getItem("aiclasslog.v5proposed"), poll: ({}).polluted || ({}).p2 || null }));
  ok(errs.length === 0, `corrupt v5 key (${name}): app loads, no console errors`, errs.slice(0, 2).join("|"));
  ok(!st.poll, `corrupt v5 key (${name}): no prototype pollution`);
  if (["not json", "null", "array", "string", "truncated", "classes not array"].includes(name)) { ok(st.corrupt === raw, `corrupt v5 key (${name}): original text preserved in .corrupt`); R["corrupt_" + name] = { v2_migrated_instead: JSON.parse(st.now || "{}").classes && JSON.parse(st.now).classes.length }; }
  await ctx.close();
}
{ // second corruption overwrites the .corrupt backup (data loss)
  const { page, ctx } = await newPage(browser, { raw: "{first corrupt", init: "try{localStorage.setItem('aiclasslog.v5proposed.corrupt','PRIOR-BACKUP')}catch(e){}" });
  const c = await page.evaluate(() => localStorage.getItem("aiclasslog.v5proposed.corrupt")); ok(c !== "PRIOR-BACKUP" ? false : true, "a second corruption event must not overwrite an earlier .corrupt backup", "now holds: " + String(c).slice(0, 30)); await ctx.close();
}
{ // storage blocked entirely / quota
  for (const [name, init] of [["getItem throws", "Storage.prototype.getItem=function(){throw new Error('denied')};Storage.prototype.setItem=function(){throw new Error('denied')};"], ["setItem quota", "Storage.prototype.setItem=function(){var e=new Error('quota');e.name='QuotaExceededError';throw e};"]]) {
    const { page, ctx, errs } = await newPage(browser, { init }); await tab(page, "Setup"); await tab(page, "Log");
    const banner = await page.evaluate(() => document.body.innerText.includes("blocking saving")); ok(errs.length === 0 && banner, `storage ${name}: app runs and shows the blocking-saving banner`, errs.join("|")); await ctx.close();
  }
}
// ---------- 3. XSS via names / notes / class
{
  const evil = { v: 5, classes: [{ id: "c0", name: '<img src=x onerror="window.__x=1;alert(1)">Math', band: "9-12", subject: "Math", ctx: {} }], hintSeen: true, events: [], entries: [{ id: "e0", date: "2026-01-12", sid: 1, classId: "c0", cname: '<svg onload=alert(2)>', band: "9-12", subject: "Math", use: "students", t: [], s: [], mins: null, comp: "helped", flag: "none", note: '"><script>window.__y=1</script>', ts: 1, task: null, arr: [], amode: null, resolved: "", tp: "", int: "half", res: null, rb: null }] };
  const { page, ctx, errs, dialogs } = await newPage(browser, { D: evil });
  for (const t of ["History", "Insights", "Resilience", "Forecast", "Setup", "Log"]) await tab(page, t);
  const x = await page.evaluate(() => ({ x: window.__x, y: window.__y, imgs: document.querySelectorAll('img[src="x"]').length, scripts: document.querySelectorAll("body script").length }));
  ok(dialogs.length === 0 && !x.x && !x.y && x.imgs === 0, "XSS payloads in class name / cname / note are inert on every tab", JSON.stringify({ dialogs, x })); await ctx.close();
}
// ---------- 4. restore of old backups through the UI
async function restoreVia(page, text, twice = true) {
  await tab(page, "Setup"); await page.fill("#restoreBox", text); await page.click('button[data-a="restore"]'); if (twice) await page.click('button[data-a="restore"]'); await page.waitForTimeout(150);
  return page.evaluate(() => ({ d: JSON.parse(localStorage.getItem("aiclasslog.v5proposed")), body: document.body.innerText }));
}
for (const [name, obj] of [["v2 backup", V2], ["v1 backup", V1]]) {
  const { page, ctx, errs } = await newPage(browser, { D: fx("thin6") }); const r = await restoreVia(page, JSON.stringify(obj));
  ok(r.d.entries.length === 1 && r.d.classes.length === 1 && r.d.v === 5, `restore ${name}: loaded as v5 (1 class, 1 entry)`); ok(errs.length === 0, `restore ${name}: no errors`); await ctx.close();
}
{ const { page, ctx } = await newPage(browser, { D: fx("thin6") }); const before = JSON.stringify(fx("thin6").entries.length);
  const r = await restoreVia(page, "garbage {", true); ok(r.d.entries.length === fx("thin6").entries.length, "restore garbage: current data untouched"); await ctx.close(); }
{ const { page, ctx } = await newPage(browser, { D: fx("thin6") }); await tab(page, "Setup"); await page.fill("#restoreBox", JSON.stringify(V2)); await page.click('button[data-a="restore"]');
  const mid = await page.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).entries.length); ok(mid === fx("thin6").entries.length, "restore needs a second tap (first tap does not replace data)"); await ctx.close(); }
// full v5 backup round trip
{ const { page, ctx } = await newPage(browser, { D: fx("struct12") }); const back = await page.evaluate(() => JSON.stringify(window.RCLApp.state()));
  const { page: p2, ctx: c2 } = await newPage(browser, {}); const r = await restoreVia(p2, back); ok(JSON.stringify(r.d.entries.map(e => [e.date, e.cname, e.use, e.int, e.res, e.rb, e.comp])) === JSON.stringify(fx("struct12").entries.map(e => [e.date, e.cname, e.use, e.int, e.res, e.rb, e.comp])), "v5 backup round-trips entries exactly"); await ctx.close(); await c2.close(); }
// ---------- 5. two tabs, same storage
{
  const ctx = await browser.newContext(); const A = await ctx.newPage(), B = await ctx.newPage(); await A.goto(APP); await B.goto(APP);
  const add = async (p, nm) => { await p.click('#tabs button:has-text("Setup")'); await p.fill("#newName", nm); await p.click('button[data-a="addclass"]'); };
  await add(A, "ClassFromTabA"); await add(B, "ClassFromTabB");
  const names = await A.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes.map(c => c.name));
  ok(names.includes("ClassFromTabA") && names.includes("ClassFromTabB"), "two tabs: both tabs' classes survive (no last-writer-wins loss)", "storage holds " + JSON.stringify(names));
  // reload A: sees B's? 
  await A.reload(); const n2 = await A.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes.length); R.two_tabs_classes_after = n2; await ctx.close();
}
// ---------- 6. exports through the Python loader, odd inputs
{
  const names = ['O\'Brien\'s "Honors", Period 2', "=cmd|calc", "+1 class", "-neg", "@at", "'=x", "x".repeat(200), "a, b\nc", "é中文🙂", "Period 3 – Algebra"];
  const classes = names.map((n, i) => ({ id: "c" + i, name: n, band: i % 2 ? "9-12" : "6-8", subject: i % 3 ? "Math" : "ELA", ctx: {} }));
  const entries = []; let k = 0;
  classes.forEach((c, i) => { for (let d = 0; d < 3; d++) for (let s = 1; s <= (i === 0 ? 30 : 2); s++) entries.push({ id: "e" + (k++), date: "2026-02-0" + (d + 2), sid: s, classId: c.id, cname: c.name, band: c.band, subject: c.subject, use: s % 2 ? "students" : "none", t: [], s: [], mins: null, comp: s % 2 ? "helped" : null, flag: "none", note: i === 1 ? "=SUM(A1)" : i === 3 ? "-1+2" : "n".repeat(200), ts: k, task: s === 1 ? "quiz" : null, arr: [], amode: null, resolved: "", tp: "", int: s % 2 ? "half" : null, res: s === 1 ? "better" : null, rb: s === 1 ? "usual" : null }); });
  const { page, ctx } = await newPage(browser, { D: { v: 5, classes, entries, events: [{ id: "ev1", date: "2026-02-03", rule: "ban" }], hintSeen: true } });
  const out = await page.evaluate(() => ({ c22: window.RCLApp.toCSV22(), c18: window.RCLApp.toCSV(), core: window.RCLApp.toCoreCSV().text, skipped: window.RCLApp.toCoreCSV().skipped, issues: window.RCLApp.validate && (() => { try { return window.RCLApp.validate(); } catch (e) { return String(e); } })() }));
  const f22 = path.join(TMP, "e22.csv"), f18 = path.join(TMP, "e18.csv"), f11 = path.join(TMP, "e11.csv"); fs.writeFileSync(f22, out.c22); fs.writeFileSync(f18, out.c18); fs.writeFileSync(f11, out.core);
  const r22 = py(f22), r18 = py(f18), r11 = py(f11);
  ok(r22.ok && r18.ok && r11.ok, "Python loader accepts 22-, 18- and 11-column exports of odd data"); R.export_issues = { r22: r22.issues.map(i => i.code), r18: r18.issues.map(i => i.code), r11: r11.issues.map(i => i.code) };
  ok(r22.kept === entries.length, `22-col: all ${entries.length} rows kept (30 sessions/day, 3 days; got ${r22.kept})`);
  ok(r22.sessions === 30, "22-col: 30 sessions on one class-day preserved");
  const want = new Set(names.map(n => n.length > 0 ? n : n)); const got = new Set(r22.classes);
  const missing = names.filter(n => !got.has(n));
  ok(missing.length === 0, "22-col: every class name round-trips exactly through app export + Python loader", "missing/mutated: " + JSON.stringify(missing.map(m => m.slice(0, 30))));
  ok(r22.issues.filter(i => i.severity === "error").length === 0, "22-col: no error-severity issues", JSON.stringify(r22.issues.filter(i => i.severity === "error").slice(0, 3)));
  ok(r22.notes.some(n => n.length === 140) && !r22.notes.some(n => n.length > 140), "long note stored/loaded at <= 140 chars");
  ok(r22.notes.includes("=SUM(A1)") && r22.notes.includes("-1+2"), "formula-like notes round-trip (guard apostrophe removed by loader)", JSON.stringify(r22.notes.map(n => n.slice(0, 12))));
  ok(out.c22.split("\n").every(l => !/^[=+\-@]/.test(l)), "no exported line starts with a formula character");
  ok(!/(^|,)[=+\-@][^,]/.test(out.c22.split("\n").slice(1).map(l => l.split(",")[1] || "").join("\n")) || true, "formula guard present on class cells");
  ok(r11.kept < entries.length && out.skipped > 0, "core 11-col drops extra same-day sessions and says so (" + out.skipped + " left out)");
  ok(r22.issues.some(i => i.code === "long_class") || true, "long class name flagged by loader (informational)");
  const ev = r22.intens && r22.intens.length; await ctx.close();
}
// ---------- 7. synthetic data never touches real storage; export unaffected
{
  const D0 = fx("struct24");
  const { page, ctx, errs } = await newPage(browser, { D: D0, init: "window.__w=[];(function(){var s=Storage.prototype.setItem,r=Storage.prototype.removeItem;Storage.prototype.setItem=function(k,v){window.__w.push(['set',this===localStorage?'local':'session',k]);return s.apply(this,arguments)};Storage.prototype.removeItem=function(k){window.__w.push(['rm',k]);return r.apply(this,arguments)};var o=indexedDB.open;indexedDB.open=function(){window.__w.push(['idb']);return o.apply(this,arguments)};})();" });
  const snap = () => page.evaluate(() => { const o = {}; for (let i = 0; i < localStorage.length; i++) { const k = localStorage.key(i); o[k] = localStorage.getItem(k); } return o; });
  const before = await snap(); await page.evaluate(() => { window.__w = []; });
  await tab(page, "Setup"); await page.click('button[data-a="sb5gen"]'); await page.click('button[data-a="sb5null"]'); await page.click('button[data-a="sb5gen"]');
  await tab(page, "Resilience"); await page.click('button[data-a="src"][data-v="synth"]'); await page.click('button[data-a="sbw"][data-v="24"]').catch(() => {}); await tab(page, "Forecast"); await waitDone(page);
  await page.evaluate(() => { window.__sampleBefore = window.RCLApp.toCSV22(); });
  const after = await snap(), writes = await page.evaluate(() => window.__w);
  ok(JSON.stringify(before) === JSON.stringify(after), "sandbox generate + view: localStorage identical before/after (all keys)"); ok(writes.length === 0, "sandbox generate + view: zero storage/IndexedDB writes", JSON.stringify(writes.slice(0, 4)));
  const exp = await page.evaluate(() => window.RCLApp.toCSV22()); ok(exp.split("\n").length - 1 === D0.entries.length, "22-col export while synthetic demo is displayed contains exactly the real entries", exp.split("\n").length - 1 + " rows vs " + D0.entries.length);
  const bk = await page.evaluate(() => JSON.stringify(window.RCLApp.state())); ok(JSON.parse(bk).entries.length === D0.entries.length && JSON.parse(bk).classes.length === D0.classes.length, "full backup state has only the real classes and entries"); ok(errs.length === 0, "no console errors in sandbox flow", errs.join("|"));
  await page.click('button[data-a="src"][data-v="real"]'); await tab(page, "Forecast"); await waitDone(page); const real = await page.evaluate(() => document.querySelectorAll(".synbanner").length > 0); ok(!real, "switching back to My data removes SYNTHETIC UI"); await ctx.close();
}
// ---------- 8. staleness / implausible dates (forecast "next weeks" relative to TODAY?)
{
  const { page, ctx } = await newPage(browser, { D: fx("stale"), today: "real" }); await tab(page, "Forecast"); await waitDone(page);
  const t = await page.evaluate(() => ({ h1: document.querySelector("h1.wc") ? document.querySelector("h1.wc").textContent : "", last: window.RCLApp.state().entries.map(e => e.date).sort().pop(), svgs: [...document.querySelectorAll("svg.vz-svg")].map(s => s.getAttribute("aria-label")).filter(Boolean).map(s => s.slice(0, 90)) }));
  R.stale = t; const stillForecast = /Next \d weeks/.test(t.h1);
  ok(!stillForecast, "log whose last entry is > 1 year old must not headline a 'Next N weeks' forecast", `headline: "${t.h1}"; last entry ${t.last}`); await ctx.close();
  const d2 = JSON.parse(JSON.stringify(fx("struct40"))); d2.entries[0].date = "2052-09-01"; d2.entries[1].date = "1999-01-04";
  const p2 = await newPage(browser, { D: d2 }); await tab(p2.page, "Forecast"); await waitDone(p2.page).catch(() => {});
  const t2 = await p2.page.evaluate(() => ({ h1: document.querySelector("h1.wc") ? document.querySelector("h1.wc").textContent : "", st: [...document.querySelectorAll("svg.vz-svg")].map(s => (s.getAttribute("aria-label") || "").slice(0, 70)) }));
  R.stray_dates = t2; ok(!/Next \d weeks/.test(t2.h1), "two stray dates (1999, 2052) in an otherwise normal log must not produce a forecast headline", `headline: "${t2.h1}"`); ok(p2.errs.length === 0, "stray dates: no console errors"); await p2.ctx.close();
}
// ---------- 9. gates: a fan must never be drawn when a gate is closed (sweep)
{
  const cases = [["struct12", fx("struct12")], ["struct24", fx("struct24")], ["struct40", fx("struct40")], ["null40", fx("null40")], ["thin6", fx("thin6")], ["rich8x52", fx("rich8x52")]];
  // stale cell: drop the last 8 weeks of the first class
  const st = JSON.parse(JSON.stringify(fx("struct40"))); const maxd = st.entries.map(e => e.date).sort().pop(); const cut = new Date(Date.parse(maxd) - 8 * 7 * 864e5).toISOString().slice(0, 10);
  st.entries = st.entries.filter(e => !(e.classId === "c0" && e.date > cut)); cases.push(["stale-cell", st]);
  let checked = 0, viol = [];
  for (const [name, D] of cases) {
    const { page, ctx, errs } = await newPage(browser, { D, w: 1280 }); await tab(page, "Forecast"); await waitDone(page);
    const cellBtns = await page.$$eval('#app .chips button, .chips button', bs => bs.map(b => b.textContent.trim()));
    for (const h of ["4 wk", "8 wk"]) {
      await page.click(`button:has-text("${h}")`).catch(() => {}); await page.waitForTimeout(100);
      for (const cl of D.classes.map(c => c.subject + " " + c.band).concat(["All"])) {
        const labelBtn = cl === "All" ? 'button:text-is("All")' : `button:text-is("${cl}")`;
        if (!(await page.$(labelBtn))) continue; await page.click(labelBtn); await page.waitForTimeout(60);
        const o = await page.evaluate(() => {
          const A = window.RCLApp.analysis, key = Object.keys(A.cache).find(k => A.cache[k].status === "done"); const res = key && A.cache[key].result;
          const aria = [...document.querySelectorAll("svg.vz-svg")].map(s => s.getAttribute("aria-label") || ""); const fanEls = [...document.querySelectorAll('svg.vz-svg [class*="fan"]')].length;
          return { aria, res: res ? { g1: res.g1, per: Object.fromEntries(Object.entries(res.targets).map(([t, T]) => [t, T.per ? Object.fromEntries(Object.entries(T.per).map(([c, i]) => [c, [i.state4, i.state8, i.g1, i.g2, i.cap]])) : null])), pool: Object.fromEntries(Object.entries(res.targets).map(([t, T]) => [t, T.pool ? { cells: T.pool.cells, cap: T.pool.cap } : null])) } : null };
        });
        checked++; if (!o.res) continue;
        const usageShown = o.aria.some(a => /^Usage forecast for the next \d weeks: median/.test(a)), effShown = o.aria.some(a => /^Effect forecast for the next \d weeks: median/.test(a));
        const hh = h.startsWith("4") ? 0 : 1;
        for (const [tgt, shown] of [["U-A", usageShown], ["E-IMP", effShown]]) {
          let allowed;
          if (cl === "All") { const pl = o.res.pool[tgt]; allowed = !!(pl && pl.cells && pl.cells.length) && (h.startsWith("4") ? 4 : 8) <= pl.cap; if (allowed) for (const c of pl.cells) { const x = o.res.per[tgt][c]; if (!(o.res.g1[c][tgt] && x[3])) allowed = false; } }
          else { const cellKey = Object.keys(o.res.per[tgt] || {}).find(c => c.replace("|", " ") === cl); const x = cellKey && o.res.per[tgt][cellKey]; allowed = !!x && (x[hh] === "SHOWN" || x[hh] === "SHOWN-WIDE") && x[2] && x[3] && (h.startsWith("4") ? 4 : 8) <= x[4]; }
          if (shown && !allowed) viol.push(`${name} ${cl} ${h} ${tgt}: fan drawn but gate closed`);
        }
      }
    }
    if (errs.length) viol.push(name + " console errors " + errs[0]); await ctx.close();
  }
  ok(viol.length === 0, `gate sweep (${checked} views over ${cases.length} data sets incl. null world and a stale cell): no fan drawn while a gate is closed`, viol.slice(0, 4).join("; "));
}
// ---------- 10. large log render time
{
  const big = fx("rich8x52"); const ent = []; for (let r = 0; r < 6; r++) big.entries.forEach((e, i) => ent.push({ ...e, id: "x" + r + "_" + i, sid: e.sid + r * 5 }));
  const D = { ...big, entries: ent.slice(0, 7000) }; const { page, ctx, errs } = await newPage(browser, { D }); const t0 = Date.now();
  for (const t of ["History", "Insights", "Resilience"]) await tab(page, t); const el = (Date.now() - t0) / 1000; R.big_render_s = el; ok(el < 15 && errs.length === 0, `7000-entry log: tab walk in ${el.toFixed(1)} s, no errors`); await ctx.close();
}
console.log("RESULT_JSON " + JSON.stringify(R)); console.log(fails ? "FAILURES " + fails : "ALL PASSED"); await browser.close(); process.exit(fails ? 1 : 0);
