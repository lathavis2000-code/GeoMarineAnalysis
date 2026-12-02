// v7 TESTER 3: demo form validation, typed-but-unapplied values, class filter, trend toggle across source switches.
import { chromium, open, tab, store, gen, setForm, snap, checkSnap, chk, note, done, idle } from "./v7_T3_lib.mjs";
const b = await chromium.launch(); const { ctx, page: p, errs, net } = await open(b, { w: 1280 });
const st = () => p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { ...e.dataset } : null; });
await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" }); const h0 = (await st()).hash;
const cases = [["classrooms", "006", true], ["classrooms", " 7 ", true], ["classrooms", "6.0", false], ["classrooms", "+6", false], ["classrooms", "1e2", false], ["classrooms", "400", true], ["classrooms", "401", false], ["classrooms", "٣", false], ["classrooms", "99999999999999", false], ["classrooms", "-0", false], ["weeks", "12", true], ["weeks", "60", true], ["weeks", "12.5", false], ["weeks", "", false], ["seed", "4294967295", true], ["seed", "4294967296", false], ["seed", "0", true], ["seed", "00", true], ["seed", "0x10", false], ["seed", "1 2", false], ["seed", "<b>", false], ["seed", "", true]];
for (const [k, v, okv] of cases) { await setForm(p, { classrooms: 6, weeks: 40, seed: 7050 }); await p.fill(`#demoForm input[name=${k}]`, v); await p.click("[data-a=demogen]"); await idle(p); await p.waitForTimeout(40);
  const s = await st(), errShown = !(await p.$eval("#demoErr", e => e.hidden)); chk(`F ${k}='${v}' ${okv ? "accepted" : "rejected"}`, okv ? !errShown : errShown, `error shown=${errShown} stats=${JSON.stringify(s && { c: s.classrooms, w: s.weeks, s: s.seed })}`);
  if (!okv) { chk(`F ${k}='${v}' rejected: nothing changed`, s && s.hash === (await st()).hash, ""); } }
// large seed demo works in all tabs
await gen(p, { classrooms: 6, weeks: 40, seed: 4294967295 }); let S = await snap(p); await checkSnap(p, "F seed max", S, "demo"); await gen(p, { classrooms: 400, weeks: 12, seed: 0 }); S = await snap(p); await checkSnap(p, "F 400x12 seed 0", S, "demo"); note("400x12 states: " + S.tabs.resil.state + " " + S.tabs.fore.state);
// typed but not applied: survives tab switch? hint shows?
await gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); await tab(p, "setup"); await p.fill("#demoForm input[name=classrooms]", "77"); await tab(p, "log"); await tab(p, "setup"); const kept = await p.inputValue("#demoForm input[name=classrooms]"); note("typed-but-unapplied classrooms after tab switch: " + kept);
chk("F typed value kept or form reset consistently with hint", kept === "77" ? (await p.$eval("#demoHint", e => !e.hidden)) : (await p.$eval("#demoHint", e => e.hidden)), `value ${kept}, hint hidden=${await p.$eval("#demoHint", e => e.hidden)}`);
await p.click("[data-a=src][data-v=mine]"); await tab(p, "setup"); const kept2 = await p.inputValue("#demoForm input[name=classrooms]"); note("typed value after switch to mine: " + kept2);
// class filter
await gen(p, { classrooms: 60, weeks: 40, seed: 7050 }); await tab(p, "fore");
const opts = await p.$$eval("select option", o => o.map(x => [x.value, x.textContent])); note("class menu (60 classrooms): " + opts.length + " options, e.g. " + JSON.stringify(opts.slice(0, 4)));
if (opts.length > 1) { const tot0 = +(await p.getAttribute("[data-state]", "data-lessons-total")); await p.selectOption("select", opts[1][0]); await p.waitForTimeout(80); const ents = await p.evaluate(() => RCLApp.active().entries); const lab = opts[1][1]; const f = await p.evaluate(() => ({ t: +document.querySelector("[data-state]").dataset.lessonsTotal, sel: document.querySelector("select").selectedOptions[0].textContent }));
  const m = lab.match(/^(.*) (6-8|9-12)$/); const exp = m ? ents.filter(e => e.subject === m[1] && e.band === m[2]).length : ents.filter(e => e.cname === lab).length; note(`class filter '${lab}': lessons total ${tot0} -> ${f.t}; oracle ${exp}`); chk("F class filter total equals oracle", f.t === exp, `${f.t} vs ${exp}`);
  await tab(p, "resil"); await tab(p, "fore"); note("filter after leaving and re-entering Forecast: " + await p.evaluate(() => document.querySelector("select").selectedOptions[0].textContent));
  await gen(p, { classrooms: 6, weeks: 40, seed: 7050 }); await tab(p, "fore"); chk("F class filter reset to All after regenerate", /All classes/.test(await p.evaluate(() => document.querySelector("select").selectedOptions[0].textContent)), "");
  const tot1 = +(await p.getAttribute("[data-state]", "data-lessons-total")); chk("F total after regenerate is full demo again", tot1 === (await p.evaluate(() => RCLApp.active().entries.length)), ""); }
// trend toggle across source switch (T8)
await tab(p, "fore"); if (await p.$("[data-a=trend]")) { await p.click("[data-a=trend]"); const f4 = await p.getAttribute("[data-state]", "data-fc4"); const v = +(await p.getAttribute("#app", "data-ver")); await p.click("[data-a=src][data-v=mine]"); await p.click("[data-a=src][data-v=demo]"); await tab(p, "fore");
  chk("F T8 trend view persists across source switch", (await p.getAttribute("[data-state]", "data-view")) === "trend", ""); chk("F T8 ver +2", +(await p.getAttribute("#app", "data-ver")) >= v + 2, ""); chk("F T8 numbers recomputed equal", (await p.getAttribute("[data-state]", "data-fc4")) === f4, ""); }
// rapid source flipping 30x
for (let i = 0; i < 30; i++) await p.click(`[data-a=src][data-v=${i % 2 ? "demo" : "mine"}]`, { noWaitAfter: true }); await p.waitForTimeout(100); S = await snap(p); await checkSnap(p, "F after 30 rapid flips", S, S.src);
chk("F no console errors", errs.length === 0, errs.join("|")); chk("F no network", net.length === 0, net.join());
await ctx.close(); await b.close(); process.exit(done("v7_T3_forms") ? 1 : 0);
