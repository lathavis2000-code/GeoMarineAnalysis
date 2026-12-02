"""v6 development phase on DEV seeds only (docs/20b sections 4, 5, 5.1): calibration and model selection, the learning-curve
study, the minimum-data rule search, the frozen files and Amendment M. SYNTHETIC. No registered seed is touched here.

    calibrate(...)  -> results_v6/dev/selection.json  (+ calibration_grid.csv, m3_cache.npz)
    learning(...)   -> results_v6/dev/mindata_rule.json, 20c tables, thinning csv/figures
    append_amendment_m(...) -> appends the dated Amendment M to docs/20b (once)
"""
from __future__ import annotations

import json
import math
import os
import time

import numpy as np
import pandas as pd

from . import evaluate_v6 as E
from . import forecast_v6 as F
from .evaluate_v5 import cluster_boot
from .forecast_v6 import CI, INF, TARGETS
from .schema import DISCLAIMER

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SEL_ORIGINS = (16, 20, 24, 28)
LEARN_ORIGINS = tuple(range(8, 33, 2))
NAN = float("nan")
MARGIN = 0.005
THIN_WINDOWS = (6, 8, 10, 12, 16, 24)
THIN_Q = (0.6, 0.4, 0.25)


def _lg(x):
    return math.lgamma(x)


def ls_fast(alpha, c, tg):
    """Same number as forecast_v6.logscore for a closed-form (alpha) predictive, without building the pmf."""
    A = float(alpha.sum())
    n = float(c.sum())
    if A > F.BIG:
        p = alpha / A
        if tg == "V-IMP":
            return float((c * np.log(p)).sum() / n)
        return _lg(n + 1) - _lg(c[0] + 1) - _lg(c[1] + 1) + float((c * np.log(p)).sum())
    if tg == "V-IMP":
        return (_lg(A) - _lg(A + n) + sum(_lg(a + x) - _lg(a) for a, x in zip(alpha, c))) / n
    a, b = float(alpha[0]), float(alpha[1])
    y = float(c[0])
    return (_lg(n + 1) - _lg(y + 1) - _lg(n - y + 1) + _lg(a + y) + _lg(b + n - y) - _lg(a + b + n)
            - (_lg(a) + _lg(b) - _lg(a + b)))


# ---------------------------------------------------------------------------------------------------------
# selection units
# ---------------------------------------------------------------------------------------------------------
def build_units(worlds, origins=SEL_ORIGINS, floor=None, targets=TARGETS):
    floor = floor or F.FC6["FLOOR"]
    out = {tg: [] for tg in targets}
    for w in worlds:
        for tid in sorted(w["S"]):
            A = w["S"][tid]["A"]
            for o in origins:
                for tg in targets:
                    v = F.data_volume(A, o, tg)
                    if not (v["W"] >= floor["W"] and v["S8"] >= floor["S8"] and v["F"]
                            and (tg == "V-USE" or v["R12"] >= floor["R12"])):
                        continue
                    cnt = F.target_counts(F.pooled(A), tg)
                    cells = F.target_counts(A, tg)
                    pis = E._school_prior(w, tg, tid, o - 1)
                    for h in (4, 8):
                        if o + h > E.WEEKS:
                            continue
                        c = F.block_counts(cnt, o, h)
                        if c.sum() < 1:
                            continue
                        out[tg].append(dict(world=w["name"], tid=tid, o=o, h=h, A=A, cnt=cnt, cells=cells, pis=pis, c=c,
                                            grp=f"{w['name']}|{tid}"))
    return out


def _best_phi(ls_by_phi, hs):
    """ls_by_phi (n_phi, n_units). Choose phi per horizon by max mean; ties -> first listed. Returns (idx4, idx8, ls vector)."""
    best, vec = {}, np.zeros(ls_by_phi.shape[1])
    for h in (4, 8):
        m = hs == h
        if not m.any():
            best[h] = 0
            continue
        means = ls_by_phi[:, m].mean(axis=1)
        k = 0
        for i in range(1, len(means)):
            if means[i] > means[k] + 1e-12:
                k = i
        best[h] = k
        vec[m] = ls_by_phi[k, m]
    return best[4], best[8], vec


def _grid_scores(units, tg, alpha_fn, phis):
    """ls (n_phi, n_units) for one parameter combination."""
    L = np.zeros((len(phis), len(units)))
    for i, u in enumerate(units):
        a = alpha_fn(u)
        for k, phi in enumerate(phis):
            L[k, i] = ls_fast(F.cap_alpha(a, phi), u["c"], tg)
    return L


def _combos(model, base="M1", a4=True):
    """Parameter grids of 20b section 4. a4=True adds the Amendment A4 half-lives (1, 2) and the hard 6-week window to the H
    grid (listed after the old values, so ties keep the old value); a4=False is the original grid."""
    G = dict(F.FC6, H_GRID=F.h_grid(a4))
    if model == "M1":
        return [dict(H=H, kappa=k) for H in G["H_GRID"] for k in G["KAPPA_GRID"]]
    if model == "M2a":
        return [dict(H=H, kappa=k, kappa_p=kp) for H in G["H_GRID"] for k in G["KAPPA_GRID"] for kp in G["KAPPA_P_GRID"]]
    if model == "M2b":
        if base == "M2a":
            return [dict(H=H, kappa=k, kappa_p=kp, kappa_s=ks, base="M2a") for H in G["H_GRID"] for k in G["KAPPA_GRID"]
                    for kp in G["KAPPA_P_GRID"] for ks in G["KAPPA_S_GRID"]]
        return [dict(H=H, kappa=k, kappa_s=ks, base="M1") for H in G["H_GRID"] for k in G["KAPPA_GRID"]
                for ks in G["KAPPA_S_GRID"]]
    raise ValueError(model)


