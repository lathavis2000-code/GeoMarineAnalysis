// verdict-dependent UI matrix of the Forecast tab AS SHIPPED: usage verdict x ratings verdict x data situation (fixtures only; real stored-data path is the same code)
import fs from "fs"; import { chromium, open, SNAP, reach } from "./lib.mjs";
const V = [null, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"], short = v => v === null ? "unset" : v.split("-")[0];
const SIT = { fresh: { fixture: "rich" }, stale: { fixture: "rich", today: "2099-01-01" }, thin: { fixture: "min" }, partial: { fixture: "partial" }, empty: { fixture: "empty" }, demo: { fixture: "empty", demo: true } };
const b = await chromium.launch(); const { page, errs } = await open(b); const rows = [];
for (const [sn, s] of Object.entries(SIT)) for (const u of V) for (const i of V) {
  await reach(page, { tab: "fore", verdict: { use: u, imp: i }, ...s });
  if (sn === "stale") { const d = await page.evaluate(() => { let m = ""; RCLApp.srcData().entries.forEach(e => { if (e.date > m) m = e.date; }); return m; }); const t = new Date(Date.parse(d) + 25 * 864e5).toISOString().slice(0, 10); await page.evaluate(t => RCLApp.setToday(t), t); await page.waitForTimeout(80); }
  const r = await page.evaluate(SNAP);
  const L = r.lines; const hasFcA = L.includes("Forecast"), hasFcB = L.includes("Next 4 weeks");
  const tag = L.filter(x => /^(Experimental|Illustration, model not validated|SYNTHETIC)$/.test(x)).join("+");
  const head = L.find(x => /forecast|Next 4|data yet|about the same/i.test(x) && !/^Forecasts are/.test(x)) || "";
  const msg = L.find(x => /^Not validated|^Forecast not/.test(x)) || "";
  const logB = L.includes("Logged");
  rows.push({ sit: sn, use: short(u), imp: short(i), state: r.state, tag, head, msg, chartA: hasFcA ? "forecast+range" : "history", chartB: hasFcB ? "Next4+Next8" : (L.includes("How it seemed") ? "history" : L.includes("How it may seem") ? "may-seem" : "?"), words: r.strict });
}
await b.close();
fs.writeFileSync(new URL("matrix_shipped.json", import.meta.url), JSON.stringify(rows, null, 1));
// contradictions: headline or message says "no forecast" while any forecast mark is drawn; tag Experimental on a screen that draws no forecast; forecast drawn with no tag on real data
const bad = rows.filter(r => r.sit !== "demo" && ((/No forecast/.test(r.head) || r.msg) && (r.chartA !== "history" || r.chartB === "Next4+Next8")) || (r.sit !== "demo" && /Experimental/.test(r.tag) && r.chartA === "history" && r.chartB !== "Next4+Next8") || (r.sit !== "demo" && (r.chartA !== "history" || r.chartB === "Next4+Next8") && !/Experimental/.test(r.tag)));
console.log("rows", rows.length, "errors", errs.length, "contradictions", bad.length);
for (const r of bad) console.log(JSON.stringify(r));
