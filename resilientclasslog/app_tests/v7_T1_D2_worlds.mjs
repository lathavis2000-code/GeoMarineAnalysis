// T1 piece (D, part 2): how clearly does each world show in the logged series, by classroom count and seed? (calibration of docs/31 T1/T2, thresholds +/-0.15 rising/falling, |d| < 0.08 flat)
import * as L from "./v7_T1_lib.mjs";
const b = await L.chromium.launch(); const { page: p, errs, ctx } = await L.open(b, { time: "2026-06-10T09:00:00" });
const rows = {};
for (const N of [1, 5, 20, 100]) for (const wd of ["rising", "flat", "falling"]) {
  const v = [];
  for (let sd = 1; sd <= 20; sd++) {
    await p.evaluate(a => RCLApp.demo.generate({ classrooms: a[0], weeks: 40, seed: a[1], world: a[2] }), [N, sd, wd]);
    const ents = await p.evaluate(() => RCLApp.demo.get().entries.map(e => ({ date: e.date, cname: e.cname, band: e.band, subject: e.subject, use: e.use, int: e.int, comp: e.comp })));
    const o = L.oracleFore(ents, null); const lg = o.logged.map(x => x.share); const m = a => a.reduce((x, y) => x + y, 0) / a.length;
    const d = lg.length >= 8 ? m(lg.slice(-4)) - m(lg.slice(0, 4)) : null; const tr = o.usageOk ? o.trend : null;
    v.push({ sd, d, d8: tr ? tr.h8.band[1] - o.h8[1] : null, d4: tr ? tr.h4.band[1] - o.h4[1] : null });
  }
  rows[`${N}/${wd}`] = v;
  const ds = v.map(x => x.d), ok = wd === "rising" ? v.filter(x => x.d >= 0.15).length : wd === "falling" ? v.filter(x => x.d <= -0.15).length : v.filter(x => Math.abs(x.d) < 0.08).length;
  const worst = wd === "rising" ? v.reduce((a, x) => x.d < a.d ? x : a) : wd === "falling" ? v.reduce((a, x) => x.d > a.d ? x : a) : v.reduce((a, x) => Math.abs(x.d) > Math.abs(a.d) ? x : a);
  const ok8 = wd === "rising" ? v.filter(x => x.d8 >= 0.05).length : wd === "falling" ? v.filter(x => x.d8 <= -0.05).length : v.filter(x => Math.abs(x.d4) < 0.06).length;
  console.log(`N=${N} ${wd}: logged diff min ${Math.min(...ds).toFixed(3)} max ${Math.max(...ds).toFixed(3)}; meets design threshold in ${ok}/20 seeds (worst seed ${worst.sd}: ${worst.d.toFixed(3)}); trend-vs-average threshold met in ${ok8}/20`);
}
await b.close();
