"""v5 rolling-origin backtests, metrics, null criteria and verdict rules (docs/14b_V5_PREREGISTRATION.md).

SYNTHETIC. This module implements the registered procedure; it does NOT run it. The registered run is
`python -m rcl.cli analyze --v5 --final` (a later agent). Dev seeds 6001-6003/6099 are smoke only.

Stages (14b sections 3-7)
  select   origins {16, 20}, h in {4, 8}, 5 structured worlds pooled, UNGATED -> inflation c PER TARGET (amendment A2) from
           {1.0, 1.25, 1.5, 2.0} (smallest with pooled 80% latent coverage >= 0.78) and the primary model per
           target (higher mean M1; within 0.005 nats keep the designated primary; LIN-D/FRD only if > 0.005 better)
  confirm  origins {24, 28} (h = 4, 8) and 32 (h = 4), c and models FIXED from selection -> metrics, P1-P6, N1-N5,
           verdicts, with the teacher-cluster bootstrap (2000 resamples, seed 6200)
Interpretations of the registration are listed in docs/14c_V5_CODER_NOTES.md section 3.
"""
from __future__ import annotations

import glob
import json
import multiprocessing as mp
import os
import time

import numpy as np
import pandas as pd

from . import forecast_v5 as F
from .ingest import read_ai_class_log, weekly_table
from .schema import DISCLAIMER
from .synth_v5 import REGISTERED, REG_NULL, REG_SEEDS, world_name

TARGET_MODELS = {"U-A": ("HLC", "RW2"), "U-B": ("HLC", "RW2"), "E-IMP": ("HOD", "FRD", "LIN-D"),
                 "E-RES": ("HOD", "FRD", "LIN-D")}
PRIMARY = {"U-A": "HLC", "U-B": "HLC", "E-IMP": "HOD", "E-RES": "HOD"}
BASELINES = ("Persist", "Trail", "LinTrend")
SEL_ORIGINS = {16: (4, 8), 20: (4, 8)}
CONF_ORIGINS = {24: (4, 8), 28: (4, 8), 32: (4,)}
MIN_WEEKS = 8
BOOT_SEED, BOOT_N = 6200, 2000
NAN = float("nan")


# ---------------------------------------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------------------------------------
def _world_from_tables(name, tables, classes, classweeks, teachers, n_issues, seed, null):
    return dict(name=name, seed=seed, null=null, tables=tables, classes=classes, classweeks=classweeks,
                teachers=teachers, n_issues=n_issues)


def load_world_dir(path):
    """Read <path>/teachers/T###.csv through the 22-column loader; 0 issues expected."""
    meta = json.load(open(os.path.join(path, "meta.json")))
    tables, n_issues = {}, 0
    for f in sorted(glob.glob(os.path.join(path, "teachers", "T*.csv"))):
        tid = int(os.path.basename(f)[1:4])
        df, rep = read_ai_class_log(f)
        n_issues += len(rep.issues)
        tables[tid] = weekly_table(df)
    rd = lambda n: pd.read_csv(os.path.join(path, n))
    return _world_from_tables(os.path.basename(path), tables, rd("truth_classes.csv"), rd("truth_classweeks.csv"),
                              rd("truth_teachers.csv"), n_issues, meta["seed"], meta["null"])


def world_from_generated(world):
    """Same as load_world_dir for an in-memory `synth_v5.generate_world` result (CSV text through the loader)."""
    tables, n_issues = {}, 0
    for tid, df in world["sessions"].items():
        d, rep = read_ai_class_log(df.to_csv(index=False, lineterminator="\n"))
        n_issues += len(rep.issues)
        tables[tid] = weekly_table(d)
    return _world_from_tables(world_name(world["seed"], world["null"]), tables, world["classes"], world["classweeks"],
                              world["teachers"], n_issues, world["seed"], world["null"])


# ---------------------------------------------------------------------------------------------------------
# one teacher at one origin
# ---------------------------------------------------------------------------------------------------------
_CTX = {}


