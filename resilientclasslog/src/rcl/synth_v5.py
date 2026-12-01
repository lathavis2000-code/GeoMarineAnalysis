"""Seeded SYNTHETIC longitudinal generator for the v5 experiment (docs/14b_V5_PREREGISTRATION.md section 1).

ALL DATA IS FAKE. Each world = 60 teachers x 3 classes (class = subject x grade-band cell), T = 40 school
weeks (weeks 18, 19 are a break), 5 candidate slots per week per class. The generator emits one 22-column
extended CSV per teacher (docs/13 section 3.1) and a truth file set. Same seed -> byte-identical output.

KNOWN truth families (some deliberately NOT in the candidate model family: the double-bump usage curve and the
threshold-cliff dose-response):
  usage  : logistic S-curve 0.50 | S-curve + policy shock 0.20 | double-bump 0.15 | flat 0.15
  effect : saturating Hill 0.30 | threshold-then-harm 0.25 | threshold cliff 0.10 | mild harm 0.10 | flat 0.25

Interpretations of the registration where it left room (also listed in docs/14c_V5_CODER_NOTES.md):
  * 20 districts x 3 teachers; a district has a rule-change event with probability 0.35; the event shifts the
    usage logit of the classes of the "S-curve + policy shock" family only (literal reading of 1.1).
  * the teacher records the event (policy_change on the first session on/after the event week) with p = 0.70.
  * class level u_c ~ N(0, 0.5^2) (structured worlds; 0 in the null world, amendment A1); testing pressure 1..5 per district; second same-day session p = 0.20.
  * dropout: weekly hazard h = 1 - 0.75^(1/23) over weeks 8..39 (25% stopped by week 30).
"""
from __future__ import annotations

import json
import os
from datetime import date, timedelta
from itertools import product

import numpy as np
import pandas as pd

from .ingest import FULL_COLUMNS_V5, SUBJECTS_REAL
from .schema import DISCLAIMER

SCHEMA_VERSION_V5 = "v5-proposed-1"
START = date(2025, 9, 1)                     # a Monday
REG_SEEDS = [6101, 6102, 6103, 6104, 6105]
REG_NULL = 6199
DEV_SEEDS = [6001, 6002, 6003]
DEV_NULL = 6099
REGISTERED = set(REG_SEEDS + [REG_NULL])
N_TEACHERS, CLASSES_PER, WEEKS, BREAK, SLOTS = 60, 3, 40, (18, 19), 5
GRADES = ("6-8", "9-12")
DOSE_NAMES = ("little", "half", "most")
DOSES = np.array([0.15, 0.5, 0.85])
THETA = (-0.8, 0.9)                          # cutpoints of the cumulative logit (impressions and results)
USAGE_FAMILIES = ("scurve", "scurve_shock", "double_bump", "flat")
USAGE_P = (0.50, 0.20, 0.15, 0.15)
DOSE_FAMILIES = ("hill", "threshold_harm", "cliff", "mild_harm", "flat")
DOSE_P = (0.30, 0.25, 0.10, 0.10, 0.25)
P_EVENT, P_RECORD = 0.35, 0.70
P_SECOND = 0.20
P_INTENSITY, P_UNSURE, P_BLANK_IMP = 0.85, 0.10, 0.05
P_RESULT, P_BASIS = 0.70, 0.80
P_MISS_WEEK = 0.08
DROP_HAZ = 1 - 0.75 ** (1 / 23)
TASKS = ("lesson_prep", "differentiation", "practice", "brainstorming", "feedback", "foundational_work",
         "assessment", "quiz", "project")
TASK_P = (0.15, 0.10, 0.20, 0.08, 0.15, 0.14, 0.07, 0.06, 0.05)
ASSESSED = ("assessment", "quiz", "project")
P_FREE_BASIS = {True: 0.35, False: 0.10}     # P(result compared with an AI-free run | student AI used?)
BASIS_SHIFT = -0.3
TEACHER_ONLY_SHARE, BOTH_SHARE = 0.25, 0.40


def _sig(x):
    return 1.0 / (1.0 + np.exp(-np.asarray(x, dtype=float)))


def _logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p / (1 - p))


