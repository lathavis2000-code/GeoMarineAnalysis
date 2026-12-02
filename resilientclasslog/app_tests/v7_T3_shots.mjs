import { chromium, open, tab, gen, SHOTS } from "./v7_T3_lib.mjs"; import path from "path";
const b = await chromium.launch();
{ const { ctx, page: p } = await open(b, { w: 390, dark: true }); await gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
  for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await tab(p, t); await p.evaluate(() => window.scrollTo(0, 0)); await p.screenshot({ path: path.join(SHOTS, `m390d_demo_${t}.png`) }); }
  await tab(p, "fore"); await p.click("[data-a=trend]"); await p.evaluate(() => window.scrollTo(0, 0)); await p.screenshot({ path: path.join(SHOTS, "m390d_demo_fore_trend.png"), fullPage: true }); await ctx.close(); }
{ const { ctx, page: p } = await open(b, { w: 1280 }); await gen(p, { classrooms: 400, weeks: 60, seed: 400, world: "rising" }); await tab(p, "fore"); await p.click("[data-a=trend]"); await p.screenshot({ path: path.join(SHOTS, "d1280l_demo400x60_fore_trend.png"), fullPage: true });
  await tab(p, "resil"); await p.screenshot({ path: path.join(SHOTS, "d1280l_demo400x60_resil.png"), fullPage: true }); await tab(p, "history"); await p.screenshot({ path: path.join(SHOTS, "d1280l_demo400x60_history.png") });
  await gen(p, { classrooms: 1, weeks: 12, seed: 1 }); await tab(p, "fore"); await p.screenshot({ path: path.join(SHOTS, "d1280l_demo_tiny_fore.png"), fullPage: true }); await tab(p, "log"); await p.screenshot({ path: path.join(SHOTS, "d1280l_demo_tiny_log.png") }); await ctx.close(); }
await b.close();
