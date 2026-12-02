// E2E of the v6 forecast port on the Forecast screen: verdict x gate matrix on REAL data, staleness, demo tags, the one-block verdict edit, missing amounts, claims off,
// frozen constants, no eval, 4x-throttled timing. Run: node app_tests/e2e_forecast_v6.mjs
import fs from "fs"; import path from "path"; import os from "os";
import { launch, open, here, APP, mk } from "./ui_v6_lib.mjs";
const R = mk("e2e_forecast_v6");
const browser = await launch();
const HTML = path.resolve(here, "../starter/ai_class_log_v6_proposed.html");
const VERD = [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"], ALLOWED = v => v === "ADOPT" || v === "KEEP-EXPERIMENTAL";
const stateOf = page => page.evaluate(() => document.querySelector("[data-state]").dataset.state);
const drawn = page => page.evaluate(() => ({
  fore: document.querySelectorAll('[data-chart=use] [data-mark=forecast]').length, range: document.querySelectorAll('[data-chart=use] [data-mark=range]').length,
  rowsB: document.querySelectorAll('[data-chart=seem] [data-mark=eh]').length, tag: (document.querySelector(".vhead .tag.illus") || {}).textContent || "", tagA: ((document.querySelector("[data-chart=use] .tag") || {}).textContent || "").trim(), tagB: ((document.querySelector("[data-chart=seem] .tag") || {}).textContent || "").trim(), ribbon: !!document.querySelector(".synbanner.rb"),
  legend: [...document.querySelectorAll('[data-chart=use] [data-legend]')].map(l => l.dataset.legend).join(","), marks: [...new Set([...document.querySelectorAll('[data-chart=use] [data-mark]')].map(m => m.dataset.mark))].sort().join(","),
  head: document.querySelector("h1").textContent }));

// ---------- 1. verdict x gate on real data ----------
{
  const { ctx, page, errs, net } = await open(browser, { w: 1280 });
  const CASES = [["rich-fresh", "rich", null, true, true], ["rich-stale", "rich", 30, false, false], ["min", "min", null, false, false], ["partial", "partial", null, true, false]];   // name, fixture, days after the last lesson, usage gate, ratings gate
  let combos = 0;
  for (const [name, fx, shift, gU, gI] of CASES) for (const vu of VERD) for (const vi of VERD) {
    await page.evaluate(([fx, shift, vu, vi]) => {
      RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setToday(null); RCLApp.setVerdict({ use: vu, imp: vi }); RCLApp.useFixture(fx);
      if (shift !== null) { const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + shift); RCLApp.setToday(d.toISOString().slice(0, 10)); }
    }, [fx, shift, vu, vi]);
    await page.click("[data-a=tab][data-v=fore]");
    const d = await drawn(page), s = await stateOf(page), tag = `${name} use=${vu} imp=${vi}`; combos++;
    const wantA = ALLOWED(vu) && gU, wantB = ALLOWED(vi) && gI;
    R.ok((d.fore > 0 && d.range > 0) === wantA, `real ${tag}: chart A forecast drawn ${d.fore > 0} expected ${wantA}`);
    // fix round (23-01): the oracle is per chart. FC = forecast drawn, HIST = verdict not ADOPT/KEEP (logged data only), WAIT = allowed but data short or stale
    const stA = wantA ? "FC" : !ALLOWED(vu) ? "HIST" : "WAIT", stB = wantB ? "FC" : !ALLOWED(vi) ? "HIST" : "WAIT";
    const wantRows = s === "F-MIN" ? 0 : stB === "FC" ? 3 : stB === "HIST" ? 1 : 0;
    R.ok(d.rowsB === wantRows, `real ${tag}: chart B rows ${d.rowsB} expected ${wantRows} (state ${s})`);
    if (vu === "DROP-FORECAST" || vu === null) R.ok(d.fore === 0 && d.range === 0, `real ${tag}: DROP/unregistered must never draw a usage forecast`);
    if (vi === "DROP-FORECAST" || vi === null) R.ok(d.rowsB <= 1, `real ${tag}: DROP/unregistered must never draw ratings forecast rows`);
    const wantState = stA === "WAIT" ? "F-MIN" : stB === "WAIT" ? "F-PARTIAL" : (stA === "FC" || stB === "FC") ? "F-RICH" : "F-HISTORY";
    R.ok(s === wantState, `real ${tag}: state ${s} expected ${wantState}`);
    const wantHead = stA === "FC" && stB === "FC" ? "If recent weeks continue" : stA === "FC" ? "AI use if recent weeks continue" : stB === "FC" ? "Ratings if recent weeks continue" : (stA === "WAIT" || stB === "WAIT") ? "Not enough data yet" : "No forecast available";
    R.ok(d.head === wantHead, `real ${tag}: headline "${d.head}" expected "${wantHead}"`);
    // ribbons follow the product: usage (F6, baseline) is always Experimental when drawn, ADOPT included (23-09); ratings only for KEEP
    R.ok(d.tag === "" && d.tagA === (wantA ? "Experimental" : "") && d.tagB === (wantB && vi === "KEEP-EXPERIMENTAL" ? "Experimental" : ""), `real ${tag}: tags page "${d.tag}" A "${d.tagA}" B "${d.tagB}"`);
    // legend equals the marks drawn
    if (wantA) R.ok(d.legend === "logged,forecast,range,now" && d.marks === "forecast,logged,now,range", `real ${tag}: legend ${d.legend} marks ${d.marks}`);
  }
  R.info(`verdict x data matrix: ${combos} real-data screens checked (verdicts null, DROP-FORECAST, KEEP-EXPERIMENTAL, ADOPT for both targets)`);
  R.ok(errs.length === 0 && net.length === 0, `console errors ${errs.join("|")} network ${net.join("|")}`);
  await ctx.close();
}