def dose_response(family, x):
    """f(x) of the truth families (x array of doses; x = 0 gives 0 for every family)."""
    x = np.asarray(x, dtype=float)
    if family == "hill":
        return 1.2 * x ** 2 / (x ** 2 + 0.3 ** 2)
    if family == "threshold_harm":
        return 1.5 * x ** 4 / (x ** 4 + 0.5 ** 4) - 1.6 * x ** 2
    if family == "cliff":
        return np.where(x >= 0.5, 0.8, 0.0)
    if family == "mild_harm":
        return -0.5 * x
    return np.zeros_like(x)


def cat_probs(eta):
    """Cumulative logit: P(Y<=0)=sig(th0-eta), P(Y<=1)=sig(th1-eta); returns (...,3) low,mid,high."""
    eta = np.asarray(eta, dtype=float)
    a, b = _sig(THETA[0] - eta), _sig(THETA[1] - eta)
    return np.stack([a, b - a, 1 - b], axis=-1)


def usage_curve(family, par, w):
    """Latent P(student AI use) per week number w (array), BEFORE any policy shock."""
    w = np.asarray(w, dtype=float)
    if family in ("scurve", "scurve_shock"):
        return par["lo"] + (par["hi"] - par["lo"]) * _sig(par["k"] * (w - par["m"]))
    if family == "double_bump":
        p = (par["lo"] + (par["h1"] - par["lo"]) * _sig(par["k"] * (w - par["m1"]))
             + (par["d"] - par["h1"]) * _sig(par["k"] * (w - par["m2"]))
             + (par["h2"] - par["d"]) * _sig(par["k"] * (w - par["m3"])))
        return np.clip(p, 0.005, 0.995)
    return np.full_like(w, par["p0"])


def _draw_usage(rng, family, null, off):
    """Parameters of one class's usage curve; off = (subject, band) logit offsets (lo, hi) plus class jitter."""
    if null:
        return dict(p0=float(rng.uniform(0.10, 0.60)))
    j_lo, j_hi = rng.normal(0, 0.3, 2)
    if family in ("scurve", "scurve_shock"):
        lo = float(_sig(_logit(rng.uniform(0.03, 0.20)) + off[0] + j_lo))
        hi = float(_sig(_logit(rng.uniform(0.30, 0.85)) + off[1] + j_hi))
        return dict(lo=lo, hi=hi, m=float(rng.uniform(6, 34)), k=float(np.exp(rng.normal(np.log(0.22), 0.4))))
    if family == "double_bump":
        lo = float(_sig(_logit(rng.uniform(0.03, 0.20)) + off[0] + j_lo))
        h1 = float(_sig(_logit(rng.uniform(0.30, 0.60)) + off[1] + j_hi))
        h2 = float(_sig(_logit(rng.uniform(0.50, 0.85)) + off[1] + j_hi))
        d = float(max(lo + 0.05, h1 - rng.uniform(0.10, 0.25)))
        m1 = float(rng.uniform(5, 14)); m2 = m1 + float(rng.uniform(6, 10)); m3 = m2 + float(rng.uniform(6, 12))
        return dict(lo=lo, h1=h1, d=d, h2=max(h2, d + 0.05), m1=m1, m2=m2, m3=m3,
                    k=float(np.exp(rng.normal(np.log(0.35), 0.3))))
    return dict(p0=float(_sig(_logit(rng.uniform(0.05, 0.60)) + 0.5 * off[0] + j_lo)))


def _intensity_probs(par, w):
    """P(little), P(half), P(most | student AI use) per week."""
    w = np.asarray(w, dtype=float)
    pm = par["lo_m"] + (par["hi_m"] - par["lo_m"]) * _sig(0.2 * (w - par["mid"]))
    return np.stack([(1 - pm) * (1 - par["q"]), (1 - pm) * par["q"], pm], axis=-1)


def _effect_probs_by_dose(eta_base, family, bias, rho, w, u_c):
    """Impression category probs per dose at weeks w. Returns (L,3 doses,3 cats) with and without teacher bias."""
    g = rho * (1 - np.exp(-(np.asarray(w, float) - 1) / 12.0))
    f = dose_response(family, DOSES)
    eta_lat = u_c + f[None, :] + g[:, None]
    return cat_probs(eta_lat + bias), cat_probs(eta_lat)


