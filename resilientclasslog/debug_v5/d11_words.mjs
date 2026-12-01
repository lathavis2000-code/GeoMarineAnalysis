// D11: dump visible words per screen (SYNTHETIC fixtures) so text can be CUT (not the budget raised). Excludes tab bar; includes everything visible.
import { chromium, newPage, tab, waitDone, fx } from "../app_tests/adv_v5_lib.mjs";
const browser = await chromium.launch();
for (const [fxn, label] of [["struct40", "rich"], ["thin6", "thin"]]) for (const t of ["Resilience", "Forecast"]) {
  const { page, ctx } = await newPage(browser, { D: fx(fxn), w: 390 }); await tab(page, t); if (t === "Forecast") await waitDone(page, 120000); await page.waitForTimeout(400);
  const r = await page.evaluate(() => {
    const out = []; const root = document.querySelector("main") || document.body;
    const w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) { const n = w.currentNode, el = n.parentElement; if (!el || el.closest("#tabs,script,style,details:not([open]),.sr,[hidden]")) continue; const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue; const r = el.getBoundingClientRect(); if (r.width === 0 || r.height === 0) continue; const s = n.textContent.trim(); if (s) out.push(s); }
    return out;
  });
  const words = r.join(" ").split(/\s+/).filter(Boolean).length;
  console.log(`\n### ${label} / ${t}: ${words} visible words\n` + r.join(" | "));
  await ctx.close();
}
await browser.close();
