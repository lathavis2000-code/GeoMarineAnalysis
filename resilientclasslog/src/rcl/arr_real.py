"""ARR classification derived ONLY from columns the real AI Class Log CSV has (v2).

Rules (all exact one-sided binomial tests against a peer baseline; SYNTHETIC prototype, rules are
assumptions, not validated):
- Avoidance: share of sessions with ai_use=none is higher than peers' (same grade band; plus same
  district policy only if the optional context file is supplied).
- Resistance: teacher-only share of AI sessions is higher than peers' AND student-AI outcomes look
  stable (hindered share not significantly above peers'; with < min_und scored student sessions the
  class counts as 'stable' by default, a documented limitation).
- Recovery: exploration rate (share of AI sessions using a purpose code not seen in the previous
  `window` AI sessions; stand-in for a trial rate, since the app has no trial column) is higher than the
  cohort median, and any concern flags are mostly followed by a good flag within `resolve_window`.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import zlib

import numpy as np
import pandas as pd
from scipy.stats import betabinom, binomtest


@dataclass
class ARRParamsReal:
    alpha: float = 0.05
    min_sessions: int = 20
    run_len: int = 4                # a none-run counts when >= this many consecutive logged sessions
    n_perm: int = 999
    avoid_min_gap: float = 0.0      # none_share must be at least the peer share (direction guard)
    min_ai: int = 10
    resist_min_gap: float = 0.15
    min_und: int = 5
    stable_alpha: float = 0.05
    explore_window: int = 12
    min_explore_n: int = 10
    explore_min_gap: float = 0.10
    resolve_window: int = 4
    min_resolved_share: float = 0.5  # unresolved concerns contradict recovery (vetoes the flag-rate path)
    min_concern: int = 2             # concerns needed for the concern->good resolution test
    flag_min_gap: float = 0.03       # flagged-session share above peers (reflective logging)

    def as_dict(self):
        return asdict(self)


def _p_greater(k, n, p0):
    if n <= 0 or not (0 < p0 < 1):
        return np.nan
    return float(binomtest(int(k), int(n), float(p0), alternative="greater").pvalue)


def _p_bb_greater(k, n, m, rho):
    """P(X >= k) under a beta-binomial with mean m and intraclass correlation rho (overdispersed peers)."""
    if n <= 0 or not (0 < m < 1):
        return np.nan
    if rho < 1e-3:
        return _p_greater(k, n, m)
    c = 1.0 / rho - 1.0
    return float(betabinom(int(n), m * c, (1 - m) * c).sf(int(k) - 1))


def peer_overdispersion(df, group_col, num_col, den_col):
    """Leave-one-out peer share and moment estimate of the between-class correlation rho."""
    m_out, r_out = [], []
    for i in df.index:
        peers = df[(df[group_col] == df.at[i, group_col]) & (df.index != i) & (df[den_col] > 0)]
        if len(peers) < 5:
            m_out.append(np.nan); r_out.append(np.nan); continue
        sh = peers[num_col] / peers[den_col]
        m = float(np.clip(sh.median(), 0.005, 0.995))          # robust to the 20%-ish of classes that differ
        nb = float(peers[den_col].mean())
        v = float((1.4826 * (sh - sh.median()).abs().median()) ** 2)   # MAD-based between-class variance
        rho = (v - m * (1 - m) / nb) / (m * (1 - m) * (1 - 1 / nb)) if nb > 1 else 0.0
        m_out.append(m); r_out.append(float(np.clip(rho, 0.0, 0.9)))
    return pd.Series(m_out, index=df.index), pd.Series(r_out, index=df.index)


def _peer_share(df, group_col, num_col, den_col):
    """Leave-one-out pooled share among peers of each class."""
    gk, gn = df.groupby(group_col)[num_col].transform("sum"), df.groupby(group_col)[den_col].transform("sum")
    pn, pd_ = gk - df[num_col], gn - df[den_col]
    return (pn / pd_.where(pd_ > 0)).clip(0.005, 0.995)


def in_long_runs(x: np.ndarray, L: int) -> np.ndarray:
    """x: (B, n) bool. Count of positions lying in a run of >= L consecutive True, per row."""
    B, n = x.shape
    if n < L:
        return np.zeros(B, dtype=int)
    c = np.concatenate([np.zeros((B, 1), int), np.cumsum(x, axis=1)], axis=1)
    win = (c[:, L:] - c[:, :-L]) == L                       # window starting at i is all True
    cw = np.concatenate([np.zeros((B, 1), int), np.cumsum(win, axis=1)], axis=1)
    cover = np.zeros((B, n), dtype=bool)
    for j in range(n):                                       # position j covered by windows j-L+1..j
        lo, hi = max(0, j - L + 1), min(j, win.shape[1] - 1)
        if hi >= lo:
            cover[:, j] = (cw[:, hi + 1] - cw[:, lo]) > 0
    return cover.sum(axis=1)


def none_run_test(ai_use_seq, L: int, n_perm: int, seed: int):
    """Exact-style permutation test for CLUSTERED AI-free sessions: observed number of sessions inside
    none-runs of length >= L vs random reorderings of the same class's sessions (conditions on the
    class's own none share, so between-class adoption differences do not matter)."""
    x = (np.asarray(ai_use_seq) == "none")
    n = len(x)
    if n < L + 2 or x.sum() < L:
        return 0, np.nan
    obs = int(in_long_runs(x[None, :], L)[0])
    rng = np.random.default_rng(seed)
    perm = np.argsort(rng.random((n_perm, n)), axis=1)
    sims = in_long_runs(x[perm], L)
    return obs, float((1 + (sims >= obs).sum()) / (1 + n_perm))


