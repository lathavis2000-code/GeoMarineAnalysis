// Verifier step 1: a teacher logs 20 real sessions over 12 weeks via the Log UI; every tab inspected after.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const { page: p, errs, net } = await L.open(b, { time: "2026-12-02T10:00:00" });
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
// 12 weeks starting Mon 2026-09-14; weeks 0..11. rising use of student AI.
const plan = [];
const mk = (w, d, cls, use, int, comp) => plan.push({ date: L.iso(L.dn("2026-09-14") + 7 * w + d), cls, use, int, comp });
const M="P1 Math", E="P2 ELA";
mk(0,0,M,"none"); mk(1,2,E,"teacher"); mk(2,0,M,"students","little","helped"); mk(3,2,E,"students","little","same");
mk(4,0,M,"none"); mk(4,2,E,"students","half","helped");
mk(5,0,M,"students","half","same"); mk(5,2,E,"students","half","helped");
mk(6,0,M,"none"); mk(6,2,E,"students","most","hindered");
mk(7,0,M,"students","most","same"); mk(7,2,E,"students","half","same");
mk(8,0,M,"students","most","same"); mk(8,2,E,"students","most","helped");
mk(9,0,M,"students","most","hindered"); mk(9,2,E,"teacher");
mk(10,0,M,"students","most","same"); mk(10,2,E,"students","most","hindered");
mk(11,0,M,"students","most","same"); mk(11,1,E,"students","most","helped");
console.log("sessions planned", plan.length);
for (const s of plan) { await L.setDay(p, s.date); await L.logSession(p, s); }
await L.setDay(p, "2026-12-02");
const out = {};
for (const t of L.TABS) { await L.tab(p, t); out[t] = await L.txt(p); await L.shot(p, "1_" + t, true); console.log("\n===== " + t + " (" + L.words(out[t]) + " words)\n" + out[t]); }
console.log("LS", await L.ls(p)); console.log("errs", errs, "net", net);
await b.close();
