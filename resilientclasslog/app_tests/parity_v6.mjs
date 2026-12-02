// JS parity of window.RCLFore6 (shipped inside starter/ai_class_log_v6_proposed.html) against the Python reference (src/rcl/forecast_v6.py).
//  (1) tests/golden_v6/golden_v6.json: every case, target, horizon (alphas 1e-9, bands, log scores 1e-9, claims, p-values 1e-12, labels, gate progress, display for each verdict)
//  (2) the RNG streams (Mulberry32, FNV-1a, Fisher-Yates)
//  (3) the frozen numbers embedded in the HTML against golden "frozen"
//  (4) NEW random weekly tables (app_tests/parity_ref_v6.py, a fresh seed every run unless PARITY_SEED is set) against Python
//  (5) mutation check: perturbed constants must make the suite fail
// Run: node app_tests/parity_v6.mjs        (needs python3 + numpy + pandas, PYTHONPATH=src is set here)
import fs from "fs"; import path from "path"; import url from "url"; import vm from "vm"; import os from "os"; import { spawnSync } from "child_process";
const here = path.dirname(url.fileURLToPath(import.meta.url)), root = path.resolve(here, "..");
const HTML = path.join(root, "starter", "ai_class_log_v6_proposed.html");
const golden = JSON.parse(fs.readFileSync(path.join(root, "tests", "golden_v6", "golden_v6.json"), "utf8"));
const SEED = process.env.PARITY_SEED ? +process.env.PARITY_SEED : (Date.now() % 1000000);
const IDS = ["rcl6-registered", "rcl6-constants", "rclfore6-src"];

function load(src) {                                    // run the three scripts of the page in a bare context
  const ctx = {}; ctx.window = ctx; vm.createContext(ctx);
  for (const id of IDS) {
    const m = src.match(new RegExp('<script id="' + id + '">([\\s\\S]*?)</script>'));
    if (!m) throw new Error("script " + id + " not found");
    vm.runInContext(m[1], ctx, { filename: id });
  }
  return ctx.window.RCLFore6;
}
const dec = (o) => o === "inf" ? Infinity : Array.isArray(o) ? o.map(dec) : o && typeof o === "object" ? Object.fromEntries(Object.entries(o).map(([k, v]) => [k, dec(v)])) : o;

