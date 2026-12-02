// adv_v6_a11y: keyboard, screen-reader semantics, reduced motion, wording sweep (own checks)
import { chromium, openPage, reach, mk } from "./adv_v6_lib.mjs";
const R = mk("adv_v6_a11y"); const b = await chromium.launch();
for (const st of ["R-RICH", "F-RICH-KEEP", "F-DEMO-DROP", "F-HISTORY", "F-MIN", "F-PARTIAL", "R-EMPTY"]) {
  const { ctx, page, errs } = await openPage(b, { w: 390 }); await reach(page, st);
  const a = await page.evaluate(() => {
    const out = { charts: [], badLabel: [], toggles: [], tabbables: 0, headings: [...document.querySelectorAll("h1,h2,h3")].map(h => h.tagName), imgNoName: 0, btnNoName: [], navCurrent: !!document.querySelector("nav.tabs [aria-current],nav.tabs [aria-selected=true],nav.tabs .on,nav.tabs .active"), lang: document.documentElement.lang, hits: document.querySelectorAll(".vz-hit").length, hitTab0: document.querySelectorAll(".vz-hit[tabindex='0']").length, live: !!document.querySelector("[aria-live]") };
    document.querySelectorAll("svg[role=img]").forEach(s => { const l = s.getAttribute("aria-label") || ""; if (l.length < 10) out.imgNoName++; });
    document.querySelectorAll("button").forEach(x => { const n = (x.getAttribute("aria-label") || x.textContent || "").trim(); if (!n) out.btnNoName.push(x.className); });
    document.querySelectorAll("[data-a=vztab]").forEach(t => { const id = t.getAttribute("aria-controls"); out.toggles.push({ ok: !!document.getElementById(id), exp: t.getAttribute("aria-expanded") }); });
    return out; });
  R.ok(a.imgNoName === 0, `${st}: svg role=img without usable aria-label: ${a.imgNoName}`); R.ok(a.btnNoName.length === 0, `${st}: buttons without accessible name: ${a.btnNoName}`);
  R.ok(a.toggles.every(t => t.ok && t.exp === "false"), `${st}: table toggles ${JSON.stringify(a.toggles)}`); R.ok(a.lang, `${st}: html lang missing`);
  R.ok(a.hits === 0 || a.hitTab0 >= 1, `${st}: chart hit targets not keyboard-reachable (${a.hitTab0}/${a.hits})`);
  if (a.hits) { // roving tabindex: tab to first hit, arrow keys move, value announced in a live region
    await page.focus(".vz-hit[tabindex='0']"); await page.keyboard.press("ArrowRight"); await page.waitForTimeout(60);
    const t = await page.evaluate(() => ({ tip: (document.getElementById("vzTip") || {}).textContent, role: (document.getElementById("vzTip") || {}).getAttribute && document.getElementById("vzTip").getAttribute("role"), foc: document.activeElement.getAttribute("aria-label") }));
    R.ok(t.tip && t.tip.length > 3 && t.role === "status", `${st}: arrow key value announcement ${JSON.stringify(t)}`); await page.keyboard.press("Escape"); }
  // table toggle works with keyboard Enter
  if (a.toggles.length) { await page.focus("[data-a=vztab]"); await page.keyboard.press("Enter"); await page.waitForTimeout(60); const ex = await page.evaluate(() => document.querySelector("[data-a=vztab]").getAttribute("aria-expanded")); R.ok(ex === "true", `${st}: keyboard Enter on table toggle -> aria-expanded ${ex}`); }
  // focus visible: outline on focused button
  const fv = await page.evaluate(() => { const bt = document.querySelector("[data-a=tab]"); bt.focus(); const c = getComputedStyle(bt); return { o: c.outlineStyle, w: c.outlineWidth, bs: c.boxShadow }; });
  R.ok(fv.o !== "none" || fv.bs !== "none", `${st}: no visible focus style on tab button ${JSON.stringify(fv)}`);
  R.ok(errs.length === 0, `${st}: console ${errs.slice(0, 2)}`); await ctx.close(); }
// reduced motion
{ const { ctx, page } = await openPage(b, { w: 390, reduced: true }); await reach(page, "F-DEMO-DROP");
  const m = await page.evaluate(() => { const bad = []; document.querySelectorAll("*").forEach(e => { const c = getComputedStyle(e); const dur = parseFloat(c.animationDuration) || 0, td = parseFloat(c.transitionDuration) || 0; if ((dur > 0.05 && c.animationName !== "none") || td > 0.05) bad.push(e.tagName + "." + e.className + ":" + c.animationName + "/" + c.animationDuration + "/" + c.transitionDuration); }); return bad.slice(0, 8); });
  R.ok(m.length === 0, "reduced motion: animations/transitions still running: " + m); await ctx.close(); }
// wording sweep over all tabs (visible text + aria) for causal claims and prediction words
const WORDS = /\b(caus\w+|because|improv\w+|prov\w+|leads? to|results? in|boosts?|predicts?|AI will|accura\w+|reliable|skill\w*|proven|effective|significant)\b/i;
{ const { ctx, page } = await openPage(b, { w: 1280 }); await page.evaluate(() => { RCLApp.useFixture("rich"); RCLApp.setVerdict("ADOPT"); });
  for (const t of ["log", "history", "insights", "resil", "fore", "setup"]) { await page.click(`[data-a=tab][data-v=${t}]`); await page.waitForTimeout(80); const txt = await page.evaluate(() => document.body.innerText + " " + [...document.querySelectorAll("[aria-label],[data-tip],caption")].map(e => e.getAttribute("aria-label") || e.getAttribute("data-tip") || e.textContent).join(" ")); const m = txt.match(new RegExp(WORDS, "gi")); R.info(`wording sweep tab ${t}: ${m ? [...new Set(m.map(s => s.toLowerCase()))] : "none"}`); }
  // words per tab (own counter, whole tab body outside nav)
  for (const t of ["log", "history", "insights", "setup"]) { await page.click(`[data-a=tab][data-v=${t}]`); await page.waitForTimeout(80); const n = await page.evaluate(() => { const root = document.getElementById("app"); const w = []; const tw = document.createTreeWalker(root, NodeFilter.SHOW_TEXT); while (tw.nextNode()) { const e = tw.currentNode.parentElement; if (e.closest("nav.tabs,[aria-hidden=true],script,style,option,[hidden],.sr")) continue; const cs = getComputedStyle(e); if (cs.display === "none" || cs.visibility === "hidden") continue; tw.currentNode.textContent.split(/\s+/).forEach(x => { if (/\p{L}/u.test(x)) w.push(x); }); } return w.length; }); R.info(`words on tab ${t} (fixture loaded): ${n}`); }
  await ctx.close(); }
await b.close(); process.exit(R.done() ? 1 : 0);
