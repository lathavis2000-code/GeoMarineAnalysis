// New checks of the v6 fix round (docs/25): 23-03 Unknown row, 23-04 segment labels fit, 23-05 ticks inside the viewBox, 23-09 ribbon per product, 23-10/D-c hook gating,
// 23-11 title and lang, 23-15 clock behind the data. Run: node app_tests/fix_v6_checks.mjs
import fs from "fs"; import { launch, open, gotoState, here, APP, mk } from "./ui_v6_lib.mjs";
const R = mk("fix_v6_checks");
const browser = await launch();
const stateOf = page => page.evaluate(() => document.querySelector("[data-state]").dataset.state);
// 23-11 and D-c: no hash = no hook
{
  const { ctx, page, errs } = await open(browser, { w: 390 }); await page.goto(APP.split("#")[0]); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  const meta = await page.evaluate(() => ({ lang: document.documentElement.lang, title: document.title, inHead: !!document.head.querySelector("title"), banner: (document.querySelector(".vbanner") || {}).textContent || "" }));
  R.ok(meta.lang === "en" && meta.title === "AI Class Log (PROPOSED v6)" && meta.inHead && /PROPOSED v6/.test(meta.banner) && !/v5/.test(meta.banner), `23-11 lang/title/banner ${JSON.stringify(meta)}`);
  const r = await page.evaluate(() => {
    RCLApp.useFixture("rich"); RCLApp.setVerdict({ use: "ADOPT", imp: "ADOPT" });
    const a = RCL6_CONSTANTS.VERDICT; try { "use strict"; a.use = "ADOPT"; } catch (e) {}
    try { RCL6_CONSTANTS.VERDICT = { use: "ADOPT", imp: "ADOPT" }; } catch (e) {} try { RCL6_REGISTERED.VERDICT.use = "ADOPT"; } catch (e) {}
    return { frozen: Object.isFrozen(RCL6_CONSTANTS) && Object.isFrozen(RCL6_CONSTANTS.VERDICT) && Object.isFrozen(RCL6_FROZEN) && Object.isFrozen(RCL6_REGISTERED.VERDICT), use: RCL6_CONSTANTS.VERDICT.use, hash: location.hash };
  });
  await page.click("[data-a=tab][data-v=fore]");
  // post-run alignment (docs/25b): the page default is the registered state, so the proof is that the ADOPT the hook tried to set is NOT in force: the verdicts stay the registered
  // per-horizon values, chart A shows 4 weeks only (no ADOPT effect: still Experimental), chart B carries its Experimental tag (registered KEEP), no test banner.
  const REGV = JSON.stringify({ use: { h4: "KEEP-EXPERIMENTAL", h8: "DROP-FORECAST" }, imp: { h4: "KEEP-EXPERIMENTAL", h8: "KEEP-EXPERIMENTAL" } });
  const after = await page.evaluate(() => ({ v: JSON.stringify({ use: RCL6_CONSTANTS.VERDICT.use, imp: RCL6_CONSTANTS.VERDICT.imp }), ha: document.querySelector("[data-state]").dataset.ha, hb: document.querySelector("[data-state]").dataset.hb,
    tagA: ((document.querySelector("[data-chart=use] .tag") || {}).textContent || "").trim(), tagB: ((document.querySelector("[data-chart=seem] .tag") || {}).textContent || "").trim() }));
  R.ok(r.frozen && after.v === REGV && r.hash === "" && (await stateOf(page)) === "F-RICH" && after.ha === "4" && after.hb === "48" && after.tagA === "Experimental" && after.tagB === "Experimental" && !(await page.$(".testbanner")), `23-10 without #rcltest the hook and the constants cannot change the registered verdicts: ${JSON.stringify(r)} ${JSON.stringify(after)} state ${await stateOf(page)}`);
  R.ok(errs.length === 0, "no console errors without hash " + errs.join("|"));
  await ctx.close();
}
// with the hash: the hook works and a banner says so
{
  const { ctx, page } = await open(browser, { w: 390 });
  await page.evaluate(() => { RCLApp.useFixture("rich"); RCLApp.setVerdict({ use: "KEEP-EXPERIMENTAL", imp: null }); }); await page.click("[data-a=tab][data-v=fore]");
  R.ok((await stateOf(page)) === "F-RICH" && /Test setting/.test(await page.evaluate(() => (document.querySelector(".testbanner") || {}).textContent || "")), "D-c with #rcltest the hook works and shows the Test setting banner");
  await page.click("[data-a=tab][data-v=resil]"); R.ok(!!(await page.$(".testbanner")), "D-c banner on every tab");
  await page.evaluate(() => RCLApp.setVerdict(null)); R.ok(!(await page.$(".testbanner")), "D-c no banner when no test verdict is set");
  await ctx.close();
}
// 23-03, 23-04, 23-05
for (const w of [390, 1280]) for (const dark of [false, true]) {
  const { ctx, page } = await open(browser, { w, dark });
  for (const st of ["R-RICH", "R-DEMO", "F-RICH", "F-DEMO", "F-HISTORY", "F-PARTIAL"]) {
    await gotoState(page, st);
    const o = await page.evaluate(() => {
      const segs = [...document.querySelectorAll("text.segt")].map(t => { const g = t.closest("g"), r = g.querySelector("rect").getBoundingClientRect(), b = t.getBoundingClientRect(); return { txt: t.textContent, over: b.right - r.right, under: r.left - b.left }; });
      const ticks = [...document.querySelectorAll("svg.vz-svg text")].map(t => { const s = t.ownerSVGElement.getBoundingClientRect(), b = t.getBoundingClientRect(); return { txt: t.textContent, left: b.left - s.left, right: s.right - b.right }; }).filter(x => x.left < -0.5);
      return { segs, ticks };
    });
    R.ok(o.segs.every(s => s.over <= 0.5 && s.under <= 0.5), `23-04 ${st} ${w} ${dark ? "dark" : "light"}: every printed segment label fits its segment ${JSON.stringify(o.segs.filter(s => s.over > 0.5))}`);
    R.ok(o.ticks.length === 0, `23-05 ${st} ${w}: no text starts left of its SVG ${JSON.stringify(o.ticks)}`);
  }
  await gotoState(page, "R-RICH");
  const lv = await page.evaluate(() => { const s = RCLApp.nowStats(RCLApp.lessonModel(RCLApp.srcData().entries)), c = s.cnt, N = s.N; const shown = [...document.querySelectorAll('[data-chart=levels] text.val')].map(t => parseInt(t.textContent)); return { N, ai: s.ai, ux: c.ux, sum: shown.reduce((a, b) => a + b, 0), shown, head: document.querySelector("h1").textContent, stud: c.u1 + c.u2 + c.u3 + c.ux, rows: [...document.querySelectorAll('[data-chart=levels] svg > text')].filter(t => !/%$/.test(t.textContent)).map(t => t.textContent) }; });
  R.ok(lv.ux > 0 && lv.rows.includes("Unknown") && Math.abs(lv.sum - 100) <= 3 && lv.stud === lv.ai, `23-03 ${w}: Unknown row drawn, bars add up to ${lv.sum}%, student-AI rows ${lv.stud} = headline count ${lv.ai} (${lv.head})`);
  const aria = await page.evaluate(() => document.querySelector('[data-chart=subjects] svg.vz-svg').getAttribute("aria-label"));
  R.ok(/ \d+ percent of \d+ lessons\./.test(aria) && !/ \d+ of \d+ lessons\./.test(aria.replace(/percent of/g, "")), `23-03 subject aria says percent for every row: ${aria.slice(0, 160)}`);
  await ctx.close();
}
// 23-15 clock behind the data
{
  const { ctx, page } = await open(browser, { w: 390 });
  const last = async () => page.evaluate(() => { let m = ""; RCLApp.v6.fix.forEach(e => { if (e.date > m) m = e.date; }); return m; });
  const add = (d, n) => new Date(Date.parse(d) + n * 864e5).toISOString().slice(0, 10);
  await page.evaluate(() => { RCLApp.setVerdict({ use: "KEEP-EXPERIMENTAL", imp: "KEEP-EXPERIMENTAL" }); RCLApp.useFixture("rich"); }); await page.click("[data-a=tab][data-v=fore]");
  const L = await last();
  for (const [days, want] of [[0, "F-RICH"], [-7, "F-RICH"], [-8, "F-MIN"], [-30, "F-MIN"], [-400, "F-MIN"]]) {
    await page.evaluate(t => RCLApp.setToday(t), add(L, days)); await page.waitForTimeout(60);
    const st = await stateOf(page), txt = await page.evaluate(() => (document.querySelector("[data-chart=progress] p") || {}).textContent || "");
    R.ok(st === want && (want === "F-RICH" || txt === "Check the date on this device."), `23-15 device date ${days} days from the last lesson: ${st} "${txt}"`);
  }
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