function suite(src, opt = {}) {
  try { return suite1(src, opt); } catch (e) { if (e && e.fail) return e; throw e; }
}
function suite1(src, opt = {}) {
  const R = load(src), K = R.core, res = { n: 0, fail: [] };
  const eq = (name, a, b, tol = 0) => {
    res.n++;
    const ok = cmp(a, b, tol);
    if (!ok && res.fail.length < 40) res.fail.push(name + ": js " + JSON.stringify(a)?.slice(0, 120) + " vs py " + JSON.stringify(b)?.slice(0, 120));
    else if (!ok) res.fail.push(null);
    if (!ok && opt.stopAtFirst) throw res;
  };
  function cmp(a, b, tol) {
    if (b === null || b === undefined) return a === null || a === undefined || (typeof a === "number" && Number.isNaN(a));
    if (typeof b === "number") { if (typeof a !== "number") return false; if (a === b) return true; return Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)); }
    if (Array.isArray(b)) return Array.isArray(a) && a.length === b.length && b.every((v, i) => cmp(a[i], v, tol));
    if (typeof b === "object") return a && Object.keys(b).every(k => cmp(a[k], b[k], tol));
    return a === b;
  }
  const A_of = (A, T) => A.map(c => { const f = new Float64Array(T * K.CH.length); c.forEach((row, t) => row.forEach((v, j) => { f[t * K.CH.length + j] = v; })); return f; });
  const ruleOf = K.FZ.rule;

  // ---------- (2) RNG ----------
  for (const [seed, vals] of Object.entries(golden.rng.mulberry32)) { const r = new K.Mulberry32(+seed); eq("mulberry " + seed, vals.map(() => r.random()), vals, 0); }
  for (const [seed, vals] of Object.entries(golden.rng.stream)) eq("stream " + seed, Array.from(K.stream(+seed, vals.length)), vals, 0);
  for (const [s, v] of Object.entries(golden.rng.fnv1a32)) eq("fnv " + JSON.stringify(s), K.fnv1a32(s), v, 0);
  { const u = K.stream(2024, 55); eq("fy_perms", golden.rng.fy_perms_n12_seed2024.map((_, r) => Array.from(K.fyPerm(u, r * 11, 12))), golden.rng.fy_perms_n12_seed2024, 0); }
  // ---------- (3) frozen numbers ----------
  { const gs = dec(golden.frozen.selection.targets), gr = dec(golden.frozen.rule.rule);
    for (const t of ["V-USE", "V-IMP", "V-HEAVY"]) { eq("frozen model " + t, K.FZ.targets[t].model, gs[t].model); eq("frozen params " + t, K.FZ.targets[t].params, gs[t].params, 0); eq("frozen rule " + t, K.FZ.rule[t], gr[t]); }
    eq("F_weeks", K.FZ.F_weeks, golden.frozen.rule.F_weeks); eq("dose min", K.FZ.dose_claim.min_each, golden.frozen.rule.dose_claim.min_each);
    eq("FC6 claim consts", [K.FC6.PERMS, K.FC6.TREND.p, K.FC6.TREND.d_use, K.FC6.TREND.d_net, K.FC6.TREND.move, K.FC6.LEVEL.p, K.FC6.LEVEL.n, K.FC6.LEVEL.shrink, K.FC6.DOSE.p, K.FC6.DOSE.diff, K.FC6.DOSE.min_each],
      [golden.FC6.CLAIM.perms, golden.FC6.CLAIM.trend.p, golden.FC6.CLAIM.trend.d_use, golden.FC6.CLAIM.trend.d_net, golden.FC6.CLAIM.trend.move, golden.FC6.CLAIM.level.p, golden.FC6.CLAIM.level.n, golden.FC6.CLAIM.level.shrink, golden.FC6.CLAIM.dose.p, golden.FC6.CLAIM.dose.diff, golden.FC6.CLAIM.dose.min_each]);
    eq("baseline consts", [K.FC6.BASE.persist, K.FC6.BASE.trail, K.FC6.BASE.lin, K.FC6.BASE.ridge, K.FC6.BASE.floor, K.FC6.BASE.conc_min], [golden.FC6.BASE.persist, golden.FC6.BASE.trail, golden.FC6.BASE.lin, golden.FC6.BASE.ridge, golden.FC6.BASE.floor, golden.FC6.BASE.conc_min]);
    eq("channel order", K.CH, golden.CH);
    { const okV = v => v === null || ["ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST"].includes(v);   // post-run (docs/25b): a verdict is null, a valid string, or { h4, h8 } of those
      eq("registered verdicts are null or valid", Object.values(R.CONST.VERDICT).every(v => okV(v) || (v && typeof v === "object" && Object.keys(v).sort().join() === "h4,h8" && okV(v.h4) && okV(v.h8))), true); }
  }
  // ---------- (1) golden cases ----------
  const FIXED = { M1: { H: 6, kappa: 6 }, M2a: { H: 6, kappa: 6, kappa_p: 10 }, M2b: { H: 12, kappa: 6, kappa_s: 15, base: "M1" } };
  const FIXED_A4 = { M1_H2: ["M1", { H: 2, kappa: 6 }], M1_win6: ["M1", { H: "win6", kappa: 6 }], M2a_win6: ["M2a", { H: "win6", kappa: 6, kappa_p: 10 }] };
  for (const cs of golden.cases) {
    const T = cs.A[0].length, S = { cells: cs.cells, A: A_of(cs.A, T), T }, o = cs.o, tag = cs.world + "/" + cs.teacher + "/" + o;
    for (const tg of ["V-USE", "V-IMP", "V-HEAVY"]) {
      const g = cs.targets[tg], ctx = K.makeCtx(S, o, tg), pis = g.school, nExp = K.expectedBlockSize(ctx.cnt.map(r => r.reduce((a, b) => a + b, 0)), o - 1), j = K.eventIndex(tg);
      const P = K.pooled(S.A, T), vol = K.dataVolume(P, T, o, tg);
      eq(tag + " " + tg + " volume", vol, g.volume, 1e-12); eq(tag + " " + tg + " n_exp", nExp, g.n_exp);
      for (const h of [4, 8]) {
        const u = K.unlocked(P, T, o, tg, h, ruleOf), gu = g.unlocked[String(h)];
        eq(tag + " " + tg + " unlocked " + h, u.ok, gu.ok); eq(tag + " " + tg + " progress " + h, u.progress, gu.progress, 1e-12);
        const bc = K.blockCounts(ctx.cnt, o, h);
        for (const [m, par] of Object.entries(FIXED)) for (const phi of [16, 64, Infinity]) {
          const e = g.models[`${m}|${h}|${phi === Infinity ? "inf" : phi}`], k = `${tag} ${tg} ${m}|${h}|${phi}`;
          const a0 = K.modelAlpha(m, ctx, par, pis), cap = K.predictAlpha(m, ctx, o, h, tg, par, phi, pis), s = cap.reduce((a, b) => a + b, 0);
          eq(k + " alpha", a0, e.alpha, 1e-9); eq(k + " capped", cap, e.capped, 1e-9); eq(k + " mean", cap.map(v => v / s), e.mean, 1e-9);
          const pm = K.marginalPmf(cap, nExp, j); eq(k + " band", K.shareQuantiles(pm), e.band, 1e-9); eq(k + " pmf sum", pm.reduce((a, b) => a + b, 0), e.pmf_event_n_exp_sum, 1e-9);
          if (e.logscore_block !== undefined) { eq(k + " logscore", K.logscore(cap, bc, tg), e.logscore_block, 1e-9); eq(k + " block", bc, e.block_counts, 0); }
        }
        for (const [nm, [m, par]] of Object.entries(FIXED_A4)) {
          const e = g.models_a4[`${nm}|${h}|32`], cap = K.predictAlpha(m, ctx, o, h, tg, par, 32, pis);
          eq(`${tag} ${tg} ${nm}|${h}`, [K.modelAlpha(m, ctx, par, pis), cap, K.shareQuantiles(K.marginalPmf(cap, nExp, j))], [e.alpha, e.capped, e.band], 1e-9);
        }
        { const e = g.models_a5[`F6|${h}|32`], cap = K.predictAlpha("F6", ctx, o, h, tg, {}, 32, pis);
          eq(`${tag} ${tg} F6|${h}`, [K.modelAlpha("F6", ctx, {}, pis), cap, K.shareQuantiles(K.marginalPmf(cap, nExp, j))], [e.alpha, e.capped, e.band], 1e-9); }
        for (const b of ["Persist3", "Trail6", "AllMean", "LinTrend12"]) {
          const e = g.baselines[`${b}|${h}`], cap = K.baselineAlpha(b, ctx.cnt, o, h, 32, tg);
          eq(`${tag} ${tg} ${b}|${h}`, [cap, K.shareQuantiles(K.marginalPmf(cap, nExp, j))], [e.alpha, e.band], 1e-9);
        }
        for (const v of ["ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST"]) {
          const d = K.displayForecast(S, o, tg, h, v, { rule: ruleOf, piSchool: pis }), e = g.display[`${v}|${h}`], k = `${tag} ${tg} display ${v}|${h}`;
          eq(k + " null-ness", d === null, e === null);
          if (d && e) eq(k, { band: d.band, n_exp: d.n_exp, mean: d.mean, ribbon: d.permission.ribbon, label: d.label, verdict_label: d.verdict_label }, e, 1e-9);
          const ds = K.displayForecast(S, o, tg, h, v, { rule: ruleOf, piSchool: pis, synthetic: true }), es = g.display[`${v}|${h}|synthetic`];
          eq(k + " synthetic null-ness", ds === null, es === null);
          if (ds && es) eq(k + " synthetic", { band: ds.band, tag: ds.permission.tag, ribbon: ds.permission.ribbon }, es, 1e-9);
        }
      }
      eq(`${tag} ${tg} labels`, [K.productLabel(K.FZ.targets[tg].params, K.FZ.targets[tg].model), K.isBaselineProduct(K.FZ.targets[tg].model, K.FZ.targets[tg].params), K.verdictLabel("KEEP-EXPERIMENTAL", K.FZ.targets[tg].model)], [g.product_label, g.baseline_product, g.verdict_label_keep]);
      const fc = tg === "V-IMP" ? 0.1 : 0.5, tr = K.trendClaim(ctx.cnt, o, tg, fc);
      eq(`${tag} ${tg} trend`, [tr.label, tr.T, tr.p, tr.now, tr.move], [g.claims.trend.label, g.claims.trend.T, g.claims.trend.p, g.claims.trend.now, g.claims.trend.move], 1e-12);
      if (tg === "V-IMP") {
        const lv = K.levelClaim(ctx.cnt, o), gl = g.claims.level; eq(`${tag} level`, [lv.label, lv.N, lv.p, lv.R], [gl.label, gl.N, gl.p, gl.R], 1e-12);
        const ds = K.doseClaim(S.A, T, o), gd = g.claims.dose; eq(`${tag} dose`, [ds.label, ds.diff, ds.p, ds.eligible, ds.by_dose], [gd.label, gd.diff, gd.p, gd.eligible, gd.by_dose], 1e-12);
      }
    }
  }
  // ---------- (4) new random tables vs Python ----------
  if (opt.fresh) {
    const ref = opt.fresh;
    ref.tables.forEach((tb, ti) => {
      const S = K.seriesFromTable(tb.rows, tb.T), ex = ref.expected[ti];
      for (const eo of ex.origins) for (const tg of ["V-USE", "V-IMP", "V-HEAVY"]) {
        const o = eo.o, t = eo.targets[tg], tag = `rand${ti}/${ex.kind}/o${o}/${tg}`, ctx = K.makeCtx(S, o, tg), j = K.eventIndex(tg), pis = ex.pi_school[tg];
        const P = K.pooled(S.A, S.T), nExp = K.expectedBlockSize(ctx.cnt.map(r => r.reduce((a, b) => a + b, 0)), o - 1);
        eq(tag + " volume", K.dataVolume(P, S.T, o, tg), dec(t.volume), 1e-12); eq(tag + " n_exp", nExp, t.n_exp);
        for (const h of [4, 8]) {
          const u = K.unlocked(P, S.T, o, tg, h, ruleOf); eq(`${tag} unlocked ${h}`, [u.ok, u.progress], [t.unlocked[h].ok, t.unlocked[h].progress], 1e-12);
          const bc = K.blockCounts(ctx.cnt, o, h);
          Object.entries(t.models).filter(([k]) => k.endsWith("|" + h)).forEach(([k, e]) => {
            const par = dec(e.par), phi = dec(e.phi), a0 = K.modelAlpha(e.model, ctx, par, pis), cap = K.predictAlpha(e.model, ctx, o, h, tg, par, phi, pis);
            eq(`${tag} model ${k} ${e.model}`, [a0, cap, K.shareQuantiles(K.marginalPmf(cap, nExp, j))], [e.alpha, e.capped, e.band], 1e-9);
            if (e.logscore_block !== undefined) eq(`${tag} model ${k} logscore`, K.logscore(cap, bc, tg), e.logscore_block, 1e-9);
          });
          Object.entries(t.baselines).filter(([k]) => k.endsWith("|" + h)).forEach(([k, e]) => {
            const cap = K.baselineAlpha(k.split("|")[0], ctx.cnt, o, h, e.phi, tg); eq(`${tag} baseline ${k}`, [cap, K.shareQuantiles(K.marginalPmf(cap, nExp, j))], [e.alpha, e.band], 1e-9);
          });
          for (const v of ["ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST", null]) for (const syn of [0, 1]) {
            const d = K.displayForecast(S, o, tg, h, v, { rule: ruleOf, piSchool: pis, synthetic: !!syn }), e = t.display[`${v === null ? "None" : v}|${h}|${syn}`];
            eq(`${tag} display ${v}|${h}|${syn} null-ness`, d === null, e === null);
            if (d && e) eq(`${tag} display ${v}|${h}|${syn}`, { band: d.band, n_exp: d.n_exp, mean: d.mean, ribbon: d.permission.ribbon, tag: d.permission.tag, label: d.label, verdict_label: d.verdict_label, baseline_product: d.baseline_product }, e, 1e-9);
          }
        }
        const tr = K.trendClaim(ctx.cnt, o, tg, t.claims.trend_fc), gt = t.claims.trend;
        eq(`${tag} trend`, [tr.label, tr.T, tr.p, tr.now, tr.move], [gt.label, gt.T, gt.p, gt.now, gt.move], 1e-12);
        if (tg === "V-IMP") {
          const lv = K.levelClaim(ctx.cnt, o), gl = t.claims.level; eq(`${tag} level`, [lv.label, lv.N, lv.p, lv.R], [gl.label, gl.N, gl.p, gl.R], 1e-12);
          const ds = K.doseClaim(S.A, S.T, o), gd = t.claims.dose; eq(`${tag} dose`, [ds.label, ds.diff, ds.p, ds.eligible], [gd.label, gd.diff, gd.p, gd.eligible], 1e-12);
        }
      }
    });
  }
  return res;
}