def fit_family(units, tg, model, base="M1", log=None, a4=True):
    """Joint search over the family's grid (ties -> first listed), phi per horizon. Returns dict(par, ls (units), score, table)."""
    hs = np.array([u["h"] for u in units])
    phis = F.FC6["PHI_GRID"]
    best, table = None, []
    for par in _combos(model, base, a4):
        L = _grid_scores(units, tg, lambda u, par=par: F.model_alpha(model, u["A"], u["o"], tg, par, u["pis"], u["cnt"], u["cells"]),
                         phis)
        i4, i8, vec = _best_phi(L, hs)
        sc = float(vec.mean())
        table.append(dict(model=model, target=tg, **{k: v for k, v in par.items()}, phi4=phis[i4], phi8=phis[i8], score=sc))
        if best is None or sc > best["score"] + 1e-12:
            best = dict(par=dict(par, phi4=phis[i4], phi8=phis[i8]), ls=vec, score=sc)
    best["table"] = table
    return best


def fit_baseline(units, tg, name):
    hs = np.array([u["h"] for u in units])
    phis = F.FC6["PHI_GRID"]
    L = np.zeros((len(phis), len(units)))
    for i, u in enumerate(units):
        for k, phi in enumerate(phis):
            pred = F.baseline_predict(name, u["cnt"], u["o"], u["h"], phi, tg)
            L[k, i] = ls_fast(pred.par, u["c"], tg)
    i4, i8, vec = _best_phi(L, hs)
    return dict(par=dict(phi4=phis[i4], phi8=phis[i8]), ls=vec, score=float(vec.mean()))


def fit_f6(units, tg):
    """Amendment A5 member F6 (Trail6's point forecast, Beta(1,1) prior, last 6 weeks): only its phi_4, phi_8 are calibrated, by the
    same rule as every other member (max mean exact log score per horizon, ties -> first listed). Returns the fit_family layout."""
    hs = np.array([u["h"] for u in units])
    phis = F.FC6["PHI_GRID"]
    L = _grid_scores(units, tg, lambda u: F.model_alpha(F.F6, u["A"], u["o"], tg, {}, u["pis"], u["cnt"], u["cells"]), phis)
    i4, i8, vec = _best_phi(L, hs)
    sc = float(vec.mean())
    return dict(par=dict(phi4=phis[i4], phi8=phis[i8]), ls=vec, score=sc,
                table=[dict(model=F.F6, target=tg, phi4=phis[i4], phi8=phis[i8], score=sc)])


def _diff_ci(a, b, grp):
    d = a - b
    m, lo, hi = cluster_boot(d, np.array(grp), E.BOOT_N, E.BOOT_SEED)
    return float(m), float(lo), float(hi)


def m3_pairs(units):
    return sorted({(u["world"], u["tid"], u["o"]) for u in units})


