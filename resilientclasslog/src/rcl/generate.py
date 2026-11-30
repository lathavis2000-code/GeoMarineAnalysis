"""Seeded synthetic AI Class Log generator with planted ground truth.

ALL DATA IS FAKE. The generator encodes our assumptions; recovering them proves
nothing about real classrooms.
"""
from __future__ import annotations

import json
import os
from itertools import product

import numpy as np
import pandas as pd

from .schema import (AI_USERS, CELL_KEYS, DISCLAIMER, GRADES, LOG_COLUMNS, POLICIES,
                     SUBJECTS, TASKS)

BASE_TIME = {"lesson_prep": 25, "differentiation": 20, "practice_generation": 18,
             "brainstorming": 8, "feedback": 22, "assessment": 12, "foundational_skill_work": 3}
BASE_DELTA = {"lesson_prep": 0.20, "differentiation": 0.35, "practice_generation": 0.10,
              "brainstorming": 0.05, "feedback": 0.30, "assessment": -0.10,
              "foundational_skill_work": -0.35}
GRADE_TIME = {"K-2": 0.7, "3-5": 0.9, "6-8": 1.0, "9-12": 1.1}
GRADE_DELTA = {"K-2": -0.15, "3-5": -0.05, "6-8": 0.0, "9-12": 0.10}
GRADE_R = {"K-2": 0.15, "3-5": 0.35, "6-8": 0.55, "9-12": 0.65}
GRADE_U_OFF = {"K-2": 0.2, "3-5": 0.1, "6-8": -0.05, "9-12": -0.1}
SUBJ_TIME = {"math": 1.0, "ELA": 1.15, "science": 1.0, "social_studies": 1.0,
             "arts": 0.85, "SPED_inclusion": 1.1, "CTE": 0.95}
SUBJ_U_OFF = {"math": -0.1, "ELA": 0.0, "science": 0.0, "social_studies": 0.05,
              "arts": 0.15, "SPED_inclusion": -0.2, "CTE": 0.1}
SUBJ_TASK_MULT = {
    "math": {"practice_generation": 1.5, "foundational_skill_work": 1.2},
    "ELA": {"feedback": 1.5, "brainstorming": 1.3},
    "science": {"lesson_prep": 1.2},
    "social_studies": {"feedback": 1.2},
    "arts": {"brainstorming": 1.8, "foundational_skill_work": 0.7},
    "SPED_inclusion": {"differentiation": 2.0},
    "CTE": {"practice_generation": 1.3},
}
GRADE_TASK_MULT = {
    "K-2": {"foundational_skill_work": 1.8, "brainstorming": 0.5},
    "9-12": {"brainstorming": 1.4, "feedback": 1.3},
}
TASK_P0 = {"lesson_prep": .20, "differentiation": .12, "practice_generation": .15,
           "brainstorming": .10, "feedback": .13, "assessment": .12,
           "foundational_skill_work": .18}
POLICY_MULT = {"ban": 0.45, "neutral": 1.0, "mandate": 1.25}
HARM_FORCED = {  # planted bleached cells (task, subject or None, grade)
    ("foundational_skill_work", None, "K-2"), ("foundational_skill_work", None, "3-5"),
    ("foundational_skill_work", None, "6-8"),
    ("assessment", "ELA", "9-12"), ("assessment", "social_studies", "9-12"),
    ("practice_generation", "math", "3-5"),
}


def _forced_harm(task, subject, grade):
    return (task, subject, grade) in HARM_FORCED or (task, None, grade) in HARM_FORCED


def make_cell_truth(rng, null=False):
    subj_delta = {s: rng.normal(0, 0.08) for s in SUBJECTS}
    rows = []
    for t, s, g in product(TASKS, SUBJECTS, GRADES):
        if null:
            tt, td, r = 15.0, 0.0, 0.35
        else:
            tt = BASE_TIME[t] * GRADE_TIME[g] * SUBJ_TIME[s] * np.exp(rng.normal(0, 0.25))
            td = BASE_DELTA[t] + GRADE_DELTA[g] + subj_delta[s] + rng.normal(0, 0.12)
            r = float(np.clip(GRADE_R[g] * np.exp(rng.normal(0, 0.2)), 0.05, 0.95))
            if _forced_harm(t, s, g):
                td, r = -0.6, 0.9
        rows.append(dict(task_type=t, subject=s, grade_band=g, true_time=tt, true_delta=td,
                         true_student_rate=r))
    df = pd.DataFrame(rows)
    if null:
        df["true_roi"] = 0.0
    else:
        z = lambda x: (x - x.mean()) / x.std(ddof=0)
        df["true_roi"] = 0.5 * z(df.true_time) + 0.5 * z(df.true_delta)
    df["true_bleached"] = (df.true_delta <= -0.2) & (df.true_student_rate >= 0.5)
    return df


