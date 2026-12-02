// T17 honesty text, T18 minimum-data display, T19 demo, T20 demo tag by verdict, T21 aria and tables, T22 keyboard and touch, T23 theme parity (docs/21 section 11).
// Run: node app_tests/ui_v6_behaviour.mjs
import { launch, open, gotoState, wordCount, STATES, VIEWPORTS, THEMES, mk } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_behaviour (T17-T23)");
const browser = await launch();
const marksOf = (page) => page.evaluate(() => { const o = {}; document.querySelectorAll("[data-mark]").forEach(m => o[m.dataset.mark] = (o[m.dataset.mark] || 0) + 1); return o; });
const legendOf = (page) => page.evaluate(() => [...document.querySelectorAll("[data-legend]")].map(l => l.dataset.legend));
const stateOf = (page) => page.evaluate(() => document.querySelector("[data-state]").dataset.state);
const HONEST = "Impressions, not test scores";

// ---------- T17 ----------
for (const vp of VIEWPORTS) {
  const { ctx, page } = await open(browser, { w: vp.w });
  for (const st of Object.keys(STATES)) {
    await gotoState(page, st); const txt = await page.evaluate(() => document.querySelector("[data-state]").innerText);
    const has = txt.includes(HONEST); R.ok(has === (st !== "R-EMPTY"), `${st} ${vp.w}: T17 honesty line ${has ? "present" : "absent"} but expected ${st !== "R-EMPTY" ? "present" : "absent"}`);
  }
  await ctx.close();
}

// ---------- T18 ----------
{
  const { ctx, page } = await open(browser, { w: 390 });
  await gotoState(page, "F-MIN");
  const grab = () => page.evaluate(() => ({ state: document.querySelector("[data-state]").dataset.state, bars: [...document.querySelectorAll("[role=progressbar]")].map(b => ({ key: b.dataset.pg, now: +b.getAttribute("aria-valuenow"), max: +b.getAttribute("aria-valuemax"), min: b.getAttribute("aria-valuemin"), text: b.getAttribute("aria-valuetext"), vis: b.querySelector(".pg-txt").textContent.trim(), check: !!b.querySelector(".pg-txt svg"), w: parseFloat(b.querySelector(".pg-track i").style.width) })), marks: document.querySelectorAll("[data-mark]").length, prim: [...document.querySelectorAll(".btn.primary")].map(b => b.textContent.trim()), slash: document.querySelectorAll("[class*=ghostring], [class*=slash]").length, grp: document.querySelector("[role=group][aria-label]")?.getAttribute("aria-label") }));
  let g = await grab();
  const want = { weeks: [4, 10, "6 more weeks"], lessons: [12, 15, "3 more lessons"], rated: [8, 15, "7 more ratings"] };   // frozen minimums 10 / 15 / 15 (docs/20b 15.6) against the "min" fixture: 4 weeks, 12 lessons, 8 ratings
  g.bars.forEach(b => { const w = want[b.key]; R.ok(b.now === w[0] && b.max === w[1] && b.min === "0" && b.text === w[2] && b.vis === w[2], `T18 default ${b.key}: ${JSON.stringify(b)}`); R.ok(Math.abs(b.w - 100 * w[0] / w[1]) < 1.1, `T18 bar length ${b.key} ${b.w} vs ${(100 * w[0] / w[1]).toFixed(1)}`); R.ok(!b.check, `T18 unmet ${b.key} has no check`); });
  R.ok(g.marks === 0 && g.slash === 0 && g.state === "F-MIN", `T18 marks ${g.marks}, slashed circle ${g.slash}, state ${g.state}`);
  R.ok(g.prim.length === 1 && g.prim[0] === "Try demo data", `T18 only primary button is Try demo data: ${g.prim}`); R.ok(g.grp === "Data needed for a forecast", `T18 group label ${g.grp}`);
  for (const [mins, exp] of [[{ weeks: 10, lessons: 14, rated: 10 }, { weeks: [4, 10, "6 more weeks", false], lessons: [12, 14, "2 more lessons", false], rated: [8, 10, "2 more ratings", false] }],
    [{ weeks: 4, lessons: 40, rated: 5 }, { weeks: [4, 4, "Weeks done", true], lessons: [12, 40, "28 more lessons", false], rated: [8, 5, "Ratings done", true] }],
    [{ weeks: 12, lessons: 12, rated: 25 }, { weeks: [4, 12, "8 more weeks", false], lessons: [12, 12, "Lessons done", true], rated: [8, 25, "17 more ratings", false] }]]) {
    await page.evaluate(m => RCLApp.setMins(m), mins); g = await grab();
    g.bars.forEach(b => { const w = exp[b.key]; R.ok(b.now === Math.min(w[0], w[1]) && b.max === w[1] && b.text === w[2] && b.vis === w[2] && b.check === w[3], `T18 ${JSON.stringify(mins)} ${b.key}: ${JSON.stringify(b)}`); R.ok(Math.abs(b.w - Math.min(100, 100 * w[0] / w[1])) < 1.1, `T18 ${JSON.stringify(mins)} ${b.key} bar ${b.w}`); });
  }
  await page.evaluate(() => RCLApp.setMins({ weeks: 4, lessons: 12, rated: 8 })); R.ok((await stateOf(page)) === "F-RICH", "T18 all minimums met gives F-RICH");
  await page.evaluate(() => RCLApp.setMins({ weeks: 4, lessons: 12, rated: 9 })); R.ok((await stateOf(page)) === "F-PARTIAL", "T18 ratings short gives F-PARTIAL");
  await page.evaluate(() => RCLApp.setMins(null));
  await ctx.close();
}

