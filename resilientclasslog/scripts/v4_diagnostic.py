"""v4 diagnostic (docs/11 section 1): is the oracle ROI identifiable from observable columns, and what is the
achievable ceiling? Uses ONLY previous/dev seeds (4101-4105, 9101-9103, null 4199/9199). Refuses 5101-5199.
SYNTHETIC prototype. Usage: python scripts/v4_diagnostic.py DIR [DIR ...]   (DIR holds seed_*/ extended view)"""
import os, sys, json, glob
import numpy as np, pandas as pd
from scipy import stats
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rcl.ingest_ext import load_extended
from rcl import portfolio_ext as px, portfolio_real as pr, evaluate
from rcl.portfolio_real import PrioParamsReal, CELL_KEYS_V2, select_portfolio

K = CELL_KEYS_V2
pp = PrioParamsReal()


def jac(a, b):
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    return (a & b).sum() / max(1, (a | b).sum())


def oracle_mask(o):
    o = o.copy(); o["eligible"] = ~o.true_bleached
    return select_portfolio(o, "true_roi", pp.frac, True, pp.min_share).selected.values


def r2_additive(o, col):
    out = {}
    for side, g in o.groupby("side"):
        y = g[col].values
        res = {}
        for name, cols in (("code", ["purpose"]), ("code+grade+subject", ["purpose", "grade_band", "subject"])):
            X = pd.get_dummies(g[cols].astype(str), drop_first=True).astype(float).values
            X = np.c_[np.ones(len(X)), X]
            b = np.linalg.lstsq(X, y, rcond=None)[0]
            res[name] = float(1 - ((y - X @ b) ** 2).sum() / ((y - y.mean()) ** 2).sum())
        out[side] = res
    return out


def additive_fit_mask(o):
    """selection from an additive code+grade+subject fit of true ROI (no cell residual)."""
    fit = pd.Series(0.0, index=o.index)
    for side, g in o.groupby("side"):
        X = pd.get_dummies(g[["purpose", "grade_band", "subject"]].astype(str), drop_first=True).astype(float).values
        X = np.c_[np.ones(len(X)), X]
        b = np.linalg.lstsq(X, g.true_roi.values, rcond=None)[0]
        fit.loc[g.index] = X @ b
    t = o.assign(fit=fit, eligible=~o.true_bleached)
    return select_portfolio(t, "fit", pp.frac, True, pp.min_share).selected.values


def clean_roi(log, tbl):
    """Diagnostic only: v3 shrunk-mean estimator but each axis uses only sessions whose generating side matches the cell
    side (minutes: teacher cells <- teacher/both, student cells <- students-only; understanding: student cells <-
    students/both, teacher cells <- teacher-only). Shows how much of the v3 shortfall is cross-side contamination."""
    rows = []
    for r in log.itertuples(index=False):
        for side, codes in (("t", r.t_codes), ("s", r.s_codes)):
            for c in codes:
                if c == "other":
                    continue
                m = r.minutes if ((side == "t" and r.ai_use in ("teacher", "both")) or (side == "s" and r.ai_use == "students")) else np.nan
                u = r.und_score if ((side == "s" and r.ai_use in ("students", "both")) or (side == "t" and r.ai_use == "teacher")) else np.nan
                rows.append((f"{side}:{c}", r.subject, r.grade_band, m, u))
    e = pd.DataFrame(rows, columns=["purpose", "subject", "grade_band", "minutes", "und_score"])
    g = e.groupby(K)
    idx = pd.MultiIndex.from_frame(tbl[K])
    out = {}
    z = lambda x, m: (x - x[m].mean()) / (x[m].std(ddof=0) or 1.0)
    roi = np.zeros(len(tbl)); per = {}
    for side in ("t", "s"):
        ms = tbl.side.values == side
        parts = []
        for ax, col in (("time", "minutes"), ("und", "und_score")):
            n = g[col].count().reindex(idx).fillna(0).values; mu = g[col].mean().reindex(idx).fillna(0).values
            gm = e[col].mean()
            sh = (n * mu + pp.k_shrink * gm) / (n + pp.k_shrink)
            zz = np.where(ms, z(sh, ms & tbl.testable.values), 0.0)
            per[f"{side}_{ax}"] = zz
            parts.append(zz)
        roi = np.where(ms, 0.5 * parts[0] + 0.5 * parts[1], roi)
    return roi, per


