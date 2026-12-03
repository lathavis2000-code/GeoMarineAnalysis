// v7 smoke test (docs/31 section 5, condensed). Playwright + local chromium, headless, no network. Page: starter/ai_class_log_v8_proposed.html#rcltest
import { createRequire } from "module"; import path from "path"; import url from "url"; import fs from "fs";
const require = createRequire("/opt/node-tools/node_modules/");
const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v8_proposed.html") + "#rcltest";
const SHOTS = path.join(here, "shots_v8_v7smoke"); fs.mkdirSync(SHOTS, { recursive: true });
let fails = 0, passes = 0; const log = [];
function ok(c, m) { if (c) passes++; else { fails++; console.log("FAIL:", m); } }
const SKIP = 'nav.tabs, [aria-hidden="true"], .sr, title, desc, [hidden], .toast, #vzTip, #toastHost, script, style, option';
const WC = `(() => { const root = document.querySelector("[data-state]"); if (!root) return null; const SKIP = ${JSON.stringify(SKIP)}; const words = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) { const n = tw.currentNode, t = n.textContent.replace(/\\s+/g, " ").trim(); if (!t) continue; const el = n.parentElement; if (!el || el.closest(SKIP)) continue;
    if (el.closest(".ax") && /^Now$/.test(t)) continue; const det = el.closest("details"); if (det && !det.open && !el.closest("summary")) continue;
    const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue; t.split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); }
  root.querySelectorAll("select").forEach(s => { if (s.selectedOptions[0]) s.selectedOptions[0].textContent.trim().split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); });
  return words.length; })()`;
const b = await chromium.launch();
async function open(w, dark) {
  const ctx = await b.newContext({ viewport: { width: w, height: w < 700 ? 844 : 900 }, colorScheme: dark ? "dark" : "light" });
  const page = await ctx.newPage(); const errs = [], net = [];
  page.on("console", m => { if (m.type() === "error") errs.push(m.text()); }); page.on("pageerror", e => errs.push("PAGEERR " + e));
  page.on("request", r => { const u = r.url(); if (!/^(file|data|blob):/.test(u)) net.push(u); });
  await page.goto(APP); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  return { ctx, page, errs, net };
}
const idle = p => p.waitForFunction(() => !document.getElementById("app").hasAttribute("data-busy"), null, { timeout: 60000 });   // fix log 34: big demos are made in slices and the first big Forecast is drawn after a Working frame
const tab = async (p, t) => { await p.click(`[data-a=tab][data-v=${t}]`); await idle(p); await p.waitForTimeout(60); };
const attr = (p, sel, a) => p.evaluate(([s, a]) => { const e = document.querySelector(s); return e ? e.getAttribute(a) : null; }, [sel, a]);
const ver = p => p.evaluate(() => +document.getElementById("app").dataset.ver);
const store = p => p.evaluate(() => JSON.stringify(Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)])));
async function totals(p) {
  const o = {};
  await tab(p, "history"); o.hist = +await attr(p, "[data-total]", "data-total");
  await tab(p, "insights"); await p.click("[data-a=range][data-v=all]"); o.ins = +await attr(p, "[data-sessions]", "data-sessions");
  await tab(p, "resil"); o.res = +await attr(p, "[data-lessons-total]", "data-lessons-total");
  await tab(p, "fore"); o.fore = +await attr(p, "[data-lessons-total]", "data-lessons-total");
  return o;
}
async function setForm(p, f) {
  await tab(p, "setup");
  for (const k of ["classrooms", "weeks", "seed"]) if (f[k] != null) await p.fill(`#demoForm input[name=${k}]`, String(f[k]));
  if (f.world) await p.check(`#demoForm input[name=world][value=${f.world}]`);
}
async function gen(p, f) { await setForm(p, f); await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(80); }
const stats = p => p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { ...e.dataset } : null; });
async function fcNums(p) {            // registered and trend q50 of the 4- and 8-week blocks, plus logged change
  await tab(p, "fore");
  const g = async () => ({ f4: (await attr(p, "[data-fc4]", "data-fc4") || "").split(",").map(Number), f8: (await attr(p, "[data-fc8]", "data-fc8") || "").split(",").map(Number) });
  const avg = await g(); const hadT = await p.$("[data-a=trend]"); let tr = null;
  if (hadT) { await p.click("[data-a=trend]"); tr = await g(); await p.click("[data-a=trend]"); }
  const logged = await p.evaluate(() => { const rows = [...document.querySelectorAll("[data-chart=use] table tbody tr")].map(r => [r.children[0].textContent, r.children[1].textContent]).filter(r => r[1]).map(r => parseFloat(r[1]) / 100); const m = a => a.reduce((x, y) => x + y, 0) / a.length; return rows.length >= 8 ? m(rows.slice(-4)) - m(rows.slice(0, 4)) : null; });
  return { avg, tr, logged };
}