def _truth_for(world, cls, weeks1, wn, target):
    cw = world["classweeks"]
    key = (id(cw), cls)
    if key not in _CTX:
        _CTX[key] = cw[cw["class"] == cls].set_index("week")
    t = _CTX[key].reindex(weeks1)
    w = np.asarray(wn, float)
    w = w if w.sum() > 0 else np.ones(len(w))
    col = {"U-A": "p_ai", "U-B": "pi_most", "E-IMP": "imp_help", "E-RES": "res_better"}[target]
    tr = float((t[col].to_numpy() * w).sum() / w.sum())
    net = NAN
    if target == "E-IMP":
        net = float(((t["imp_help"] - t["imp_hind"]).to_numpy() * w).sum() / w.sum())
    if target == "E-RES":
        net = float(((t["res_better"] - t["res_worse"]).to_numpy() * w).sum() / w.sum())
    return tr, net


def _pred_mean_usage(pred):
    return pred[1] / (pred[1] + pred[2]) if pred[0] == "beta" else float(np.mean(pred[1]))


def _cl(c_list, tgt):
    """c values scored for a target. c_list is a list/tuple (same for every target: selection stage, all four grid values)
    or a dict {target: c} (amendment A2: confirmation stage with one fixed c per target)."""
    if isinstance(c_list, dict):
        return (float(c_list[tgt]),)
    return tuple(c_list)


