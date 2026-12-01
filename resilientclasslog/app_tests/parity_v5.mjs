// JS parity for the v5 forecasting model: window.RCLFore (the <script id="rclfore-src"> block of the shipped HTML, loaded here
// WITHOUT a browser; the page and the Blob Web Worker run the same source text) against the Python reference.
//   golden : tests/golden_v5/golden_v5.json   (6 cases, scripts/v5_golden.py; frozen reference)
//   extra  : app_tests/cases/ref_v5.json      (32 more weekly tables + unit vectors, app_tests/parity_ref_v5.py)
// Tolerance classes (see docs/15_V5_APP_NOTES.md section 3 for why they are not one number):
//   STRICT  (<= 1e-8 rel): weekly tables (exact), RNG streams, FNV hash, AS241 quantiles, constants, gates G1, baselines, objective value
//           at the MAP (refit) and at the Python MAP vector (no optimiser involved), effect-model MAP parameters, effect bootstrap draws,
//           effect forecasts that do not use the U-B dose pairing, own-history gains of the effect model, claim rules, inflation.
//   ROUNDOFF-LIMITED (usage HLC / RW2 MAP parameters 1e-3; usage-ensemble statistics 0.06 absolute): the HLC objective has a flat valley and
//           the stopping rule is |g| < 1e-6 max(1,|F|); a 1e-15 relative perturbation of Python's own gradient moves the Python MAP by up to
//           1.7e-4 and a U-B bootstrap draw by up to 0.29. No implementation can match these to 1e-5 / 1e-4. The tolerance is set from that
//           measured Python-vs-Python sensitivity, and the strict items above carry the mutation detection.
// MUTATION CHECK: perturb one constant at a time in the source text; every mutation must make parity FAIL.
// Run: node app_tests/parity_v5.mjs [--no-mutation] [--html path]
import fs from "fs"; import path from "path"; import url from "url";
const here = path.dirname(url.fileURLToPath(import.meta.url));
const root = path.resolve(here, "..");
const args = process.argv.slice(2);
const HTML = args.includes("--html") ? args[args.indexOf("--html") + 1] : path.join(root, "starter/ai_class_log_v5_proposed.html");
const html = fs.readFileSync(HTML, "utf8");
const m = html.match(/<script(?: type="text\/plain")? id="rclfore-src">([\s\S]*?)<\/script>/);
if (!m) { console.error("rclfore-src block not found"); process.exit(2); }
const SRC = m[1];
const golden = JSON.parse(fs.readFileSync(path.join(root, "tests/golden_v5/golden_v5.json"), "utf8"));
const extraPath = path.join(here, "cases/ref_v5.json");
const extra = fs.existsSync(extraPath) ? JSON.parse(fs.readFileSync(extraPath, "utf8")) : null;

const TOL = { objRel: 1e-8, effParam: 1e-8, usageParam: 1e-3, usageParamRW2: 5e-3, objRelRW2: 1e-7, effBoot: 1e-6, strictQ: 1e-6, statQ: 0.06, base: 1e-6, rng: 1e-12, constant: 1e-12, unit: 1e-9, mapPred: 5e-3 };

function parseCSV(text) {
  const rows = []; let row = [], f = "", q = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i];
    if (q) { if (c === '"') { if (text[i + 1] === '"') { f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ",") { row.push(f); f = ""; }
    else if (c === "\n") { row.push(f); rows.push(row); row = []; f = ""; } else if (c !== "\r") f += c;
  }
  if (f || row.length) { row.push(f); rows.push(row); }
  return rows.filter(r => r.length > 1);
}
function entriesFromCsv(file) {
  const rows = parseCSV(fs.readFileSync(file, "utf8")), h = rows[0], ix = Object.fromEntries(h.map((c, i) => [c, i]));
  return rows.slice(1).map(r => ({
    date: r[ix.date], cname: r[ix["class"]], band: r[ix.grades], subject: r[ix.subject], use: r[ix.ai_use], comp: r[ix.student_understanding] || null,
    task: r[ix.task_type] || null, int: r[ix.ai_intensity] || null, res: r[ix.result_vs_usual] || null, rb: r[ix.result_basis] || null,
    pol: r[ix.policy_change] || "", sid: +r[ix.session_id] || 1 }));
}
const worldDir = (seed) => path.join(root, "data_v5/dev", seed === 6099 ? "null_seed_6099" : "seed_" + seed, "teachers");