def exploration(g: pd.DataFrame, window: int):
    """(n_eval, n_novel) for one class: AI sessions after `window` burn-in sessions."""
    ai = g[g.ai_use != "none"].sort_values("date")
    sets = [frozenset([f"t:{c}" for c in t if c != "other"] + [f"s:{c}" for c in s if c != "other"])
            for t, s in zip(ai.t_codes, ai.s_codes)]
    n_eval = n_nov = 0
    for i in range(window, len(sets)):
        prior = frozenset().union(*sets[i - window:i])
        n_eval += 1
        n_nov += int(len(sets[i] - prior) > 0)
    return n_eval, n_nov


def resolved_concerns(g: pd.DataFrame, window: int):
    f = g.sort_values("date").flag.tolist()
    n_c = n_r = 0
    for i, v in enumerate(f):
        if v == "concern":
            n_c += 1
            n_r += int("good" in f[i + 1:i + 1 + window])
    return n_c, n_r


def classroom_features(log: pd.DataFrame, p: ARRParamsReal | None = None, context: bool = False) -> pd.DataFrame:
    p = p or ARRParamsReal()
    rows = []
    for cid, g in log.groupby("classroom_id", sort=True):
        ai = g[g.ai_use != "none"]
        sc = g.und_score.dropna()
        n_ev, n_nov = exploration(g, p.explore_window)
        n_c, n_r = resolved_concerns(g, p.resolve_window)
        seq = g.sort_values("date").ai_use.to_numpy()
        obs_run, p_run = none_run_test(seq, p.run_len, p.n_perm, zlib.crc32(str(cid).encode()))
        pol = g["ctx_district_policy"].iloc[0] if "ctx_district_policy" in g else np.nan
        rows.append(dict(classroom_id=cid, grade_band=g.grade_band.iloc[0],
                         policy=pol if isinstance(pol, str) else "unknown",
                         n_sessions=len(g), n_none=int((g.ai_use == "none").sum()), n_ai=len(ai),
                         n_teacher_only=int((ai.ai_use == "teacher").sum()),
                         n_none_run=obs_run, p_avoid_runs=p_run, n_scored=len(sc), n_hindered=int((sc < 0).sum()),
                         n_explore_eval=n_ev, n_explore=n_nov, n_concern=n_c, n_concern_resolved=n_r,
                         n_flagged=int((g.flag != "none").sum())))
    f = pd.DataFrame(rows)
    grp = ["grade_band", "policy"] if context else ["grade_band"]
    f["_grp"] = f[grp].astype(str).agg("|".join, axis=1)
    f["none_share"] = f.n_none / f.n_sessions
    f["peer_none_share"] = _peer_share(f, "_grp", "n_none", "n_sessions")
    f["teacher_only_share"] = f.n_teacher_only / f.n_ai.where(f.n_ai > 0)
    f["peer_teacher_only_share"] = _peer_share(f, "_grp", "n_teacher_only", "n_ai")
    f["hindered_share"] = f.n_hindered / f.n_scored.where(f.n_scored > 0)
    f["peer_hindered_share"] = _peer_share(f, "_grp", "n_hindered", "n_scored")
    f["explore_rate"] = f.n_explore / f.n_explore_eval.where(f.n_explore_eval > 0)
    ok = f.n_explore_eval >= p.min_explore_n
    f["explore_baseline"] = float(f.loc[ok, "explore_rate"].median()) if ok.any() else np.nan
    f["resolved_share"] = f.n_concern_resolved / f.n_concern.where(f.n_concern > 0)
    f["peer_none_share"], f["rho_none"] = peer_overdispersion(f, "_grp", "n_none", "n_sessions")
    f["peer_teacher_only_share"], f["rho_teacher_only"] = peer_overdispersion(f, "_grp", "n_teacher_only", "n_ai")
    f["p_avoid_share"] = [_p_bb_greater(k, n, q, r) for k, n, q, r in zip(f.n_none, f.n_sessions, f.peer_none_share, f.rho_none)]   # diagnostic only
    f["p_avoid"] = f.p_avoid_runs
    f["p_resist"] = [_p_bb_greater(k, n, q, r) for k, n, q, r in zip(f.n_teacher_only, f.n_ai, f.peer_teacher_only_share, f.rho_teacher_only)]
    f["p_hindered_excess"] = [_p_greater(k, n, q) for k, n, q in zip(f.n_hindered, f.n_scored, f.peer_hindered_share)]
    f["flag_rate"] = f.n_flagged / f.n_sessions
    f["peer_flag_rate"], f["rho_flag"] = peer_overdispersion(f, "_grp", "n_flagged", "n_sessions")
    f["p_flag_rate"] = [_p_bb_greater(k, n, q, r) for k, n, q, r in zip(f.n_flagged, f.n_sessions, f.peer_flag_rate, f.rho_flag)]
    f["peer_resolved_share"] = (f.n_concern_resolved.sum() - f.n_concern_resolved) / (f.n_concern.sum() - f.n_concern).clip(lower=1)
    f["p_resolve"] = [_p_greater(k, n, min(max(q, 0.02), 0.98)) if n >= p.min_concern else np.nan
                      for k, n, q in zip(f.n_concern_resolved, f.n_concern, f.peer_resolved_share)]
    f["p_explore"] = [_p_greater(k, n, f.explore_baseline.iloc[0]) if n >= p.min_explore_n else np.nan
                      for k, n in zip(f.n_explore, f.n_explore_eval)]
    return f.drop(columns="_grp")


