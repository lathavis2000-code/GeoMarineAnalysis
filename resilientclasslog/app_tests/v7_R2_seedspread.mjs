// v7 round 2 (complaint 4): seed-level school factors. For seeds 1..30 and sizes 1,5,20,100,400 (world rising, 40 weeks) read the real Resilience screen
// (headline 'AI in N of 10 lessons', subject bars, 'All' effect bar) and report the spread across seeds; also the Trend view slope per world, and that size/weeks/world still change the numbers.
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
const b = await chromium.launch(); const p = await (await b.newContext({ viewport: { width: 1280, height: 900 } })).newPage();
const errs = []; p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
await p.goto(APP); await p.waitForFunction(() => window.RCLApp);
let fails = 0; const ck = (ok, msg) => { if (!ok) { fails++; console.log("FAIL", msg); } };
const SEEDS = 30, SIZES = [1, 5, 20, 100, 400];
const read = async (N, W, sd, wd) => {
  await p.evaluate(([N, W, sd, wd]) => { RCLApp.demo.generate({ classrooms: N, weeks: W, seed: sd, world: wd }); }, [N, W, sd, wd]);
  await p.evaluate(() => document.querySelector("[data-a=tab][data-v=resil]").click());
  return p.evaluate(() => {
    const t = document.getElementById("app").innerText, m = t.match(/AI in (\d+) of 10 lessons/);
    const bars = [...document.querySelectorAll("[data-chart=subjects] [data-tip]")].map(e => e.getAttribute("data-tip"));
    const eff = [...document.querySelectorAll("[data-chart=seemed] [data-tip]")].map(e => e.getAttribute("data-tip")).find(x => /^All/.test(x)) || "";
    return { head: m ? +m[1] : (/No AI in lessons/.test(t) ? 0 : null), subj: bars, eff };
  });
};
const spread = {}, subjSpread = {}, effSpread = {};
for (const N of SIZES) {
  const heads = [], helped = [], heavy = [];
  const subj = {};
  for (let sd = 1; sd <= SEEDS; sd++) {
    const r = await read(N, 40, sd, "rising"); heads.push(r.head);
    const h = r.eff.match(/(\d+)% helped/); helped.push(h ? +h[1] : null);
    r.subj.forEach(s => { const m = s.match(/^(.*?) (\d+)%/); if (m) (subj[m[1]] = subj[m[1]] || []).push(+m[2]); });
  }
  const mn = Math.min(...heads), mx = Math.max(...heads), hv = helped.filter(x => x != null);
  const sdist = Object.fromEntries(Object.entries(subj).filter(([k, v]) => v.length >= 10).map(([k, v]) => [k, Math.max(...v) - Math.min(...v)]));
  console.log(`N=${N}: headline across seeds ${mn}..${mx} of 10 (distinct ${new Set(heads).size}); helped% ${Math.min(...hv)}..${Math.max(...hv)}; subject-bar range (points) ${JSON.stringify(sdist)}`);
  ck(mx - mn >= 3, `N=${N}: headline spread ${mx - mn} < 3 lessons of ten`);
  ck(Math.max(...hv) - Math.min(...hv) >= 8, `N=${N}: effect bar spread < 8 points`);
  if (N > 1) ck(Object.values(sdist).some(v => v >= 15), `N=${N}: no subject bar differs by 15 points across seeds`);
}
// size / weeks / world still change the numbers (same seed)
const a = await read(20, 40, 7, "rising"), a2 = await read(400, 40, 7, "rising"), a3 = await read(20, 12, 7, "rising"), a4 = await read(20, 40, 7, "falling"), a5 = await read(20, 40, 8, "rising");
console.log("seed 7 N=20 W=40:", a.head, a.eff, "| N=400:", a2.head, a2.eff, "| W=12:", a3.head, a3.eff, "| falling:", a4.head, a4.eff, "| seed 8:", a5.head, a5.eff);
ck(a.eff !== a4.eff && a.head !== a4.head, "world changes the numbers");
ck(a.eff !== a2.eff && a.eff !== a3.eff && a.eff !== a5.eff, "classrooms, weeks and seed change the numbers");
// Trend view slopes with the world, seeds 1..30, sizes 5 and 100
for (const N of [5, 100]) for (const [wd, sgn] of [["rising", 1], ["falling", -1]]) {
  let bad = 0;
  for (let sd = 1; sd <= SEEDS; sd++) {
    await p.evaluate(([N, sd, wd]) => { RCLApp.demo.generate({ classrooms: N, weeks: 40, seed: sd, world: wd }); }, [N, sd, wd]);
    await p.evaluate(() => document.querySelector("[data-a=tab][data-v=fore]").click());
    if (!(await p.locator("[data-a=trend]").count())) { bad++; continue; }
    await p.evaluate(() => { if (document.querySelector("[data-a=trend]").getAttribute("aria-pressed") !== "true") document.querySelector("[data-a=trend]").click(); });
    const d = await p.evaluate(() => { const r = document.querySelector("[data-state][data-fc8]"); const q = s => s.split(",").map(Number)[1]; return r ? q(r.getAttribute("data-fc8")) - q(r.getAttribute("data-fc4")) : null; });
    if (d == null || d * sgn < 0.01) bad++;
    await p.evaluate(() => { const c = document.querySelector("[data-a=trend]"); if (c && c.getAttribute("aria-pressed") === "true") c.click(); });
  }
  console.log(`Trend view ${wd} N=${N}: ${SEEDS - bad}/${SEEDS} slope with the world (weeks 5-8 vs 1-4)`); ck(bad === 0, `Trend slope ${wd} N=${N}`);
}
console.log("errs", errs.length, "fails", fails); await b.close(); process.exit(fails || errs.length ? 1 : 0);
