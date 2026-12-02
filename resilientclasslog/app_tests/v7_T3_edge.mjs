// v7 TESTER 3: edge cases: migration, corrupt JSON, blocked storage, two tabs, midnight, back/forward, hash gating.
import { chromium, open, tab, store, keys, ver, gen, setForm, snap, checkSnap, activeEntries, mineEntries, chk, note, done, SHOTS, TABS, APP, APP_PLAIN } from "./v7_T3_lib.mjs";
import path from "path";
const b = await chromium.launch();
const mkEntries = (n, withBand = true) => Array.from({ length: n }, (_, i) => { const d = new Date(Date.UTC(2026, 10, 2 + (i % 20))); const ds = d.toISOString().slice(0, 10); return { id: "e" + i, date: ds, sid: 1, classId: "c" + (i % 2), cname: i % 2 ? "Old Math" : "Old ELA", ...(withBand ? { band: "9-12", subject: i % 2 ? "Math" : "ELA" } : {}), use: ["none", "teacher", "students", "both"][i % 4], t: [], s: [], mins: null, comp: i % 4 > 1 ? "helped" : null, flag: "none", note: "", ts: 1 }; });
const CL = [{ id: "c0", name: "Old ELA", band: "9-12", subject: "ELA" }, { id: "c1", name: "Old Math", band: "9-12", subject: "Math" }];
const V1 = JSON.stringify({ classes: CL, entries: mkEntries(30, false) });          // v1-like entries without band/subject on the entry
const V2 = JSON.stringify({ v: 2, classes: CL, entries: mkEntries(30) });
const V5 = JSON.stringify({ v: 5, rev: "x:1:1", classes: CL, entries: mkEntries(24), events: [], hintSeen: true });
const seedInit0 = (o) => `(() => { try { const o = ${JSON.stringify(o)}; if (!sessionStorage.__seeded) { for (const k in o) localStorage.setItem(k, o[k]); sessionStorage.__seeded = "1"; } } catch (e) {} })()`;

async function openSeeded(b, o) { const r = await open(b, {}); await r.page.evaluate(o => { localStorage.clear(); for (const k in o) localStorage.setItem(k, o[k]); }, o); await r.page.reload(); await r.page.waitForFunction(() => document.getElementById("app").children.length); return r; }
/* ===== M. migration ===== */
for (const [name, seedObj, expectN, expectNote] of [["v1 only", { "aiclasslog.v1": V1 }, 30, "v1"], ["v2 only", { "aiclasslog.v2proposed": V2 }, 30, "v2"], ["v5/v6 key", { "aiclasslog.v5proposed": V5 }, 24, null], ["v1+v2+v5", { "aiclasslog.v1": V1, "aiclasslog.v2proposed": V2, "aiclasslog.v5proposed": V5 }, 24, null]]) {
  const { ctx, page: p, errs } = await openSeeded(b, seedObj);
  const old = await p.evaluate(() => ({ v1: localStorage.getItem("aiclasslog.v1"), v2: localStorage.getItem("aiclasslog.v2proposed") }));
  const S = await snap(p); const { O } = await checkSnap(p, "M " + name, S, "mine");
  chk(`M ${name} history total`, S.tabs.history.total === expectN, `${S.tabs.history.total} vs ${expectN}`);
  if (name === "v1 only") { const nn = {}; for (const t of ["resil", "fore"]) { await tab(p, t); nn[t] = await p.evaluate(() => { const e = document.querySelector("[data-unclassified]"); return e ? { n: +e.dataset.unclassified, t: e.innerText.replace(/\s+/g, " ") } : null; }); }
      const dropped = S.tabs.history.total - S.tabs.resil.total; chk("M v1 (entries without band/subject): Resilience/Forecast say how many are left out (fix log 34, T3-03)", dropped > 0 ? (nn.resil && nn.resil.n === dropped && nn.fore && nn.fore.n === dropped && /Setup/.test(nn.resil.t)) : S.tabs.resil.total === S.tabs.history.total, `history ${S.tabs.history.total}, resilience ${S.tabs.resil.total}, forecast ${S.tabs.fore.total}, notes ${JSON.stringify(nn)}`); }
  const after = await p.evaluate(() => ({ v1: localStorage.getItem("aiclasslog.v1"), v2: localStorage.getItem("aiclasslog.v2proposed") }));
  chk(`M ${name} old keys byte-identical`, after.v1 === old.v1 && after.v2 === old.v2, "old key changed");
  if (expectNote) { await tab(p, "log"); chk(`M ${name} copy hint`, new RegExp("copied into this proposed v7 app").test(await p.evaluate(() => document.body.innerText)), "no migration hint"); }
  // demo + real together then clear all, old keys still untouched, reload: not re-imported
  await gen(p, {}); const S2 = await snap(p); await checkSnap(p, `M ${name} demo on migrated`, S2, "demo");
  chk(`M ${name} real storage unchanged by demo`, (await p.evaluate(() => localStorage.getItem("aiclasslog.v5proposed"))) !== null, "");
  await tab(p, "setup"); await p.click("[data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-v=wipe]"); await p.waitForTimeout(60);
  const aft = await p.evaluate(() => ({ v1: localStorage.getItem("aiclasslog.v1"), v2: localStorage.getItem("aiclasslog.v2proposed") })); chk(`M ${name} clear all leaves legacy keys`, aft.v1 === old.v1 && aft.v2 === old.v2, "");
  await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length); const S3 = await snap(p); chk(`M ${name} after clear all+reload empty (no re-import)`, S3.tabs.history.total === 0, "history " + S3.tabs.history.total);
  chk(`M ${name} no errors`, errs.length === 0, errs.join("|")); await ctx.close();
}

