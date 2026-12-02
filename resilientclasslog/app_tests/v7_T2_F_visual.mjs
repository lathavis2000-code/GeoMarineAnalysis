// T2 part F: layout at 390 and 1280, light and dark; visible word counts of the two visual screens; screenshots of every tab in My data and Demo.
import * as T from "./v7_T2_lib.mjs"; const { ok, note, tab, open, launch } = T;
const b = await launch(); const TODAY = "2026-06-17";
const SKIP = 'nav.tabs, [aria-hidden="true"], .sr, title, desc, [hidden], .toast, #vzTip, #toastHost, script, style, option';
const WC = `(() => { const root = document.querySelector("[data-state]"); if (!root) return null; const SKIP = ${JSON.stringify(SKIP)}; const words = [];
  const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
  while (tw.nextNode()) { const n = tw.currentNode, t = n.textContent.replace(/\\s+/g, " ").trim(); if (!t) continue; const el = n.parentElement; if (!el || el.closest(SKIP)) continue;
    if (el.closest(".ax") && /^Now$/.test(t)) continue; const det = el.closest("details"); if (det && !det.open && !el.closest("summary")) continue;
    const cs = getComputedStyle(el); if (cs.display === "none" || cs.visibility === "hidden") continue; t.split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); }
  root.querySelectorAll("select").forEach(s => { if (s.selectedOptions[0]) s.selectedOptions[0].textContent.trim().split(" ").forEach(w => { if (/\\p{L}/u.test(w)) words.push(w); }); });
  return words.length; })()`;
const real = T.randomEntries(81, TODAY, 100); real.forEach((e, i) => e.id = "r" + i);
const counts = {};
for (const [w, dark] of [[390, false], [390, true], [1280, false], [1280, true]]) {
  const tag = `${w}${dark ? "d" : "l"}`;
  const o = await open(b, { w, dark, today: TODAY, store: T.docOf(real) }), p = o.page;
  const shot = async (name) => { const sw = await p.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth + 1); ok(sw, `F no horizontal scroll ${name} ${tag}`); await p.screenshot({ path: `${T.SHOTS}/F_${name}_${tag}.png`, fullPage: true }); };
  for (const [t, nm] of [["log", "log"], ["history", "history"], ["insights", "insights"], ["resil", "resil"], ["fore", "fore"], ["setup", "setup"]]) {
    await tab(p, t); await shot(nm + "_mine"); ok(!(await p.$(".synbanner")), `F no ribbon on ${t} in My data ${tag}`);
    if (t === "resil" || t === "fore") counts[`${t}-mine@${tag}`] = await p.evaluate(WC);
  }
  await T.gen(p, { classrooms: 6, weeks: 40, seed: 7050, world: "rising" });
  for (const [t, nm] of [["log", "log"], ["history", "history"], ["insights", "insights"], ["resil", "resil"], ["fore", "fore"], ["setup", "setup"]]) {
    await tab(p, t); await shot(nm + "_demo"); ok(!!(await p.$(".synbanner")), `F ribbon on ${t} in Demo ${tag}`);
    if (t === "resil" || t === "fore") counts[`${t}-demo@${tag}`] = await p.evaluate(WC);
  }
  await tab(p, "fore"); if (await p.$("[data-a=trend]")) { await p.click("[data-a=trend]"); counts[`fore-demo-trend@${tag}`] = await p.evaluate(WC); await shot("fore_demo_trend"); await p.click("[data-a=trend]"); }
  // source switch usability: size, aria
  const sw = await p.$$eval(".srcsw", els => els.length); ok(sw === 1, `F one source switch on the page ${tag}`);
  const info = await p.$$eval("[data-a=src]", els => els.map(e => [e.getBoundingClientRect().height, e.getBoundingClientRect().width, e.getAttribute("aria-pressed")])); ok(info.every(i => i[0] >= 44 && (i[2] === "true" || i[2] === "false")), `F switch buttons >= 44 px and aria-pressed ${JSON.stringify(info)}`);
  // contrast of the ribbon and chip text (rough): computed colours exist
  await tab(p, "resil"); const hdr = await p.evaluate(() => { const r = document.querySelector(".synbanner"); const cs = getComputedStyle(r); return [cs.color, cs.backgroundColor, r.getBoundingClientRect().width]; }); note(`F ribbon colours ${tag}: ${hdr}`);
  // header overlap: ribbon, chip, switch must not overlap each other
  const boxes = await p.evaluate(() => [...document.querySelectorAll(".vhead > *")].map(e => { const r = e.getBoundingClientRect(); return [e.className, Math.round(r.left), Math.round(r.top), Math.round(r.right), Math.round(r.bottom)]; }));
  let ov = 0; for (let i = 0; i < boxes.length; i++) for (let j = i + 1; j < boxes.length; j++) { const a = boxes[i], c = boxes[j]; if (a[1] < c[3] - 1 && c[1] < a[3] - 1 && a[2] < c[4] - 1 && c[2] < a[4] - 1) ov++; } ok(ov === 0, `F header items do not overlap ${tag} ${JSON.stringify(boxes)}`);
  ok(o.errs.length === 0, `F console ${tag} ${o.errs}`); ok(o.net.length === 0, `F network ${tag}`); await o.ctx.close();
}
console.log("WORD COUNTS", JSON.stringify(counts, null, 0));
require_fs: { const fs = await import("fs"); fs.writeFileSync(T.here + "/v7_T2_F_wordcounts.json", JSON.stringify(counts, null, 1)); }
await b.close(); T.summary("F");
