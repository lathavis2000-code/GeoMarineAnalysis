// adv_v6_colour: own colour-vision-deficiency simulation and contrast of every palette token (9 subjects, AI violet ramp, effect trio), light and dark.
import { chromium, openPage, parseCss, dist, contrast, mk } from "./adv_v6_lib.mjs";
const R = mk("adv_v6_colour"); const b = await chromium.launch();
for (const dark of [false, true]) {
  const { ctx, page } = await openPage(b, { w: 1280, dark });
  const tok = await page.evaluate(() => { const names = []; for (const ss of document.styleSheets) { try { for (const r of ss.cssRules) if (r.style) for (const p of r.style) if (p.startsWith("--")) names.push(p); } catch (e) {} } const cs = getComputedStyle(document.documentElement); const o = {}; [...new Set(names)].forEach(n => { const v = cs.getPropertyValue(n).trim(); o[n] = v; }); return o; });
  // resolve colour values by painting
  const col = await page.evaluate((tok) => { const out = {}; const d = document.createElement("div"); document.body.appendChild(d); for (const [k, v] of Object.entries(tok)) { if (!/^(#|rgb|hsl)/i.test(v)) continue; d.style.color = v; out[k] = getComputedStyle(d).color; } d.remove(); return out; }, tok);
  const C = {}; for (const [k, v] of Object.entries(col)) { const p = parseCss(v); if (p) C[k] = p.rgb; }
  const subj = Object.keys(C).filter(k => /^--s-(?!ink)/.test(k)), effect = ["--eh", "--es", "--ex"].filter(k => C[k]), ai = ["--ai1", "--ai2", "--ai3"].filter(k => C[k]);
  const surface = C["--surface"];
  R.info(`${dark ? "dark" : "light"}: subject tokens ${subj.join(",")}`);
  R.ok(subj.length === 9, `${dark ? "dark" : "light"}: expected 9 subject colour tokens, found ${subj.length}`);
  const minOf = (names, kinds) => { let best = [1e9, ""]; for (let i = 0; i < names.length; i++) for (let j = i + 1; j < names.length; j++) for (const k of kinds) { const d = dist(C[names[i]], C[names[j]], k); if (d < best[0]) best = [d, `${names[i]} vs ${names[j]} (${k})`]; } return best; };
  const kinds = ["normal", "protan", "deutan", "tritan"];
  for (const k of kinds) { const m = minOf(subj, [k]); R.info(`${dark ? "dark" : "light"} subjects min dE*100 ${k}: ${m[0].toFixed(2)} ${m[1]}`); }
  const all = minOf(subj, kinds); R.info(`${dark ? "dark" : "light"} subjects overall min ${all[0].toFixed(2)} ${all[1]}`);
  R.ok(all[0] >= 8, `${dark ? "dark" : "light"}: nine subject colours: minimum simulated distance ${all[0].toFixed(2)} (${all[1]}) is below a conventional 8 (design accepts 4.5)`);
  let cross = [1e9, ""]; for (const s of subj) for (const e of effect.concat(ai)) for (const k of kinds) { const d = dist(C[s], C[e], k); if (d < cross[0]) cross = [d, `${s} vs ${e} (${k})`]; }
  R.info(`${dark ? "dark" : "light"} subject vs effect/AI min ${cross[0].toFixed(2)} ${cross[1]}`);
  const aiMin = minOf(ai.concat(effect), kinds); R.info(`${dark ? "dark" : "light"} AI ramp + effect trio min ${aiMin[0].toFixed(2)} ${aiMin[1]}`);
  const eMin = minOf(effect, kinds); R.info(`${dark ? "dark" : "light"} effect trio min ${eMin[0].toFixed(2)} ${eMin[1]}`);
  const aMin = minOf(ai, kinds); R.info(`${dark ? "dark" : "light"} AI ramp steps min ${aMin[0].toFixed(2)} ${aMin[1]}`);
  for (const s of subj) { const c = contrast(C[s], surface); R.ok(c >= 3, `${dark ? "dark" : "light"} ${s} contrast vs surface ${c.toFixed(2)} < 3`); }
  for (const s of ai.concat(effect)) { const c = contrast(C[s], surface); R.ok(c >= 3, `${dark ? "dark" : "light"} ${s} contrast vs surface ${c.toFixed(2)} < 3`); }
  // AI family hue distinct from every subject colour (normal vision)
  const hue = rgb => { const [r, g, bb] = rgb; const mx = Math.max(r, g, bb), mn = Math.min(r, g, bb), d = mx - mn; if (!d) return -1; let h = mx === r ? ((g - bb) / d) % 6 : mx === g ? (bb - r) / d + 2 : (r - g) / d + 4; return (h * 60 + 360) % 360; };
  R.info(`${dark ? "dark" : "light"} hues AI ${ai.map(a => hue(C[a]).toFixed(0))}; subjects ${subj.map(s => s.slice(4) + ":" + hue(C[s]).toFixed(0))}`);
  await ctx.close();
}
await b.close(); process.exit(R.done() ? 1 : 0);
