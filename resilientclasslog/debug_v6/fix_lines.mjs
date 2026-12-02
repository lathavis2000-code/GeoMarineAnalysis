// fixer helper: print the visible lines of chosen states (strict rule)
import { chromium, open, SNAP, reach } from "./lib.mjs";
const want = process.argv.slice(2);
const b = await chromium.launch(); const { page } = await open(b);
const S = {
 "R-RICH": { tab: "resil", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" }, "R-DEMO": { tab: "resil", fixture: "empty", verdict: "DROP-FORECAST", demo: true },
 "F-RICH": { tab: "fore", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" }, "F-DEMO": { tab: "fore", fixture: "empty", verdict: "DROP-FORECAST", demo: true }, "F-HISTORY": { tab: "fore", fixture: "rich", verdict: "DROP-FORECAST" } };
for (const k of want) { await reach(page, S[k]); const r = await page.evaluate(SNAP); console.log(k, r.state, r.strict); console.log(r.lines.join(" | ")); }
await b.close();
