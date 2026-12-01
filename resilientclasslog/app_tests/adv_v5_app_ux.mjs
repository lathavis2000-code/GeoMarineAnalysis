// TESTER: UX / visual / accessibility audit of the v5 app. SYNTHETIC fixtures only. Writes composites (light|dark) to app_tests/shots_adv_v5/ (open every one) and
// app_tests/shots_adv_v5/ux_metrics.json. Run: node app_tests/adv_v5_app_ux.mjs [filter]
import fs from "fs"; import path from "path";
import { chromium, newPage, tab, waitDone, fx, here } from "./adv_v5_lib.mjs";
const OUT = path.join(here, "shots_adv_v5"); fs.mkdirSync(OUT, { recursive: true });
const RAW = process.env.ADV_RAW || path.join(OUT, "raw"); fs.mkdirSync(RAW, { recursive: true });
const filter = process.argv[2] || "";
const browser = await chromium.launch(); const M = { screens: [], notes: {} };
const STATES = [
  { name: "empty-first-run", D: { v: 5, classes: [], entries: [], events: [], hintSeen: false } },
  { name: "empty-class", D: { v: 5, classes: [{ id: "c0", name: "Period 2 Algebra", band: "9-12", subject: "Math", ctx: {} }], entries: [], events: [], hintSeen: true } },
  { name: "thin6", D: fx("thin6") }, { name: "gate-closed-12wk", D: fx("struct12") }, { name: "struct24", D: fx("struct24") }, { name: "rich-struct40", D: fx("struct40") },
  { name: "null40", D: fx("null40") }, { name: "rich8x52", D: fx("rich8x52") }, { name: "stale-400d", D: fx("stale") },
  { name: "sandbox-structured", synth: "sb5gen" }, { name: "sandbox-null", synth: "sb5null" }, { name: "dropped-target", D: fx("struct40"), verdict: { "U-A": "DROP-FORECAST", "E-IMP": "DROP-FORECAST" } }
];
const TABS = { resil: "Resilience", fore: "Forecast" };
const inPage = {
  words: () => {
    const skip = new Set(["SCRIPT", "STYLE", "NOSCRIPT"]); let n = 0, nChart = 0, tabs = 0, all = [];
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const t = w.currentNode, p = t.parentElement; if (!p || skip.has(p.tagName) || ["title", "desc"].includes(p.tagName.toLowerCase())) continue; const txt = t.nodeValue.trim(); if (!txt) continue;
      const rg = document.createRange(); rg.selectNodeContents(t); const rc = [...rg.getClientRects()].filter(r => r.width > 0 && r.height > 0); if (!rc.length) continue;
      { const dt = p.closest("details"); if (dt && !dt.open && !p.closest("summary")) continue; }
      let vis = true, e = p; while (e && e !== document.body) { const cs = getComputedStyle(e); if (cs.display === "none" || cs.visibility === "hidden" || e.hidden) { vis = false; break; } e = e.parentElement; } if (!vis) continue;
      const k = txt.split(/\s+/).filter(Boolean).length; const inTabs = !!p.closest("#tabs"); const inSvg = !!p.closest("svg"); const isTick = inSvg && /^[-+]?[\d.]+%?$/.test(txt);
      if (inTabs) { tabs += k; continue; } if (isTick) continue; n += k; if (inSvg) nChart += k; all.push(txt);
    }
    return { words: n, chartWords: nChart, navWords: tabs, text: all.join(" | ") };
  },
  contrast: () => {
    const parse = s => { const m = s.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(/[ ,\/]+/).filter(Boolean).map(Number); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
    const lin = c => { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); };
    const L = c => 0.2126 * lin(c.r) + 0.7152 * lin(c.g) + 0.0722 * lin(c.b); const over = (f, b) => ({ r: f.r * f.a + b.r * (1 - f.a), g: f.g * f.a + b.g * (1 - f.a), b: f.b * f.a + b.b * (1 - f.a), a: 1 });
    const ratio = (a, b) => { const x = L(a), y = L(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
    const bgOf = el => { const chain = []; let e = el; while (e) { const cs = getComputedStyle(e); const c = parse(cs.backgroundColor); if (c && c.a > 0) chain.push(c); if (c && c.a === 1) break; e = e.parentElement; } let base = { r: 255, g: 255, b: 255, a: 1 }; if (!chain.length || chain[chain.length - 1].a < 1) base = parse(getComputedStyle(document.body).backgroundColor) || base; if (base.a < 1) base = { r: 255, g: 255, b: 255, a: 1 }; for (let i = chain.length - 1; i >= 0; i--) base = over(chain[i], base); return base; };
    const opac = el => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) o *= parseFloat(getComputedStyle(e).opacity); return o; };
    const bad = [], seen = {}; let n = 0, minR = 99;
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    while (w.nextNode()) {
      const t = w.currentNode, p = t.parentElement; if (!p || ["SCRIPT", "STYLE"].includes(p.tagName) || ["title", "desc"].includes(p.tagName.toLowerCase())) continue; const txt = t.nodeValue.trim(); if (!txt) continue;
      const rg = document.createRange(); rg.selectNodeContents(t); const rc = [...rg.getClientRects()].filter(r => r.width > 0 && r.height > 0); if (!rc.length) continue;
      { const dt = p.closest("details"); if (dt && !dt.open && !p.closest("summary")) continue; }
      let vis = true; for (let e = p; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e); if (cs.display === "none" || cs.visibility === "hidden" || e.hidden) { vis = false; break; } } if (!vis) continue;
      const cs = getComputedStyle(p); const svg = !!p.closest("svg"); const fg = parse(svg ? cs.fill : cs.color); if (!fg) continue; fg.a *= opac(p);
      const bg = bgOf(svg ? p.closest("svg").parentElement : p); const f2 = over(fg, bg); const r = ratio(f2, bg); const size = parseFloat(cs.fontSize), bold = parseInt(cs.fontWeight) >= 700; const large = size >= 24 || (size >= 18.66 && bold);
      const need = large ? 3 : 4.5; n++; minR = Math.min(minR, r);
      if (r < need) { const key = (p.className && p.className.baseVal !== undefined ? p.className.baseVal : p.className) + "|" + txt.slice(0, 24); if (!seen[key]) { seen[key] = 1; bad.push({ txt: txt.slice(0, 40), ratio: +r.toFixed(2), need, size, cls: String(p.className && p.className.baseVal !== undefined ? p.className.baseVal : p.className).slice(0, 40) }); } }
    }
    // chart marks vs card surface
    const marks = {}, surface = parse(getComputedStyle(document.querySelector(".card.vz, .card") || document.body).backgroundColor) || { r: 255, g: 255, b: 255, a: 1 };
    document.querySelectorAll("svg.vz-svg path, svg.vz-svg rect, svg.vz-svg circle, svg.vz-svg polygon").forEach(el => {
      if (el.closest("pattern, defs")) return; const cs = getComputedStyle(el); const cls = el.getAttribute("class") || el.tagName; if (/vz-hit|vz-grid/.test(cls)) return;
      const f = cs.fill && !cs.fill.startsWith("url") && cs.fill !== "none" ? parse(cs.fill) : null, s = cs.stroke && cs.stroke !== "none" && !cs.stroke.startsWith("url") ? parse(cs.stroke) : null; const pat = (cs.fill || "").startsWith("url") || el.getAttribute("fill") && el.getAttribute("fill").startsWith("url");
      const fo = parseFloat(cs.fillOpacity), so = parseFloat(cs.strokeOpacity); const fr = f && f.a * fo > 0.5 ? ratio(over({ ...f, a: f.a * fo }, surface), surface) : null, sr = s && parseFloat(cs.strokeWidth) > 0.5 ? ratio(over({ ...s, a: s.a * so * opac(el) }, surface), surface) : null;
      const k = cls + "|" + cs.fill + "|" + cs.stroke; if (!marks[k]) marks[k] = { cls, fill: cs.fill, stroke: cs.stroke, fillRatio: fr && +fr.toFixed(2), strokeRatio: sr && +sr.toFixed(2), pattern: !!pat, opacityFill: fo };
    });
    return { nTextNodes: n, minTextRatio: +minR.toFixed(2), badText: bad, marks: Object.values(marks) };
  },
  aria: () => {
    const out = { svgs: 0, noRole: [], noLabel: [], cards: 0, noTableBtn: [], badTableBtn: [], hits: 0, smallHits: 0, vars: {} };
    document.querySelectorAll("svg.vz-svg").forEach(s => { out.svgs++; if (s.getAttribute("role") !== "img") out.noRole.push(s.getAttribute("aria-label")); const l = s.getAttribute("aria-label"); if (!l || l.length < 15) out.noLabel.push(l); });
    document.querySelectorAll("section.vz").forEach(c => { out.cards++; const b = c.querySelector("button.vz-tb"); if (!b) out.noTableBtn.push(c.id || c.querySelector("h3") && c.querySelector("h3").textContent); else { const ctl = b.getAttribute("aria-controls"); if (!document.getElementById(ctl) || b.getAttribute("aria-expanded") === null || !b.getAttribute("aria-label")) out.badTableBtn.push(ctl); } });
    document.querySelectorAll("button, [role=button], a, input, select, textarea").forEach(e => { const r = e.getBoundingClientRect(); if (r.width === 0 || r.height === 0) return; out.hits++; if (Math.min(r.width, r.height) < 43.5 && !e.closest("svg")) out.smallHits++; });
    return out;
  }
};
async function snap(st, tabKey, w, dark) {
  const { ctx, page, errs, net, dialogs } = await newPage(browser, { w, dark, D: st.D || null, today: /^stale/.test(st.name) ? "real" : undefined });
  if (st.synth) { await tab(page, "Setup"); await page.click(`button[data-a="${st.synth}"]`); }
  if (st.verdict) await page.evaluate(v => Object.keys(v).forEach(k => window.RCLApp.setVerdict(k, v[k])), st.verdict);
  await tab(page, TABS[tabKey]);
  if (st.synth) { await page.click('button[data-a="src"][data-v="synth"]').catch(() => {}); await page.click('button[data-a="sbw"][data-v="36"]').catch(() => {}); }
  if (tabKey === "fore") await waitDone(page).catch(() => {}); else await page.waitForTimeout(800);
  await page.evaluate(() => { const t = document.getElementById("toastHost"); if (t) t.innerHTML = ""; }); await page.waitForTimeout(200);
  const file = path.join(RAW, `${tabKey}_${st.name}_${w}_${dark ? "dark" : "light"}.png`); await page.screenshot({ path: file, fullPage: true });
  const m = await page.evaluate(() => ({ over: document.documentElement.scrollWidth > document.documentElement.clientWidth + 1, h1: (document.querySelector("h1") || {}).textContent || "", honest: (() => { const e = document.querySelector(".vz-honest"); if (!e) return null; const r = e.getBoundingClientRect(); const cs = getComputedStyle(e); return { visible: r.width > 0 && r.height > 0 && cs.display !== "none" && cs.visibility !== "hidden", top: Math.round(r.top + window.scrollY), vh: window.innerHeight, text: e.innerText.replace(/\s+/g, " ") }; })(), note: !!document.querySelector(".vz-note"), noteText: (document.querySelector(".vz-note") || {}).textContent || "", fullText: document.body.innerText, aria: [...document.querySelectorAll("[aria-label]")].map(e => e.getAttribute("aria-label")).join(" || ") }));
  const words = await page.evaluate(inPage.words), con = await page.evaluate(inPage.contrast), ar = await page.evaluate(inPage.aria);
  const rec = { state: st.name, tab: tabKey, w, dark, file: path.basename(file), ...m, words: words.words, chartWords: words.chartWords, navWords: words.navWords, textSample: words.text.slice(0, 600), contrast: con, aria: ar, errs, net, dialogs };
  delete rec.fullText; rec.causal = (m.fullText + " " + m.aria + " " + words.text).match(/\b(cause[sd]?|causing|because|due to|leads? to|led to|result(?:s|ed)? (?:from|in)|improv(?:e|es|ed|ing)|reduc(?:e|es|ed|ing)|boost(?:s|ed)?|impact(?:s|ed)?|effects? of|thanks to|works?|prove[sd]?|proof|significant)\b/gi) || [];
  await ctx.close(); return rec;
}
for (const st of STATES) for (const tk of Object.keys(TABS)) for (const w of [390, 1280]) {
  const key = `${tk}_${st.name}_${w}`; if (filter && !key.includes(filter)) continue;
  const L = await snap(st, tk, w, false), Dk = await snap(st, tk, w, true); M.screens.push(L, Dk);
  // composite light | dark
  const page = await (await browser.newContext({ viewport: { width: w === 390 ? 820 : 2600, height: 900 } })).newPage();
  const b64 = f => "data:image/png;base64," + fs.readFileSync(path.join(RAW, f)).toString("base64");
  await page.setContent(`<body style="margin:0;background:#888;display:flex;gap:8px;align-items:flex-start"><div><div style="font:14px sans-serif;color:#fff;padding:2px">${key} LIGHT</div><img src="${b64(L.file)}" style="width:${w === 390 ? 390 : 1280}px"></div><div><div style="font:14px sans-serif;color:#fff;padding:2px">${key} DARK</div><img src="${b64(Dk.file)}" style="width:${w === 390 ? 390 : 1280}px"></div></body>`);
  await page.waitForTimeout(150); await page.screenshot({ path: path.join(OUT, key + ".png"), fullPage: true }); await page.context().close();
  console.log("shot", key, "words", L.words, "badText", L.contrast.badText.length + "/" + Dk.contrast.badText.length, "errs", L.errs.length + Dk.errs.length, "over", L.over || Dk.over);
}
fs.writeFileSync(path.join(OUT, "ux_metrics.json"), JSON.stringify(M)); await browser.close();
