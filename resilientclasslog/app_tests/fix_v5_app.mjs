// Fix-round checks for the v5 app (docs/15d): D3 progressive states, D4 stale log, D5/D6 storage, D7 validator window, D8 error state, D9 dropped card,
// D10 no ghost curves, D12 strip position, D13 outline, D14 apostrophe. SYNTHETIC fixtures only. Run: node app_tests/fix_v5_app.mjs
import { chromium, newPage, tab, waitDone, fx, APP, KEY } from "./adv_v5_lib.mjs";
const browser = await chromium.launch(); let fails = 0;
const ok = (c, m, extra) => { console.log((c ? "PASS " : "FAIL ") + m + (!c && extra ? "  [" + extra + "]" : "")); if (!c) fails++; };
// TEST-ONLY hook (docs/15e): the shipped build has all four verdicts DROP-FORECAST. Tests of forecast machinery open them with RCLApp.setVerdict,
// a window global with no UI, URL or storage path (proved in e2e_v5 section 7). These checks verify the MACHINERY in a test-opened build, not shipped behaviour.
const openAll = (page) => page.evaluate(() => ["U-A", "U-B", "E-IMP", "E-RES"].forEach(t => window.RCLApp.setVerdict(t, null)));
const h1 = (page) => page.evaluate(() => (document.querySelector("h1.wc") || {}).textContent || "");
const aria = (page) => page.evaluate(() => [...document.querySelectorAll("svg.vz-svg")].map(s => s.getAttribute("aria-label") || ""));

