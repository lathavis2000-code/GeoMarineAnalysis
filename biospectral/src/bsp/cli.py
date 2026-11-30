"""Command line entry points:  python -m bsp.cli {stage1,stage1b,stage2,scale,stage3,all} [--seed S] [--quick] [--out DIR]

RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED.
"""
import argparse
import concurrent.futures as cf
import hashlib
import json
import os
import platform
import sys
import time

import numpy as np

from . import (degradation, design_field, fv, materials, scale_check, spectral, stage1, stage2, tradeoff, viz)
from .grid import Grid
from .params import (LABEL, LIMITATIONS, PARAMS, DegParams, EnzymeParams, MaterialParams, SoluteParams, ReachTarget)

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.abspath(os.path.join(HERE, "..", "..", "results"))


def _json_default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dump_json(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=_json_default)


def run_meta(stage, seed, t0, extra=None):
    import matplotlib
    import scipy
    m = dict(stage=stage, seed=seed, runtime_s=round(time.time() - t0, 2), label=LABEL, limitations=LIMITATIONS,
             numpy=np.__version__, scipy=scipy.__version__, matplotlib=matplotlib.__version__,
             python=platform.python_version(), n_unverified_params_used=PARAMS.n_unverified(),
             unverified_params_used=PARAMS.unverified_names())
    if extra:
        m.update(extra)
    return m


def write_params_resolved(out):
    d = {k: dict(v, verified_bool=(v["verified"] == "Y")) for k, v in PARAMS.raw.items()}
    dump_json(d, os.path.join(out, "params_resolved.json"))


# ------------------------------------------------------------------------------------------------ stage 1
def cmd_stage1(a):
    t0 = time.time()
    out = os.path.join(a.out, "stage1")
    os.makedirs(out, exist_ok=True)
    PARAMS.used.clear()
    mat, sol, enz = MaterialParams.from_params(), SoluteParams.mmp(), EnzymeParams.from_params()
    N, L = (40, 400.0) if a.quick else (80, 400.0)
    grid = Grid(N, L)
    target = stage1.default_target(grid, mat, sol, enz)
    seeds = [a.seed + k for k in range(2 if a.quick else 5)]
    res = stage1.run_design(target, mat, enz, seed=a.seed, N=N, L=L, seeds=seeds, maxiter=60 if a.quick else 150,
                            verbose=True)
    # mesh convergence (fix D2): re-evaluate (not re-optimise) the design on N, 2N, 4N, 8N with a physically fixed
    # filter radius, source position and reach-strip width; report target error at EVERY level, not only two.
    levels = (N, 2 * N) if a.quick else (N, 2 * N, 4 * N, 8 * N)
    gi, tgt_err = {}, {}
    for NN in levels:
        R, _ = stage1.reevaluate(res.theta, res.meta["beta"], res.meta["filter_radius_cells"] * NN / N, NN, L, mat, sol, enz, target)
        gi[NN] = dict(Rx=float(R["Rx"]), Ry=float(R["Ry"]))
        tgt_err[NN] = dict(x=float(abs(R["Rx"] - target.Rx_um) / target.Rx_um), y=float(abs(R["Ry"] - target.Ry_um) / target.Ry_um))
    succ = [max(abs(gi[b]["Rx"] - gi[a_]["Rx"]) / gi[a_]["Rx"], abs(gi[b]["Ry"] - gi[a_]["Ry"]) / gi[a_]["Ry"])
            for a_, b in zip(levels[:-1], levels[1:])]
    gi_change = succ[0]
    finest = levels[-1]
    conv_err = max(tgt_err[finest]["x"], tgt_err[finest]["y"])
    # point source check
    ps_chk = {}
    for NN in ((32, 64) if a.quick else (64, 128, 256)):
        r, e = stage1.point_source_check(NN)
        ps_chk[NN] = dict(max_rel_err=float(e.max()), mean_rel_err=float(e.mean()))
    cont = materials.contrast(mat, sol, enz)
    errx = abs(res.reach["Rx"] - target.Rx_um) / target.Rx_um
    erry = abs(res.reach["Ry"] - target.Ry_um) / target.Ry_um
    base = res.baseline
    summary = dict(target=target.__dict__, reach_measured=dict(Rx=res.reach["Rx"], Ry=res.reach["Ry"]),
                   rel_err=dict(x=errx, y=erry), meets_5pct=bool(errx <= 0.05 and erry <= 0.05),
                   uniform_baseline=dict(s=base["s"], err=base["err"], cannot_do_anisotropy=bool(base["err"] > 0.2)),
                   cap_ok=res.cap_ok, feasible=res.feasible, all_seeds=res.all_seed_J,
                   grid_independence=dict(reach=gi, max_rel_change=gi_change, ok=bool(gi_change < 0.03),
                                          successive_rel_changes=succ, target_error_by_N=tgt_err,
                                          converged_target_error=conv_err, finest_N=finest,
                                          meets_5pct_at_finest_grid=bool(conv_err <= 0.05)),
                   point_source_check=ps_chk, material_contrast=cont,
                   note_pore_vs_mesh="p(um) does not affect transport here (p >> mesh xi); the nm mesh xi(s) sets D_eff (design R5).",
                   meta=res.meta)
    dump_json(summary, os.path.join(out, "summary.json"))
    np.savez(os.path.join(out, "design.npz"), s=res.s, theta=res.theta, E=res.E)
    viz.plot_stage1(res, grid, target, os.path.join(out, "stage1_design.png"))
    dump_json(run_meta("stage1", a.seed, t0, dict(N=N, L_um=L)), os.path.join(out, "run_meta.json"))
    print(json.dumps({k: summary[k] for k in ("rel_err", "meets_5pct", "uniform_baseline", "cap_ok", "feasible")}, default=_json_default))
    print("grid independence change:", gi_change, "successive:", succ, "target error by N:", tgt_err, "point source:", ps_chk)
    return summary


