"""Study pipeline: designs -> forced TL spectra -> band metrics -> statistics. Deterministic given (seed, settings)."""
import concurrent.futures as cf
import functools
import time

import numpy as np

from bsp import stage2

from . import analysis, designs, forced, search

ETAS = (0.01, 0.05, 0.1)


def settings(quick):
    if quick:
        return dict(N=24, n_freq=48, seeds=2, maxiter=40, n_random=6, refine=2, alpha=1e-2, alphas_family=(0.0, 1e-1),
                    family_seeds=1,
                    n_islands=6, n_translate=6, ds_seeds=2, ds_budgets=(8, 24), ds_proxy=24)
    return dict(N=32, n_freq=240, seeds=8, maxiter=120, n_random=20, refine=2, alpha=1e-2,
                alphas_family=(0.0, 1e-4, 1e-3, 1e-1), family_seeds=2,
                n_islands=40, n_translate=40, ds_seeds=5, ds_budgets=search.BUDGETS, ds_proxy=search.PROXY_NFREQ)


def band(N, aspect=1.3, n_freq=240):
    """Band covering the first six uniform-panel Dirichlet eigenfrequencies: [0.8 w1, 1.05 w6]."""
    g = designs.make_grid(N, aspect)
    lam = stage2.continuum_uniform_eigs(g, 6)
    w = np.sqrt(lam)
    return np.linspace(0.8 * w[0], 1.05 * w[5], n_freq), w


@functools.lru_cache(maxsize=4)
def _problem(N, n_panel, omegas_key):
    om = np.array(omegas_key)
    geo = forced.make_geometry(1.0 / N, N, n_panel)
    return forced.ForcedProblem(geo, om)


def spectrum_job(args):
    """args = (key, c, etas, N, omegas tuple). Returns (key, {eta: spec}). Picklable."""
    key, c, etas, N, om_key = args
    fp = _problem(N, c.shape[1], om_key)
    return key, {eta: fp.spectrum(c, eta) for eta in etas}


def proxy_job(args):
    """Proxy score (band-mean TL at search.SEARCH_ETA on a coarse grid) of one direct-search candidate."""
    kappa, family, mean_s, seed, k, N, om_key = args
    grid = designs.make_grid(N)
    s, _ = search.candidate(kappa, grid, mean_s, seed, k, family)
    fp = _problem(N, grid.Nx, om_key)
    return float(fp.spectrum(designs.c_from_s(s, kappa), search.SEARCH_ETA, False)["TL"].mean())


def _pmap(fn, items, jobs):
    if jobs <= 1:
        return [fn(a) for a in items]
    with cf.ProcessPoolExecutor(max_workers=jobs) as ex:
        return list(ex.map(fn, items, chunksize=1))