// ---------- T19 ----------
for (const [label, st, back, throttle] of [["desktop F-MIN", "F-MIN", "F-DEMO", 1], ["desktop R-EMPTY", "R-EMPTY", "R-DEMO", 1], ["4x CPU F-MIN", "F-MIN", "F-DEMO", 4], ["4x CPU R-EMPTY", "R-EMPTY", "R-DEMO", 4]]) {
  const init = () => { window.__lsw = 0; const sp = Storage.prototype, si = sp.setItem, ri = sp.removeItem, cl = sp.clear; sp.setItem = function (...a) { window.__lsw++; return si.apply(this, a); }; sp.removeItem = function (...a) { window.__lsw++; return ri.apply(this, a); }; sp.clear = function (...a) { window.__lsw++; return cl.apply(this, a); }; };
  const { ctx, page } = await open(browser, { w: 1280, init });
  await gotoState(page, st);
  const snap = () => page.evaluate(() => JSON.stringify([Object.keys(localStorage).sort().map(k => [k, localStorage.getItem(k)]), RCLApp.state()]));
  const before = await snap(); await page.evaluate(() => { window.__lsw = 0; });
  if (throttle > 1) { const cdp = await ctx.newCDPSession(page); await cdp.send("Emulation.setCPUThrottlingRate", { rate: throttle }); }
  const t0 = Date.now(); await page.click("[data-a=demo]"); await page.waitForFunction(s => (document.querySelector("[data-state]") || {}).dataset?.state === s, back); const ms = Date.now() - t0;
  R.ok(ms <= (throttle > 1 ? 3000 : 1000), `T19 ${label}: demo took ${ms} ms`); R.info(`${label}: demo ready in ${ms} ms`);
  const ribbon = await page.evaluate(() => { const r = document.querySelector(".synbanner.rb"); return r && r.offsetParent !== null && r.textContent.trim(); }); R.ok(ribbon === "SYNTHETIC", `T19 ${label}: ribbon ${ribbon}`);
  R.ok((await page.evaluate(() => window.__lsw)) === 0, `T19 ${label}: localStorage writes ${await page.evaluate(() => window.__lsw)}`);
  R.ok((await snap()) === before, `T19 ${label}: real data changed`);
  if (back === "F-DEMO") { const dm = await marksOf(page), dl = await legendOf(page); await page.evaluate(() => { RCLApp.clearDemo(); RCLApp.setVerdict("ADOPT"); RCLApp.useFixture("rich"); }); const rm = await marksOf(page), rl = await legendOf(page);
    R.ok(JSON.stringify(Object.keys(dm).sort()) === JSON.stringify(Object.keys(rm).sort()) && JSON.stringify([...dl].sort()) === JSON.stringify([...rl].sort()), `T19 ${label}: demo mark keys ${Object.keys(dm)} legend ${dl} differ from F-RICH ${Object.keys(rm)} ${rl}`); }
  else { await page.click("[data-a=democlear]"); R.ok((await stateOf(page)) === st && (await page.evaluate(() => !document.querySelector(".synbanner.rb"))), `T19 ${label}: Clear demo restores My data`); R.ok((await snap()) === before, `T19 ${label}: real data changed after clear`); }
  await ctx.close();
}
{ // Clear demo on F-DEMO restores the real view and writes nothing
  const { ctx, page } = await open(browser, { w: 390 });
  await gotoState(page, "F-MIN"); await page.click("[data-a=demo]"); await page.waitForSelector("[data-state=F-DEMO]");
  await page.click("[data-a=democlear]"); R.ok((await stateOf(page)) === "F-MIN" && (await page.evaluate(() => !document.querySelector(".synbanner.rb"))), "T19 Clear demo restores My data (F-MIN)");
  await page.click("[data-a=demo]"); R.ok((await stateOf(page)) === "F-DEMO" && (await page.evaluate(() => !document.querySelector("[data-a=src]"))), "T19 fix round (word budget): the My data / Demo switch is gone; Clear demo is the way back to My data");
  // exports are disabled while the demo is shown
  await page.click("[data-a=tab][data-v=setup]"); const dis = await page.evaluate(() => [...document.querySelectorAll('[data-a^="export"]')].map(b => b.disabled)); R.ok(dis.length > 0 && dis.every(Boolean), `T19 exports disabled while the demo is shown: ${dis}`);
  await ctx.close();
}

