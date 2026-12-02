// T05 legend to marks, T06 swatch equals mark, T07 no overlap of marks, T08 no overlap of labels, T09 no clipping/overflow, T10 no patterns,
// T15 glyph rule, T24 row order, T25 threshold messages (docs/21 section 11). Run: node app_tests/ui_v6_marks.mjs
import { launch, open, gotoState, STATES, VIEWPORTS, THEMES, mk } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_marks (T05-T10, T15, T24, T25)");
const browser = await launch();

const ANALYSE = `(() => {
  const out = [];
  document.querySelectorAll("[data-chart]").forEach(card => {
    const id = card.dataset.chart, marks = [...card.querySelectorAll("[data-mark]")], legends = [...card.querySelectorAll("[data-legend]")];
    const keys = new Set(marks.map(m => m.dataset.mark)), lkeys = legends.map(l => l.dataset.legend);
    const cs = (el) => { const c = getComputedStyle(el); return { fill: c.fill, stroke: c.stroke, sw: c.strokeWidth }; };
    const firstDraw = (el) => el.matches("path,rect,circle,line,polygon") ? el : el.querySelector("path,rect,circle,line");
    const sw = legends.map(l => { const key = l.dataset.legend, sv = l.querySelector("svg"), els = [...sv.querySelectorAll("path,rect,circle")];
      const ms = marks.filter(m => m.dataset.mark === key), m = ms[0]; const mEls = ms.flatMap(m => m.matches("path,rect,circle") ? [m] : [...m.querySelectorAll("path,rect,circle")]);
      const set = (list) => new Set(list.map(e => { const c = cs(e); return (c.fill === "none" ? "" : c.fill) + "|" + (c.stroke === "none" ? "" : c.stroke); }));
      const a = set(els), b = set(mEls);
      const glyphS = els.map(e => e.getAttribute("class") || "").filter(c => /^(gl|agl|gl-ring|gl-dot)$/.test(c)).filter((c, i, a) => a.indexOf(c) === i).sort().join(","), glyphM = mEls.map(e => e.getAttribute("class") || "").filter(c => /^(gl|agl|gl-ring|gl-dot)$/.test(c)).filter((c, i, a) => a.indexOf(c) === i).sort().join(",");
      return { key, swatch: [...a], mark: [...b], glyphS, glyphM, markGlyph: m ? m.dataset.glyph || "" : "" }; });
    const rects = marks.map(m => { const r = m.getBoundingClientRect(); return { key: m.dataset.mark, x: r.left, y: r.top, w: r.width, h: r.height, tag: m.tagName, cls: m.getAttribute("class") || "", direct: m.dataset.direct }; });
    out.push({ id, keys: [...keys], lkeys, direct: marks.filter(m => m.dataset.direct === "true").map(m => m.dataset.mark), noLegendNeeded: marks.filter(m => m.dataset.direct !== "true").map(m => m.dataset.mark), sw, rects, n: marks.length });
  });
  return out;
})()`;
const OVERLAP = `(() => {
  const res = [];
  document.querySelectorAll("[data-chart]").forEach(card => {
    const cr = card.getBoundingClientRect(), id = card.dataset.chart;
    const texts = [];
    card.querySelectorAll("svg:not([aria-hidden]) text").forEach(t => { const r = t.getBoundingClientRect(); if (r.width) texts.push({ s: t.textContent, x: r.left, y: r.top, r: r.right, b: r.bottom, svg: true, cls: t.getAttribute("class") || "" }); });
    const tw = document.createTreeWalker(card, NodeFilter.SHOW_TEXT);
    while (tw.nextNode()) { const n = tw.currentNode; if (!n.textContent.trim()) continue; const el = n.parentElement; if (el.closest("svg, [hidden], .sr, details:not([open])")) continue; const rg = document.createRange(); rg.selectNodeContents(n); for (const r of rg.getClientRects()) if (r.width) texts.push({ s: n.textContent.trim(), x: r.left, y: r.top, r: r.right, b: r.bottom, svg: false }); }
    const marks = [...card.querySelectorAll("[data-mark]")].map(m => { const r = m.getBoundingClientRect(); return { key: m.dataset.mark, x: r.left, y: r.top, r: r.right, b: r.bottom }; });
    res.push({ id, card: { x: cr.left, y: cr.top, r: cr.right, b: cr.bottom }, texts, marks });
  });
  return res;
})()`;
const inter = (a, b, pad = 0) => Math.max(0, Math.min(a.r, b.r) + pad - Math.max(a.x, b.x) + pad) * Math.max(0, Math.min(a.b, b.b) + pad - Math.max(a.y, b.y) + pad) > 0.5 && Math.min(a.r, b.r) - Math.max(a.x, b.x) > -pad && Math.min(a.b, b.b) - Math.max(a.y, b.y) > -pad;