// ---------- 2. RCLFore6.forecast directly: usage / mix are null unless allowed AND gated; claims never present ----------
{
  const { ctx, page } = await open(browser, { w: 1280 });
  const out = await page.evaluate(() => {
    const rows = [], F = RCLFore6, ents = RCLApp.v6 && null;
    RCLApp.useFixture("rich"); const fix = RCLApp.v6.fix, tbl = RCLFore.tableFromEntries(RCLApp.attachPol(fix, []));
    for (const vu of [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"]) for (const vi of [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"]) for (const syn of [false, true]) {
      const f = F.forecast(tbl, { verdict: { use: vu, imp: vi }, synthetic: syn }); rows.push({ vu, vi, syn, usage: !!f.usage, mix: !!f.mix, tag: f.tag, claims: JSON.stringify(f.claims), dir: f.usage && f.usage.direction, gate: [f.gate.usageOk, f.gate.mixOk] });
    }
    return rows;
  });
  for (const r of out) {
    const allowU = ["ADOPT", "KEEP-EXPERIMENTAL"].includes(r.vu), allowI = ["ADOPT", "KEEP-EXPERIMENTAL"].includes(r.vi);
    R.ok(r.usage === (r.syn || allowU) && r.mix === (r.syn || allowI), `forecast() use=${r.vu} imp=${r.vi} synthetic=${r.syn}: usage ${r.usage} mix ${r.mix}`);
    R.ok(r.claims === '{"use":null,"imp":null,"level":null,"dose":null}' && r.dir === (r.usage ? null : r.dir), `forecast() claims off ${r.claims} direction ${r.dir}`);
    const vuE = r.vu === "ADOPT" ? "KEEP-EXPERIMENTAL" : r.vu;   // 23-09: ADOPT is clamped to KEEP for the baseline product F6
    const tagWant = r.syn ? (!allowU || !allowI ? "illustration, model not validated" : (vuE === "KEEP-EXPERIMENTAL" || r.vi === "KEEP-EXPERIMENTAL" ? "experimental" : "")) : ((allowU && vuE === "KEEP-EXPERIMENTAL") || (allowI && r.vi === "KEEP-EXPERIMENTAL") ? "experimental" : "");
    R.ok(r.tag === tagWant, `forecast() tag "${r.tag}" expected "${tagWant}" (use=${r.vu} imp=${r.vi} synthetic=${r.syn})`);
  }
  await ctx.close();
}