def teacher_origin(world, tid, origin, hs, B, c_list, do_g2, models=None, g2_models=None):
    """Fit everything for one teacher at one origin and score the future blocks. Returns (rows, lost, doses, shapes)."""
    full = world["tables"][tid]
    t_now = origin - 1
    tab = full[full["week"] <= t_now]
    rows, lost, doses, shapes = [], [], [], []
    if not len(tab):
        return rows, lost, doses, shapes
    models = models or TARGET_MODELS
    wid, null = world["name"], world["null"]
    cells = sorted(tab["cell"].unique())
    cls_of = dict(zip(full["cell"], full["class"]))
    stats = {c: F.cell_stats(tab, c, t_now) for c in cells}
    ev_cells = [c for c in cells if stats[c]["weeks"] >= MIN_WEEKS]
    ok_ub = {c: stats[c]["int_answers"] >= F.FC["G1"]["ub_answers"] for c in cells}
    base = dict(world=wid, teacher=tid, origin=origin)
    fcs = {}                                                   # (target, model, h) -> forecast
    fits = {}
    for tgt in ("U-A", "U-B"):
        for m in models[tgt]:
            f = F.fit_usage(tab, m, tgt, t_now)
            if tgt == "U-B" and f.data["n_rows"] == 0:
                continue
            ens = F.bootstrap(f, B)
            fits[(tgt, m)] = f
            for h in hs:
                fcs[(tgt, m, h)] = F.forecast_usage(f, h, ens=ens)
    for tgt in ("E-IMP", "E-RES"):
        for m in models[tgt]:
            f = F.fit_effect(tab, m, tgt, t_now)
            ens = F.bootstrap(f, B)
            fits[(tgt, m)] = f
            for h in hs:
                ub = fcs.get(("U-B", PRIMARY["U-B"], h)) if PRIMARY["U-B"] in models["U-B"] else None
                fcs[(tgt, m, h)] = F.forecast_effect(f, h, ens=ens, ub=ub, ub_ok=ok_ub)
    # ---- G2 (primary model only, inner backtest) ----
    g2gain = {}
    if do_g2:
        for tgt in TARGET_MODELS:
            m = PRIMARY[tgt] if g2_models is None else g2_models[tgt]
            cand = [c for c in ev_cells if F.g1(stats[c], tgt)]
            if cand and (tgt, m) in fits:
                g2gain[tgt] = F.own_history_gain(tab, tgt, m, t_now, cand, c_list=list(_cl(c_list, tgt)))
    # ---- score units ----
    for h in hs:
        bw = F.block_weeks(t_now, h)
        for tgt in TARGET_MODELS:
            usage = tgt in ("U-A", "U-B")
            any_fit = next((fits[(tgt, m)] for m in models[tgt] if (tgt, m) in fits), None)
            if any_fit is None:
                continue
            d = any_fit.data
            if usage:
                bl = F.usage_baselines(d, bw, B=B)
            else:
                bl = F.effect_baselines(d, bw)
            for ci, cell in enumerate(d["cells"]):
                if cell not in ev_cells:
                    lost.append(dict(base, target=tgt, h=h, cell=cell, reason="lt8weeks"))
                    continue
                ob = F.observed_block(full, cell, bw, tgt)
                if usage:
                    y, n, wn = ob
                    n_obs, y_evt, share = n, y, (y / n if n else NAN)
                else:
                    cnt, wn = ob
                    n_obs, y_evt = float(cnt.sum()), float(cnt[2])
                    share = y_evt / n_obs if n_obs else NAN
                if n_obs < 1:
                    lost.append(dict(base, target=tgt, h=h, cell=cell, reason="empty_block"))
                    continue
                p_true, net_true = _truth_for(world, cls_of[cell], bw + 1, wn, tgt)
                wts = np.zeros((len(d["cells"]), len(bw)))
                wts[ci] = wn
                st = stats[cell]
                g1ok = bool(F.g1(st, tgt))
                cap = F.horizon_cap(st["weeks_logged"])
                g2v, g2n = (g2gain.get(tgt, {}).get(cell, {}).get(_cl(c_list, tgt)[0], (NAN, 0)) if do_g2 else (NAN, 0))
                unit = dict(base, cell=cell, target=tgt, h=h, n_obs=n_obs, y_evt=y_evt, p_true=p_true, net_true=net_true,
                            g1=g1ok, h_ok=bool(h <= cap), g4=bool(F.g4(tgt)), g2gain=g2v, g2n=g2n)
                # baselines
                for bn in BASELINES:
                    if usage:
                        pred = bl[bn][ci]
                        ls = F.logscore_usage(pred, y, n)
                        pm = _pred_mean_usage(pred)
                    else:
                        pm_vec = bl[bn][ci]
                        ls = F.logscore_effect(pm_vec, cnt)
                        pm = float(pm_vec[2])
                    rows.append(dict(unit, model=bn, c=NAN, ls=ls, pred_mean=pm, mae_mean=abs(pm - p_true),
                                     mae_obs=abs(pm - share)))
                # candidates
                for m in models[tgt]:
                    fc = fcs.get((tgt, m, h))
                    if fc is None:
                        continue
                    for c in _cl(c_list, tgt):
                        if usage:
                            bp = F.block_usage(fc, wts, c)[:, ci]
                            lat, ls = bp, F.logscore_usage(("ens", bp), y, n)
                            now = F.inflate_usage(fc["p_now"][:, ci], c)
                            claim = F.trend_claim(now, bp, "usage")
                            label = ""
                        else:
                            P = F.block_effect(fc, wts, c)[:, ci, :]
                            lat, ls = P[:, 2], F.logscore_effect(P, cnt)
                            nowP = F.inflate_probs(fc["now"][:, ci, :], c)
                            claim = F.trend_claim(nowP[:, 2] - nowP[:, 0], P[:, 2] - P[:, 0], "net")
                            label = F.level_label(nowP[:, 2] - nowP[:, 0])
                        q = np.quantile(lat, [0.025, 0.1, 0.5, 0.9, 0.975])
                        rows.append(dict(unit, model=m, c=float(c), ls=ls, pred_mean=float(np.mean(lat)),
                                         lo95=q[0], lo80=q[1], med=q[2], hi80=q[3], hi95=q[4],
                                         cov80=bool(q[1] <= p_true <= q[3]), cov95=bool(q[0] <= p_true <= q[4]),
                                         width80=float(q[3] - q[1]), crps=F.crps_ens(lat, p_true),
                                         mae_mean=abs(float(q[2]) - p_true), mae_obs=abs(float(q[2]) - share),
                                         claim=claim, label=label))
    # ---- dose-response claims and shape (E-IMP, teacher level) ----
    pooled = np.sum([stats[c]["imp_by_dose"] for c in cells], axis=0)
    panel3 = bool((pooled >= F.FC["G1"]["dose_n"]).sum() >= 3)
    for m in models["E-IMP"]:
        f = fits.get(("E-IMP", m))
        if f is None:
            continue
        fc = fcs.get(("E-IMP", m, hs[0]))
        if fc is None:
            continue
        for c in _cl(c_list, "E-IMP"):
            fd = fc["f"]
            med = np.median(fd, axis=0)
            fdc = med + c * (fd - med)
            doses.append(dict(base, model=m, c=float(c), panel3=panel3, claim=F.dose_claim(fdc, fc["levels"]) or ""))
        # shape recovery: dominant class by training ratings
        cnt_by_cls = {}
        for c in cells:
            cnt_by_cls[c] = float(stats[c]["rated"])
        tot = sum(cnt_by_cls.values())
        if tot > 0 and panel3:
            dom = max(cnt_by_cls, key=cnt_by_cls.get)
            if cnt_by_cls[dom] >= 0.5 * tot:
                crow = world["classes"][world["classes"]["class"] == cls_of[dom]].iloc[0]
                tf = np.array([crow["f_little"], crow["f_half"], crow["f_most"]], float)
                est = np.median(fc["f"], axis=0)[[int(np.argmin(np.abs(fc["levels"] - v))) for v in (0.15, 0.5, 0.85)]]
                shapes.append(dict(base, model=m, family=crow["dose_family"], est=est.tolist(), truth=tf.tolist(),
                                   est_label=F.shape_label(est), truth_label=F.shape_label(tf),
                                   spearman=_spearman(est, tf)))
    return rows, lost, doses, shapes


