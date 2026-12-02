// Verifier step 4: after EVERY logged session all tabs must agree; own oracle for counts and gate progress.
import * as L from "./v7_V_lib.mjs";
const b = await L.chromium.launch();
const { page: p, errs, net } = await L.open(b, { time: "2026-12-02T10:00:00" });
await L.addClass(p, "P1 Math", "9-12", "Math"); await L.addClass(p, "P2 ELA", "6-8", "ELA");
const plan = (await import("./v7_V_lib.mjs")).story20 && null;
// the same 20-session plan as story20, replayed one at a time
const M = "P1 Math", E = "P2 ELA", P = [];
const mk = (w, d, cls, use, int, comp) => P.push({ date: L.iso(L.dn("2026-09-14") + 7 * w + d), cls, use, int, comp });
mk(0,0,M,"none"); mk(1,2,E,"teacher"); mk(2,0,M,"students","little","helped"); mk(3,2,E,"students","little","same");
mk(4,0,M,"none"); mk(4,2,E,"students","half","helped"); mk(5,0,M,"students","half","same"); mk(5,2,E,"students","half","helped");
mk(6,0,M,"none"); mk(6,2,E,"students","most","hindered"); mk(7,0,M,"students","most","same"); mk(7,2,E,"students","half","same");
mk(8,0,M,"students","most","same"); mk(8,2,E,"students","most","helped"); mk(9,0,M,"students","most","hindered"); mk(9,2,E,"teacher");
mk(10,0,M,"students","most","same"); mk(10,2,E,"students","most","hindered"); mk(11,0,M,"students","most","same"); mk(11,1,E,"students","most","helped");
const done = [];
let bad = 0;
for (const s of P) {
  await L.setDay(p, s.date); await L.logSession(p, s); done.push(s);
  // oracle
  const wk = d => L.mon(L.dn(d)); const now = Math.max(...done.map(x => wk(x.date)));
  const weeks = new Set(done.map(x => wk(x.date))); const inW = n => done.filter(x => wk(x.date) > now - 7 * n);
  const les8 = inW(8).length, rat12 = inW(12).filter(x => x.use === "students" && x.comp).length;
  const exp = { sessions: done.length, wksDone: [...weeks].filter(w => w > now - 7 * 12).length, les8, rat12 };
  // what the tabs say
  await L.tab(p, "history"); const h = +(((await L.txt(p)).match(/(\d+) entr/) || [])[1] || (/No entries/.test(await L.txt(p)) ? 0 : -1));
  await L.tab(p, "insights"); await p.getByRole("button", { name: /All time/ }).click(); await p.waitForTimeout(40); const ins = +(((await L.txt(p)).match(/([\d,]+)\nClass sessions? logged/) || [])[1] || 0);
  await L.tab(p, "resil"); const rt = await L.txt(p); const rHead = (rt.match(/AI in (\d+) of 10 lessons|No AI in lessons/) || [])[0] || (/Not enough/.test(rt) ? "gate:" + (rt.match(/(\d+) more lessons?/) || [])[0] : "?");
  await L.tab(p, "fore"); const ft = await L.txt(p); const fGate = /Not enough/.test(ft) ? ["more weeks?", "more lessons?", "more ratings?"].map(w => (ft.match(new RegExp("(\\d+) " + w)) || [null, "ok"])[1]).join("/") : "OPEN";
  const okc = h === exp.sessions && ins === exp.sessions;
  if (!okc) bad++;
  console.log(`${String(done.length).padStart(2)} ${s.date} ${s.cls.slice(0,2)} ${s.use.padEnd(8)} hist=${h} ins=${ins} ${okc ? "" : "MISMATCH"} | oracle weeks=${exp.wksDone} les8=${exp.les8} rat12=${exp.rat12} | resil: ${rHead} | forecast gate (weeks/lessons/ratings need): ${fGate}`);
}
L.note("S1", bad === 0, "History and Insights all-time count equal the number of sessions logged after each of 20 steps", { bad });
// edit keeps position
await L.tab(p, "history");
const before = (await L.txt(p)).split("\n").filter(l => /^(Monday|Tuesday|Wednesday|Thursday|Friday),/.test(l));
await p.locator("[data-a=edit]").nth(5).click(); await p.waitForTimeout(100);
console.log("EDIT screen:\n" + (await L.txt(p)).split("\n").slice(0, 25).join(" | "));
await b.close();
