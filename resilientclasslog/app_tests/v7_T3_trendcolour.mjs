// v7 TESTER 3: colour of the new Trend view mark and the source switch (not covered by the v6 colour suites, which predate --trend).
import { chromium, parseCss, dist, contrast } from "./adv_v6_lib.mjs";
import { open, tab, chk, note, done } from "./v7_T3_lib.mjs";
const b = await chromium.launch(); const kinds = ["normal", "protan", "deutan", "tritan"];
for (const dark of [false, true]) {
  const { ctx, page: p } = await open(b, { w: 1280, dark });
  await p.evaluate(() => { RCLApp.loadMine("rich"); RCLApp.setToday(RCLApp.state().entries.map(e => e.date).sort().pop()); }); await tab(p, "fore");
  const has = await p.$("[data-a=trend]"); chk(`TC trend toggle present (${dark ? "dark" : "light"})`, !!has, "no toggle on rich fixture");
  if (has) await p.click("[data-a=trend]");
  const c = await p.evaluate(() => { const cs = s => { const e = document.querySelector(s); return e ? getComputedStyle(e) : null; }; const root = getComputedStyle(document.documentElement); const paint = v => { const d = document.createElement("div"); d.style.color = v; document.body.appendChild(d); const o = getComputedStyle(d).color; d.remove(); return o; };
    const tok = n => paint(root.getPropertyValue(n).trim());
    return { trendLine: cs(".m-tline") && cs(".m-tline").stroke, trendTok: tok("--trend"), accent: tok("--accent"), ai1: tok("--ai1"), ai2: tok("--ai2"), ai3: tok("--ai3"), eh: tok("--eh"), es: tok("--es"), ex: tok("--ex"), surface: tok("--surface"), logged: cs(".m-lline, .m-dot") && cs(".m-lline, .m-dot").stroke, dash: cs(".m-tline") && cs(".m-tline").strokeDasharray, legendTrend: !!document.querySelector("[data-legend=trend]"), marks: [...new Set([...document.querySelectorAll("[data-chart=use] [data-mark]")].map(e => e.dataset.mark))].join(","), legends: [...document.querySelectorAll("[data-chart=use] [data-legend]")].map(e => e.dataset.legend).join(","),
      subj: Object.fromEntries(["--s-ela", "--s-math", "--s-science", "--s-social-studies", "--s-world-languages", "--s-arts", "--s-cte", "--s-special-ed", "--s-other"].map(n => [n, tok(n)])) }; });
  const T = parseCss(c.trendTok).rgb, S = parseCss(c.surface).rgb, tag = dark ? "dark" : "light";
  chk(`TC trend contrast vs surface >= 3 (${tag})`, contrast(T, S) >= 3, contrast(T, S).toFixed(2));
  note(`${tag}: trend ${c.trendTok} contrast ${contrast(T, S).toFixed(2)}; computed line stroke ${c.trendLine}; dasharray ${c.dash}; marks ${c.marks}; legend ${c.legends}`);
  chk(`TC trend line colour == --trend and no dash (${tag})`, c.trendLine === c.trendTok && (!c.dash || c.dash === "none"), `${c.trendLine} vs ${c.trendTok}, dash ${c.dash}`);
  for (const [name, tok] of Object.entries({ accent: c.accent, ai1: c.ai1, ai2: c.ai2, ai3: c.ai3, eh: c.eh, es: c.es, ex: c.ex, ...c.subj })) { const o = parseCss(tok).rgb; let m = [1e9, ""]; for (const k of kinds) { const d = dist(T, o, k); if (d < m[0]) m = [d, k]; }
    note(`${tag}: trend vs ${name} min simulated distance ${m[0].toFixed(1)} (${m[1]})`); if (name === "accent") chk(`TC trend vs Recent-average accent distinguishable under CVD >= 8 (${tag})`, m[0] >= 8, `${m[0].toFixed(1)} (${m[1]})`); if (/^(eh|es|ex)$/.test(name)) chk(`TC trend vs effect ${name} >= 8 (${tag})`, m[0] >= 8, `${m[0].toFixed(1)} (${m[1]})`); }
  await ctx.close();
}
await b.close(); process.exit(done("v7_T3_trendcolour") ? 1 : 0);
