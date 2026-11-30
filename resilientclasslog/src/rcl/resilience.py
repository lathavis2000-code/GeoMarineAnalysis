"""Classroom resilience score and sensitivity analysis (SYNTHETIC data prototype)."""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd
from scipy import stats

COMPS = ["U", "S", "W", "R"]
DEFAULT_WEIGHTS = {"U": 0.35, "S": 0.25, "W": 0.20, "R": 0.20}


@dataclass
class ResParams:
    k_u: float = 5.0
    sd_cap: float = 1.2
    slope_cap: float = 0.5
    time_cap: float = 20.0
    half_life_days: float = 7.0
    k_r: float = 1.0
    min_slope_n: int = 8

    def as_dict(self):
        return asdict(self)


def components(logs: pd.DataFrame, p: ResParams | None = None) -> pd.DataFrame:
    p = p or ResParams()
    gm = (logs.understanding.mean() - 1) / 4
    ep_all = logs[logs.bad_episode.astype(bool) & logs.days_to_recover.notna()]
    r_all = 0.5 ** (ep_all.days_to_recover / p.half_life_days)
    r0 = float(r_all.mean()) if len(r_all) else 0.5
    rows = []
    for cid, g in logs.groupby("classroom_id", sort=True):
        u = g.understanding.dropna()
        n = len(u)
        u_raw = (u.mean() - 1) / 4 if n else gm
        U = (n * u_raw + p.k_u * gm) / (n + p.k_u)
        sd_pen = float(np.clip(u.std(ddof=1) / p.sd_cap, 0, 1)) if n >= 3 else np.nan
        pi = (g.testing_pressure + g.prep_deficit) / 2
        d = pd.DataFrame({"u": g.understanding, "pi": pi}).dropna()
        slope = np.nan
        if len(d) >= p.min_slope_n and d.pi.std() > 0.2:
            slope = float(np.polyfit(d.pi, d.u, 1)[0])
        if np.isnan(sd_pen):
            S = 0.5
        elif np.isnan(slope):
            S = 1 - sd_pen
        else:
            S = 1 - (0.5 * sd_pen + 0.5 * float(np.clip(max(0.0, -slope) / p.slope_cap, 0, 1)))
        tmean = g.time_saved_min.mean()
        tmean = 0.0 if np.isnan(tmean) else tmean
        W = 0.5 * float(np.clip(tmean / p.time_cap, 0, 1)) + 0.5 * (1 - (g.prep_deficit.mean() - 1) / 4)
        ep = g[g.bad_episode.astype(bool) & g.days_to_recover.notna()]
        rr = 0.5 ** (ep.days_to_recover / p.half_life_days)
        R = (float(rr.sum()) + p.k_r * r0) / (len(rr) + p.k_r)
        rows.append(dict(classroom_id=cid, n_entries=len(g), n_understanding=n, U=U, S=S,
                         W=float(np.clip(W, 0, 1)), R=R, n_episodes_observed=len(rr),
                         slope_pressure=slope))
    return pd.DataFrame(rows)


def _norm(w):
    w = {k: float(w.get(k, 0.0)) for k in COMPS}
    s = sum(w.values())
    if s <= 0:
        raise ValueError("weights must have positive sum")
    return {k: v / s for k, v in w.items()}


def score(comps: pd.DataFrame, weights: dict | None = None) -> pd.Series:
    w = _norm(weights or DEFAULT_WEIGHTS)
    s = sum(w[k] * comps[k] for k in COMPS) * 100.0
    s.index = comps.classroom_id
    return s.rename("resilience")


def top_set(s: pd.Series, frac: float = 0.30) -> set:
    k = int(np.ceil(frac * len(s)))
    return set(s.sort_values(ascending=False, kind="stable").index[:k])


def jaccard(a: set, b: set) -> float:
    return len(a & b) / max(1, len(a | b))


def sensitivity(comps: pd.DataFrame, weights: dict | None = None, n_draws: int = 1000,
                concentration: float = 50.0, frac: float = 0.30, seed: int = 0):
    """Dirichlet weight perturbation, leave-one-out and one-at-a-time sensitivity."""
    w0 = _norm(weights or DEFAULT_WEIGHTS)
    base = score(comps, w0)
    base_top = top_set(base, frac)
    rng = np.random.default_rng(seed)
    alpha = np.array([w0[k] for k in COMPS]) * concentration
    rhos, jacs = [], []
    freq = pd.Series(0.0, index=base.index)
    for _ in range(n_draws):
        w = dict(zip(COMPS, rng.dirichlet(alpha)))
        s = score(comps, w)
        rhos.append(stats.spearmanr(base, s)[0])
        t = top_set(s, frac)
        jacs.append(jaccard(base_top, t))
        freq[list(t)] += 1
    freq /= n_draws
    variants = []
    for k in COMPS:
        w = dict(w0); w[k] = 0.0
        variants.append(("leave_out_" + k, w))
        for m in (0.5, 1.5):
            w = dict(w0); w[k] *= m
            variants.append((f"{k}_x{m}", w))
    rows = []
    for name, w in variants:
        s = score(comps, w)
        rows.append(dict(variant=name, spearman=stats.spearmanr(base, s)[0],
                         top30_jaccard=jaccard(base_top, top_set(s, frac))))
    summary = dict(n_draws=n_draws, concentration=concentration,
                   spearman_median=float(np.median(rhos)), spearman_p05=float(np.percentile(rhos, 5)),
                   jaccard_median=float(np.median(jacs)), jaccard_p05=float(np.percentile(jacs, 5)),
                   robust_top30_n=int((freq >= 0.8).sum()), top30_n=len(base_top))
    return summary, pd.DataFrame(rows), freq.rename("top30_freq")


def halflife_sensitivity(logs: pd.DataFrame, weights: dict | None = None, frac: float = 0.30,
                         half_lives=(3.5, 7.0, 14.0)) -> pd.DataFrame:
    base = score(components(logs, ResParams(half_life_days=7.0)), weights)
    rows = []
    for h in half_lives:
        s = score(components(logs, ResParams(half_life_days=h)), weights)
        rows.append(dict(half_life_days=h, spearman=stats.spearmanr(base, s)[0],
                         top30_jaccard=jaccard(top_set(base, frac), top_set(s, frac))))
    return pd.DataFrame(rows)
