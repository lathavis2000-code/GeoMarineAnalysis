// adv_v6_screens: independent words / legend-vs-marks / overlap / overflow / screenshots for every state, 390 and 1280, light and dark. Output JSON to argv[2].
import { chromium, openPage, reach, RECIPES, SHOTS } from "./adv_v6_lib.mjs"; import fs from "fs";
const OUT = process.argv[2] || "/tmp/adv_v6_screens.json";
const PROBE = `(() => {
  const vis = el => { for (let e = el; e && e !== document.body; e = e.parentElement) { const c = getComputedStyle(e); if (c.display === "none" || c.visibility === "hidden" || parseFloat(c.opacity) === 0) return false; if (e.hidden) return false; } return true; };
  const root = document.querySelector("[data-state]");
  const wordsOf = (scope, excl) => { const out = []; const tw = document.createTreeWalker(scope, NodeFilter.SHOW_TEXT); while (tw.nextNode()) { const n = tw.currentNode, el = n.parentElement; const t = n.textContent.replace(/\\s+/g, " ").trim(); if (!t || !el) continue;
      if (el.closest("nav.tabs, [aria-hidden='true'], .sr, .sr-only, title, desc, script, style, option, #vzTip, .toast")) continue; if (el.closest("details:not([open])") && !el.closest("summary")) continue; if (el.closest(".vz-tw")) continue; if (!vis(el)) continue;
      if (excl && el.closest(".ax")) continue; out.push(t); } return out; };
  const toWords = lines => lines.flatMap(t => t.split(" ")).filter(w => /\\p{L}/u.test(w));
  const strictLines = wordsOf(root, true), looseLines = wordsOf(root, false), bodyLines = wordsOf(document.body, false);
  const selects = [...root.querySelectorAll("select")].map(s => s.selectedOptions[0] && s.selectedOptions[0].textContent.trim()).filter(Boolean);
  // visual key of a drawn element
  const keyOf = el => { const c = getComputedStyle(el); const tag = el.tagName.toLowerCase(); let shape = tag; if (tag === "path") { const d = el.getAttribute("d") || ""; shape = /z\\s*$/i.test(d.trim()) ? "area" : "line"; }
    const fill = c.fill === "none" || c.fillOpacity === "0" ? "" : c.fill, stroke = c.stroke === "none" || c.strokeOpacity === "0" || c.strokeWidth === "0px" ? "" : c.stroke;
    return { shape, fill, stroke, dash: c.strokeDasharray, sw: c.strokeWidth, fo: c.fillOpacity }; };
  const charts = [...document.querySelectorAll("[data-state] section.card")].map(card => {
    const svgs = [...card.querySelectorAll("svg.vz-svg")], svg = svgs[0]; const legendItems = [...card.querySelectorAll(".vz-legend [role=listitem]")];
    const drawn = [], hidden = [];
    svgs.forEach((sv, si) => sv.querySelectorAll("path,rect,circle,line,polygon,ellipse").forEach(el => { if (el.closest("title,desc,defs,clipPath,pattern")) return; if (el.classList.contains("vz-hit")) return; const cl = el.getAttribute("class") || "";
      const r = el.getBoundingClientRect(); const k = keyOf(el); const ok = vis(el); if (!ok || (r.width === 0 && r.height === 0 && !/axl|gridl/.test(cl))) hidden.push({ cls: cl }); drawn.push({ cls: cl, ...k, x: r.left, y: r.top, r: r.right, b: r.bottom, w: r.width, h: r.height, grp: (el.closest("g[data-mark]") || {}).dataset?.mark || "", si }); }));
    const legend = legendItems.map(li => ({ label: li.textContent.trim(), vis: vis(li), els: [...li.querySelectorAll("svg path,svg rect,svg circle")].map(e => ({ cls: e.getAttribute("class") || "", ...keyOf(e) })), box: (() => { const r = li.getBoundingClientRect(); return { x: r.left, y: r.top, r: r.right, b: r.bottom }; })() }));
    const texts = svgs.length ? svgs.flatMap((sv, si) => [...sv.querySelectorAll("text")].map(t => (t.__si = si, t))).filter(t => t.textContent.trim()).map(t => { const r = t.getBoundingClientRect(); return { s: t.textContent.trim(), cls: t.getAttribute("class") || "", x: r.left, y: r.top, r: r.right, b: r.bottom, si: t.__si }; }) : [];
    const sr = svg ? svg.getBoundingClientRect() : null, cr = card.getBoundingClientRect();
    return { id: card.dataset.chart || "", title: (card.querySelector("h3") || {}).textContent || "", hasSvg: !!svg, nsvg: svgs.length, svgBoxes: svgs.map(sv => { const r = sv.getBoundingClientRect(); return { x: r.left, y: r.top, r: r.right, b: r.bottom }; }), drawn, hidden, legend, texts, svgBox: sr && { x: sr.left, y: sr.top, r: sr.right, b: sr.bottom }, cardBox: { x: cr.left, y: cr.top, r: cr.right, b: cr.bottom } };
  });
  const de = document.documentElement;
  const tags = [...root.querySelectorAll(".tag, .synbanner, .rb, [class*=ribbon]")].map(e => e.textContent.trim());
  return { state: root.dataset.state, strict: toWords(strictLines.concat(selects)).length, loose: toWords(looseLines.concat(selects)).length, body: toWords(bodyLines.concat(selects)).length, strictWords: toWords(strictLines.concat(selects)), looseOnlyWords: toWords(looseLines).length - toWords(strictLines).length, lines: looseLines, charts, hscroll: de.scrollWidth - de.clientWidth, bodyScroll: document.body.scrollWidth - de.clientWidth, tags, bannerText: [...document.querySelectorAll(".synbanner")].map(e => e.textContent.trim()), headline: (root.querySelector("h1") || {}).textContent };
})()`;
const browser = await chromium.launch(); const res = [];
for (const w of [390, 1280]) for (const dark of [false, true]) {
  const { ctx, page, errs, net } = await openPage(browser, { w, dark, h: 2600 });
  for (const name of Object.keys(RECIPES)) {
    const st = await reach(page, name); const p = await page.evaluate(PROBE);
    const file = `${name}_${w}_${dark ? "dark" : "light"}.png`; await page.addStyleTag({ content: "#toastHost,.toast{display:none!important}" }).catch(()=>{}); await page.screenshot({ path: SHOTS + "/" + file, fullPage: true });
    res.push({ name, w, dark, ...p, file });
  }
  res.push({ name: "__session", w, dark, errs, net });
  await ctx.close();
}
await browser.close(); fs.writeFileSync(OUT, JSON.stringify(res));
console.log("wrote", OUT, res.length);