// ---------- 3. staleness boundaries (days since the last lesson vs today) ----------
{
  const { ctx, page } = await open(browser, { w: 390 });
  const res = [];
  for (const shift of [0, 3, 7, 10, 13, 14, 21]) {
    const r = await page.evaluate((shift) => {
      RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setToday(null); RCLApp.setVerdict("ADOPT"); RCLApp.useFixture("rich");
      const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + shift); RCLApp.setToday(d.toISOString().slice(0, 10));
      document.querySelector("[data-a=tab][data-v=fore]").click();
      const root = document.querySelector("[data-state]"); return { last, state: root.dataset.state, reason: (document.querySelector("[data-chart=progress]") || { dataset: {} }).dataset.reason || "", dow: new Date(last + "T00:00:00Z").getUTCDay() };
    }, shift);
    res.push([shift, r]);
  }
  const lastDow = res[0][1].dow;     // the weekday of the last lesson decides the week boundary: fresh until the calendar week after next starts
  for (const [shift, r] of res) {
    const dd = new Date(r.last + "T00:00:00Z"); dd.setUTCDate(dd.getUTCDate() + shift);
    const mon = x => { const t = Math.floor(x.getTime() / 86400000); return t - ((new Date(x).getUTCDay() + 6) % 7); };
    const weeksAgo = (mon(dd) - mon(new Date(r.last + "T00:00:00Z"))) / 7, wantStale = weeksAgo >= 2;
    R.ok((r.state === "F-MIN" && r.reason === "stale") === wantStale && (wantStale || r.state === "F-RICH"), `stale ${shift} days after the last lesson (${weeksAgo} calendar weeks): state ${r.state} reason "${r.reason}" expected ${wantStale ? "F-MIN stale" : "F-RICH"}`);
  }
  R.info(`staleness: the last logged week is week 0; today in week 0 or week +1 draws a forecast, week +2 or later hides it (rule F = 2 weeks, weekday of last lesson ${lastDow})`);
  { const r60 = await page.evaluate(() => { const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 60); RCLApp.setToday(d.toISOString().slice(0, 10)); return [document.querySelector("[data-state]").dataset.state, document.querySelector("[data-chart=progress] p").textContent]; });
    R.ok(r60[0] === "F-MIN" && /15 more lessons|^Log/.test(r60[1]), `60 days after the last lesson: ${r60} (the 8-week lesson count has emptied too)`); }
  // the wording of the stale card and the amounts
  const t = await page.evaluate(() => { RCLApp.setToday(null); const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + 21); RCLApp.setToday(d.toISOString().slice(0, 10)); return document.querySelector("[data-chart=progress] p").textContent + "|" + [...document.querySelectorAll("[role=progressbar]")].map(b => b.getAttribute("aria-valuetext")).join(","); });
  R.ok(t === "Log a lesson this week or last week.|Weeks done,Lessons done,Ratings done", `stale card text ${t}`);
  await ctx.close();
}

