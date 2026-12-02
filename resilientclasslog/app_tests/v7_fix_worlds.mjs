// v7 fix log 34 (T1-D4): calibration of the demo worlds. For seeds 1..50 and sizes 1,5,20,100,400 (and several week counts) the logged change
// (mean of the last 4 minus the first 4 of the last 12 logged weeks of the AI-use share) must be >= +0.15 for rising and <= -0.15 for falling. Flat is reported (information).
import { createRequire } from "module"; import path from "path"; import url from "url";
const require = createRequire("/opt/node-tools/node_modules/"); const { chromium } = require("playwright");
const here = path.dirname(url.fileURLToPath(import.meta.url));
const APP = "file://" + path.resolve(here, "../starter/ai_class_log_v7_proposed.html") + "#rcltest";
const b = await chromium.launch(); const ctx = await b.newContext({ viewport: { width: 1280, height: 900 } }); const p = await ctx.newPage();
await p.goto(APP); await p.waitForFunction(() => window.RCLApp);
const SIZES = (process.env.SIZES || "1,5,20,100,400").split(",").map(Number), WEEKS = (process.env.WEEKS || "40").split(",").map(Number), SEEDS = +(process.env.SEEDS || 50);
let fails = 0, total = 0; const worst = {};
for (const W of WEEKS) for (const N of SIZES) for (const wd of ["rising", "falling", "flat"]) {
  const r = await p.evaluate(([N, W, wd, SEEDS]) => {
    const out = [];
    for (let sd = 1; sd <= SEEDS; sd++) {
      RCLApp.demo.generate({ classrooms: N, weeks: W, seed: sd, world: wd });
      const ents = RCLApp.demo.get().entries, wk = {};
      const mon = s => { const [y, m, d] = s.split("-").map(Number); const t = Date.UTC(y, m - 1, d); return Math.floor(t / 86400000) - ((new Date(t).getUTCDay() + 6) % 7); };
      ents.forEach(e => { const w = mon(e.date); const a = wk[w] || (wk[w] = [0, 0]); a[1]++; if (e.use === "students" || e.use === "both") a[0]++; });
      const ws = Object.keys(wk).map(Number).sort((x, y) => x - y), last = ws.slice(-12).map(w => wk[w][0] / wk[w][1]);
      const m = a => a.reduce((x, y) => x + y, 0) / a.length;
      out.push({ sd, d: last.length >= 8 ? m(last.slice(-4)) - m(last.slice(0, 4)) : null });
    }
    return out;
  }, [N, W, wd, SEEDS]);
  const ds = r.map(x => x.d);
  const bad = wd === "rising" ? r.filter(x => !(x.d >= 0.15)) : wd === "falling" ? r.filter(x => !(x.d <= -0.15)) : r.filter(x => !(Math.abs(x.d) < 0.08));
  if (wd !== "flat") { total += r.length; fails += bad.length; }
  console.log(`W=${W} N=${N} ${wd}: min ${Math.min(...ds).toFixed(3)} max ${Math.max(...ds).toFixed(3)} meets ${r.length - bad.length}/${r.length}` + (bad.length && wd !== "flat" ? ` BAD seeds ${bad.map(x => x.sd + ":" + x.d.toFixed(2)).join(",")}` : ""));
}
console.log(`worlds rising+falling: ${total - fails}/${total} meet the threshold`);
await b.close(); process.exit(fails ? 1 : 0);