// ---- D4: stale log (real clock = 2026-12-01 here; fixture ends 2026-06-04) vs the same data with a page clock just after the last entry
{
  const a = await newPage(browser, { D: fx("struct40"), today: "real" }); await openAll(a.page); await tab(a.page, "Forecast"); await waitDone(a.page);
  const ha = await h1(a.page), ar = await aria(a.page);
  ok(/Forecasts pause until you log again/.test(ha) && /Last log: /.test(ha), "D4: last log months old -> headline says forecasts pause", ha);
  ok(!ar.some(x => /forecast for the next \d weeks: median/.test(x)), "D4: no fan drawn for a stale log (All classes)");
  await a.page.click('button:text-is("4 wk")'); for (const cl of ["Math 6-8", "ELA 9-12"]) { await a.page.click(`button:text-is("${cl}")`).catch(() => {}); }
  ok(!(await aria(a.page)).some(x => /forecast for the next \d weeks: median/.test(x)), "D4: no fan for any single class either"); await a.ctx.close();
  const b = await newPage(browser, { D: fx("struct40") }); await openAll(b.page); await tab(b.page, "Forecast"); await waitDone(b.page);
  ok(/Next \d weeks|very uncertain|History only|Not enough/.test(await h1(b.page)) && !/pause/.test(await h1(b.page)), "D4: same data with the clock two days after the last entry is not stale", await h1(b.page)); await b.ctx.close();
  const c = await newPage(browser, { D: fx("stale"), today: "real" }); await openAll(c.page); await tab(c.page, "Forecast"); await waitDone(c.page);
  ok(!/Next \d weeks/.test(await h1(c.page)), "D4: 1.5-year-old log is not headlined as a forecast", await h1(c.page)); await c.ctx.close();
}
// ---- D3: first result is shown before G2 finished: state 'checking', no fan; then refining; ends at B = 200
{
  const { page, ctx } = await newPage(browser, { D: fx("rich8x52"), w: 390, init: "window.Worker = undefined;" });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: 6 });
  await page.evaluate(() => {
    window.__seen = []; setInterval(() => {
      const A = window.RCLApp.analysis, k = Object.keys(A.cache)[0], e = k && A.cache[k]; if (!e) return; const r = e.result || e.partial; if (!r) return;
      const T = r.targets["U-A"]; window.__seen.push({ status: e.status, refining: !!r.refining, B_now: r.B_now, pending: T && T.g2_pending, nfan: [...document.querySelectorAll("svg.vz-svg")].filter(s => /forecast for the next \d weeks: median/.test(s.getAttribute("aria-label") || "")).length,
        checking: [...document.querySelectorAll("svg.vz-svg text")].some(t => t.textContent === "checking"), status_txt: (document.getElementById("fcStatus") || {}).textContent || "" });
    }, 15);
  });
  await tab(page, "Forecast"); await openAll(page); await page.waitForFunction(() => Object.values(window.RCLApp.analysis.cache).length && Object.values(window.RCLApp.analysis.cache).every(e => e.status === "done"), null, { timeout: 240000 }); await page.waitForTimeout(300);
  const seen = await page.evaluate(() => window.__seen), pend = seen.filter(s => s.pending);
  ok(pend.length > 0, "D3: a first result with G2 pending was on screen (" + pend.length + " samples)");
  ok(pend.every(s => s.nfan === 0), "D3: while G2 is pending no forecast fan is drawn (gate invariant)");
  ok(pend.some(s => s.checking), "D3: the pending state says 'checking'");
  ok(seen.some(s => s.status === "running" && s.refining && s.B_now === 100 && !s.pending && /Refining/.test(s.status_txt)), "D3: a refining state (B = 100, G2 done) is visible with the word 'Refining'");
  const fin = seen[seen.length - 1]; ok(fin.status === "done" && fin.B_now === 200 && !fin.refining, "D3: ends done at B = 200 and not refining");
  await ctx.close();
}
// ---- D5: second tab sees the first tab's change without reload, and a write in an older tab merges
{
  const ctx = await browser.newContext(); const A = await ctx.newPage(), B = await ctx.newPage(); await A.goto(APP); await B.goto(APP);
  const add = async (p, nm) => { await p.click('#tabs button:has-text("Setup")'); await p.fill("#newName", nm); await p.click('button[data-a="addclass"]'); };
  await add(A, "ClassFromTabA"); await B.waitForTimeout(150);
  ok(await B.evaluate(() => window.RCLApp.state().classes.some(c => c.name === "ClassFromTabA")), "D5: tab B received tab A's class through the storage event");
  await add(B, "ClassFromTabB"); await A.waitForTimeout(150);
  const names = await A.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes.map(c => c.name));
  ok(names.includes("ClassFromTabA") && names.includes("ClassFromTabB"), "D5: both classes in storage", JSON.stringify(names));
  // deletion in A must not be resurrected by a stale B
  await A.evaluate(() => { const c = window.RCLApp.state().classes.find(x => x.name === "ClassFromTabA"); window.__id = c.id; });
  await A.click('#tabs button:has-text("Setup")'); const btn = A.locator('button:has-text("Remove class")').first(); await btn.click(); await A.locator('button:has-text("Tap again to remove")').first().click(); await A.waitForTimeout(150);
  await add(B, "ClassC"); const n2 = await A.evaluate(() => JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes.map(c => c.name));
  ok(n2.includes("ClassC") && n2.includes("ClassFromTabB") && n2.length === 2, "D5: a class removed in one tab stays removed after the other tab saves", JSON.stringify(n2)); await ctx.close();
}
// ---- D6: corrupt key
{
  const V2 = { v: 2, classes: [{ id: "c1", name: "FromV2", band: "9-12", subject: "Math", ctx: {} }], entries: [] };
  const mk = (raw, v2) => newPage(browser, { raw, init: v2 ? `try{if(!localStorage.getItem('aiclasslog.v2proposed'))localStorage.setItem('aiclasslog.v2proposed',${JSON.stringify(JSON.stringify(V2))})}catch(e){}` : null });
  const { page, ctx } = await mk("{broken", true);
  const st = await page.evaluate(() => ({ c1: localStorage.getItem("aiclasslog.v5proposed.corrupt"), cls: window.RCLApp.state().classes.map(c => c.name), body: document.body.innerText }));
  ok(st.c1 === "{broken", "D6: unreadable text kept in .corrupt"); ok(st.cls.join() === "FromV2", "D6: v2 data re-offered (loaded) after an unreadable v5 key", JSON.stringify(st.cls));
  ok(/could not be read/.test(st.body) && /v2 log was loaded/.test(st.body), "D6: visible notice names what happened");
  // a second corruption event: an earlier copy exists under .corrupt (seeded), the new text goes to .corrupt.2; with all five slots used the newest slot is replaced
  const sec = await newPage(browser, { raw: "{second broken", init: "try{if(!localStorage.getItem('aiclasslog.v5proposed.corrupt'))localStorage.setItem('aiclasslog.v5proposed.corrupt','PRIOR-1')}catch(e){}" });
  const st2 = await sec.page.evaluate(() => ({ c1: localStorage.getItem("aiclasslog.v5proposed.corrupt"), c2: localStorage.getItem("aiclasslog.v5proposed.corrupt.2") }));
  ok(st2.c1 === "PRIOR-1" && st2.c2 === "{second broken", "D6: second corruption goes to .corrupt.2, the first stays", JSON.stringify(st2));
  await tab(sec.page, "Setup"); ok((await sec.page.locator('button[data-a="showkept"]').count()) === 2, "D6: Setup offers both kept copies"); await sec.page.click('button[data-a="showkept"] >> nth=0');
  ok((await sec.page.locator("#exportBox").inputValue()) === "PRIOR-1", "D6: a kept copy can be shown for copying"); await sec.ctx.close();
  const full = await newPage(browser, { raw: "{sixth broken", init: "try{if(!localStorage.getItem('aiclasslog.v5proposed.corrupt')){['','.2','.3','.4','.5'].forEach(function(x,i){localStorage.setItem('aiclasslog.v5proposed.corrupt'+(x?'':'')+(i?'.'+(i+1):''),'OLD-'+(i+1))})}}catch(e){}" });
  const sf = await full.page.evaluate(() => [".corrupt", ".corrupt.2", ".corrupt.3", ".corrupt.4", ".corrupt.5"].map(k => localStorage.getItem("aiclasslog.v5proposed" + k)));
  ok(sf.join() === "OLD-1,OLD-2,OLD-3,OLD-4,{sixth broken", "D6: with five copies the first four stay and the newest slot is replaced", sf.join()); await full.ctx.close();
  await ctx.close();
  const b = await mk("{only broken", false);
  const sb = await b.page.evaluate(() => ({ now: localStorage.getItem("aiclasslog.v5proposed"), c1: localStorage.getItem("aiclasslog.v5proposed.corrupt"), body: document.body.innerText }));
  ok(sb.now === "{only broken" && sb.c1 === "{only broken", "D6: with nothing to recover the unreadable key is NOT overwritten until something is saved");
  ok(/could not be read/.test(sb.body), "D6: notice shown with nothing to recover");
  await tab(b.page, "Setup"); await b.page.fill("#newName", "After"); await b.page.click('button[data-a="addclass"]');
  const sa = await b.page.evaluate(() => ({ now: JSON.parse(localStorage.getItem("aiclasslog.v5proposed")).classes.map(c => c.name), c1: localStorage.getItem("aiclasslog.v5proposed.corrupt") }));
  ok(sa.now.join() === "After" && sa.c1 === "{only broken", "D6: first save replaces the key, the copy is still there"); await b.ctx.close();
}
// ---- D7 validator window
{
  const D = JSON.parse(JSON.stringify(fx("struct12"))); D.entries[0].date = "2014-12-31"; D.entries[1].date = "2035-01-01"; D.entries[2].date = "2015-01-01";
  const { page, ctx } = await newPage(browser, { D, today: "2026-06-08" }); const v = await page.evaluate(() => window.RCLApp.validate());
  ok(v.errors.some(m => m.indexOf("2014-12-31") === 0 && /before 2015-01-01/.test(m)), "D7: date before 2015-01-01 is an error", JSON.stringify(v.errors.slice(0, 2)));
  ok(v.warnings.some(m => m.indexOf("2035-01-01") === 0 && /400 days in the future/.test(m)), "D7: date beyond today + 400 days is a warning"); ok(!v.errors.concat(v.warnings).some(m => m.indexOf("2015-01-01") === 0), "D7: 2015-01-01 itself is fine"); await ctx.close();
}
// ---- D8 error state, D9 dropped card, D10 ghost, D12 strip
{
  const E = await newPage(browser, { D: fx("struct40"), init: "window.Worker = function(){ var s=this; this.postMessage=function(m){ setTimeout(function(){ s.onmessage && s.onmessage({data:{id:m.id,type:'error',message:'boom'}}); },30); }; this.terminate=function(){}; };" });
  await openAll(E.page); await tab(E.page, "Forecast"); await E.page.waitForTimeout(1200);
  const he = await h1(E.page), body = await E.page.evaluate(() => document.body.innerText);
  ok(/could not be computed/.test(he) && !/Not enough data/.test(body), "D8: an analysis error is not worded as 'not enough data'", he); ok((await E.page.locator('button[data-a="retry"]').count()) === 1, "D8: a retry button is offered");
  ok((await E.page.locator("svg.vz-ring").count()) === 0, "D8: no progress rings on an error"); await E.ctx.close();
  const P = await newPage(browser, { D: fx("struct40") }); await openAll(P.page); await tab(P.page, "Forecast"); await waitDone(P.page);
  await P.page.evaluate(() => window.RCLApp.setVerdict("E-IMP", "DROP-FORECAST")); await waitDone(P.page);
  const dose = await P.page.evaluate(() => { const c = document.querySelector('section[aria-labelledby="h-fd"]'); return { aria: (c.querySelector("svg.vz-svg").getAttribute("aria-label") || ""), rings: c.querySelectorAll("svg.vz-ring").length, ghostring: c.querySelectorAll(".vz-ghostring").length }; });
  ok(/Not available/.test(dose.aria) && dose.rings === 0 && dose.ghostring === 2, "D9: dropped target: 'More AI?' shows the slashed circle, no ring", JSON.stringify(dose)); await P.ctx.close();
  const T = await newPage(browser, { D: fx("thin6") }); await openAll(T.page); await tab(T.page, "Forecast"); await waitDone(T.page);
  ok((await T.page.locator(".vz-ghostline").count()) === 0, "D10: thin-data screens draw no example curve (axes and ring only)"); await T.ctx.close();
  for (const [tb, nm, open] of [["Resilience", "Now", false], ["Forecast", "Forecast (shipped DROP state)", false], ["Forecast", "Forecast (test-opened)", true]]) {
    const S = await newPage(browser, { D: fx("struct40"), w: 390 }); if (open) await openAll(S.page); await tab(S.page, tb); if (tb === "Forecast") await waitDone(S.page);
    const g = await S.page.evaluate(() => { const hh = document.querySelectorAll(".vz-honest"), first = document.querySelector("svg.vz-svg"); return { n: hh.length, y: hh[0] ? hh[0].getBoundingClientRect().top + scrollY : -1, fy: first ? first.getBoundingClientRect().top + scrollY : 1e9, vh: innerHeight }; });
    ok(g.n === 1 && g.y < g.fy && g.y < g.vh, `D12: ${nm}: one honesty strip, above the first chart and inside the first screen (y=${Math.round(g.y)} of ${g.vh})`); await S.ctx.close();
  }
}
// ---- REAL STATE (shipped build, no hook): all four DROP-FORECAST. Forecast screen = short reason, ghost, descriptive history, no fan, no analysis run
for (const [w, dark] of [[390, false], [1280, true]]) {
  const { page, ctx, errs } = await newPage(browser, { D: fx("struct40"), w, dark }); await tab(page, "Forecast"); await page.waitForTimeout(400);
  const st = await page.evaluate(() => ({ verdict: window.RCLApp.analysis && Object.keys(window.RCLApp.analysis.cache).length, h1: (document.querySelector("h1.wc") || {}).textContent || "", arias: [...document.querySelectorAll("svg.vz-svg")].map(s => s.getAttribute("aria-label") || ""), fan: document.querySelectorAll(".vz-fan80, .vz-fan50, .vz-fanline, .vz-now").length, hatch: document.querySelectorAll('[fill*="hf)"]').length,
    words: (document.querySelector("h1.wc").textContent + " " + [...document.querySelectorAll(".vz-note")].map(e => e.textContent).join(" ")).split(/\s+/).filter(Boolean).length, honest: document.querySelectorAll(".vz-honest").length, honestTxt: (document.querySelector(".vz-honest") || {}).textContent || "", dots: document.querySelectorAll("svg.vz-svg .vz-dot").length, ghost: document.querySelectorAll(".vz-ghostring").length }));
  ok(/did not pass testing on practice data/.test(st.h1) && st.words <= 15, `REAL ${w}${dark ? " dark" : ""}: Forecast says why in <= 15 words (${st.words}): "${st.h1}"`);
  ok(st.fan === 0 && st.hatch === 0 && !st.arias.some(x => /forecast for the next \d weeks: median/.test(x)), `REAL ${w}: no fan, no hatched forecast zone, no 'now' line`);
  ok(st.verdict === 0, `REAL ${w}: no forecast analysis is started in the DROP state`, String(st.verdict));
  ok(st.arias.length === 4 && /not available/.test(st.arias[0]) && st.ghost === 2 && st.dots > 0, `REAL ${w}: ghost (not available) + usage history + effect history + mix charts, with logged dots (${st.arias.length} charts)`, JSON.stringify(st.arias));
  ok(st.honest === 1 && /Impressions/.test(st.honestTxt) && /Not test scores/.test(st.honestTxt), `REAL ${w}: 'impressions, not test scores' strip visible`);
  ok(await page.evaluate(() => document.documentElement.scrollWidth <= document.documentElement.clientWidth + 1), `REAL ${w}: no horizontal scroll`); ok(errs.length === 0, `REAL ${w}: no console errors`); await ctx.close();
}
// ---- D13 outline
{
  const { page, ctx } = await newPage(browser, { D: fx("struct40") }); await tab(page, "Resilience");
  const o = await page.evaluate(() => { const e = document.querySelector('[class*="vz-k-"]'); const cs = getComputedStyle(e); return { op: cs.strokeOpacity, w: cs.strokeWidth }; });
  ok(o.op === "1" && parseFloat(o.w) >= 1, "D13: mark outline is full strength and >= 1 px", JSON.stringify(o)); await ctx.close();
}
console.log(fails ? "FAILURES " + fails : "ALL PASSED"); await browser.close(); process.exit(fails ? 1 : 0);