# ------------------------------------------------------------------------------------------------ stage 1b
def _tradeoff_outputs(res, out, prefix, seed):
    os.makedirs(out, exist_ok=True)
    csv = os.path.join(out, prefix + "sweep.csv")
    h = tradeoff.write_csv(csv, res)
    txt = tradeoff.summary_text(res, h)
    adm = res["cap_admissible"].astype(bool)
    stats = tradeoff.window_stats(res, adm, seed=seed)
    fc = tradeoff.failure_counts(res, adm)
    rho = tradeoff.rank_correlation(res, adm)
    empty = tradeoff.window_stats(res)["n_window"] == 0
    slices = [("cap_fraction vs D_nutrient", tradeoff.slice2d(res, "cap_fraction", "D_nutrient_free_um2_s", mask=adm, ylog=True),
               "cap fraction = pore_cap / d_squeeze", "log10 D_nutrient_free (um^2/s)"),
              ("cap_fraction vs K_bind_drug", tradeoff.slice2d(res, "cap_fraction", "K_bind_drug", mask=adm, ylog=True),
               "cap fraction = pore_cap / d_squeeze", "log10(1+K_bind_drug)")]
    paths = viz.plot_tradeoff(res, slices, stats, fc, rho, os.path.join(out, prefix + "tradeoff"), empty)
    with open(os.path.join(out, prefix + "summary.txt"), "w") as f:
        f.write(txt + "\n\n" + LABEL + "\n" + LIMITATIONS + "\n")
    summ = dict(csv_sha256=h, window_all=tradeoff.window_stats(res, seed=seed), window_admissible=stats,
                window_se_consistent=tradeoff.window_stats(res, adm & res["se_consistent"].astype(bool), seed=seed),
                window_reduced_valid=tradeoff.window_stats(res, adm & res["reduced_valid"].astype(bool), seed=seed),
                failures=fc, rank_correlation=rho, empty_window=bool(empty), meta=res["meta"],
                score_ranges={k: [float(res[k].min()), float(res[k].max())] for k in
                              ("score_squeeze_block", "score_enzyme_reach_match", "score_nutrient", "score_drug")},
                R_um_percentiles=[float(x) for x in np.percentile(res["R_um"], [5, 50, 95])],
                nutrient_frac_percentiles=[float(x) for x in np.percentile(res["nutrient_frac"], [5, 50, 95])],
                t90_drug_percentiles_s=[float(x) for x in np.percentile(res["t90_drug_s"], [5, 50, 95])],
                reduced_valid_fraction=float(res["reduced_valid"].mean()))
    return summ, txt, paths