const src = fs.readFileSync(HTML, "utf8");
// ---------- Python reference for fresh tables ----------
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "parity_v6_")), outJson = path.join(tmp, "ref.json");
const py = spawnSync("python3", [path.join(here, "parity_ref_v6.py"), outJson, String(SEED), "36"], { env: { ...process.env, PYTHONPATH: path.join(root, "src") }, encoding: "utf8" });
if (py.status !== 0) { console.error("python reference failed:\n" + py.stderr + py.stdout); process.exit(2); }
const fresh = JSON.parse(fs.readFileSync(outJson, "utf8")); fs.rmSync(tmp, { recursive: true, force: true });

let bad = 0; const ok = (c, m) => { if (!c) { bad++; console.log("FAIL " + m); } };
const base = suite(src, { fresh });
console.log(`parity_v6: golden + ${fresh.tables.length} fresh random tables (seed ${SEED}): ${base.n} comparisons, ${base.fail.filter(Boolean).length} failures`);
base.fail.filter(Boolean).slice(0, 25).forEach(f => console.log("  " + f));
bad += base.fail.length ? 1 : 0;

// ---------- (5) mutation check: every mutant must be caught ----------
const MUT = [
  ["phi cap off by one step", s => s.replace("(phi !== INF && s > phi) ?", "(phi !== INF && s > phi * 1.01) ?"), 1],
  ["trend seed string v6 -> v7", s => s.replace('fnv1a32("v6|" + target + "|trend|"', 'fnv1a32("v7|" + target + "|trend|"'), 1],
  ["level seed string", s => s.replace('"v6|V-IMP|level|"', '"v6|V-USE|level|"'), 1],
  ["dose seed string", s => s.replace('"v6|V-IMP|dose|"', '"v6|V-IMP|dose2|"'), 1],
  ["one threshold (W 10 -> 11, V-USE h4)", s => s.replace('rule: { "V-USE": { "4": { W: 10, S8: 15 }', 'rule: { "V-USE": { "4": { W: 11, S8: 15 }'), 1],
  ["one threshold (R12 15 -> 14, V-IMP h8)", s => s.replace('"8": { W: 10, S8: 15, R12: 15 } },\n          "V-HEAVY"', '"8": { W: 10, S8: 14, R12: 15 } },\n          "V-HEAVY"'), 1],
  ["F6 window 6 -> 5", s => s.replace("A5_WINDOW: 6", "A5_WINDOW: 5"), 1],
  ["V-IMP kappa 20 -> 21", s => s.replace("kappa: 20, kappa_s: 40", "kappa: 21, kappa_s: 40"), 1],
  ["phi V-USE 32 -> 16", s => s.replace('"V-USE": { model: "F6", params: { phi4: 32, phi8: 16 } }', '"V-USE": { model: "F6", params: { phi4: 16, phi8: 16 } }'), 1],
  ["quantile slack", s => s.replace("var v = q - 1e-12", "var v = q + 1e-3"), 1],
  ["mulberry constant", s => s.split("0x6D2B79F5").join("0x6D2B79F4"), 1],
  ["freshness window 2 -> 3", s => s.replace("F_weeks: 2,", "F_weeks: 3,"), 1],
];
for (const [name, f] of MUT) {
  const m = f(src); ok(m !== src, `mutation "${name}" did not change the source (pattern stale)`);
  let r; try { r = suite(m, { fresh, stopAtFirst: true }); } catch (e) { r = { fail: ["throws " + e.message] }; }
  const caught = r.fail.length > 0; ok(caught, `mutation "${name}" was NOT caught`);
  console.log(`  mutation ${caught ? "caught" : "MISSED"}: ${name} (${r.fail.length} comparisons failed)`);
}
console.log(bad ? `parity_v6: ${bad} PROBLEM(S)` : "parity_v6: all parity comparisons agree and every mutant is caught");
process.exit(bad ? 1 : 0);
