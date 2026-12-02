// T11 text contrast, T12 mark contrast, T13 subject colours, T14 colour-vision simulation (token level), T16 three-way separation (docs/21 section 11).
// Run: node app_tests/ui_v6_colour.mjs
import { launch, open, gotoState, STATES, VIEWPORTS, THEMES, mk, tokens, hex2rgb, css2rgb, contrast, dE, minDE } from "./ui_v6_lib.mjs";
const R = mk("ui_v6_colour (T11-T14, T16)");
const browser = await launch();

const TEXTS = `(() => {
  const out = [];
  const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(",").map(parseFloat); return { rgb: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 }; };
  const over = (top, bot) => ({ rgb: top.rgb.map((v, i) => v * top.a + bot.rgb[i] * (1 - top.a)), a: 1 });
  function bgOf(el) {
    const chain = []; for (let e = el; e; e = e.parentElement) chain.push(e);
    let bg = { rgb: [255, 255, 255], a: 1 };
    for (let i = chain.length - 1; i >= 0; i--) { const e = chain[i]; const c = parse(getComputedStyle(e).backgroundColor); if (c && c.a > 0) bg = over(c, bg); }
    return bg;
  }
  const root = document.querySelector("[data-state]");
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) {
    const n = tw.currentNode, t = n.textContent.trim(); if (!t) continue; const el = n.parentElement;
    if (el.closest("[hidden], .sr, details:not([open]), [aria-hidden='true'], title, desc")) continue;
    const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue;
    const svg = el.closest("svg");
    let fg = parse(svg ? cs.fill : cs.color), bg;
    if (svg) { const g = el.closest("g[data-mark]"); const seg = g && g.querySelector("rect"); bg = seg ? parse(getComputedStyle(seg).fill) : bgOf(svg.parentElement); } else bg = bgOf(el);
    if (!fg || !bg) continue;
    const op = (() => { let o = 1; for (let e = el; e; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; })();
    out.push({ t: t.slice(0, 40), fg: over({ rgb: fg.rgb, a: fg.a * op }, { rgb: bg.rgb, a: 1 }).rgb, bg: bg.rgb, cls: el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className });
  }
  return out;
})()`;
const MARKS = `(() => {
  const parse = c => { const m = c.match(/rgba?\\(([^)]+)\\)/); if (!m) return null; const p = m[1].split(",").map(parseFloat); return { rgb: p.slice(0, 3), a: p.length > 3 ? p[3] : 1 }; };
  const surf = parse(getComputedStyle(document.querySelector(".card")).backgroundColor).rgb;
  const out = [];
  document.querySelectorAll("[data-mark]").forEach(m => {
    const els = m.matches("path,rect,circle,line") ? [m] : [...m.querySelectorAll("rect,path,circle")].filter(e => !/^(gl|agl|gl-ring|gl-dot)$/.test(e.getAttribute("class") || ""));
    els.slice(0, 1).forEach(e => { const cs = getComputedStyle(e); const f = cs.fill === "none" ? null : parse(cs.fill), s = cs.stroke === "none" ? null : parse(cs.stroke); out.push({ key: m.dataset.mark, fill: f && f.rgb, stroke: s && s.rgb, sw: parseFloat(cs.strokeWidth) }); });
  });
  return { surf, out };
})()`;
const lc = a => a.map(v => v / 255);

