// T26 screenshots: every state, both viewports, both themes, plus three colour-vision simulations and a greyscale pass (python helper ui_v6_sim.py), contact sheets in app_tests/shots_v6/
// Run: node app_tests/ui_v6_shots.mjs [filter]
import { launch, open, gotoState, STATES, VIEWPORTS, THEMES, SHOTS, mk, wordCount } from "./ui_v6_lib.mjs";
import { execFileSync } from "child_process"; import path from "path"; import fs from "fs";
import { here } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_shots (T26)"); const filter = process.argv[2] || "";
const browser = await launch();
for (const vp of VIEWPORTS) for (const th of THEMES) {
  const { ctx, page, errs, net } = await open(browser, { w: vp.w, h: vp.h, dark: th === "dark" });
  await page.addStyleTag({ content: "nav.tabs{position:static!important} .toast{display:none!important}" });
  for (const st of Object.keys(STATES)) {
    if (filter && !st.includes(filter)) continue;
    await gotoState(page, st); await page.waitForTimeout(100);
    const f = path.join(SHOTS, `ui_${st}_${vp.w}_${th}.png`); await page.screenshot({ path: f, fullPage: true }); R.pass++;
  }
  // extra views: tables open, a pinned value chip, Setup demo card, a short and empty log
  if (!filter) {
    await gotoState(page, "R-DEMO"); await page.click('[data-chart="seemed"] .vz-tb'); await page.screenshot({ path: path.join(SHOTS, `ui_extra-tables_${vp.w}_${th}.png`), fullPage: true });
    await page.evaluate(() => { for (const k of Object.keys(RCLApp.v6.vz)) RCLApp.v6.vz[k] = false; });
    await gotoState(page, "F-RICH"); await page.click('[data-chart="seem"] .vz-hit'); await page.screenshot({ path: path.join(SHOTS, `ui_extra-chip_${vp.w}_${th}.png`) });
    await page.click("[data-a=tab][data-v=setup]"); await page.evaluate(() => { document.querySelector(".sbcard").scrollIntoView(); }); await page.screenshot({ path: path.join(SHOTS, `ui_extra-setup_${vp.w}_${th}.png`) });
  }
  R.ok(errs.length === 0, `${vp.w} ${th}: console errors ${errs.join("|")}`); R.ok(net.length === 0, `${vp.w} ${th}: network ${net.join("|")}`);
  await ctx.close();
}
await browser.close();
try { execFileSync("python3", ["-I", path.join(here, "ui_v6_sim.py")], { stdio: "inherit" }); R.pass++; } catch (e) { R.ok(false, "ui_v6_sim.py failed " + e.message); }
const n = fs.readdirSync(SHOTS).filter(f => f.startsWith("ui_") || f.startsWith("sheet_")).length; R.info(`${n} images in app_tests/shots_v6/`);
process.exit(R.done() ? 1 : 0);
