"""python -m acoustic.cli run [--quick] [--seed S] [--out DIR] [--jobs J]   |   verify

RESEARCH SIMULATION, NONDIMENSIONAL, NOT VALIDATED AGAINST EXPERIMENT.
Contrast kappa = 100 is deliberately not run: it is considered unmanufacturable as a smooth field (OPT_1 sec. 5/8);
bsp stage 2 already showed random disorder reaching an IPR at least as high as the optimised one there.
"""
import argparse
import csv
import json
import os
import platform
import time

import numpy as np

from . import LABEL, LIMITATIONS, analysis, pipeline, plots, verify

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_OUT = os.path.abspath(os.path.join(HERE, "..", "..", "results"))
KAPPAS = (3.0, 10.0)


def _default(o):
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def dump(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=_default)


def cmd_verify(a):
    out = os.path.join(a.out, "quick" if a.quick else "full")
    ver = verify.run_all(N=32, quick=a.quick)
    dump(ver, os.path.join(out, "verification.json"))
    plots.verification(ver, os.path.join(out, "fig_verification.png"))
    print(f"PML max power reflection {ver['pml_max_R_power']:.2e}; TM errors:",
          [(t['kind'], t['eta'], round(t['max_abs_err_dB'], 4)) for t in ver["transfer_matrix"]])
    return ver


def cmd_run(a):
    t0 = time.time()
    cfg = pipeline.settings(a.quick)
    out = os.path.join(a.out, "quick" if a.quick else "full")
    os.makedirs(out, exist_ok=True)
    print(f"[{LABEL}] mode={'quick' if a.quick else 'full'} cfg={cfg}")
    ver = cmd_verify(a)
    cache = os.path.join(out, "design_cache")
    results = []
    for kappa in KAPPAS:
        results.append(pipeline.run_kappa(kappa, a.seed, cfg, a.jobs, cache))
    etas = pipeline.ETAS
    summary = dict(label=LABEL, limitations=LIMITATIONS, seed=a.seed, config=cfg, kappas_run=list(KAPPAS),
                   kappa_100_note="not run: unmanufacturable as a smooth field; bsp stage 2 showed random disorder reaching "
                                  "an IPR at least as high in 25% (smooth) / 5% (blocks) of baselines",
                   decision_rules=dict(unif_margin_dB=analysis.UNIFORM_MARGIN_DB, rank_alpha=analysis.RANK_ALPHA,
                                       corr_min_abs=analysis.CORR_MIN_ABS),
                   verification=dict(pml_max_R_power=ver["pml_max_R_power"], transfer_matrix=ver["transfer_matrix"],
                                     energy_balance=ver["energy_balance"]),
                   band=dict(omega_min=float(results[0]["omegas"][0]), omega_max=float(results[0]["omegas"][-1]),
                             uniform_eigenfreqs=results[0]["uniform_eigenfreqs"], n_freq=cfg["n_freq"],
                             frac_within_2pct_of_duct_cutoff=float(np.mean([
                                 any(abs(w - n * np.pi) <= 0.02 * n * np.pi for n in (1, 2, 3)) for w in results[0]["omegas"]]))),
                   headline=headline(results),
                   results={f"kappa{r['kappa']:g}": dict(stats=r["stats"], optimised=r["optimised"],
                                                         n_feasible=r["n_feasible"], diagnostics=r["diagnostics"], family=r["family"], design_mean_s=r["des_mean_s"],
                                                         runtime_s=r["runtime_s"]) for r in results},
                   env=dict(python=platform.python_version(), numpy=np.__version__))
    # CSV of per-design band metrics and spectra
    rows = [row for r in results for row in r["rows"]]
    keys = list(rows[0].keys())
    with open(os.path.join(out, "band_metrics.csv"), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)
    spec = {}
    for r in results:
        spec[f"k{r['kappa']:g}_omega"] = r["omegas"]
        for k, d in r["spectra"].items():
            for eta, s in d.items():
                spec[f"k{r['kappa']:g}|{k}|eta{eta:g}|TL"] = s["TL"]
    np.savez_compressed(os.path.join(out, "spectra.npz"), **spec)
    for r in results:
        plots.tl_curves(r, etas, os.path.join(out, f"fig_tl_curves_kappa{r['kappa']:g}.png"))
        plots.distributions(r, etas, os.path.join(out, f"fig_distributions_kappa{r['kappa']:g}.png"))
        mid = len(r["omegas"]) // 3
        plots.fair_nulls(r, etas, os.path.join(out, f"fig_fair_nulls_kappa{r['kappa']:g}.png"))
        plots.field_maps(r, cfg["N"], mid, 0.01, os.path.join(out, f"fig_fields_kappa{r['kappa']:g}.png"))
    plots.ipr_scatter(results, etas, os.path.join(out, "fig_ipr_vs_tl.png"))
    summary["runtime_s"] = time.time() - t0
    dump(summary, os.path.join(out, "summary.json"))
    print_table(summary)
    print(f"done in {summary['runtime_s']:.0f}s -> {out}")
    return summary