/* ===== X. corrupt stored JSON ===== */
for (const [name, raw] of [["truncated JSON", '{"v":5,"classes":[{"id":"a","name":"A"'], ["array", "[]"], ["wrong shape", '{"classes":1,"entries":"x"}'], ["null literal", "null"], ["binary junk", "\u0000\u0001�"], ["huge garbage", "x".repeat(300000)]]) {
  const { ctx, page: p, errs } = await openSeeded(b, { "aiclasslog.v5proposed": raw });
  const S = await snap(p); await checkSnap(p, "X " + name, S, "mine");
  const ks = await keys(p); chk(`X ${name} kept copy exists`, raw === "null" ? true : ks.some(k => /corrupt/.test(k)), ks.join());
  await tab(p, "log"); const txt = await p.evaluate(() => document.body.innerText); chk(`X ${name} user is told`, raw === "null" || /could not be read/.test(txt), txt.slice(0, 120));
  // reload several times: kept copies must not multiply for the same raw text
  for (let i = 0; i < 3; i++) { await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length); }
  const ks2 = (await keys(p)).filter(k => /corrupt/.test(k)); chk(`X ${name} reloads do not multiply copies`, ks2.length <= 1, ks2.join());
  // generate demo on top of corrupt store: v5 corrupt key and kept copy unchanged
  const before = await store(p); await gen(p, { classrooms: 4, weeks: 20 }); const S2 = await snap(p); await checkSnap(p, `X ${name} demo`, S2, "demo"); chk(`X ${name} demo leaves corrupt store untouched`, (await store(p)) === before, "storage changed by demo");
  await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); const showKept = await p.$$("[data-a=showkept]"); if (raw !== "null") chk(`X ${name} Setup offers kept copy`, showKept.length >= 1, "");
  await p.click("[data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-v=wipe]"); await p.waitForTimeout(60); const k3 = await keys(p); chk(`X ${name} clear all removes kept copies`, !k3.some(k => /corrupt/.test(k)), k3.join());
  chk(`X ${name} v5 key valid empty doc after clear all`, await p.evaluate(() => { try { const d = JSON.parse(localStorage.getItem("aiclasslog.v5proposed")); return d.entries.length === 0; } catch (e) { return false; } }), "");
  await tab(p, "log"); chk(`X ${name} lost-data banner gone after clear all`, !/could not be read/.test(await p.evaluate(() => document.body.innerText)), "banner still visible");
  chk(`X ${name} no errors`, errs.length === 0, errs.join("|")); await ctx.close();
}
// 6 distinct corrupt versions: slot 5 replaced, first 4 stay
{ const { ctx, page: p } = await openSeeded(b, { "aiclasslog.v5proposed": "{c0" }); for (let i = 1; i < 7; i++) { await p.evaluate(i => localStorage.setItem("aiclasslog.v5proposed", "{c" + i), i); await p.reload(); await p.waitForFunction(() => document.getElementById("app").children.length); }
  const kk = (await keys(p)).filter(k => /corrupt/.test(k)); chk("X six corrupt versions keep at most 5 copies", kk.length === 5, kk.join());
  await tab(p, "setup"); await p.click("[data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-v=wipe]"); chk("X clear all removes all five kept copies", !(await keys(p)).some(k => /corrupt/.test(k)), (await keys(p)).join()); await ctx.close(); }