def _spearman(a, b):
    ra, rb = np.argsort(np.argsort(a)).astype(float), np.argsort(np.argsort(b)).astype(float)
    if ra.std() == 0 or rb.std() == 0:
        return NAN
    return float(np.corrcoef(ra, rb)[0, 1])


def _task(args):
    wkey, tid, origin, hs, B, c_list, do_g2 = args
    return (wkey, tid, origin) + teacher_origin(_CTX["worlds"][wkey], tid, origin, hs, B, c_list, do_g2)


def run_stage(worlds, origins, B=None, c_list=(1.0,), do_g2=False, workers=1, max_teachers=None, progress=None):
    """Score every (world, teacher, origin). worlds: list of loaded worlds. Returns dict of DataFrames."""
    B = F.FC["B"] if B is None else B
    _CTX["worlds"] = {w["name"]: w for w in worlds}
    tasks = []
    for w in worlds:
        tids = sorted(w["tables"])[:max_teachers] if max_teachers else sorted(w["tables"])
        for tid in tids:
            for o, hs in origins.items():
                tasks.append((w["name"], tid, o, hs, B, dict(c_list) if isinstance(c_list, dict) else tuple(c_list), do_g2))
    t0 = time.time()
    out = []
    if workers > 1:
        with mp.get_context("fork").Pool(workers) as pool:
            for i, r in enumerate(pool.imap_unordered(_task, tasks, chunksize=1)):
                out.append(r)
                if progress and i % 20 == 0:
                    progress(i + 1, len(tasks), time.time() - t0)
    else:
        for i, tk in enumerate(tasks):
            out.append(_task(tk))
            if progress and i % 20 == 0:
                progress(i + 1, len(tasks), time.time() - t0)
    mk = lambda j: pd.DataFrame([r for o in sorted(out, key=lambda z: (z[0], z[1], z[2])) for r in o[3 + j]])
    return dict(rows=mk(0), lost=mk(1), doses=mk(2), shapes=mk(3), seconds=time.time() - t0, n_tasks=len(tasks))


# ---------------------------------------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------------------------------------
def coverage(rows, target, h=None, c=None, model=None, cond=None):
    r = rows[(rows.target == target) & rows.cov80.notna()]
    if h is not None:
        r = r[r.h == h]
    if c is not None:
        r = r[r.c == c]
    if model is not None:
        r = r[r.model == model]
    if cond is not None:
        r = r[cond(r)]
    return dict(n=len(r), cov80=float(r.cov80.astype(float).mean()) if len(r) else NAN,
                cov95=float(r.cov95.astype(float).mean()) if len(r) else NAN)


def _calib_slope(p, e, n):
    """Weighted logistic recalibration slope of events e of n on logit(p) (damped Newton)."""
    L = F.logit(np.clip(p, 1e-6, 1 - 1e-6))
    X = np.stack([np.ones(len(L)), L], axis=1)

    def nll(b):
        eta = X @ b
        return float(-(e * eta - n * F.softplus(eta)).sum() + 1e-6 * (b @ b))
    b = np.array([0.0, 1.0])
    f = nll(b)
    for _ in range(100):
        pr = F.sigmoid(X @ b)
        g = X.T @ (e - n * pr) - 2e-6 * b
        Hm = X.T @ (X * (n * pr * (1 - pr))[:, None]) + 2e-6 * np.eye(2)
        step = np.linalg.solve(Hm, g)
        t = 1.0
        while t > 1e-8:
            fn = nll(b + t * step)
            if fn <= f:
                break
            t *= 0.5
        if t <= 1e-8:
            break
        b, f = b + t * step, fn
        if np.max(np.abs(t * step)) < 1e-9:
            break
    return float(b[1])


