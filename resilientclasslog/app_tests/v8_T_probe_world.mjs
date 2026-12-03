// probe: why does the falling world give a lower "Holds up" than rising for dm2?
import { chromium, open } from "./v8_T_lib.mjs";
const b = await chromium.launch(); const { page: p } = await open(b, { w: 1280 });
for (const world of ["rising", "flat", "falling"]) {
  const r = await p.evaluate((world) => { RCLApp.demo.generate({ classrooms: 6, weeks: 60, seed: 7050, world });
    const sd = RCLApp.active(); const f = RCLApp.outlook.fitAll(6); const out = {};
    f.forEach(c => { const ents = sd.entries.filter(e => e.classId === c.id); const last = ents.filter(e => e.date >= ents.map(x => x.date).sort().slice(-84)[0]);
      const heavyAll = ents.filter(e => e.int === "most").length / ents.length, heavyLast = last.filter(e => e.int === "most").length / last.length;
      const s = RCLApp.outlook.simulate(c.id, {}); const y = s.years[10];
      out[c.id] = { gamma: +c.m[17].toFixed(1), gsd: +c.sd[17].toFixed(1), heavyAll: +heavyAll.toFixed(3), heavyLast12wk: +heavyLast.toFixed(3), L10: +y.L50.toFixed(1), R10: +y.R50.toFixed(1), pTip: y.pTip }; });
    return { truth: sd.outcome || (RCLApp.demo.get().outcome), out }; }, world);
  console.log(world, JSON.stringify(r.truth)); for (const [k, v] of Object.entries(r.out)) console.log("  ", k, JSON.stringify(v));
}
await b.close();
