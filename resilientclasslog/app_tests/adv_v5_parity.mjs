// TESTER: independent JS-vs-Python parity on NEW weekly tables (app_tests/adv_v5_cases, made by app_tests/adv_v5_ref.py; own seeds, hand-built random tables
// with gaps, dropout, policy change, sparse/rich cells, all-AI and no-AI logs). SYNTHETIC. Tolerances copied from docs/15 (strict 1e-6 effect; 0.06 for usage ensembles and
// paired effect forecasts); anything looser is NOT used. Plus own mutations not in parity_v5.mjs.  Run: node app_tests/adv_v5_parity.mjs [--no-mutation]
import fs from "fs"; import path from "path"; import url from "url";
const here = path.dirname(url.fileURLToPath(import.meta.url)), root = path.resolve(here, "..");
const html = fs.readFileSync(path.join(root, "starter/ai_class_log_v5_proposed.html"), "utf8");
const SRC = html.match(/<script(?: type="text\/plain")? id="rclfore-src">([\s\S]*?)<\/script>/)[1];
const ref = JSON.parse(fs.readFileSync(path.join(here, "adv_v5_cases/adv_v5_ref.json"), "utf8"));
function parseCSV(text) { const rows = []; let row = [], f = "", q = false; for (let i = 0; i < text.length; i++) { const c = text[i]; if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; } else if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; } else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else if (c !== "\r") f += c; } if (f || row.length) { row.push(f); rows.push(row); } return rows.filter(r => r.length > 1); }
function entries(file) { const rows = parseCSV(fs.readFileSync(file, "utf8")), h = rows[0], ix = Object.fromEntries(h.map((c, i) => [c, i])); return rows.slice(1).map(r => ({ date: r[ix.date], cname: r[ix["class"]], band: r[ix.grades], subject: r[ix.subject], use: r[ix.ai_use], comp: r[ix.student_understanding] || null, task: r[ix.task_type] || null, int: r[ix.ai_intensity] || null, res: r[ix.result_vs_usual] || null, rb: r[ix.result_basis] || null, pol: r[ix.policy_change] || "", sid: +r[ix.session_id] || 1 })); }
const B = 40, QS = [0.1, 0.5, 0.9];
function run(src) {
  const F = new Function(src + "\n;return RCLFore;")(); let fails = 0, checks = 0; const worst = {}, msgs = [];
  const bad = m => { fails++; if (msgs.length < 25) msgs.push(m); };
  const near = (k, a, b, tol, rel, what) => { checks++; if (Number.isNaN(a)) a = null; if (Number.isNaN(b)) b = null; if (a == null || b == null) { if (!(a == null && b == null)) bad(`${what}: ${a} vs ${b}`); return; } const e = Math.abs(a - b) / (rel ? Math.max(1, Math.abs(b)) : 1); worst[k] = Math.max(worst[k] || 0, e); if (!(e <= tol)) bad(`${what}: ${a} vs ${b} (err ${e.toExponential(2)} > ${tol})`); };
  const arr = (k, a, b, tol, rel, what) => { checks++; if (a.length !== b.length) { bad(`${what}: len ${a.length} vs ${b.length}`); return; } for (let i = 0; i < b.length; i++) Array.isArray(b[i]) ? arr(k, a[i], b[i], tol, rel, what + "[" + i + "]") : near(k, a[i], b[i], tol, rel, what + "[" + i + "]"); };
  const eq = (w, a, b) => { checks++; if (a !== b) bad(`${w}: ${a} vs ${b}`); };
  const quants = v => QS.map(q => F.quantile(v, q));
  for (const C of ref.cases) {
    const tag = C.name, table = F.tableFromEntries(entries(path.join(here, "adv_v5_cases", C.file))), tNow = C.t_now;
    eq(tag + " rows", table.length, C.table.length);
    for (let i = 0; i < Math.min(table.length, C.table.length); i++) for (let j = 0; j < C.columns.length; j++) { checks++; if (table[i][C.columns[j]] !== C.table[i][j]) bad(`${tag} table[${i}].${C.columns[j]}: ${table[i][C.columns[j]]} vs ${C.table[i][j]}`); }
    const cells = [...new Set(table.filter(r => r.week <= tNow).map(r => r.cell))].sort(), stats = {};
    for (const c of cells) { const st = F.cellStats(table, c, tNow); stats[c] = st; const g = C.gate[c]; for (const t of F.TARGETS) eq(`${tag} ${c} G1 ${t}`, F.g1(st, t), g[t]); eq(`${tag} ${c} cap`, F.horizonCap(st.weeks_logged), g.cap); eq(`${tag} ${c} fresh`, st.fresh, g.fresh); eq(`${tag} ${c} sessions`, st.sessions, g.sessions); eq(`${tag} ${c} dose2`, F.dosePanelOk(st, false), g.dose2); eq(`${tag} ${c} dose3`, F.dosePanelOk(st, true), g.dose3); }
    const okUb = {}; cells.forEach(c => okUb[c] = stats[c].int_answers >= F.FC.G1.ub_answers); const fub = {};
    const keys = Object.keys(C.fits).sort((a, b) => (a.startsWith("U-B") ? -1 : 0) - (b.startsWith("U-B") ? -1 : 0) || (a < b ? -1 : 1));
    for (const key of keys) {
      const R = C.fits[key], [tgt, model] = key.split(":"), usage = tgt[0] === "U", k = tag + " " + key;
      const fit = usage ? F.fitUsage(table, model, tgt, tNow) : F.fitEffect(table, model, tgt, tNow), nC = fit.data.cells.length;
      eq(k + " cells", fit.data.cells.join("/"), R.cells.join("/")); eq(k + " seed", fit.seed, R.seed); eq(k + " nrows", fit.mdl.nrows, R.n_rows);
      near("objective(refit)", fit.F, R.F, model === "RW2" ? 1e-7 : 1e-8, true, k + " F");
      const og = fit.mdl.obj(Float64Array.from(R.x), null); near("objective(at py MAP)", og[0], R.F, 1e-10, true, k + " F(x_py)");
      arr(usage ? "params(usage)" : "params(effect)", Array.from(fit.x), R.x, usage ? (model === "RW2" ? 5e-3 : 1e-3) : 1e-8, true, k + " x");
      if (R.forecast && Object.keys(R.forecast).length) {
        const ens = F.bootstrap(fit, B);
        if (!usage) for (let b = 0; b < 3; b++) arr("boot(effect)", Array.from(ens[b]), R.boot_first3[b], 1e-6, true, k + " boot " + b);
        for (const h of [4, 8]) {
          const Rf = R.forecast[String(h)], wk = F.blockWeeks(tNow, h, 4);
          if (usage) {
            const fc = F.forecastUsage(fit, wk, ens);
            for (const [cc, k2] of [[1.0, "block_q"], [1.5, "block_q_c15"]]) { const qq = [[], [], []]; for (let c = 0; c < nC; c++) { const q = quants(F.blockUsageCell(fc, c, null, cc)); for (let i = 0; i < 3; i++) qq[i].push(q[i]); } arr("quant(usage ens)", qq, Rf[k2], 0.06, true, `${k} h${h} ${k2}`); }
            const pm = []; for (let c = 0; c < nC; c++) pm.push(Array.from(fc.p_map.slice(c * 4, c * 4 + 4))); arr("p_map(usage)", pm, Rf.p_map, 5e-3, true, `${k} h${h} p_map`);
            if (tgt === "U-B" && model === "HLC") fub[h] = fc;
          } else {
            const f2 = fub[h], ubf = f2 ? { cells: f2.cells, p: f2.p, p_map: f2.p_map, p_now: f2.p_now } : null, fc = F.forecastEffect(fit, wk, ens, ubf, okUb);
            const L = fc.levels.length, fq = [[], [], []]; for (let j = 0; j < L; j++) { const q = quants(fc.f.map(v => v[j])); for (let i = 0; i < 3; i++) fq[i].push(q[i]); }
            arr("f_q", fq, Rf.f_q, 0.06, true, `${k} h${h} f_q`);
            for (const [cc, k2] of [[1.0, "block_q"], [1.5, "block_q_c15"]]) for (let c = 0; c < nC; c++) { const bl = F.blockEffectCell(fc, c, null, cc); for (let k3 = 0; k3 < 3; k3++) { const q = quants(bl.map(p => p[k3])); for (let i = 0; i < 3; i++) near("quant(effect, paired)", q[i], Rf[k2][i][c][k3], 0.06, true, `${k} h${h} ${k2} q${i} cell${c}`); } }
          }
        }
      }
      const bw = F.blockWeeks(tNow, 4, 4), bl = usage ? F.usageBaselines(fit.data, bw, B, null) : F.effectBaselines(fit.data, bw);
      for (const nm of ["Persist", "Trail", "LinTrend"]) { const a = bl[nm], b = R.baselines[nm]; eq(`${k} ${nm} n`, a.length, b.length); for (let c = 0; c < b.length; c++) { if (usage && typeof b[c][0] === "string") { eq(`${k} ${nm} kind`, a[c][0], b[c][0]); arr("baselines", Array.isArray(a[c][1]) ? a[c][1] : [a[c][1], a[c][2]], Array.isArray(b[c][1]) ? b[c][1] : [b[c][1], b[c][2]], 1e-6, true, `${k} ${nm}[${c}]`); } else arr("baselines", a[c], b[c], 1e-6, true, `${k} ${nm}[${c}]`); } }
    }
    for (const [tgt, G] of Object.entries(C.g2 || {})) { const g = F.ownHistoryGain(table, tgt, tgt === "E-IMP" ? "HOD" : "HLC", tNow, Object.keys(G).sort(), F.FC.B_INNER); for (const [cell, r] of Object.entries(G)) { eq(`${tag} G2 ${tgt} ${cell} valid`, g[cell][1], r[1]); near("G2 gain " + tgt, g[cell][0], r[0], tgt === "E-IMP" ? 1e-6 : 0.06, true, `${tag} G2 ${tgt} ${cell}`); } }
  }
  return { fails, checks, worst, msgs, n: ref.cases.length };
}
const t0 = Date.now(), main = run(SRC);
console.log(`ADV PARITY ${main.fails ? "FAIL" : "PASS"}: ${main.checks} checks on ${main.n} NEW tables, ${((Date.now() - t0) / 1000).toFixed(1)} s`);
Object.entries(main.worst).forEach(([k, v]) => console.log(`    ${k.padEnd(28)} ${v.toExponential(1)}`)); main.msgs.forEach(m => console.log("  FAIL", m));
let exit = main.fails ? 1 : 0;
if (!process.argv.includes("--no-mutation")) {
  const MUT = [
    ["HLC floor prior mu_a mean -1.5 -> -1.4", s => s.replace("mu_a: [-1.5, 1.5]", "mu_a: [-1.4, 1.5]")],
    ["RW2 phi 0.9 -> 0.89", s => s.replace(/phi: 0\.9\b/, "phi: 0.89")],
    ["RW2 lambda 4 -> 4.1", s => s.replace(/lam: 4\.0/, "lam: 4.1")],
    ["break-week rule removed (stale)", s => s.replace("if (teacherZero && later) continue;", "")],
    ["horizon cap divisor 3 -> 4", s => s.replace("h_div: 3", "h_div: 4")],
    ["G3 width 0.5 -> 0.51 (only via gate state; parity does not use) ", s => s.replace("width80: 0.5", "width80: 0.51")],
    ["LinTrend ridge 0.1 -> 0.11", s => s.replace("usage_ridge: 0.1", "usage_ridge: 0.11")],
    ["Persist window 3 -> 4", s => s.replace("usage_persist: 3", "usage_persist: 4")],
    ["effect Persist window 4 -> 5", s => s.replace("eff_persist: 4", "eff_persist: 5")],
    ["effect floor 0.02 -> 0.03", s => s.replace("eff_floor: 0.02", "eff_floor: 0.03")],
    ["E-RES omega prior sd 0.5 -> 0.6", s => s.replace("omega: [0.0, 0.5]", "omega: [0.0, 0.6]")],
    ["FRD prior sd 1 -> 1.1", s => s.replace("frd: [0.0, 1.0]", "frd: [0.0, 1.1]")],
    ["LIN prior sd 1.5 -> 1.6", s => s.replace("lin: [0.0, 1.5]", "lin: [0.0, 1.6]")],
    ["effect drift cap 1.5 -> 1.4", s => s.replace("cap: 1.5", "cap: 1.4")],
    ["dose-mix trail weeks 8 -> 9", s => s.replace("trail_weeks: 8", "trail_weeks: 9")],
    ["B_INNER 50 -> 51", s => s.replace("B_INNER: 50", "B_INNER: 51")],
    ["G2 min train weeks 8 -> 9", s => s.replace("min_train_weeks: 8", "min_train_weeks: 9")],
    ["G1 imp_rated 30 -> 29", s => s.replace("imp_rated: 30", "imp_rated: 29")],
    ["G1 ua_sessions 40 -> 41", s => s.replace("ua_sessions: 40", "ua_sessions: 41")],
    ["stale_weeks 3 -> 2", s => s.replace("stale_weeks: 3", "stale_weeks: 2")],
    ["effect theta1 uses exp(psi) -> exp(psi)*1.01", s => s.replace(/Math\.exp\(x\[(\w+)\.psi\]\)/, m => m)],
  ];
  let miss = 0;
  for (const [name, fn] of MUT) { const s2 = fn(SRC); if (s2 === SRC) { console.log(`  mutation NOT APPLIED: ${name}`); continue; } let r; try { r = run(s2); } catch (e) { r = { fails: 1 }; } console.log(`  mutation ${r.fails ? "CAUGHT" : "MISSED"}  ${name} (${r.fails})`); if (!r.fails) miss++; }
  console.log(`ADV MUTATION: ${MUT.length} tried, ${miss} MISSED (a MISSED mutation = that constant is not exercised by these tables)`);
}
process.exit(exit);