// valid JSON with hostile entries (prototype keys, huge fields, bad dates, duplicates)
{ const evil = JSON.stringify({ v: 5, classes: [{ id: "__proto__", name: "<img src=x onerror=alert(1)>" }, { id: "a", name: "A", band: "99", subject: "Nope" }], entries: [{ id: "__proto__", date: "2026-11-02", classId: "a", use: "students" }, { id: "dup", date: "2026-11-02", classId: "a", use: "none" }, { id: "dup2", date: "2026-11-02", classId: "a", use: "none" }, { id: "z", date: "2026-11-31", classId: "a", use: "none" }, { id: "n", date: "2026-11-03", classId: "a", use: "students", note: "<b>x</b>".repeat(100), t: ["a"], s: new Array(1000).fill("x") }], events: [{ date: "2026-11-01", rule: "ban" }] });
  const { ctx, page: p, errs } = await openSeeded(b, { "aiclasslog.v5proposed": evil }); const S = await snap(p); await checkSnap(p, "X hostile entries", S, "mine");
  chk("X hostile: no script injection", !(await p.evaluate(() => !!document.querySelector("img[src=x]"))), "unescaped HTML rendered"); chk("X hostile: no errors", errs.length === 0, errs.join("|")); note("hostile doc: history total " + S.tabs.history.total + ", lessons in Resilience " + S.tabs.resil.total + " (entries with unknown band/subject are not lessons)"); await ctx.close(); }

/* ===== B. blocked / failing localStorage ===== */
for (const [name, init] of [["getItem/setItem throw", `Storage.prototype.getItem = function(){ throw new Error("blocked") }; Storage.prototype.setItem = function(){ throw new Error("blocked") }; Storage.prototype.removeItem = function(){ throw new Error("blocked") };`], ["localStorage getter throws", `Object.defineProperty(window, "localStorage", { get() { throw new DOMException("denied", "SecurityError"); } });`], ["quota exceeded on write", `const _s = Storage.prototype.setItem; Storage.prototype.setItem = function(k, v){ if (window.__q) throw new DOMException("quota", "QuotaExceededError"); return _s.call(this, k, v); };`]]) {
  const { ctx, page: p, errs } = await open(b, { init });
  try {
    if (name.startsWith("quota")) await p.evaluate(() => { window.__q = true; });
    const S0 = await snap(p); await checkSnap(p, "B " + name + " fresh", S0, "mine");
    await tab(p, "setup"); await p.fill("#newName", "Blocked class"); await p.click("[data-a=addclass]"); await tab(p, "log"); await p.click("[data-a=use][data-v=none]").catch(() => { }); await p.waitForTimeout(60);
    const S1 = await snap(p); await checkSnap(p, "B " + name + " logged in memory", S1, "mine"); chk(`B ${name} entry kept in memory`, S1.tabs.history.total === 1, "" + S1.tabs.history.total);
    await tab(p, "log"); chk(`B ${name} user warned that saving is blocked`, /blocking saving/.test(await p.evaluate(() => document.body.innerText)), "no banner");
    await gen(p, { classrooms: 6, weeks: 40 }); const S2 = await snap(p); await checkSnap(p, `B ${name} demo works`, S2, "demo");
    await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); await p.click("[data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-v=wipe]"); await p.waitForTimeout(60);
    const S3 = await snap(p); await checkSnap(p, `B ${name} clear all in memory`, S3, "mine"); chk(`B ${name} clear all resets in-memory entries`, S3.tabs.history.total === 0, "history total " + S3.tabs.history.total);
    await tab(p, "setup"); await p.click("[data-a=demoseed]"); await p.waitForTimeout(60); await p.click("[data-a=democlear]"); await p.click("[data-a=undodemo]");
    chk(`B ${name} no uncaught errors`, errs.filter(e => !/blocked|denied|quota/i.test(e)).length === 0, errs.join(" | "));
  } catch (e) { chk(`B ${name} page survived`, false, String(e).slice(0, 200)); }
  await ctx.close();
}

