// Screenshots of the Forecast screen with the ported model (fc_*.png in app_tests/shots_v6/): verdict, stale, thin, partial, demo variants; 390 and 1280 px, light and dark.
// Run: node app_tests/shots_forecast_v6.mjs
import path from "path";
import { launch, open, SHOTS, VIEWPORTS, THEMES, mk } from "./ui_v6_lib.mjs";
const R = mk("shots_forecast_v6"); const browser = await launch();
const SCEN = [
  ["rich-adopt", { fx: "rich", v: "ADOPT" }], ["rich-keep", { fx: "rich", v: "KEEP-EXPERIMENTAL" }], ["real-unregistered", { fx: "rich", v: null }], ["real-stale", { fx: "rich", v: "ADOPT", shift: 21 }],
  ["real-thin", { fx: "min", v: "ADOPT" }], ["real-partial", { fx: "partial", v: "ADOPT" }], ["real-usage-only", { fx: "rich", v: { use: "ADOPT", imp: "DROP-FORECAST" } }],
  ["demo-unregistered", { fx: "empty", v: null, demo: "rising" }], ["demo-keep", { fx: "empty", v: "KEEP-EXPERIMENTAL", demo: "rising" }], ["demo-adopt", { fx: "empty", v: "ADOPT", demo: "rising" }], ["demo-null-world", { fx: "empty", v: null, demo: "null" }],
];
for (const vp of VIEWPORTS) for (const th of THEMES) {
  const { ctx, page, errs, net } = await open(browser, { w: vp.w, h: vp.h, dark: th === "dark" });
  await page.addStyleTag({ content: "nav.tabs{position:static!important} .toast{display:none!important}" });
  for (const [name, s] of SCEN) {
    await page.evaluate(s => { RCLApp.clearDemo(); RCLApp.setMins(null); RCLApp.setToday(null); RCLApp.setDemoWorld(s.demo === "null" ? "null" : "rising"); RCLApp.setVerdict(s.v); RCLApp.useFixture(s.fx);
      if (s.shift) { const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + s.shift); RCLApp.setToday(d.toISOString().slice(0, 10)); } }, s);
    await page.click("[data-a=tab][data-v=fore]");
    if (s.demo) { await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner.rb"); }
    await page.waitForTimeout(80);
    await page.screenshot({ path: path.join(SHOTS, `fc_${name}_${vp.w}_${th}.png`), fullPage: true }); R.pass++;
  }
  R.ok(errs.length === 0 && net.length === 0, `${vp.w} ${th}: errors ${errs.join("|")} network ${net.join("|")}`); await ctx.close();
}
await browser.close(); process.exit(R.done() ? 1 : 0);