def cmd_stage1b(a):
    t0 = time.time()
    out = os.path.join(a.out, "stage1b")
    os.makedirs(out, exist_ok=True)
    PARAMS.used.clear()
    n, ne = (200, 50) if a.quick else (2000, 500)
    res = tradeoff.run_sweep(n_samples=n, n_explore=ne, seed=a.seed)
    summ, txt, _ = _tradeoff_outputs(res, out, "", a.seed)
    val = tradeoff.validate_reduced(res, n=5 if a.quick else 20, seed=a.seed)
    summ["validation_reduced_vs_2d"] = dict(rows=val,
        max_R_relerr=max(r["R_relerr"] for r in val), max_nutrient_abserr=max(r["nf_abserr"] for r in val),
        max_C_diff=max(r["C_maxdiff"] for r in val), n=len(val),
        passes=bool(max(r["R_relerr"] for r in val) < 0.05 and max(r["nf_abserr"] for r in val) < 0.02),
        scope_note=("WEAK validation (D9): reach is compared for UNIFORM s only (the reduced radial model cannot represent "
                    "non-uniform s); the nutrient comparison is 1D slab at the sweep resolution vs 2D at a coarser independent grid "
                    "(same constitutive code, so it tests the reduction and discretisation, not the physics). The reduction is NOT "
                    "validated for spatially varying designs."))
    # supplementary run: thin scaffold (400 um) as a sensitivity, not a replacement of the plan default of 1000 um
    res2 = tradeoff.run_sweep(n_samples=n, n_explore=0, seed=a.seed, L=400.0)
    out2 = os.path.join(out, "thin_L400")
    summ2, txt2, _ = _tradeoff_outputs(res2, out2, "", a.seed)
    summ["supplementary_thin_scaffold_L400"] = summ2
    dump_json(summ, os.path.join(out, "summary.json"))
    dump_json(run_meta("stage1b", a.seed, t0, dict(n_samples=n, n_explore=ne)), os.path.join(out, "run_meta.json"))
    print(txt)
    print("--- thin scaffold L=400 ---")
    print(txt2)
    print("validation:", {k: summ["validation_reduced_vs_2d"][k] for k in ("max_R_relerr", "max_nutrient_abserr", "passes")})
    return summ


# ------------------------------------------------------------------------------------------------ stage 2
def _kappa_pipeline(kappa, seed, quick, N):
    bounds = stage2.default_bounds(kappa)
    alphas = np.logspace(-5, -1, 9)
    mi = 40 if quick else 100
    par = stage2.pareto(N=N, kappa=kappa, alphas=alphas, seed=seed, maxiter=mi, n_seeds=1, refine=2)
    ok = [p for p in par if p["max_eig_err"] <= 0.01]
    pick = max(ok, key=lambda p: p["ipr"]) if ok else min(par, key=lambda p: p["max_eig_err"])
    loc = stage2.run_localization(bounds=bounds, seed=seed, N=N, alpha=pick["alpha"], n_seeds=2 if quick else 5,
                                  maxiter=60 if quick else 200, n_baseline=6 if quick else 20, refine=2)
    extra = {}
    if kappa == 100.0 and not quick:
        for name, sc, gap in (("scale0.7", 0.7, False), ("scale1.5", 1.5, False), ("gap", 1.0, True)):
            r = stage2.run_localization(bounds=bounds, seed=seed, N=N, alpha=pick["alpha"], n_seeds=3, maxiter=100,
                                        scale=sc, gap=gap, n_baseline=10, refine=2)
            extra[name] = dict(verdict=r.meta["verdict"], targets=r.meta["targets"], ipr=r.ipr)
    return kappa, dict(pareto=[{k: v for k, v in p.items() if k != "run"} for p in par], pareto_runs_c=[p["run"]["c"] for p in par],
                       picked_alpha=pick["alpha"], loc=loc, extra=extra, N=N)


