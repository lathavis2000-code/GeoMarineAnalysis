"""Band metrics and the OPT_1 kill-criterion statistics. All thresholds are fixed here, before looking at results.

Higher TL is better (more attenuation). Preregistered decision rules (never tuned to pass):
  distinguishable from random : two-sided rank p-value of the median designed TL inside the random ensemble <= 0.05
                                 (p = 2 (1 + min(#random >= d, #random <= d)) / (n + 1), capped at 1).
  distinguishable from uniform: |median(designed) - uniform| >= UNIFORM_MARGIN_DB and all designed samples on the same
                                 side of the uniform value. UNIFORM_MARGIN_DB = 1.0 dB is a stated practical-resolution
                                 assumption, not a derived quantity.
  kill criterion (OPT_1 sec. 8) triggered if the designed samples are NOT distinguishable from the damped uniform slab
                                 OR NOT distinguishable from the equal-volume random ensemble.
  IPR 'predicts' band TL if |Spearman rho| >= 0.3 and p < 0.05 over the random ensemble (n = 40).
"""
import numpy as np
from scipy import stats

UNIFORM_MARGIN_DB = 1.0
RANK_ALPHA = 0.05
CORR_MIN_ABS = 0.3


def band_metrics(spec, omegas=None, uniform_TL=None):
    """spec: dict(T, TL, gamma) arrays over omega -> scalar metrics. TL_median_dB is the median over frequency (robust to
    a single strong resonance); frac_band_gt_uniform is the fraction of the band where TL exceeds the damped uniform
    slab's TL by more than UNIFORM_MARGIN_DB."""
    T = np.asarray(spec["T"])
    g = np.asarray(spec["gamma"])
    gm = float(np.nanmean(g))
    extra = {}
    if omegas is not None:
        extra["omega_at_TL_max"] = float(np.asarray(omegas)[int(np.argmax(spec["TL"]))])
    if uniform_TL is not None:
        extra["frac_band_gt_uniform"] = float(np.mean(np.asarray(spec["TL"]) > np.asarray(uniform_TL) + UNIFORM_MARGIN_DB))
    return dict(TL_mean_dB=float(np.mean(spec["TL"])), TL_median_dB=float(np.median(spec["TL"])),
                TL_max_dB=float(np.max(spec["TL"])), **extra,
                TL_power_dB=float(-10 * np.log10(np.mean(T))),
                TL_min_dB=float(np.min(spec["TL"])),
                gamma_mean=gm, gamma_median=float(np.nanmedian(g)),
                xi_decay=float(1.0 / gm) if gm > 1e-9 else float("inf"))


def rank_p(d, rnd):
    """Two-sided empirical rank p-value of value d within the sample rnd (with the +1 correction)."""
    rnd = np.asarray(rnd)
    n = len(rnd)
    ge = np.sum(rnd >= d)
    le = np.sum(rnd <= d)
    return float(min(1.0, 2.0 * (min(ge, le) + 1) / (n + 1)))


def summarize(x):
    x = np.asarray(x, float)
    return dict(n=int(len(x)), median=float(np.median(x)), q25=float(np.percentile(x, 25)),
                q75=float(np.percentile(x, 75)), iqr=float(np.percentile(x, 75) - np.percentile(x, 25)),
                min=float(x.min()), max=float(x.max()), mean=float(x.mean()))


