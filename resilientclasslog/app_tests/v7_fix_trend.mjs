// v7 fix log 34 (T1-D1): the Trend view band is never narrower than the registered Recent-average band for the same block, q50 stays inside [0.02, 0.98],
// and rising / falling / flat worlds still slope. Real data (saturating runs, loaded as if logged) and demos (seeds 1..20, sizes 1,5,20,100).
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
let pass = 0, fail = 0; const ok = (c, m) => { if (c) pass++; else { fail++; console.log("FAIL:", m); } };
const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage();
const errs = []; p.on("pageerror", e => errs.push(String(e))); p.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
await p.goto(APP); await p.waitForFunction(() => window.RCLApp);
const sleep = ms => p.waitForTimeout(ms);
const at = (sel, a) => p.evaluate(([s, a]) => { const e = document.querySelector(s); return e ? e.getAttribute(a) : null; }, [sel, a]);
function mk(counts, per = 4) {            // counts[w] student-AI lessons of `per` in week w; Monday 2026-03-02 + 7w, lessons Mon..
  const ents = []; counts.forEach((k, w) => { for (let j = 0; j < per; j++) { const d = new Date(Date.UTC(2026, 2, 2 + 7 * w + j)); const date = d.toISOString().slice(0, 10); const stu = j < k;
    ents.push({ id: `fx${w}x${j}`, date, sid: 1, classId: "c1", cname: "Fix", band: "6-8", subject: "Science", use: stu ? "students" : "none", t: [], s: stu ? ["explain"] : [], mins: null, comp: stu ? "helped" : null, flag: "none", note: "", ts: 1, task: null, arr: [], amode: null, resolved: "", tp: "", int: stu ? "little" : null, res: null, rb: null }); } }); return ents; }
async function read(ents, today) {
  await p.evaluate(([e, t]) => { RCLApp.demo && 0; RCLApp.loadMine({ entries: e }); RCLApp.setToday(t); }, [ents, today]);
  await p.click("[data-a=tab][data-v=fore]"); await sleep(80);
  const g = async () => ({ f4: ((await at("[data-fc4]", "data-fc4")) || "").split(",").map(Number), f8: ((await at("[data-fc8]", "data-fc8")) || "").split(",").map(Number) });
  const avg = await g(); const has = await p.$("[data-a=trend]"); let tr = null;
  if (has) { await p.click("[data-a=trend]"); await sleep(60); tr = await g(); await p.click("[data-a=trend]"); await sleep(40); }
  return { avg, tr };
}
const wdt = a => a[2] - a[0];
const runs = { "rising 0..3": [0, 0, 0, 1, 1, 1, 2, 2, 2, 3, 3, 3], "rising to 4": [0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 4], "falling": [3, 3, 3, 2, 2, 2, 1, 1, 1, 0, 0, 0], "falling from 4": [4, 4, 4, 3, 3, 2, 2, 1, 1, 0, 0, 0], "flat": [2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2, 2], "flat noisy": [1, 3, 2, 2, 1, 3, 2, 2, 1, 3, 2, 2], "all AI": Array(12).fill(4), "no AI at end": [2, 2, 2, 1, 1, 1, 0, 0, 0, 0, 0, 0] };
for (const [name, c] of Object.entries(runs)) {
  const r = await read(mk(c), "2026-05-20");      // last lesson week starts 2026-05-18
  if (!r.tr) { console.log(name, "no trend toggle (", JSON.stringify(r.avg), ")"); ok(false, name + " trend toggle present"); continue; }
  const t = r.tr.f4, a = r.avg.f4;
  console.log(`${name}: avg q ${a.map(x => x.toFixed(3))} w ${wdt(a).toFixed(3)} | trend q ${t.map(x => x.toFixed(3))} w ${wdt(t).toFixed(3)}`);
  ok(wdt(t) >= 0.9 * wdt(a) - 1e-9, `${name}: trend width ${wdt(t)} >= 0.9 x ${wdt(a)}`);
  ok(t[1] >= 0.02 - 1e-9 && t[1] <= 0.98 + 1e-9, `${name}: q50 ${t[1]} inside [0.02, 0.98]`);
  ok(t[0] <= t[1] + 1e-12 && t[1] <= t[2] + 1e-12 && t[0] >= 0 && t[2] <= 1, `${name}: ordered and inside [0, 1]`);
  if (r.tr.f8.length === 3 && r.avg.f8.length === 3) ok(wdt(r.tr.f8) >= 0.9 * wdt(r.avg.f8), `${name}: h8 width`);
}
// slope signs on the real runs
{ const up = await read(mk(runs["rising 0..3"]), "2026-05-20"), dn = await read(mk(runs["falling"]), "2026-05-20"), fl = await read(mk(runs["flat"]), "2026-05-20");
  ok(up.tr.f4[1] > up.avg.f4[1] + 0.05, `rising: trend q50 ${up.tr.f4[1]} above average ${up.avg.f4[1]}`);
  ok(dn.tr.f4[1] < dn.avg.f4[1] - 0.05, `falling: trend q50 ${dn.tr.f4[1]} below average ${dn.avg.f4[1]}`);
  ok(Math.abs(fl.tr.f4[1] - fl.avg.f4[1]) < 0.06, `flat: trend q50 ${fl.tr.f4[1]} near average ${fl.avg.f4[1]}`); }