function runParity(src, opts = {}) {
  const F = new Function(src + "\n;return RCLFore;")();
  let fails = 0, checks = 0; const worst = {}; const msgs = [];
  const bad = (m) => { fails++; if (msgs.length < 30) msgs.push(m); };
  const note = (k, e) => { worst[k] = Math.max(worst[k] || 0, e); };
  const near = (k, a, b, tol, rel, what) => {
    checks++;
    if (Number.isNaN(a)) a = null; if (Number.isNaN(b)) b = null;
    if (a == null || b == null) { if (!(a == null && b == null)) bad(`${what}: ${a} vs ${b}`); return; }
    const e = Math.abs(a - b) / (rel ? Math.max(1, Math.abs(b)) : 1); note(k, e);
    if (!(e <= tol)) bad(`${what}: ${a} vs ${b} (err ${e.toExponential(2)} > ${tol})`);
  };
  const arr = (k, a, b, tol, rel, what) => {
    checks++;
    if (!Array.isArray(a) && !ArrayBuffer.isView(a)) { bad(`${what}: not array`); return; }
    if (a.length !== b.length) { bad(`${what}: length ${a.length} vs ${b.length}`); return; }
    for (let i = 0; i < b.length; i++) { if (Array.isArray(b[i])) arr(k, a[i], b[i], tol, rel, what + "[" + i + "]"); else near(k, a[i], b[i], tol, rel, what + "[" + i + "]"); }
  };
  const eq = (what, a, b) => { checks++; if (a !== b) bad(`${what}: ${a} vs ${b}`); };
  const QS = [0.1, 0.5, 0.9], quants = (vals) => QS.map(q => F.quantile(vals, q));

  // G3 parity (docs/15c section 8): the app's block width w80 = q0.9 - q0.1 of the block rate (usage) or of P(helped) (effect), computed by
  // the SAME analyzeGen path the screens read, against Python's width; and the G3 flag (w80 >= 0.5) must agree except within the tolerance.
  let borderline = 0;
  const checkW80 = (tag, table, tNow, C, BG, isGolden, okUb) => {
    const jobs = [];
    if (C.fits["E-IMP:HOD"]) jobs.push(isGolden ? ["E-IMP", "HOD", ["U-B", "E-IMP"]] : ["E-IMP", "HOD", ["E-IMP"]]);
    if (isGolden) { jobs.push(["U-A", "HLC", ["U-A"]]); jobs.push(["U-B", "HLC", ["U-B"]]); }
    for (const [tgt, model, targets] of jobs) {
      const R = C.fits[tgt + ":" + model]; if (!R || !R.forecast["4"].w80) continue;
      const res = F.analyze(table, { targets, B: BG, skipG2: true, tNow, horizonWeeks: 8 }), T = res.targets[tgt], usage = tgt !== "E-IMP";
      R.cells.forEach((cell, c) => {
        const paired = isGolden && !usage && okUb[cell], tol = usage ? TOL.statQ : paired ? TOL.statQ : TOL.strictQ;
        for (const h of [4, 8]) {
          const py = R.forecast[String(h)].w80[c], js = T.per[cell]["block" + h].w80;
          near(usage ? "w80 (usage, roundoff-limited)" : paired ? "w80 (effect, paired)" : "w80 (effect)", js, py, tol, false, `${tag} ${tgt} ${cell} w80 h${h}`);
          if (Math.abs(py - FC_G3) <= tol) borderline++; else eq(`${tag} ${tgt} ${cell} G3 wide h${h}`, F.g3Wide(js), py >= FC_G3);
        }
      });
    }
  };
  const FC_G3 = golden.FC.G3.width80;

  // 1. RNG / hash / constants
  for (const [seed, ref] of Object.entries(golden.rng.mulberry32)) { const r = new F.Mulberry32(+seed); arr("rng", ref.map(() => r.random()), ref, TOL.rng, false, "mulberry32 seed " + seed); }
  for (const [s, v] of Object.entries(golden.rng.fnv1a32)) eq("fnv1a32 " + JSON.stringify(s), F.fnv1a32(s), v);
  for (const [p, v] of Object.entries(golden.rng.inv_cdf)) near("rng", F.invCdf(+p), v, TOL.rng, false, "inv_cdf " + p);
  arr("rng", Array.from(F.bootWeights(new F.Mulberry32(777), 7)), golden.rng.boot_weights_seed777_n7, TOL.rng, false, "boot weights");
  const cmp = (a, b, p) => {
    if (typeof b === "number") near("constants", a, b, TOL.constant, false, "FC." + p);
    else if (Array.isArray(b)) { eq("FC." + p + " length", a.length, b.length); b.forEach((x, i) => cmp(a[i], x, p + "[" + i + "]")); }
    else if (p === ".VERDICT" || p === "VERDICT") { /* not a model constant: compared below against the REGISTERED verdicts, not the pre-run Python None */ eq("FC.VERDICT keys", Object.keys(a).sort().join(), Object.keys(b).sort().join()); }
    else if (b && typeof b === "object") { eq("FC." + p + " keys", Object.keys(a).sort().join(), Object.keys(b).sort().join()); Object.keys(b).forEach(k => cmp(a[k], b[k], p + "." + k)); }
    else eq("FC." + p, a, b);
  };
  cmp(F.FC, golden.FC, "");
  // Test alignment (docs/15e): the app's VERDICT constants must equal the verdicts REGISTERED in results_v5/final/summary.json (confirmation.verdict).
  // The numerical model constants above are unchanged; only the pre-run placeholder (None/null) is no longer the expected value.
  const REG = JSON.parse(fs.readFileSync(path.join(root, "results_v5/final/summary.json"), "utf8")).confirmation.verdict;
  eq("registered verdict targets", Object.keys(REG).sort().join(), "E-IMP,E-RES,U-A,U-B");
  for (const t of Object.keys(REG)) eq("FC.VERDICT." + t + " == registered verdict (" + REG[t] + ")", F.FC.VERDICT[t], REG[t]);

  // 2. unit vectors (extra reference)
  if (extra && extra.units && !opts.goldenOnly) {
    const U = extra.units;
    U.inflate_usage.forEach(u => { for (let j = 0; j < 3; j++) { const col = u.inp.map(r => r[j]), o = F.inflateUsage(col, u.c); arr("unit", o, u.out.map(r => r[j]), TOL.unit, false, `inflate_usage c=${u.c} col${j}`); } });
    U.inflate_probs.forEach(u => { for (let j = 0; j < 2; j++) { const P = u.inp.map(r => r[j]), o = F.inflateProbs(P, u.c); arr("unit", o, u.out.map(r => r[j]), TOL.unit, false, `inflate_probs c=${u.c} col${j}`); } });
    U.claims.forEach((c, i) => { eq(`claim usage #${i}`, F.trendClaim(c.now, c.fut, "usage"), c.usage); eq(`claim net #${i}`, F.trendClaim(c.now, c.fut, "net"), c.net); eq(`level label #${i}`, F.levelLabel(c.fut.map(v => v - 0.4)), c.label); });
    U.dose_claim.forEach((c, i) => eq(`dose_claim #${i}`, F.doseClaim(c.f, c.levels), c.claim));
    U.shape.forEach((c, i) => eq(`shape #${i}`, F.shapeLabel(c.f), c.label));
    U.logscore_usage.forEach((c, i) => near("unit", F.logscoreUsage(["beta", c.a, c.b], c.y, c.n), c.v, 1e-9, false, `logscore beta-binomial #${i}`));
    near("unit", F.logscoreUsage(["ens", U.logscore_ens.p], U.logscore_ens.y, U.logscore_ens.n), U.logscore_ens.v, 1e-9, false, "logscore ens");
    near("unit", F.logscoreEffect(U.logscore_effect.P, U.logscore_effect.counts), U.logscore_effect.v, 1e-9, false, "logscore effect");
    arr("unit", U.quantile.q.map(q => F.quantile(U.quantile.a, q)), U.quantile.v, 1e-12, false, "quantile linear");
  }

  // 3. cases
  const cases = [...golden.cases.map(c => ({ ...c, src: "golden" })), ...(extra && !opts.goldenOnly ? extra.cases.map(c => ({ ...c, src: "extra" })) : [])];
  let nTables = 0;
  for (const C of cases) {
    const tag = `${C.src} ${C.seed}/T${C.teacher}/t${C.t_now}`;
    const file = path.join(worldDir(C.seed), "T" + String(C.teacher).padStart(3, "0") + ".csv");
    const entries = entriesFromCsv(file), table = F.tableFromEntries(entries);
    nTables++;
    eq(tag + " table columns", F.TABLE_COLS.join(), C.columns.join());
    eq(tag + " table rows", table.length, C.table.length);
    for (let i = 0; i < Math.min(table.length, C.table.length); i++) for (let j = 0; j < C.columns.length; j++) {
      const a = table[i][C.columns[j]], b = C.table[i][j]; checks++;
      if (a !== b) bad(`${tag} table[${i}].${C.columns[j]}: ${a} vs ${b}`);
    }
    const tNow = C.t_now, cellsAll = [...new Set(table.filter(r => r.week <= tNow).map(r => r.cell))].sort();
    const stats = {};
    for (const c of cellsAll) {
      const st = F.cellStats(table, c, tNow); stats[c] = st;
      const g = C.gate[c]; if (!g) { bad(`${tag} gate: unexpected cell ${c}`); continue; }
      for (const t of F.TARGETS) eq(`${tag} ${c} G1 ${t}`, F.g1(st, t), g[t]);
      eq(`${tag} ${c} cap`, F.horizonCap(st.weeks_logged), g.cap); eq(`${tag} ${c} weeks`, st.weeks, g.weeks); eq(`${tag} ${c} sessions`, st.sessions, g.sessions); eq(`${tag} ${c} fresh`, st.fresh, g.fresh);
    }
    const okUb = {}; cellsAll.forEach(c => { okUb[c] = stats[c].int_answers >= F.FC.G1.ub_answers; });
    const isGolden = C.src === "golden", BG = isGolden ? 40 : 20;
    const fub = {};
    const keys = Object.keys(C.fits).sort((a, b) => (a.startsWith("U-B") ? -1 : 0) - (b.startsWith("U-B") ? -1 : 0) || (a < b ? -1 : 1));
    for (const key of keys) {
      const R = C.fits[key], [tgt, model] = key.split(":"), usage = tgt === "U-A" || tgt === "U-B";
      const fit = usage ? F.fitUsage(table, model, tgt, tNow) : F.fitEffect(table, model, tgt, tNow);
      const k = tag + " " + key, C_ = fit.data.cells.length;
      eq(k + " cells", fit.data.cells.join("/"), R.cells.join("/")); eq(k + " seed", fit.seed, R.seed); eq(k + " n_rows", fit.mdl.nrows, R.n_rows);
      near("objective(MAP refit)", fit.F, R.F, model === "RW2" ? TOL.objRelRW2 : TOL.objRel, true, k + " F");
      // objective evaluated AT the Python MAP vector (no optimiser involved): isolates the model code from convergence behaviour
      const og = fit.mdl.obj(Float64Array.from(R.x), null);
      near("objective(at Python MAP)", og[0], R.F, 1e-10, true, k + " F(x_py)");
      const gmax = Math.max(...Array.from(og[1]).map(Math.abs)); checks++;
      if (!(gmax < 1e-4 * Math.max(1, R.F))) bad(`${k} gradient at Python MAP too large: ${gmax}`);
      arr(usage ? "params(usage, roundoff-limited)" : "params(effect)", Array.from(fit.x), R.x, usage ? (model === "RW2" ? TOL.usageParamRW2 : TOL.usageParam) : TOL.effParam, true, k + " x");
      if (!usage) {
        const ens = F.bootstrap(fit, BG);
        for (let b = 0; b < 3; b++) arr("boot(effect)", Array.from(ens[b]), R.boot_first3[b], TOL.effBoot, true, k + " boot draw " + b);
        for (const h of [4, 8]) {
          const Rf = R.forecast[String(h)], wk = F.blockWeeks(tNow, h, 4);
          if (isGolden) arr("weeks", wk, Rf.weeks, 0, false, k + " weeks h" + h);
          let ubf = null; if (isGolden) { const f2 = fub[h]; ubf = f2 ? { cells: f2.cells, p: f2.p, p_map: f2.p_map, p_now: f2.p_now } : null; }
          const fcu = isGolden ? F.forecastEffect(fit, wk, ens, ubf, okUb) : F.forecastEffect(fit, wk, ens, null, null);
          const fq = [0, 1, 2].map(() => []); for (let j = 0; j < fcu.levels.length; j++) { const q = quants(fcu.f.map(v => v[j])); for (let i = 0; i < 3; i++) fq[i].push(q[i]); }
          arr("f_q(effect)", fq, Rf.f_q, TOL.strictQ, true, `${k} h${h} f_q`);
          for (const [cc, key2] of [[1.0, "block_q"], [1.5, "block_q_c15"]]) {
            for (let c = 0; c < C_; c++) {                       // strict where no U-B pairing was involved, statistical where it was
              const paired = isGolden && okUb[fit.data.cells[c]], tol = paired ? TOL.statQ : TOL.strictQ, bl = F.blockEffectCell(fcu, c, null, cc);
              for (let k3 = 0; k3 < 3; k3++) { const q = quants(bl.map(p => p[k3])); for (let i = 0; i < 3; i++) near(paired ? "quant(paired with usage ensemble)" : "quant(effect)", q[i], Rf[key2][i][c][k3], tol, true, `${k} h${h} ${key2} q${i} cell${c}`); }
            }
          }
          for (let c = 0; c < C_; c++) {
            const paired = isGolden && okUb[fit.data.cells[c]], tol = paired ? TOL.statQ : TOL.strictQ;
            for (let k3 = 0; k3 < 3; k3++) { const q = quants(fcu.now.map(p => p[c * 3 + k3])); for (let i = 0; i < 3; i++) near(paired ? "quant(paired with usage ensemble)" : "quant(effect)", q[i], Rf.now_q[i][c][k3], tol, true, `${k} h${h} now_q`); }
            const pm = []; for (let l = 0; l < 4; l++) pm.push(Array.from(fcu.probs_map.slice((c * 4 + l) * 3, (c * 4 + l) * 3 + 3)));
            arr(paired ? "p_map(paired)" : "p_map(effect)", pm, Rf.probs_map[c], paired ? TOL.mapPred : TOL.strictQ, true, `${k} h${h} probs_map cell${c}`);
          }
        }
      } else if (isGolden) {
        const ens = F.bootstrap(fit, BG);
        for (const h of [4, 8]) {
          const Rf = R.forecast[String(h)], wk = F.blockWeeks(tNow, h, 4), fc = F.forecastUsage(fit, wk, ens);
          arr("weeks", wk, Rf.weeks, 0, false, k + " weeks h" + h);
          for (const [cc, key2] of [[1.0, "block_q"], [1.5, "block_q_c15"]]) {
            const qq = [[], [], []]; for (let c = 0; c < C_; c++) { const q = quants(F.blockUsageCell(fc, c, null, cc)); for (let i = 0; i < 3; i++) qq[i].push(q[i]); }
            arr("quant(usage ensemble, roundoff-limited)", qq, Rf[key2], TOL.statQ, true, `${k} h${h} ${key2}`);
          }
          const pn = [[], [], []]; for (let c = 0; c < C_; c++) { const q = quants(fc.p_now.map(p => p[c])); for (let i = 0; i < 3; i++) pn[i].push(q[i]); }
          arr("quant(usage ensemble, roundoff-limited)", pn, Rf.p_now_q, TOL.statQ, true, `${k} h${h} p_now_q`);
          const pm = []; for (let c = 0; c < C_; c++) pm.push(Array.from(fc.p_map.slice(c * 4, c * 4 + 4)));
          arr("p_map(usage MAP)", pm, Rf.p_map, TOL.mapPred, true, `${k} h${h} p_map`);
          if (tgt === "U-B" && model === "HLC") fub[h] = fc;
        }
      }
      const bw = F.blockWeeks(tNow, 4, 4), bl = usage ? F.usageBaselines(fit.data, bw, BG, null) : F.effectBaselines(fit.data, bw);
      for (const nm of ["Persist", "Trail", "LinTrend"]) {
        const a = bl[nm], b = R.baselines[nm]; eq(`${k} baseline ${nm} n`, a.length, b.length);
        for (let c = 0; c < b.length; c++) {
          if (usage && typeof b[c][0] === "string") { eq(`${k} ${nm} kind`, a[c][0], b[c][0]); arr("baselines", Array.isArray(a[c][1]) ? a[c][1] : [a[c][1], a[c][2]], Array.isArray(b[c][1]) ? b[c][1] : [b[c][1], b[c][2]], TOL.base, true, `${k} baseline ${nm}[${c}]`); }
          else arr("baselines", a[c], b[c], TOL.base, true, `${k} baseline ${nm}[${c}]`);
        }
      }
    }
    checkW80(tag, table, tNow, C, BG, isGolden, okUb);
    if (C.g2_eimp) {
      const g = F.ownHistoryGain(table, "E-IMP", "HOD", tNow, Object.keys(C.g2_eimp).sort(), F.FC.B_INNER);
      for (const [cell, ref] of Object.entries(C.g2_eimp)) { eq(`${tag} G2 ${cell} valid origins`, g[cell][1], ref[1]); near("G2 own-history gain (effect)", g[cell][0], ref[0], 1e-6, true, `${tag} G2 gain ${cell}`); }
    }
  }
  // 4. constructed tables on gate / model boundaries (docs/15d): G1 sessions 39|40, G2 minimum training weeks, effect drift cap, stale-gap restart
  let nConstructed = 0;
  if (extra && extra.constructed && !opts.goldenOnly) for (const C of extra.constructed) {
    nConstructed++;
    const tag = "constructed " + C.name, table = C.table.map(row => Object.fromEntries(C.columns.map((c, j) => [c, row[j]]))), tNow = C.t_now;
    for (const cell of Object.keys(C.gate)) {
      const st = F.cellStats(table, cell, tNow), g = C.gate[cell];
      for (const t of F.TARGETS) eq(`${tag} ${cell} G1 ${t}`, F.g1(st, t), g[t]);
      eq(`${tag} ${cell} cap`, F.horizonCap(st.weeks_logged), g.cap); eq(`${tag} ${cell} weeks`, st.weeks, g.weeks);
      eq(`${tag} ${cell} sessions`, st.sessions, g.sessions); eq(`${tag} ${cell} fresh`, st.fresh, g.fresh);
    }
    if (C.g2_eimp) {
      const g = F.ownHistoryGain(table, "E-IMP", "HOD", tNow, Object.keys(C.g2_eimp).sort(), F.FC.B_INNER);
      for (const [cell, ref] of Object.entries(C.g2_eimp)) { eq(`${tag} G2 ${cell} valid origins`, g[cell][1], ref[1]); near("G2 own-history gain (effect)", g[cell][0], ref[0], 1e-6, true, `${tag} G2 gain ${cell}`); }
    }
    if (C.fit_eimp) {
      const R = C.fit_eimp, fit = F.fitEffect(table, "HOD", "E-IMP", tNow), ens = F.bootstrap(fit, 20);
      arr("params(effect)", Array.from(fit.x), R.x, TOL.effParam, true, tag + " x");
      for (const h of [4, 8]) {
        const Rf = R.forecast[String(h)], fcu = F.forecastEffect(fit, F.blockWeeks(tNow, h, 4), ens, null, null);
        for (const [cc, key2] of [[1.0, "block_q"], [1.5, "block_q_c15"]]) for (let c = 0; c < fit.data.cells.length; c++) {
          const bl = F.blockEffectCell(fcu, c, null, cc);
          for (let k3 = 0; k3 < 3; k3++) { const q = quants(bl.map(p => p[k3])); for (let i = 0; i < 3; i++) near("quant(effect)", q[i], Rf[key2][i][c][k3], TOL.strictQ, true, `${tag} h${h} ${key2} q${i}`); }
        }
      }
      checkW80(tag, table, tNow, { fits: { "E-IMP:HOD": R } }, 20, false, {});
    }
  }
  return { fails, checks, worst, msgs, nTables, nCases: cases.length, nConstructed, borderline };
}

