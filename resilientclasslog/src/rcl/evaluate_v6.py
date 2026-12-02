"""v6 rolling-origin backtests, metrics, null criteria and verdict logic (docs/20b_V6_PREREGISTRATION.md). SYNTHETIC.

This module implements the registered procedure. The registered run is `python -m rcl.cli analyze --v6 --final`
(a later agent, after Amendment M). Dev seeds 7001-7003 / 7099 are used for calibration, selection, the minimum-data study
and "rehearsals" of this code; they are never evidence of performance.
Conventions: see forecast_v6 (origin o = weeks of data, block weeks o+h-4 .. o+h-1).
"""
from __future__ import annotations

import glob
import hashlib
import json
import math
import multiprocessing as mp
import os
import time
from datetime import date

import numpy as np
import pandas as pd

from . import forecast_v6 as F
from .evaluate_v5 import cluster_boot, reliability as _rel5
from .forecast_v6 import CI, K, TARGETS, Pred
from .ingest import read_ai_class_log, weekly_table
from .schema import DISCLAIMER
from .synth_v6 import REGISTERED, REG_NULL, REG_SEEDS, check_registered, world_name   # noqa: F401

START = date(2025, 9, 1)
WEEKS = 40
BOOT_N, BOOT_SEED = 2000, 7200
ORIGINS_REG = (16, 20, 24, 28, 32)
NAN = float("nan")
LB = {"V-USE": "V-USE", "V-IMP": "V-IMP", "V-HEAVY": "V-HEAVY"}