def classify_arr(log: pd.DataFrame, p: ARRParamsReal | None = None, context: bool = False) -> pd.DataFrame:
    p = p or ARRParamsReal()
    f = classroom_features(log, p, context)
    f["is_A"] = ((f.n_sessions >= p.min_sessions) & (f.p_avoid <= p.alpha)
                 & (f.none_share - f.peer_none_share >= p.avoid_min_gap)).fillna(False)
    stable = (f.n_scored < p.min_und) | (f.p_hindered_excess > p.stable_alpha)
    f["is_R"] = ((f.n_ai >= p.min_ai) & (f.p_resist <= p.alpha)
                 & (f.teacher_only_share - f.peer_teacher_only_share >= p.resist_min_gap) & stable).fillna(False)
    # Recovery = concern->good resolution beyond peers' OR heavier reflective flag logging than peers
    # (Bonferroni over the two tests). Purpose-novelty ("trial") is computed but NOT used: see 05_FIX_LOG.
    res_pos = f.resolved_share > f.peer_resolved_share
    flag_pos = f.flag_rate - f.peer_flag_rate >= p.flag_min_gap
    f["p_recover"] = np.minimum(2 * np.fmin(f.p_resolve.where(res_pos), f.p_flag_rate.where(flag_pos)), 1.0)
    veto = (f.n_concern >= p.min_concern) & (f.resolved_share < p.min_resolved_share)
    f["is_Rec"] = ((f.n_sessions >= p.min_sessions) & (f.p_recover <= p.alpha) & ~veto).fillna(False)
    nl = lambda p_: -np.log10(p_.clip(lower=1e-300)).fillna(0.0)
    margins = pd.DataFrame({"avoidance": nl(f.p_avoid), "resistance": nl(f.p_resist), "recovery": nl(f.p_recover)})
    flags = pd.DataFrame({"avoidance": f.is_A, "resistance": f.is_R, "recovery": f.is_Rec})
    margins = margins.where(flags, -np.inf)
    f["arr_primary"] = np.where(flags.any(axis=1), margins.idxmax(axis=1), "none")
    f["arr_labels"] = flags.apply(lambda r: "+".join(c for c in flags.columns if r[c]) or "none", axis=1)
    return f