// ---------- 4. missing amounts, frozen constants, no eval ----------
{
  const { ctx, page } = await open(browser, { w: 390 });
  const r = await page.evaluate(() => {
    RCLApp.setToday(null); RCLApp.setMins(null); RCLApp.setVerdict("ADOPT"); RCLApp.useFixture("min");
    const f = RCLFore6.forecast(RCLFore.tableFromEntries(RCLApp.attachPol(RCLApp.v6.fix, [])), { verdict: { use: "ADOPT", imp: "ADOPT" } });
    const e = RCLFore6.forecast([], { verdict: { use: "ADOPT", imp: "ADOPT" } });
    return { miss: f.missing, gate: f.gate, text: f.missing.text, C: window.RCL6_CONSTANTS, empty: [e.gate.weeks, e.gate.lessons, e.gate.rated, e.usage, e.mix, e.missing], rule: f.rule };
  });
  R.ok(r.miss.weeks === 6 && r.miss.lessons === 3 && r.miss.rated === 7 && r.text === "6 more weeks, 3 more lessons, 7 more ratings", `missing amounts ${JSON.stringify(r.miss)} "${r.text}"`);
  R.ok(r.C.MIN_WEEKS === 10 && r.C.MIN_LESSONS === 15 && r.C.MIN_RATED === 15, `frozen minimums ${r.C.MIN_WEEKS}/${r.C.MIN_LESSONS}/${r.C.MIN_RATED} (mindata_rule.json: W 10, S8 15, R12 15)`);
  R.ok(r.rule.imp === "10 weeks logged, 15 lessons in the last 8 weeks, 15 ratings in the last 12 weeks, and you logged this week or last week", `rule words: ${r.rule.imp}`);
  R.ok(r.empty[0].have === 0 && r.empty[3] === null && r.empty[4] === null && r.empty[5].weeks === 10 && r.empty[5].lessons === 15 && r.empty[5].rated === 15, `empty table ${JSON.stringify(r.empty)}`);
  const html = fs.readFileSync(HTML, "utf8"), m = html.match(/<script id="rclfore6-src">([\s\S]*?)<\/script>/)[1];
  R.ok(!/\beval\s*\(|new\s+Function|\bfetch\s*\(|XMLHttpRequest|WebSocket|importScripts|import\s*\(|document\.write/.test(m), "no eval / new Function / network in the RCLFore6 source");
  R.ok(/MIN_WEEKS: top\(/.test(html) && !/MIN_WEEKS: 12/.test(html), "MIN_* are derived from the frozen rule, not literals");
  await ctx.close();
}

// ---------- 5. demo: forecast drawn for every verdict, tag by verdict, gate passed, both worlds ----------
{
  const { ctx, page, errs } = await open(browser, { w: 1280 });
  for (const world of ["rising", "null"]) for (const v of VERD) {
    await page.evaluate(([v, world]) => { RCLApp.clearDemo(); RCLApp.setToday(null); RCLApp.setMins(null); RCLApp.setVerdict(v); RCLApp.setDemoWorld(world); RCLApp.useFixture(null); }, [v, world]);
    await page.click("[data-a=tab][data-v=fore]"); await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner.rb");
    const d = await drawn(page), s = await stateOf(page), want = ALLOWED(v) ? "Experimental" : "Illustration, model not validated";   // 23-09: ADOPT on the baseline usage product is clamped to KEEP, so the page tag is Experimental
    R.ok(s === "F-DEMO" && d.fore > 0 && d.range > 0 && d.rowsB === 3 && d.ribbon && d.tag === want, `demo ${world} verdict ${v}: state ${s}, forecast ${d.fore}, rows ${d.rowsB}, ribbon ${d.ribbon}, tag "${d.tag}" expected "${want}"`);
    const g = await page.evaluate(() => { const sd = RCLApp.srcData(), f = RCLFore6.forecast(RCLFore.tableFromEntries(RCLApp.attachPol(sd.entries, [])), { synthetic: true }); return { w: f.gate.weeks, l: f.gate.lessons, r: f.gate.rated, u: f.gate.usageOk, m: f.gate.mixOk, miss: f.missing, weeks: RCLApp.v6.demo.entries.length }; });
    R.ok(g.u && g.m && g.miss.weeks === 0 && g.miss.lessons === 0 && g.miss.rated === 0, `demo ${world}: gate passed ${JSON.stringify(g)}`);
  }
  R.ok(errs.length === 0, `demo console errors ${errs.join("|")}`);
  await ctx.close();
}

// ---------- 6. the registered verdicts are a ONE-BLOCK edit ----------
{
  const orig = fs.readFileSync(HTML, "utf8"), blk = orig.match(/<script id="rcl6-registered">[\s\S]*?<\/script>/)[0];
  // post-run alignment (docs/25b): the page now carries the registered per-horizon verdicts, so the edit is made on that line (it used to replace `use: null, imp: null, heavy: null`)
  const REG = 'VERDICT: { use: { h4: "KEEP-EXPERIMENTAL", h8: "DROP-FORECAST" }, imp: { h4: "KEEP-EXPERIMENTAL", h8: "KEEP-EXPERIMENTAL" }, heavy: { h4: "DROP-FORECAST", h8: "DROP-FORECAST" } },';
  R.ok(blk.includes(REG), "registered block holds the registered per-horizon verdicts (use h4 KEEP h8 DROP, imp KEEP KEEP, heavy DROP DROP)");
  const edited = blk.replace(REG, 'VERDICT: { use: { h4: "KEEP-EXPERIMENTAL", h8: "KEEP-EXPERIMENTAL" }, imp: { h4: "ADOPT", h8: "ADOPT" }, heavy: null },');
  R.ok(edited !== blk, "registered block edit applied");
  const html2 = orig.replace(blk, edited), tmp = path.join(os.tmpdir(), "rcl6_oneblock_" + process.pid + ".html"); fs.writeFileSync(tmp, html2);
  const a = orig.split("\n"), b = html2.split("\n"), changed = a.map((l, i) => l !== b[i] ? i : -1).filter(i => i >= 0);
  const s0 = orig.slice(0, orig.indexOf(blk)).split("\n").length - 1, s1 = s0 + blk.split("\n").length;
  R.ok(changed.length === 1 && changed[0] >= s0 && changed[0] < s1, `only one line inside the registered block differs (${changed.join(",")} in ${s0}-${s1})`);
  {  // the page as shipped (registered state): chart A 4 weeks only, chart B both horizons, both cards Experimental
    const { ctx, page } = await open(browser, { w: 1280 }); await page.evaluate(() => { RCLApp.useFixture("rich"); }); await page.click("[data-a=tab][data-v=fore]");
    const d = await drawn(page), s = await stateOf(page), h = await page.evaluate(() => ({ ha: document.querySelector("[data-state]").dataset.ha, hb: document.querySelector("[data-state]").dataset.hb }));
    R.ok(s === "F-RICH" && d.fore > 0 && d.rowsB === 3 && d.tagA === "Experimental" && d.tagB === "Experimental" && h.ha === "4" && h.hb === "48" && d.head === "If recent weeks continue", `registered page, real rich data: state ${s}, forecast ${d.fore}, rows ${d.rowsB}, tags A "${d.tagA}" B "${d.tagB}", horizons A ${h.ha} B ${h.hb}, headline "${d.head}"`);
    await ctx.close();
  }
  const { ctx, page } = await open(browser, { w: 1280 }); await page.goto("file://" + tmp); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  await page.evaluate(() => { RCLApp.useFixture("rich"); }); await page.click("[data-a=tab][data-v=fore]");
  const d = await drawn(page), s = await stateOf(page), h = await page.evaluate(() => ({ ha: document.querySelector("[data-state]").dataset.ha, hb: document.querySelector("[data-state]").dataset.hb }));
  R.ok(s === "F-RICH" && d.fore > 0 && d.rowsB === 3 && d.tagA === "Experimental" && d.tagB === "" && h.ha === "48" && h.hb === "48", `after the one-block edit real data draws the forecast: state ${s}, forecast ${d.fore}, rows ${d.rowsB}, tag A "${d.tagA}" B "${d.tagB}", horizons A ${h.ha} B ${h.hb} (23-09: tags are per card; ratings ADOPT has none)`);
  await ctx.close(); fs.unlinkSync(tmp);
}

// ---------- 7. timing on a 4x-throttled CPU ----------
{
  const { ctx, page } = await open(browser, { w: 390 });
  const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: 4 });
  const t = await page.evaluate(() => {
    RCLApp.setVerdict("ADOPT"); RCLApp.useFixture("rich");
    const tb = RCLFore.tableFromEntries(RCLApp.attachPol(RCLApp.v6.fix, [])), runs = [];
    for (let i = 0; i < 5; i++) { const t0 = performance.now(); RCLFore6.forecast(tb, { verdict: { use: "ADOPT", imp: "ADOPT" } }); runs.push(performance.now() - t0); }
    const t1 = performance.now(); document.querySelector("[data-a=tab][data-v=fore]").click(); const render = performance.now() - t1;
    return { first: runs[0], median: runs.sort((a, b) => a - b)[2], render, rows: tb.length };
  });
  R.info(`forecast on 4x CPU throttle (40 weeks, 6 classes, ${t.rows} table rows): first call ${t.first.toFixed(1)} ms, median ${t.median.toFixed(1)} ms; whole Forecast screen render ${t.render.toFixed(0)} ms`);
  R.ok(t.first < 3000 && t.render < 3000, `forecast first result ${t.first.toFixed(0)} ms, screen ${t.render.toFixed(0)} ms (target under 3000)`);
  // demo: click to forecast drawn
  await page.evaluate(() => { RCLApp.clearDemo(); RCLApp.setVerdict(null); RCLApp.useFixture(null); }); await page.click("[data-a=tab][data-v=fore]");
  const t0 = Date.now(); await page.click("[data-a=demo]"); await page.waitForSelector('[data-chart=use] [data-mark=forecast]', { state: "attached" }); const ms = Date.now() - t0;
  R.info(`4x CPU throttle: Try demo data click to the full forecast visual ${ms} ms`); R.ok(ms < 3000, `demo to forecast ${ms} ms`);
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
