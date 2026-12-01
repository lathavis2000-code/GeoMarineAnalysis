"""Evaluation of the v4 portfolio against v3 / random / naive time-only (docs/11_PREREGISTRATION_V4.md sections 4-5).

Truth is read only here (and by the pipeline that calls this module), after selection. SYNTHETIC prototype;
every result is conditional on the generator written by the same author.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import baselines, portfolio_ext as px
from .evaluate_ext import _ci
from .portfolio_real import CELL_KEYS_V2 as KEYS, PrioParamsReal, select_portfolio
from .portfolio_v4 import V4Fit, stratified_halves

ORACLE_JACCARD_CEILING = 0.47      # estimated noise ceiling of per-cell readers (docs/11 section 1c), prior worlds only


def jac(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    return float((a & b).sum() / max(1, (a | b).sum()))


# ------------------------------------------------------------------ oracle and metrics
def oracles(cells: pd.DataFrame, tp: pd.DataFrame, pp: PrioParamsReal):
    o = cells[KEYS].merge(tp, on=KEYS, how="left")
    o["eligible"] = ~o.true_bleached
    glob = select_portfolio(o, "true_roi", pp.frac, True, pp.min_share).selected.values
    strat = np.zeros(len(o), bool)
    six = []
    for (sj, g), sub in o[o.eligible].groupby(["subject", "grade_band"]):
        srt = sub.sort_values("true_roi", ascending=False, kind="stable")
        strat[srt.index[:5]] = True
        if len(srt) > 5:
            six.append((srt.true_roi.iloc[5], srt.index[5]))
    for _, i in sorted(six, reverse=True)[:int(glob.sum()) - int(strat.sum())]:
        strat[i] = True
    return o, glob, strat


def portfolio_metrics(mask, o, glob, strat):
    m = np.asarray(mask, bool)
    den, den_s = float(o.true_roi[glob].sum()), float(o.true_roi[strat].sum())
    return dict(n_selected=int(m.sum()), jaccard=jac(m, glob), captured=float(o.true_roi[m].sum() / den) if den else np.nan,
                jaccard_stratum_oracle=jac(m, strat), captured_stratum_oracle=float(o.true_roi[m].sum() / den_s) if den_s else np.nan,
                frac_true_bleached=float(o.true_bleached[m].mean()) if m.any() else 0.0,
                mean_true_roi=float(o.true_roi[m].mean()) if m.any() else 0.0)


def random_stats(t3: pd.DataFrame, o, glob, strat, pp, n_draws=200, seed=0):
    draws = baselines.random_masks(t3, n_draws, seed, pp.frac, True, pp.min_share)
    ms = [portfolio_metrics(d, o, glob, strat) for d in draws]
    out = {}
    for k in ("jaccard", "captured"):
        v = np.array([m[k] for m in ms])
        out[k] = dict(mean=float(v.mean()), p95=float(np.percentile(v, 95)))
    return out


# ------------------------------------------------------------------ held-out ruler (truth-free)
def ruler_roi(log: pd.DataFrame, cells: pd.DataFrame, k_shrink=5.0, min_n=3):
    """Common ruler for held-out classrooms: side-matched shrunk cell means (teacher minutes from teacher/both,
    student minutes from students-only, student understanding from students/both, teacher understanding from
    teacher-only), z within side over cells listed in >= min_n AI sessions; ROI = 0.5 z_time + 0.5 z_und. NaN where
    the cell has < min_n sessions."""
    rows = []
    for r in log.itertuples(index=False):
        for side, codes in (("t", r.t_codes), ("s", r.s_codes)):
            for c in codes:
                if c == "other":
                    continue
                m = r.minutes if ((side == "t" and r.ai_use in ("teacher", "both")) or (side == "s" and r.ai_use == "students")) else np.nan
                u = r.und_score if ((side == "s" and r.ai_use in ("students", "both")) or (side == "t" and r.ai_use == "teacher")) else np.nan
                rows.append((f"{side}:{c}", r.subject, r.grade_band, m, u))
    e = pd.DataFrame(rows, columns=KEYS + ["minutes", "und_score"])
    g = e.groupby(KEYS)
    idx = pd.MultiIndex.from_frame(cells[KEYS])
    n_all = g.size().reindex(idx).fillna(0).values
    side = cells.side.values
    ok = n_all >= min_n
    roi = np.zeros(len(cells))
    for sd in ("t", "s"):
        ms = side == sd
        for col in ("minutes", "und_score"):
            n = g[col].count().reindex(idx).fillna(0).values
            mu = g[col].mean().reindex(idx).fillna(0).values
            gm = e[col].mean() if e[col].notna().any() else 0.0
            sh = (n * mu + k_shrink * gm) / (n + k_shrink)
            ref = sh[ms & ok]
            z = (sh - ref.mean()) / (ref.std() or 1.0) if len(ref) > 2 else np.zeros(len(sh))
            roi = roi + 0.5 * np.where(ms, z, 0.0)
    return np.where(ok, roi, np.nan)


def heldout_value(mask, roi):
    m = np.asarray(mask, bool) & ~np.isnan(roi)
    return float(roi[m].mean()) if m.any() else np.nan


# ------------------------------------------------------------------ blocked validation
def blocked_validation(fit: V4Fit, log: pd.DataFrame, pp: PrioParamsReal, n_splits=6, seed=0, n_boot=30, n_perm=20,
                       n_skill=3, o=None):
    """Classroom-blocked splits. Returns per-method {stability, heldout_roi, empty_share} (means over splits)."""
    classes = np.array(fit.classes)
    K = int(np.ceil(pp.frac * len(fit.cells) - 1e-9))
    acc = {k: dict(stab=[], ho=[], n=[], true=[]) for k in ("v4", "v3", "naive")}
    for r in range(n_splits):
        rng = np.random.default_rng(seed * 1000 + 7 + r)
        h = stratified_halves(list(range(len(classes))), fit.class_stratum, rng)
        sels, rul, logs = {}, {}, {}
        for half in (0, 1):
            msk = (h == half).astype(float)
            sub = log[log.classroom_id.isin(set(classes[h == half]))]
            logs[half] = sub
            res = fit.run(msk, sub, n_boot=n_boot, n_perm=n_perm, n_skill=n_skill, seed=r * 2 + half)
            t3 = px.practice_table_ext(sub, pp)
            v3 = select_portfolio(t3, "roi", pp.frac, True, pp.min_share).selected.values
            raw = t3.time_mean.where(t3.n_ai > 0)
            naive = np.zeros(len(t3), bool)
            naive[np.argsort(-raw.fillna(-1e9).values, kind="stable")[:K]] = True
            sels[half] = dict(v4=res["table"].selected.values, v3=v3, naive=naive)
            rul[half] = ruler_roi(sub, res["cells"])
        for name in acc:
            acc[name]["stab"].append(jac(sels[0][name], sels[1][name]) if (sels[0][name].any() or sels[1][name].any()) else 0.0)
            acc[name]["n"].append(float(sels[0][name].sum() + sels[1][name].sum()) / 2)
            ho = [heldout_value(sels[0][name], rul[1]), heldout_value(sels[1][name], rul[0])]
            acc[name]["ho"].append(float(np.nanmean(ho)) if not np.all(np.isnan(ho)) else np.nan)
            if o is not None:
                acc[name]["true"].append(float(np.mean([o.true_roi[sels[0][name]].mean() if sels[0][name].any() else 0.0,
                                                        o.true_roi[sels[1][name]].mean() if sels[1][name].any() else 0.0])))
    out = {}
    for name, d in acc.items():
        out[name] = dict(stability=float(np.mean(d["stab"])), heldout_roi=float(np.nanmean(d["ho"])) if not np.all(np.isnan(d["ho"])) else np.nan,
                         mean_selected_per_half=float(np.mean(d["n"])),
                         empty_both_share=float(np.mean([x == 0 for x in d["stab"]])),
                         heldout_true_roi_diag=float(np.mean(d["true"])) if d["true"] else None)
    return out


# ------------------------------------------------------------------ paired comparison and verdict
def _row(id_, metric, v4, v3, margin):
    d = np.asarray(v4, float) - np.asarray(v3, float)
    mean, sd, lo, hi = _ci(d)
    return dict(id=id_, metric=metric, n_seeds=len(d), mean_v4=float(np.mean(v4)), mean_v3=float(np.mean(v3)),
                mean_diff=mean, sd=sd, ci95_lo=lo, ci95_hi=hi, n_seeds_positive=int((d > 0).sum()),
                per_seed_diff=";".join(f"{x:+.3f}" for x in d), threshold_mean=margin,
                passed=bool(mean >= margin and lo > 0))


def paired_and_verdict(per_seed: dict, null: dict | None):
    """per_seed: {dataset: metrics}; null: metrics of the null dataset (or None)."""
    names = sorted(per_seed)
    g = lambda f: [f(per_seed[k]) for k in names]
    rows = [
        _row("Q1", "oracle_jaccard", g(lambda m: m["v4"]["jaccard"]), g(lambda m: m["v3"]["jaccard"]), 0.05),
        _row("Q2", "captured_roi_fraction", g(lambda m: m["v4"]["captured"]), g(lambda m: m["v3"]["captured"]), 0.05),
        _row("Q3", "heldout_classroom_roi", g(lambda m: m["blocked"]["v4"]["heldout_roi"]), g(lambda m: m["blocked"]["v3"]["heldout_roi"]), 0.05),
        _row("Q4", "split_half_stability", g(lambda m: m["blocked"]["v4"]["stability"]), g(lambda m: m["blocked"]["v3"]["stability"]), 0.03),
    ]
    paired = pd.DataFrame(rows)
    checks = {}
    checks["B1"] = bool(all(per_seed[k]["v4"]["jaccard"] > per_seed[k]["random"]["jaccard"]["p95"] and
                            per_seed[k]["v4"]["captured"] > per_seed[k]["random"]["captured"]["p95"] for k in names))
    checks["B2"] = bool(sum(per_seed[k]["v4"]["captured"] > per_seed[k]["naive"]["captured"] for k in names) >= 4)
    checks["B3"] = bool(np.mean(g(lambda m: m["v4"]["frac_true_bleached"])) <= 0.05)
    mean_j = float(np.mean(g(lambda m: m["v4"]["jaccard"])))
    checks["A1"] = bool(mean_j >= 0.50)
    if null is not None:
        checks["N1"] = bool(null["v4_selected_frac"] <= 0.05)
        checks["N2"] = bool(null["blocked"]["v4"]["stability"] <= 0.30)
    q = paired.set_index("id").passed.to_dict()
    n_ok = all(checks.get(k, False) for k in ("N1", "N2")) if null is not None else False
    if not q["Q1"] or not checks.get("N1", False) or not checks["B1"]:
        verdict = "DROP"
    elif all(q.values()) and all(checks.values()):
        verdict = "ADOPT-CONDITIONAL"
    else:
        verdict = "KEEP-EXPERIMENTAL"
    v3_j = float(np.mean(g(lambda m: m["v3"]["jaccard"])))
    head = (mean_j - v3_j) / (ORACLE_JACCARD_CEILING - v3_j) if ORACLE_JACCARD_CEILING > v3_j else np.nan
    return paired, dict(verdict=verdict, checks=checks, mean_oracle_jaccard_v4=mean_j, mean_oracle_jaccard_v3=v3_j,
                        headroom_captured_vs_noise_ceiling=float(head), noise_ceiling_assumed=ORACLE_JACCARD_CEILING,
                        failed=[k for k, v in {**q, **checks}.items() if not v], null_ok=n_ok)
