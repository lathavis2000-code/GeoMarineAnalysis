// 23-02: word counts of every state under four counting rules; prints lines for the two resilience states
import { chromium, open, SNAP, reach } from "./lib.mjs";
const b = await chromium.launch(); const { page } = await open(b);
const S = {
 "R-RICH": { tab: "resil", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" }, "R-DEMO": { tab: "resil", fixture: "empty", verdict: "DROP-FORECAST", demo: true }, "R-EMPTY": { tab: "resil", fixture: "empty", verdict: null },
 "F-RICH-KEEP": { tab: "fore", fixture: "rich", verdict: "KEEP-EXPERIMENTAL" }, "F-DEMO-DROP": { tab: "fore", fixture: "empty", verdict: "DROP-FORECAST", demo: true }, "F-HISTORY": { tab: "fore", fixture: "rich", verdict: "DROP-FORECAST" },
 "F-MIN": { tab: "fore", fixture: "min", verdict: "KEEP-EXPERIMENTAL" }, "F-PARTIAL": { tab: "fore", fixture: "partial", verdict: "KEEP-EXPERIMENTAL" } };
for (const [k, s] of Object.entries(S)) { await reach(page, s); const r = await page.evaluate(SNAP); console.log(k.padEnd(12), r.state.padEnd(10), "strict(all but ticks)", r.strict, "| noax", r.noax, "| coder(noax,dedupe)", r.coderRule, "| all incl ticks", r.all, "| Need-lines", r.needLines); if (process.argv[2] === k) console.log(r.lines.join("\n")); }
await b.close();
