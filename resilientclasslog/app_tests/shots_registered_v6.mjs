// Screenshots of the Forecast screen under the REGISTERED per-horizon verdicts (page opened WITHOUT #rcltest, no verdict hook): docs/25b.
// real rich / thin / partial / stale and the demo, 390 and 1280 px, light and dark -> app_tests/shots_v6/reg_*.png. Run: node app_tests/shots_registered_v6.mjs
import { chromium, here, SHOTS, mk } from "./ui_v6_lib.mjs"; import path from "path"; import url from "url";
const R = mk("shots_registered_v6"); const APP0 = "file://" + path.resolve(here, "../starter/ai_class_log_v6_proposed.html");
const browser = await chromium.launch();
const CASES = [["rich", "rich", null, false], ["thin", "min", null, false], ["partial", "partial", null, false], ["stale", "rich", 30, false], ["demo", "empty", null, true]];
for (const dark of [false, true]) for (const w of [390, 1280]) {
  const ctx = await browser.newContext({ viewport: { width: w, height: w < 700 ? 844 : 800 }, colorScheme: dark ? "dark" : "light" }), page = await ctx.newPage(), errs = [];
  page.on("pageerror", e => errs.push(String(e))); page.on("console", m => { if (m.type() === "error") errs.push(m.text()); });
  await page.goto(APP0); await page.waitForFunction(() => window.RCLApp && document.getElementById("app").children.length);
  const hook = await page.evaluate(() => { RCLApp.setVerdict("ADOPT"); return !!document.querySelector(".testbanner") || JSON.stringify(RCL6_CONSTANTS.VERDICT.use); });
  R.ok(hook === JSON.stringify({ h4: "KEEP-EXPERIMENTAL", h8: "DROP-FORECAST" }), "registered state in force without #rcltest " + hook);
  for (const [name, fx, shift, demo] of CASES) {
    await page.evaluate(([fx, shift]) => { RCLApp.clearDemo(); RCLApp.setToday(null); RCLApp.useFixture(fx);
      if (shift !== null) { const last = RCLApp.v6.fix.map(e => e.date).sort().pop(), d = new Date(last + "T00:00:00Z"); d.setUTCDate(d.getUTCDate() + shift); RCLApp.setToday(d.toISOString().slice(0, 10)); } }, [fx, shift]);
    await page.click("[data-a=tab][data-v=fore]");
    if (demo) { await page.click("[data-a=demo]"); await page.waitForSelector(".synbanner.rb"); }
    await page.waitForTimeout(80);
    const st = await page.evaluate(() => { const r = document.querySelector("[data-state]").dataset; return r.state + " A:" + r.a + r.ha + " B:" + r.b + r.hb; });
    await page.screenshot({ path: path.join(SHOTS, `reg_${name}_${w}_${dark ? "dark" : "light"}.png`), fullPage: true });
    R.info(`${name} ${w} ${dark ? "dark" : "light"}: ${st}`);
  }
  R.ok(errs.length === 0, "no page errors " + errs.join("|")); await ctx.close();
}
await browser.close(); process.exit(R.done() ? 1 : 0);
