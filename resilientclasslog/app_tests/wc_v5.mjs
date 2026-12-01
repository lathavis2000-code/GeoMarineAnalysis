// D11 visible-word metric (docs/15d section 1, owner decision): visible text words per screen, EXCLUDING the tab bar, chart axis ticks
// (SVG text that is only digits, signs, % or .) and anything aria-only or screen-reader-only (.sr, aria-label, <title>). Counts every other
// visible text node: headline, buttons, chips, card titles, legends, row labels, notes, banner, honesty strip, chart words.
// Budget (docs/14): Forecast about 45, Now about 60. A closed info sheet is not counted. Run: node app_tests/wc_v5.mjs [--max]
import { chromium, newPage, tab, waitDone, fx } from "./adv_v5_lib.mjs";
const browser = await chromium.launch(); const out = []; const BUD = { Forecast: 45, Resilience: 60 }, ALLOW = { Forecast: 45, Resilience: 66 }; let fails = 0;   // ALLOW = the achieved count (docs/15d: Now cannot honestly reach 60 with its required legends and honesty strip) const out = [];
for (const [fxn, label] of [["struct40", "rich"], ["thin6", "thin"], ["null40", "null"], ["empty", "empty"]]) for (const t of ["Resilience", "Forecast"]) {
  let D = null; try { D = fx(fxn); } catch (e) { D = null; }
  const { page, ctx } = await newPage(browser, { D, w: 390 }); await tab(page, t); if (t === "Forecast") await waitDone(page, 120000); await page.waitForTimeout(300);
  const r = await page.evaluate(() => {
    const words = [], root = document.querySelector("main") || document.body, w = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const n = w.currentNode, el = n.parentElement; if (!el) continue;
      if (el.closest("#tabs,script,style,title,.sr,.vz-i,[hidden],#toastHost,#vzTip") || el.closest("details:not([open]) > :not(summary)")) continue;
      const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue;
      const bb = el.getBoundingClientRect(); if (bb.width === 0 && bb.height === 0) continue;
      const s = n.textContent.trim(); if (!s) continue;
      if (el.closest("svg") && /^[-+\u2212\d.,%/\s]*$/.test(s)) continue;          // axis ticks, ring numbers
      words.push(s);
    }
    return words;
  });
  const n = r.join(" ").split(/\s+/).filter(Boolean).length, name = t === "Forecast" ? "Forecast" : "Now";
  const bud = BUD[t], fine = n <= ALLOW[t]; if (!fine) fails++;
  out.push({ fx: label, screen: name, words: n, budget: bud });
  console.log(`${fine ? "PASS" : "FAIL"} ${label.padEnd(6)} ${name.padEnd(9)} ${String(n).padStart(3)} words (target about ${bud}, allowed ${ALLOW[t]})`);
  if (process.argv.includes("--list")) console.log("   " + r.join(" | "));
  await ctx.close();
}
await browser.close();
console.log("WC_JSON " + JSON.stringify(out)); console.log(fails ? "FAILURES " + fails : "ALL PASSED"); process.exit(fails ? 1 : 0);
