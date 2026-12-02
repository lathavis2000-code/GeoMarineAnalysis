// Verifier step 2: Setup demo matrix. For each setting, what do all tabs and both Forecast views show?
import * as L from "./v7_V_lib.mjs";
import fs from "fs";
const b = await L.chromium.launch();
const { page: p, errs, net } = await L.open(b, { time: "2026-12-02T10:00:00" });
const settings = [
  { n: 20, w: 40, seed: 7, world: "rising", shot: 1 }, { n: 200, w: 40, seed: 7, world: "rising", shot: 1 }, { n: 400, w: 40, seed: 7, world: "rising", shot: 1 },
  { n: 200, w: 40, seed: 8, world: "rising" }, { n: 200, w: 40, seed: 99, world: "rising" }, { n: 200, w: 40, seed: 400, world: "rising" },
  { n: 200, w: 12, seed: 7, world: "rising" }, { n: 200, w: 24, seed: 7, world: "rising" }, { n: 200, w: 60, seed: 7, world: "rising" },
  { n: 200, w: 40, seed: 7, world: "flat", shot: 1 }, { n: 200, w: 40, seed: 7, world: "falling", shot: 1 },
  { n: 20, w: 40, seed: 7, world: "flat" }, { n: 20, w: 40, seed: 7, world: "falling" },
  { n: 1, w: 40, seed: 7, world: "rising" }, { n: 400, w: 60, seed: 400, world: "rising" }, { n: 400, w: 40, seed: 7, world: "falling", shot: 1 },
];
const num = s => +String(s).replace(/,/g, "");
const rows = [];
for (const st of settings) {
  const t0 = Date.now();
  await L.demo(p, st);
  const r = { ...st, ms: Date.now() - t0 };
  await L.tab(p, "setup"); r.setupStats = await p.evaluate(() => { const e = document.getElementById("demoStats"); return e ? { t: e.innerText, ...e.dataset } : null; });
  await L.tab(p, "history"); r.hist = (await L.txt(p)).match(/([\d,]+) entr/)?.[0];
  await L.tab(p, "insights"); await p.getByRole("button", { name: /All time/ }).click(); await p.waitForTimeout(100); r.insAll = (await L.txt(p)).split("\n").slice(0, 14).join(" | ");
  await L.tab(p, "resil"); r.resil = await L.txt(p); r.ribbon = r.resil.split("\n").slice(0, 6).join(" | ");
  if (st.shot) await L.shot(p, `resil_${st.n}_${st.w}_${st.seed}_${st.world}`, false);
  await L.tab(p, "fore");
  await L.setTrend(p, false); r.avg = await L.forecastSnap(p); if (st.shot) await L.shot(p, `fore_avg_${st.n}_${st.w}_${st.seed}_${st.world}`, false);
  await L.setTrend(p, true); r.trend = await L.forecastSnap(p); if (st.shot) await L.shot(p, `fore_trend_${st.n}_${st.w}_${st.seed}_${st.world}`, false);
  await L.setTrend(p, false);
  rows.push(r);
  const a = r.avg, tr = r.trend;
  const logged = a.logged, lm = x => Math.round(x * 10) / 10;
  console.log(`\n### ${st.n} classrooms, ${st.w} wk, seed ${st.seed}, ${st.world}  (${r.ms} ms)`);
  console.log(" setup:", r.setupStats && r.setupStats.t, "| history:", r.hist, "| ribbon:", r.ribbon);
  console.log(" insights all:", r.insAll);
  console.log(" resil headline:", r.resil.split("\n").find(l => /^(AI in|No AI in)/.test(l)), "| shares:", (r.resil.match(/\n(No AI|Teacher|A little|Half|Most)\n(\d+)%/g) || []).map(x => x.replace(/\n/g, " ")).join(", "));
  console.log(" AVG: h1:", a.h1, "| tags:", a.tags.join("/"), "| logged first/last:", logged[0], logged[logged.length - 1], "n=" + logged.length, "| fline:", JSON.stringify(a.fline), "| band4:", JSON.stringify(a.band && a.band.b4), "band8:", JSON.stringify(a.band && a.band.b8), "| fc4:", a.fc4, "fc8:", a.fc8, "| val:", a.val, "| legend:", a.legend[0]);
  console.log(" TREND: h1:", tr.h1, "| tags:", tr.tags.join("/"), "| tline:", tr.tline && [tr.tline[0], tr.tline[tr.tline.length - 1]], "| band4:", JSON.stringify(tr.band && tr.band.b4), "band8:", JSON.stringify(tr.band && tr.band.b8), "| fc4:", tr.fc4, "fc8:", tr.fc8, "| val:", tr.val, "| legend:", tr.legend[0]);
  // independent oracle from tooltips: weighted share last 6 and 8 weeks
  const tips = a.tips.map(t => t.match(/^(Week -?\d+|Now): (\d+)% of (\d+) lessons/)).filter(Boolean).map(m => ({ k: m[1], pct: +m[2], n: +m[3] }));
  const pool = k => { const t = tips.slice(-k); const n = t.reduce((s, x) => s + x.n, 0); return n ? t.reduce((s, x) => s + x.pct * x.n, 0) / n : null; };
  r.pool6 = pool(6); r.pool8 = pool(8);
  console.log(" oracle (tooltips): pooled AI share last 6 wk:", r.pool6 && lm(r.pool6), "last 8 wk:", r.pool8 && lm(r.pool8), "| avg view q50:", a.fc4 && a.fc4.split(",")[1], "| avg line pct:", a.fline[0] && a.fline[0][0][1]);
}
fs.writeFileSync("/tmp/claude-0/-home-user-GeoMarineAnalysis/5be1362a-3052-58c8-ab69-ae3adc068b39/scratchpad/v2_rows.json", JSON.stringify(rows));
console.log("errs", errs, "net", net);
await b.close();