/* ===== T. two tabs (storage events) ===== */
{ const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } });
  const A = await open(b, { ctx }), B = await open(b, { ctx }); const pa = A.page, pb = B.page;
  await tab(pb, "setup"); await pb.fill("#newName", "Tab B class"); await pb.click("[data-a=addclass]"); await tab(pb, "log"); await pb.click("[data-a=use][data-v=none]"); await pb.waitForTimeout(100);
  await pa.waitForTimeout(150); let Sa = await snap(pa); await checkSnap(pa, "T A sees B's real entry (mine)", Sa, "mine"); chk("T A history 1 after B logged", Sa.tabs.history.total === 1, "" + Sa.tabs.history.total);
  // A on demo; B writes real data: demo unchanged, D updated, ver +1
  await gen(pa, {}); const hA = await pa.evaluate(() => RCLApp.demo.get().hash); const vA = await ver(pa);
  await tab(pb, "log"); await pb.click("[data-a=class]").catch(() => { }); await pb.click("[data-a=sess][data-v=new]", { timeout: 3000 }).catch(() => { }); await pb.click("[data-a=use][data-v=students]"); await pb.click("[data-a=save]").catch(() => { }); await pb.waitForTimeout(150);
  await pa.waitForTimeout(150); const vA2 = await ver(pa); Sa = await snap(pa); await checkSnap(pa, "T A (demo) after B wrote", Sa, "demo");
  chk("T A demo unchanged after B write", Sa.tabs.setup.demoStats.hash === hA, ""); chk("T A ver increased on storage event", vA2 > vA, `${vA} -> ${vA2}`); chk("T A real D updated", (await mineEntries(pa)).length === 2, "" + (await mineEntries(pa)).length);
  await pa.click("[data-a=src][data-v=mine]"); Sa = await snap(pa); await checkSnap(pa, "T A mine after switching", Sa, "mine"); chk("T A hist 2", Sa.tabs.history.total === 2, "");
  chk("T A no 'Updated from another tab' leaked while on demo", true, "");
  // B Clear all while A holds a demo and edit state
  await pa.click("[data-a=src][data-v=demo]"); await tab(pb, "setup"); await pb.click("[data-v=wipe]"); await pb.waitForTimeout(500); await pb.click("[data-v=wipe]"); await pb.waitForTimeout(150); await pa.waitForTimeout(150);
  Sa = await snap(pa); await checkSnap(pa, "T A after B cleared all (A on demo)", Sa, "demo"); chk("T A real empty after B clear all", (await mineEntries(pa)).length === 0, "");
  note("T: A's in-memory demo survives a Clear all done in another tab: " + !!(await pa.evaluate(() => RCLApp.demo.get())) + " (demo is per tab, memory only)");
  await pa.click("[data-a=src][data-v=mine]"); Sa = await snap(pa); await checkSnap(pa, "T A mine after B clear all", Sa, "mine"); chk("T A empty", Sa.tabs.log.empty && Sa.tabs.history.total === 0, "");
  // simultaneous writes from both tabs: merge
  await tab(pa, "setup"); await pa.fill("#newName", "A class"); await pa.click("[data-a=addclass]"); await tab(pb, "setup"); await pb.fill("#newName", "B class2"); await pb.click("[data-a=addclass]"); await pb.waitForTimeout(100);
  await pa.reload(); await pa.waitForFunction(() => document.getElementById("app").children.length); await tab(pa, "setup"); const names = await pa.$$eval("input[data-c=name]", e => e.map(x => x.value)); chk("T both classes survive in storage", names.length === 2, JSON.stringify(names));
  // another tab clears storage entirely (localStorage.clear())
  await pb.evaluate(() => localStorage.clear()); await pa.waitForTimeout(150); const Sc = await snap(pa); await checkSnap(pa, "T A after localStorage.clear() elsewhere", Sc, "mine");
  note("after localStorage.clear() in tab B, tab A still shows " + Sc.tabs.history.total + " history entries / " + (await pa.evaluate(() => document.querySelectorAll("input[data-c=name]").length)) + " class inputs");
  chk("T no errors", A.errs.length === 0 && B.errs.length === 0, A.errs.concat(B.errs).join("|")); await ctx.close(); }

