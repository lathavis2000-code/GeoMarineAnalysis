"""Seeded SYNTHETIC generator for the v2-app EXTENDED export (v3 experiment, docs/10_PREREGISTRATION_V3.md).

ALL DATA IS FAKE. The latent world is generated once per seed (`generate_world`); a separate, seeded
REPORTING layer (`report_extended`) decides what a teacher would tick/answer. That reporting model is an
ASSUMPTION (docs/10 section 4): the results are conditional on it. `synth.py` is not touched; seeds
3101-3105 stay byte-identical.

Two views of the same world:
  core view      the v2 app's core 11-column export (first session per class+date; minutes only with
                 teacher use; understanding only with student use) -> the existing pipeline
  extended view  11 + 7 columns, all sessions, minutes and understanding for every AI session
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from itertools import product

import numpy as np
import pandas as pd

from .ingest import EXT_COLUMNS, MINUTES, REAL_COLUMNS, SUBJECTS_REAL
from .schema import DISCLAIMER
from . import synth as S

SCHEMA_VERSION = "v2-proposed-1"
CHIPS = ("ai_free_by_design", "redesigned_assessment", "tried_new_workflow")
TASKS = ("lesson_prep", "differentiation", "practice", "brainstorming", "feedback", "assessment",
         "foundational_work")

GRID_RATES = (0.2, 0.5, 0.8)
GRID_WRONG = (0.0, 0.10, 0.20)
PRIMARY = (0.5, 0.10)
ABLATION = (0.0, 0.0)
GRID = [(r, w) for r in GRID_RATES for w in GRID_WRONG] + [ABLATION]
EVAL_SEEDS = [4101, 4102, 4103, 4104, 4105]
EVAL_NULL = 4199
DEV_SEEDS = [9101, 9102, 9103]
DEV_NULL = 9199

# fixed world assumptions (docs/10 section 4)
P_SECOND, P_THIRD = 0.20, 0.04          # extra same-day sessions per logged slot
BG_FREE = 0.04                           # by-design AI-free share among non-block none sessions
P_ASSESS = 0.12
P_REDESIGN = {True: 0.80, False: 0.10}   # P(assessment is redesigned | resistor?)
P_TOOL_EVENT, P_TOOL_BG = 0.75, 0.02
P_RES_RANDOM_GOOD = 0.35                 # a "good" flag not tied to a bad episode still says "resolved"
TASK_W = {"none": [.10, .05, .20, .05, .05, .15, .40], "teacher": [.35, .20, .05, .05, .15, .12, .08],
          "students": [.03, .03, .30, .20, .20, .12, .12], "both": [.20, .10, .20, .10, .15, .12, .13]}
# recording (missingness) probabilities, not part of the grid
P_TASK_REC, P_MODE_REC, P_CR_ANS, P_TP_NO = 0.85, 0.85, 0.80, 0.50
# assumed small effects for the axes the 11-column CSV could not see
S_TIME = {"explain": 6, "steps": 5, "study": 5, "proofread": 6, "brainstorm": 3, "feedback": 8,
          "draft": 2, "copied": 1, "translate": 5}
T_DELTA = {"plan": .05, "materials": .05, "differentiate": .15, "feedback": .15, "grading": .10,
           "comms": 0.0, "admin": 0.0, "learning": .05}
N_REP = 18                                # uniforms per session in the reporting layer


def cell_tag(rate, wrong):
    return f"ext_r{int(round(rate * 100)):02d}_w{int(round(wrong * 100)):02d}"


def make_cell_truth_ext(rng, null=False):
    """Both-axis cell truth. Starts from the v2 truth (same columns) and fills the axis v2 could not
    observe: a (small) time effect for student cells and an understanding effect for teacher cells."""
    df = S.make_cell_truth(rng, null)
    single = df[["true_roi"]].rename(columns={"true_roi": "true_roi_singleaxis"})
    r2 = np.random.default_rng(int(rng.integers(1 << 31)))
    for i in df.index:
        side, code = df.at[i, "purpose"].split(":")
        subj, g = df.at[i, "subject"], df.at[i, "grade_band"]
        if side == "s" and np.isnan(df.at[i, "true_time"]):
            df.at[i, "true_time"] = 15.0 if null else S_TIME[code] * S.GRADE_TIME[g] * S.SUBJ_TIME[subj] * float(np.exp(r2.normal(0, .25)))
        if side == "t" and np.isnan(df.at[i, "true_delta"]):
            df.at[i, "true_delta"] = 0.0 if null else T_DELTA[code] + S.GRADE_DELTA[g] * 0.5 + float(r2.normal(0, .08))
    z = lambda x: (x - x.mean()) / (x.std(ddof=0) or 1.0)
    df["true_roi"] = 0.0
    if not null:
        for side in ("t", "s"):
            m = df.side == side
            df.loc[m, "true_roi"] = 0.5 * z(df.loc[m, "true_time"]) + 0.5 * z(df.loc[m, "true_delta"])
    return pd.concat([df, single], axis=1)


def _draw_codes(rng, cell_use, mult, extra_p, pool, seen=frozenset(), prefix=""):
    """As synth._draw_codes but also returns whether an exploration (novel purpose) was added."""
    codes = [c for c in pool if rng.random() < min(0.95, cell_use[c] * mult[c])]
    if not codes:
        w = np.array([cell_use[c] * mult[c] for c in pool]); w = w / w.sum()
        codes = [str(rng.choice(pool, p=w))]
    explored = False
    if rng.random() < extra_p:
        fresh = [c for c in pool if prefix + c not in seen and c not in codes]
        cand = fresh or [c for c in pool if c not in codes]
        if cand:
            codes.append(str(rng.choice(cand))); explored = True
    if rng.random() < 0.02:
        codes.append("other")
    return codes, explored


def generate_world(seed, null=False, n_classrooms=144, weeks=36, slots=5):
    """Latent world: list of session dicts (truth events included), context rows, class truth, cell truth."""
    rng = np.random.default_rng(seed)
    cells = make_cell_truth_ext(rng, null)
    cidx = {(r.purpose, r.subject, r.grade_band): r for r in cells.itertuples()}
    nd = max(4, n_classrooms // 10)
    districts = []
    for d in range(nd):
        testing = int(rng.integers(1, 6))
        districts.append(dict(policy=str(rng.choice(S.POLICIES, p=[.25, .45, .30])), testing=testing,
                              prep=int(np.clip(testing + rng.integers(-1, 2), 1, 5)), device=int(rng.integers(1, 6))))
    strata = list(product(SUBJECTS_REAL, S.GRADES_V2))
    assign = [strata[i % len(strata)] for i in range(n_classrooms)]
    rng.shuffle(assign)

    sessions, ctx_rows, truth = [], [], []
    for ci, (subject, grade) in enumerate(assign):
        name = f"SYNTH C{ci:03d} {subject}"[:40]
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
        z_chip = 0.6 * (theta - 0.45) / 0.15 + 0.8 * float(rng.normal())      # chip-use enthusiasm (bias)
        ctx_rows.append(dict(**{"class": name}, ctx_class_size=size, ctx_iep_share=round(iep, 3),
                             ctx_district_policy=dist["policy"], ctx_testing_pressure=dist["testing"],
                             ctx_prep_deficit=dist["prep"], ctx_device_access=dist["device"]))
        truth.append({"class": name, "subject": subject, "grade_band": grade, "district_policy": dist["policy"],
                      "avoid": avoid, "resist": resist, "recover": recover, "theta": theta, "z_chip": z_chip})
        r_ctx = float(np.clip(S.GRADE_R[grade] * np.exp(rng.normal(0, .2)), .05, .95)) * (0.35 if resist else 1.0)
        p_any_c = float(np.clip(rng.normal(.6, .15), .1, .95)) * S.POLICY_MULT[dist["policy"]] * (0.7 + 0.06 * dist["device"])
        p_any_c = float(np.clip(p_any_c, .02, .95))
        t_use = {c: cidx[(f"t:{c}", subject, grade)].true_use for c in S.T_CELL}
        s_use = {c: cidx[(f"s:{c}", subject, grade)].true_use for c in S.S_CELL}
        t_mult = {c: float(np.exp(rng.normal(0, .5))) for c in S.T_CELL}
        s_mult = {c: float(np.exp(rng.normal(0, .5))) for c in S.S_CELL}
        p_trial = 0.50 if recover else 0.06
        p_log_base = float(np.clip(.78 - .09 * (dist["testing"] - 1) - .05 * (dist["prep"] - 1), .2, .9))
        med_days = (5.0 if recover else 15.0) * float(np.exp(-0.8 * (theta - 0.5)))
        episodes, pending_good, recent = [], [], []
        block_left = 0
        last_flag = "none"                      # latest earlier non-none flag (for the resolve question)
        for week in range(1, weeks + 1):
            season = (10 <= week <= 12) or (24 <= week <= 26)
            if avoid and block_left <= 0 and rng.random() < 0.30:
                block_left = int(rng.integers(1, 4))
            in_block = block_left > 0
            block_left -= 1
            days_sel = sorted(rng.choice(5, size=slots, replace=False))
            for off in days_sel:
                if rng.random() > p_log_base * (0.7 if season else 1.0):
                    continue
                dt = S.START + timedelta(days=7 * (week - 1) + int(off))
                n_s = 1 + int(rng.random() < P_SECOND)
                if n_s == 2 and rng.random() < P_THIRD / P_SECOND:
                    n_s = 3
                for sid in range(1, n_s + 1):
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
                    ex_t = ex_s = False
                    seen = frozenset().union(*recent[-12:]) if recent else frozenset()
                    if real in ("teacher", "both"):
                        tcs, ex_t = _draw_codes(rng, t_use, t_mult, p_trial, S.T_CELL, seen, "t:")
                    if real in ("students", "both"):
                        scs, ex_s = _draw_codes(rng, s_use, s_mult, p_trial, S.S_CELL, seen, "s:")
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
                    codes_t = [c for c in tcs if c != "other"]
                    codes_s = [c for c in scs if c != "other"]
                    mins = ""
                    if real in ("teacher", "both"):
                        tt = np.mean([cidx[(f"t:{c}", subject, grade)].true_time for c in codes_t] or [10.0])
                        if rng.random() >= .04 + .01 * (tp - 1):
                            mins = str(S._bucket(tt * np.exp(rng.normal(0, .35))))
                    elif real == "students":                       # NEW: minutes for student-only sessions
                        tt = np.mean([cidx[(f"s:{c}", subject, grade)].true_time for c in codes_s] or [3.0])
                        if rng.random() >= .04 + .01 * (tp - 1):
                            mins = str(S._bucket(tt * np.exp(rng.normal(0, .35))))
                    und = ""
                    if real != "none":
                        if real in ("students", "both"):
                            ds = [cidx[(f"s:{c}", subject, grade)].true_delta for c in codes_s] or [0.0]
                            d = float(0.5 * np.mean(ds) + 0.5 * np.min(ds))
                            if resist and d < 0:
                                d = 0.0
                        else:                                       # NEW: understanding for teacher-only sessions
                            ds = [cidx[(f"t:{c}", subject, grade)].true_delta for c in codes_t] or [0.0]
                            d = float(np.mean(ds))
                        z = (2.0 * (theta - 0.45) + S.GRADE_U_OFF[grade] + S.SUBJ_U_OFF[subject] - 0.5 * (iep - .15)
                             + 1.5 * d - .35 * (.5 * (tp + pdef) - 3) * (1.2 - theta) - pen + rng.normal(0, .55) + 0.35)
                        und = "helped" if z > .35 else ("hindered" if z < -.35 else "same")
                        u = rng.random()
                        if u < .10 + .01 * (tp - 1):
                            und = "unsure"
                        elif u < .14 + .02 * (tp - 1):
                            und = ""
                    flag = "none"
                    if bad and rng.random() < (0.85 if recover else 0.25):
                        flag = "concern"
                    resolved = [p for p in pending_good if p <= dt]
                    from_resolution = False
                    if resolved and flag == "none":
                        pending_good = [p for p in pending_good if p > dt]
                        if rng.random() < (0.8 if recover else 0.25):
                            flag = "good"; from_resolution = True
                    if flag == "none":
                        r = rng.random()
                        flag = "concern" if r < .02 else ("good" if r < (.10 if recover else .06) else "none")
                    note = ""
                    if flag != "none" and rng.random() < .4:
                        note = ("synthetic note: tool output wrong, retried" if flag == "concern"
                                else "synthetic note: new prompt worked")
                    # ---- new latent events (truth for the reporting layer) ----
                    bg_free = rng.random() < BG_FREE
                    ev_free = real == "none" and (free_block or bg_free)
                    task = TASKS[int(rng.choice(7, p=TASK_W[real]))]
                    mode = ""
                    if task == "assessment":
                        mode = "redesigned" if rng.random() < P_REDESIGN[bool(resist)] else "traditional"
                    ev_red = mode == "redesigned"
                    ev_trial = ex_t or ex_s
                    ev_tool = (bad and rng.random() < P_TOOL_EVENT) or (not bad and real != "none" and rng.random() < P_TOOL_BG)
                    res_true = None
                    if flag == "good" and last_flag == "concern":
                        res_true = bool(from_resolution or rng.random() < P_RES_RANDOM_GOOD)
                    if flag != "none":
                        last_flag = flag
                    rep = real
                    if real != "none" and dist["policy"] == "ban" and rng.random() < .30:
                        rep, tcs, scs, mins, und = "none", [], [], "", ""
                        ev_trial = False; ev_tool = False
                    sessions.append(dict(date=dt.isoformat(), **{"class": name}, grades=grade, subject=subject,
                                         session_id=sid, ai_use=rep, teacher_purposes="|".join(tcs),
                                         student_purposes="|".join(scs), minutes=mins, understanding=und,
                                         flag=flag, note=note, task_true=task, mode_true=mode,
                                         ev_free=bool(ev_free and rep == "none"), ev_red=bool(ev_red),
                                         ev_trial=bool(ev_trial), ev_tool=bool(ev_tool),
                                         res_true=res_true, z_chip=z_chip))
    return dict(sessions=pd.DataFrame(sessions), ctx=pd.DataFrame(ctx_rows), truth=pd.DataFrame(truth),
                cells=cells, seed=seed, null=null)


def core_view(world) -> pd.DataFrame:
    """The v2 app's core 11-column export of the same world (first session per class+date)."""
    s = world["sessions"]
    f = s[s.session_id == 1].copy()
    f["teacher_minutes_saved"] = np.where(f.ai_use.isin(["teacher", "both"]), f.minutes, "")
    f["student_understanding"] = np.where(f.ai_use.isin(["students", "both"]), f.understanding, "")
    return f[REAL_COLUMNS].reset_index(drop=True)


