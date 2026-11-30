"""Fair baselines for the 30x30 portfolio (same K, same data). SYNTHETIC prototype."""
from __future__ import annotations

import numpy as np
import pandas as pd

from .prioritize import PrioParams, n_slots, select_portfolio


def _mask(t, sel):
    return sel.selected.reindex(t.index).fillna(False).astype(bool)


def top_k_mask(t: pd.DataFrame, col: str, frac: float, pool: pd.Series | None = None) -> pd.Series:
    K = n_slots(len(t), frac)
    s = t[col] if pool is None else t[col].where(pool)
    top = s.dropna().sort_values(ascending=False, kind="stable").index[:K]
    m = pd.Series(False, index=t.index)
    m[top] = True
    return m


def random_masks(t: pd.DataFrame, n_draws: int, seed: int, frac: float, constrained: bool,
                 min_share: float = 0.5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    K = n_slots(len(t), frac)
    pool = np.flatnonzero(t.eligible.values)
    out = np.zeros((n_draws, len(t)), dtype=bool)
    for b in range(n_draws):
        if constrained:
            tt = t.assign(_r=rng.random(len(t)))
            out[b] = _mask(t, select_portfolio(tt, "_r", frac, True, min_share)).values
        else:
            k = min(K, len(pool))
            out[b, rng.choice(pool, size=k, replace=False)] = True
    return out


def all_baselines(t: pd.DataFrame, p: PrioParams | None = None, n_draws: int = 1000, seed: int = 0):
    """Return ({name: bool mask}, {name: random draws array})."""
    p = p or PrioParams()
    t = t.copy()
    has = t.n_ai > 0
    t["_time_raw"] = t.time_mean.where(has)
    t["z_time_only"] = t.z_time
    masks = {
        "pipeline": _mask(t, select_portfolio(t, "roi", p.frac, True, p.min_share)),
        "pipeline_unconstrained": _mask(t, select_portfolio(t, "roi", p.frac, False)),
        "naive_time_only": top_k_mask(t, "_time_raw", p.frac),
        "time_only_constrained": _mask(t, select_portfolio(t, "z_time_only", p.frac, True, p.min_share)),
        "understanding_only": top_k_mask(t, "uc_mean", p.frac, pool=has),
    }
    draws = {
        "random_pool": random_masks(t, n_draws, seed, p.frac, False),
        "random_constrained": random_masks(t, min(n_draws, 300), seed + 1, p.frac, True, p.min_share),
    }
    return masks, draws