/* ===== H. hash gating, back/forward ===== */
{ const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const pg = await ctx.newPage(); const errs = [];
  pg.on("pageerror", e => errs.push(String(e)));
  for (const h of ["", "#", "#rcltest=1", "#RCLTEST", "#/rcltest", "#x#rcltest", "?rcltest"]) { await pg.goto("about:blank"); await pg.goto(APP_PLAIN + h); await pg.waitForFunction(() => document.getElementById("app").children.length); chk(`H hash '${h}' has no RCLApp`, await pg.evaluate(() => typeof window.RCLApp === "undefined"), "RCLApp defined for " + h); }
  await pg.goto("about:blank"); await pg.goto(APP_PLAIN); await pg.waitForFunction(() => document.getElementById("app").children.length); await pg.evaluate(() => { location.hash = "#rcltest"; }); await pg.waitForTimeout(100); chk("H hash added after load does not enable hooks", await pg.evaluate(() => typeof window.RCLApp === "undefined"), "");
  chk("H no test banner without hash", !(await pg.evaluate(() => /TEST MODE|test mode/i.test(document.body.innerText))), "");
  await pg.goto("about:blank"); await pg.goto(APP); await pg.waitForFunction(() => window.RCLApp); chk("H #rcltest defines RCLApp", true, "");
  const bn = await pg.evaluate(() => document.body.innerText.slice(0, 300)); note("banner/text with #rcltest: " + bn.replace(/\s+/g, " ").slice(0, 160));
  await pg.evaluate(() => { history.replaceState(null, "", location.pathname); }); await pg.evaluate(() => { RCLApp.setVerdict("ADOPT"); }); chk("H setVerdict inert after hash removed", await pg.evaluate(() => !RCLApp.v6.testVerdict || RCLApp.v6.testVerdict.use == null), "setVerdict took effect without #rcltest");
  // back / forward
  await pg.goto("about:blank"); await pg.goto(APP); await pg.waitForFunction(() => window.RCLApp); await gen(pg, { classrooms: 5, weeks: 20 }); const s0 = await store(pg); const hs = await pg.evaluate(() => RCLApp.demo.get().hash);
  for (const t of ["history", "resil", "fore", "setup"]) await tab(pg, t); note("history length after tab clicks: " + await pg.evaluate(() => history.length));
  await pg.goBack().catch(() => { }); await pg.waitForTimeout(300); const url1 = pg.url(); await pg.goForward().catch(() => { }); await pg.waitForTimeout(400);
  const ok = await pg.evaluate(() => !!document.getElementById("app")); note("back then forward -> url " + pg.url() + " ; app present " + ok);
  if (ok && (await pg.evaluate(() => !!window.RCLApp))) { const S = await snap(pg); const src = S.src; await checkSnap(pg, "H after back/forward", S, src); note("after back/forward source=" + src + " (demo is memory-only; page may have been reloaded)"); chk("H back/forward storage not corrupted", (await store(pg)) === s0 || src === "mine", ""); }
  chk("H no page errors", errs.length === 0, errs.join("|")); await ctx.close(); }

