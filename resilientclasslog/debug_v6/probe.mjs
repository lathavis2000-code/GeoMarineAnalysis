import { chromium, open, SNAP } from "./lib.mjs";
const b = await chromium.launch(); const { page } = await open(b);
await page.evaluate(() => { RCLApp.setVerdict({use:"DROP-FORECAST", imp:"KEEP-EXPERIMENTAL"}); RCLApp.useFixture("rich"); });
await page.click("[data-a=tab][data-v=fore]"); await page.waitForTimeout(150);
console.log(JSON.stringify(await page.evaluate(SNAP), null, 1));
console.log(await page.evaluate(() => document.querySelector("[data-state]").outerHTML.length));
await b.close();
