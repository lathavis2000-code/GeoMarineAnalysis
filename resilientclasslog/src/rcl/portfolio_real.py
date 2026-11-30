"""30x30 practice portfolio from real-CSV columns only (v2). SYNTHETIC prototype.

Practice cell = (purpose code, subject, grade band). Purpose = teacher code ("t:plan") or student code
("s:copied"); a session counts toward every code it lists ("other" is ignored).
Observability gap (explicit, not hidden): the real app records minutes only for teacher-side use and an
understanding impression only for student-side use. So a teacher cell is scored on TIME only and a student
cell on UNDERSTANDING only; the other axis is neutral (0). Each axis is z-scored among testable cells of
its own side. "Instructional ROI = time AND understanding" cannot be measured per cell from this CSV.
Bleached proxy (per debugger): r_hat = share of student-AI sessions in the cell's (subject, grade) that list
the purpose, combined with a shrunk net understanding score.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
from itertools import product

import numpy as np
import pandas as pd

from .prioritize import pareto_front, select_portfolio, check_representation, n_slots  # noqa: F401
from .synth import GRADES_V2, S_CELL, T_CELL
from .ingest import SUBJECTS_REAL

CELL_KEYS_V2 = ["purpose", "subject", "grade_band"]


@dataclass
class PrioParamsReal:
    frac: float = 0.30
    k_shrink: float = 5.0
    min_n_ai: int = 5
    w_time: float = 0.5
    w_und: float = 0.5
    min_share: float = 0.5
    bleach_rhat: float = 0.30
    bleach_contrast: float = -0.25   # shrunk (sessions listing the purpose) minus (same subject x grade, not listing it)

    def as_dict(self):
        return asdict(self)


def explode(log: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for r in log.itertuples(index=False):
        for side, codes in (("t", r.t_codes), ("s", r.s_codes)):
            for c in codes:
                if c != "other":
                    rows.append((f"{side}:{c}", r.subject, r.grade_band, r.minutes if side == "t" else np.nan,
                                 r.und_score if side == "s" else np.nan, r.date, r.week))
    return pd.DataFrame(rows, columns=["purpose", "subject", "grade_band", "minutes", "und_score", "date", "week"])


def _contrast(log, t, p):
    """For student purposes: mean understanding score of student-AI sessions listing the purpose minus the
    mean of the other student-AI sessions in the same (subject, grade); shrunk toward 0 by n_min/(n_min+k).
    Removes the subject/grade baseline that makes an absolute understanding threshold unreliable."""
    out = pd.Series(np.nan, index=t.index)
    stu = log[log.s_codes.map(len) > 0]
    for (sj, gb), g in stu.groupby(["subject", "grade_band"]):
        sc = g.und_score
        for code in S_CELL:
            has = g.s_codes.map(lambda c: code in c)
            a, b = sc[has].dropna(), sc[~has].dropna()
            if len(a) < 3 or len(b) < 3:
                continue
            nmin = min(len(a), len(b))
            i = t.index[(t.purpose == f"s:{code}") & (t.subject == sj) & (t.grade_band == gb)]
            out.loc[i] = (a.mean() - b.mean()) * nmin / (nmin + p.k_shrink)
    return out


def practice_table(log: pd.DataFrame, p: PrioParamsReal | None = None) -> pd.DataFrame:
    p = p or PrioParamsReal()
    allp = [f"t:{c}" for c in T_CELL] + [f"s:{c}" for c in S_CELL]
    idx = pd.MultiIndex.from_product([allp, SUBJECTS_REAL, GRADES_V2], names=CELL_KEYS_V2)
    e = explode(log)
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
    # r_hat: share of student-involved (or teacher-side) AI sessions in (subject, grade) listing the purpose
    stu = log[log.ai_use.isin(["students", "both"])].groupby(["subject", "grade_band"]).size()
    tea = log[log.ai_use.isin(["teacher", "both"])].groupby(["subject", "grade_band"]).size()
    den = [(stu if s == "s" else tea).get((sj, gb), 0) for s, sj, gb in zip(t.side, t.subject, t.grade_band)]
    t["r_hat"] = np.where(np.array(den) > 0, t.n_ai / np.maximum(1, np.array(den)), 0.0)
    ts, ss = t.side == "t", t.side == "s"
    mu_t = float(e.minutes.mean()) if e.minutes.notna().any() else 0.0
    mu_u = float(e.und_score.mean()) if e.und_score.notna().any() else 0.0
    t["time_shrunk"] = np.where(ts, (t.n_time * t.time_mean.fillna(0) + p.k_shrink * mu_t) / (t.n_time + p.k_shrink), np.nan)
    t["uc_shrunk"] = np.where(ss, (t.n_uc * t.uc_mean.fillna(0) + p.k_shrink * mu_u) / (t.n_uc + p.k_shrink), np.nan)
    t["testable"] = t.n_ai >= p.min_n_ai
    for col, side_mask, zc in (("time_shrunk", ts, "z_time"), ("uc_shrunk", ss, "z_uc")):
        ref = t[side_mask & t.testable][col]
        sd = ref.std(ddof=0) if len(ref) > 2 else 1.0
        z = (t[col] - ref.mean()) / (sd or 1.0)
        t[zc] = np.where(side_mask, z, 0.0)
        t[zc] = t[zc].fillna(0.0)
    t["roi"] = p.w_time * t.z_time + p.w_und * t.z_uc
    t["ai_use_share"] = t.r_hat
    t["uc_contrast"] = _contrast(log, t, p)
    t["bleached"] = ss & t.testable & (t.r_hat >= p.bleach_rhat) & (t.uc_contrast <= p.bleach_contrast)
    t["eligible"] = t.testable & ~t.bleached
    t["pareto"] = False
    return t


def split_half_jaccard(log: pd.DataFrame, p: PrioParamsReal | None = None) -> float:
    p = p or PrioParamsReal()
    sets = []
    for parity in (0, 1):
        sub = log[log.week % 2 == parity]
        sel = select_portfolio(practice_table(sub, p), frac=p.frac, min_share=p.min_share)
        sets.append(set(sel.index[sel.selected]))
    return len(sets[0] & sets[1]) / max(1, len(sets[0] | sets[1]))