# ---------------------------------------------------------------------------------------------------------
# loading
# ---------------------------------------------------------------------------------------------------------
def load_world(path):
    """Read <path>/teachers/T###.csv through the 22-column loader (0 issues expected) and the truth files."""
    meta = json.load(open(os.path.join(path, "meta.json")))
    tables, off, S, n_issues = {}, {}, {}, 0
    for f in sorted(glob.glob(os.path.join(path, "teachers", "T*.csv"))):
        tid = int(os.path.basename(f)[1:4])
        df, rep = read_ai_class_log(f)
        n_issues += len(rep.issues)
        if len(df) == 0:
            continue
        tab = weekly_table(df)
        tables[tid] = tab
        S[tid] = F.series_from_table(tab, WEEKS)
        off[tid] = int((pd.to_datetime(df["date"]).min() - pd.Timestamp(START)).days // 7)
    rd = lambda n: pd.read_csv(os.path.join(path, n))
    return _world(os.path.basename(path), meta, tables, S, off, rd("truth_classes.csv"), rd("truth_classweeks.csv"),
                  rd("truth_teachers.csv"), n_issues)


def _world(name, meta, tables, S, off, classes, classweeks, teachers, n_issues):
    w = dict(name=name, seed=meta["seed"], null=meta["null"], tables=tables, S=S, off=off, classes=classes,
             classweeks=classweeks, teachers=teachers, n_issues=n_issues)
    w["truth"] = _truth_arrays(w)
    w["cum"] = {t: {tid: np.cumsum(F.target_counts(F.pooled(S[tid]["A"]), t), axis=0) for tid in S} for t in TARGETS}
    return w


def world_from_generated(world):
    """Same as load_world for an in-memory synth_v5.generate_world result."""
    tables, S, off = {}, {}, {}
    n_issues = 0
    for tid, df0 in world["sessions"].items():
        df, rep = read_ai_class_log(df0.to_csv(index=False, lineterminator="\n"))
        n_issues += len(rep.issues)
        if len(df) == 0:
            continue
        tables[tid] = weekly_table(df)
        S[tid] = F.series_from_table(tables[tid], WEEKS)
        off[tid] = int((pd.to_datetime(df["date"]).min() - pd.Timestamp(START)).days // 7)
    meta = dict(seed=world["seed"], null=world["null"])
    return _world(world_name(world["seed"], world["null"]), meta, tables, S, off, world["classes"], world["classweeks"],
                  world["teachers"], n_issues)


def _truth_arrays(w):
    """truth[tid][cell] = dict(p_use, p_heavy, help, hind, f_little, f_most) arrays over generator weeks 1..40."""
    cw = w["classweeks"]
    cls = w["classes"].set_index("class")
    out = {}
    byc = {k: g.sort_values("week") for k, g in cw.groupby("class")}
    for tid, tab in w["tables"].items():
        cmap = dict(zip(tab["cell"], tab["class"]))
        out[tid] = {}
        for cell, cname in cmap.items():
            g = byc.get(cname)
            if g is None:
                continue
            out[tid][cell] = dict(p_use=g["p_ai"].to_numpy(), p_heavy=g["pi_most"].to_numpy(), help=g["imp_help"].to_numpy(),
                                  hind=g["imp_hind"].to_numpy(), f_little=float(cls.loc[cname, "f_little"]),
                                  f_most=float(cls.loc[cname, "f_most"]))
    return out


def latent_share(w, tid, target, A, weeks):
    """Latent (generator) pooled share over table weeks `weeks`, weighted by the observed units per cell-week.
    V-IMP returns (help share, hind share). NaN when the block holds no observed unit."""
    S = w["S"][tid]
    o = w["off"][tid]
    num = np.zeros(2)
    den = 0.0
    for ci, cell in enumerate(S["cells"]):
        tr = w["truth"][tid].get(cell)
        if tr is None:
            continue
        for wk in weeks:
            if wk >= A.shape[1] or wk + o >= WEEKS:
                continue
            a = A[ci, wk]
            if target == "V-USE":
                u, p = a[CI["n"]], (tr["p_use"][wk + o],)
            elif target == "V-HEAVY":
                u, p = a[CI["int_little"]] + a[CI["int_half"]] + a[CI["int_most"]], (tr["p_heavy"][wk + o],)
            else:
                u, p = a[CI["imp_hindered"]] + a[CI["imp_same"]] + a[CI["imp_helped"]], (tr["help"][wk + o], tr["hind"][wk + o])
            den += u
            num[:len(p)] += u * np.array(p)
    if den <= 0:
        return (NAN, NAN) if target == "V-IMP" else (NAN, None)
    return (num[0] / den, num[1] / den) if target == "V-IMP" else (num[0] / den, None)


# ---------------------------------------------------------------------------------------------------------
# scoring one predictive against one observed block
# ---------------------------------------------------------------------------------------------------------
def _v01(key):
    return Mulberry(key)


def Mulberry(key):
    return F.Mulberry32(F.fnv1a32(key)).random()


def score_pred(pred, c, target, key):
    """Metrics of one predictive on one observed block c (J,) counts. key seeds the rPIT randomisation."""
    c = np.asarray(c, float)
    n = int(c.sum())
    j = F.event_index(target)
    pmf = pred.marginal_pmf(n, j)
    y = int(c[j])
    u = F.rpit(pmf, y, Mulberry(key + "|e"))
    q = F.share_quantiles(pmf)
    out = dict(ls=F.logscore(pred, c, target), pred_mean=float(pred.mean()[j]), cov80=bool(0.10 <= u <= 0.90),
               cov95=bool(0.025 <= u <= 0.975), crps=F.crps_share(pmf, y), q10=q[0], q50=q[1], q90=q[2],
               width80=q[2] - q[0], pit=u)
    if target == "V-IMP":
        pmf0 = pred.marginal_pmf(n, 0)
        u0 = F.rpit(pmf0, int(c[0]), Mulberry(key + "|b"))
        out.update(cov80b=bool(0.10 <= u0 <= 0.90), cov95b=bool(0.025 <= u0 <= 0.975), pred_mean_b=float(pred.mean()[0]))
    return out


# ---------------------------------------------------------------------------------------------------------
# M3 ensembles (cached; the expensive part)
# ---------------------------------------------------------------------------------------------------------
_CTX = {}


def _m3_task(args):
    wname, tid, o, B = args
    t0 = time.time()
    tab = _CTX["worlds"][wname]["tables"][tid]
    ens = F.m3_ensemble(tab[tab["week"] <= o - 1], o - 1, (4, 8), B)
    return (wname, tid, o), ens, time.time() - t0


def compute_m3(worlds, pairs, B=None, workers=1, progress=None):
    """pairs: list of (world name, tid, o). Returns {(wname, tid, o): {4: P, 8: P} | None}, seconds."""
    _CTX["worlds"] = {w["name"]: w for w in worlds}
    tasks = [(wn, tid, o, B) for wn, tid, o in pairs]
    out, t0 = {}, time.time()
    if workers > 1:
        with mp.get_context("fork").Pool(workers) as pool:
            for i, (k, e, dt) in enumerate(pool.imap_unordered(_m3_task, tasks, chunksize=2)):
                out[k] = e
                if progress and i % 50 == 0:
                    progress(i + 1, len(tasks), time.time() - t0)
    else:
        for i, tk in enumerate(tasks):
            k, e, dt = _m3_task(tk)
            out[k] = e
            if progress and i % 50 == 0:
                progress(i + 1, len(tasks), time.time() - t0)
    return out, time.time() - t0


def save_m3(path, cache):
    keys = sorted(cache)
    np.savez_compressed(path, keys=np.array([f"{a}|{b}|{c}" for a, b, c in keys]),
                        **{f"{a}|{b}|{c}|{h}": cache[(a, b, c)][h] for a, b, c in keys if cache[(a, b, c)] is not None
                           for h in (4, 8)})


def load_m3(path):
    z = np.load(path)
    out = {}
    for k in z["keys"]:
        a, b, c = str(k).split("|")
        key = (a, int(b), int(c))
        out[key] = {h: z[f"{k}|{h}"] for h in (4, 8)} if f"{k}|4" in z.files else None
    return out


# ---------------------------------------------------------------------------------------------------------
# unit rows
# ---------------------------------------------------------------------------------------------------------
def school_of(tid):
    return tid // F.FC6["SCHOOL"]["size"]


def _school_prior(w, target, tid, t_now):
    cum = w["cum"][target]
    sch = school_of(tid)
    tot = None
    for j, cj in cum.items():
        if j == tid or school_of(j) != sch:
            continue
        v = cj[min(t_now, len(cj) - 1)]
        tot = v if tot is None else tot + v
    if tot is None or tot.sum() <= 0:
        return None
    return (tot + 1.0) / (tot.sum() + len(tot))


def thin_training(A, o, variant, seed_key):
    """Training-history variants of the learning-curve study (diagnostic): ('window', W') keeps the last W' weeks;
    ('q', q) deletes each session independently with prob 1 - q (applied channel-wise by binomial thinning). The array is
    returned with the target block (weeks >= o) untouched; ('none',) returns A."""
    kind = variant[0]
    if kind == "none":
        return A
    B = A.copy()
    if kind == "window":
        keep = variant[1]
        B[:, :max(0, o - keep), :] = 0.0
        return B
    q = variant[1]
    rng = np.random.default_rng(F.fnv1a32(seed_key))
    T = A[:, :o, :].astype(np.int64)
    th = rng.binomial(T, q)
    ny = rng.binomial((T[:, :, CI["n"]] - T[:, :, CI["y"]]), q)          # y and n - y thinned separately: n' = y' + (n - y)'
    th[:, :, CI["n"]] = th[:, :, CI["y"]] + ny
    B[:, :o, :] = th
    return B


def teacher_rows(w, tid, o, hs, spec, m3=None, A_train=None, variant="none", targets=TARGETS, with_baselines=True,
                 models=None):
    """All unit rows (one per target x h x model) of one teacher at one origin. spec = selection['spec'].
    A_train: optional modified training array (thinning study). Returns list of dict rows."""
    S = w["S"].get(tid)
    if S is None:
        return []
    A_full = S["A"]
    A_tr = A_full if A_train is None else A_train
    t_now = o - 1
    rows = []
    for tg in targets:
        cnt_full = F.target_counts(F.pooled(A_full), tg)
        cnt_tr = F.target_counts(F.pooled(A_tr), tg)
        cells_tr = F.target_counts(A_tr, tg)
        vol = F.data_volume(A_tr, o, tg)
        if vol["W"] == 0:
            continue
        pis = _school_prior(w, tg, tid, t_now)
        sp = spec[tg]
        mods = list(sp["candidates"]) if models is None else [m for m in sp["candidates"] if m in models]
        for h in hs:
            if o + h > WEEKS:
                continue
            c = F.block_counts(cnt_full, o, h)
            if c.sum() < 1:
                continue
            j = F.event_index(tg)
            lat = latent_share(w, tid, tg, A_full, F.block_weeks(o, h))
            base = dict(world=w["name"], teacher=tid, origin=o, h=h, target=tg, variant=str(variant), W=vol["W"], S8=vol["S8"],
                        R12=vol["R12"], F=vol["F"], n_obs=float(c.sum()), y_evt=float(c[j]),
                        y_hind=float(c[0]) if tg == "V-IMP" else NAN, share=float(c[j] / c.sum()),
                        lat=lat[0], lat_b=lat[1] if lat[1] is not None else NAN)
            for m in mods:
                if m == "M3":
                    ens = (m3 or {}).get((w["name"], tid, o))
                    if not ens or variant != "none":
                        continue
                    pred = F.m3_predict(ens[h], sp["candidates"]["M3"]["c"])
                else:
                    par = sp["candidates"][m]
                    pred = F.predict(m, A_tr, o, h, tg, par, par[f"phi{h}"], pis, cnt_tr, cells_tr)
                key = f"rpit|{w['name']}|{tid}|{o}|{h}|{tg}|{m}|{variant}"
                r = dict(base, model=m, **score_pred(pred, c, tg, key))
                r["mae_obs"] = abs(r["pred_mean"] - r["share"])
                r["mae_lat"] = abs(r["pred_mean"] - lat[0]) if lat[0] == lat[0] else NAN
                rows.append(r)
            if with_baselines:
                for bn in F.BASELINES:
                    phi = sp["baselines"][bn][f"phi{h}"]
                    pred = F.baseline_predict(bn, cnt_tr, o, h, phi, tg)
                    key = f"rpit|{w['name']}|{tid}|{o}|{h}|{tg}|{bn}|{variant}"
                    r = dict(base, model=bn, **score_pred(pred, c, tg, key))
                    r["mae_obs"] = abs(r["pred_mean"] - r["share"])
                    r["mae_lat"] = abs(r["pred_mean"] - lat[0]) if lat[0] == lat[0] else NAN
                    rows.append(r)
    return rows


def _rows_task(args):
    wn, tid, o, hs, spec, variant, seedkey, models, with_b = args
    w = _CTX["worlds"][wn]
    A_tr = None
    if variant != ("none",):
        A_tr = thin_training(w["S"][tid]["A"], o, variant, f"{seedkey}|{wn}|{tid}|{o}|{variant}") if tid in w["S"] else None
    return teacher_rows(w, tid, o, hs, spec, _CTX.get("m3"), A_tr, "none" if variant == ("none",) else variant[0] + str(variant[1]),
                        models=models, with_baselines=with_b)


def eval_rows(worlds, origins, spec, m3=None, workers=1, variants=(("none",),), models=None, with_baselines=True,
              max_teachers=None, progress=None, seedkey="thin"):
    """DataFrame of unit rows over worlds x teachers x origins ({o: hs}) x variants."""
    _CTX["worlds"] = {w["name"]: w for w in worlds}
    _CTX["m3"] = m3
    tasks = []
    for w in worlds:
        tids = sorted(w["S"])[:max_teachers] if max_teachers else sorted(w["S"])
        for tid in tids:
            for o, hs in origins.items():
                for v in variants:
                    tasks.append((w["name"], tid, o, tuple(hs), spec, tuple(v), seedkey, models, with_baselines))
    out, t0 = [], time.time()
    if workers > 1:
        with mp.get_context("fork").Pool(workers) as pool:
            for i, r in enumerate(pool.imap(_rows_task, tasks, chunksize=16)):
                out.extend(r)
                if progress and i % 2000 == 0:
                    progress(i + 1, len(tasks), time.time() - t0)
    else:
        for i, tk in enumerate(tasks):
            out.extend(_rows_task(tk))
            if progress and i % 2000 == 0:
                progress(i + 1, len(tasks), time.time() - t0)
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------------------
# metrics
# ---------------------------------------------------------------------------------------------------------
def shown_mask(rows, rule, floor=None):
    """Units meeting the minimum-data rule of their (target, h). rule[target][str(h)] = {W,S8,R12} | None ('never').
    floor: dict(W,S8,R12) provisional floor (selection window) used instead of a rule."""
    ok = np.zeros(len(rows), bool)
    for (tg, h), idx in rows.groupby(["target", "h"]).groups.items():
        sub = rows.loc[idx]
        r = floor if floor is not None else F.rule_for(rule, tg, h)
        if r is None:
            continue
        m = (sub.W >= r["W"]) & (sub.S8 >= r["S8"]) & sub.F
        if tg != "V-USE":
            m &= sub.R12 >= r["R12"]
        ok[rows.index.get_indexer(sub.index[m])] = True
    return pd.Series(ok, index=rows.index)


def skill(rows, target, h, cand, groups=("world", "teacher"), mask=None, bootn=None):
    """d = mean(score(cand) - score(best baseline)) on the units where cand and all baselines are scored. Best baseline =
    highest mean on the SAME units. Cluster bootstrap (world x teacher) 2000 resamples, seed 7200."""
    r = rows[(rows.target == target) & (rows.h == h)]
    if mask is not None:
        r = r[mask.reindex(r.index).fillna(False)]
    key = ["world", "teacher", "origin"]
    w = r[r.model.isin([cand, *F.BASELINES])].pivot_table(index=key, columns="model", values="ls", aggfunc="first")
    if cand not in w or not all(b in w for b in F.BASELINES):
        return dict(n=0, d=NAN, lo=NAN, hi=NAN, best="", per_world={}, n_teachers=0)
    w = w.dropna()
    if not len(w):
        return dict(n=0, d=NAN, lo=NAN, hi=NAN, best="", per_world={}, n_teachers=0)
    best = max(F.BASELINES, key=lambda b: w[b].mean())
    dd = w[cand] - w[best]
    grp = np.array([f"{a}|{b}" for a, b, _ in dd.index.to_list()])
    d, lo, hi = cluster_boot(dd.to_numpy(), grp, bootn or BOOT_N, BOOT_SEED)
    pw = dd.groupby(level="world").mean().to_dict()
    return dict(n=int(len(dd)), d=d, lo=lo, hi=hi, best=best, per_world=pw, n_teachers=int(len(set(grp))),
                mean_cand=float(w[cand].mean()), mean_best=float(w[best].mean()),
                per_baseline={b: float(w[cand].mean() - w[b].mean()) for b in F.BASELINES})


def coverage(rows, target, h, model, mask=None):
    r = rows[(rows.target == target) & (rows.h == h) & (rows.model == model)]
    if mask is not None:
        r = r[mask.reindex(r.index).fillna(False)]
    if not len(r):
        return dict(n=0, cov80=NAN, cov95=NAN, by_world={})
    out = dict(n=int(len(r)), cov80=float(r.cov80.astype(float).mean()), cov95=float(r.cov95.astype(float).mean()),
               by_world=r.groupby("world").cov80.apply(lambda s: float(s.astype(float).mean())).to_dict())
    if target == "V-IMP":
        out.update(cov80b=float(r.cov80b.astype(float).mean()), cov95b=float(r.cov95b.astype(float).mean()),
                   by_world_b=r.groupby("world").cov80b.apply(lambda s: float(s.astype(float).mean())).to_dict())
    return out


def reliability(rows, target, h, model, mask=None):
    r = rows[(rows.target == target) & (rows.h == h) & (rows.model == model)].copy()
    if mask is not None:
        r = r[mask.reindex(r.index).fillna(False)]
    if not len(r):
        return dict(ece=NAN, slope=NAN, n=0)
    r["c"] = 1.0
    return _rel5(r.assign(model=model), target, model, h, 1.0)


def clopper_pearson_upper(k, n, conf=0.95):
    """One-sided exact upper bound of a binomial proportion (k of n) by bisection on the exact cdf."""
    if n == 0:
        return 1.0
    if k >= n:
        return 1.0
    a = 1.0 - conf

    def cdf(p):
        return sum(math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * math.log(max(p, 1e-300))
                            + (n - i) * math.log(max(1 - p, 1e-300))) for i in range(int(k) + 1))
    lo, hi = k / n, 1.0
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if cdf(mid) > a:
            lo = mid
        else:
            hi = mid
    return hi


def sha256_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def _j(o):
    return F._enc(o)


def logscore_unit_m3(P, c, counts):
    """Log score (per rating) of the M3 ensemble P (B,3) with interval inflation c on the observed block counts."""
    return F.m3_predict(P, c).logseq(np.asarray(counts, float)) / float(np.sum(counts))


# ---------------------------------------------------------------------------------------------------------
# claims over a world (origins 24, 28, 32)
# ---------------------------------------------------------------------------------------------------------
CLAIM_ORIGINS = (24, 28, 32)


def _fc_value(spec, chosen, tg, A, o, pis, m3ens):
    """Forecast 'median' at h = 4 used by the trend claim: share median (binary) or mean net (V-IMP)."""
    cnt = F.target_counts(F.pooled(A), tg)
    m = chosen[tg]
    if m == "M3":
        P = F.inflate_probs(m3ens[4], spec[tg]["candidates"]["M3"]["c"]) if m3ens else None
        return None if P is None else float((P[:, 2] - P[:, 0]).mean())
    par = spec[tg]["candidates"][m]
    pred = F.predict(m, A, o, 4, tg, par, par["phi4"], pis, cnt, F.target_counts(A, tg))
    if tg == "V-IMP":
        mu = pred.mean()
        return float(mu[2] - mu[0])
    n_exp = F.expected_block_size(cnt.sum(axis=1), o - 1)
    return F.share_quantiles(pred.marginal_pmf(n_exp, 0))[1]


def claim_rows(w, rule, spec, chosen, m3=None, origins=CLAIM_ORIGINS, structured=True):
    rows = []
    for tid in sorted(w["S"]):
        A = w["S"][tid]["A"]
        for o in origins:
            for tg in TARGETS:
                ok4, _ = F.unlocked(A, o, tg, 4, rule)
                if not ok4:
                    continue
                cnt = F.target_counts(F.pooled(A), tg)
                pis = _school_prior(w, tg, tid, o - 1)
                fv = _fc_value(spec, chosen, tg, A, o, pis, (m3 or {}).get((w["name"], tid, o)))
                tr = F.trend_claim(cnt, o, tg, fv)
                base = dict(world=w["name"], teacher=tid, origin=o, target=tg)
                agree = NAN
                if tr["label"] != "steady" and structured:
                    now = latent_share(w, tid, tg, A, range(max(0, o - 6), o))
                    nxt = latent_share(w, tid, tg, A, F.block_weeks(o, 4))
                    if tg == "V-IMP":
                        dd = (nxt[0] - nxt[1]) - (now[0] - now[1])
                    else:
                        dd = nxt[0] - now[0]
                    agree = float(dd == dd and dd != 0 and np.sign(dd) == (1 if tr["label"] == "up" else -1))
                rows.append(dict(base, claim="trend", eligible=True, label=tr["label"], issued=tr["label"] != "steady",
                                 stat=tr["T"], p=tr["p"], agree=agree))
                if tg != "V-IMP":
                    continue
                lv = F.level_claim(cnt, o)
                agree = NAN
                if lv["label"] != "unclear" and structured:
                    nxt = latent_share(w, tid, tg, A, F.block_weeks(o, 4))
                    nt = nxt[0] - nxt[1]
                    agree = float(nt == nt and ((lv["label"] == "helpful" and nt > 0.05) or (lv["label"] == "in_the_way" and nt < -0.05)))
                rows.append(dict(base, claim="level", eligible=True, label=lv["label"], issued=lv["label"] != "unclear",
                                 stat=lv["N"], p=lv["p"], agree=agree))
                ds = F.dose_claim(A, o)
                if ds["eligible"]:
                    agree = NAN
                    if ds["label"] != "none" and structured:
                        wts, fd = [], []
                        for ci, cell in enumerate(w["S"][tid]["cells"]):
                            tr_ = w["truth"][tid].get(cell)
                            if tr_ is None:
                                continue
                            n = sum(A[ci, :o, CI[f"imp_{d}_{k}"]].sum() for d in F.DOSES3 for k in F.IMP3)
                            wts.append(n)
                            fd.append(tr_["f_most"] - tr_["f_little"])
                        mfd = float(np.average(fd, weights=wts)) if sum(wts) > 0 else NAN
                        agree = float(mfd == mfd and ((ds["label"] == "more_better" and mfd > 0) or (ds["label"] == "more_worse" and mfd < 0)))
                    rows.append(dict(base, claim="dose", eligible=True, label=ds["label"], issued=ds["label"] != "none",
                                     stat=ds["diff"], p=ds["p"], agree=agree))
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------------------------------
# breakdowns (section 10)
# ---------------------------------------------------------------------------------------------------------
def teacher_groups(w):
    """teacher -> dict(usage_family, dose_family, shock: none|recorded|unrecorded, dropped: bool) (truth tables)."""
    cls = w["classes"].set_index("class")
    tt = w["teachers"].set_index("teacher")
    out = {}
    for tid, tab in w["tables"].items():
        n = tab.groupby("class")["n"].sum()
        c = n.idxmax()
        ev = bool(tt.loc[tid, "event"])
        out[tid] = dict(usage_family=str(cls.loc[c, "usage_family"]), dose_family=str(cls.loc[c, "dose_family"]),
                        shock=("none" if not ev else ("recorded" if bool(tt.loc[tid, "event_recorded"]) else "unrecorded")),
                        dropped=bool(tt.loc[tid, "drop_week"] < 99))
    return out


def breakdown(rows, worlds, tg, h, cand, mask, key):
    gmap = {}
    for w in worlds:
        if key == "origin":
            break
        for tid, g in teacher_groups(w).items():
            gmap[(w["name"], tid)] = g[key]
    r = rows[(rows.target == tg) & (rows.h == h) & mask.reindex(rows.index).fillna(False)]
    if key == "origin":
        grp = r.origin
    else:
        grp = pd.Series([gmap.get((a, b)) for a, b in zip(r.world, r.teacher)], index=r.index)
    out = []
    for gv, idx in r.groupby(grp).groups.items():
        sub = rows.loc[idx]
        pivot = sub[sub.model.isin([cand, *F.BASELINES])]
        # per-group mask is "these units"; d vs the best baseline of the group
        w_ = pivot.pivot_table(index=["world", "teacher", "origin"], columns="model", values="ls", aggfunc="first").dropna()
        if cand not in w_ or len(w_) < 5:
            continue
        best = max(F.BASELINES, key=lambda b: w_[b].mean())
        dd = (w_[cand] - w_[best]).to_numpy()
        gg = np.array([f"{a}|{b}" for a, b, _ in w_.index.to_list()])
        d, lo, hi = cluster_boot(dd, gg, 500, BOOT_SEED)
        cm = sub[sub.model == cand]
        out.append(dict(target=tg, h=h, by=key, group=str(gv), n=len(dd), d=d, lo=lo, hi=hi, best=best,
                        cov80=float(cm.cov80.astype(float).mean())))
    return pd.DataFrame(out)


# ---------------------------------------------------------------------------------------------------------
# the registered procedure (also run on dev worlds as a rehearsal)
# ---------------------------------------------------------------------------------------------------------
def _null_pass(sk, cov):
    nf1 = bool(sk["n"] > 0 and sk["d"] >= -0.01 and sk["lo"] >= -0.02)
    c80 = [cov["cov80"]] + ([cov["cov80b"]] if "cov80b" in cov else [])
    c95 = [cov["cov95"]] + ([cov["cov95b"]] if "cov95b" in cov else [])
    nf2 = bool(cov["n"] > 0 and all(0.73 <= v <= 0.87 for v in c80) and all(0.91 <= v <= 0.985 for v in c95))
    return nf1, nf2


def lost_units(worlds, rule, origins=ORIGINS_REG):
    """Units that meet the rule at the origin but whose target block holds no observed unit (dropout / empty block), by
    target, h and origin (survivor bias, section 3). Returns DataFrame(world, target, h, origin, shown, lost)."""
    out = []
    for w in worlds:
        for tg in TARGETS:
            for h in (4, 8):
                for o in origins:
                    if o + h > WEEKS:
                        continue
                    shown = lost = 0
                    for tid, S in w["S"].items():
                        ok, _ = F.unlocked(S["A"], o, tg, h, rule)
                        if not ok:
                            continue
                        shown += 1
                        c = F.block_counts(F.target_counts(F.pooled(S["A"]), tg), o, h)
                        lost += int(c.sum() < 1)
                    out.append(dict(world=w["name"], target=tg, h=h, origin=o, shown=shown, lost=lost))
    return pd.DataFrame(out)


def analyze_worlds(worlds, null_worlds, frozen, out_dir, workers=1, max_teachers=None, log=print, m3_dir=None):
    """The registered evaluation of section 6-9 applied to `worlds` and `null_worlds` with the FROZEN constants."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    spec = frozen["selection"]["spec"]
    rule = frozen["rule"]["rule"]
    chosen = {tg: spec[tg]["chosen"] for tg in TARGETS}
    origins = {o: (4, 8) for o in ORIGINS_REG}
    allw = worlds + null_worlds
    if max_teachers:
        allw = [dict(w, S={k: w["S"][k] for k in sorted(w["S"])[:max_teachers]}) for w in allw]
        worlds, null_worlds = allw[:len(worlds)], allw[len(worlds):]
    # ---- M3 ensembles (checkpoint per world) ----
    m3 = {}
    if any("M3" in spec[tg]["candidates"] for tg in TARGETS):
        for w in allw:
            pth = os.path.join(m3_dir or out_dir, f"m3_{w['name']}.npz")
            if os.path.exists(pth):
                m3.update(load_m3(pth))
                continue
            pairs = [(w["name"], tid, o) for tid in sorted(w["S"]) for o in ORIGINS_REG
                     if F.data_volume(w["S"][tid]["A"], o, "V-IMP")["W"] >= 1]
            log(f"M3 {w['name']}: {len(pairs)} teacher-origins")
            new, sec = compute_m3([w], pairs, None, workers, lambda i, n, t: log(f"  M3 {i}/{n} {t:.0f}s"))
            save_m3(pth, new)
            m3.update(new)
    # ---- unit rows (checkpoint per world) ----
    rows_l = []
    for w in allw:
        pth = os.path.join(out_dir, f"rows_{w['name']}.csv.gz")
        if os.path.exists(pth):
            rows_l.append(pd.read_csv(pth))
            continue
        r = eval_rows([w], origins, spec, m3, workers)
        r.to_csv(pth, index=False)
        rows_l.append(r)
        log(f"rows {w['name']}: {len(r)} ({time.time() - t0:.0f}s)")
    allrows = pd.concat(rows_l, ignore_index=True)
    names_null = {w["name"] for w in null_worlds}
    rows = allrows[~allrows.world.isin(names_null)].reset_index(drop=True)
    nrows = allrows[allrows.world.isin(names_null)].reset_index(drop=True)
    mask, nmask = shown_mask(rows, rule), shown_mask(nrows, rule) if len(nrows) else None
    # ---- verdicts ----
    verdicts, tab = {}, {}
    for tg in TARGETS:
        for h in (4, 8):
            cand = chosen[tg]
            T = dict(candidate=cand, rule=F.rule_for(rule, tg, h))
            sk = skill(rows, tg, h, cand, mask=mask)
            cv = coverage(rows, tg, h, cand, mask)
            rl = reliability(rows, tg, h, cand, mask)
            T.update(skill=sk, coverage=cv, reliability=rl)
            if len(nrows):
                nsk = skill(nrows, tg, h, cand, mask=nmask)
                ncv = coverage(nrows, tg, h, cand, nmask)
                nf1, nf2 = _null_pass(nsk, ncv)
                T.update(null_skill=nsk, null_coverage=ncv, nf1=nf1, nf2=nf2)
            else:
                nf1 = nf2 = False
            cov80 = [cv["cov80"]] + ([cv["cov80b"]] if "cov80b" in cv else [])
            cov95 = [cv["cov95"]] + ([cv["cov95b"]] if "cov95b" in cv else [])
            byw = list(cv["by_world"].values()) + (list(cv.get("by_world_b", {}).values()))
            crit = dict(rule_never=F.rule_for(rule, tg, h) is None, d=sk["d"], lo=sk["lo"], per_world_d=list(sk["per_world"].values()),
                        cov80=cov80, cov95=cov95, cov80_by_world=byw, n_units=sk["n"], n_teachers=sk["n_teachers"],
                        ece=rl["ece"], slope=rl["slope"], nf1=nf1, nf2=nf2)
            v = F.verdict(crit)
            T.update(criteria=crit, verdict=v)
            # Amendment A5: a baseline product (F6) is reported as 'KEEP-EXPERIMENTAL (baseline product)'; ADOPT cannot occur for it
            T["product_label"] = F.product_label(spec[tg]["candidates"].get(cand), cand)
            T["verdict_label"] = F.verdict_label(v["verdict"], cand)
            T["baseline_product"] = bool(F.is_baseline_product(cand, spec[tg]["candidates"].get(cand)))
            verdicts[f"{tg}|{h}"] = v["verdict"]
            tab[f"{tg}|{h}"] = T
            # other candidates and baselines (descriptive)
            T["others"] = {m: dict(skill=skill(rows, tg, h, m, mask=mask), coverage=coverage(rows, tg, h, m, mask))
                           for m in spec[tg]["candidates"] if m != cand}
            T["baselines"] = {b: dict(coverage=coverage(rows, tg, h, b, mask)) for b in F.BASELINES}
    # horizon rule: h = 8 only if h = 4 at least as good
    for tg in TARGETS:
        tab[f"{tg}|8"]["h8_allowed"] = bool(F.horizon_ok(verdicts, tg, 8))
    # ---- claims ----
    claims = {}
    if len(worlds) and rule:
        cl = pd.concat([claim_rows(w, rule, spec, chosen, m3, structured=True) for w in worlds], ignore_index=True)
        ncl = pd.concat([claim_rows(w, rule, spec, chosen, m3, structured=False) for w in null_worlds], ignore_index=True) if null_worlds else pd.DataFrame()
        cl.to_csv(os.path.join(out_dir, "claims_structured.csv.gz"), index=False)
        if len(ncl):
            ncl.to_csv(os.path.join(out_dir, "claims_null.csv.gz"), index=False)
        P = F.FC6["CLAIM_PRECISION"]
        for tg in TARGETS:
            for ct in ("trend", "level", "dose"):
                if (ct != "trend") and tg != "V-IMP":
                    continue
                s = cl[(cl.target == tg) & (cl.claim == ct)] if len(cl) else cl
                iss = s[s.issued] if len(s) else s
                prec = float(iss.agree.mean()) if len(iss) else NAN
                nn = ncl[(ncl.target == tg) & (ncl.claim == ct)] if len(ncl) else ncl
                n32 = nn[nn.origin == 32] if len(nn) else nn
                k32 = int(n32.issued.sum()) if len(n32) else 0
                elig = int(len(n32))
                rate = k32 / elig if elig else NAN
                ub = clopper_pearson_upper(k32, elig) if elig else 1.0
                testable = elig >= 200
                null_pass = bool(testable and rate <= 0.05 and ub <= 0.08)
                thr = P["dose"] if ct == "dose" else P[ct]
                en = bool(verdicts.get(f"{tg}|4") == "ADOPT" and null_pass and prec == prec and prec >= thr)
                claims[f"{tg}|{ct}"] = dict(eligible_null_o32=elig, false_claims_o32=k32, rate=rate, cp_upper=ub, testable=testable,
                                            null_pass=null_pass, precision=prec, n_issued_structured=int(len(iss)),
                                            n_eligible_structured=int(len(s)), enabled=en,
                                            null_by_origin={int(o): dict(n=int(len(g)), issued=int(g.issued.sum())) for o, g in nn.groupby("origin")} if len(nn) else {})
    # ---- breakdowns and descriptive ----
    bd = []
    for tg in TARGETS:
        for h in (4, 8):
            for key in ("usage_family", "dose_family", "shock", "dropped", "origin"):
                try:
                    bd.append(breakdown(rows, worlds, tg, h, chosen[tg], mask, key))
                except Exception as e:                                       # keep the run alive; report
                    log(f"breakdown {tg} {h} {key} failed: {e}")
    bd = pd.concat([b for b in bd if len(b)], ignore_index=True) if bd else pd.DataFrame()
    bd.to_csv(os.path.join(out_dir, "breakdowns.csv"), index=False)
    pooling = {}
    for tg in TARGETS:
        for h in (4, 8):
            r = rows[(rows.target == tg) & (rows.h == h)]
            for a, b, nm, cond in (("M2b", "M1", "M2b_minus_M1_W<=14", r.W <= 14), ("M2a", "M1", "M2a_minus_M1_all", r.W >= 0)):
                w_ = r[cond & r.model.isin([a, b])].pivot_table(index=["world", "teacher", "origin"], columns="model", values="ls",
                                                                aggfunc="first").dropna()
                if a in w_ and b in w_ and len(w_) >= 5:
                    dd = (w_[a] - w_[b]).to_numpy()
                    gg = np.array([f"{x}|{y}" for x, y, _ in w_.index.to_list()])
                    d, lo, hi = cluster_boot(dd, gg, 500, BOOT_SEED)
                    pooling[f"{tg}|{h}|{nm}"] = dict(n=len(dd), d=d, lo=lo, hi=hi)
    shown_vs = {}
    for tg in TARGETS:
        for h in (4, 8):
            for nm, mk in (("shown", mask), ("not_shown", ~mask)):
                cv = coverage(rows, tg, h, chosen[tg], mk)
                sk = skill(rows, tg, h, chosen[tg], mask=mk, bootn=300)
                shown_vs[f"{tg}|{h}|{nm}"] = dict(n=cv["n"], d=sk["d"], cov80=cv["cov80"], cov95=cv["cov95"])
    secondary = {}
    for tg in TARGETS:
        for h in (4, 8):
            sh = rows[(rows.target == tg) & (rows.h == h) & mask.reindex(rows.index).fillna(False)]
            if len(sh):
                g = sh.groupby("model")[["crps", "mae_obs", "mae_lat", "width80", "ls"]].mean()
                secondary[f"{tg}|{h}"] = {m: {k: float(v) for k, v in r.items()} for m, r in g.iterrows()}
    lost = lost_units(allw, rule)
    lost.to_csv(os.path.join(out_dir, "lost_units.csv"), index=False)
    lost = {f"{t}|{h}|{o}": dict(shown=int(g.shown.sum()), lost=int(g.lost.sum())) for (t, h, o), g in lost.groupby(["target", "h", "origin"])}
    verdict_labels = {k: T["verdict_label"] for k, T in tab.items()}
    summary = dict(verdict_labels=verdict_labels, secondary=secondary, lost_units=lost, disclaimer=DISCLAIMER, verdicts=verdicts, claims_enabled={k: v["enabled"] for k, v in claims.items()},
                   targets=tab, claims=claims, pooling=pooling, shown_vs_not_shown=shown_vs, chosen=chosen,
                   worlds=[w["name"] for w in worlds], null_worlds=[w["name"] for w in null_worlds],
                   n_rows=int(len(allrows)), seconds=time.time() - t0)
    json.dump(F._enc(summary), open(os.path.join(out_dir, "summary.json"), "w"), indent=2, sort_keys=True, default=str)
    log("verdicts: " + json.dumps(verdicts))
    return summary


def analyze_final(data_root, results_root, seeds, null_seed, workers=1, max_teachers=None, log=print):
    """THE registered run (one go): seeds 7101-7105 + null 7199 with the frozen constants (Amendment M)."""
    from . import devstudy_v6 as D
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    D.check_amendment_m(root)
    frozen = F.load_frozen(os.path.join(root, "results_v6", "dev"))
    pre = {f: sha256_file(os.path.join(root, "src", "rcl", f)) for f in D.V5_FROZEN}
    ws = [load_world(os.path.join(data_root, world_name(s, False))) for s in seeds]
    nws = [load_world(os.path.join(data_root, world_name(null_seed, True)))] if null_seed is not None and null_seed >= 0 else []
    summ = analyze_worlds(ws, nws, frozen, results_root, workers, max_teachers, log)
    post = {f: sha256_file(os.path.join(root, "src", "rcl", f)) for f in D.V5_FROZEN}
    summ["integrity"] = dict(v5_files_unchanged=bool(pre == post), sha256_src=D.src_hashes(os.path.join(root, "src", "rcl")),
                             sha256_20b=sha256_file(os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")),
                             sha256_selection=sha256_file(os.path.join(root, "results_v6", "dev", "selection.json")),
                             sha256_mindata=sha256_file(os.path.join(root, "results_v6", "dev", "mindata_rule.json")))
    json.dump(F._enc(summ), open(os.path.join(results_root, "summary.json"), "w"), indent=2, sort_keys=True, default=str)
    return summ