def cmd_stage2(a):
    t0 = time.time()
    out = os.path.join(a.out, "stage2")
    os.makedirs(out, exist_ok=True)
    PARAMS.used.clear()
    for name in ("G_min_kPa", "G_max_kPa", "c_contrast_max", "rho_kg_m3"):
        PARAMS.get(name)          # parameters defining the stiffness window / density (counted as unverified)
    N = 28 if a.quick else 40
    kappas = (10.0,) if a.quick else (3.0, 10.0, 100.0)
    summary = {}
    with cf.ProcessPoolExecutor(max_workers=min(len(kappas), 3)) as ex:
        futs = [ex.submit(_kappa_pipeline, k, a.seed, a.quick, N) for k in kappas]
        results = dict(f.result() for f in futs)
    for kappa, r in results.items():
        loc = r["loc"]
        prob = stage2.Stage2Problem(N, stage2.default_bounds(kappa), loc.meta["targets"], 0, r["picked_alpha"])
        tag = f"kappa{kappa:g}"
        # guard against discretisation overfitting: re-evaluate (not re-optimise) the design on 2N (also used in the
        # objective) and on 4N (independent check); filter radius scaled in cells so the physical field is unchanged
        bnd = stage2.default_bounds(kappa)
        tg = np.asarray(loc.meta["targets"])
        refined_all = {}
        for fac in (2, 4):
            Nf = fac * N
            gf = Grid(Nf, 1.0, Nx=int(round(1.3 * Nf)))
            sf, _ = design_field.build(loc.theta, gf, 8.0, 1.5 * fac)
            cf_ = bnd["kappa"] ** -0.5 + sf * (bnd["kappa"] ** 0.5 - bnd["kappa"] ** -0.5)
            lamf, Uf, _ = spectral.eigen_solve(cf_, gf, fv.DIRICHLET, k=6)
            refined_all[fac] = dict(eig_err=[float(x) for x in np.abs(lamf[:3] - tg) / tg], ipr=spectral.ipr(Uf[:, 0], gf),
                                    area80=spectral.area_fraction_for_energy(Uf[:, 0], gf, 0.8))
        refined = refined_all[2]
        viz.plot_stage2(loc, prob, r["pareto"], os.path.join(out, f"stage2_{tag}.png"))
        np.savez(os.path.join(out, f"design_{tag}.npz"), c=loc.c, s=loc.s, theta=loc.theta, lam=loc.lam, U=loc.U[:, :3])
        b = loc.baselines
        summary[tag] = dict(kappa=kappa, picked_alpha=r["picked_alpha"], pareto=r["pareto"], n_pareto=len(r["pareto"]),
                            verdict=loc.meta["verdict"], targets=loc.meta["targets"], lam=loc.lam[:3],
                            all_seeds=loc.meta["all_seeds"], G_in_bounds=loc.meta["G_in_bounds"],
                            degenerate_hits=loc.meta["degenerate_hits"], extra_targets=r["extra"],
                            baselines=dict(uniform=b["uniform"], soft_inclusion=b["soft_inclusion"],
                                           random_smooth_median=b["random_smooth"]["median"],
                                           random_smooth_max=float(np.max(b["random_smooth"]["ipr"])),
                                           random_blocks_median=b["random_blocks"]["median"],
                                           random_blocks_max=float(np.max(b["random_blocks"]["ipr"]))),
                            refined_2N=refined, refined_4N=refined_all[4], G_range_kPa=[1.0, kappa], grid=dict(N=N, Nx=int(round(1.3 * N))))
        print(tag, "alpha", r["picked_alpha"], "verdict", loc.meta["verdict"])
    dump_json(summary, os.path.join(out, "summary.json"))
    dump_json(run_meta("stage2", a.seed, t0, dict(N=N)), os.path.join(out, "run_meta.json"))
    return summary


