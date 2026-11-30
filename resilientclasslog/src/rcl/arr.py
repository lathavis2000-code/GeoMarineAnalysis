"""ARR (Avoidance / Resistance / Recovery) classification of classrooms.

SYNTHETIC DATA research prototype; rules are assumptions, not validated.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd

from .schema import STUDENT_AI

FOUND = "foundational_skill_work"


@dataclass
class ARRParams:
    min_foundational: int = 4
    avoid_min_aifree: float = 0.70
    avoid_min_contrast: float = 0.30
    exclude_ban: bool = True
    consistency_minutes: float = 10.0
    min_assess: int = 4
    resist_min_redesign: float = 0.60
    resist_hold_tol: float = 0.30
    min_student_ai_for_hold: int = 5
    rec_min_episodes: int = 1
    rec_min_log_rate: float = 0.60
    rec_min_trial_rate: float = 0.20
    rec_max_median_days: float = 10.0

    def as_dict(self):
        return asdict(self)


def classroom_features(logs: pd.DataFrame, p: ARRParams | None = None) -> pd.DataFrame:
    p = p or ARRParams()
    rows = []
    for cid, g in logs.groupby("classroom_id", sort=True):
        policy = g["district_policy"].iloc[0]
        found = g[g.task_type == FOUND]
        other = g[g.task_type != FOUND]
        n_f = len(found)
        if n_f:
            consistent = ~(found.time_saved_min >= p.consistency_minutes)
            a_score = float(((found.ai_user == "none") & consistent).mean())
        else:
            a_score = np.nan
        none_else = float((other.ai_user == "none").mean()) if len(other) else np.nan
        contrast = a_score - none_else if n_f and len(other) else np.nan

        ass = g[g.task_type == "assessment"]
        n_a = len(ass)
        redesign = float((ass.assessment_mode == "redesigned").mean()) if n_a else np.nan
        stu = g[g.ai_user.isin(STUDENT_AI)].understanding.dropna()
        oth = g[~g.ai_user.isin(STUDENT_AI)].understanding.dropna()
        gap = float(stu.mean() - oth.mean()) if len(stu) >= p.min_student_ai_for_hold and len(oth) else np.nan

        eps = g[g.bad_episode.astype(bool)]
        n_ep = len(eps)
        log_rate = float(eps.failure_logged.astype(bool).mean()) if n_ep else np.nan
        med_days = float(eps.days_to_recover.dropna().median()) if eps.days_to_recover.notna().any() else np.nan
        ai_rep = g[g.ai_user != "none"]
        trial_rate = float(ai_rep.new_workflow_trial.astype(bool).mean()) if len(ai_rep) else np.nan
        teacher_share = float((ai_rep.ai_user == "teacher").mean()) if len(ai_rep) else np.nan
        rows.append(dict(classroom_id=cid, policy=policy, n_entries=len(g), n_foundational=n_f,
                         A_score=a_score, none_elsewhere=none_else, A_contrast=contrast,
                         n_assessment=n_a, redesign_share=redesign, hold_gap=gap,
                         n_episodes=n_ep, failure_log_rate=log_rate, median_days=med_days,
                         trial_rate=trial_rate, teacher_prep_share=teacher_share))
    return pd.DataFrame(rows)


def classify_arr(logs: pd.DataFrame, p: ARRParams | None = None) -> pd.DataFrame:
    p = p or ARRParams()
    f = classroom_features(logs, p)
    is_a = ((f.n_foundational >= p.min_foundational) & (f.A_score >= p.avoid_min_aifree)
            & (f.A_contrast >= p.avoid_min_contrast))
    if p.exclude_ban:
        is_a &= f.policy != "ban"
    holds = f.hold_gap.isna() | (f.hold_gap >= -p.resist_hold_tol)
    is_r = (f.n_assessment >= p.min_assess) & (f.redesign_share >= p.resist_min_redesign) & holds
    days_ok = f.median_days.isna() | (f.median_days <= p.rec_max_median_days)
    is_rec = ((f.n_episodes >= p.rec_min_episodes) & (f.failure_log_rate >= p.rec_min_log_rate)
              & (f.trial_rate >= p.rec_min_trial_rate) & days_ok)
    f["is_A"], f["is_R"], f["is_Rec"] = is_a.fillna(False), is_r.fillna(False), is_rec.fillna(False)
    margins = pd.DataFrame({
        "avoidance": f.A_score / p.avoid_min_aifree,
        "resistance": f.redesign_share / p.resist_min_redesign,
        "recovery": f.trial_rate / p.rec_min_trial_rate}).fillna(0.0)
    flags = pd.DataFrame({"avoidance": f.is_A, "resistance": f.is_R, "recovery": f.is_Rec})
    margins = margins.where(flags, -np.inf)
    f["arr_primary"] = np.where(flags.any(axis=1), margins.idxmax(axis=1), "none")
    f["arr_labels"] = flags.apply(lambda r: "+".join(c for c in flags.columns if r[c]) or "none", axis=1)
    return f