// ---------- T20 ----------
{
  const { ctx, page } = await open(browser, { w: 1280 });
  const tagOf = () => page.evaluate(() => { const t = document.querySelector(".vhead .tag"); return t ? t.textContent.trim() : ""; });
  const cardTag = id => page.evaluate(id => { const t = document.querySelector(`[data-chart=${id}] .tag`); return t ? t.textContent.trim() : ""; }, id);
  // fix round (23-09): ADOPT on the baseline product (usage, F6) is clamped to KEEP-EXPERIMENTAL, so the demo tag for ADOPT is "Experimental"; on real data every forecast card carries its own tag (usage always, ratings only for KEEP)
  for (const [v, tag] of [["ADOPT", "Experimental"], ["KEEP-EXPERIMENTAL", "Experimental"], ["DROP-FORECAST", "Illustration, model not validated"]]) {
    await page.evaluate(v => { RCLApp.clearDemo(); RCLApp.setVerdict(v); RCLApp.useFixture("min"); }, v); await page.click("[data-a=tab][data-v=fore]");
    await page.click("[data-a=demo]"); await page.waitForSelector("[data-state=F-DEMO]");
    const m = await marksOf(page); R.ok(["logged", "forecast", "range", "now", "eh", "es", "ex"].every(k => m[k]), `T20 demo ${v}: forecast marks drawn ${Object.keys(m)}`); R.ok((await tagOf()) === tag, `T20 demo ${v}: tag "${await tagOf()}" expected "${tag}"`);
    await page.evaluate(v => { RCLApp.clearDemo(); RCLApp.setVerdict(v); RCLApp.useFixture("rich"); }, v);
    const real = await marksOf(page), s = await stateOf(page), draws = !!(real.forecast && real.range);
    if (v === "DROP-FORECAST") R.ok(s === "F-HISTORY" && !draws, `T20 real ${v}: state ${s}, forecast drawn ${draws}`); else R.ok(s === "F-RICH" && draws, `T20 real ${v}: state ${s}, forecast drawn ${draws}`);
    R.ok((await tagOf()) === "" && (await cardTag("use")) === (v === "DROP-FORECAST" ? "" : "Experimental") && (await cardTag("seem")) === (v === "KEEP-EXPERIMENTAL" ? "Experimental" : ""), `T20 real ${v}: card tags use "${await cardTag("use")}", seem "${await cardTag("seem")}"`);
  }
  // per-target: usage allowed but ratings not allowed keeps chart B to the logged row only
  await page.evaluate(() => { RCLApp.setVerdict({ use: "ADOPT", imp: "DROP-FORECAST" }); RCLApp.useFixture("rich"); }); const m2 = await marksOf(page); R.ok(m2.forecast && m2.eh && (await page.evaluate(() => document.querySelectorAll('[data-chart=seem] [data-mark=eh]').length)) === 1, "T20 per-target verdict: chart B shows only the Logged row");
  await ctx.close();
}