def compare(des, rnd, uni, uni_eqvol=None):
    """Designed samples (array) vs random ensemble (array) vs damped uniform value(s) on one metric (higher = better)."""
    des, rnd = np.asarray(des, float), np.asarray(rnd, float)
    dmed = float(np.median(des))
    out = dict(designed=summarize(des), random=summarize(rnd), uniform=float(uni),
               uniform_equal_volume=None if uni_eqvol is None else float(uni_eqvol))
    out["frac_random_ge_designed_median"] = float(np.mean(rnd >= dmed))
    out["frac_random_ge_each_designed"] = [float(np.mean(rnd >= d)) for d in des]
    out["frac_random_ge_uniform"] = float(np.mean(rnd >= uni))
    out["delta_designed_minus_uniform_dB"] = float(dmed - uni)
    out["delta_designed_minus_random_median_dB"] = float(dmed - np.median(rnd))
    out["delta_over_random_iqr"] = float((dmed - np.median(rnd)) / max(out["random"]["iqr"], 1e-12))
    out["rank_p_vs_random"] = rank_p(dmed, rnd)
    if len(des) >= 3 and len(rnd) >= 3:
        out["mannwhitney_p_two_sided"] = float(stats.mannwhitneyu(des, rnd, alternative="two-sided").pvalue)
    out["distinguishable_from_random"] = bool(out["rank_p_vs_random"] <= RANK_ALPHA)
    same_side = bool(np.all(des > uni) or np.all(des < uni))
    out["distinguishable_from_uniform"] = bool(abs(dmed - uni) >= UNIFORM_MARGIN_DB and same_side)
    out["caveat"] = ("vs smooth+block random fields only; designed set is ~1 distinct design; the fair nulls (soft islands, "
                     "translated copies, direct search) are in 'fair_nulls' and decide the headline")
    out["designed_better_than_random"] = bool(out["distinguishable_from_random"] and dmed > np.median(rnd))
    out["designed_better_than_uniform"] = bool(out["distinguishable_from_uniform"] and dmed > uni)
    out["kill_criterion_triggered"] = bool(not (out["distinguishable_from_random"] and out["distinguishable_from_uniform"]))
    out["designed_useful"] = bool(out["designed_better_than_random"] and out["designed_better_than_uniform"])
    return out


def correlation(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    if np.ptp(x) == 0 or np.ptp(y) == 0:
        return dict(rho=float("nan"), p=float("nan"), n=int(len(x)), correlates=False)
    r = stats.spearmanr(x, y)
    rho, p = float(r.statistic), float(r.pvalue)
    return dict(rho=rho, p=p, n=int(len(x)), correlates=bool(abs(rho) >= CORR_MIN_ABS and p < 0.05))


def null_compare(des, null):
    """Designed samples vs a null ensemble of the same metric. rank_p as in `rank_p` (floor 2/(n+1))."""
    des, null = np.asarray(des, float), np.asarray(null, float)
    dmed = float(np.median(des))
    out = dict(summarize(null))
    out["designed_median"] = dmed
    out["n_null_ge_designed_median"] = int(np.sum(null >= dmed))
    out["frac_null_ge_designed_median"] = float(np.mean(null >= dmed))
    out["rank_p"] = rank_p(dmed, null)
    out["rank_p_floor"] = 2.0 / (len(null) + 1)
    out["designed_minus_null_median_dB"] = float(dmed - np.median(null))
    out["designed_separable"] = bool(out["rank_p"] <= RANK_ALPHA and dmed > np.median(null))
    return out


def search_compare(des, vals):
    """Designed samples vs the outcomes of independent direct-search runs (one value per search seed)."""
    des, vals = np.asarray(des, float), np.asarray(vals, float)
    dmed = float(np.median(des))
    out = dict(summarize(vals))
    out["values"] = [float(v) for v in vals]
    out["designed_median"] = dmed
    out["n_search_ge_designed_median"] = int(np.sum(vals >= dmed))
    out["frac_search_ge_designed_median"] = float(np.mean(vals >= dmed))
    out["designed_minus_search_median_dB"] = float(dmed - np.median(vals))
    out["designed_above_all_search_runs"] = bool(np.all(vals < dmed))
    return out


def fair_verdict(islands, translated, ds):
    """Preregistered fair-null verdict: the optimised design is credited only if it is separable from BOTH equal-volume
    nulls AND every direct-search run (at every budget) ends below it."""
    ok_isl, ok_trn = islands["designed_separable"], translated["designed_separable"]
    ok_ds = all(v["designed_above_all_search_runs"] for v in ds.values())
    return dict(separable_from_islands=bool(ok_isl), separable_from_translated=bool(ok_trn),
                exceeds_all_direct_search_runs=bool(ok_ds), designed_exceeds_fair_nulls=bool(ok_isl and ok_trn and ok_ds))


def cluster_designs(fields, tol=0.1):
    """Greedy grouping of designed fields: same cluster if relative L2 distance to the cluster leader < tol.
    Returns list of clusters (lists of indices): its length is the number of distinct designs."""
    leaders, clusters = [], []
    for i, f in enumerate(fields):
        for j, l in enumerate(leaders):
            if np.linalg.norm(f - l) / np.linalg.norm(l) < tol:
                clusters[j].append(i)
                break
        else:
            leaders.append(f)
            clusters.append([i])
    return clusters
