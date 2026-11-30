"""Seeded SYNTHETIC generator that emits the REAL AI Class Log CSV format (v2).

ALL DATA IS FAKE. The generator encodes our assumptions; recovering them proves
nothing about real classrooms. Class names carry a "SYNTH" prefix so even the
bare CSV is self-labelled (the real format has no origin column).

Outputs per dataset directory:
  ai_class_log.csv                    exact real header, grades 6-8 / 9-12 only
  ai_class_log_context_PROPOSED.csv   ctx_* columns (PROPOSED app additions, joined by class)
  truth_classrooms.csv, truth_practices.csv, meta.json   ground truth (evaluate only)
  synthetic_k5_extension_log.csv      only if n_k5 > 0: K-2/3-5 rows, clearly labelled extension
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from itertools import product

import numpy as np
import pandas as pd

from .ingest import REAL_COLUMNS, SUBJECTS_REAL, S_CODES, T_CODES, MINUTES
from .schema import DISCLAIMER

GRADES_V2 = ["6-8", "9-12"]
# purposes used for practice cells ("other" is logged but not a cell)
T_CELL = [c for c in T_CODES if c != "other"]
S_CELL = [c for c in S_CODES if c != "other"]
START = date(2025, 9, 1)

T_TIME = {"plan": 25, "materials": 22, "differentiate": 20, "feedback": 22, "grading": 18,
          "comms": 8, "admin": 10, "learning": 6}
T_W = {"plan": .45, "materials": .40, "differentiate": .20, "feedback": .20, "grading": .20,
       "comms": .10, "admin": .10, "learning": .10}
S_DELTA = {"explain": .30, "steps": -.05, "study": .25, "proofread": .15, "brainstorm": .05,
           "feedback": .30, "draft": -.15, "copied": -.45, "translate": .10}
S_W = {"explain": .30, "steps": .22, "study": .20, "proofread": .18, "brainstorm": .15,
       "feedback": .10, "draft": .12, "copied": .08, "translate": .05}
SUBJ_TIME = {"ELA": 1.15, "Math": 1.0, "Science": 1.0, "Social studies": 1.0, "World languages": 1.0,
             "Arts": 0.85, "CTE": 0.95, "Special ed": 1.1, "Other": 1.0}
SUBJ_U_OFF = {"ELA": 0.0, "Math": -0.1, "Science": 0.0, "Social studies": 0.05, "World languages": 0.0,
              "Arts": 0.15, "CTE": 0.1, "Special ed": -0.2, "Other": 0.0}
GRADE_TIME = {"6-8": 1.0, "9-12": 1.1, "K-2": 0.7, "3-5": 0.9}
GRADE_DELTA = {"6-8": 0.0, "9-12": 0.10, "K-2": -0.15, "3-5": -0.05}
GRADE_R = {"6-8": 0.55, "9-12": 0.65, "K-2": 0.15, "3-5": 0.35}
GRADE_U_OFF = {"6-8": -0.05, "9-12": -0.1, "K-2": 0.2, "3-5": 0.1}
POLICY_MULT = {"ban": 0.45, "neutral": 1.0, "mandate": 1.25}
POLICIES = ["ban", "neutral", "mandate"]
BLEACH_Q = 0.30     # truth: bleached = student cell with true_delta <= -0.2 and true_use >= this
# planted harmful student-purpose cells: (code, subject or None, grade)
HARM_FORCED = ({("copied", None, "6-8")} |
               {("draft", s, "9-12") for s in ("ELA", "Social studies", "World languages")} |
               {("steps", s, "6-8") for s in ("Math", "Science")} | {("translate", "World languages", "6-8")})


def _forced(code, subject, grade):
    return (code, subject, grade) in HARM_FORCED or (code, None, grade) in HARM_FORCED


def make_cell_truth(rng, null=False):
    """Truth per (side, purpose, subject, grade). Teacher cells: true_time only; student cells:
    true_delta + true_use only. ROI is scored per cell on the one axis the log can observe."""
    subj_delta = {s: rng.normal(0, 0.08) for s in SUBJECTS_REAL}
    rows = []
    for side, codes in (("t", T_CELL), ("s", S_CELL)):
        for code, subj, g in product(codes, SUBJECTS_REAL, GRADES_V2):
            tt = td = np.nan
            if side == "t":
                tt = 15.0 if null else T_TIME[code] * GRADE_TIME[g] * SUBJ_TIME[subj] * np.exp(rng.normal(0, .25))
                use = float(np.clip(T_W[code] * np.exp(rng.normal(0, .2)) * (2.0 if (subj == "Special ed" and code == "differentiate") else 1.0), .03, .9))
            else:
                if null:
                    td, use = 0.0, S_W[code]
                else:
                    td = S_DELTA[code] + GRADE_DELTA[g] + subj_delta[subj] + rng.normal(0, 0.12)
                    use = S_W[code] * (3.0 if (code == "translate" and subj == "World languages") else 1.0)
                    use = float(np.clip(use * np.exp(rng.normal(0, .25)), .03, .9))
                    if _forced(code, subj, g):
                        td, use = -0.6, 0.55
            rows.append(dict(side=side, purpose=f"{side}:{code}", subject=subj, grade_band=g,
                             true_time=tt, true_delta=td, true_use=use))
    df = pd.DataFrame(rows)
    z = lambda x: (x - x.mean()) / x.std(ddof=0)
    df["true_roi"] = 0.0
    if not null:
        mt, ms = df.side == "t", df.side == "s"
        df.loc[mt, "true_roi"] = 0.5 * z(df.loc[mt, "true_time"])
        df.loc[ms, "true_roi"] = 0.5 * z(df.loc[ms, "true_delta"])
    df["true_bleached"] = (df.side == "s") & (df.true_delta <= -0.2) & (df.true_use >= BLEACH_Q)
    return df


def _draw_codes(rng, cell_use, mult, extra_p, pool, seen=frozenset(), prefix=""):
    """Independent Bernoulli per purpose (habit-weighted); at least one; optional exploration."""
    codes = [c for c in pool if rng.random() < min(0.95, cell_use[c] * mult[c])]
    if not codes:
        w = np.array([cell_use[c] * mult[c] for c in pool]); w = w / w.sum()
        codes = [str(rng.choice(pool, p=w))]
    if rng.random() < extra_p:          # exploration: try a purpose outside the habitual repertoire
        fresh = [c for c in pool if prefix + c not in seen and c not in codes]
        cand = fresh or [c for c in pool if c not in codes]
        if cand:
            codes.append(str(rng.choice(cand)))
    if rng.random() < 0.02:
        codes.append("other")
    return codes


def _bucket(x):
    return int(min(MINUTES, key=lambda m: abs(m - x)))


def generate(seed=0, n_classrooms=144, weeks=36, slots=5, null=False, n_k5=0):
    """Return (log_df[REAL_COLUMNS], context_df, truth_classrooms, truth_practices, k5_log_df|None, k5_truth|None)."""
    rng = np.random.default_rng(seed)
    cells = make_cell_truth(rng, null)
    cidx = {(r.purpose, r.subject, r.grade_band): r for r in cells.itertuples()}

    nd = max(4, n_classrooms // 10)
    districts = []
    for d in range(nd):
        testing = int(rng.integers(1, 6))
        districts.append(dict(policy=str(rng.choice(POLICIES, p=[.25, .45, .30])), testing=testing,
                              prep=int(np.clip(testing + rng.integers(-1, 2), 1, 5)),
                              device=int(rng.integers(1, 6))))
    strata = list(product(SUBJECTS_REAL, GRADES_V2))
    assign = [strata[i % len(strata)] for i in range(n_classrooms)]
    rng.shuffle(assign)
    k5 = [(SUBJECTS_REAL[i % len(SUBJECTS_REAL)], ["K-2", "3-5"][i % 2]) for i in range(n_k5)]
    all_assign = [(s, g, False) for s, g in assign] + [(s, g, True) for s, g in k5]

    log_rows, k5_rows, ctx_rows, truth = [], [], [], []
    for ci, (subject, grade, is_k5) in enumerate(all_assign):
        name = (f"SYNTH-K5 C{ci:03d} {subject}" if is_k5 else f"SYNTH C{ci:03d} {subject}")[:40]
        dist = districts[int(rng.integers(nd))]
        if null:
            avoid = resist = recover = False
            theta = float(np.clip(rng.normal(0.45, 0.15), 0.02, 0.98))
        else:
            avoid, resist, recover = (bool(x) for x in rng.random(3) < 0.22)
            theta = float(np.clip(0.35 + .12 * avoid + .15 * resist + .15 * recover + rng.normal(0, .12), .02, .98))
        if subject == "Special ed":
            size = int(np.clip(rng.normal(10, 3), 4, 18)); iep = float(rng.uniform(.5, 1.0))
        else:
            size = int(np.clip(rng.normal(27, 4), 12, 36)); iep = float(rng.beta(1.5, 8))
        ctx_rows.append(dict(**{"class": name}, ctx_class_size=size, ctx_iep_share=round(iep, 3),
                             ctx_district_policy=dist["policy"], ctx_testing_pressure=dist["testing"],
                             ctx_prep_deficit=dist["prep"], ctx_device_access=dist["device"]))
        truth.append({"class": name, "subject": subject, "grade_band": grade,
                      "district_policy": dist["policy"], "avoid": avoid, "resist": resist,
                      "recover": recover, "theta": theta, "is_k5_extension": is_k5})
        g_cell = "6-8" if is_k5 else grade        # extension classes borrow 6-8 cell truth
        r_ctx = float(np.clip(GRADE_R[grade] * np.exp(rng.normal(0, .2)), .05, .95)) * (0.35 if resist else 1.0)
        p_any_c = float(np.clip(rng.normal(.6, .15), .1, .95)) * POLICY_MULT[dist["policy"]] * (0.7 + 0.06 * dist["device"])
        p_any_c = float(np.clip(p_any_c, .02, .95))
        t_use = {c: cidx[(f"t:{c}", subject, g_cell)].true_use for c in T_CELL}
        s_use = {c: cidx[(f"s:{c}", subject, g_cell)].true_use for c in S_CELL}
        t_mult = {c: float(np.exp(rng.normal(0, .5))) for c in T_CELL}      # classroom habits
        s_mult = {c: float(np.exp(rng.normal(0, .5))) for c in S_CELL}
        p_trial = 0.50 if recover else 0.06
        p_log_base = float(np.clip(.78 - .09 * (dist["testing"] - 1) - .05 * (dist["prep"] - 1), .2, .9))
        med_days = (5.0 if recover else 15.0) * float(np.exp(-0.8 * (theta - 0.5)))
        episodes, pending_good = [], []       # (date, days) ; resolution dates
        recent = []                            # token sets of the last AI sessions (for planted exploration)
        block_left = 0                         # remaining weeks of a planted AI-free block (avoiders)
        for week in range(1, weeks + 1):
            season = (10 <= week <= 12) or (24 <= week <= 26)
            if avoid and block_left <= 0 and rng.random() < 0.30:
                block_left = int(rng.integers(1, 4))          # AI-free unit of 1-3 weeks (refugium)
            in_block = block_left > 0
            block_left -= 1
            days_sel = sorted(rng.choice(5, size=slots, replace=False))
            for off in days_sel:
                if rng.random() > p_log_base * (0.7 if season else 1.0):
                    continue
                dt = START + timedelta(days=7 * (week - 1) + int(off))
                tp = int(np.clip(dist["testing"] + (1 if season else 0) + int(round(rng.normal(0, .4))), 1, 5))
                pdef = int(np.clip(round(dist["prep"] + rng.normal(0, .5)), 1, 5))
                free_block = avoid and in_block
                real = "none"
                if rng.random() < (0.03 if free_block else p_any_c):
                    if rng.random() < r_ctx:
                        real = "both" if rng.random() < .5 else "students"
                    else:
                        real = "teacher"
                tcs = scs = []
                if real in ("teacher", "both"):
                    seen = frozenset().union(*recent[-12:]) if recent else frozenset()
                    tcs = _draw_codes(rng, t_use, t_mult, p_trial, T_CELL, seen, "t:")
                if real in ("students", "both"):
                    seen = frozenset().union(*recent[-12:]) if recent else frozenset()
                    scs = _draw_codes(rng, s_use, s_mult, p_trial, S_CELL, seen, "s:")
                if real != "none":
                    recent.append(frozenset([f"t:{c}" for c in tcs if c != "other"] + [f"s:{c}" for c in scs if c != "other"]))
                pen = sum(0.9 * (1 - (dt - ed).days / days) for ed, days in episodes if 0 < (dt - ed).days < days)
                pen = min(pen, 1.5)
                bad = False
                if real != "none" and rng.random() < 0.10 * (1.3 - theta):
                    bad = True
                    days = float(np.exp(rng.normal(np.log(med_days), .4)))
                    episodes.append((dt, days))
                    pending_good.append(dt + timedelta(days=int(round(days))))
                    pen += 1.0
                # minutes saved (teacher side only), unanswered sometimes
                mins = ""
                if real in ("teacher", "both"):
                    tt = np.mean([cidx[(f"t:{c}", subject, g_cell)].true_time for c in tcs if c != "other"] or [10.0])
                    if rng.random() >= .04 + .01 * (tp - 1):
                        mins = str(_bucket(tt * np.exp(rng.normal(0, .35))))
                # understanding impression (students/both only)
                und = ""
                if real in ("students", "both"):
                    ds = [cidx[(f"s:{c}", subject, g_cell)].true_delta for c in scs if c != "other"] or [0.0]
                    d = float(0.5 * np.mean(ds) + 0.5 * np.min(ds))
                    if resist and d < 0:
                        d = 0.0            # planted resistance: learning holds with student AI
                    z = (2.0 * (theta - 0.45) + GRADE_U_OFF[grade] + SUBJ_U_OFF[subject] - 0.5 * (iep - .15)
                         + 1.5 * d - .35 * (.5 * (tp + pdef) - 3) * (1.2 - theta) - pen + rng.normal(0, .55) + 0.35)
                    und = "helped" if z > .35 else ("hindered" if z < -.35 else "same")
                    u = rng.random()
                    if u < .10 + .01 * (tp - 1):
                        und = "unsure"
                    elif u < .14 + .02 * (tp - 1):
                        und = ""
                # flags
                flag = "none"
                if bad and rng.random() < (0.85 if recover else 0.25):
                    flag = "concern"
                resolved = [p for p in pending_good if p <= dt]
                if resolved and flag == "none":
                    pending_good = [p for p in pending_good if p > dt]
                    if rng.random() < (0.8 if recover else 0.25):
                        flag = "good"
                if flag == "none":
                    r = rng.random()
                    flag = "concern" if r < .02 else ("good" if r < (.10 if recover else .06) else "none")
                note = ""
                if flag != "none" and rng.random() < .4:
                    note = ("synthetic note: tool output wrong, retried" if flag == "concern"
                            else "synthetic note: new prompt worked")
                # misreporting confounder: ban districts log 30% of real AI use as none
                rep = real
                if real != "none" and dist["policy"] == "ban" and rng.random() < .30:
                    rep, tcs, scs, mins, und = "none", [], [], "", ""
                row = {"date": dt.isoformat(), "class": name, "grades": grade, "subject": subject,
                       "ai_use": rep, "teacher_purposes": "|".join(tcs), "student_purposes": "|".join(scs),
                       "teacher_minutes_saved": mins, "student_understanding": und, "flag": flag, "note": note}
                (k5_rows if is_k5 else log_rows).append(row)
    tc = pd.DataFrame(truth)
    log = pd.DataFrame(log_rows, columns=REAL_COLUMNS)
    k5log = pd.DataFrame(k5_rows, columns=REAL_COLUMNS) if n_k5 else None
    ctx = pd.DataFrame(ctx_rows)
    ctx_main = ctx[~ctx["class"].str.startswith("SYNTH-K5")].reset_index(drop=True)
    tc_main = tc[~tc.is_k5_extension].drop(columns="is_k5_extension").reset_index(drop=True)
    return log, ctx_main, tc_main, cells, k5log, (tc[tc.is_k5_extension].reset_index(drop=True) if n_k5 else None)


def write_dataset(out_dir, seed, null=False, **kw):
    log, ctx, tc, tp, k5log, k5tc = generate(seed=seed, null=null, **kw)
    os.makedirs(out_dir, exist_ok=True)
    log.to_csv(os.path.join(out_dir, "ai_class_log.csv"), index=False, lineterminator="\n")
    ctx.to_csv(os.path.join(out_dir, "ai_class_log_context_PROPOSED.csv"), index=False)
    tc.to_csv(os.path.join(out_dir, "truth_classrooms.csv"), index=False)
    tp.to_csv(os.path.join(out_dir, "truth_practices.csv"), index=False)
    if k5log is not None:
        k5log.to_csv(os.path.join(out_dir, "synthetic_k5_extension_log.csv"), index=False, lineterminator="\n")
        k5tc.to_csv(os.path.join(out_dir, "synthetic_k5_extension_truth.csv"), index=False)
    meta = dict(kw); meta.update(seed=seed, null=null, n_rows=len(log), n_classrooms=int(tc.shape[0]),
                                 generator="synth v2 (real AI Class Log format)", disclaimer=DISCLAIMER,
                                 context_file_status="PROPOSED app additions; not collected by the real app")
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)
    return log, ctx, tc, tp