// ---------- T21 ----------
{
  const { ctx, page } = await open(browser, { w: 1280 });
  for (const st of ["R-RICH", "R-DEMO", "F-RICH", "F-DEMO", "F-HISTORY"]) {
    await gotoState(page, st);
    const info = await page.evaluate(() => [...document.querySelectorAll("[data-chart]")].map(c => { const sv = [...c.querySelectorAll('svg[role="img"]')], btn = c.querySelector(".vz-tb"), tb = [...c.querySelectorAll("table")];
      const pct = svg => [...svg.querySelectorAll("text.val, text.segt")].map(t => t.textContent.trim());
      return { id: c.dataset.chart, nsvg: sv.length, aria: sv.map(s => s.getAttribute("aria-label")), desc: sv.map(s => s.querySelector("desc").textContent), title: sv.map(s => s.querySelector("title").textContent), btn: btn ? { exp: btn.getAttribute("aria-expanded"), ctl: btn.getAttribute("aria-controls"), lab: btn.getAttribute("aria-label") } : null, hidden: tb.map(t => t.closest("[hidden]") !== null), caps: tb.map(t => !!t.querySelector("caption")), scopes: tb.map(t => [...t.querySelectorAll("th")].every(h => h.getAttribute("scope"))),
        tables: tb.map(t => [...t.querySelectorAll("tr")].map(r => [...r.children].map(c => c.textContent.trim()))), drawn: sv.map(pct), dots: c.querySelectorAll('[data-mark=logged]:not(path)').length }; }));
    for (const c of info) {
      const t = `${st} [${c.id}]`;
      R.ok(c.nsvg >= 1 && c.aria.every(a => a && a.length > 20) && c.aria.every((a, i) => a === c.desc[i]), `${t}: T21 role img, aria-label, desc`); R.ok(c.aria.every(a => !/\d+\s*\/\s*\d+/.test(a)), `${t}: T21 aria has a ratio`);
      R.ok(c.btn && c.btn.exp === "false" && c.btn.ctl && c.btn.lab === "Show table" && c.hidden.every(Boolean), `${t}: T21 table toggle ${JSON.stringify(c.btn)}`); R.ok(c.caps.every(Boolean) && c.scopes.every(Boolean) && c.tables.length > 0, `${t}: T21 table captions and scopes`);
      const flat = c.tables.flat(2).join(" ");
      if (c.id === "levels") { const shares = c.tables[0].slice(1).map(r => r[2]); c.drawn[0].forEach((p, i) => R.ok(shares[i] === p, `${t}: T21 drawn ${p} vs table ${shares[i]}`)); R.ok(/^AI in lessons, last 8 weeks, \d+ lessons\. No AI \d+ percent\. Teacher only \d+\./.test(c.aria[0]), `${t}: T21 aria template ${c.aria[0].slice(0, 80)}`); }
      if (c.id === "subjects") { const shares = c.tables[0].slice(1).map(r => r[3]).filter(x => /%$/.test(x)); R.ok(JSON.stringify(c.drawn[0]) === JSON.stringify(shares), `${t}: T21 subject values ${c.drawn[0]} vs ${shares}`); }
      if (c.id === "seemed") { c.tables.forEach((tbl, k) => { const cells = tbl.slice(1).flat().join(" "); c.drawn[k].forEach(p => R.ok(cells.includes(p), `${t}: T21 drawn ${p} missing in table ${k}`)); }); }
      if (c.id === "seem") { const cells = c.tables[0].slice(1).flat().join(" "); c.drawn[0].forEach(p => R.ok(cells.includes(p), `${t}: T21 drawn ${p} missing in table`)); R.ok(/^How it (may )?seem(ed)?\. Impressions, not test scores\. Logged: \d+ percent helped, \d+ same, \d+ got in the way\./.test(c.aria[0]), `${t}: T21 aria template ${c.aria[0].slice(0, 90)}`); }
      if (c.id === "use") { const rows = c.tables[0].slice(1), nLogged = rows.filter(r => r[1]).length; R.ok(c.dots === nLogged, `${t}: T21 logged dots ${c.dots} vs table rows ${nLogged}`); const end = rows[rows.length - 1]; if (st !== "F-HISTORY") R.ok(c.drawn[0].includes(end[2]) && /^AI use\. Logged: \d+ weeks, latest \d+ percent\. If recent weeks continue, recent average of the last 6 weeks: \d+ percent over the next 4 weeks, likely range \d+ to \d+; \d+ percent in weeks 5 to 8, likely range \d+ to \d+ percent\. Now is the last logged week\./.test(c.aria[0]), `${t}: T21 end label ${c.drawn[0]} vs ${end} / aria ${c.aria[0].slice(0, 120)}`); else R.ok(/^AI use\. Logged: \d+ weeks, latest \d+ percent\. No forecast\. Logged data only\. Now is the last logged week\./.test(c.aria[0]), `${t}: T21 history aria ${c.aria[0]}`); if (st === "F-DEMO") R.ok(/Made-up demo data\.$/.test(c.aria[0]), `${t}: T21 demo aria suffix`); }
    }
    // the table toggles open
    const first = await page.$("[data-chart] .vz-tb"); if (first) { await first.click(); const open_ = await page.evaluate(() => { const c = document.querySelector("[data-chart] .vz-tb"); const t = document.getElementById(c.getAttribute("aria-controls")); return { exp: c.getAttribute("aria-expanded"), vis: !t.hidden && t.getBoundingClientRect().height > 20 }; }); R.ok(open_.exp === "true" && open_.vis, `${st}: T21 table toggle opens ${JSON.stringify(open_)}`); await page.evaluate(() => { for (const k of Object.keys(RCLApp.v6.vz)) RCLApp.v6.vz[k] = false; }); }
  }
  await ctx.close();
}

