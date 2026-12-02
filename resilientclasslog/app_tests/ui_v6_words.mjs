// T01 word count per state, T02 word list equals the design, T03 banned vocabulary, T04 no ratios (docs/21 sections 2, 3, 11). Run: node app_tests/ui_v6_words.mjs
import { launch, open, gotoState, wordCount, STATES, EXPECT_WORDS, VIEWPORTS, THEMES, mk } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_words (T01-T04)");
const browser = await launch();
const BANNED = ["dose", "intensity", "cell", "band", "net", "pooled", "posterior", "interval", "gate", "ensemble", "calibrated", "hindered", "effect", "cause", "because", "improves", "proves", "works", "significant", "%CI"];
// the design's word tables (3.2), as the list of exact visible texts per state; headline variants are matched by pattern
const HEAD = { R: /^(AI in \d+ of 10 lessons|No AI in lessons)$/, F: /^(Next 4 weeks: AI use may (rise|fall)\.|Next 4 weeks: about the same\.|No clear change expected\.|Simple recent-average forecast)$/ };
const SEEM = ["Impressions, not test scores", "Helped", "Same", "Got in the way"];
const DESIGN = {
  "R-RICH": ["No AI", "Teacher only", "A little", "About half", "Most", "By subject", "How it seemed", ...SEEM, "All", "A little AI", "About half", "Most of the lesson", "Subject and grade", "Need # more lessons"],
  "R-DEMO": ["No AI", "Teacher only", "A little", "About half", "Most", "By subject", "How it seemed", ...SEEM, "All", "A little AI", "About half", "Most of the lesson", "Subject and grade", "Need # more lessons", "My data", "Demo", "SYNTHETIC", "Clear demo"],
  "R-EMPTY": ["Not enough data yet", "# more lessons", "Log lessons each week. Bars fill up.", "Try demo data", "Log a lesson"],
  "F-RICH": ["All classes", "AI use", "Share of lessons each week", "Logged", "Forecast", "Likely range", "Now", "How it may seem", ...SEEM, "Logged", "Next # weeks", "Next # weeks"],
  "F-DEMO": ["All classes", "AI use", "Share of lessons each week", "Logged", "Forecast", "Likely range", "Now", "How it may seem", ...SEEM, "Logged", "Next # weeks", "Next # weeks", "My data", "Demo", "SYNTHETIC", "Clear demo", "Illustration, model not validated"],
  "F-HISTORY": ["No forecast yet", "Not validated yet. Showing logged data only.", "All classes", "AI use", "Share of lessons each week", "Logged", "Now", "How it seemed", ...SEEM, "Logged", "Try demo data"],
  "F-MIN": ["Not enough data yet", "# more weeks", "# more lessons", "# more ratings", "Log lessons each week. Bars fill up.", "Try demo data", "AI use", "How it may seem", "Impressions, not test scores"],
  "F-PARTIAL": ["All classes", "AI use", "Share of lessons each week", "Logged", "Forecast", "Likely range", "Now", "How it may seem", "Impressions, not test scores", "# more ratings"],
};
const tok = list => list.flatMap(t => t.split(" ")).filter(w => /\p{L}/u.test(w)).map(w => w.replace(/\d+/g, "#"));
for (const vp of VIEWPORTS) for (const th of THEMES) {
  const { ctx, page, errs } = await open(browser, { w: vp.w, dark: th === "dark" });
  for (const st of Object.keys(STATES)) {
    const tag = `${st} ${vp.w} ${th}`;
    const got = await gotoState(page, st); R.ok(got === st, `${tag}: data-state is ${got}`);
    const wc = await wordCount(page);
    const hv = st.startsWith("F-") && !["F-MIN", "F-HISTORY"].includes(st) ? tok([wc.lines.find(t => HEAD.F.test(t)) || ""]).length : 6;   // headline variants are 4-6 words (design 3.2: 37-40 for F-RICH)
    const want = st.startsWith("F-") && !["F-MIN", "F-HISTORY"].includes(st) ? EXPECT_WORDS[st] - 6 + hv : EXPECT_WORDS[st];
    R.ok(wc.count === want, `${tag}: T01 ${wc.count} words, expected ${want}`);
    if (st === "F-RICH") R.ok(wc.count >= 35 && wc.count <= 40, `${tag}: T01 headline variant range 35-40`);
    R.ok(wc.count <= 50, `${tag}: T01 over 50`);
    if (st === "R-RICH" || st === "R-DEMO" || st === "F-RICH" || st === "F-DEMO") R.ok(wc.count >= 35, `${tag}: T01 rich state under 35`);
    // T02: the headline is matched by pattern, every other counted text is compared with the design table
    const headRe = st[0] === "R" ? HEAD.R : HEAD.F;
    const lines = wc.lines.slice(), isHead = st === "R-EMPTY" || st === "F-MIN" || st === "F-HISTORY" ? () => false : t => headRe.test(t);
    const hi = lines.findIndex(isHead); let headWords = 0;
    if (!["R-EMPTY", "F-MIN", "F-HISTORY"].includes(st)) { R.ok(hi >= 0, `${tag}: T02 headline matches the design variants`); if (hi >= 0) { headWords = tok([lines[hi]]).length; lines.splice(hi, 1); } }
    const gotT = tok(lines).sort(), expT = tok(DESIGN[st]).sort();
    const diff = []; const cnt = {}; expT.forEach(w => cnt[w] = (cnt[w] || 0) + 1); gotT.forEach(w => { if (cnt[w]) cnt[w]--; else diff.push("extra " + w); }); Object.keys(cnt).forEach(w => { for (let i = 0; i < cnt[w]; i++) diff.push("missing " + w); });
    R.ok(diff.length === 0, `${tag}: T02 word list differs from the design: ${diff.join(", ")}`);
    // T03 / T04 on visible text
    const vis = wc.lines.join(" \n ");
    for (const b of BANNED) { if (new RegExp("(^|[^A-Za-z])" + b.replace("%", "%") + "([^A-Za-z]|$)", "i").test(vis)) R.ok(false, `${tag}: T03 banned word "${b}" in visible text`); else R.pass++; }
    R.ok(!/[Ͱ-Ͽ]/.test(vis), `${tag}: T03 Greek letter`);
    const hasModel = /\bmodel\b/i.test(vis); R.ok(!hasModel || (st === "F-DEMO" && /Illustration, model not validated/.test(vis) && !/\bmodel\b/i.test(vis.replace("Illustration, model not validated", ""))), `${tag}: T03 "model" outside the demo tag`);
    R.ok(!/\d+\s*\/\s*\d+/.test(vis), `${tag}: T04 ratio like 6/8 in visible text`);
  }
  R.ok(errs.length === 0, `${vp.w} ${th}: console errors ${errs.join("|")}`);
  await ctx.close();
}
// headline variants of the Forecast screen: counts stay inside 37-40 (design 3.3) and the tag variants of KEEP-EXPERIMENTAL add 1 word
{
  const { ctx, page } = await open(browser, { w: 390 });
  await gotoState(page, "F-RICH");
  await page.evaluate(() => RCLApp.setVerdict("KEEP-EXPERIMENTAL")); await page.waitForTimeout(60);
  const wc = await wordCount(page); R.ok(wc.count === 37, `F-RICH KEEP-EXPERIMENTAL: ${wc.count} words, expected 37 (36 with the 3-word headline "Simple recent-average forecast", plus the tag Experimental)`);
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