def reliability(rows, target, model, h=None, c=None, nbins=5):
    """ECE with equal-count bins over observations (units weighted by their n) and the calibration slope."""
    r = rows[(rows.target == target) & (rows.model == model)]
    if h is not None:
        r = r[r.h == h]
    if c is not None:
        r = r[r.c == c]
    if not len(r):
        return dict(ece=NAN, slope=NAN, n=0, bins=[])
    r = r.sort_values("pred_mean")
    p, n, e = r.pred_mean.to_numpy(float), r.n_obs.to_numpy(float), r.y_evt.to_numpy(float)
    W = n.sum()
    cum = np.concatenate([[0.0], np.cumsum(n)])
    bins = []
    for b in range(nbins):
        lo, hi = W * b / nbins, W * (b + 1) / nbins
        ov = np.clip(np.minimum(cum[1:], hi) - np.maximum(cum[:-1], lo), 0, None)      # weight of unit i in bin b
        if ov.sum() <= 0:
            continue
        bins.append((float((ov * p).sum() / ov.sum()), float((ov * e / n).sum() / ov.sum()), float(ov.sum())))
    ece = float(sum(w * abs(pm - ob) for pm, ob, w in bins) / W)
    return dict(ece=ece, slope=_calib_slope(p, e, n), n=int(W), bins=bins)


def unit_scores(rows, target, h, models, c=None, gated=None):
    """Wide frame: one row per unit (world, teacher, cell, origin), one column per model's log score; `c` selects
    the candidates' inflation (baselines have c = NaN). gated: None | True (G1, horizon cap and G2 pass)."""
    r = rows[(rows.target == target) & (rows.h == h)]
    r = r[r.model.isin(models)]
    if c is not None:
        r = r[(r.c == c) | r.c.isna()]
    if gated:
        r = r[r.g1 & r.h_ok & r.g4 & unit_g2(r)]
    key = ["world", "teacher", "cell", "origin"]
    w = r.pivot_table(index=key, columns="model", values="ls", aggfunc="first")
    return w.dropna(), r


def unit_g2(r):
    """G2 flag per row: the unit's primary-model gain >= margin (ADOPT margin unless a verdict says otherwise)."""
    v = F.FC["VERDICT"]
    m = r.target.map(lambda t: F.g2_margin(v[t]))
    return (r.g2gain >= m)


def cluster_boot(d, groups, n=BOOT_N, seed=BOOT_SEED):
    """Teacher-cluster bootstrap of the mean of d (per-unit differences). groups: array of cluster ids."""
    d = np.asarray(d, float)
    ids, inv = np.unique(groups, return_inverse=True)
    S = np.bincount(inv, d, len(ids))
    N = np.bincount(inv, None, len(ids)).astype(float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(ids), (n, len(ids)))
    m = S[idx].sum(axis=1) / N[idx].sum(axis=1)
    return float(d.mean()), float(np.quantile(m, 0.025)), float(np.quantile(m, 0.975))


def skill(rows, target, h, cand, c, gated=False):
    """M1: candidate vs the best baseline (highest mean score on the same units) with the cluster bootstrap."""
    w, r = unit_scores(rows, target, h, [cand, *BASELINES], c, gated)
    if not len(w):
        return dict(n=0, d=NAN, lo=NAN, hi=NAN, best="", per_world={})
    best = max(BASELINES, key=lambda b: w[b].mean())
    dd = (w[cand] - w[best])
    grp = [f"{a}|{b}" for a, b, *_ in dd.index.to_list()]
    d, lo, hi = cluster_boot(dd.to_numpy(), np.array(grp))
    pw = dd.groupby(level="world").mean().to_dict()
    tstat = _t_interval(list(pw.values()))
    return dict(n=len(dd), d=d, lo=lo, hi=hi, best=best, per_world=pw, t_ci=tstat,
                mean_cand=float(w[cand].mean()), mean_best=float(w[best].mean()))