/* ---------- 1280 light: the main functional run ---------- */
{
  const { page: p, errs, net } = await open(1280, false);
  ok(await attr(p, "#app", "data-src") === "mine", "starts on mine");
  const s0 = await store(p);
  // G1 default demo
  await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
  ok(await attr(p, "#app", "data-src") === "demo", "demo on after generate");
  const st1 = await stats(p), t1 = await totals(p);
  ok(new Set(Object.values(t1)).size === 1 && t1.hist === +st1.sessions, `I1 totals agree ${JSON.stringify(t1)} vs ${st1.sessions}`);
  for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await tab(p, t); ok(!!(await p.$(".synbanner")), "ribbon on " + t); ok(await attr(p, "#app", "data-src") === "demo", "data-src on " + t); }
  await tab(p, "log"); ok(!(await p.$("[data-a=save]")) && !(await p.$("[data-a=use]")) && !!(await p.$("text=Demo data is on")), "log read-only in demo");
  const hash1 = st1.hash, n1 = await fcNums(p);
  ok((await store(p)) === s0, "I2 storage unchanged by demo");
  // G2 seed
  await gen(p, { seed: 7051 }); const st2 = await stats(p), n2 = await fcNums(p), t2 = await totals(p);
  ok(st2.hash !== hash1 && n2.avg.f4.join() !== n1.avg.f4.join(), "seed changes hash and forecast"); ok(t2.hist === +st2.sessions && t2.res === t2.hist, "G2 totals follow");
  // G3 size
  await gen(p, { seed: 7050, classrooms: 60 }); const st3 = await stats(p), t3 = await totals(p);
  ok(t3.hist / t1.hist > 7 && t3.hist / t1.hist < 13, `G3 ratio ${t3.hist / t1.hist}`); ok(t3.fore === t3.hist && t3.ins === t3.hist, "G3 tabs agree");
  await tab(p, "fore"); ok((await p.$$eval("#v6cls option", o => o.length)) < 25, "class menu grouped for 60 classes");
  // I9 prefix
  const h6 = await p.evaluate(() => RCLApp.demo.hash(RCLApp.demo.get().entries, 6)); await gen(p, { classrooms: 6 });
  ok(h6 === await p.evaluate(() => RCLApp.demo.hash(RCLApp.demo.get().entries, 6)), "I9 prefix stable"); ok((await stats(p)).hash === hash1, "I6 determinism (same params same hash)");
  // G5 weeks
  await gen(p, { weeks: 12 }); const t5 = await totals(p); ok(t5.hist < t1.hist / 2, "G5 weeks reduce sessions"); await gen(p, { weeks: 60 }); ok((await totals(p)).hist > t1.hist, "G6 more weeks more sessions");
  // G7/G8 worlds
  for (const w of ["rising", "flat", "falling"]) {
    await gen(p, { classrooms: 20, weeks: 40, seed: 3, world: w }); const n = await fcNums(p);
    ok(!!n.tr, "trend toggle present " + w); const d4 = n.tr.f4[1] - n.avg.f4[1], d8 = n.tr.f8[1] - n.avg.f8[1];
    log.push(`${w}: logged ${n.logged?.toFixed(3)} trend-avg h4 ${d4.toFixed(3)} h8 ${d8.toFixed(3)} width avg ${(n.avg.f4[2] - n.avg.f4[0]).toFixed(3)} trend ${(n.tr.f4[2] - n.tr.f4[0]).toFixed(3)}`);
    if (w === "rising") ok(n.logged >= 0.15 && d4 > 0.03 && d8 > 0.05, "rising slopes up " + [n.logged, d4, d8]);
    if (w === "falling") ok(n.logged <= -0.15 && d4 < -0.03 && d8 < -0.05, "falling slopes down " + [n.logged, d4, d8]);
    if (w === "flat") ok(Math.abs(n.logged) < 0.08 && Math.abs(d4) < 0.06, "flat is flat " + [n.logged, d4]);
    ok(n.tr.f4[2] - n.tr.f4[0] >= 0.9 * (n.avg.f4[2] - n.avg.f4[0]), "trend band not narrower");
  }
  // trend view content
  await tab(p, "fore"); await p.click("[data-a=trend]");
  const tv = await p.evaluate(() => ({ view: document.querySelector("[data-view]").dataset.view, legend: [...document.querySelectorAll("[data-chart=use] [data-legend]")].map(e => e.dataset.legend).join(), tag: [...document.querySelectorAll(".tag")].map(e => e.textContent).join("|"), tips: [...document.querySelectorAll("[data-chart=use] .vz-hit")].map(e => e.dataset.tip).join(" "), eff: document.querySelector("[data-chart=seem]").dataset.trendEffect, head: document.querySelector("h1").textContent }));
  ok(tv.view === "trend" && tv.legend === "logged,trend,range,now" && /Not tested/.test(tv.tag) && /A trend often does not continue/.test(tv.tips) && tv.eff === "none" && tv.head === "AI use if the trend continues" || tv.head === "If the trend continues", "trend view content " + JSON.stringify(tv));
  ok(!/\b(rise|rising|fall|falling|increase|decrease|predicts)\b/i.test(tv.tips), "no direction words in trend text");
  // N=1 W=12 gate
  await gen(p, { classrooms: 1, weeks: 12, seed: 1 }); await tab(p, "fore"); const small = await p.evaluate(() => document.querySelector("[data-state]").dataset.state); ok(/F-MIN|F-PARTIAL|F-DEMO/.test(small), "small demo state " + small);
  await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
  // validation
  for (const bad of [{ classrooms: 0 }, { classrooms: 401 }, { classrooms: "x" }, { weeks: 11 }, { weeks: 61 }, { seed: "abc" }, { seed: "-1" }, { seed: "1.5" }]) {
    const hb = (await stats(p)).hash; await setForm(p, { classrooms: 6, weeks: 40, seed: 7050 }); await setForm(p, bad); await p.click("[data-a=demogen]"); ok((await stats(p)).hash === hb && !(await p.$eval("#demoErr", e => e.hidden)), "rejected " + JSON.stringify(bad));
  }
  await gen(p, { classrooms: 6, weeks: 40, seed: 0 }); ok((await stats(p)).seed === "0", "seed 0 ok"); await gen(p, { seed: "" }); ok((await stats(p)).seed === "7050", "empty seed = default");
  await gen(p, { classrooms: 400, weeks: 60, seed: 400 }); const big = await stats(p); log.push("400x60 sessions " + big.sessions);
  const tb = Date.now(); await tab(p, "fore"); log.push("forecast render 400x60 ms " + (Date.now() - tb)); await gen(p, { classrooms: 6, weeks: 40, seed: 7050 });
  // C1/C2 clear demo + undo
  const hb4 = (await stats(p)).hash, v0 = await ver(p); await tab(p, "setup"); await p.click("[data-a=democlear]");
  ok(await attr(p, "#app", "data-src") === "mine" && (await ver(p)) > v0 && !(await p.$(".synbanner")) && !(await p.$("#demoStats")), "C1 clear demo");
  await tab(p, "log"); ok(!!(await p.$("text=Add your classes first")), "log back to mine");
  await p.click("[data-a=undodemo]"); ok((await attr(p, "#app", "data-src")) === "demo", "C2 undo restores");
  await tab(p, "setup"); ok((await stats(p)).hash === hb4, "C2 same hash");
  ok((await store(p)) === s0, "I2 storage still unchanged");
  // real data: A1 add, A3 delete, C5 clear all
  await p.waitForTimeout(750);          // round 2 (D2): a Clear demo tap within 700 ms of an Undo is the second tap of a double tap and is ignored
  await p.click("[data-a=democlear]");
  await p.evaluate(() => { RCLApp.loadMine("rich"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); });
  const rt0 = await totals(p); ok(rt0.hist > 500 && new Set(Object.values(rt0)).size === 1, "real totals agree " + JSON.stringify(rt0));
  await tab(p, "fore"); const rs = await p.evaluate(() => document.querySelector("[data-state]").dataset); ok(rs.state === "F-RICH" && rs.fc8 === undefined && rs.src === "mine", "real forecast h4 only " + rs.state);
  if ((await attr(p, "[data-view]", "data-view")) === "trend") await p.click("[data-a=trend]"); await p.click("[data-a=trend]"); ok((await attr(p, "[data-view]", "data-view")) === "trend" && (await attr(p, "[data-fc8]", "data-fc8")) === null, "T5 real trend h4 only"); await p.click("[data-a=trend]");
  await tab(p, "log"); const v1 = await ver(p); await p.click("[data-a=class]"); await p.click("[data-a=use][data-v=none]"); await p.waitForTimeout(100);
  const rt1 = await totals(p); ok(rt1.hist === rt0.hist + 1 && new Set(Object.values(rt1)).size === 1 && (await ver(p)) > v1, "A1 add reflected everywhere " + JSON.stringify(rt1));
  await tab(p, "history"); await p.click("[data-a=del]"); await p.waitForTimeout(500); await p.click("[data-a=del]"); await p.waitForTimeout(80);
  const rt2 = await totals(p); ok(rt2.hist === rt1.hist - 1 && new Set(Object.values(rt2)).size === 1, "A3 delete reflected " + JSON.stringify(rt2));
  await gen(p, {}); await tab(p, "setup");
  const vv = await ver(p); await p.click("[data-a=confirm][data-v=wipe]"); ok((await ver(p)) === vv && /Tap again/.test(await p.textContent("[data-v=wipe]")) && /removes/.test(await p.textContent("#wipeLine")), "C3 arm only");
  await p.click("[data-a=tab][data-v=log]"); await tab(p, "setup"); ok(/Clear all data/.test(await p.textContent("[data-v=wipe]")), "tab switch disarms");
  await p.click("[data-a=confirm][data-v=wipe]"); await p.waitForTimeout(500); await p.click("[data-a=confirm][data-v=wipe]");
  ok(await attr(p, "#app", "data-src") === "mine" && !(await p.$("#demoStats")), "C5 demo cleared by clear all");
  const doc = await p.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v8proposed"))); ok(doc.entries.length === 0 && doc.classes.length === 0, "I3 empty doc");
  const tz = await totals(p); ok(tz.hist === 0 && tz.res === 0 && tz.fore === 0 && tz.ins === 0, "C5 all tabs empty " + JSON.stringify(tz));
  // S4: write hooks do nothing in demo
  await gen(p, {}); const sb = await store(p); await p.evaluate(() => { RCLApp.saveEntry(); RCLApp.allNone(); RCLApp.undoLast(); }); ok((await store(p)) === sb, "S4 write hooks inert in demo");
  // static check I8
  const src = fs.readFileSync(path.resolve(here, "../starter/ai_class_log_v8_proposed.html"), "utf8");
  for (const fn of ["viewLog", "viewHistory", "viewInsights", "viewNow", "viewForecast", "viewSetup"]) { const i = src.indexOf("  function " + fn + "() {"), j = src.indexOf("\n  function ", i + 10), body = src.slice(i, j); ok(!/\bD\.(entries|classes|events)\b|V6\.demo|\bSB\b/.test(body), "I8 " + fn + " reads no store directly"); }
  ok(!/\beval\(|new Function\(/.test(src), "no eval");
  ok(errs.length === 0, "no console errors " + errs.join("|")); ok(net.length === 0, "no network " + net.join("|"));
  await p.context().close();
}
/* ---------- word counts + screenshots, 2 widths x 2 themes ---------- */
const counts = {};
for (const [w, dark] of [[390, false], [390, true], [1280, false], [1280, true]]) {
  const { page: p, errs, net } = await open(w, dark), tag = `${w}${dark ? "d" : "l"}`;
  const states = async (name) => { counts[name + "@" + w] = await p.evaluate(WC); };
  await tab(p, "resil"); await states("R-EMPTY");
  await p.evaluate(() => { RCLApp.loadMine("rich"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); });
  await tab(p, "resil"); await states("R-RICH"); await tab(p, "fore"); await states("F-RICH"); await p.click("[data-a=trend]"); await states("F-RICH-trend");
  await p.screenshot({ path: path.join(SHOTS, `fore_trend_real_${tag}.png`), fullPage: true }); await p.click("[data-a=trend]");
  await p.evaluate(() => { RCLApp.useFixture("partial"); }); await tab(p, "fore"); await states("F-PARTIAL");
  await p.evaluate(() => { RCLApp.useFixture("min"); }); await tab(p, "fore"); await states("F-MIN");
  await p.evaluate(() => { RCLApp.useFixture(null); RCLApp.demo.generate({ classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); });
  await tab(p, "resil"); await states("R-DEMO"); await tab(p, "fore"); await states("F-DEMO"); await p.click("[data-a=trend]"); await states("F-DEMO-trend");
  for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await tab(p, t); const sw = await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1); ok(sw, `no horizontal scroll ${t} ${tag}`); await p.screenshot({ path: path.join(SHOTS, `${t}_demo_${tag}.png`), fullPage: true }); }
  await p.evaluate(() => RCLApp.demo.generate({ classrooms: 1, weeks: 12, seed: 1, world: "rising" })); await tab(p, "resil"); await states("R-EMPTY-demo"); await tab(p, "fore"); await states("F-MIN-demo");
  const sizes = await p.$$eval("[data-a=src], [data-a=trend]", els => els.map(e => e.getBoundingClientRect().height)); ok(sizes.every(h => h >= 44), "tap targets >= 44 " + sizes);
  ok(errs.length === 0, "no console errors " + tag + errs.join("|")); ok(net.length === 0, "no network " + tag);
  await p.context().close();
}
console.log("WORD COUNTS", JSON.stringify(counts)); console.log(log.join("\n"));
await b.close(); console.log(`v7 smoke: ${passes} passed, ${fails} failed`); process.exit(fails ? 1 : 0);