const t0 = Date.now();
const main = runParity(SRC);
console.log(`PARITY ${main.fails === 0 ? "PASS" : "FAIL"}: ${main.checks} checks, ${main.nCases} cases (${main.nTables} weekly tables) + ${main.nConstructed} constructed boundary tables, ${main.borderline} G3 widths within tolerance of 0.5 (flag not compared), ${((Date.now() - t0) / 1000).toFixed(1)} s`);
console.log("  worst error per check class:"); Object.entries(main.worst).forEach(([k, v]) => console.log(`    ${k.padEnd(44)} ${v.toExponential(1)}`));
main.msgs.forEach(m => console.log("  FAIL", m));
let exit = main.fails === 0 ? 0 : 1;

if (!args.includes("--no-mutation")) {
  const MUT = [
    ["RNG increment 0x6D2B79F5 -> 0x6D2B79F4", s => s.replace("0x6D2B79F5", "0x6D2B79F4")],
    ["FNV prime 0x01000193 -> 0x01000194", s => s.replace("0x01000193", "0x01000194")],
    ["bootstrap seed rule: seed + 1", s => s.replace("new Mulberry32(seed == null ? fit.seed : seed)", "new Mulberry32((seed == null ? fit.seed : seed) + 1)")],
    ["bootstrap weights: -log(u) -> -log(1-u)", s => s.replace("w[i] = -Math.log(u);", "w[i] = -Math.log(1 - u + 1e-300);")],
    ["TAU.m 8 -> 9", s => s.replace("TAU: { a: 1.0, b: 1.0, m: 8.0, r: 0.4 }", "TAU: { a: 1.0, b: 1.0, m: 9.0, r: 0.4 }")],
    ["HYPER.mu_m mean 15 -> 14", s => s.replace("mu_m: [15.0, 12.0]", "mu_m: [14.0, 12.0]")],
    ["effect prior u_sd 0.8 -> 0.9", s => s.replace("u_sd: 0.8", "u_sd: 0.9")],
    ["Hill centre prior log 0.4 -> log 0.41", s => s.replace("logs: [Math.log(0.4), 0.5]", "logs: [Math.log(0.41), 0.5]")],
    ["bootstrap refit iterations 30 -> 29", s => s.replace("it_boot: 30", "it_boot: 29")],
    ["Armijo c1 1e-4 -> 1e-3", s => s.replace("c1: 1e-4", "c1: 1e-3")],
    ["inflation c -> c + 0.01 (usage)", s => s.replace("return sigmoid(med + c * (v - med));", "return sigmoid(med + (c + 0.01) * (v - med));")],
    ["inflation c -> c + 0.01 (effect)", s => s.replace("Math.exp(med[0] + c * (v[0] - med[0]))", "Math.exp(med[0] + (c + 0.01) * (v[0] - med[0]))")],
    ["Trail window 6 -> 7 weeks", s => s.replace("usage_trail: 6", "usage_trail: 7")],
    ["G1 minimum weeks 12 -> 11", s => s.replace("ua_weeks: 12", "ua_weeks: 11")],
    ["trend claim p_hi 0.90 -> 0.89", s => s.replace("p_hi: 0.90", "p_hi: 0.89")],
    ["dose midpoint 0.5 -> 0.51 (effect levels)", s => s.replace("DOSES_IMP: [0.15, 0.5, 0.85]", "DOSES_IMP: [0.15, 0.51, 0.85]")],
    ["dose-mix smoothing (little+1)/(little+half+2) -> +2/+3", s => s.replace("(it[0] + 1.0) / (it[0] + it[1] + 2.0)", "(it[0] + 2.0) / (it[0] + it[1] + 3.0)")],
    ["G1 sessions 40 -> 41 (constructed table)", s => s.replace("ua_sessions: 40", "ua_sessions: 41")],
    ["G2 min training weeks 8 -> 9 (constructed table)", s => s.replace("min_train_weeks: 8", "min_train_weeks: 9")],
    ["effect drift cap 1.5 -> 1.4 (constructed table)", s => s.replace("cap: 1.5,", "cap: 1.4,")],
    ["G3 width 0.5 -> 0.55", s => s.replace("G3: { width80: 0.5 }", "G3: { width80: 0.55 }")],
    ["G3 effect block width rule q90-q10 -> q85-q10", s => s.split("quantile(hel, 0.9) - quantile(hel, 0.1)").join("quantile(hel, 0.85) - quantile(hel, 0.1)")],
    ["G3 effect comparison >= -> > (g3Wide)", s => s.replace("function g3Wide(w80) { return w80 >= FC.G3.width80; }", "function g3Wide(w80) { return w80 > FC.G3.width80 + 0.03; }")],
    ["stale-gap restart 4 -> 5 weeks", s => s.replace("gap_restart: 4", "gap_restart: 5")],
    ["VERDICT U-A DROP-FORECAST -> null (registered verdict)", s => s.replace('VERDICT: { "U-A": "DROP-FORECAST"', 'VERDICT: { "U-A": null')],
    ["stale-gap restart disabled (D4)", s => s.replace("if (wl[i] - wl[i - 1] - 1 >= FC.G1.gap_restart) start = wl[i];", "")]
  ];
  let miss = 0;
  for (const [name, fn] of MUT) {
    const s2 = fn(SRC);
    if (s2 === SRC) { console.log(`  mutation NOT APPLIED (pattern missing): ${name}`); miss++; continue; }
    let r;
    try { r = runParity(s2, {}); } catch (e) { r = { fails: 1, checks: 0 }; }
    const caught = r.fails > 0;
    console.log(`  mutation ${caught ? "CAUGHT" : "MISSED"}  ${name}  (${r.fails} failing checks)`);
    if (!caught) miss++;
  }
  console.log(`MUTATION CHECK ${miss === 0 ? "PASS" : "FAIL"}: ${MUT.length - miss} of ${MUT.length} mutations detected`);
  if (miss) exit = 1;
}
process.exit(exit);