# ------------------------------------------------------------------------------------------------ scale check
def cmd_scale(a):
    t0 = time.time()
    out = os.path.join(a.out, "scale_check")
    os.makedirs(out, exist_ok=True)
    PARAMS.used.clear()
    tab = scale_check.regime_map()
    tab_rect = scale_check.regime_map(aspect=1.3)
    fn, fa, err = scale_check.numeric_f11_check(N=64 if a.quick else 128)
    rows = ["G_kPa,L_mm,f11_Hz,band,zeta_KV,Q_KV,overdamped_KV,zeta_tan,overdamped_tan,tau_poro_s,f_times_tau_poro"]
    for i in range(tab["f11_Hz"].shape[0]):
        for j in range(tab["f11_Hz"].shape[1]):
            rows.append(",".join(str(x) for x in (tab["G_Pa"][i, j] / 1e3, tab["L_m"][i, j] * 1e3, "%.6g" % tab["f11_Hz"][i, j],
                                                  tab["band"][i, j], "%.4g" % tab["zeta_kv"][i, j], "%.4g" % tab["Q_kv"][i, j],
                                                  bool(tab["overdamped_kv"][i, j]), "%.4g" % tab["zeta_tan"][i, j],
                                                  bool(tab["overdamped_tan"][i, j]), "%.4g" % tab["tau_p_s"][i, j],
                                                  "%.4g" % tab["f_tau_p"][i, j], tab["poroelastic"][i, j])))
    with open(os.path.join(out, "regime_table.csv"), "w") as f:
        f.write("\n".join(rows) + "\n# " + LABEL + "\n")
    summary = dict(numeric_f11=dict(f_num=fn, f_analytic=fa, rel_err=err, ok=bool(err < 0.005)),
                   known_case_G10kPa_rho1000_L1mm=float(scale_check.f11_square(1e4, 1000.0, 1e-3)),
                   required_length_m=scale_check.required_length_table(),
                   eta_sensitivity_G10kPa_L1mm=scale_check.eta_sensitivity(),
                   table=dict(G_kPa=tab["G_Pa"][:, 0] / 1e3, L_mm=tab["L_m"][0] * 1e3, f11_Hz=tab["f11_Hz"], band=tab["band"],
                              zeta_kv=tab["zeta_kv"], overdamped_kv=tab["overdamped_kv"], zeta_tan=tab["zeta_tan"],
                              tau_p_s=tab["tau_p_s"], f_tau_p=tab["f_tau_p"], poroelastic_limit=tab["poroelastic"]),
                   table_aspect1p3_f11_Hz=tab_rect["f11_Hz"], params=tab["params"],
                   n_in_cell_band_0p1_100=int(np.sum(tab["band"] == "in 0.1-100 Hz")),
                   n_in_ultrasound_band=int(np.sum(tab["band"] == "in 80 kHz-0.67 MHz")),
                   note="Pass criterion is the table existing with verified units, not an outcome. eta and tan_delta are unverified assumptions.")
    dump_json(summary, os.path.join(out, "summary.json"))
    viz.plot_scale(tab, os.path.join(out, "scale_regime_map.png"))
    dump_json(run_meta("scale_check", a.seed, t0), os.path.join(out, "run_meta.json"))
    print("f11 numeric check:", summary["numeric_f11"])
    for i in range(tab["f11_Hz"].shape[0]):
        print([f"{tab['f11_Hz'][i, j]:.4g}Hz {tab['band'][i, j]} KV:{'over' if tab['overdamped_kv'][i, j] else 'under'}" for j in range(tab["f11_Hz"].shape[1])])
    return summary