// demos
let minRatio = 9;
for (const N of [1, 5, 20, 100]) for (const wd of ["rising", "flat", "falling"]) {
  let n = 0, bad = 0, wrongSlope = 0, minW = 9; const slopes = [];
  for (let sd = 1; sd <= 20; sd++) {
    await p.evaluate(a => RCLApp.demo.generate({ classrooms: a[0], weeks: 40, seed: a[1], world: a[2] }), [N, sd, wd]);
    await p.click("[data-a=tab][data-v=fore]"); await sleep(30);
    const avg4 = ((await at("[data-fc4]", "data-fc4")) || "").split(",").map(Number), avg8 = ((await at("[data-fc8]", "data-fc8")) || "").split(",").map(Number);
    if (!await p.$("[data-a=trend]")) continue;
    await p.click("[data-a=trend]"); await sleep(30);
    const t4 = ((await at("[data-fc4]", "data-fc4")) || "").split(",").map(Number), t8 = ((await at("[data-fc8]", "data-fc8")) || "").split(",").map(Number);
    await p.click("[data-a=trend]");
    n++; minRatio = Math.min(minRatio, wdt(t4) / wdt(avg4)); minW = Math.min(minW, wdt(t4) / wdt(avg4));
    if (wdt(t4) < 0.9 * wdt(avg4) - 1e-9 || (t8.length === 3 && !isNaN(t8[0]) && wdt(t8) < 0.9 * wdt(avg8) - 1e-9) || t4[1] < 0.02 - 1e-9 || t4[1] > 0.98 + 1e-9) bad++;
    const s = t8[1] - avg8[1]; slopes.push(s);
    if (wd === "rising" && !(s > 0)) wrongSlope++; if (wd === "falling" && !(s < 0)) wrongSlope++;
  }
  console.log(`demo N=${N} ${wd}: ${n} seeds with a trend toggle, min width ratio ${minW.toFixed(2)}, band failures ${bad}, wrong slope sign ${wrongSlope}, h8 trend-avg range ${Math.min(...slopes).toFixed(3)}..${Math.max(...slopes).toFixed(3)}`);
  ok(bad === 0, `demo ${N} ${wd}: band rule`); ok(wrongSlope === 0, `demo ${N} ${wd}: slope sign`);
}
ok(errs.length === 0, "no console errors " + errs.join("|"));
console.log(`trend fix: ${pass} passed, ${fail} failed`); await b.close(); process.exit(fail ? 1 : 0);