for (const th of THEMES) {
  const { ctx, page, errs } = await open(browser, { w: 390, dark: th === "dark" });
  const tk = await tokens(page), C = k => hex2rgb(tk[k]);
  // T11 / T12 over every state
  for (const vp of VIEWPORTS) {
    await page.setViewportSize({ width: vp.w, height: vp.h });
    for (const st of Object.keys(STATES)) {
      await gotoState(page, st);
      for (const x of await page.evaluate(TEXTS)) { const cr = contrast(lc(x.fg), lc(x.bg)); R.ok(cr >= 4.5, `${st} ${vp.w} ${th}: T11 text "${x.t}" (${x.cls}) contrast ${cr.toFixed(2)} < 4.5`); }
      const mk_ = await page.evaluate(MARKS), surf = lc(mk_.surf);
      for (const m of mk_.out) {
        const exempt = m.key === "range";   // tinted area by design; its edge stroke carries the 3:1
        const cands = []; if (m.fill && !exempt) cands.push(contrast(lc(m.fill), surf)); if (m.stroke && m.sw >= 1) cands.push(contrast(lc(m.stroke), surf));
        if (!cands.length) { R.ok(false, `${st} ${vp.w} ${th}: T12 mark ${m.key} has no visible fill or stroke`); continue; }
        R.ok(Math.max(...cands) >= 3, `${st} ${vp.w} ${th}: T12 mark ${m.key} contrast ${Math.max(...cands).toFixed(2)} < 3`);
      }
    }
  }
  // the declared pairs of 8.1 and 8.2 against the card surface
  const S = C("--surface");
  [["--ink", 4.5], ["--muted", 4.5], ["--accent", 4.5], ["--eh", 3], ["--es", 3], ["--ex", 3], ["--ai1", 3], ["--ai2", 3], ["--ai3", 3], ["--ai-t-line", 3], ["--accent-edge", 3], ["--g68", 3], ["--g912", 3]].forEach(([k, min]) => R.ok(contrast(C(k), S) >= min, `${th}: ${k} vs surface ${contrast(C(k), S).toFixed(2)} < ${min}`));
  ["--s-ela", "--s-math", "--s-science", "--s-social-studies", "--s-world-languages", "--s-arts", "--s-cte", "--s-special-ed", "--s-other"].forEach(k => R.ok(contrast(C(k), S) >= 3, `${th}: T12 ${k} vs surface ${contrast(C(k), S).toFixed(2)} < 3`));
  [["--seg-ink", "--eh"], ["--seg-ink", "--es"], ["--seg-ink", "--ex"], ["--accent-ink", "--accent"]].forEach(([a, b]) => R.ok(contrast(C(a), C(b)) >= 4.5, `${th}: T11 ${a} on ${b} ${contrast(C(a), C(b)).toFixed(2)} < 4.5`));
  // glyph colour on the violet fills is not text, but report it
  [["--ai-ink", "--ai1"], ["--ai-ink", "--ai2"], ["--ai-ink", "--ai3"]].forEach(([a, b]) => R.info(`${th}: AI glyph ${a} on ${b} ${contrast(C(a), C(b)).toFixed(2)}`));

  // T13 subject colours
  const SJ = ["--s-ela", "--s-math", "--s-science", "--s-social-studies", "--s-world-languages", "--s-arts", "--s-cte", "--s-special-ed", "--s-other"].map(k => [k, C(k)]);
  R.ok(new Set(SJ.map(x => tk[x[0]].toLowerCase())).size === 9, `${th}: T13 nine distinct subject colours`);
  const m9 = minDE(SJ.map(x => [x[0], x[1]]), ["protan", "deutan", "tritan"]); R.ok(m9.d >= 4.5, `${th}: T13 subject colours floor ${m9.d.toFixed(2)} < 4.5 (${m9.who})`); R.info(`${th}: nine subject colours smallest simulated distance ${m9.d.toFixed(2)} (${m9.who}); design baseline 4.7 light, 5.9 dark`);
  // labels: each subject bar has its name printed in the same row
  await page.setViewportSize({ width: 390, height: 844 }); await gotoState(page, "R-RICH");
  const lab = await page.evaluate(() => [...document.querySelectorAll('[data-mark^="sj-"]:not([data-mark^="sj-dot"])')].map(b => { const r = b.getBoundingClientRect(), cy = (r.top + r.bottom) / 2; const name = [...b.ownerSVGElement.querySelectorAll("text.ax")].find(t => { const q = t.getBoundingClientRect(); return Math.abs((q.top + q.bottom) / 2 - cy) < 8; }); return { key: b.dataset.mark, name: name && name.textContent }; }));
  R.ok(lab.length >= 4 && lab.every(l => l.name), `${th}: T13 every subject bar has a printed name (${JSON.stringify(lab)})`);

  // T14 token-level colour-vision checks (thresholds of 8.7)
  const E = ["--eh", "--es", "--ex"].map(k => [k, C(k)]), AI = ["--ai1", "--ai2", "--ai3"].map(k => [k, C(k)]);
  const e3 = minDE(E, ["protan", "deutan", "tritan"]); R.info(`${th}: effect trio smallest simulated distance ${e3.d.toFixed(2)} (${e3.who}); glyph in every wide segment (T15) covers values under 8; design baseline 6.7 light, 7.8 dark`); R.ok(e3.d >= 6, `${th}: T14 effect trio ${e3.d.toFixed(2)} < 6 (design baseline)`);
  const a3 = minDE(AI); R.ok(a3.d >= 10, `${th}: T14 AI ramp steps ${a3.d.toFixed(2)} < 10 (${a3.who})`);
  let av = Infinity; AI.forEach(a => E.forEach(e => ["normal", "protan", "deutan", "tritan"].forEach(k => { av = Math.min(av, dE(a[1], e[1], k)); }))); R.ok(av >= 4, `${th}: T14 AI ramp vs effect trio ${av.toFixed(2)} < 4`);
  let sv = Infinity; SJ.forEach(s => E.concat(AI).forEach(e => ["normal", "protan", "deutan", "tritan"].forEach(k => { sv = Math.min(sv, dE(s[1], e[1], k)); }))); R.ok(sv >= 4.5, `${th}: T14 subject colours vs effect and violet ${sv.toFixed(2)} < 4.5`);
  const g2 = minDE([["g68", C("--g68")], ["g912", C("--g912")]]); R.ok(g2.d >= 8, `${th}: T14 grade glyph colours ${g2.d.toFixed(2)} < 8`);
  const lf = minDE([["logged", C("--ink")], ["forecast", C("--accent")]]); R.ok(lf.d >= 8, `${th}: T14 Logged vs Forecast ${lf.d.toFixed(2)} < 8`);
  R.info(`${th}: AI steps ${a3.d.toFixed(1)}, AI vs effect ${av.toFixed(1)}, subjects vs effect+violet ${sv.toFixed(1)}, grade ${g2.d.toFixed(1)}, Logged vs Forecast ${lf.d.toFixed(1)}`);

  // T16 three-way separation: no shared hex between the colour families
  const fam = { ai: ["--ai-t-fill", "--ai-t-line", "--ai1", "--ai2", "--ai3"], subject: SJ.map(x => x[0]), effect: ["--eh", "--es", "--ex"], accent: ["--accent", "--accent-edge", "--accent-fill"] };
  const seen = {}; Object.entries(fam).forEach(([f, ks]) => ks.forEach(k => { const h = tk[k].toLowerCase(); if (seen[h] && seen[h] !== f) R.ok(false, `${th}: T16 ${k} (${f}) shares ${h} with family ${seen[h]}`); else R.pass++; seen[h] = f; }));
  R.ok(errs.length === 0, `${th}: console errors ${errs.join("|")}`);
  await ctx.close();
}
await browser.close();
process.exit(R.done() ? 1 : 0);