// ---------- T22 ----------
{
  const { ctx, page } = await open(browser, { w: 390 });
  await gotoState(page, "R-RICH");
  const hits = await page.evaluate(() => [...document.querySelectorAll('[data-chart="levels"] .vz-hit, [data-chart="subjects"] .vz-hit, [data-chart="seemed"] .vz-hit')].map(h => h.getBoundingClientRect().height));
  R.ok(hits.length >= 10 && hits.every(h => h >= 43.5), `T22 every row hit target is at least 44 px high: ${hits.map(h => h.toFixed(0))}`);
  const btns = await page.evaluate(() => [...document.querySelectorAll(".vz-tb, .vz-info summary")].map(b => { const r = b.getBoundingClientRect(); return [r.width, r.height]; })); R.ok(btns.every(b => b[0] >= 43.5 && b[1] >= 43.5), `T22 buttons at least 44 px ${JSON.stringify(btns)}`);
  await page.focus('[data-chart="levels"] .vz-hit'); await page.keyboard.press("ArrowDown");
  const f1 = await page.evaluate(() => ({ lab: document.activeElement.getAttribute("aria-label"), tip: document.getElementById("vzTip")?.textContent, live: document.getElementById("vzTip")?.getAttribute("aria-live"), sw: getComputedStyle(document.activeElement).strokeWidth, st: getComputedStyle(document.activeElement).stroke }));
  R.ok(/^Teacher only/.test(f1.lab) && f1.tip === f1.lab && f1.live === "polite", `T22 ArrowDown moves to the next row and announces it ${JSON.stringify(f1)}`); R.ok(parseFloat(f1.sw) >= 3, `T22 focus ring on the row ${f1.sw} ${f1.st}`);
  await page.keyboard.press("Escape"); R.ok(await page.evaluate(() => document.getElementById("vzTip").hidden), "T22 Escape clears the chip");
  await page.keyboard.press("Enter"); R.ok(await page.evaluate(() => !document.getElementById("vzTip").hidden && document.getElementById("vzTip").textContent.startsWith("Teacher only")), "T22 Enter pins the value chip");
  await page.keyboard.press("ArrowUp"); R.ok(await page.evaluate(() => /^No AI/.test(document.activeElement.getAttribute("aria-label"))), "T22 ArrowUp moves back");
  await page.click('[data-chart="subjects"] .vz-hit'); R.ok(await page.evaluate(() => /Arts|ELA|Science|Social|World/.test(document.getElementById("vzTip").textContent)), "T22 tap on a row pins its value");
  // focus ring on buttons
  await page.focus(".vz-tb"); await page.keyboard.press("Shift+Tab"); await page.keyboard.press("Tab"); const ring = await page.evaluate(() => { const c = getComputedStyle(document.activeElement); return [c.outlineWidth, c.outlineStyle]; }); R.ok(parseFloat(ring[0]) >= 2 && ring[1] !== "none", `T22 button focus ring ${ring}`);
  // reading order: tabbable elements go top to bottom at 390 px
  for (const st of ["R-RICH", "F-RICH", "F-MIN", "F-DEMO"]) { await gotoState(page, st); const ys = await page.evaluate(() => [...document.querySelector("[data-state]").querySelectorAll('button, select, summary, [tabindex="0"], a[href]')].filter(e => e.offsetParent !== null || e instanceof SVGElement).map(e => e.getBoundingClientRect().top + window.scrollY)); let bad = 0; for (let i = 1; i < ys.length; i++) if (ys[i] < ys[i - 1] - 30) bad++; R.ok(bad === 0, `T22 ${st}: tab order follows reading order (${bad} backwards steps)`); }
  await ctx.close();
}

// ---------- T23 ----------
{
  const per = {};
  for (const th of THEMES) {
    const { ctx, page, errs, net } = await open(browser, { w: 390, dark: th === "dark" }); per[th] = {};
    for (const st of Object.keys(STATES)) { await gotoState(page, st); per[th][st] = { marks: await marksOf(page), legend: (await legendOf(page)).sort(), words: (await wordCount(page)).count }; }
    R.ok(errs.length === 0, `T23 ${th}: console errors ${errs.join("|")}`); R.ok(net.length === 0, `T23 ${th}: network requests ${net.join("|")}`);
    await ctx.close();
  }
  for (const st of Object.keys(STATES)) R.ok(JSON.stringify(per.light[st]) === JSON.stringify(per.dark[st]), `T23 ${st}: light and dark differ ${JSON.stringify(per.light[st])} vs ${JSON.stringify(per.dark[st])}`);
}
await browser.close();
process.exit(R.done() ? 1 : 0);