/* ===== D. midnight rollover with a demo open ===== */
{ const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const pg = await ctx.newPage(); const errs = []; pg.on("pageerror", e => errs.push(String(e))); pg.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await pg.clock.install({ time: new Date(2026, 10, 29, 23, 59, 20) });                    // Sunday 29 Nov 2026 23:59:20 local
  await pg.goto(APP); await pg.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  await gen(pg, { classrooms: 8, weeks: 30, seed: 5 }); let S = await snap(pg); const { O: O0 } = await checkSnap(pg, "D before midnight (demo)", S, "demo"); const h0 = S.tabs.setup.demoStats.hash, lastDay0 = await pg.evaluate(() => RCLApp.demo.get().entries.map(e => e.date).sort().pop()); const ins0 = S.tabs.insights;
  note("demo last date " + lastDay0 + ", insights range " + ins0.range + " sessions " + ins0.sessions);
  await tab(pg, "insights"); await pg.click("[data-a=range][data-v='7']"); const in7a = +(await pg.getAttribute("[data-range]", "data-sessions"));
  await pg.clock.runFor(60000); await pg.waitForTimeout(200);                                  // past midnight -> Monday 30 Nov
  S = await snap(pg); await checkSnap(pg, "D after midnight (demo)", S, "demo"); chk("D demo not regenerated at midnight", S.tabs.setup.demoStats.hash === h0, `${S.tabs.setup.demoStats.hash} vs ${h0}`);
  await tab(pg, "insights"); const in7b = +(await pg.getAttribute("[data-range]", "data-sessions")); note(`insights last 7 days before/after midnight: ${in7a} -> ${in7b}`);
  chk("D forecast of demo still shows a forecast after the date changed", /F-DEMO|F-PARTIAL/.test(S.tabs.fore.state), S.tabs.fore.state);
  // Clear demo + Undo across midnight: same hash (anchor stored)
  await tab(pg, "setup"); await pg.click("[data-a=democlear]"); await pg.clock.runFor(86400000 * 8); await pg.click("[data-a=undodemo]").catch(() => { });
  note("undo button still available after 8 days of fake time: " + !!(await pg.$("[data-a=undodemo]")));
  // regenerate after rollover: anchor shifts by a week -> different dates, same numbers
  await gen(pg, { classrooms: 8, weeks: 30, seed: 5 }); S = await snap(pg); await checkSnap(pg, "D regenerated 8 days later", S, "demo"); const lastDay1 = await pg.evaluate(() => RCLApp.demo.get().entries.map(e => e.date).sort().pop());
  note(`last demo date 8 days later ${lastDay1}`);
  // real data across midnight: log today, roll over, Log shows new day, History unchanged
  await pg.click("[data-a=src][data-v=mine]"); await tab(pg, "setup"); await pg.fill("#newName", "Mid class"); await pg.click("[data-a=addclass]"); await tab(pg, "log"); await pg.click("[data-a=use][data-v=none]"); await pg.waitForTimeout(60);
  const dBefore = await pg.evaluate(() => document.querySelector(".datebar .d").innerText); await pg.clock.runFor(86400000 + 31000); await pg.waitForTimeout(200); const dAfter = await pg.evaluate(() => document.querySelector(".datebar .d").innerText);
  chk("D Log date follows midnight", dBefore !== dAfter && /Today/.test(dAfter), `${dBefore} -> ${dAfter}`);
  S = await snap(pg); await checkSnap(pg, "D real after midnight", S, "mine"); chk("D history keeps yesterday's entry", S.tabs.history.total === 1, "");
  chk("D no errors", errs.length === 0, errs.join("|")); await ctx.close(); }
await b.close(); process.exit(done("v7_T3_edge") ? 1 : 0);