def _t_interval(v):
    v = np.asarray(v, float)
    if len(v) < 2:
        return (NAN, NAN)
    from math import sqrt
    tq = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571}.get(len(v) - 1, 2.0)
    se = v.std(ddof=1) / sqrt(len(v))
    return (float(v.mean() - tq * se), float(v.mean() + tq * se))


# ---------------------------------------------------------------------------------------------------------
# selection and confirmation
# ---------------------------------------------------------------------------------------------------------
def _smallest_c(cov, cs):
    return next((c for c in cs if cov[c] >= 0.78), cs[-1])


def select(rows):
    """Calibration step (14b section 5 as amended by A2), selection window only.
    Returns dict(c, c_by_target, models, ...). `c` is the single POOLED value the original rule 5.1 would pick (kept for
    transparency and for the amendment's before/after comparison; NOT used downstream). `c_by_target` is the amended
    rule: per target, the smallest c on the grid whose 80% latent coverage, pooled over worlds and h = 4, 8 on that
    target's candidate models, is >= 0.78 (2.0 if none). Model choice (5.2) uses the target's own c."""
    cs = F.FC["INFLATION_GRID"]
    cov = {}
    for c in cs:
        r = rows[(rows.c == c) & rows.cov80.notna()]
        cov[c] = float(r.cov80.astype(float).mean()) if len(r) else NAN
    c_pooled = _smallest_c(cov, cs)
    cov_t, c_t = {}, {}
    for tgt, ms in TARGET_MODELS.items():
        cov_t[tgt] = {}
        for c in cs:
            r = rows[(rows.target == tgt) & (rows.c == c) & rows.model.isin(ms) & rows.cov80.notna()]
            cov_t[tgt][c] = float(r.cov80.astype(float).mean()) if len(r) else NAN
        c_t[tgt] = _smallest_c(cov_t[tgt], cs)
    models, detail = {}, {}
    for tgt, ms in TARGET_MODELS.items():
        r = rows[(rows.target == tgt) & (rows.c == c_t[tgt]) & rows.model.isin(ms)]
        mean = r.groupby("model").ls.mean().to_dict()
        prim = PRIMARY[tgt]
        best = max(mean, key=mean.get) if mean else prim
        if mean and best != prim:
            gain = mean[best] - mean.get(prim, -np.inf)
            chosen = best if gain > 0.005 else prim
        else:
            chosen = prim
        models[tgt] = chosen
        detail[tgt] = mean
    return dict(c=c_pooled, c_by_target=c_t, coverage_by_c=cov, coverage_by_target_c=cov_t, models=models, mean_ls=detail)


def c_of(sel, tgt):
    """Inflation of a target from a selection dict (falls back to the pooled c for pre-A2 selection files)."""
    return float(sel.get("c_by_target", {}).get(tgt, sel["c"]))


