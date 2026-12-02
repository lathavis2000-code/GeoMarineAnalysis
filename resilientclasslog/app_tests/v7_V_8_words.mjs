// Verifier: words on screen, class dropdown excluded (its options are not visible text).
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const { page: p } = await L.open(b, { time: "2026-12-02T10:00:00" });
const vis = () => p.evaluate(() => { const app = document.getElementById("app"); let t = app.innerText; app.querySelectorAll("select").forEach(e => { t = t.replace(e.innerText, ""); }); return t; });
const wB = s => (s.replace(/^(My data|Demo)\n/gm, "").match(/[A-Za-z][A-Za-z'’-]*/g) || []).length;
const out = async (l) => { for (const t of ["resil", "fore"]) { await L.tab(p, t); let s = await vis(); let r = `${l} ${t}: tokens=${L.words(s)} letter-words=${wB(s)}`; if (t === "fore" && await p.locator("[data-a=trend]").count()) { await L.setTrend(p, true); const s2 = await vis(); r += ` | trend tokens=${L.words(s2)} letter-words=${wB(s2)}`; await L.setTrend(p, false); } console.log(r); } };
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA"); await L.story20(p); await out("real 20 sessions");
await L.demo(p, { n: 200, w: 40, seed: 7, world: "falling" }); await out("demo 200 falling");
await L.demo(p, { n: 1, w: 12, seed: 1, world: "rising" }); await out("demo 1x12");
await b.close();