def clean_axes(log, tbl):
    """raw shrunk per-cell axis means from side-matched sessions (see clean_roi) -> dict {(side,ax): array over tbl rows}"""
    rows = []
    for r in log.itertuples(index=False):
        for side, codes in (("t", r.t_codes), ("s", r.s_codes)):
            for c in codes:
                if c == "other":
                    continue
                m = r.minutes if ((side == "t" and r.ai_use in ("teacher", "both")) or (side == "s" and r.ai_use == "students")) else np.nan
                u = r.und_score if ((side == "s" and r.ai_use in ("students", "both")) or (side == "t" and r.ai_use == "teacher")) else np.nan
                rows.append((f"{side}:{c}", r.subject, r.grade_band, m, u))
    e = pd.DataFrame(rows, columns=["purpose", "subject", "grade_band", "minutes", "und_score"])
    g = e.groupby(K); idx = pd.MultiIndex.from_frame(tbl[K]); out = {}
    for ax, col in (("time", "minutes"), ("und", "und_score")):
        n = g[col].count().reindex(idx).fillna(0).values; mu = g[col].mean().reindex(idx).fillna(0).values
        out[ax] = (n * mu + pp.k_shrink * e[col].mean()) / (n + pp.k_shrink)
        out[ax + "_n"] = n
    return out