def confirm(rows, doses, shapes, sel, null_rows=None, null_doses=None):
    """Compute every criterion for the chosen models (rows from structured worlds, null_rows from the null world)."""
    out = {}
    for tgt in TARGET_MODELS:
        cand = sel["models"][tgt]
        c = c_of(sel, tgt)
        T = {"candidate": cand, "c": c}
        for h in (4, 8):
            T[f"skill_h{h}"] = skill(rows, tgt, h, cand, c, False)
            T[f"skill_gated_h{h}"] = skill(rows, tgt, h, cand, c, True)
            T[f"coverage_h{h}"] = coverage(rows, tgt, h, c, cand)
            T[f"reliability_h{h}"] = reliability(rows, tgt, cand, h, c)
        s4, s8, g4_ = T["skill_h4"], T["skill_h8"], T["skill_gated_h4"]
        npos = sum(1 for v in s4["per_world"].values() if v > 0), sum(1 for v in s8["per_world"].values() if v > 0)
        nw = max(len(s4["per_world"]), 1)
        need = min(4, nw)
        P1 = bool(s4["d"] >= 0.02 and s4["lo"] > 0 and s8["d"] >= 0.02 and s8["lo"] > 0 and min(npos) >= need)
        P2 = bool(g4_["n"] > 0 and g4_["d"] >= 0.02 and g4_["lo"] > 0 and g4_["d"] >= s4["d"] - 0.01)
        P3 = all(0.70 <= T[f"coverage_h{h}"]["cov80"] <= 0.88 and 0.90 <= T[f"coverage_h{h}"]["cov95"] <= 0.985 for h in (4, 8))
        if tgt == "E-RES":
            P4 = None                                        # reported descriptively
        else:
            P4 = all(T[f"reliability_h{h}"]["ece"] <= 0.05 and 0.8 <= T[f"reliability_h{h}"]["slope"] <= 1.2 for h in (4, 8))
        T.update(P1=P1, P2=P2, P3=P3, P4=P4, wins_h4=npos[0], wins_h8=npos[1])
        out[tgt] = T
    # P5: shape-label accuracy HOD vs LIN-D on the non-linear families (origin 28, ungated)
    P5 = {}
    if shapes is not None and len(shapes):
        sh = shapes[(shapes.origin == 28) & shapes.family.isin(["hill", "threshold_harm"])]
        for m in ("HOD", "LIN-D", "FRD"):
            x = sh[sh.model == m]
            P5[m] = dict(n=len(x), acc=float((x.est_label == x.truth_label).mean()) if len(x) else NAN)
        P5["pass"] = bool(P5["HOD"]["n"] > 0 and P5["HOD"]["acc"] - P5["LIN-D"]["acc"] >= 0.10)
        allsh = shapes[shapes.origin == 28]
        P5["spearman_by_model"] = allsh.groupby("model").spearman.mean().to_dict()
        P5["acc_by_family"] = {f: float((g.est_label == g.truth_label).mean()) for f, g in allsh[allsh.model == "HOD"].groupby("family")}
    out["P5"] = P5
    # null criteria
    N = {}
    if null_rows is not None and len(null_rows):
        for tgt in TARGET_MODELS:
            cand = sel["models"][tgt]
            c = c_of(sel, tgt)
            nr = null_rows[(null_rows.target == tgt) & (null_rows.model == cand) & (null_rows.c == c)]
            gated = nr[nr.g1 & nr.h_ok & nr.g4 & unit_g2(nr)]
            shown = gated[gated.h == 4]
            claim_rate = float(shown.claim.isin(["rising", "falling"]).mean()) if len(shown) else NAN
            lab_rate = (float(shown.label.isin(["looks helpful", "looks in the way"]).mean()) if len(shown) and tgt in ("E-IMP", "E-RES") else NAN)
            sk = skill(null_rows, tgt, 4, cand, c, False)
            w, _ = unit_scores(null_rows, tgt, 4, [cand, "Trail"], c, False)
            vs_trail = float((w[cand] - w["Trail"]).mean()) if len(w) else NAN
            share_shown = float(len(shown) / max(len(nr[nr.h == 4]), 1))
            N[tgt] = dict(N1_claim_rate=claim_rate, N1=bool(claim_rate <= 0.05) if claim_rate == claim_rate else True,
                          N3_label_rate=lab_rate, N3=(bool(lab_rate <= 0.10) if lab_rate == lab_rate else None),
                          N4_vs_trail=vs_trail, N4=bool(vs_trail >= -0.01) if vs_trail == vs_trail else None,
                          N5_share_shown=share_shown, N5=bool(share_shown <= 0.30), n_gated=len(shown))
        if null_doses is not None and len(null_doses):
            nd = null_doses[(null_doses.model == sel["models"]["E-IMP"]) & (null_doses.c == c_of(sel, "E-IMP")) & null_doses.panel3]
            rate = float(nd.claim.isin(["more helps", "more hurts"]).mean()) if len(nd) else NAN
            N["N2"] = dict(rate=rate, n=len(nd), passed=bool(rate <= 0.05) if rate == rate else True)
    out["null"] = N
    # verdicts
    ver = {}
    for tgt in TARGET_MODELS:
        T, Nn = out[tgt], N.get(tgt, {})
        nulls = [Nn.get(k) for k in ("N1", "N3", "N4")] + [N.get("N2", {}).get("passed") if tgt == "E-IMP" else None]
        nulls_ok = all(v is not False for v in nulls) if N else None
        if not N:
            ver[tgt] = "NO-NULL-DATA"
        elif not T["P1"] or not nulls_ok:
            ver[tgt] = "DROP-FORECAST"
        elif T["P2"] and T["P3"] and T["P4"] is not False:
            ver[tgt] = "ADOPT"
        else:
            ver[tgt] = "KEEP-EXPERIMENTAL"
    out["verdict"] = ver
    return out