def run_kappa(kappa, seed, cfg, jobs, cache_dir, log=print):
    """Full study at one contrast. Returns dict with per-design metrics, spectra, statistics."""
    N = cfg["N"]
    t0 = time.time()
    grid = designs.make_grid(N)
    omegas, w6 = band(N, n_freq=cfg["n_freq"])
    om_key = tuple(float(x) for x in omegas)

    # 1. optimised designs (stage-2 optimiser, multi-start)
    opt_args = [(kappa, N, seed + k, cfg["maxiter"], cfg["alpha"], cfg["refine"], cache_dir) for k in range(cfg["seeds"])]
    runs = _pmap(designs.optimise_one, opt_args, jobs)
    verdicts, base = designs.judge_optimised(kappa, N, runs, cfg["alpha"], cfg["refine"])
    feasible = [i for i, v in enumerate(verdicts) if v["eig_ok"]]
    log(f"  kappa={kappa:g}: optimiser {time.time() - t0:.0f}s, eigen-feasible {len(feasible)}/{len(runs)}, "
        f"IPR {[round(float(r['ipr']), 2) for r in runs]}")
    used = feasible if feasible else [int(np.argmin([max(r['eig_err'][:3]) for r in runs]))]
    des_s_mean = float(np.mean([runs[i]["s"].mean() for i in used]))

    # 2. design list
    items = []   # (key, kind, c, etas)
    all_etas = (0.0,) + ETAS
    c_unif = designs.uniform(grid, 1.0)
    items.append(("uniform_c1", "uniform", c_unif, all_etas))
    mean_c = float(np.mean([runs[i]["c"].mean() for i in used]))
    items.append(("uniform_eqvol", "uniform_equal_volume", designs.uniform(grid, mean_c), ETAS))
    for i in used:
        items.append((f"opt_s{int(runs[i]['seed'])}", "optimised", runs[i]["c"], all_etas))
    rnd = designs.random_ensemble(grid, kappa, des_s_mean, n=cfg["n_random"])
    for r in rnd:
        items.append((f"rnd_{r['kind']}_{r['seed']}", f"random_{r['kind']}", r["c"], ETAS))

    best = max(used, key=lambda i: float(runs[i]["ipr"]))

    # fair nulls (same structure type as the optimised design): equal-volume random soft islands, and the optimised
    # design translated to random positions (same size/contrast/area)
    isl = designs.random_island_ensemble(grid, kappa, des_s_mean, n=cfg["n_islands"])
    for r in isl:
        items.append((f"isl_{r['seed']}", "island_null", r["c"], ETAS))
    trn = designs.translate_ensemble(grid, kappa, runs[best]["s"], n=cfg["n_translate"])
    for r in trn:
        items.append((f"trn_{r['seed']}", "translated_null", r["c"], ETAS))

    # optimiser-free direct search on the forced TL (random search over island position/size/contrast)
    budgets = tuple(int(b) for b in cfg["ds_budgets"])
    ds_om = tuple(float(x) for x in band(N, n_freq=cfg["ds_proxy"])[0])
    ds_seeds = [seed * 100 + d for d in range(cfg["ds_seeds"])]
    t1 = time.time()
    ds_meta = {}
    for fam in search.FAMILIES:
        scores = _pmap(proxy_job, [(kappa, fam, des_s_mean, sd, k, N, ds_om) for sd in ds_seeds for k in range(max(budgets))], jobs)
        scores = np.array(scores).reshape(len(ds_seeds), max(budgets))
        for d, sd in enumerate(ds_seeds):
            for b, idx in search.select(scores[d], budgets).items():
                sfld, prm = search.candidate(kappa, grid, des_s_mean, sd, idx, fam)
                key = f"ds{fam[0]}{b}_s{d}"
                items.append((key, f"dsearch_{fam}{b}", designs.c_from_s(sfld, kappa), ETAS))
                ds_meta[key] = dict(family=fam, budget=b, seed=sd, index=idx, proxy_TL=float(scores[d][idx]), params=prm)
    log(f"  kappa={kappa:g}: direct search {len(search.FAMILIES)} families x {len(ds_seeds)} seeds x {max(budgets)} candidates in {time.time() - t1:.0f}s")

    # alpha-sweep family (eigenvalue-constrained designs with different IPR weight; alpha = 0 is eigenvalue-only):
    # gives a spread of IPR at fixed eigenvalue constraints to test whether IPR predicts TL beyond a single cluster.
    fam_args = [(kappa, N, seed + 1 + k, cfg["maxiter"], a, cfg["refine"], cache_dir)
                for a in cfg["alphas_family"] for k in range(cfg["family_seeds"])]
    fam_runs = _pmap(designs.optimise_one, fam_args, jobs)
    fam = [(a[4], r) for a, r in zip(fam_args, fam_runs)
           if max(np.max(r["eig_err"][:3]), np.max(r["eig_err_fine"][:3])) <= 0.01]
    for j, (a, r) in enumerate(fam):
        items.append((f"fam_a{a:g}_{j}", "alpha_family", r["c"], ETAS))
    fam_meta = {f"fam_a{a:g}_{j}": dict(alpha=float(a), ipr=float(r["ipr"])) for j, (a, r) in enumerate(fam)}
    for k in range(cfg["n_random"]):
        items.append((f"shuf_{k}", "shuffled", designs.shuffle_blocks(runs[best]["c"], 500 + k), ETAS))

    # 3. spectra (parallel over designs)
    res = dict(_pmap(spectrum_job, [(k, c, et, N, om_key) for k, _, c, et in items], jobs))
    log(f"  kappa={kappa:g}: {len(items)} designs x spectra {time.time() - t0:.0f}s")

    # 4. metrics
    rows = []
    for key, kind, c, etas in items:
        ip = designs.mode_ipr(c, grid)
        for eta in etas:
            m = analysis.band_metrics(res[key][eta], omegas, res["uniform_c1"][eta]["TL"])
            rows.append(dict(kappa=kappa, design=key, kind=kind, eta=eta, mean_c=float(c.mean()), mean_s=float(
                (c.mean() - designs.c_bounds(kappa)[0]) / (designs.c_bounds(kappa)[1] - designs.c_bounds(kappa)[0])),
                ipr1=ip["ipr1"], ipr_mean3=ip["ipr_mean3"], **m))
    opt_info = []
    for i, r in enumerate(runs):
        opt_info.append(dict(seed=int(r["seed"]), used_in_comparison=bool(i in used), ipr=float(r["ipr"]),
                             verdict=verdicts[i]))

    # designed-set diagnostics: distinct designs, and local sensitivity of the best design to a 1-2 cell island shift
    clusters = analysis.cluster_designs([runs[i]["s"] for i in used])
    cb = runs[best]["c"]
    fp_full = _problem(N, cb.shape[1], om_key)
    shift = {int(dy): float(fp_full.spectrum(np.roll(cb, dy, axis=0), 0.05, False)["TL"].mean()) for dy in (-2, -1, 0, 1, 2)}
    diag = dict(n_designed_used=len(used), clusters=[[int(runs[used[j]]["seed"]) for j in c] for c in clusters],
                n_distinct_designs=len(clusters), y_shift_band_TL_eta005=shift,
                design_locally_TL_optimal_vs_y_shift=bool(shift[0] >= max(shift.values())),
                direct_search=ds_meta, n_islands=len(isl), n_translated=len(trn),
                translated_mean_s_dev=float(max(abs(r["s"].mean() - runs[best]["s"].mean()) for r in trn)),
                island_mean_s_dev=float(max(abs(r["s"].mean() - des_s_mean) for r in isl)))

    # 5. statistics
    stats_out = {}
    for eta in ETAS:
        sel = lambda kind_pred: np.array([r for r in rows if r["eta"] == eta and kind_pred(r["kind"])], dtype=object)
        g = lambda kind_pred, f: np.array([r[f] for r in rows if r["eta"] == eta and kind_pred(r["kind"])], float)
        d = {}
        for metric in ("TL_mean_dB", "TL_power_dB", "TL_median_dB"):
            des = g(lambda k: k == "optimised", metric)
            rn = g(lambda k: k.startswith("random"), metric)
            uni = g(lambda k: k == "uniform", metric)[0]
            uq = g(lambda k: k == "uniform_equal_volume", metric)[0]
            d[metric] = analysis.compare(des, rn, uni, uq)
            sh = g(lambda k: k == "shuffled", metric)
            d[metric]["shuffled_control"] = analysis.summarize(sh)
            d[metric]["frac_shuffled_ge_best_designed"] = float(np.mean(sh >= g(lambda k: k == "optimised", metric)[
                used.index(best)]))
            for sub in ("smooth", "blocks"):
                d[metric][f"random_{sub}"] = analysis.summarize(g(lambda k, s=sub: k == f"random_{s}", metric))
                d[metric][f"frac_{sub}_ge_designed_median"] = float(
                    np.mean(g(lambda k, s=sub: k == f"random_{s}", metric) >= np.median(des)))
        # fair nulls and direct search (the headline comparison)
        des_m = g(lambda k: k == "optimised", "TL_mean_dB")
        fn = dict(island_null=analysis.null_compare(des_m, g(lambda k: k == "island_null", "TL_mean_dB")),
                  translated_null=analysis.null_compare(des_m, g(lambda k: k == "translated_null", "TL_mean_dB")),
                  smooth_block_null=analysis.null_compare(des_m, g(lambda k: k.startswith("random"), "TL_mean_dB")),
                  direct_search={f"{fam}_B{b}": analysis.search_compare(des_m, g(lambda k, b=b, fam=fam: k == f"dsearch_{fam}{b}", "TL_mean_dB"))
                                 for fam in search.FAMILIES for b in budgets})
        fn["verdict"] = analysis.fair_verdict(fn["island_null"], fn["translated_null"], fn["direct_search"])
        fn["best_designed_dB"] = float(des_m.max())
        fn["designed_rank_among_all_nulls"] = dict(
            n_pooled=int(sum(len(g(lambda k, q=q: k == q, "TL_mean_dB")) for q in ("island_null", "translated_null"))),
            n_ge=int(sum(np.sum(g(lambda k, q=q: k == q, "TL_mean_dB") >= np.median(des_m)) for q in ("island_null", "translated_null"))))
        d["fair_nulls"] = fn
        # decay rate (higher gamma = stronger decay of |p| across the panel)
        desg = g(lambda k: k == "optimised", "gamma_mean")
        rng_ = g(lambda k: k.startswith("random"), "gamma_mean")
        unig = g(lambda k: k == "uniform", "gamma_mean")[0]
        d["gamma_mean"] = analysis.compare(desg, rng_, unig)
        # IPR vs TL over the random ensemble, and over random + designed
        rr = [r for r in rows if r["eta"] == eta and r["kind"].startswith("random")]
        ra = [r for r in rows if r["eta"] == eta and (r["kind"].startswith("random") or r["kind"] == "optimised")]
        d["ipr_vs_TL_random"] = analysis.correlation([r["ipr1"] for r in rr], [r["TL_mean_dB"] for r in rr])
        d["ipr3_vs_TL_random"] = analysis.correlation([r["ipr_mean3"] for r in rr], [r["TL_mean_dB"] for r in rr])
        d["ipr_vs_TL_all"] = analysis.correlation([r["ipr1"] for r in ra], [r["TL_mean_dB"] for r in ra])
        ff = [r for r in rows if r["eta"] == eta and r["kind"] == "alpha_family"]
        if len(ff) >= 4:
            d["ipr_vs_TL_alpha_family"] = analysis.correlation([r["ipr1"] for r in ff], [r["TL_mean_dB"] for r in ff])
            d["alpha_family_TL_median"] = analysis.summarize([r["TL_mean_dB"] for r in ff])
        pool = [r for r in rows if r["eta"] == eta and (r["kind"].startswith("random") or r["kind"] in (
            "island_null", "translated_null", "dsearch_island%d" % budgets[0], "dsearch_island%d" % budgets[-1], "dsearch_field%d" % budgets[0],
            "dsearch_field%d" % budgets[-1]))]
        d["ipr_vs_TL_island_null"] = analysis.correlation([r["ipr1"] for r in rows if r["eta"] == eta and r["kind"] == "island_null"],
                                                          [r["TL_mean_dB"] for r in rows if r["eta"] == eta and r["kind"] == "island_null"])
        d["ipr_vs_TL_all_nondesigned"] = analysis.correlation([r["ipr1"] for r in pool], [r["TL_mean_dB"] for r in pool])
        d["ipr_vs_gamma_random"] = analysis.correlation([r["ipr1"] for r in rr], [r["gamma_mean"] for r in rr])
        d["meanc_vs_TL_random"] = analysis.correlation([r["mean_c"] for r in rr], [r["TL_mean_dB"] for r in rr])
        stats_out[f"{eta:g}"] = d
    return dict(kappa=kappa, rows=rows, stats=stats_out, optimised=opt_info, omegas=omegas, uniform_eigenfreqs=w6,
                spectra={k: v for k, v in res.items()}, items=[(k, kd) for k, kd, _, _ in items],
                designs={k: c for k, _, c, _ in items}, des_mean_s=des_s_mean, family=fam_meta, n_family_feasible=len(fam), n_feasible=len(feasible),
                diagnostics=diag, runtime_s=time.time() - t0)