def report_extended(world, rate, wrong) -> pd.DataFrame:
    """Reporting layer: what the teacher ticks/answers. Fully determined by (world, rate, wrong): the
    uniforms come from an RNG that depends on the seed only, so grid cells are coupled draw by draw."""
    s = world["sessions"].reset_index(drop=True)
    n = len(s)
    U = np.random.default_rng([int(world["seed"]), 4242]).random((n, N_REP))
    zc = s.z_chip.to_numpy()
    rc = np.clip(rate * np.exp(0.45 * zc - 0.10), 0.0, 0.99) if rate > 0 else np.zeros(n)
    evs = [s.ev_free.to_numpy(), s.ev_red.to_numpy(), s.ev_trial.to_numpy()]
    tags, tool, task_out, mode_out, cr_out = [], [], [], [], []
    w = wrong
    for i in range(n):
        u = U[i]
        tg = []
        for k, chip in enumerate(CHIPS):
            if evs[k][i] and u[k] < rc[i]:
                if u[4 + k] < w:
                    others = [c for c in CHIPS if c != chip]
                    chip = others[int(u[8] * 2)]
                tg.append(chip)
        if u[9] < 0.1 * w * rc[i]:
            tg.append(CHIPS[int(u[10] * 3)])
        tags.append("|".join(c for c in CHIPS if c in tg))
        if s.ev_tool[i] and u[3] < rc[i]:
            tool.append("no" if u[7] < w else "yes")
        elif (not s.ev_tool[i]) and u[12] < 0.05 * w * rc[i]:
            tool.append("yes")
        else:
            tool.append("no" if u[11] < P_TP_NO else "")
        tk = s.task_true[i] if u[13] < P_TASK_REC else ""
        task_out.append(tk)
        md = ""
        if tk == "assessment" and u[14] < P_MODE_REC:
            md = s.mode_true[i]
            if u[15] < w:
                md = "traditional" if md == "redesigned" else "redesigned"
        mode_out.append(md)
        cr = ""
        rt = s.res_true[i]
        if rt is not None and rt == rt and u[16] < P_CR_ANS:
            v = bool(rt)
            if u[17] < w:
                v = not v
            cr = "yes" if v else "no"
        cr_out.append(cr)
    out = s[["date", "class", "grades", "subject", "ai_use", "teacher_purposes", "student_purposes"]].copy()
    out["teacher_minutes_saved"] = s.minutes                      # every AI session
    out["student_understanding"] = s.understanding                # every AI session
    out["flag"], out["note"] = s.flag, s.note
    out["session_id"] = s.session_id
    out["task_type"], out["arr_tags"], out["assessment_mode"] = task_out, tags, mode_out
    out["concern_resolved"], out["tool_problem"] = cr_out, tool
    out["schema_version"] = SCHEMA_VERSION
    return out[REAL_COLUMNS + EXT_COLUMNS]


