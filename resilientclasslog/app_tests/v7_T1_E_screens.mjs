// T1 piece (E): screens at 390 and 1280 px, light and dark. Independent visible-word counts, overflow, tap targets, theme, screenshots (all are opened and reviewed by the tester).
import * as L from "./v7_T1_lib.mjs";
const { check } = L; import fs from "fs";
const b = await L.chromium.launch();
const results = {}; const shots = [];
const STATES = {
  "R-RICH": async p => { await p.evaluate(() => { RCLApp.loadMine("rich"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); }); await L.tab(p, "resil"); },
  "R-EMPTY": async p => { await L.tab(p, "resil"); },
  "R-DEMO": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "resil"); },
  "F-RICH": async p => { await p.evaluate(() => { RCLApp.loadMine("rich"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); }); await L.tab(p, "fore"); },
  "F-RICH-trend": async p => { await STATES["F-RICH"](p); await p.click("[data-a=trend]"); },
  "F-PARTIAL": async p => { await p.evaluate(() => { RCLApp.loadMine("partial"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); }); await L.tab(p, "fore"); },
  "F-MIN": async p => { await p.evaluate(() => { RCLApp.loadMine("min"); const m = RCLApp.state().entries.map(e => e.date).sort(); RCLApp.setToday(m[m.length - 1]); }); await L.tab(p, "fore"); },
  "F-EMPTY": async p => { await L.tab(p, "fore"); },
  "F-DEMO": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "fore"); },
  "F-DEMO-trend": async p => { await STATES["F-DEMO"](p); await p.click("[data-a=trend]"); },
  "F-DEMO-400": async p => { await demo(p, 400, 24, 400, "rising"); await L.tab(p, "fore"); },
  "F-DEMO-1": async p => { await demo(p, 1, 12, 1, "falling"); await L.tab(p, "fore"); },
  "LOG-mine": async p => { await L.addClass(p, "Period 2 Chemistry", "9-12", "Science"); await L.addClass(p, "Art 7", "6-8", "Arts"); await L.tab(p, "log"); await p.click("[data-a=class]"); await p.click("[data-a=use][data-v=students]"); },
  "LOG-demo": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "log"); },
  "HISTORY-demo": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "history"); },
  "INSIGHTS-demo": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "insights"); },
  "SETUP-demo": async p => { await demo(p, 6, 40, 7050, "rising"); await L.tab(p, "setup"); },
  "SETUP-mine": async p => { await L.tab(p, "setup"); }
};
async function demo(p, c, w, s, wd) { await L.tab(p, "setup"); await p.fill("#demoForm input[name=classrooms]", String(c)); await p.fill("#demoForm input[name=weeks]", String(w)); await p.fill("#demoForm input[name=seed]", String(s)); await p.check(`#demoForm input[name=world][value=${wd}]`); await p.click("[data-a=demogen]"); await L.idle(p); await p.waitForTimeout(100); }
const SHOT_SET = new Set(["R-DEMO", "F-DEMO", "F-DEMO-trend", "R-RICH", "F-RICH", "F-RICH-trend", "F-PARTIAL", "F-MIN", "R-EMPTY", "LOG-mine", "LOG-demo", "HISTORY-demo", "INSIGHTS-demo", "SETUP-demo", "F-DEMO-400"]);
for (const [w, dark] of [[390, false], [390, true], [1280, false], [1280, true]]) {
  for (const [name, fn] of Object.entries(STATES)) {
    const { page: p, errs, net, ctx } = await L.open(b, { w, dark, time: "2026-06-10T09:00:00" });
    await fn(p); await p.waitForTimeout(120);
    const tag = `${name} ${w}${dark ? "d" : "l"}`; const root = await p.evaluate(() => { const r = document.querySelector("[data-state]"); return r ? r.dataset.state : null; });
    const wc = await L.countWords(p);
    const screen = await p.evaluate(() => document.body.innerText.split(/\s+/).filter(x => /\p{L}/u.test(x)).length);
    const ov = await p.evaluate(() => ({ sw: document.documentElement.scrollWidth, iw: window.innerWidth, bsw: document.body.scrollWidth }));
    const small = await p.evaluate(() => [...document.querySelectorAll("button, [data-a], summary, select, input")].filter(e => { const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return r.width > 0 && r.height > 0 && cs.visibility !== "hidden" && e.type !== "radio" && (r.height < 44 || r.width < 44) && !e.closest(".vz-hit") && e.tagName !== "SPAN"; }).map(e => (e.getAttribute("data-a") || e.tagName) + ":" + (e.textContent || e.getAttribute("aria-label") || "").trim().slice(0, 18) + " " + Math.round(e.getBoundingClientRect().width) + "x" + Math.round(e.getBoundingClientRect().height)));
    const bg = await p.evaluate(() => getComputedStyle(document.body).backgroundColor); const lum = (bg.match(/\d+/g) || [0, 0, 0]).slice(0, 3).map(Number).reduce((a, c) => a + c, 0) / 3;
    results[tag] = { state: root, words: wc ? wc.count : null, screenWords: screen, overflowX: ov.sw > ov.iw + 1, small, bg };
    check(`E ${tag} no horizontal scroll`, ov.sw <= ov.iw + 1, `scrollWidth ${ov.sw} > ${ov.iw}`);
    check(`E ${tag} theme applied`, dark ? lum < 90 : lum > 160, `body background ${bg}`);
    check(`E ${tag} no console errors`, errs.length === 0, errs.join("|")); check(`E ${tag} no network`, net.length === 0, net.join("|"));
    if (SHOT_SET.has(name)) { const f = `${L.SHOTS}/E_${name}_${w}${dark ? "_dark" : "_light"}.png`; await p.screenshot({ path: f, fullPage: true }); shots.push(f); }
    await ctx.close();
  }
}
console.log("\nWORDS (independent counter inside [data-state]; whole-screen count incl. banner and tab bar):");
for (const name of Object.keys(STATES)) console.log(name.padEnd(14), ["390l", "390d", "1280l", "1280d"].map(k => { const r = results[`${name} ${k}`]; return `${k}: ${r.words}/${r.screenWords}${r.state ? "" : "(no state)"}`; }).join("  "));
console.log("\nSMALL TAP TARGETS (<44px) per state at 390 light:"); for (const name of Object.keys(STATES)) { const r = results[`${name} 390l`]; if (r.small.length) console.log(name.padEnd(14), [...new Set(r.small)].slice(0, 8).join(" | ")); }
console.log("\nOVERFLOW:", Object.entries(results).filter(([k, v]) => v.overflowX).map(([k]) => k).join(", ") || "none");
fs.writeFileSync(`${L.SHOTS}/E_results.json`, JSON.stringify(results, null, 1));
// reachability of the "demo too small" states
{
  const { page: p, ctx } = await L.open(b, { time: "2026-06-10T09:00:00" }); const seen = {};
  for (let sd = 1; sd <= 40; sd++) for (const wd of ["flat", "falling", "rising"]) {
    await p.evaluate(a => RCLApp.demo.generate({ classrooms: 1, weeks: 12, seed: a[0], world: a[1] }), [sd, wd]); await L.tab(p, "fore"); const f = await p.evaluate(() => document.querySelector("[data-state]").dataset.state); await L.tab(p, "resil"); const r = await p.evaluate(() => document.querySelector("[data-state]").dataset.state); const k = `${f}/${r}`; seen[k] = (seen[k] || 0) + 1;
  }
  console.log("1 classroom x 12 weeks, 40 seeds x 3 worlds -> Forecast/Resilience states:", JSON.stringify(seen)); await ctx.close();
}
await b.close(); L.summary("E Screens");