# ------------------------------------------------------------------------------------------------ stage 3
def cmd_stage3(a):
    t0 = time.time()
    out = os.path.join(a.out, "stage3")
    os.makedirs(out, exist_ok=True)
    PARAMS.used.clear()
    mat, sol, enz, deg = MaterialParams.from_params(), SoluteParams.mmp(), EnzymeParams.from_params(), DegParams.from_params()
    s1p = os.path.join(a.out, "stage1", "design.npz")
    s1d = np.load(s1p) if os.path.exists(s1p) else None
    N = 24 if a.quick else 48
    L = 400.0
    grid = Grid(N, L)
    if s1d is not None:
        s, _ = design_field.build(s1d["theta"], grid, 8.0, 2.0 * N / 80)
    else:
        s, _ = design_field.build(np.random.default_rng(a.seed).normal(0, 0.3, (10, 10)), grid, 4.0, 1.0)
    G0 = None
    s2p = os.path.join(a.out, "stage2", "design_kappa100.npz")
    if os.path.exists(s2p):
        from scipy.ndimage import zoom
        c2 = np.load(s2p)["c"]
        G0 = zoom(c2, (N / c2.shape[0], N / c2.shape[1]), order=1)
        G0 = np.clip(G0, c2.min(), c2.max())
    t_end = 5e3 if a.quick else 2e4
    on = degradation.run(s, enz, mat, t_end=t_end, L=L, G0_field=G0, deg=deg, n_snap=12)
    off = degradation.run(s, enz, mat, t_end=t_end, L=L, G0_field=G0, deg=deg, n_snap=12, feedback=False)
    # dt halving (small grid)
    Ns = 20 if a.quick else 32
    gs = Grid(Ns, L)
    ss, _ = design_field.build(s1d["theta"] if s1d is not None else np.random.default_rng(a.seed).normal(0, 0.3, (10, 10)), gs, 8.0, 2.0 * Ns / 80)
    te = 3e3 if a.quick else 1e4
    r1 = degradation.run(ss, enz, mat, t_end=te, L=L, deg=deg, n_snap=6, dt=None)
    r2 = degradation.run(ss, enz, mat, t_end=te, L=L, deg=deg, n_snap=6, dt=r1.meta["dt"] / 2)
    dt_check = dict(dt=r1.meta["dt"], t_breach_dt=r1.t_breach, t_breach_dt_half=r2.t_breach,
                    t_breach_rel_change=(abs(r1.t_breach - r2.t_breach) / r1.t_breach) if np.isfinite(r1.t_breach) and np.isfinite(r2.t_breach) else None,
                    lam1_drift_rel_change=float(abs(r1.lam_hist[-1, 0] / r1.lam_hist[0, 0] - r2.lam_hist[-1, 0] / r2.lam_hist[0, 0]) / (r1.lam_hist[-1, 0] / r1.lam_hist[0, 0])))
    # sensitivity
    sens = []
    if not a.quick:
        base_vals = dict(k_cat_mmp=deg.k_cat_mmp, K_bind_mmp=enz.K_bind, mmp_source_rate=deg.S_hat)
        grids = dict(k_cat_mmp=[1e-3, 3.83e-2, 7.25e-2], K_bind_mmp=[0.0, 10.0, 1000.0], mmp_source_rate=[0.1, 1.0, 10.0])
        for name, vals in grids.items():
            for v in vals:
                kw = dict(base_vals)
                kw[name] = v
                d2 = DegParams.from_params(k_cat_mmp=kw["k_cat_mmp"], S_hat=kw["mmp_source_rate"])
                e2 = EnzymeParams.from_params(K_bind=kw["K_bind_mmp"])
                r = degradation.run(ss, e2, mat, t_end=te, L=L, deg=d2, n_snap=6, compute_spectral=False)
                sens.append(dict(name=name, value=v, t_breach=r.t_breach, breach=r.breach_msg, reach_end=r.reach[-1].tolist()))
        # corner: fastest and slowest
        for lab, kw in (("corner_fast", dict(k=7.25e-2, K=0.0, S=10.0)), ("corner_slow", dict(k=1e-3, K=1000.0, S=0.1))):
            d2 = DegParams.from_params(k_cat_mmp=kw["k"], S_hat=kw["S"])
            e2 = EnzymeParams.from_params(K_bind=kw["K"])
            r = degradation.run(ss, e2, mat, t_end=te, L=L, deg=d2, n_snap=6, compute_spectral=False)
            sens.append(dict(name=lab, value=0.0, params=kw, t_breach=r.t_breach, breach=r.breach_msg, reach_end=r.reach[-1].tolist()))
    # k_cat = 0 static check
    d0 = DegParams.from_params(k_cat_mmp=0.0)
    r0 = degradation.run(ss, enz, mat, t_end=2e3, L=L, deg=d0, n_snap=3)
    static_dev = float(np.max(np.abs(r0.X - 1.0)))
    summary = dict(t_breach=on.t_breach, breach_msg=on.breach_msg, t_breach_feedback_off=off.t_breach, breach_msg_off=off.breach_msg,
                   reach_start_end_on=on.reach[[0, -1]].tolist(), reach_start_end_off=off.reach[[0, -1]].tolist(),
                   lam_ratio_end=(on.lam_hist[-1] / on.lam_hist[0]).tolist(), ipr_start_end=[float(on.ipr_hist[0]), float(on.ipr_hist[-1])],
                   p_max_start_end=[float(on.p[0]), float(on.p[-1])], G_mean_ratio_end=float(on.G[-1]),
                   X_min=float(on.X.min()), X_monotone=bool(np.all(np.diff(on.X, axis=0) <= 1e-14)),
                   ledger=on.ledger, dt_check=dt_check, sensitivity=sens, kcat0_max_deviation=static_dev,
                   meta=on.meta, used_stage2_G0=G0 is not None, used_stage1_design=s1d is not None,
                   note="Stiffness field G0 from stage 2 resampled to the stage-3 grid (aspect not preserved); unverified parameters throughout.")
    dump_json(summary, os.path.join(out, "summary.json"))
    np.savez(os.path.join(out, "stage3_run.npz"), t=on.t, X=on.X, p=on.p, reach=on.reach, lam=on.lam_hist, ipr=on.ipr_hist)
    viz.plot_stage3(on, off, grid, mat.d_squeeze_um, os.path.join(out, "stage3_degradation.png"), sens or None)
    dump_json(run_meta("stage3", a.seed, t0, dict(N=N, t_end=t_end)), os.path.join(out, "run_meta.json"))
    print("stage3:", on.breach_msg, "| off:", off.breach_msg, "| dt check:", dt_check)
    return summary


def cmd_all(a):
    write_params_resolved(a.out)
    for f in (cmd_stage1, cmd_stage1b, cmd_stage2, cmd_scale, cmd_stage3):
        f(a)


def main(argv=None):
    p = argparse.ArgumentParser(prog="bsp", description=LABEL)
    p.add_argument("cmd", choices=["stage1", "stage1b", "stage2", "scale", "stage3", "all"])
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--quick", action="store_true", help="tiny grids / few iterations (smoke test)")
    p.add_argument("--out", default=DEFAULT_OUT)
    a = p.parse_args(argv)
    print("[" + LABEL + "]")
    write_params_resolved(a.out)
    {"stage1": cmd_stage1, "stage1b": cmd_stage1b, "stage2": cmd_stage2, "scale": cmd_scale, "stage3": cmd_stage3,
     "all": cmd_all}[a.cmd](a)


if __name__ == "__main__":
    main()
