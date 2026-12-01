"""30x30 practice portfolio when minutes AND understanding are recorded for every AI session (v3).

Practice cell = (purpose code, subject, grade band) as in `portfolio_real`. Difference: a session
contributes its minutes AND its understanding score to every purpose it lists (teacher or student side),
so every cell is scored on both axes: ROI = 0.5 z(shrunk minutes) + 0.5 z(shrunk understanding), z within
side among testable cells. Bleached rule, selection, K and baselines are unchanged (`portfolio_real`,
`prioritize`). SYNTHETIC prototype.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import portfolio_real as pr
from .portfolio_real import PrioParamsReal, CELL_KEYS_V2, select_portfolio  # noqa: F401
from .prioritize import check_representation  # noqa: F401
from .synth import GRADES_V2, S_CELL, T_CELL
from .ingest import SUBJECTS_REAL


def explode_ext(log: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in log.itertuples(index=False):
        for side, codes in (("t", r.t_codes), ("s", r.s_codes)):
            for c in codes:
                if c != "other":
                    rows.append((f"{side}:{c}", r.subject, r.grade_band, r.minutes, r.und_score))
    return pd.DataFrame(rows, columns=["purpose", "subject", "grade_band", "minutes", "und_score"])


def practice_table_ext(log: pd.DataFrame, p: PrioParamsReal | None = None) -> pd.DataFrame:
    p = p or PrioParamsReal()
    allp = [f"t:{c}" for c in T_CELL] + [f"s:{c}" for c in S_CELL]
    idx = pd.MultiIndex.from_product([allp, SUBJECTS_REAL, GRADES_V2], names=CELL_KEYS_V2)
    e = explode_ext(log)
    g = e.groupby(CELL_KEYS_V2)
    t = pd.DataFrame({"n_ai": g.size()}).reindex(idx)
    t["time_mean"] = g.minutes.mean().reindex(idx)
    t["n_time"] = g.minutes.count().reindex(idx)
    t["uc_mean"] = g.und_score.mean().reindex(idx)
    t["n_uc"] = g.und_score.count().reindex(idx)
    t = t.reset_index()
    for c in ("n_ai", "n_time", "n_uc"):
        t[c] = t[c].fillna(0).astype(int)
    t["side"] = t.purpose.str[0]
    stu = log[log.ai_use.isin(["students", "both"])].groupby(["subject", "grade_band"]).size()
    tea = log[log.ai_use.isin(["teacher", "both"])].groupby(["subject", "grade_band"]).size()
    den = np.array([(stu if s == "s" else tea).get((sj, gb), 0) for s, sj, gb in zip(t.side, t.subject, t.grade_band)])
    t["r_hat"] = np.where(den > 0, t.n_ai / np.maximum(1, den), 0.0)
    mu_t = float(e.minutes.mean()) if e.minutes.notna().any() else 0.0
    mu_u = float(e.und_score.mean()) if e.und_score.notna().any() else 0.0
    t["time_shrunk"] = (t.n_time * t.time_mean.fillna(0) + p.k_shrink * mu_t) / (t.n_time + p.k_shrink)
    t["uc_shrunk"] = (t.n_uc * t.uc_mean.fillna(0) + p.k_shrink * mu_u) / (t.n_uc + p.k_shrink)
    t["testable"] = t.n_ai >= p.min_n_ai
    ss = t.side == "s"
    for side in ("t", "s"):
        m = t.side == side
        for col, zc in (("time_shrunk", "z_time"), ("uc_shrunk", "z_uc")):
            ref = t.loc[m & t.testable, col]
            sd = ref.std(ddof=0) if len(ref) > 2 else 1.0
            t.loc[m, zc] = ((t.loc[m, col] - ref.mean()) / (sd or 1.0)).fillna(0.0)
    t["roi"] = p.w_time * t.z_time + p.w_und * t.z_uc
    t["ai_use_share"] = t.r_hat
    t["uc_contrast"] = pr._contrast(log, t, p)
    t["bleached"] = ss & t.testable & (t.r_hat >= p.bleach_rhat) & (t.uc_contrast <= p.bleach_contrast)
    t["eligible"] = t.testable & ~t.bleached
    t["pareto"] = False
    return t


def split_half_jaccard_ext(log: pd.DataFrame, p: PrioParamsReal | None = None) -> float:
    p = p or PrioParamsReal()
    sets = []
    for parity in (0, 1):
        sub = log[log.week % 2 == parity]
        sel = select_portfolio(practice_table_ext(sub, p), frac=p.frac, min_share=p.min_share)
        sets.append(set(sel.index[sel.selected]))
    return len(sets[0] & sets[1]) / max(1, len(sets[0] | sets[1]))