def generate_world(seed, null=False, n_teachers=N_TEACHERS, weeks=WEEKS):
    """Latent world and its observed sessions. Returns dict(sessions per teacher, truth tables, meta)."""
    rng = np.random.default_rng([int(seed), 7001])
    subj_off = rng.normal(0, 0.5, (len(SUBJECTS_REAL), 2))
    band_off = rng.normal(0, 0.5, (len(GRADES), 2))
    n_dist = max(1, (n_teachers + 2) // 3)
    districts = []
    for d in range(n_dist):
        ev = (not null) and rng.random() < P_EVENT
        districts.append(dict(testing=int(rng.integers(1, 6)), event=bool(ev), week=int(rng.integers(10, 31)),
                              delta=float(rng.choice([-2.0, 1.0])), name=None))
        districts[-1]["rule"] = "ban" if districts[-1]["delta"] < 0 else "mandate"
    cells_all = list(product(range(len(SUBJECTS_REAL)), range(len(GRADES))))
    W = np.arange(1, weeks + 1)
    teachers, classes, cw_rows, sessions_by_t = [], [], [], {}
    for ti in range(n_teachers):
        tr = np.random.default_rng([int(seed), 7002, ti])
        dist = districts[ti // 3]
        recorded = bool(dist["event"] and tr.random() < P_RECORD)
        bias = float(tr.normal(0, 0.15 if null else 0.30))
        dw = next((int(w) for w in range(8, 40) if tr.random() < DROP_HAZ), 99)
        pick = tr.choice(len(cells_all), CLASSES_PER, replace=False)
        p_log = 0.78 - 0.09 * (dist["testing"] - 1)
        rows, first_policy_done = [], False
        for cj, ci_ in enumerate(pick):
            si, gi = cells_all[int(ci_)]
            subject, grades = SUBJECTS_REAL[si], GRADES[gi]
            cname = f"SYNTH T{ti:03d} {subject} {grades}"[:40]
            ufam = "flat" if null else str(tr.choice(USAGE_FAMILIES, p=USAGE_P))
            dfam = "flat" if null else str(tr.choice(DOSE_FAMILIES, p=DOSE_P))
            off = (subj_off[si, 0] + band_off[gi, 0], subj_off[si, 1] + band_off[gi, 1])
            upar = _draw_usage(tr, ufam, null, off)
            shock = (ufam == "scurve_shock") and dist["event"]
            if null:
                ipar = dict(lo_m=float(tr.uniform(0.10, 0.30)), hi_m=None, mid=20.0, q=float(tr.uniform(0.3, 0.6)))
                ipar["hi_m"] = ipar["lo_m"]
            else:
                ipar = dict(lo_m=float(tr.uniform(0.05, 0.20)), hi_m=float(tr.uniform(0.25, 0.60)),
                            mid=float(tr.uniform(8, 32)), q=float(tr.uniform(0.3, 0.6)))
            u_c = float(tr.normal(0, 0.5)) * (0.0 if null else 1.0)   # AMENDMENT A1 (docs/14b): no class baseline in the null world; the draw is still consumed
            rho = 0.0 if null else float(tr.uniform(0, 0.8))
            # ---- truth per class-week (all weeks) ----
            p_base = usage_curve(ufam, upar, W)
            p_ai = _sig(_logit(p_base) + (dist["delta"] * (W >= dist["week"]) if shock else 0.0))
            pi = _intensity_probs(ipar, W)                                  # (T,3)
            pc_obs, pc_lat = _effect_probs_by_dose(None, dfam, bias, rho, W, u_c)   # (T,3 doses,3 cats)
            imp_mix = np.einsum("td,tdk->tk", pi, pc_obs)
            lat_mix = np.einsum("td,tdk->tk", pi, pc_lat)
            g = rho * (1 - np.exp(-(W - 1) / 12.0))
            f3 = dose_response(dfam, DOSES)
            res_d = np.stack([cat_probs(0.8 * f3[d] + g + 0.0) for d in range(3)], axis=1)       # no basis shift
            res_d_s = np.stack([cat_probs(0.8 * f3[d] + g + BASIS_SHIFT) for d in range(3)], axis=1)
            res0 = cat_probs(g); res0_s = cat_probs(g + BASIS_SHIFT)
            qs, q0 = P_FREE_BASIS[True], P_FREE_BASIS[False]
            res_stu = np.einsum("td,tdk->tk", pi, (1 - qs) * res_d + qs * res_d_s)
            res_mix = p_ai[:, None] * res_stu + (1 - p_ai)[:, None] * ((1 - q0) * res0 + q0 * res0_s)
            for ti_w, w in enumerate(W):
                cw_rows.append(dict(
                    teacher=ti, **{"class": cname}, week=int(w), p_ai=float(p_ai[ti_w]),
                    pi_little=float(pi[ti_w, 0]), pi_half=float(pi[ti_w, 1]), pi_most=float(pi[ti_w, 2]),
                    imp_hind=float(imp_mix[ti_w, 0]), imp_same=float(imp_mix[ti_w, 1]), imp_help=float(imp_mix[ti_w, 2]),
                    lat_hind=float(lat_mix[ti_w, 0]), lat_same=float(lat_mix[ti_w, 1]), lat_help=float(lat_mix[ti_w, 2]),
                    res_worse=float(res_mix[ti_w, 0]), res_same=float(res_mix[ti_w, 1]), res_better=float(res_mix[ti_w, 2])))
            classes.append(dict(teacher=ti, **{"class": cname}, subject=subject, grades=grades, district=ti // 3,
                                usage_family=ufam, dose_family=dfam, shock_applied=bool(shock),
                                shock_week=dist["week"] if dist["event"] else -1,
                                shock_delta=dist["delta"] if dist["event"] else 0.0, u_c=u_c, rho=rho,
                                f_little=float(f3[0]), f_half=float(f3[1]), f_most=float(f3[2]),
                                usage_params=json.dumps(upar, sort_keys=True), intensity_params=json.dumps(ipar, sort_keys=True)))
            # ---- observed sessions ----
            act = np.array([(w not in BREAK) and (w < dw) for w in W]) & (tr.random(len(W)) >= P_MISS_WEEK)
            logged = (tr.random((len(W), SLOTS)) < p_log) & act[:, None]
            second = tr.random((len(W), SLOTS)) < P_SECOND
            wi, di = np.nonzero(logged)
            sw = np.concatenate([wi, wi[second[wi, di]]]); sd = np.concatenate([di, di[second[wi, di]]])
            ssid = np.concatenate([np.ones(len(wi), int), np.full(int(second[wi, di].sum()), 2)])
            n = len(sw)
            U = tr.random((n, 12))
            wk = sw + 1
            pa = p_ai[sw]
            student = U[:, 0] < pa
            both = student & (U[:, 1] < BOTH_SHARE)
            tonly = (~student) & (U[:, 2] < TEACHER_ONLY_SHARE)
            ai_use = np.where(student, np.where(both, "both", "students"), np.where(tonly, "teacher", "none"))
            cum = np.cumsum(pi[sw], axis=1)
            dose = np.minimum((U[:, 3][:, None] > cum).sum(axis=1), 2)
            x = DOSES[dose]
            f_x = dose_response(dfam, x)
            gg = rho * (1 - np.exp(-(wk - 1) / 12.0))
            eta = u_c + f_x + gg + bias
            a_, b_ = _sig(THETA[0] - eta), _sig(THETA[1] - eta)
            cat = np.where(U[:, 4] < a_, 0, np.where(U[:, 4] < b_, 1, 2))
            imp_lab = np.array(["hindered", "same", "helped"])[cat]
            imp = np.where(U[:, 5] < P_UNSURE, "unsure", np.where(U[:, 5] < P_UNSURE + P_BLANK_IMP, "", imp_lab))
            imp = np.where(student, imp, "")
            inten = np.where(student & (U[:, 6] < P_INTENSITY), np.array(DOSE_NAMES)[dose], "")
            task = np.array(TASKS)[np.searchsorted(np.cumsum(TASK_P)[:-1], U[:, 7], side="right")]
            assessed = np.isin(task, ASSESSED)
            free_basis = U[:, 8] < np.where(student, P_FREE_BASIS[True], P_FREE_BASIS[False])
            x_r = np.where(student, x, 0.0)
            eta_r = 0.8 * dose_response(dfam, x_r) + gg + np.where(free_basis, BASIS_SHIFT, 0.0)
            ar, br = _sig(THETA[0] - eta_r), _sig(THETA[1] - eta_r)
            rcat = np.where(U[:, 9] < ar, 0, np.where(U[:, 9] < br, 1, 2))
            res_lab = np.array(["worse", "same", "better"])[rcat]
            ans = assessed & (U[:, 10] < P_RESULT)
            result = np.where(ans, res_lab, "")
            basis = np.where(ans & (U[:, 11] < P_BASIS), np.where(free_basis, "ai_free", "usual"), "")
            for k in range(n):
                dt = START + timedelta(days=7 * int(sw[k]) + int(sd[k]))
                rows.append(dict(
                    date=dt.isoformat(), **{"class": cname}, grades=grades, subject=subject,
                    ai_use=str(ai_use[k]), teacher_purposes="", student_purposes="", teacher_minutes_saved="",
                    student_understanding=str(imp[k]), flag="none", note="", session_id=int(ssid[k]),
                    task_type=str(task[k]), arr_tags="", assessment_mode="", concern_resolved="", tool_problem="",
                    schema_version=SCHEMA_VERSION_V5, ai_intensity=str(inten[k]), result_vs_usual=str(result[k]),
                    result_basis=str(basis[k]), policy_change="", _week=int(wk[k])))
        df = pd.DataFrame(rows, columns=FULL_COLUMNS_V5 + ["_week"])
        if len(df):
            df = df.sort_values(["date", "class", "session_id"], kind="stable").reset_index(drop=True)
            if recorded:
                ix = df.index[df["_week"] >= dist["week"]]
                if len(ix):
                    df.at[ix[0], "policy_change"] = dist["rule"]
        sessions_by_t[ti] = df.drop(columns="_week")
        teachers.append(dict(teacher=ti, district=ti // 3, drop_week=dw, bias=bias, testing=dist["testing"],
                             event=dist["event"], event_week=dist["week"] if dist["event"] else -1,
                             event_rule=dist["rule"] if dist["event"] else "", event_recorded=recorded,
                             n_sessions=len(df)))
    return dict(seed=int(seed), null=bool(null), sessions=sessions_by_t, teachers=pd.DataFrame(teachers),
                classes=pd.DataFrame(classes), classweeks=pd.DataFrame(cw_rows))


def world_name(seed, null):
    return f"null_seed_{seed}" if null else f"seed_{seed}"


def write_world(root, world):
    """<root>/<seed_N or null_seed_N>/{teachers/T###.csv, truth_*.csv, meta.json}. Deterministic bytes."""
    name = world_name(world["seed"], world["null"])
    d = os.path.join(root, name)
    os.makedirs(os.path.join(d, "teachers"), exist_ok=True)
    for ti, df in world["sessions"].items():
        df.to_csv(os.path.join(d, "teachers", f"T{ti:03d}.csv"), index=False, lineterminator="\n")
    world["teachers"].to_csv(os.path.join(d, "truth_teachers.csv"), index=False, lineterminator="\n")
    world["classes"].to_csv(os.path.join(d, "truth_classes.csv"), index=False, lineterminator="\n")
    world["classweeks"].to_csv(os.path.join(d, "truth_classweeks.csv"), index=False, lineterminator="\n", float_format="%.8g")
    with open(os.path.join(d, "meta.json"), "w") as f:
        json.dump(dict(seed=world["seed"], null=world["null"], generator="synth_v5 (SYNTHETIC)", disclaimer=DISCLAIMER,
                       n_teachers=int(len(world["teachers"])), n_classes=int(len(world["classes"])),
                       n_sessions=int(world["teachers"].n_sessions.sum()), schema_version=SCHEMA_VERSION_V5,
                       truth="truth_classweeks.csv = latent per-class-week probabilities (T_imp includes teacher bias, lat_* does not)"),
                  f, indent=2, sort_keys=True)
    return d


def generate_all(root, seeds=DEV_SEEDS, null_seed=DEV_NULL, n_teachers=N_TEACHERS, weeks=WEEKS):
    os.makedirs(root, exist_ok=True)
    for s in seeds:
        write_world(root, generate_world(s, False, n_teachers, weeks))
    if null_seed is not None and null_seed >= 0:
        write_world(root, generate_world(null_seed, True, n_teachers, weeks))
    with open(os.path.join(root, "DISCLAIMER.txt"), "w") as f:
        f.write(DISCLAIMER + "\n")
