"""Classroom resilience score from real-CSV columns only (v2). SYNTHETIC prototype, not validated.

U understanding level: mean of helped(+1)/same(0)/hindered(-1) over student-AI sessions (unsure and
   blank not scored), RESIDUALISED on grade band and subject (always) and additionally on ctx IEP share,
   testing pressure, prep deficit and policy when the optional context file is given; shrunk to the cohort.
S stability: low variation of 4-week block means of the understanding score + low concern-flag rate.
W workload sustainability: mean teacher minutes saved (cap 30); with context, half weight on (1 - prep deficit).
R recovery: share of concern flags followed by a good flag within `window` sessions, shrunk to the cohort.
Same default weights as v1 (0.35/0.25/0.20/0.20); weights are assumptions. Sensitivity code is reused.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd
from scipy import stats

from .arr_real import resolved_concerns
from .resilience import DEFAULT_WEIGHTS, score, top_set, jaccard  # noqa: F401  (re-exported)


@dataclass
class ResParamsReal:
    k_u: float = 5.0
    min_block_scored: int = 3
    block_days: int = 28
    sd_cap: float = 0.5
    concern_cap: float = 0.15
    minutes_cap: float = 30.0
    window: int = 4
    k_r: float = 1.0

    def as_dict(self):
        return asdict(self)


def _design(d: pd.DataFrame, context: bool) -> np.ndarray:
    parts = [pd.get_dummies(d.grade_band, drop_first=True), pd.get_dummies(d.subject, drop_first=True)]
    if context:
        parts.append(pd.get_dummies(d.ctx_district_policy.fillna("unknown"), drop_first=True))
        parts.append(d[["ctx_iep_share", "ctx_testing_pressure", "ctx_prep_deficit"]].fillna(d[["ctx_iep_share", "ctx_testing_pressure", "ctx_prep_deficit"]].mean()))
    X = pd.concat(parts, axis=1).astype(float)
    X.insert(0, "const", 1.0)
    return X.values


def adjusted_understanding(log: pd.DataFrame, context: bool = False) -> pd.DataFrame:
    """Per-class mean of session scores after removing grade/subject (+ context) effects. Columns:
    classroom_id, n_scored, u_raw_mean, u_adj_mean (both on -1..1; NaN when no scored sessions)."""
    s = log[log.und_score.notna()].copy()
    out = pd.DataFrame({"classroom_id": sorted(log.classroom_id.unique())})
    if len(s) < 10:
        return out.assign(n_scored=0, u_raw_mean=np.nan, u_adj_mean=np.nan)
    X = _design(s, context)
    beta, *_ = np.linalg.lstsq(X, s.und_score.values, rcond=None)
    s["resid"] = s.und_score.values - X @ beta
    gm = s.und_score.mean()
    g = s.groupby("classroom_id").agg(n_scored=("und_score", "size"), u_raw_mean=("und_score", "mean"),
                                      resid=("resid", "mean")).reset_index()
    g["u_adj_mean"] = gm + g.resid
    out = out.merge(g.drop(columns="resid"), on="classroom_id", how="left")
    out["n_scored"] = out.n_scored.fillna(0).astype(int)
    return out


def components(log: pd.DataFrame, p: ResParamsReal | None = None, context: bool = False) -> pd.DataFrame:
    p = p or ResParamsReal()
    ua = adjusted_understanding(log, context)
    gm_adj = float(ua.u_adj_mean.mean()) if ua.u_adj_mean.notna().any() else 0.0
    gm_raw = float(log.und_score.mean()) if log.und_score.notna().any() else 0.0
    tot_c = tot_r = 0
    per = {}
    for cid, g in log.groupby("classroom_id"):
        per[cid] = resolved_concerns(g, p.window)
        tot_c += per[cid][0]; tot_r += per[cid][1]
    r0 = tot_r / tot_c if tot_c else 0.5
    rows = []
    ctxcols = context and "ctx_prep_deficit" in log
    for _, a in ua.iterrows():
        cid = a.classroom_id
        g = log[log.classroom_id == cid]
        n = int(a.n_scored)
        u_adj = a.u_adj_mean if n else gm_adj
        u_raw = a.u_raw_mean if n else gm_raw
        shr = lambda x, gm_: ((n * x + p.k_u * gm_) / (n + p.k_u) + 1) / 2
        U, U_raw = shr(u_adj, gm_adj), shr(u_raw, gm_raw)
        sc = g[g.und_score.notna()]
        sd_pen = np.nan
        if len(sc):
            blk = ((sc.date - g.date.min()).dt.days // p.block_days)
            bm = sc.groupby(blk).und_score.agg(["mean", "size"])
            bm = bm[bm["size"] >= p.min_block_scored]["mean"]
            if len(bm) >= 3:
                sd_pen = float(np.clip(bm.std(ddof=1) / p.sd_cap, 0, 1))
        c_pen = float(np.clip((g.flag == "concern").mean() / p.concern_cap, 0, 1))
        S = 1 - c_pen if np.isnan(sd_pen) else 1 - (0.5 * sd_pen + 0.5 * c_pen)
        mm = g.minutes.mean()
        w_min = float(np.clip(0.0 if np.isnan(mm) else mm / p.minutes_cap, 0, 1))
        if ctxcols and g.ctx_prep_deficit.notna().any():
            W = 0.5 * w_min + 0.5 * (1 - (float(g.ctx_prep_deficit.iloc[0]) - 1) / 4)
        else:
            W = w_min
        n_c, n_r = per[cid]
        R = (n_r + p.k_r * r0) / (n_c + p.k_r)
        rows.append(dict(classroom_id=cid, n_sessions=len(g), n_scored=n, U=U, U_raw=U_raw, S=S,
                         W=float(np.clip(W, 0, 1)), R=R, n_concern=n_c))
    return pd.DataFrame(rows)


def window_sensitivity(log, weights=None, frac=0.30, windows=(2, 4, 8), context=False) -> pd.DataFrame:
    base = score(components(log, ResParamsReal(window=4), context), weights)
    rows = []
    for w in windows:
        s = score(components(log, ResParamsReal(window=w), context), weights)
        rows.append(dict(window_sessions=w, spearman=stats.spearmanr(base, s)[0],
                         top30_jaccard=jaccard(top_set(base, frac), top_set(s, frac))))
    return pd.DataFrame(rows)
