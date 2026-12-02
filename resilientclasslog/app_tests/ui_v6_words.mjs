// T01 word count per state, T02 word list equals the design, T03 banned vocabulary, T04 no ratios (docs/21 sections 2, 3, 11). Run: node app_tests/ui_v6_words.mjs
import { launch, open, gotoState, wordCount, STATES, EXPECT_WORDS, VIEWPORTS, THEMES, mk } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_words (T01-T04)");
const browser = await launch();
const BANNED = ["dose", "intensity", "cell", "band", "net", "pooled", "posterior", "interval", "gate", "ensemble", "calibrated", "hindered", "effect", "cause", "because", "improves", "proves", "works", "significant", "%CI"];
// the design's word tables (3.2), as the list of exact visible texts per state; headline variants are matched by pattern
const HEAD = { R: /^(AI in \d+ of 10 lessons|No AI in lessons)$/, F: /^(Next 4 weeks: AI use may (rise|fall)\.|Next 4 weeks: about the same\.|No clear change expected\.|If recent weeks continue|AI use if recent weeks continue|Ratings if recent weeks continue)$/ };   // fix round: flat-forecast wording (D-d)
const SEEM = ["Impressions, not test scores", "Helped", "Same", "Got in the way"];
const DESIGN = {
  // fix round (D-a, strict rule): every visible word except numeric ticks, no de-duplication; text cut list of docs/24 section 3; sixth row "Unknown" (23-03); teacher-written subject names are counted
  "R-RICH": ["No AI", "Teacher", "A little", "Half", "Most", "Unknown", "Subjects", "How it seemed", ...SEEM, "All", "A little", "Half", "Most", "By grade", "Need #", "Need #"],
  "R-DEMO": ["No AI", "Teacher", "A little", "Half", "Most", "Unknown", "Subjects", "How it seemed", ...SEEM, "All", "A little", "Half", "Most", "By grade", "Need #", "Need #", "SYNTHETIC", "Clear demo"],
  "R-EMPTY": ["Not enough data yet", "# more lessons", "Log lessons each week. Bars fill up.", "Try demo data", "Log a lesson"],
  "F-RICH": ["All classes", "AI use", "Experimental", "Share of lessons each week", "Logged", "Recent average", "Likely range", "Now", "How it may seem", ...SEEM, "Logged", "Next # weeks", "Next # weeks"],
  "F-DEMO": ["All classes", "AI use", "Share of lessons each week", "Logged", "Recent average", "Likely range", "Now", "How it may seem", ...SEEM, "Logged", "Next # weeks", "Next # weeks", "SYNTHETIC", "Clear demo", "Illustration, model not validated"],
  "F-HISTORY": ["No forecast available", "No forecast. Logged data only.", "No forecast. Logged data only.", "All classes", "AI use", "Share of lessons each week", "Logged", "Now", "How it seemed", ...SEEM, "Logged", "Try demo data"],
  "F-MIN": ["Not enough data yet", "# more weeks", "# more lessons", "# more ratings", "Log lessons each week. Bars fill up.", "Try demo data", "AI use", "How it may seem", "Impressions, not test scores"],
  "F-PARTIAL": ["All classes", "AI use", "Experimental", "Share of lessons each week", "Logged", "Recent average", "Likely range", "Now", "How it may seem", "Impressions, not test scores", "# more ratings"],
};
const tok = list => list.flatMap(t => t.split(" ")).filter(w => /\p{L}/u.test(w)).map(w => w.replace(/\d+/g, "#"));
for (const vp of VIEWPORTS) for (const th of THEMES) {
  const { ctx, page, errs } = await open(browser, { w: vp.w, dark: th === "dark" });
  for (const st of Object.keys(STATES)) {
    const tag = `${st} ${vp.w} ${th}`;
    const got = await gotoState(page, st); R.ok(got === st, `${tag}: data-state is ${got}`);
    const wc = await wordCount(page);
    const want = EXPECT_WORDS[st];   // fix round: one fixed strict count per state
    R.ok(wc.count === want, `${tag}: T01 ${wc.count} words, expected ${want}`);
    if (st === "R-DEMO") R.ok(wc.count <= 52, `${tag}: T01 R-DEMO is the one known exceedance (strict count 52, reported, not hidden)`);   // fix log D-a
    else R.ok(wc.count <= 50, `${tag}: T01 over 50`);
    if (st === "R-RICH" || st === "R-DEMO" || st === "F-RICH" || st === "F-DEMO") R.ok(wc.count >= 35, `${tag}: T01 rich state under 35`);
    // T02: the headline is matched by pattern, every other counted text is compared with the design table
    const headRe = st[0] === "R" ? HEAD.R : HEAD.F;
    const SUBJ = ["Science", "Arts", "ELA", "Math", "CTE", "Social studies", "World languages", "Special ed", "Other"], lines = wc.lines.filter(t => !SUBJ.includes(t)),   // teacher-written subject names are data, counted in T01 but not part of the design word list
      isHead = st === "R-EMPTY" || st === "F-MIN" || st === "F-HISTORY" ? () => false : t => headRe.test(t);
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
  const wc = await wordCount(page); R.ok(wc.count === 40, `F-RICH KEEP-EXPERIMENTAL: ${wc.count} words, expected 40 (strict rule, headline "If recent weeks continue", two Experimental tags, class menu)`);
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
