"""30x30 practice portfolio with representation constraint and bleached-zone flag.

SYNTHETIC DATA research prototype; not validated.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from itertools import product

import numpy as np
import pandas as pd

from .schema import CELL_KEYS, GRADES, STUDENT_AI, SUBJECTS, TASKS


@dataclass
class PrioParams:
    frac: float = 0.30
    k_shrink: float = 5.0
    min_n_ai: int = 5
    w_time: float = 0.5
    w_und: float = 0.5
    min_share: float = 0.5          # representation: fraction of proportional share
    bleach_share_q: float = 0.65
    bleach_share_floor: float = 0.20
    bleach_uc: float = -0.4

    def as_dict(self):
        return asdict(self)


def _shrink(n, mean, mu, k):
    return (n * mean.fillna(0.0) + k * mu) / (n + k)


def practice_table(logs: pd.DataFrame, p: PrioParams | None = None) -> pd.DataFrame:
    p = p or PrioParams()
    idx = pd.MultiIndex.from_product([TASKS, SUBJECTS, GRADES], names=CELL_KEYS)
    d = logs.copy()
    d["student_ai"] = d.ai_user.isin(STUDENT_AI).astype(float)
    g_all = d.groupby(CELL_KEYS)
    t = pd.DataFrame({"n_entries": g_all.size(), "ai_use_share": g_all.student_ai.mean()}).reindex(idx)
    ai = d[d.ai_user != "none"]
    g_ai = ai.groupby(CELL_KEYS)
    t["n_ai"] = g_ai.size().reindex(idx)
    t["time_mean"] = g_ai.time_saved_min.mean().reindex(idx)
    t["n_time"] = g_ai.time_saved_min.count().reindex(idx)
    t["uc_mean"] = g_ai.understanding_change.mean().reindex(idx)
    t["n_uc"] = g_ai.understanding_change.count().reindex(idx)
    t = t.reset_index()
    for c in ("n_entries", "n_ai", "n_time", "n_uc"):
        t[c] = t[c].fillna(0).astype(int)
    t["ai_use_share"] = t.ai_use_share.fillna(0.0)
    mu_t, mu_u = ai.time_saved_min.mean(), ai.understanding_change.mean()
    t["time_shrunk"] = _shrink(t.n_time, t.time_mean, mu_t, p.k_shrink)
    t["uc_shrunk"] = _shrink(t.n_uc, t.uc_mean, mu_u, p.k_shrink)
    testable = t.n_ai >= p.min_n_ai
    ref = t[testable] if testable.sum() >= 3 else t
    z = lambda col: (t[col] - ref[col].mean()) / (ref[col].std(ddof=0) or 1.0)
    t["z_time"], t["z_uc"] = z("time_shrunk"), z("uc_shrunk")
    t["roi"] = p.w_time * t.z_time + p.w_und * t.z_uc
    thr = max(p.bleach_share_floor,
              float(t.loc[t.n_entries >= p.min_n_ai, "ai_use_share"].quantile(p.bleach_share_q))
              if (t.n_entries >= p.min_n_ai).any() else 1.0)
    t["bleach_share_threshold"] = thr
    t["bleached"] = testable & (t.ai_use_share >= thr) & (t.uc_shrunk <= p.bleach_uc)
    t["testable"] = testable
    t["eligible"] = testable & ~t.bleached
    t["pareto"] = pareto_front(t.time_shrunk.values, t.uc_shrunk.values, testable.values)
    return t


def pareto_front(a, b, mask) -> np.ndarray:
    n = len(a)
    out = np.zeros(n, dtype=bool)
    for i in range(n):
        if not mask[i]:
            continue
        dom = mask & (a >= a[i]) & (b >= b[i]) & ((a > a[i]) | (b > b[i]))
        out[i] = not dom.any()
    return out


def n_slots(n_cells: int, frac: float) -> int:
    return int(np.ceil(frac * n_cells - 1e-9))


def select_portfolio(tbl: pd.DataFrame, score_col: str = "roi", frac: float = 0.30,
                     representation: bool = True, min_share: float = 0.5,
                     eligible_col: str | None = "eligible") -> pd.DataFrame:
    """Select top-`frac` cells; optionally enforce stratum + group representation."""
    t = tbl.copy()
    K = n_slots(len(t), frac)
    t["selected"] = False
    t["reason"] = ""
    elig = t if eligible_col is None else t[t[eligible_col]]
    elig = elig.sort_values(score_col, ascending=False, kind="stable")
    chosen: dict = {}

    def pick(i, why):
        if len(chosen) < K and i not in chosen:
            chosen[i] = why

    if representation:
        for _, sub in elig.groupby(["subject", "grade_band"], sort=True):
            pick(sub.index[0], "stratum")
        for dim in ("subject", "grade_band"):
            for val, allg in t.groupby(dim):
                need = int(np.ceil(min_share * frac * len(allg)))
                have = sum(1 for i in chosen if t.at[i, dim] == val)
                for i in elig.index[elig[dim] == val]:
                    if have >= need:
                        break
                    if i not in chosen:
                        pick(i, f"{dim}_deficit")
                        have += 1
    for i in elig.index:
        pick(i, "global")
    for i, why in chosen.items():
        t.at[i, "selected"], t.at[i, "reason"] = True, why
    return t


def check_representation(sel: pd.DataFrame, frac: float = 0.30, min_share: float = 0.5) -> dict:
    out = {"n_selected": int(sel.selected.sum()), "K": n_slots(len(sel), frac)}
    ok = True
    for dim in ("subject", "grade_band"):
        counts = sel[sel.selected].groupby(dim).size()
        need = {v: int(np.ceil(min_share * frac * n)) for v, n in sel.groupby(dim).size().items()}
        res = {v: dict(selected=int(counts.get(v, 0)), required=need[v]) for v in need}
        out[dim] = res
        ok &= all(r["selected"] >= r["required"] for r in res.values())
    strata = sel.groupby(["subject", "grade_band"]).apply(
        lambda g: (not g.eligible.any()) or bool(g.selected.any()), include_groups=False)
    out["every_stratum_covered"] = bool(strata.all())
    out["satisfied"] = bool(ok and out["every_stratum_covered"])
    return out


def split_half_jaccard(logs: pd.DataFrame, p: PrioParams | None = None) -> float:
    """Portfolio overlap between odd-week and even-week halves (signal reliability)."""
    p = p or PrioParams()
    sets = []
    for parity in (0, 1):
        sub = logs[logs.week % 2 == parity]
        sel = select_portfolio(practice_table(sub, p), frac=p.frac, min_share=p.min_share)
        sets.append(set(sel.index[sel.selected]))
    return len(sets[0] & sets[1]) / max(1, len(sets[0] | sets[1]))