for (const vp of VIEWPORTS) for (const th of THEMES) {
  const { ctx, page, errs } = await open(browser, { w: vp.w, dark: th === "dark" });
  for (const st of Object.keys(STATES)) {
    const tag = `${st} ${vp.w} ${th}`;
    await gotoState(page, st);
    const charts = await page.evaluate(ANALYSE);
    for (const c of charts) {
      const t = `${tag} [${c.id}]`;
      // T05 both ways
      const missing = c.lkeys.filter(k => !c.keys.includes(k)), unlabelled = [...new Set(c.noLegendNeeded)].filter(k => !c.lkeys.includes(k));
      R.ok(missing.length === 0, `${t}: T05 legend entries with no mark: ${missing}`);
      R.ok(unlabelled.length === 0, `${t}: T05 marks with neither legend entry nor data-direct: ${unlabelled}`);
      R.ok(new Set(c.lkeys).size === c.lkeys.length, `${t}: T05 duplicate legend keys`);
      if (c.id === "use") { const want = st === "F-HISTORY" ? ["logged", "now"] : ["logged", "forecast", "range", "now"]; R.ok(JSON.stringify([...c.lkeys].sort()) === JSON.stringify(want.sort()), `${t}: T05 chart A legend is ${c.lkeys}, expected ${want}`); }
      if (c.id === "seem" && st !== "F-PARTIAL") R.ok(JSON.stringify([...c.lkeys].sort()) === JSON.stringify(["eh", "es", "ex"]), `${t}: T05 chart B legend is ${c.lkeys}`);
      if (c.id === "seem" && st === "F-PARTIAL") R.ok(c.n === 0 && c.lkeys.length === 0, `${t}: T05 F-PARTIAL chart B has marks or legend`);
      if (c.id.startsWith("ghost") || c.id === "progress" || c.id === "empty") R.ok(c.n === 0 && c.lkeys.length === 0, `${t}: T05 frame/progress card draws marks`);
      // T06
      for (const s of c.sw) {
        const only = s.swatch.filter(x => !s.mark.includes(x));
        R.ok(only.length === 0, `${t}: T06 swatch ${s.key} colours ${only} not found on its mark (${s.mark})`);
        if (["eh", "es", "ex", "u1", "u2", "u3"].includes(s.key)) R.ok(s.glyphS !== "" && s.glyphS === s.glyphM || s.glyphM === "" , `${t}: T06 swatch ${s.key} glyph ${s.glyphS} vs mark ${s.glyphM}`);
      }
      // T07: pairwise intersection of mark boxes (1 px tolerance); declared pairs allowed
      const allowed = (a, b) => (a.key === "logged" && b.key === "logged") || (["forecast", "range"].includes(a.key) && ["forecast", "range"].includes(b.key)) || (a.key === "now" || b.key === "now");
      for (let i = 0; i < c.rects.length; i++) for (let j = i + 1; j < c.rects.length; j++) {
        const a = c.rects[i], b = c.rects[j]; if (allowed(a, b)) continue;
        const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) - 1, iy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y) - 1;
        if (ix > 0 && iy > 0) R.ok(false, `${t}: T07 marks ${a.key} and ${b.key} overlap by ${ix.toFixed(1)}x${iy.toFixed(1)}`);
        else R.pass++;
      }
      for (const a of c.rects) for (const b of c.rects) if (a.key === "now" && b.key !== "now" && b.key !== "logged") { const ix = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x) - 1; R.ok(ix <= 0 || a.w < 1, `${t}: T07 now marker crosses ${b.key}`); }
    }
    // T08 labels
    const ov = await page.evaluate(OVERLAP);
    for (const c of ov) {
      const t = `${tag} [${c.id}]`;
      for (let i = 0; i < c.texts.length; i++) for (let j = i + 1; j < c.texts.length; j++) {
        const a = c.texts[i], b = c.texts[j];
        const ix = Math.min(a.r, b.r) - Math.max(a.x, b.x) + 2, iy = Math.min(a.b, b.b) - Math.max(a.y, b.y) + 2;
        if (ix > 2 && iy > 2) R.ok(false, `${t}: T08 text "${a.s}" overlaps text "${b.s}"`); else R.pass++;
      }
      for (const a of c.texts) for (const m of c.marks) {
        const ix = Math.min(a.r, m.r) - Math.max(a.x, m.x), iy = Math.min(a.b, m.b) - Math.max(a.y, m.y);
        if (ix > 1 && iy > 1) { const cx = (a.x + a.r) / 2, cy = (a.y + a.b) / 2, inside = cx >= m.x && cx <= m.r && cy >= m.y && cy <= m.b; R.ok(inside, `${t}: T08 text "${a.s}" touches mark ${m.key} that is not its own`); }
      }
      for (const a of c.texts) R.ok(a.x >= c.card.x - 0.5 && a.r <= c.card.r + 0.5 && a.y >= c.card.y - 0.5 && a.b <= c.card.b + 0.5, `${tag} [${c.id}]: T09 text "${a.s}" outside its card`);
    }
    // T09
    const of = await page.evaluate(() => ({ page: document.documentElement.scrollWidth <= document.documentElement.clientWidth, cards: [...document.querySelectorAll(".card")].filter(c => c.scrollWidth > c.clientWidth + 1).map(c => c.dataset.chart || "card") }));
    R.ok(of.page, `${tag}: T09 horizontal page scroll`); R.ok(of.cards.length === 0, `${tag}: T09 card overflow ${of.cards}`);
    // T10
    const pat = await page.evaluate(() => { const h = document.getElementById("app").innerHTML; return { pattern: /<pattern|<mask|url\(#/i.test(h), nodes: document.querySelectorAll("pattern, mask").length }; });
    R.ok(!pat.pattern && pat.nodes === 0, `${tag}: T10 pattern, mask or url(#) in the DOM`);
    // T15
    const gl = await page.evaluate(() => { const bad = [];
      document.querySelectorAll('[data-mark="eh"],[data-mark="es"],[data-mark="ex"]').forEach(g => { const r = g.querySelector("rect").getBoundingClientRect(); if (r.width >= 24 && !g.querySelector(".gl")) bad.push("effect " + g.dataset.mark + " " + r.width.toFixed(0)); });
      document.querySelectorAll('[data-mark="u0"],[data-mark="ut"],[data-mark="u1"],[data-mark="u2"],[data-mark="u3"]').forEach(g => { const r = g.querySelector("rect").getBoundingClientRect(); const need = g.dataset.mark === "u0" ? 18 : g.dataset.mark === "ut" ? 16 : g.dataset.mark === "u1" ? 14 : g.dataset.mark === "u2" ? 19 : 24; if (r.width >= need && !g.querySelector(".gl-ring,.gl-dot,.agl")) bad.push("ai " + g.dataset.mark + " " + r.width.toFixed(0)); });
      return bad; });
    R.ok(gl.length === 0, `${tag}: T15 glyph missing: ${gl}`);
  }
  R.ok(errs.length === 0, `${vp.w} ${th}: console errors ${errs.join("|")}`);
  await ctx.close();
}

// T24 row order and T25 threshold messages
{
  const { ctx, page } = await open(browser, { w: 390 });
  await gotoState(page, "R-RICH");
  const o = await page.evaluate(() => {
    const lv = [...document.querySelectorAll('[data-chart="levels"] svg > text')].filter(t => !/%$/.test(t.textContent)).map(t => t.textContent);
    const sj = [...document.querySelectorAll('[data-chart="subjects"] svg > text')].map(t => t.textContent);
    const eff = [...document.querySelectorAll('[data-chart="seemed"] svg:first-of-type text')].map(t => t.textContent);
    return { lv, sj, eff };
  });
  R.ok(JSON.stringify(o.lv) === JSON.stringify(["No AI", "Teacher", "A little", "Half", "Most", "Unknown"]), `T24 AI rows order (fix round: shorter labels and the sixth row Unknown, 23-03) ${o.lv}`);
  const st = await page.evaluate(() => RCLApp.nowStats(RCLApp.lessonModel(RCLApp.srcData().entries)));
  const bars = st.subjects.filter(s => !s.need), sorted = [...bars].sort((a, b) => b.share - a.share || (a.name < b.name ? -1 : 1));
  R.ok(JSON.stringify(bars.map(s => s.name)) === JSON.stringify(sorted.map(s => s.name)), `T24 By subject sorted by share then A to Z: ${bars.map(s => s.name)}`);
  R.ok(st.subjects.slice(bars.length).every(s => s.need > 0), "T24 subjects short of lessons come last");
  R.ok(JSON.stringify(st.eff.map(r => r.label)) === JSON.stringify(["All", "A little", "Half", "Most"]), "T24 effect rows order (fix round: text cut list)");
  // T25
  await page.evaluate(() => { RCLApp.useFixture("thresh"); }); await page.waitForTimeout(80);
  const t25 = await page.evaluate(() => { const s = RCLApp.nowStats(RCLApp.lessonModel(RCLApp.srcData().entries)); return { math: s.subjects.find(x => x.name === "Math"), most: s.eff[3], text: document.querySelector('[data-chart="subjects"]').textContent, seemed: document.querySelector('[data-chart="seemed"]').textContent, mathBar: !!document.querySelector('[data-mark="sj-math"]'), mostBars: s.eff[3].need }; });
  R.ok(t25.math.n === 3 && t25.math.need === 2 && /Need 2 more lessons/.test(t25.text) && !t25.mathBar, `T25 Math at 3 lessons shows "Need 2 more lessons" and no bar (${JSON.stringify(t25.math)})`);
  R.ok(t25.most.n === 5 && t25.most.need === 3 && /Need 3 more lessons/.test(t25.seemed), `T25 row at 5 rated shows "Need 3 more lessons" (${JSON.stringify(t25.most)})`);
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