def headline(results):
    """Machine-readable headline: the optimised design against the fair nulls (see docs/09, docs/11)."""
    out = {}
    for r in results:
        for eta, d in r["stats"].items():
            f = d["fair_nulls"]
            out[f"kappa{r['kappa']:g}_eta{eta}"] = dict(
                designed_median_dB=f["island_null"]["designed_median"],
                smooth_block_frac_ge=f["smooth_block_null"]["frac_null_ge_designed_median"],
                island_frac_ge=f["island_null"]["frac_null_ge_designed_median"], island_rank_p=f["island_null"]["rank_p"],
                translated_frac_ge=f["translated_null"]["frac_null_ge_designed_median"],
                direct_search_frac_ge={k: v["frac_search_ge_designed_median"] for k, v in f["direct_search"].items()},
                direct_search_median_dB={k: v["median"] for k, v in f["direct_search"].items()},
                designed_exceeds_fair_nulls=f["verdict"]["designed_exceeds_fair_nulls"])
    return out


def print_table(summary):
    print("\nkappa eta | TL designed med | TL random med [IQR] | TL uniform | frac random>=designed | p_rank | "
          "sep.uniform | KILL | rho(IPR,TL)")
    for kk, r in summary["results"].items():
        for eta, d in r["stats"].items():
            c = d["TL_mean_dB"]
            print(f"{kk} {eta:>5} | {c['designed']['median']:7.2f} | {c['random']['median']:6.2f} "
                  f"[{c['random']['q25']:.2f},{c['random']['q75']:.2f}] | {c['uniform']:6.2f} | "
                  f"{c['frac_random_ge_designed_median']:.2f} | {c['rank_p_vs_random']:.3f} | "
                  f"{c['distinguishable_from_uniform']} | {c['kill_criterion_triggered']} | "
                  f"{d['ipr_vs_TL_random']['rho']:.2f}")
    print("\nFAIR NULLS (band-mean TL, dB): kappa eta | designed | smooth/block frac>= | island median [max] frac>= p | "
          "translated frac>= | direct search median [max] per budget | exceeds fair nulls")
    for kk, r in summary["results"].items():
        for eta, d in r["stats"].items():
            f = d["fair_nulls"]
            isl, ds = f["island_null"], f["direct_search"]
            print(f"{kk} {eta:>5} | {isl['designed_median']:6.2f} | {f['smooth_block_null']['frac_null_ge_designed_median']:.2f} | "
                  f"{isl['median']:5.2f} [{isl['max']:5.2f}] {isl['frac_null_ge_designed_median']:.2f} p={isl['rank_p']:.2f} | "
                  f"{f['translated_null']['frac_null_ge_designed_median']:.2f} | "
                  + " ".join(f"{b[0]}{b.split('B')[1]}:{v['median']:.2f}[{v['max']:.2f}]" for b, v in ds.items()) +
                  f" | {f['verdict']['designed_exceeds_fair_nulls']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="acoustic.cli", description=__doc__)
    ap.add_argument("cmd", choices=["run", "verify"])
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=DEFAULT_OUT)
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args(argv)
    return cmd_run(a) if a.cmd == "run" else cmd_verify(a)


if __name__ == "__main__":
    main()