def reliability(log, tbl, ndraw=8):
    """split-half (by classroom) reliability of the side-matched cell means, Spearman-Brown corrected, per side x axis."""
    cls = np.array(sorted(log.classroom_id.unique())); rs = np.random.default_rng(11); acc = {}
    for _ in range(ndraw):
        rs.shuffle(cls); h = set(cls[: len(cls) // 2])
        A = clean_axes(log[log.classroom_id.isin(h)], tbl); B = clean_axes(log[~log.classroom_id.isin(h)], tbl)
        for side in ("t", "s"):
            ms = (tbl.side.values == side) & tbl.testable.values
            for ax in ("time", "und"):
                r = np.corrcoef(A[ax][ms], B[ax][ms])[0, 1]
                acc.setdefault(f"{side}_{ax}", []).append(2 * r / (1 + r) if r > -0.99 else np.nan)
    return {k: float(np.nanmean(v)) for k, v in acc.items()}


def ceiling_rho(tbl, o, orc, rel, nsim=200, seed=5, rho_override=None):
    """oracle-with-noise: est_axis = rho*z_true + sqrt(1-rho^2)*noise, rho = sqrt(reliability); ROI = 0.5 est_time + 0.5 est_und."""
    rng = np.random.default_rng(seed); out = []
    T = tbl.testable.values
    zt = lambda col, ms: np.where(ms, (o[col].values - o[col].values[ms].mean()) / o[col].values[ms].std(), 0.0)
    for _ in range(nsim):
        roi = np.zeros(len(tbl))
        for side in ("t", "s"):
            ms = tbl.side.values == side
            parts = []
            for ax, col in (("time", "true_time"), ("und", "true_delta")):
                rho = np.sqrt(max(min(rel[f"{side}_{ax}"], 1.0), 0.0)) if rho_override is None else rho_override
                parts.append(rho * zt(col, ms) + np.sqrt(1 - rho ** 2) * rng.normal(0, 1, len(tbl)))
            roi = np.where(ms, 0.5 * parts[0] + 0.5 * parts[1], roi)
        t = tbl.assign(roi_sim=roi, eligible=T & ~o.true_bleached.values)
        out.append(jac(select_portfolio(t, "roi_sim", pp.frac, True, pp.min_share).selected.values, orc))
    return float(np.mean(out)), float(np.std(out))


def one(path):
    seed = int(os.path.basename(path).split("_")[-1])
    assert not (5100 <= seed <= 5199), "evaluation seeds are off limits"
    log, _, _ = load_extended(os.path.join(path, "ai_class_log_extended.csv"))
    tbl = px.practice_table_ext(log, pp)
    tp = pd.read_csv(os.path.join(path, "truth_practices.csv"))
    o = tbl[K].merge(tp, on=K, how="left")
    e = px.explode_ext(log)
    # per-cell within sd and counts
    g = e.groupby(K)
    sd_t = g.minutes.std(ddof=1).reindex(pd.MultiIndex.from_frame(tbl[K])).values
    sd_u = g.und_score.std(ddof=1).reindex(pd.MultiIndex.from_frame(tbl[K])).values
    orc = oracle_mask(o)
    sel = select_portfolio(tbl, "roi", pp.frac, True, pp.min_share).selected.values
    res = dict(seed=seed, n_testable=int(tbl.testable.sum()), n_cells=len(tbl), oracle_in_untestable=int((orc & ~tbl.testable.values).sum()),
               jaccard_v3=jac(sel, orc), k=int(orc.sum()))
    # restricted ceiling: oracle forced to testable cells only
    o_t = o.assign(true_bleached=o.true_bleached | ~tbl.testable.values)
    orc_t = oracle_mask(o_t)
    res["jaccard_v3_vs_testable_oracle"] = jac(sel, orc_t)
    res["jaccard_oracle_vs_testable_oracle"] = jac(orc, orc_t)
    res["r2_true_roi_additive"] = r2_additive(o, "true_roi")
    res["jaccard_additive_fit_vs_oracle"] = jac(additive_fit_mask(o), orc)
    # identifiability: est vs truth per axis (testable cells)
    T = tbl.testable.values
    ident = {}
    for side in ("t", "s"):
        m = T & (tbl.side.values == side)
        for ax, est, tr in (("time", "time_shrunk", "true_time"), ("und", "uc_shrunk", "true_delta"), ("roi", "roi", "true_roi")):
            ident[f"{side}_{ax}_spearman"] = float(stats.spearmanr(tbl[est].values[m], o[tr].values[m])[0])
    res["ident"] = ident
    # sampling-only ceiling (oracle-with-noise): obs = true z + sampling noise with se from actual n, tau from data
    rng = np.random.default_rng(1)
    z = lambda x, m: (x - x[m].mean()) / x[m].std()
    sims = []
    cfg = {}
    est_axes = {}
    for ax, (nn, sd_w, mean_col, true_col) in dict(time=("n_time", sd_t, "time_mean", "true_time"), und=("n_uc", sd_u, "uc_mean", "true_delta")).items():
        n = tbl[nn].values.astype(float)
        sdw = np.nanmedian(sd_w[n > 1])
        se2 = sdw ** 2 / np.maximum(n, 1)
        cfg[ax] = {}
        for side in ("t", "s"):
            m = T & (tbl.side.values == side) & (n >= 2)
            var_obs = np.nanvar(tbl[mean_col].values[m], ddof=1)
            tau2 = max(var_obs - np.nanmean(se2[m]), 1e-6)
            cfg[ax][side] = dict(var_obs=float(var_obs), noise_mean=float(np.nanmean(se2[m])), tau2=float(tau2),
                                 reliability_mean=float(np.mean(tau2 / (tau2 + se2[m]))))
    for b in range(200):
        roi = np.zeros(len(tbl))
        for side in ("t", "s"):
            ms = tbl.side.values == side
            parts = []
            for ax, nn, sd_w, true_col in (("time", "n_time", sd_t, "true_time"), ("und", "n_uc", sd_u, "true_delta")):
                n = tbl[nn].values.astype(float)
                sdw = np.nanmedian(sd_w[n > 1]); se2 = sdw ** 2 / np.maximum(n, 1)
                tau2 = cfg[ax][side]["tau2"]
                tz = z(o[true_col].values, ms & T)                      # true z (unit true SD)
                se_z = np.sqrt(se2 / tau2)
                obs = tz + rng.normal(0, 1, len(tbl)) * se_z
                rel = 1 / (1 + se_z ** 2)
                parts.append(np.where(ms, rel * obs, 0.0))
            roi = np.where(ms, 0.5 * parts[0] + 0.5 * parts[1], roi)
        t = tbl.assign(roi_sim=roi, eligible=tbl.testable & ~o.true_bleached.values)
        s = select_portfolio(t, "roi_sim", pp.frac, True, pp.min_share).selected.values
        sims.append((jac(s, orc), jac(s, orc_t)))
    sims = np.array(sims)
    res["ceiling_sampling_only"] = dict(jaccard_vs_oracle=float(sims[:, 0].mean()), jaccard_vs_testable_oracle=float(sims[:, 1].mean()), sd=float(sims[:, 0].std()))
    res["axis_cfg"] = cfg
    # per-axis: true-delta only on teacher side is nearly unidentifiable
    res["true_sd_by_side"] = {s: dict(time=float(g.true_time.std()), delta=float(g.true_delta.std())) for s, g in tp.groupby("side")}
    # random with representation vs oracle
    rr = []
    for b in range(100):
        t = tbl.assign(_r=rng.random(len(tbl)))
        rr.append(jac(select_portfolio(t, "_r", pp.frac, True, pp.min_share).selected.values, orc))
    res["jaccard_random_constrained"] = float(np.mean(rr))
    # split-half by classroom (blocked) reliability of v3 selection and estimates
    cls = np.array(sorted(log.classroom_id.unique())); rs = np.random.default_rng(7); rs.shuffle(cls)
    half = set(cls[: len(cls) // 2])
    A = px.practice_table_ext(log[log.classroom_id.isin(half)], pp); B = px.practice_table_ext(log[~log.classroom_id.isin(half)], pp)
    both = A.testable.values & B.testable.values
    res["split_half_classroom"] = dict(
        roi_spearman=float(stats.spearmanr(A.roi.values[both], B.roi.values[both])[0]),
        jaccard=jac(select_portfolio(A, "roi", pp.frac, True, pp.min_share).selected.values,
                    select_portfolio(B, "roi", pp.frac, True, pp.min_share).selected.values))
    roi_c, per = clean_roi(log, tbl)
    sel_c = select_portfolio(tbl.assign(roi=roi_c), "roi", pp.frac, True, pp.min_share).selected.values
    res["jaccard_clean_sessions"] = jac(sel_c, orc)
    res["ident_clean"] = {f"{side}_{ax}_spearman": float(stats.spearmanr(per[f"{side}_{ax}"][T & (tbl.side.values == side)], o[tr].values[T & (tbl.side.values == side)])[0])
                          for side in ("t", "s") for ax, tr in (("time", "true_time"), ("und", "true_delta"))}
    rel = reliability(log, tbl)
    res["reliability_clean_SB"] = rel
    res["ceiling_split_half_rho"] = ceiling_rho(tbl, o, orc, rel)[0]
    res["ceiling_rho_time_perfect_und_as_observed"] = ceiling_rho(tbl, o, orc, dict(rel, t_time=1.0, s_time=1.0))[0]
    res["ceiling_all_rho_0.9"] = ceiling_rho(tbl, o, orc, rel, rho_override=0.9)[0]
    res["captured_v3"] = float(o.true_roi[sel].sum() / o.true_roi[orc].sum())
    return res


if __name__ == "__main__":
    out = []
    for d in sys.argv[1:]:
        for p in sorted(glob.glob(os.path.join(d, "seed_*"))):
            r = one(p); out.append(r)
            print(json.dumps(r, default=float))
    keys = ["jaccard_v3", "jaccard_v3_vs_testable_oracle", "jaccard_oracle_vs_testable_oracle", "jaccard_additive_fit_vs_oracle",
            "jaccard_random_constrained", "captured_v3", "jaccard_clean_sessions", "ceiling_split_half_rho", "ceiling_rho_time_perfect_und_as_observed", "ceiling_all_rho_0.9"]
    print("MEAN", {k: round(float(np.mean([r[k] for r in out])), 3) for k in keys},
          "ceiling_sampling_only", round(float(np.mean([r["ceiling_sampling_only"]["jaccard_vs_oracle"] for r in out])), 3),
          "ceiling_vs_testable", round(float(np.mean([r["ceiling_sampling_only"]["jaccard_vs_testable_oracle"] for r in out])), 3),
          "oracle_in_untestable", np.mean([r["oracle_in_untestable"] for r in out]), "n_testable", np.mean([r["n_testable"] for r in out]))
    json.dump(out, open(os.environ.get("V4_DIAG_OUT", "/dev/null"), "w"), default=float, indent=1)