def check_registered(seeds, final):
    """Refuse the registered seeds unless --final."""
    bad = sorted(set(int(s) for s in seeds) & REGISTERED)
    if bad and not final:
        raise SystemExit(f"refusing registered seeds {bad}: they are the pre-registered confirmatory worlds; "
                         f"pass --final to run the registered evaluation (docs/14b_V5_PREREGISTRATION.md)")
    return bad


def _jsonable(o):
    if isinstance(o, dict):
        return {str(k): _jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_jsonable(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if o != o else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def analyze(data_root, results_root, seeds, null_seed, mode="select", final=False, B=None, workers=1,
            max_teachers=None, log=print):
    """mode: select | confirm | all. Reads <data_root>/seed_N and null_seed_M; writes <results_root>."""
    check_registered(list(seeds) + ([null_seed] if null_seed is not None and null_seed >= 0 else []), final)
    B = F.FC["B"] if B is None else B
    os.makedirs(results_root, exist_ok=True)
    ws = [load_world_dir(os.path.join(data_root, world_name(s, False))) for s in seeds]
    nw = (load_world_dir(os.path.join(data_root, world_name(null_seed, True)))
          if null_seed is not None and null_seed >= 0 else None)
    prog = lambda i, n, t: log(f"  {i}/{n} teacher-origins, {t:.0f}s")
    res = dict(disclaimer=DISCLAIMER, B=B, seeds=list(seeds), null_seed=null_seed, mode=mode, n_loader_issues=
               int(sum(w["n_issues"] for w in ws + ([nw] if nw else []))))
    sel = None
    if mode in ("select", "all"):
        log("selection window (origins 16, 20; ungated; all four inflation values)")
        st = run_stage(ws, SEL_ORIGINS, B, F.FC["INFLATION_GRID"], False, workers, max_teachers, prog)
        st["rows"].to_csv(os.path.join(results_root, "selection_rows.csv.gz"), index=False)
        sel = select(st["rows"])
        sel["seconds"] = st["seconds"]
        res["selection"] = sel
        json.dump(_jsonable(sel), open(os.path.join(results_root, "selection.json"), "w"), indent=2)
        log(f"selected c per target={sel['c_by_target']} (pooled rule would give {sel['c']}) models={sel['models']}")
    if mode in ("confirm", "all"):
        if sel is None:
            sel = json.load(open(os.path.join(results_root, "selection.json")))
            sel["c"] = float(sel["c"])
            sel["c_by_target"] = {t: float(v) for t, v in sel.get("c_by_target", {}).items()}
        log("confirmation window (origins 24, 28, 32; c and models fixed; gating on)")
        cmap = {t: c_of(sel, t) for t in TARGET_MODELS}
        st = run_stage(ws, CONF_ORIGINS, B, cmap, True, workers, max_teachers, prog)
        nst = run_stage([nw], CONF_ORIGINS, B, cmap, True, workers, max_teachers, prog) if nw else None
        st["rows"].to_csv(os.path.join(results_root, "confirmation_rows.csv.gz"), index=False)
        st["lost"].to_csv(os.path.join(results_root, "confirmation_lost.csv"), index=False)
        if nst:
            nst["rows"].to_csv(os.path.join(results_root, "null_rows.csv.gz"), index=False)
        out = confirm(st["rows"], st["doses"], st["shapes"], sel, nst["rows"] if nst else None, nst["doses"] if nst else None)
        out["lost_units"] = st["lost"].groupby(["target", "reason"]).size().to_dict() if len(st["lost"]) else {}
        out["compute_seconds"] = dict(confirmation=st["seconds"], null=nst["seconds"] if nst else None)
        res["confirmation"] = out
        json.dump(_jsonable(res), open(os.path.join(results_root, "summary.json"), "w"), indent=2)
        log("verdicts: " + json.dumps(out["verdict"]))
    json.dump(_jsonable(res), open(os.path.join(results_root, "summary.json"), "w"), indent=2)
    log(DISCLAIMER)
    return res
