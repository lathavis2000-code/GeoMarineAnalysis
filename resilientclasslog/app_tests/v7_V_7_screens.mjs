// Verifier step 7: phone width, dark mode, words per screen (independent counter), screenshots.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const wcA = s => L.words(s);                                             // every visible token with a letter or digit
const wcB = s => (s.replace(/^(My data|Demo)\n/gm, "").match(/[A-Za-z][A-Za-z'’-]*/g) || []).length;   // letter words only, switch labels removed
const rows = [];
async function counts(p, label) {
  for (const t of ["resil", "fore"]) {
    await L.tab(p, t); const tx = await L.txt(p);
    const o = { label, tab: t, A: wcA(tx), B: wcB(tx) };
    if (t === "fore") { const had = await p.locator("[data-a=trend]").count(); if (had) { await L.setTrend(p, true); const tt = await L.txt(p); o.trendA = wcA(tt); o.trendB = wcB(tt); await L.setTrend(p, false); } }
    rows.push(o); console.log(JSON.stringify(o));
  }
}
for (const cfg of [{ w: 390, dark: false }, { w: 390, dark: true }, { w: 1280, dark: true }]) {
  const { page: p, errs } = await L.open(b, { time: "2026-12-02T10:00:00", w: cfg.w, dark: cfg.dark });
  const tag = `${cfg.w}${cfg.dark ? "d" : "l"}`;
  await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
  await L.story20(p);
  await counts(p, `real20 ${tag}`);
  await L.tab(p, "resil"); await L.shot(p, `${tag}_real_resil`, true);
  await L.tab(p, "fore"); await L.shot(p, `${tag}_real_fore_avg`, true); await L.setTrend(p, true); await L.shot(p, `${tag}_real_fore_trend`, true); await L.setTrend(p, false);
  await L.demo(p, { n: 200, w: 40, seed: 7, world: "falling" });
  await counts(p, `demo200 falling ${tag}`);
  await L.tab(p, "fore"); await L.setTrend(p, true); await L.shot(p, `${tag}_demo_fore_trend`, true); await L.setTrend(p, false);
  if (cfg.w === 390 && !cfg.dark) {
    await L.tab(p, "setup"); await L.shot(p, `${tag}_demo_setup`, true);
    await L.tab(p, "insights"); await L.shot(p, `${tag}_demo_insights`, true);
    await L.tab(p, "log"); await L.shot(p, `${tag}_demo_log`, true);
    await L.tab(p, "history"); await L.shot(p, `${tag}_demo_history`, false);
  }
  const overflow = await p.evaluate(() => document.documentElement.scrollWidth > window.innerWidth + 1);
  console.log(tag, "horizontal overflow:", overflow, "errs", errs);
  await p.context().close();
}
await b.close();
