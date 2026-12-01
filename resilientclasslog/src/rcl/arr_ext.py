"""ARR classification that uses the v2-app EXTENDED fields (v3 experiment; SYNTHETIC prototype).

Rules are frozen in docs/10_PREREGISTRATION_V3.md section 6. They are NEW; `arr_real.py` and its
thresholds are untouched and its machinery (beta-binomial peer test, none-run permutation test,
concern->good resolution test) is reused. Everything here is conditional on how teachers actually use
the chips, which is ASSUMED in the generator (docs/10 section 4).

- Avoidance: tagged share (chip ai_free_by_design) of the class's AI-free sessions vs peers, combined
  with the existing none-run permutation test (Bonferroni over the two).
- Resistance: redesigned-assessment share of sessions (assessment_mode=redesigned or chip) vs peers, or the
  existing teacher-only share test (Bonferroni over the two); outcomes stable over ALL scored AI sessions.
- Recovery: Bonferroni over four tests: tried_new_workflow rate, concern_resolved=yes share,
  tool_problem->recovery sequences, existing concern->good resolution; vetoed by unresolved concerns.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

from . import arr_real as ar
from .arr_real import ARRParamsReal, _p_bb_greater, _p_greater, peer_overdispersion


@dataclass
class ARRParamsExt:
    base: ARRParamsReal = None
    alpha: float = 0.05
    share_floor: float = 0.01        # floor on the peer rate (a zero peer rate would make any tick significant)
    free_min_tags: int = 3
    free_min_gap: float = 0.10
    red_min_events: int = 3
    red_min_gap: float = 0.03
    trial_min_events: int = 3
    trial_min_gap: float = 0.05
    cr_min_answers: int = 2
    tool_min_events: int = 2
    tool_window: int = 4
    veto_min_answers: int = 3
    n_tests_recover: int = 4

    def __post_init__(self):
        self.base = self.base or ARRParamsReal()

    def as_dict(self):
        d = asdict(self)
        return d


def _seq_features(g: pd.DataFrame, window: int):
    """tool_problem sequences: (n_problem, n_problem_followed_by_recovery within `window` later sessions)."""
    flag, cr, tp = g.flag.to_numpy(), g.concern_resolved.to_numpy(), g.tool_problem.to_numpy()
    n = len(g)
    n_p = n_r = 0
    for i in range(n):
        if tp[i] == "yes":
            n_p += 1
            nxt = range(i + 1, min(n, i + 1 + window))
            n_r += int(any(flag[j] == "good" or cr[j] == "yes" for j in nxt))
    return n_p, n_r


def classroom_features_ext(log: pd.DataFrame, p: ARRParamsExt | None = None, context: bool = False) -> pd.DataFrame:
    p = p or ARRParamsExt()
    f = ar.classroom_features(log, p.base, context)            # existing features and tests (on the extended log)
    rows = []
    for cid, g in log.groupby("classroom_id", sort=True):
        tags = g.arr_tags
        none = g.ai_use == "none"
        ai = ~none
        n_tp, n_tp_res = _seq_features(g, p.tool_window)
        cr = g.concern_resolved
        rows.append(dict(classroom_id=cid,
                         n_free_tag=int((none & tags.map(lambda t: "ai_free_by_design" in t)).sum()),
                         n_red=int(((g.assessment_mode == "redesigned") | tags.map(lambda t: "redesigned_assessment" in t)).sum()),
                         n_trial=int((ai & tags.map(lambda t: "tried_new_workflow" in t)).sum()),
                         n_cr_ans=int(cr.isin(["yes", "no"]).sum()), n_cr_yes=int((cr == "yes").sum()),
                         n_cr_no=int((cr == "no").sum()), n_tool=n_tp, n_tool_res=n_tp_res))
    e = pd.DataFrame(rows)
    f = f.merge(e, on="classroom_id", how="left")
    f["_grp"] = (f[["grade_band", "policy"]].astype(str).agg("|".join, axis=1) if context else f["grade_band"].astype(str))
    fl = p.share_floor
    # ---- avoidance ----
    f["free_tag_share"] = f.n_free_tag / f.n_none.where(f.n_none > 0)
    m, rho = peer_overdispersion(f, "_grp", "n_free_tag", "n_none")
    f["peer_free_tag_share"], f["rho_free"] = m.clip(lower=fl), rho
    f["p_tag"] = [_p_bb_greater(k, n, q, r) if (k >= p.free_min_tags and n > 0 and k / n - q >= p.free_min_gap) else np.nan
                  for k, n, q, r in zip(f.n_free_tag, f.n_none, f.peer_free_tag_share, f.rho_free)]
    # ---- resistance ----
    f["red_share"] = f.n_red / f.n_sessions
    m, rho = peer_overdispersion(f, "_grp", "n_red", "n_sessions")
    f["peer_red_share"], f["rho_red"] = m.clip(lower=fl), rho
    f["p_red"] = [_p_bb_greater(k, n, q, r) if (k >= p.red_min_events and k / n - q >= p.red_min_gap) else np.nan
                  for k, n, q, r in zip(f.n_red, f.n_sessions, f.peer_red_share, f.rho_red)]
    to_ok = (f.n_ai >= p.base.min_ai) & (f.teacher_only_share - f.peer_teacher_only_share >= p.base.resist_min_gap)
    f["p_teacher_only"] = f.p_resist.where(to_ok)
    # ---- recovery ----
    f["trial_rate"] = f.n_trial / f.n_ai.where(f.n_ai > 0)
    m, rho = peer_overdispersion(f, "_grp", "n_trial", "n_ai")
    f["peer_trial_rate"], f["rho_trial"] = m.clip(lower=fl), rho
    f["p_trial"] = [_p_bb_greater(k, n, q, r) if (n > 0 and k >= p.trial_min_events and k / n - q >= p.trial_min_gap) else np.nan
                    for k, n, q, r in zip(f.n_trial, f.n_ai, f.peer_trial_rate, f.rho_trial)]
    tot_y, tot_a = f.n_cr_yes.sum(), f.n_cr_ans.sum()
    f["peer_cr_yes"] = ((tot_y - f.n_cr_yes) / (tot_a - f.n_cr_ans).clip(lower=1)).clip(0.02, 0.98)
    f["p_cr_yes"] = [_p_greater(k, n, q) if (n >= p.cr_min_answers and k / n > q) else np.nan
                     for k, n, q in zip(f.n_cr_yes, f.n_cr_ans, f.peer_cr_yes)]
    tot_r, tot_t = f.n_tool_res.sum(), f.n_tool.sum()
    f["peer_tool_res"] = ((tot_r - f.n_tool_res) / (tot_t - f.n_tool).clip(lower=1)).clip(0.02, 0.98)
    f["p_tool_seq"] = [_p_greater(k, n, q) if (n >= p.tool_min_events and k / n > q) else np.nan
                       for k, n, q in zip(f.n_tool_res, f.n_tool, f.peer_tool_res)]
    pos_res = f.resolved_share > f.peer_resolved_share
    f["p_resolve_seq"] = f.p_resolve.where(pos_res)
    return f.drop(columns="_grp")


def classify_arr_ext(log: pd.DataFrame, p: ARRParamsExt | None = None, context: bool = False) -> pd.DataFrame:
    p = p or ARRParamsExt()
    b = p.base
    f = classroom_features_ext(log, p, context)
    # Avoidance: tag test (new) + none-run test (existing); Bonferroni over the two
    pa = f[["p_tag", "p_avoid_runs"]].min(axis=1, skipna=True)
    f["p_avoid"] = np.minimum(2 * pa, 1.0)
    f["is_A"] = ((f.n_sessions >= b.min_sessions) & (f.p_avoid <= p.alpha)
                 & (f.none_share - f.peer_none_share >= b.avoid_min_gap)).fillna(False)
    # Resistance: redesigned-assessment test (new) or teacher-only test (existing); outcomes stable
    pr_ = f[["p_red", "p_teacher_only"]].min(axis=1, skipna=True)
    f["p_resist"] = np.minimum(2 * pr_, 1.0)
    stable = (f.n_scored < b.min_und) | (f.p_hindered_excess > b.stable_alpha)
    f["is_R"] = ((f.p_resist <= p.alpha) & stable).fillna(False)
    # Recovery: Bonferroni over four tests
    pm = f[["p_trial", "p_cr_yes", "p_tool_seq", "p_resolve_seq"]].min(axis=1, skipna=True)
    f["p_recover"] = np.minimum(p.n_tests_recover * pm, 1.0)
    veto_old = (f.n_concern >= b.min_concern) & (f.resolved_share < b.min_resolved_share)
    veto_new = (f.n_cr_ans >= p.veto_min_answers) & (f.n_cr_no > f.n_cr_yes)
    f["is_Rec"] = ((f.n_sessions >= b.min_sessions) & (f.p_recover <= p.alpha) & ~veto_old & ~veto_new).fillna(False)
    nl = lambda p_: -np.log10(p_.clip(lower=1e-300)).fillna(0.0)
    margins = pd.DataFrame({"avoidance": nl(f.p_avoid), "resistance": nl(f.p_resist), "recovery": nl(f.p_recover)})
    flags = pd.DataFrame({"avoidance": f.is_A, "resistance": f.is_R, "recovery": f.is_Rec})
    margins = margins.where(flags, -np.inf)
    f["arr_primary"] = np.where(flags.any(axis=1), margins.idxmax(axis=1), "none")
    f["arr_labels"] = flags.apply(lambda r: "+".join(c for c in flags.columns if r[c]) or "none", axis=1)
    return f