def event_counts(world, ext: pd.DataFrame) -> pd.DataFrame:
    """Per-class true events vs ticked tags (diagnostic truth; evaluation/QA only)."""
    s = world["sessions"].reset_index(drop=True)
    g = s.groupby("class").agg(n_sessions=("date", "size"), true_free=("ev_free", "sum"),
                               true_redesign=("ev_red", "sum"), true_trial=("ev_trial", "sum"),
                               true_tool=("ev_tool", "sum"))
    e = ext.assign(**{f"tag_{c}": ext.arr_tags.str.contains(c) for c in CHIPS})
    t = e.groupby("class")[[f"tag_{c}" for c in CHIPS]].sum()
    return g.join(t).reset_index()


def write_world(root, world, grid=GRID, write_core=True, extra_meta=None):
    """Write data_v3-style directories: <root>/core/seed_<n>/ and <root>/<cell>/seed_<n>/."""
    seed, null = world["seed"], world["null"]
    name = f"null_seed_{seed}" if null else f"seed_{seed}"
    truth_cls = world["truth"]
    cells = world["cells"]
    p_ctx = world["ctx"]
    meta0 = dict(seed=seed, null=null, generator="synth_ext v3 (v2-app extended export, SYNTHETIC)",
                 disclaimer=DISCLAIMER, n_classrooms=int(len(truth_cls)),
                 reporting_model="ASSUMED (docs/10_PREREGISTRATION_V3.md section 4); results are conditional on it",
                 context_file_status="PROPOSED app additions; not collected by the real app")
    meta0.update(extra_meta or {})

    def _common(d):
        os.makedirs(d, exist_ok=True)
        p_ctx.to_csv(os.path.join(d, "ai_class_log_context_PROPOSED.csv"), index=False)
        truth_cls.to_csv(os.path.join(d, "truth_classrooms.csv"), index=False)
        cells.drop(columns=["true_roi_singleaxis"]).to_csv(os.path.join(d, "truth_practices.csv"), index=False)
        cells.assign(true_roi=cells.true_roi_singleaxis).drop(columns=["true_roi_singleaxis"]) \
             .to_csv(os.path.join(d, "truth_practices_singleaxis.csv"), index=False)

    if write_core:
        d = os.path.join(root, "core", name)
        _common(d)
        core = core_view(world)
        core.to_csv(os.path.join(d, "ai_class_log.csv"), index=False, lineterminator="\n")
        json.dump(dict(meta0, view="core 11-column export (first session per class+date)", n_rows=len(core)),
                  open(os.path.join(d, "meta.json"), "w"), indent=2)
    for rate, wrong in grid:
        d = os.path.join(root, cell_tag(rate, wrong), name)
        _common(d)
        ext = report_extended(world, rate, wrong)
        ext.to_csv(os.path.join(d, "ai_class_log_extended.csv"), index=False, lineterminator="\n")
        event_counts(world, ext).to_csv(os.path.join(d, "truth_event_counts.csv"), index=False)
        json.dump(dict(meta0, view="extended export", chip_rate=rate, wrong_rate=wrong, n_rows=len(ext),
                       primary_cell=(rate, wrong) == PRIMARY),
                  open(os.path.join(d, "meta.json"), "w"), indent=2)


def generate_all(root, seeds=EVAL_SEEDS, null_seed=EVAL_NULL, grid=GRID, n_classrooms=144, weeks=36):
    os.makedirs(root, exist_ok=True)
    for s in seeds:
        write_world(root, generate_world(s, False, n_classrooms, weeks), grid)
    if null_seed is not None and null_seed >= 0:
        write_world(root, generate_world(null_seed, True, n_classrooms, weeks), grid)
    with open(os.path.join(root, "DISCLAIMER.txt"), "w") as f:
        f.write(DISCLAIMER + "\n")
    with open(os.path.join(root, "README.txt"), "w") as f:
        f.write(DISCLAIMER + "\nSYNTHETIC v3 data (docs/10_PREREGISTRATION_V3.md). core/ = 11-column view; ext_r??_w??/ = "
                "extended view under an ASSUMED teacher reporting model (rate r, wrong-tag rate w).\n")
