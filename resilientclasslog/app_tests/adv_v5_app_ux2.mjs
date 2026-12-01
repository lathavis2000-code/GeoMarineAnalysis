// TESTER: keyboard / focus / reduced motion / colour-vision simulation / chart honesty (scale, aria vs analysis) / table fallbacks. SYNTHETIC. Run: node app_tests/adv_v5_app_ux2.mjs
import fs from "fs"; import path from "path";
import { chromium, newPage, tab, waitDone, fx, here } from "./adv_v5_lib.mjs";
const OUT = path.join(here, "shots_adv_v5"); fs.mkdirSync(OUT, { recursive: true }); const RAW = process.env.ADV_RAW || path.join(OUT, "raw"); fs.mkdirSync(RAW, { recursive: true });
const browser = await chromium.launch(); let fails = 0; const R = {};
const ok = (c, m, extra) => { console.log((c ? "PASS " : "FAIL ") + m + (!c && extra ? "  [" + extra + "]" : "")); if (!c) { fails++; (R.failures = R.failures || []).push(m + (extra ? " [" + extra + "]" : "")); } };
// ---- colour math
const hex = h => { h = h.trim().replace("#", ""); return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
const lin = c => { c /= 255; return c <= 0.04045 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }; const unlin = v => 255 * (v <= 0.0031308 ? 12.92 * v : 1.055 * Math.pow(v, 1 / 2.4) - 0.055);
const MAT = { normal: [[1, 0, 0], [0, 1, 0], [0, 0, 1]], protan: [[0.152286, 1.052583, -0.204868], [0.114503, 0.786281, 0.099216], [-0.003882, -0.048116, 1.051998]], deutan: [[0.367322, 0.860646, -0.227968], [0.280085, 0.672501, 0.047413], [-0.011820, 0.042940, 0.968881]], tritan: [[1.255528, -0.076749, -0.178779], [-0.078411, 0.930809, 0.147602], [0.004733, 0.691367, 0.303900]], achroma: [[0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722], [0.2126, 0.7152, 0.0722]] };
const sim = (rgb, k) => { const l = rgb.map(lin), m = MAT[k]; return m.map(r => Math.min(255, Math.max(0, unlin(Math.min(1, Math.max(0, r[0] * l[0] + r[1] * l[1] + r[2] * l[2])))))); };
const lab = rgb => { const [r, g, b] = rgb.map(lin); const X = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047, Y = 0.2126 * r + 0.7152 * g + 0.0722 * b, Z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883; const f = t => t > 216 / 24389 ? Math.cbrt(t) : (24389 / 27 * t + 16) / 116; return [116 * f(Y) - 16, 500 * (f(X) - f(Y)), 200 * (f(Y) - f(Z))]; };
const dE = (a, b) => Math.hypot(...lab(a).map((v, i) => v - lab(b)[i]));
const relL = rgb => { const [r, g, b] = rgb.map(lin); return 0.2126 * r + 0.7152 * g + 0.0722 * b; }; const cr = (a, b) => { const x = relL(a), y = relL(b); return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05); };
// ---- 1. tokens: contrast, ramp L*, CVD pairs (both themes)
{
  for (const dark of [false, true]) {
    const { page, ctx } = await newPage(browser, { D: fx("struct40"), dark }); await tab(page, "Resilience");
    const t = await page.evaluate(() => { const cs = getComputedStyle(document.documentElement); const o = {}; ["--surface", "--bg", "--ink", "--muted", "--eh", "--es", "--ex", "--u0", "--ut", "--u1", "--u2", "--u3", "--focus", "--accent", "--line", "--pu1", "--pu2", "--pes", "--pex"].forEach(k => o[k] = cs.getPropertyValue(k).trim()); return o; });
    const th = dark ? "dark" : "light"; const S = hex(t["--surface"]);
    const rows = {}; for (const k of ["--eh", "--es", "--ex", "--u0", "--ut", "--u1", "--u2", "--u3", "--muted", "--focus", "--ink"]) rows[k] = +cr(hex(t[k]), S).toFixed(2); R["contrast_vs_surface_" + th] = rows;
    ok(rows["--ink"] >= 4.5 && rows["--muted"] >= 4.5, `${th}: text tokens ink/muted >= 4.5:1 on surface (${rows["--ink"]}, ${rows["--muted"]})`);
    for (const k of ["--eh", "--es", "--ex", "--u1", "--u2", "--u3", "--focus"]) ok(rows[k] >= 3, `${th}: mark/focus token ${k} ${t[k]} >= 3:1 vs surface`, "" + rows[k]);
    for (const k of ["--u0", "--ut"]) ok(rows[k] >= 3, `${th}: usage token ${k} ${t[k]} >= 3:1 vs surface as a flat fill (docs/14 section 2 requirement; coder notes it fails and relies on outline)`, "" + rows[k]);
    const ramp = ["--u0", "--u1", "--u2", "--u3"].map(k => lab(hex(t[k]))[0]); const steps = ramp.slice(1).map((v, i) => Math.abs(v - ramp[i])); R["ramp_Lstar_" + th] = ramp.map(v => +v.toFixed(1));
    ok(steps.every(s => s >= 12), `${th}: usage ramp u0..u3 L* steps >= 12 (${steps.map(s => s.toFixed(1)).join(", ")})`);
    const ordered = th === "light" ? ramp.every((v, i) => i === 0 || v < ramp[i - 1]) : ramp.every((v, i) => i === 0 || v > ramp[i - 1] ? true : true);
    for (const k of ["normal", "protan", "deutan", "tritan", "achroma"]) {
      const c = ["--eh", "--es", "--ex"].map(n => sim(hex(t[n]), k)); const dl = [[0, 1], [1, 2], [0, 2]].map(([i, j]) => Math.abs(lab(c[i])[0] - lab(c[j])[0])), de = [[0, 1], [1, 2], [0, 2]].map(([i, j]) => dE(c[i], c[j]));
      R[`cvd_${th}_${k}`] = { dL: dl.map(v => +v.toFixed(1)), dE: de.map(v => +v.toFixed(1)) };
      ok(Math.min(...dl) >= 15, `${th} ${k}: colour alone separates helped/same/hindered by >= 15 L* (min ${Math.min(...dl).toFixed(1)}; min dE ${Math.min(...de).toFixed(1)}); spec allows a glyph instead (checked in section 2)`, JSON.stringify(R[`cvd_${th}_${k}`]));
    }
    await ctx.close();
  }
}
// ---- 2. category glyph + pattern per category (not colour alone) in the DOM
{
  const { page, ctx } = await newPage(browser, { D: fx("struct40"), w: 390 }); await tab(page, "Resilience");
  const g = await page.evaluate(() => { const svg = [...document.querySelectorAll("svg.vz-svg")].find(s => /How it seemed/.test(s.getAttribute("aria-label") || "")); if (!svg) return null; const fills = [...svg.querySelectorAll("rect, path")].map(r => getComputedStyle(r).fill || r.getAttribute("fill") || ""); const patterns = [...new Set(fills.filter(f => f.startsWith("url")))]; const glyphs = svg.querySelectorAll("path, polygon, circle, text").length; const leg = [...document.querySelectorAll(".vz-legend")].map(l => [...l.querySelectorAll("span.wc")].map(sp => ({ t: sp.textContent.trim(), glyph: !!sp.querySelector("svg") && sp.querySelector("svg").innerHTML.length > 20 }))); return { nPatterns: patterns.length, patterns, glyphs, leg }; });
  R.glyph_pattern = g; ok(!!g && g.nPatterns >= 2, "effect stacked bars use distinct fill patterns (>=2 pattern fills besides the flat colour)", JSON.stringify(g)); ok(!!g && g.leg.flat().every(x => x.glyph), "every legend entry carries a glyph", JSON.stringify(g && g.leg)); await ctx.close();
}
// ---- 3. CVD screenshot simulation composite (Resilience, struct40, 390)
{
  const { page, ctx } = await newPage(browser, { D: fx("struct40"), w: 390 }); await tab(page, "Resilience"); await page.waitForTimeout(500);
  const shots = {};
  for (const k of ["normal", "protan", "deutan", "tritan", "achroma"]) {
    await page.evaluate(([k, m]) => { let s = document.getElementById("cvdf"); if (s) s.remove(); if (k === "normal") { document.documentElement.style.filter = ""; return; } const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.id = "cvdf"; svg.setAttribute("width", "0"); svg.setAttribute("height", "0"); svg.style.position = "absolute"; const v = m.flat(); svg.innerHTML = `<filter id="cvd" color-interpolation-filters="linearRGB"><feColorMatrix type="matrix" values="${v[0]} ${v[1]} ${v[2]} 0 0 ${v[3]} ${v[4]} ${v[5]} 0 0 ${v[6]} ${v[7]} ${v[8]} 0 0 0 0 0 1 0"/></filter>`; document.body.appendChild(svg); document.documentElement.style.filter = "url(#cvd)"; }, [k, MAT[k]]);
    await page.waitForTimeout(150); const f = path.join(RAW, `cvd_${k}.png`); await page.screenshot({ path: f, clip: { x: 0, y: 860, width: 390, height: 1100 }, fullPage: true }); shots[k] = f;
  }
  const p2 = await (await browser.newContext({ viewport: { width: 2000, height: 900 } })).newPage();
  await p2.setContent(`<body style="margin:0;background:#888;display:flex;gap:6px;align-items:flex-start">${Object.entries(shots).map(([k, f]) => `<div><div style="font:14px sans-serif;color:#fff">${k}</div><img src="data:image/png;base64,${fs.readFileSync(f).toString("base64")}" style="width:390px"></div>`).join("")}</body>`); await p2.waitForTimeout(200); await p2.screenshot({ path: path.join(OUT, "cvd_simulation_390.png"), fullPage: true }); await ctx.close();
}
// ---- 4. keyboard: focus order, focus visibility, chart arrow keys, Esc, table toggles
for (const tk of ["Forecast", "Resilience"]) {
  const { page, ctx, errs } = await newPage(browser, { D: fx("struct40"), w: 390 }); await tab(page, tk); if (tk === "Forecast") await waitDone(page); await page.evaluate(() => document.activeElement && document.activeElement.blur()); await page.mouse.click(1, 1);
  const seq = []; for (let i = 0; i < 90; i++) { await page.keyboard.press("Tab"); const d = await page.evaluate(() => { const e = document.activeElement; if (!e || e === document.body) return null; const r = e.getBoundingClientRect(), cs = getComputedStyle(e); const ring = (cs.outlineStyle !== "none" && parseFloat(cs.outlineWidth) > 0) || (cs.boxShadow && cs.boxShadow !== "none"); const svgHit = e.classList && e.classList.contains("vz-hit"); let fr = null; if (svgHit) { const cs2 = getComputedStyle(e); fr = cs2.stroke !== "none" || cs2.outlineStyle !== "none"; } return { tag: e.tagName.toLowerCase(), label: (e.getAttribute("aria-label") || e.textContent || "").trim().slice(0, 28), y: Math.round(r.top + window.scrollY), x: Math.round(r.left), ring: !!ring, hit: svgHit, w: Math.round(r.width), h: Math.round(r.height) }; }); if (!d) break; seq.push(d); if (seq.length > 3 && seq[0].label === d.label && seq.length > 10) break; }
  R["focus_seq_" + tk] = seq.map(s => `${s.tag}:${s.label}@${s.y}`); const noRing = seq.filter(s => !s.ring && !s.hit).map(s => s.label);
  ok(seq.length >= 8, `${tk}: keyboard reaches ${seq.length} focus stops`); ok(noRing.length === 0, `${tk}: every focus stop shows a focus indicator (outline/box-shadow)`, noRing.join(",").slice(0, 120));
  const ys = seq.filter(s => s.tag !== "circle").map(s => s.y); let inversions = 0; for (let i = 1; i < ys.length; i++) if (ys[i] + 5 < ys[i - 1]) inversions++; R["focus_inversions_" + tk] = inversions;
  ok(inversions <= 1, `${tk}: focus order follows reading order top to bottom (${inversions} upward jumps; the bottom tab bar is last in DOM)`, JSON.stringify(R["focus_seq_" + tk].slice(0, 14)));
  const small = seq.filter(s => !s.hit && Math.min(s.w, s.h) < 43.5).map(s => s.label + ":" + s.w + "x" + s.h); ok(small.length === 0, `${tk}: touch targets >= 44 px`, small.join(",").slice(0, 160));
  // chart keys
  const hasHit = await page.$("circle.vz-hit"); if (hasHit) {
    await page.focus("circle.vz-hit[tabindex='0']"); const a0 = await page.evaluate(() => document.activeElement.getAttribute("aria-label")); await page.keyboard.press("ArrowRight"); const a1 = await page.evaluate(() => document.activeElement.getAttribute("aria-label")); await page.keyboard.press("ArrowRight"); const a2 = await page.evaluate(() => document.activeElement.getAttribute("aria-label")); await page.keyboard.press("ArrowLeft"); await page.keyboard.press("ArrowLeft"); const a3 = await page.evaluate(() => document.activeElement.getAttribute("aria-label"));
    ok(a0 !== a1 && a2 !== a1 && a3 === a0, `${tk}: ArrowRight/ArrowLeft move along the series (${a0} -> ${a1} -> ${a2} -> back ${a3})`); await page.keyboard.press("End"); const a4 = await page.evaluate(() => document.activeElement.getAttribute("aria-label")); R["End_key_" + tk] = a4; await page.keyboard.press("Enter"); const tip = await page.evaluate(() => { const e = document.getElementById("vzTip"); return e && !e.hidden ? e.textContent : null; }); ok(!!tip, `${tk}: Enter shows the value chip (live region): ${tip}`); const live = await page.evaluate(() => { const e = document.getElementById("vzTip"); return e && [e.getAttribute("role"), e.getAttribute("aria-live")]; }); ok(live && live[1] === "polite", `${tk}: value chip is an aria-live polite status`);
    await page.keyboard.press("Escape"); const hid = await page.evaluate(() => { const e = document.getElementById("vzTip"); return !e || e.hidden; }); ok(hid, `${tk}: Esc clears the value chip`);
  }
  // table toggles by keyboard
  const nTb = (await page.$$("button.vz-tb")).length; let tbOk = 0; const tb = { length: nTb }; for (let ti = 0; ti < nTb; ti++) { const b = (await page.$$("button.vz-tb"))[ti]; await b.focus(); await page.keyboard.press("Enter"); const b2 = (await page.$$("button.vz-tb"))[ti]; const st = await b2.getAttribute("aria-expanded"); const id = await b2.getAttribute("aria-controls"); const info = await page.evaluate(id => { const e = document.getElementById(id); return e && !e.hidden ? { rows: e.querySelectorAll("tr").length, th: e.querySelectorAll("th").length, cap: !!e.querySelector("caption") || !!e.getAttribute("aria-label") } : null; }, id); if (st === "true" && info && info.rows > 1 && info.th > 0) tbOk++; }
  ok(tb.length > 0 && tbOk === tb.length, `${tk}: all ${tb.length} table toggles open a real table (rows+header cells) via keyboard`, `${tbOk}/${tb.length}`);
  ok(errs.length === 0, `${tk}: keyboard session without console errors`); await ctx.close();
}
// ---- 5. info sheet by keyboard, <= 6 lines
{ const { page, ctx } = await newPage(browser, { D: fx("struct40"), w: 390 }); await tab(page, "Forecast"); await page.focus("details.vz-info summary"); await page.keyboard.press("Enter"); const n = await page.evaluate(() => { const d = document.querySelector("details.vz-info"); return { open: d.open, lines: d.querySelectorAll("li").length }; }); ok(n.open && n.lines <= 6, `info sheet opens by keyboard and has ${n.lines} (<= 6) lines`); await ctx.close(); }
// ---- 6. reduced motion
{
  const probe = () => { let anim = 0, trans = 0, samples = []; document.querySelectorAll("*").forEach(e => { const cs = getComputedStyle(e); if (cs.animationName !== "none" && parseFloat(cs.animationDuration) > 0) { anim++; samples.push(e.tagName + "." + String(e.className && e.className.baseVal !== undefined ? e.className.baseVal : e.className).slice(0, 20) + ":" + cs.animationName); } const d = cs.transitionDuration.split(",").map(parseFloat); if (d.some(v => v > 0.011)) trans++; }); return { anim, trans, samples: samples.slice(0, 4) }; };
  const res = {}; for (const reduced of [false, true]) { const { page, ctx } = await newPage(browser, { D: fx("rich8x52"), w: 390, reduced }); await tab(page, "Forecast"); await page.waitForTimeout(150); res[reduced ? "reduced" : "normal"] = await page.evaluate(probe); await waitDone(page); res[(reduced ? "reduced" : "normal") + "_after"] = await page.evaluate(probe); await ctx.close(); }
  R.motion = res; ok(res.reduced.anim === 0 && res.reduced_after.anim === 0, "prefers-reduced-motion: no running CSS animations (normal run had " + res.normal.anim + ")", JSON.stringify(res.reduced));
  ok(res.reduced.trans === 0 && res.reduced_after.trans === 0, "prefers-reduced-motion: no CSS transitions > 10 ms (normal run had " + res.normal.trans + ")", JSON.stringify(res.reduced));
  const html = fs.readFileSync(path.join(here, "../starter/ai_class_log_v5_proposed.html"), "utf8"); ok(/prefers-reduced-motion/.test(html), "stylesheet contains a prefers-reduced-motion rule"); ok(!/requestAnimationFrame|\.animate\(/.test(html.replace(/RCLFORE[\s\S]*?END RCLFORE/, "")), "no JS-driven animation (rAF / Web Animations) outside the model block");
}
// ---- 7. chart honesty: band extents vs axis and vs aria and vs analysis; truth line only in sandbox
{
  const { page, ctx } = await newPage(browser, { D: fx("struct40"), w: 1280 }); await tab(page, "Forecast"); await waitDone(page);
  for (const h of ["4 wk", "8 wk"]) {
    await page.click(`button:has-text("${h}")`); await page.waitForTimeout(150);
    const g = await page.evaluate(() => {
      const svg = document.querySelector("svg.vz-svg"); const aria = svg.getAttribute("aria-label"); const y0 = [...svg.querySelectorAll("text")].find(t => t.textContent === "0%"), y1 = [...svg.querySelectorAll("text")].find(t => t.textContent === "100%"); if (!y0 || !y1) return { aria, none: true };
      const Y0 = +y0.getAttribute("y") - 4, Y1 = +y1.getAttribute("y") - 4; const val = y => (Y0 - y) / (Y0 - Y1); const nums = p => (p.getAttribute("d").match(/-?\d+\.?\d*/g) || []).map(Number);
      const out = { aria, Y0, Y1 }; ["vz-fan80", "vz-fan50", "vz-fanline"].forEach(c => { const p = svg.querySelector("." + c.replace(" ", ".")); if (!p) { out[c] = null; return; } const n = nums(p), ys = n.filter((v, i) => { /* command letters stripped: pairs x,y */ return i % 2 === 1; }); out[c] = { lo: +val(Math.max(...ys)).toFixed(3), hi: +val(Math.min(...ys)).toFixed(3) }; });
      out.hatch = !!svg.querySelector("rect[fill^='url']"); out.truth = svg.querySelectorAll(".vz-truth").length; out.nowLine = !!svg.querySelector(".vz-now"); return out;
    });
    R["fan_geometry_" + h] = g; const m = /median (\d+) percent, 80 percent range (\d+) to (\d+)/.exec(g.aria || ""); if (m && g["vz-fan80"]) { const lo = +m[2] / 100, hi = +m[3] / 100; ok(g["vz-fan80"].lo <= lo + 0.06 && g["vz-fan80"].hi >= hi - 0.06 && g["vz-fan80"].lo >= -0.001 && g["vz-fan80"].hi <= 1.001, `${h}: drawn 80% band spans [${g["vz-fan80"].lo}, ${g["vz-fan80"].hi}] consistent with stated range ${lo}-${hi} (block pooled), inside the 0-100% axis`); ok(g["vz-fan50"] && g["vz-fan50"].lo >= g["vz-fan80"].lo - 0.001 && g["vz-fan50"].hi <= g["vz-fan80"].hi + 0.001, `${h}: 50% band nested inside 80% band`); }
    ok(g.hatch, `${h}: forecast region is hatched (to show it is not observed)`); ok(g.truth === 0, `${h}: no truth line on real data`);
    const an = await page.evaluate(() => { const A = window.RCLApp.analysis, k = Object.keys(A.cache).find(x => A.cache[x].status === "done"); const r = A.cache[k].result; const p = r.targets["U-A"].pool; return p ? { b4: p.block4.q, b8: p.block8.q } : null; });
    if (an && m) { const q = h.startsWith("4") ? an.b4 : an.b8; ok(Math.abs(Math.round(100 * q[2]) - +m[1]) <= 1 && Math.abs(Math.round(100 * q[0]) - +m[2]) <= 1 && Math.abs(Math.round(100 * q[4]) - +m[3]) <= 1, `${h}: aria numbers equal the analysis result (${m[1]} (${m[2]}-${m[3]}) vs ${Math.round(100 * q[2])} (${Math.round(100 * q[0])}-${Math.round(100 * q[4])}))`); }
    // table equals data
    await page.click('button.vz-tb[aria-controls="t-fu"]').catch(() => {}); const tbl = await page.evaluate(() => { const e = document.getElementById("t-fu"); return e ? e.innerText.replace(/\s+/g, " ").slice(0, 300) : ""; }); R["table_fu_" + h] = tbl; ok(/\d/.test(tbl), `${h}: usage table fallback has numbers: ${tbl.slice(0, 100)}`); await page.click('button.vz-tb[aria-controls="t-fu"]').catch(() => {});
  }
  await ctx.close();
  const s = await newPage(browser, { w: 1280 }); await tab(s.page, "Setup"); await s.page.click('button[data-a="sb5gen"]'); await tab(s.page, "Forecast"); await s.page.click('button[data-a="src"][data-v="synth"]'); await waitDone(s.page); const sb = await s.page.evaluate(() => ({ truth: document.querySelectorAll("svg.vz-svg .vz-truth").length, banner: !!document.querySelector(".synbanner"), banText: (document.querySelector(".synbanner") || {}).textContent })); R.sandbox_truth = sb; ok(sb.banner && sb.truth > 0, "sandbox: SYNTHETIC ribbon present and the truth line is drawn (sandbox only)", JSON.stringify(sb)); await s.ctx.close();
}
console.log("RESULT_JSON " + JSON.stringify(R)); console.log(fails ? "FAILURES " + fails : "ALL PASSED"); await browser.close(); process.exit(fails ? 1 : 0);