def _task_probs(subject, grade, avoid, resist):
    w = dict(TASK_P0)
    for t, m in SUBJ_TASK_MULT.get(subject, {}).items():
        w[t] *= m
    for t, m in GRADE_TASK_MULT.get(grade, {}).items():
        w[t] *= m
    if avoid:
        w["foundational_skill_work"] *= 2.0
    if resist:
        w["assessment"] *= 2.0
    v = np.array([w[t] for t in TASKS])
    return v / v.sum()


def generate(seed=0, n_classrooms=140, weeks=36, slots=2, null=False):
    """Return (logs, truth_classrooms, truth_practices)."""
    rng = np.random.default_rng(seed)
    cells = make_cell_truth(rng, null)
    cell_idx = {(r.task_type, r.subject, r.grade_band): r for r in cells.itertuples()}

    nd = max(4, n_classrooms // 10)
    districts = []
    for d in range(nd):
        testing = int(rng.integers(1, 6))
        districts.append(dict(
            district_id=f"D{d:02d}", policy=str(rng.choice(POLICIES, p=[.25, .45, .30])),
            testing=testing, prep=int(np.clip(testing + rng.integers(-1, 2), 1, 5)),
            device=int(rng.integers(1, 6))))

    strata = list(product(SUBJECTS, GRADES))
    assign = [strata[i % len(strata)] for i in range(n_classrooms)]
    rng.shuffle(assign)

    rows, truth = [], []
    log_id = 0
    for ci, (subject, grade) in enumerate(assign):
        cid = f"C{ci:03d}"
        dist = districts[int(rng.integers(nd))]
        if null:
            avoid = resist = recover = False
            theta = float(np.clip(rng.normal(0.45, 0.15), 0.02, 0.98))
        else:
            avoid, resist, recover = (bool(x) for x in rng.random(3) < 0.22)
            theta = float(np.clip(0.35 + .12 * avoid + .15 * resist + .15 * recover
                                  + rng.normal(0, 0.12), 0.02, 0.98))
        if subject == "SPED_inclusion":
            size = int(np.clip(rng.normal(10, 3), 4, 18)); iep = float(rng.uniform(0.5, 1.0))
        else:
            size = int(np.clip(rng.normal({"K-2": 22, "3-5": 25, "6-8": 28, "9-12": 27}[grade], 4), 12, 36))
            iep = float(rng.beta(1.5, 8))
        p_any_c = float(np.clip(rng.normal(0.6, 0.15), 0.1, 0.95))
        p_any_c *= POLICY_MULT[dist["policy"]] * (0.7 + 0.06 * dist["device"])
        p_any_c = float(np.clip(p_any_c, 0.02, 0.95))
        tp_probs = _task_probs(subject, grade, avoid, resist)
        p_log_base = float(np.clip(0.78 - 0.09 * (dist["testing"] - 1) - 0.05 * (dist["prep"] - 1), 0.2, 0.9))
        med_days = 5.0 if recover else 15.0
        med_days *= float(np.exp(-0.8 * (theta - 0.5)))
        episodes = []  # (week, days)
        for week in range(1, weeks + 1):
            season = (10 <= week <= 12) or (24 <= week <= 26)
            for _ in range(slots):
                if rng.random() > p_log_base * (0.7 if season else 1.0):
                    continue
                tp = int(np.clip(dist["testing"] + (1 if season else 0) + int(round(rng.normal(0, 0.4))), 1, 5))
                pdef = int(np.clip(round(dist["prep"] + rng.normal(0, 0.5)), 1, 5))
                dev = int(np.clip(round(dist["device"] + rng.normal(0, 0.3)), 1, 5))
                task = str(rng.choice(TASKS, p=tp_probs))
                cell = cell_idx[(task, subject, grade)]
                p_any = 0.08 if (task == "foundational_skill_work" and avoid) else p_any_c
                real = "none"
                if rng.random() < p_any:
                    if rng.random() < cell.true_student_rate:
                        real = "both" if rng.random() < 0.5 else "student"
                    else:
                        real = "teacher"
                rep = real
                if real != "none" and dist["policy"] == "ban" and rng.random() < 0.30:
                    rep = "none"
                mode = None
                if task == "assessment":
                    mode = "redesigned" if rng.random() < (0.85 if resist else 0.10) else "traditional"
                # effects
                if real == "none":
                    t = max(0.0, rng.normal(0, 2)); d = 0.05 if task == "foundational_skill_work" else 0.0
                elif real == "teacher":
                    t = cell.true_time * np.exp(rng.normal(0, 0.35)); d = 0.4 * cell.true_delta
                elif real == "student":
                    t = 0.3 * cell.true_time * np.exp(rng.normal(0, 0.35)); d = cell.true_delta
                else:
                    t = cell.true_time * np.exp(rng.normal(0, 0.35)); d = cell.true_delta
                if task == "assessment" and mode == "redesigned" and d < 0:
                    d = 0.0
                pen = 0.0
                for (ew, days) in episodes:
                    el = (week - ew) * 7
                    if 0 < el < days:
                        pen += 0.9 * (1 - el / days)
                pen = min(pen, 1.5)
                bad = fail = trial = False
                dtr = np.nan
                if real != "none" and rng.random() < 0.10 * (1.3 - theta):
                    bad = True
                    days = float(np.exp(rng.normal(np.log(med_days), 0.4)))
                    episodes.append((week, days))
                    fail = bool(rng.random() < (0.85 if recover else 0.25))
                    dtr = float(round(days)) if rng.random() < 0.8 else np.nan
                    pen += 1.0
                if rep != "none":
                    trial = bool(rng.random() < (0.35 if recover else 0.06))
                u_star = (2.2 + 2.0 * theta + GRADE_U_OFF[grade] + SUBJ_U_OFF[subject] - 0.5 * iep
                          + 1.5 * d - 0.35 * (0.5 * (tp + pdef) - 3) * (1.2 - theta) - pen
                          + rng.normal(0, 0.55))
                u = int(np.clip(round(u_star), 1, 5))
                uc = int(np.clip(round(2 * d + rng.normal(0, 0.6) - min(pen, 1.0)), -2, 2))
                tmin = float(np.clip(round(t), 0, 120))
                if rng.random() < 0.04 + 0.02 * (tp - 1): u = np.nan
                if rng.random() < 0.06 + 0.02 * (tp - 1): uc = np.nan
                if rng.random() < 0.04 + 0.01 * (tp - 1): tmin = np.nan
                log_id += 1
                rows.append(dict(
                    log_id=log_id, classroom_id=cid, district_id=dist["district_id"], week=week,
                    grade_band=grade, subject=subject, class_size=size, iep_share=round(iep, 3),
                    ai_user=rep, task_type=task, time_saved_min=tmin, understanding=u,
                    understanding_change=uc, district_policy=dist["policy"], testing_pressure=tp,
                    prep_deficit=pdef, device_access=dev, assessment_mode=mode, bad_episode=bad,
                    failure_logged=fail, days_to_recover=dtr, new_workflow_trial=trial,
                    data_origin="SYNTHETIC"))
        truth.append(dict(classroom_id=cid, district_id=dist["district_id"], subject=subject,
                          grade_band=grade, district_policy=dist["policy"], avoid=avoid,
                          resist=resist, recover=recover, theta=theta))
    logs = pd.DataFrame(rows, columns=LOG_COLUMNS)
    return logs, pd.DataFrame(truth), cells


def write_dataset(out_dir, seed, null=False, **kw):
    logs, tc, tp = generate(seed=seed, null=null, **kw)
    os.makedirs(out_dir, exist_ok=True)
    logs.to_csv(os.path.join(out_dir, "ai_class_log.csv"), index=False)
    tc.to_csv(os.path.join(out_dir, "truth_classrooms.csv"), index=False)
    tp.to_csv(os.path.join(out_dir, "truth_practices.csv"), index=False)
    meta = dict(kw)
    meta.update(seed=seed, null=null, n_rows=len(logs), n_classrooms=int(tc.shape[0]),
                disclaimer=DISCLAIMER)
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return logs, tc, tp