def calibrate(worlds, out_dir, workers=4, log=print, m3_cache=None, max_teachers=None, a4=True, a5=True):
    """Dev calibration and model selection (docs/20b section 4). Writes selection.json. a5=False (with a4=True) reproduces the
    Amendment A4 files byte for byte; a5=True adds the F6 candidate to V-USE and V-HEAVY (20b 15.5)."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    if max_teachers:
        worlds = [dict(w, S={k: w["S"][k] for k in sorted(w["S"])[:max_teachers]}) for w in worlds]
    units = build_units(worlds)
    log("selection-window units: " + ", ".join(f"{tg} {len(u)}" for tg, u in units.items()))
    # ---- M3 ensembles for V-IMP (expensive, cached) ----
    m3 = {}
    cache_path = os.path.join(out_dir, "m3_cache.npz")
    if m3_cache is None and os.path.exists(cache_path):
        m3 = E.load_m3(cache_path)
        log(f"loaded M3 cache ({len(m3)} teacher-origins)")
    pairs = [p for p in m3_pairs(units["V-IMP"]) if p not in m3]
    if pairs:
        log(f"M3: {len(pairs)} teacher-origins on {workers} workers")
        new, sec = E.compute_m3(worlds, pairs, None, workers, lambda i, n, t: log(f"  M3 {i}/{n} {t:.0f}s"))
        m3.update(new)
        E.save_m3(cache_path, m3)
        log(f"  M3 done in {sec:.0f}s")
    spec, targets, ranking, grid_rows, comps = {}, {}, {}, [], []
    for tg in TARGETS:
        U = units[tg]
        grp = [u["grp"] for u in U]
        res = {}
        res["M1"] = fit_family(U, tg, "M1", a4=a4)
        res["M2a"] = fit_family(U, tg, "M2a", a4=a4)
        champ, cname = res["M1"], "M1"
        # champion-challenger in simplicity order
        def challenge(ch, name, champ, cname):
            d, lo, hi = _diff_ci(ch["ls"], champ["ls"], grp)
            comps.append(dict(target=tg, challenger=name, champion=cname, diff=d, lo=lo, hi=hi,
                              replaced=bool(d > MARGIN and lo > 0)))
            return (ch, name) if (d > MARGIN and lo > 0) else (champ, cname)
        champ, cname = challenge(res["M2a"], "M2a", champ, cname)
        base = "M2a" if cname == "M2a" else "M1"
        res["M2b"] = fit_family(U, tg, "M2b", base=base, a4=a4)
        champ, cname = challenge(res["M2b"], "M2b", champ, cname)
        if tg == "V-IMP":
            Uk = [u for u in U if m3.get((u["world"], u["tid"], u["o"]))]
            keep = np.array([i for i, u in enumerate(U) if m3.get((u["world"], u["tid"], u["o"]))])
            best = None
            for c in F.FC6["INFLATION_GRID"]:
                v = np.array([E.logscore_unit_m3(m3[(u["world"], u["tid"], u["o"])][u["h"]], c, u["c"]) for u in Uk])
                sc = float(v.mean())
                grid_rows.append(dict(model="M3", target=tg, c=c, score=sc))
                if best is None or sc > best["score"] + 1e-12:
                    best = dict(par=dict(c=c), ls=v, score=sc)
            # common units for the comparison with the champion
            ls_champ = champ["ls"][keep]
            d, lo, hi = _diff_ci(best["ls"], ls_champ, [grp[i] for i in keep])
            comps.append(dict(target=tg, challenger="M3", champion=cname, diff=d, lo=lo, hi=hi,
                              replaced=bool(d > MARGIN and lo > 0), n_units=int(len(keep))))
            res["M3"] = best
            if d > MARGIN and lo > 0:
                champ, cname = best, "M3"
        if a5 and tg in F.FC6["A5"]["targets"]:
            # Amendment A5: F6 is the simplest candidate (a flat recent average). The winner of the unchanged M-family chain above
            # replaces it only by the same rule as every other replacement (better by > 0.005 nats AND cluster lower bound > 0).
            res["F6"] = fit_f6(U, tg)
            champ, cname = challenge(champ, cname, res["F6"], "F6")
        bl = {b: fit_baseline(U, tg, b) for b in F.BASELINES}
        best_bl = max(bl, key=lambda b: bl[b]["score"])
        spec[tg] = dict(candidates={m: r["par"] for m, r in res.items()}, baselines={b: r["par"] for b, r in bl.items()},
                        chosen=cname)
        targets[tg] = dict(model=cname, params=res[cname]["par"])
        ranking[tg] = dict(scores={**{m: r["score"] for m, r in res.items()}, **{b: r["score"] for b, r in bl.items()}},
                           best_baseline=best_bl, chosen=cname, n_units=len(U),
                           n_teachers=len(set(grp)), chosen_minus_best_baseline=float(res[cname]["score"] - bl[best_bl]["score"])
                           if cname != "M3" else float(res["M3"]["score"] - bl[best_bl]["score"]))
        for m in ("M1", "M2a", "M2b") + (("F6",) if "F6" in res else ()):
            grid_rows.extend(res[m]["table"])
        log(f"{tg}: chosen {cname} {res[cname]['par']}  score {res[cname]['score']:.4f}  best baseline {best_bl} {bl[best_bl]['score']:.4f}")
    sel = dict(disclaimer=DISCLAIMER, selection_origins=list(SEL_ORIGINS), floor=F.FC6["FLOOR"], spec=spec, targets=targets,
               ranking=ranking, comparisons=comps, margin=MARGIN)
    if a4:                                                            # old files (a4=False) stay byte-identical to Amendment M's
        sel["amendment_a4"] = dict(h_grid=list(F.h_grid(True)), note="20b section 15.3: H in {1, 2} and the hard 6-week window added to M1's H grid")
    if a5:
        sel["amendment_a5"] = dict(candidate=F.F6, targets=list(F.FC6["A5"]["targets"]),
                                   note="20b section 15.5: F6 (Trail6's point forecast, own phi) added to the V-USE and V-HEAVY candidates; "
                                        "it is the simplest candidate and is replaced only by the usual rule")
    json.dump(F._enc(sel), open(os.path.join(out_dir, "selection.json"), "w"), indent=2, sort_keys=True)
    pd.DataFrame(grid_rows).to_csv(os.path.join(out_dir, "calibration_grid.csv"), index=False)
    json.dump(dict(calibrate_seconds=time.time() - t0), open(os.path.join(out_dir, "timings_calibrate.json"), "w"))
    return sel


# ---------------------------------------------------------------------------------------------------------
# learning-curve study and rule search
# ---------------------------------------------------------------------------------------------------------
def _bins(col, edges):
    return pd.cut(col, bins=edges, right=False)


def natural_curves(rows, chosen, out_dir):
    """Step 1: d, coverage and ECE in bins of W, S8, R12 (natural dev units, structured worlds)."""
    out = []
    W_edges = [8, 10, 12, 14, 18, 24, 99]
    S_edges = [0, 10, 15, 20, 30, 40, 60, 999]
    R_edges = [0, 10, 15, 20, 30, 40, 999]
    for tg in TARGETS:
        m = chosen[tg]
        for h in (4, 8):
            r = rows[(rows.target == tg) & (rows.h == h) & (rows.variant == "none")]
            w = r[r.model.isin([m, *F.BASELINES])].pivot_table(index=["world", "teacher", "origin"], columns="model", values="ls",
                                                               aggfunc="first").dropna()
            if m not in w:
                continue
            meta = r[r.model == m].set_index(["world", "teacher", "origin"])
            for var, edges in (("W", W_edges), ("S8", S_edges), ("R12", R_edges)):
                if var == "R12" and tg == "V-USE":
                    continue
                mm = meta.loc[w.index]
                cut = pd.cut(mm[var], edges, right=False)
                for b, idx in mm.groupby(cut, observed=True).groups.items():
                    ww = w.loc[idx]
                    if len(ww) < 10:
                        continue
                    best = max(F.BASELINES, key=lambda x: ww[x].mean())
                    dd = (ww[m] - ww[best]).to_numpy()
                    grp = np.array([f"{a}|{bq}" for a, bq, _ in ww.index.to_list()])
                    dm, lo, hi = cluster_boot(dd, grp, 500, E.BOOT_SEED)
                    out.append(dict(target=tg, h=h, var=var, bin=str(b), n=len(ww), teachers=len(set(grp)), d=dm, lo=lo, hi=hi,
                                    cov80=float(mm.loc[idx, "cov80"].astype(float).mean()),
                                    cov95=float(mm.loc[idx, "cov95"].astype(float).mean()),
                                    width80=float(mm.loc[idx, "width80"].mean()), best_baseline=best))
    df = pd.DataFrame(out)
    df.to_csv(os.path.join(out_dir, "natural_curves.csv"), index=False)
    return df


def rule_search(rows, chosen, log=print, bootn=1000):
    """Step 3 of 5.1: feasibility over the grid on natural dev units (structured worlds, all learning-curve origins)."""
    G = F.FC6["RULE_GRID"]
    res, tables = {}, []
    for tg in TARGETS:
        m = chosen[tg]
        for h in (4, 8):
            r = rows[(rows.target == tg) & (rows.h == h) & (rows.variant == "none") & (~rows.world.str.startswith("null"))]
            r = r[r.model.isin([m, *F.BASELINES])]
            w = r.pivot_table(index=["world", "teacher", "origin"], columns="model", values="ls", aggfunc="first").dropna()
            if m not in w or not len(w):
                res[f"{tg}|{h}"] = None
                continue
            meta = r[r.model == m].set_index(["world", "teacher", "origin"]).loc[w.index]
            Wv, Sv, Rv, Fv = (meta[c].to_numpy() for c in ("W", "S8", "R12", "F"))
            grp = np.array([f"{a}|{b}" for a, b, _ in w.index.to_list()])
            gid = pd.factorize(grp)[0]
            L = {k: w[k].to_numpy() for k in w.columns}
            c80, c95 = meta["cov80"].to_numpy(float), meta["cov95"].to_numpy(float)
            c80b = meta["cov80b"].to_numpy(float) if tg == "V-IMP" else c80
            c95b = meta["cov95b"].to_numpy(float) if tg == "V-IMP" else c95
            pts = []
            r_grid = (0,) if tg == "V-USE" else G["R12"]
            for Wt in G["W"]:
                for St in G["S8"]:
                    for Rt in r_grid:
                        cost = Wt / 12 + St / 30 + (Rt / 30 if tg != "V-USE" else 0)
                        pts.append((cost, -Wt, Wt, St, Rt))
            pts.sort()
            feas = None
            for cost, _, Wt, St, Rt in pts:
                mk = (Wv >= Wt) & (Sv >= St) & Fv.astype(bool) & (Rv >= Rt)
                n = int(mk.sum())
                nt = int(len(set(gid[mk]))) if n else 0
                rec = dict(target=tg, h=h, W=Wt, S8=St, R12=Rt, cost=cost, n=n, teachers=nt)
                if n >= 150 and nt >= 60:
                    cv = [float(c80[mk].mean()), float(c95[mk].mean()), float(c80b[mk].mean()), float(c95b[mk].mean())]
                    ok_cov = 0.74 <= cv[0] <= 0.86 and 0.92 <= cv[1] <= 0.98 and 0.74 <= cv[2] <= 0.86 and 0.92 <= cv[3] <= 0.98
                    best = max(F.BASELINES, key=lambda b: L[b][mk].mean())
                    dd = L[m][mk] - L[best][mk]
                    rec.update(cov80=cv[0], cov95=cv[1], cov80b=cv[2], cov95b=cv[3], d=float(dd.mean()), best=best, ok_cov=bool(ok_cov))
                    if ok_cov and dd.mean() >= 0:
                        dm, lo, hi = cluster_boot(dd, grp[mk], bootn, E.BOOT_SEED)
                        rec.update(lo=lo, feasible=bool(lo >= -0.01))
                        if lo >= -0.01 and feas is None:
                            feas = dict(W=Wt, S8=St, R12=(Rt if tg != "V-USE" else None), cost=cost, n=n, teachers=nt, d=dm, lo=lo,
                                        cov80=cv[0], cov95=cv[1])
                tables.append(rec)
            res[f"{tg}|{h}"] = feas
            log(f"  rule {tg} h={h}: " + (f"W {feas['W']} S8 {feas['S8']} R12 {feas['R12']} (n {feas['n']}, d {feas['d']:+.3f})"
                                           if feas else "no feasible point -> never"))
    return res, pd.DataFrame(tables)


def _step_up(grid, v):
    i = list(grid).index(v)
    return grid[min(i + 1, len(grid) - 1)]


def finalize_rule(feas):
    """Step 4 (one-step safety) -> {target: {"4": {...}|None, "8": ...}}."""
    G = F.FC6["RULE_GRID"]
    rule = {}
    for tg in TARGETS:
        rule[tg] = {}
        for h in (4, 8):
            f = feas.get(f"{tg}|{h}")
            if f is None:
                rule[tg][str(h)] = None
                continue
            r = dict(W=_step_up(G["W"], f["W"]), S8=_step_up(G["S8"], f["S8"]))
            if tg != "V-USE":
                r["R12"] = _step_up(G["R12"], f["R12"])
            rule[tg][str(h)] = r
    return rule


def rule_text(rule):
    """Plain-words rule from the JSON (one template, so the app and the docs cannot disagree)."""
    def line(tg, h):
        r = rule[tg][str(h)]
        if r is None:
            return f"{h} weeks: not available"
        s = f"{h} weeks: {r['W']} weeks logged, {int(r['S8'])} lessons in the last 8 weeks"
        if tg != "V-USE":
            s += f", {int(r['R12'])} ratings in the last 12 weeks" if tg == "V-IMP" else f", {int(r['R12'])} intensity answers in the last 12 weeks"
        return s + ", and you logged this week or last week"
    names = {"V-USE": "How much AI", "V-IMP": "How it seemed", "V-HEAVY": "Most of the lesson"}
    return {names[tg]: [line(tg, 4), line(tg, 8)] for tg in TARGETS}


def reachability(worlds, rule, chosen_origins=(12, 16, 20, 24, 32)):
    out = []
    for w in worlds:
        for tg in TARGETS:
            for h in (4, 8):
                for o in chosen_origins:
                    active = ok = 0
                    for tid, S in w["S"].items():
                        v = F.data_volume(S["A"], o, tg)
                        if v["W"] == 0:
                            continue
                        active += 1
                        okk, _ = F.unlocked(S["A"], o, tg, h, rule)
                        ok += int(okk)
                    out.append(dict(world=w["name"], target=tg, h=h, origin=o, active=active, unlocked=ok,
                                    share=ok / active if active else NAN))
    return pd.DataFrame(out)


def learning(worlds, null_worlds, sel, out_dir, workers=4, log=print, thin=True, thin_teachers=None, m3_cache_path=None,
             doc_path=None):
    """Learning-curve study and rule search (docs/20b section 5.1). Writes mindata_rule.json and the 20c tables."""
    os.makedirs(out_dir, exist_ok=True)
    t0 = time.time()
    spec = F._dec(sel)["spec"]
    chosen = {tg: spec[tg]["chosen"] for tg in TARGETS}
    origins = {o: (4, 8) for o in LEARN_ORIGINS}
    allw = worlds + null_worlds
    m3 = None
    if "M3" in chosen.values():
        cache = m3_cache_path or os.path.join(out_dir, "m3_cache_learning.npz")
        m3 = E.load_m3(cache) if os.path.exists(cache) else {}
        need = []
        for w in allw:
            for tid in sorted(w["S"]):
                for o in LEARN_ORIGINS:
                    v = F.data_volume(w["S"][tid]["A"], o, "V-IMP")
                    if v["W"] >= 1 and (w["name"], tid, o) not in m3:
                        need.append((w["name"], tid, o))
        if need:
            log(f"M3 learning-curve ensembles: {len(need)}")
            new, sec = E.compute_m3(allw, need, None, workers, lambda i, n, t: log(f"  M3 {i}/{n} {t:.0f}s"))
            m3.update(new)
            E.save_m3(cache, m3)
    models = sorted(set(chosen.values()))
    rows = E.eval_rows(allw, origins, spec, m3, workers, models=models, progress=lambda i, n, t: log(f"  rows {i}/{n} {t:.0f}s"))
    rows.to_csv(os.path.join(out_dir, "learning_rows.csv.gz"), index=False)
    # restrict the model rows to the chosen model of each target
    keep = rows.apply(lambda r: r.model in F.BASELINES or r.model == chosen[r.target], axis=1)
    rows = rows[keep].reset_index(drop=True)
    log(f"learning-curve rows: {len(rows)} in {time.time() - t0:.0f}s")
    structured = rows[~rows.world.str.startswith("null")]
    curves = natural_curves(structured, chosen, out_dir)
    feas, table = rule_search(rows, chosen, log)
    table.to_csv(os.path.join(out_dir, "rule_search_grid.csv"), index=False)
    rule = finalize_rule(feas)
    # ---- controlled thinning (diagnostic only) ----
    thin_df = None
    if thin:
        variants = [("window", wv) for wv in THIN_WINDOWS] + [("q", q) for q in THIN_Q]
        tw = [dict(w, S={k: w["S"][k] for k in sorted(w["S"])[:thin_teachers]}) if thin_teachers else w for w in worlds]
        th_models = [chosen[tg] if chosen[tg] != "M3" else "M1" for tg in TARGETS]
        sp2 = {tg: dict(spec[tg], chosen=chosen[tg] if chosen[tg] != "M3" else "M1") for tg in TARGETS}
        thin_df = E.eval_rows(tw, {o: (4, 8) for o in (12, 16, 20, 24, 28)}, spec, None, workers, variants=variants,
                              models=sorted(set(th_models)), progress=lambda i, n, t: log(f"  thin {i}/{n} {t:.0f}s"))
        base_df = E.eval_rows(tw, {o: (4, 8) for o in (12, 16, 20, 24, 28)}, spec, None, workers, variants=(("none",),),
                              models=sorted(set(th_models)))
        thin_df = pd.concat([base_df, thin_df], ignore_index=True)
        thin_df = thin_df[thin_df.apply(lambda r: r.model in F.BASELINES or r.model == (chosen[r.target] if chosen[r.target] != "M3" else "M1"), axis=1)]
        thin_summary = thinning_summary(thin_df, {tg: (chosen[tg] if chosen[tg] != "M3" else "M1") for tg in TARGETS})
        thin_summary.to_csv(os.path.join(out_dir, "thinning.csv"), index=False)
        try:
            thinning_figs(thin_summary, curves, out_dir)
        except Exception as e:                                               # figures are secondary
            log(f"  figure error: {e}")
    # ---- rule checks (5.5) ----
    checks = rule_checks(rows, rule, chosen)
    reach = reachability(worlds, rule)
    reach.to_csv(os.path.join(out_dir, "reachability.csv"), index=False)
    null_reach = reachability(null_worlds, rule) if null_worlds else None
    if null_reach is not None:
        null_reach.to_csv(os.path.join(out_dir, "reachability_null.csv"), index=False)
    power = power_note(rows, rule, chosen)
    out = dict(disclaimer=DISCLAIMER, rule=rule, F_weeks=F.FC6["F_WEEKS"], feasible_before_safety=feas, chosen_models=chosen,
               dose_claim=dict(min_each=F.FC6["CLAIM"]["dose"]["min_each"]), text=rule_text(rule),
               grids=F.FC6["RULE_GRID"], origins=list(LEARN_ORIGINS), rule_checks=checks, power=power,
               reach_share=_reach_summary(reach), reach_share_null=_reach_summary(null_reach) if null_reach is not None else None)
    json.dump(F._enc(out), open(os.path.join(out_dir, "mindata_rule.json"), "w"), indent=2, sort_keys=True)
    json.dump(dict(learning_seconds=time.time() - t0), open(os.path.join(out_dir, "timings_learning.json"), "w"))
    write_20c(out, curves, thin_df is not None, doc_path or os.path.join(_ROOT, "docs", "20c_V6_MINDATA_RULE.md"))
    return out


def _reach_summary(df):
    g = df.groupby(["target", "h", "origin"]).apply(lambda x: float(x.unlocked.sum() / max(x.active.sum(), 1)), include_groups=False)
    return {f"{t}|{h}|{o}": v for (t, h, o), v in g.items()}


def rule_checks(rows, rule, chosen):
    """5.5: coverage and d of units BELOW and ABOVE the rule (structured), and in the dev null world."""
    out = {}
    for tg in TARGETS:
        for h in (4, 8):
            r = rows[(rows.target == tg) & (rows.h == h) & (rows.variant == "none")]
            for part, sub in (("structured", r[~r.world.str.startswith("null")]), ("null", r[r.world.str.startswith("null")])):
                if not len(sub):
                    continue
                sk = rows_skill(sub, tg, chosen[tg], rule)
                out[f"{tg}|{h}|{part}"] = sk
    return out


def rows_skill(sub, tg, m, rule):
    mask = E.shown_mask(sub, rule)
    h = int(sub.h.iloc[0])
    res = {}
    for name, mk in (("shown", mask), ("below_rule", ~mask)):
        sk = E.skill(sub, tg, h, m, mask=mk, bootn=300)
        cv = E.coverage(sub, tg, h, m, mk)
        res[name] = dict(n=sk["n"], d=sk["d"], lo=sk["lo"], cov80=cv["cov80"], cov95=cv["cov95"])
    return res


def power_note(rows, rule, chosen):
    out = {}
    for tg in TARGETS:
        for h in (4, 8):
            r = rows[(rows.target == tg) & (rows.h == h) & (rows.variant == "none") & (~rows.world.str.startswith("null"))]
            if not len(r) or F.rule_for(rule, tg, h) is None:
                continue
            mk = E.shown_mask(r, rule)
            sk = E.skill(r, tg, h, chosen[tg], mask=mk, bootn=500)
            if sk["n"] == 0:
                continue
            se = (sk["hi"] - sk["lo"]) / (2 * 1.96)
            nt = sk["n_teachers"]
            out[f"{tg}|{h}"] = dict(n=sk["n"], teachers=nt, d=sk["d"], se=se, se_at_500=se * math.sqrt(max(nt, 1) / 500.0),
                                    detectable_d_at_500=1.96 * se * math.sqrt(max(nt, 1) / 500.0))
    return out


def thinning_summary(df, chosen):
    out = []
    for (tg, h, var), g in df.groupby(["target", "h", "variant"]):
        m = chosen[tg]
        w = g[g.model.isin([m, *F.BASELINES])].pivot_table(index=["world", "teacher", "origin"], columns="model", values="ls",
                                                           aggfunc="first").dropna()
        if m not in w or len(w) < 30:
            continue
        meta = g[g.model == m].set_index(["world", "teacher", "origin"]).loc[w.index]
        best = max(F.BASELINES, key=lambda b: w[b].mean())
        out.append(dict(target=tg, h=h, variant=var, n=len(w), d=float((w[m] - w[best]).mean()), best=best,
                        ls=float(w[m].mean()), cov80=float(meta.cov80.astype(float).mean()), cov95=float(meta.cov95.astype(float).mean()),
                        width80=float(meta.width80.mean()), W=float(meta.W.mean()), S8=float(meta.S8.mean()), R12=float(meta.R12.mean())))
    return pd.DataFrame(out)


def thinning_figs(thin, curves, out_dir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fd = os.path.join(out_dir, "figures")
    os.makedirs(fd, exist_ok=True)
    for h in (4, 8):
        fig, ax = plt.subplots(1, 3, figsize=(11, 3.4))
        for tg, col in zip(TARGETS, ("#1b6ca8", "#c8553d", "#6a994e")):
            t = thin[(thin.target == tg) & (thin.h == h)].sort_values("W")
            ax[0].plot(t.W, t.d, "o-", color=col, label=tg)
            ax[1].plot(t.W, t.cov80, "o-", color=col)
            ax[2].plot(t.W, t.width80, "o-", color=col)
        ax[0].axhline(0, color="grey", lw=.6); ax[0].set_title(f"d vs best baseline (h={h})"); ax[0].set_xlabel("mean weeks logged W")
        ax[1].axhline(0.8, color="grey", lw=.6); ax[1].set_title("80% coverage"); ax[1].set_xlabel("W")
        ax[2].set_title("80% width"); ax[2].set_xlabel("W")
        ax[0].legend(fontsize=7)
        fig.suptitle("SYNTHETIC controlled thinning (diagnostic only). Research prototype, not validated.", fontsize=8)
        fig.tight_layout()
        fig.savefig(os.path.join(fd, f"thinning_h{h}.png"), dpi=110)
        plt.close(fig)
    if curves is not None and len(curves):
        for var in ("W", "S8", "R12"):
            fig, ax = plt.subplots(1, 2, figsize=(9, 3.2))
            for tg, col in zip(TARGETS, ("#1b6ca8", "#c8553d", "#6a994e")):
                c = curves[(curves["var"] == var) & (curves.target == tg) & (curves.h == 4)]
                if len(c):
                    ax[0].errorbar(range(len(c)), c.d, yerr=[c.d - c.lo, c.hi - c.d], fmt="o-", color=col, label=tg, capsize=2)
                    ax[1].plot(range(len(c)), c.cov80, "o-", color=col)
                    ax[0].set_xticks(range(len(c))); ax[0].set_xticklabels(c.bin, rotation=45, fontsize=6)
            ax[0].axhline(0, color="grey", lw=.6); ax[0].set_title(f"natural d by {var} (h=4)"); ax[0].legend(fontsize=7)
            ax[1].axhline(0.8, color="grey", lw=.6); ax[1].set_title("80% coverage")
            fig.suptitle("SYNTHETIC natural dev units. Research prototype, not validated.", fontsize=8)
            fig.tight_layout()
            fig.savefig(os.path.join(fd, f"natural_{var}.png"), dpi=110)
            plt.close(fig)


def write_20c(rule_json, curves, has_thin, path):
    L = ["# 20c V6 MINIMUM-DATA RULE (generated from results_v6/dev/mindata_rule.json)", "",
         "SYNTHETIC DATA. Research prototype, not validated. Dev seeds 7001-7003 / 7099 only; thresholds are lower bounds for real "
         "teachers (docs/20b section 11.7). Impressions, not test scores.", "",
         "## Frozen rule (after the one-step safety margin)", "", "| target | h | weeks W | lessons in last 8 weeks S8 | ratings in last 12 weeks R12 | feasible point before safety |",
         "|---|---|---|---|---|---|"]
    for tg in TARGETS:
        for h in (4, 8):
            r = rule_json["rule"][tg][str(h)]
            f = rule_json["feasible_before_safety"].get(f"{tg}|{h}")
            if r is None:
                L.append(f"| {tg} | {h} | never | never | never | none feasible |")
            else:
                fs = f"W {f['W']}, S8 {f['S8']}, R12 {f['R12']} (n {f['n']}, d {f['d']:+.3f}, LB {f['lo']:+.3f})"
                L.append(f"| {tg} | {h} | {r['W']} | {int(r['S8'])} | {int(r['R12']) if r.get('R12') is not None else '-'} | {fs} |")
    L += ["", f"Freshness F = {rule_json['F_weeks']} weeks (fixed a priori). Dose claims additionally need at least "
          f"{rule_json['dose_claim']['min_each']} dose-answered ratings at 'little' and at 'most'.", "",
          "## Plain words (app text is generated from the same JSON)", ""]
    for k, v in rule_json["text"].items():
        L.append(f"- **{k}**: " + "; ".join(v))
    L += ["", "## Power note (from dev; never changes a threshold)", "", "| target | h | units | teachers | d | SE | SE at 500 teachers | detectable d at 500 |", "|---|---|---|---|---|---|---|---|"]
    for k, v in sorted(rule_json["power"].items()):
        t, h = k.split("|")
        L.append(f"| {t} | {h} | {v['n']} | {v['teachers']} | {v['d']:+.3f} | {v['se']:.3f} | {v['se_at_500']:.3f} | {v['detectable_d_at_500']:.3f} |")
    L += ["", "## Rule checks (units above and below the rule, dev)", "", "| key | part | n | d | LB | cov80 | cov95 |", "|---|---|---|---|---|---|---|"]
    for k, v in sorted(rule_json["rule_checks"].items()):
        for part, s in v.items():
            L.append(f"| {k} | {part} | {s['n']} | {s['d']:+.3f} | {s['lo']:+.3f} | {s['cov80']:.3f} | {s['cov95']:.3f} |")
    L += ["", "## Reachability on dev (share of active teachers unlocked at origin), structured worlds", ""]
    rs = rule_json["reach_share"]
    L.append("| target | h | o=12 | o=16 | o=20 | o=24 | o=32 |")
    L.append("|---|---|---|---|---|---|---|")
    for tg in TARGETS:
        for h in (4, 8):
            L.append(f"| {tg} | {h} | " + " | ".join(f"{rs.get(f'{tg}|{h}|{o}', float('nan')):.2f}" for o in (12, 16, 20, 24, 32)) + " |")
    if curves is not None and len(curves):
        L += ["", "## Natural learning curves (d vs best calibrated baseline, coverage) by data bins, dev", "",
              "| target | h | var | bin | n | d | 95% CI | cov80 | cov95 | width80 |", "|---|---|---|---|---|---|---|---|---|---|"]
        for r in curves.itertuples():
            L.append(f"| {r.target} | {r.h} | {r.var} | {r.bin} | {r.n} | {r.d:+.3f} | {r.lo:+.3f}..{r.hi:+.3f} | {r.cov80:.2f} | {r.cov95:.2f} | {r.width80:.2f} |")
    L += ["", "Figures (if produced): results_v6/dev/figures/. Grid search tables: results_v6/dev/rule_search_grid.csv; thinning: thinning.csv."]
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w").write("\n".join(L) + "\n")


# ---------------------------------------------------------------------------------------------------------
# Amendment M
# ---------------------------------------------------------------------------------------------------------
V5_FROZEN = ("synth_v5.py", "forecast_v5.py", "evaluate_v5.py")


def src_hashes(src_dir):
    return {f: E.sha256_file(os.path.join(src_dir, f)) for f in sorted(os.listdir(src_dir)) if f.endswith(".py")}


def amendment_m_text(root):
    res = os.path.join(root, "results_v6", "dev")
    sel = json.load(open(os.path.join(res, "selection.json")))
    rule = json.load(open(os.path.join(res, "mindata_rule.json")))
    payload = dict(
        sha256_selection_json=E.sha256_file(os.path.join(res, "selection.json")),
        sha256_mindata_rule_json=E.sha256_file(os.path.join(res, "mindata_rule.json")),
        chosen_model={tg: sel["targets"][tg]["model"] for tg in TARGETS},
        parameters={tg: {m: p for m, p in sel["spec"][tg]["candidates"].items()} for tg in TARGETS},
        baseline_phi={tg: sel["spec"][tg]["baselines"] for tg in TARGETS},
        minimum_data_rule=rule["rule"], freshness_weeks=rule["F_weeks"],
        sha256_src={f: h for f, h in src_hashes(os.path.join(root, "src", "rcl")).items()},
        sha256_synth_v5=E.sha256_file(os.path.join(root, "src", "rcl", "synth_v5.py")))
    return payload


def no_registered_evidence(root):
    """Evidence that no registered seed exists on disk."""
    bad = []
    for base in ("data_v6", "results_v6"):
        for dp, dn, fn in os.walk(os.path.join(root, base)):
            for n in dn:
                if any(s in n for s in ("7101", "7102", "7103", "7104", "7105", "7199")):
                    bad.append(os.path.join(dp, n))
    return dict(registered_dirs_found=bad, data_v6_eval_exists=os.path.exists(os.path.join(root, "data_v6", "eval")))


def append_amendment_m(root, doc_path=None, date_str=None):
    doc = doc_path or os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(doc).read()
    if "Amendment M (dated" in txt:
        raise SystemExit("Amendment M is already appended; refusing to append twice")
    payload = amendment_m_text(root)
    ev = no_registered_evidence(root)
    if ev["registered_dirs_found"] or ev["data_v6_eval_exists"]:
        raise SystemExit(f"registered data exist already: {ev}")
    import datetime
    d = date_str or datetime.date.today().isoformat()
    body = ["", f"### 15.2 Amendment M (dated {d}; appended by the coder BEFORE `generate --v6 --final`, as pre-announced in 15.1)", "",
            "Contains only the numbers fixed from development seeds 7001-7003 / 7099 (selection window and learning-curve study "
            "of sections 4 and 5.1, run by `python -m rcl.cli analyze --v6 --dev --calibrate` and `--learning`). No threshold, "
            "rule or constant of sections 6-9 is changed. Full tables: `results_v6/dev/selection.json`, "
            "`results_v6/dev/mindata_rule.json`, `docs/20c_V6_MINDATA_RULE.md`.", "",
            "Evidence that no registered seed has been generated or analysed at the time of this amendment: no directory "
            f"`data_v6/eval`, no `seed_710x` or `null_seed_7199` directory under data_v6 or results_v6 (check: {json.dumps(ev)}); "
            "the CLI refuses seeds 7101-7105 and 7199 without `--final`, and `--final` refuses to run unless this amendment exists "
            "and the two JSON hashes below match.", "",
            "```json", json.dumps(F._enc(payload), indent=2, sort_keys=True), "```", ""]
    open(doc, "a").write("\n".join(body))
    return payload


A4_MARK = "Amendment A4 frozen numbers (dated"


def _json_after(txt, k):
    a = txt.index("```json", k) + 7
    b = txt.index("```", a)
    return json.loads(txt[a:b])


def append_amendment_a4(root, results, doc_path=None, date_str=None):
    """Append section 15.4 (Amendment A4: frozen numbers, hashes of the re-run dev files, results) to docs/20b, once, after
    section 15.3 (the A4 text) exists. `results` is a markdown text with the per-target outcome. Never edits earlier text."""
    doc = doc_path or os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(doc).read()
    if A4_MARK in txt:
        raise SystemExit("Amendment A4 frozen numbers are already appended; refusing to append twice")
    if "Amendment A4 (dated" not in txt:
        raise SystemExit("section 15.3 (Amendment A4 text) must be appended before its frozen numbers")
    payload = amendment_m_text(root)
    import datetime
    d = date_str or datetime.date.today().isoformat()
    body = ["", f"### 15.4 {A4_MARK} {d}; supersede the numbers of 15.2)", "",
            "Numbers of the dev selection and the learning-curve study re-run with the candidate set of 15.3 (the A4 text), "
            "dev seeds 7001-7003 / 7099 only, same procedure. `results_v6/dev/selection.json` and `mindata_rule.json` below replace the "
            "two files of 15.2 (archived in `results_v6/dev/amendment_m_archive/`; the text of 15.2 is unchanged). `--final` "
            "(CLI and `analyze_final`) refuses to run unless these two hashes match the files on disk and the v5 frozen files are "
            "unchanged.", "", results, "",
            "```json", json.dumps(F._enc(payload), indent=2, sort_keys=True), "```", ""]
    open(doc, "a").write("\n".join(body))
    return payload


A5_TEXT_MARK = "Amendment A5 (dated"
A5_MARK = "Amendment A5 frozen numbers (dated"


def append_amendment_a5_text(root, text, doc_path=None):
    """Append section 15.5 (the A5 text, header included in `text`) to docs/20b once, after 15.4 exists and before any re-run of the
    dev selection. Never edits earlier text. Refuses when registered results exist (no registered seed may have been analysed)."""
    doc = doc_path or os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(doc).read()
    if A5_TEXT_MARK in txt:
        raise SystemExit("Amendment A5 text is already appended; refusing to append twice")
    if A4_MARK not in txt:
        raise SystemExit("section 15.4 (Amendment A4 frozen numbers) must exist before the A5 text")
    if os.path.exists(os.path.join(root, "results_v6", "final")):
        raise SystemExit("results_v6/final exists: a registered analysis was started; refusing to amend")
    open(doc, "a").write("\n" + text.strip("\n") + "\n")


def append_amendment_a5(root, results, doc_path=None, date_str=None):
    """Append section 15.6 (A5 frozen numbers, hashes of the re-run dev files, results) to docs/20b once, after 15.5 exists."""
    doc = doc_path or os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(doc).read()
    if A5_MARK in txt:
        raise SystemExit("Amendment A5 frozen numbers are already appended; refusing to append twice")
    if A5_TEXT_MARK not in txt:
        raise SystemExit("section 15.5 (Amendment A5 text) must be appended before its frozen numbers")
    if os.path.exists(os.path.join(root, "results_v6", "final")):
        raise SystemExit("results_v6/final exists: a registered analysis was started; refusing to amend")
    payload = amendment_m_text(root)
    sel = json.load(open(os.path.join(root, "results_v6", "dev", "selection.json")))
    payload["product_label"] = {tg: F.product_label(sel["targets"][tg]["params"], sel["targets"][tg]["model"]) for tg in TARGETS}
    import datetime
    d = date_str or datetime.date.today().isoformat()
    body = ["", f"### 15.6 {A5_MARK} {d}; supersede the numbers of 15.4)", "",
            "Numbers of the dev selection and the learning-curve study re-run with the candidate set of 15.5 (the A5 text), dev seeds "
            "7001-7003 / 7099 only, same procedure. `results_v6/dev/selection.json` and `mindata_rule.json` below replace the two files "
            "of 15.4 (archived in `results_v6/dev/amendment_a4_archive/`; the text of 15.2-15.4 is unchanged). `--final` (CLI and "
            "`analyze_final`) refuses to run unless these two hashes match the files on disk and the v5 frozen files are unchanged.",
            "", results, "", "```json", json.dumps(F._enc(payload), indent=2, sort_keys=True), "```", ""]
    open(doc, "a").write("\n".join(body))
    return payload


def check_amendment_m(root, doc_path=None):
    """Used by `--final`: Amendment M exists and the frozen JSON hashes match. When Amendment A4 (section 15.4) is appended its
    hashes are the ones that must match (they supersede those of 15.2); otherwise those of 15.2. Returns the payload that was
    checked; raises SystemExit otherwise."""
    doc = doc_path or os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(doc).read()
    k = txt.find("Amendment M (dated")
    if k < 0:
        raise SystemExit("refusing --final: Amendment M is not appended to docs/20b_V6_PREREGISTRATION.md")
    which = "Amendment M"
    ka = txt.find(A4_MARK)
    if ka >= 0:
        k, which = ka, "Amendment A4"
    elif "Amendment A4 (dated" in txt:
        raise SystemExit("refusing --final: Amendment A4 text (15.3) is appended but its frozen numbers (15.4) are not")
    k5 = txt.find(A5_MARK)
    if k5 >= 0:
        k, which = k5, "Amendment A5"                                          # the newest frozen numbers supersede the older ones
    elif A5_TEXT_MARK in txt:
        raise SystemExit("refusing --final: Amendment A5 text (15.5) is appended but its frozen numbers (15.6) are not")
    payload = _json_after(txt, k)
    res = os.path.join(root, "results_v6", "dev")
    for key, fn in (("sha256_selection_json", "selection.json"), ("sha256_mindata_rule_json", "mindata_rule.json")):
        if payload[key] != E.sha256_file(os.path.join(res, fn)):
            raise SystemExit(f"refusing --final: {fn} does not match the hash in {which}")
    for f in V5_FROZEN:
        if payload["sha256_src"].get(f) != E.sha256_file(os.path.join(root, "src", "rcl", f)):
            raise SystemExit(f"refusing --final: frozen v5 file {f} changed")
    payload["_checked_against"] = which
    return payload
