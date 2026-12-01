"""v4 practice portfolio (docs/11_PREREGISTRATION_V4.md). SYNTHETIC research prototype, not validated.

Per-stratum (subject x grade band) integer linear programs (scipy.optimize.milp / HiGHS), fixed ~30% budget.
Ideas borrowed from a coral-reef planning preprint (fixed-budget ILP, risk penalty from ensemble uncertainty,
sqrt diminishing returns for representation, skill gating against a mean-only null, blocked holdouts); this is NOT
a replication of that paper.

Pipeline (all constants in `V4Params`, fixed in the pre-registration):
  1. four side x axis ridge models with classroom fixed effects and partial pooling over purpose / grade /
     subject / stratum (section 3.1-3.2); session outcomes are attributed only to the side the field belongs to;
  2. common footing: axis values z-scored within side over testable cells, weighted by the square root of the
     classroom-blocked split-half reliability (3.3); axis skill gate >= 10% (3.4);
  3. uncertainty: cluster bootstrap over classrooms -> risk-adjusted value u = v - kappa sd_b (3.5);
  4. practice gate: u must beat the 95th percentile of a within-classroom permutation null (3.4);
  5. exclusions: v3 bleached cells and "watch" cells (3.6);
  6. per-stratum ILP with sqrt-diminishing-returns representation over purpose families (3.7).
This module never reads truth files. It works from sufficient statistics per classroom, so refits on classroom
subsets (bootstrap, splits, permutations) are cheap.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict, field

import numpy as np
import pandas as pd
from scipy.optimize import milp, LinearConstraint, Bounds

from . import portfolio_ext as px
from .ingest import SUBJECTS_REAL
from .portfolio_real import CELL_KEYS_V2, PrioParamsReal
from .synth import GRADES_V2, S_CELL, T_CELL

KEYS = CELL_KEYS_V2
MODELS = (("t", "time"), ("s", "time"), ("s", "und"), ("t", "und"))
FAMILIES = {
    "t:plan": "T-prep", "t:materials": "T-prep", "t:differentiate": "T-prep",
    "t:feedback": "T-assess", "t:grading": "T-assess",
    "t:comms": "T-admin", "t:admin": "T-admin", "t:learning": "T-admin",
    "s:explain": "S-understand", "s:steps": "S-understand", "s:study": "S-understand",
    "s:draft": "S-produce", "s:proofread": "S-produce", "s:translate": "S-produce", "s:copied": "S-produce",
    "s:brainstorm": "S-ideate", "s:feedback": "S-ideate",
}
DISCLAIMER = ("SYNTHETIC DATA. Research prototype, not validated. No real student data. "
              "No claim about real-world AI effects on learning.")


@dataclass
class V4Params:
    frac: float = 0.30
    ridge_ratios: tuple = (1.0, 3.0, 8.0, 20.0)      # purpose : grade : subject : stratum
    ridge_mults: tuple = (0.1, 0.3, 1.0, 3.0, 10.0)
    cv_folds: int = 5
    n_boot: int = 100
    n_perm: int = 100
    n_skill_splits: int = 6
    kappa: float = 0.5
    gate_q: float = 0.95
    skill_min: float = 0.10
    gamma_rep: float = 0.10
    watch_p: float = 0.80
    watch_thr: float = -0.25
    w_time: float = 0.5
    w_und: float = 0.5
    min_n_ai: int = 5
    use_perm_gate: bool = True
    use_skill_gate: bool = True
    flex_lo: int = 3
    flex_hi: int = 8
    seed: int = 0

    def as_dict(self):
        return asdict(self)


# ------------------------------------------------------------------ ILP
def solve_ilp(u, stratum, fam, bounds, gamma, total=None):
    """maximise sum u_i x_i + gamma sum_f sum_j (sqrt j - sqrt(j-1)) y_fj  (f within stratum)
    s.t. per-stratum lo <= sum x <= hi (bounds: {stratum: (lo, hi)}), optional total cap, y_fj <= selected in f.
    Returns (bool x, objective). HiGHS via scipy.optimize.milp; deterministic tie-break by index."""
    n = len(u)
    if n == 0:
        return np.zeros(0, bool), 0.0
    u = np.asarray(u, float)
    stratum = np.asarray(stratum)
    fam = np.asarray(fam)
    groups = []
    for s in sorted(set(stratum.tolist())):
        for f in sorted(set(fam[stratum == s].tolist())):
            members = np.flatnonzero((stratum == s) & (fam == f))
            groups.append((s, f, members))
    ny = sum(len(m) for _, _, m in groups)
    nv = n + ny
    c = np.zeros(nv)
    c[:n] = -(u - 1e-9 * np.arange(n))
    rows, lo, hi = [], [], []
    yofs = n
    for _, _, m in groups:
        r = np.zeros(nv)
        for j in range(len(m)):
            c[yofs + j] = -gamma * (np.sqrt(j + 1) - np.sqrt(j))
            r[yofs + j] = 1.0
        r[m] = -1.0                                   # sum_j y_fj - sum_{i in f} x_i <= 0
        rows.append(r); lo.append(-np.inf); hi.append(0.0)
        yofs += len(m)
    for s, (l, h) in bounds.items():
        r = np.zeros(nv); r[:n][stratum == s] = 1.0
        rows.append(r); lo.append(float(min(l, (stratum == s).sum()))); hi.append(float(h))
    if total is not None:
        r = np.zeros(nv); r[:n] = 1.0
        rows.append(r); lo.append(0.0); hi.append(float(total))
    res = milp(c, constraints=LinearConstraint(np.array(rows), np.array(lo), np.array(hi)),
               integrality=np.ones(nv), bounds=Bounds(0, 1))
    if res.x is None:
        raise RuntimeError(f"ILP infeasible: {res.message}")
    x = res.x[:n] > 0.5
    return x, float(-res.fun)


def select_per_stratum(u, stratum, fam, eligible, K, frac_cells_per_stratum, gamma):
    """Fixed per-stratum budgets b_s = floor(frac * cells in stratum), then the remaining slots of K go to the strata
    with the largest marginal objective of one more practice (ties by stratum order). Returns bool mask over all cells."""
    u, stratum, fam, eligible = map(np.asarray, (u, stratum, fam, eligible))
    out = np.zeros(len(u), bool)
    strata = sorted(set(stratum.tolist()))
    b0 = {s: int(np.floor(frac_cells_per_stratum * (stratum == s).sum() + 1e-9)) for s in strata}
    extra = max(0, K - sum(b0.values()))
    sol, gain = {}, {}
    for s in strata:
        idx = np.flatnonzero((stratum == s) & eligible)
        x5, o5 = solve_ilp(u[idx], stratum[idx], fam[idx], {s: (0, b0[s])}, gamma)
        x6, o6 = solve_ilp(u[idx], stratum[idx], fam[idx], {s: (0, b0[s] + 1)}, gamma)
        sol[s] = (idx, x5, x6)
        gain[s] = o6 - o5 if x6.sum() > x5.sum() else 0.0
    bonus = [s for s in sorted(strata, key=lambda s: (-gain[s], strata.index(s))) if gain[s] > 1e-9][:extra]
    for s in strata:
        idx, x5, x6 = sol[s]
        out[idx[x6 if s in bonus else x5]] = True
    return out, b0, bonus


def select_flex(u, stratum, fam, eligible, K, lo, hi, gamma):
    u, stratum, fam, eligible = map(np.asarray, (u, stratum, fam, eligible))
    idx = np.flatnonzero(eligible)
    out = np.zeros(len(u), bool)
    if len(idx) == 0:
        return out
    bounds = {s: (lo, hi) for s in sorted(set(stratum[idx].tolist()))}
    x, _ = solve_ilp(u[idx], stratum[idx], fam[idx], bounds, gamma, total=K)
    out[idx[x]] = True
    return out


# ------------------------------------------------------------------ models
class AxisModel:
    """Ridge with classroom fixed effects for one side x axis; stores per-classroom sufficient statistics."""

    def __init__(self, side, axis, log: pd.DataFrame, cells: pd.DataFrame, classes: list):
        self.side, self.axis = side, axis
        self.codes = list(T_CELL if side == "t" else S_CELL)
        nc = len(self.codes)
        self.classes = classes
        cidx = {c: i for i, c in enumerate(classes)}
        use = log.ai_use
        if (side, axis) == ("t", "time"):
            m = use.isin(["teacher", "both"]) & log.minutes.notna(); col = "t_codes"
        elif (side, axis) == ("s", "time"):
            m = (use == "students") & log.minutes.notna(); col = "s_codes"
        elif (side, axis) == ("s", "und"):
            m = use.isin(["students", "both"]) & log.und_score.notna(); col = "s_codes"
        else:
            m = (use == "teacher") & log.und_score.notna(); col = "t_codes"
        d = log[m]
        shares, keep = [], []
        for codes in d[col]:
            cl = [c for c in codes if c in self.codes]
            keep.append(len(cl) > 0)
            sh = np.zeros(nc)
            for c in cl:
                sh[self.codes.index(c)] += 1.0 / len(cl)
            shares.append(sh)
        keep = np.array(keep, bool)
        d = d[keep]
        Sh = np.array(shares).reshape(-1, nc)[keep]
        y = np.log(d.minutes.values.astype(float)) if axis == "time" else d.und_score.values.astype(float)
        gi = np.array([GRADES_V2.index(g) for g in d.grade_band]) if len(d) else np.zeros(0, int)
        si = np.array([SUBJECTS_REAL.index(s) for s in d.subject]) if len(d) else np.zeros(0, int)
        st = si * len(GRADES_V2) + gi
        ng, ns, nt = len(GRADES_V2), len(SUBJECTS_REAL), len(GRADES_V2) * len(SUBJECTS_REAL)
        self.off = dict(mu=0, g=nc, s=nc * (1 + ng), t=nc * (1 + ng + ns))
        p = nc * (1 + ng + ns + nt)
        self.p = p
        n = len(d)
        X = np.zeros((n, p))
        r = np.arange(n)
        for k in range(nc):
            X[:, k] = Sh[:, k]
            X[r, self.off["g"] + k * ng + gi] = Sh[:, k]
            X[r, self.off["s"] + k * ns + si] = Sh[:, k]
            X[r, self.off["t"] + k * nt + st] = Sh[:, k]
        cl = np.array([cidx[c] for c in d.classroom_id], int)
        # within-classroom demeaning (fixed effects)
        order = np.argsort(cl, kind="stable")
        X, y, cl = X[order], y[order], cl[order]
        ncls = len(classes)
        cnt = np.bincount(cl, minlength=ncls).astype(float)
        sums = np.zeros((ncls, p)); ys = np.zeros(ncls)
        np.add.at(ys, cl, y)
        for j in np.flatnonzero(X.any(0)):
            sums[:, j] = np.bincount(cl, weights=X[:, j], minlength=ncls)
        den = np.maximum(cnt, 1)
        X = X - (sums / den[:, None])[cl]
        y = y - (ys / den)[cl]
        self.sdy = float(y.std()) if n > 2 and y.std() > 0 else 1.0
        self.yd = y / self.sdy
        self.Xd, self.cl, self.n = X, cl, n
        self.bounds = np.searchsorted(cl, np.arange(ncls + 1))      # row ranges per class
        self.G = np.zeros((ncls, p, p)); self.b = np.zeros((ncls, p)); self.yy = np.zeros(ncls)
        for c in range(ncls):
            a, e = self.bounds[c], self.bounds[c + 1]
            if e > a:
                Xc = X[a:e]
                self.G[c] = Xc.T @ Xc
                self.b[c] = Xc.T @ self.yd[a:e]
                self.yy[c] = float(self.yd[a:e] @ self.yd[a:e])
        self.G2 = self.G.reshape(ncls, p * p)
        # cell map: value of a cell = mu_k + gamma_{k,grade} + beta_{k,subject} + delta_{k,stratum}
        sel = cells.side.values == side
        self.cell_rows = np.flatnonzero(sel)
        C = np.zeros((len(cells), p))
        for i in self.cell_rows:
            k = self.codes.index(cells.purpose.values[i].split(":")[1])
            gi_, si_ = GRADES_V2.index(cells.grade_band.values[i]), SUBJECTS_REAL.index(cells.subject.values[i])
            C[i, k] = 1
            C[i, self.off["g"] + k * ng + gi_] = 1
            C[i, self.off["s"] + k * ns + si_] = 1
            C[i, self.off["t"] + k * nt + si_ * ng + gi_] = 1
        self.C = C
        nblock = [nc, nc * ng, nc * ns, nc * nt]
        self._blocks = np.repeat(np.arange(4), nblock)

    def lam(self, mult, ratios):
        return mult * np.asarray(ratios)[self._blocks]

    def fit(self, mult_cls, lam):
        """mult_cls: (ncls,) or (B, ncls) classroom multiplicities / indicators. Returns beta (p,) or (B, p)."""
        M = np.atleast_2d(mult_cls).astype(float)
        A = (M @ self.G2).reshape(len(M), self.p, self.p) + np.diag(lam)[None]
        rhs = M @ self.b
        beta = np.linalg.solve(A, rhs[..., None])[..., 0]
        return beta[0] if np.ndim(mult_cls) == 1 else beta

    def values(self, beta):
        """raw cell values in outcome units (log minutes or und-score units), NaN for the other side's cells."""
        v = (self.C @ np.atleast_2d(beta).T) * self.sdy
        v[np.setdiff1d(np.arange(len(self.C)), self.cell_rows)] = np.nan
        return v[:, 0] if np.ndim(beta) == 1 else v

    def heldout_sse(self, beta, mask_cls):
        m = mask_cls.astype(bool)
        return float(self.yy[m].sum() - 2 * beta @ self.b[m].sum(0) + beta @ self.G[m].sum(0) @ beta)

    def permuted_rhs(self, mask_cls, n_perm, rng):
        """X'y for outcomes shuffled among the sessions of the same classroom (within this model)."""
        rows_ok = np.repeat(mask_cls.astype(bool), np.diff(self.bounds))
        Y = np.zeros((self.n, n_perm))
        for c in range(len(self.classes)):
            a, e = self.bounds[c], self.bounds[c + 1]
            if e > a and mask_cls[c]:
                for j in range(n_perm):
                    Y[a:e, j] = self.yd[a:e][rng.permutation(e - a)]
        return self.Xd[rows_ok].T @ Y[rows_ok]


def stratified_halves(classes, class_stratum, rng):
    """Two disjoint halves, stratified by stratum (alternating after a seeded shuffle)."""
    half = np.zeros(len(classes), int)
    for s in sorted(set(class_stratum)):
        idx = [i for i, c in enumerate(classes) if class_stratum[i] == s]
        idx = [idx[j] for j in rng.permutation(len(idx))]
        for pos, i in enumerate(idx):
            half[i] = pos % 2
    return half


def fold_ids(classes, class_stratum, k, rng):
    f = np.zeros(len(classes), int)
    for s in sorted(set(class_stratum)):
        idx = [i for i, c in enumerate(classes) if class_stratum[i] == s]
        idx = [idx[j] for j in rng.permutation(len(idx))]
        for pos, i in enumerate(idx):
            f[i] = pos % k
    return f


class V4Fit:
    """Holds the four models for one dataset; `run(mask, ...)` produces a selection for a classroom subset."""

    def __init__(self, log: pd.DataFrame, p: V4Params | None = None, pp: PrioParamsReal | None = None):
        self.p = p or V4Params()
        self.pp = pp or PrioParamsReal()
        self.log = log
        self.classes = sorted(log.classroom_id.unique())
        cs = log.groupby("classroom_id")[["subject", "grade_band"]].first().reindex(self.classes)
        self.class_stratum = [f"{s}|{g}" for s, g in zip(cs.subject, cs.grade_band)]
        self.cells = px.practice_table_ext(log, self.pp)[KEYS + ["side"]].copy()
        self.models = {k: AxisModel(k[0], k[1], log, self.cells, self.classes) for k in MODELS}
        self.mult = self.choose_lambda()

    # ---- hyper-parameters by classroom-blocked CV (no truth)
    def choose_lambda(self):
        rng = np.random.default_rng(self.p.seed + 101)
        folds = fold_ids(self.classes, self.class_stratum, self.p.cv_folds, rng)
        out = {}
        for key, m in self.models.items():
            best = None
            for mult in self.p.ridge_mults:
                lam = m.lam(mult, self.p.ridge_ratios)
                sse = 0.0
                for f in range(self.p.cv_folds):
                    tr = (folds != f).astype(float)
                    sse += m.heldout_sse(m.fit(tr, lam), folds == f)
                if best is None or sse < best[0] - 1e-9:
                    best = (sse, mult)
            out[key] = best[1]
        return out

    def _lam(self, key):
        return self.models[key].lam(self.mult[key], self.p.ridge_ratios)

    def run(self, class_mask=None, sub_log=None, n_boot=None, n_perm=None, n_skill=None, seed=0, store_draws=True):
        """Fit on the classrooms in `class_mask` (default: all). `sub_log` = the log restricted to those classrooms
        (for testable / bleached flags)."""
        P = self.p
        n_boot = P.n_boot if n_boot is None else n_boot
        n_perm = P.n_perm if n_perm is None else n_perm
        n_skill = P.n_skill_splits if n_skill is None else n_skill
        ncls = len(self.classes)
        mask = np.ones(ncls) if class_mask is None else np.asarray(class_mask, float)
        log = self.log if sub_log is None else sub_log
        tbl = px.practice_table_ext(log, self.pp)
        cells = tbl[KEYS + ["side", "testable", "bleached", "n_ai"]].reset_index(drop=True)
        ncell = len(cells)
        rng = np.random.default_rng(P.seed * 1000 + seed + 17)
        base_idx = np.flatnonzero(mask > 0)
        test = cells.testable.values
        side = cells.side.values
        # ---- full fit and standardisation constants
        V = {k: self.models[k].values(self.models[k].fit(mask, self._lam(k))) for k in MODELS}

        def center(vals, k):
            s = side == k[0]
            mu = np.nanmean(vals[s & test], axis=0) if (s & test).any() else 0.0
            return vals - mu
        sd = {}
        for k in MODELS:
            s = (side == k[0]) & test
            sd[k] = float(np.nanstd(V[k][s])) if s.sum() > 2 and np.nanstd(V[k][s]) > 0 else 1.0
        # ---- skill and reliability: classroom-blocked split halves inside the fitted classrooms
        r_list = {k: [] for k in MODELS}
        sub_cs = [self.class_stratum[i] for i in base_idx]
        for r in range(n_skill):
            h = stratified_halves(list(base_idx), sub_cs, rng)
            ma, mb = np.zeros(ncls), np.zeros(ncls)
            ma[base_idx[h == 0]] = 1; mb[base_idx[h == 1]] = 1
            for k in MODELS:
                va = self.models[k].values(self.models[k].fit(ma, self._lam(k)))
                vb = self.models[k].values(self.models[k].fit(mb, self._lam(k)))
                s = (side == k[0]) & test
                a, b = va[s], vb[s]
                r_list[k].append(float(np.corrcoef(a, b)[0, 1]) if len(a) > 2 and a.std() > 0 and b.std() > 0 else 0.0)
        axis = {}
        for k in MODELS:
            rbar = float(np.mean(r_list[k])) if r_list[k] else 0.0
            skill = float(np.mean([max(x, 0.0) ** 2 for x in r_list[k]])) if r_list[k] else 0.0
            rel = float(np.clip(2 * rbar / (1 + rbar), 0, 1)) if rbar > -0.99 else 0.0
            used = (skill >= P.skill_min) if P.use_skill_gate else True
            base_w = P.w_time if k[1] == "time" else P.w_und
            axis[k] = dict(skill=skill, rel=rel, used=bool(used), weight=float(base_w * np.sqrt(rel) * used), r_mean=rbar,
                           n_obs=int(self.models[k].n), ridge_mult=float(self.mult[k]), sd=sd[k])

        def zscore(vals, k):
            return center(vals, k) / sd[k]

        def blend(Zs, weights=None):
            """Zs: {model: (ncell,[B]) z arrays} -> (ncell,[B]) value of each cell on its own side."""
            out = None
            for k in MODELS:
                w = axis[k]["weight"] if weights is None else weights[k]
                z = np.nan_to_num(Zs[k]) * w
                z = np.where((side == k[0]).reshape((-1,) + (1,) * (z.ndim - 1)), z, 0.0)
                out = z if out is None else out + z
            return out
        Zfull = {k: zscore(V[k], k) for k in MODELS}
        vfull = blend(Zfull)
        # ---- cluster bootstrap over classrooms
        Zboot = {}
        mults = np.stack([np.bincount(rng.choice(base_idx, size=len(base_idx)), minlength=ncls) for _ in range(n_boot)]) if n_boot else np.zeros((0, ncls))
        raw_und_boot = None
        if n_boot:
            for k in MODELS:
                Vb = self.models[k].values(self.models[k].fit(mults, self._lam(k)))
                Zboot[k] = zscore(Vb, k)
                if k == ("s", "und"):
                    raw_und_boot = Vb
            vboot = blend(Zboot)
            sd_b = vboot.std(axis=1, ddof=1)
        else:
            vboot, sd_b = None, np.zeros(ncell)
        # ---- within-classroom permutation null
        Znull = {}
        if n_perm:
            for k in MODELS:
                m = self.models[k]
                A = (mask @ m.G2).reshape(m.p, m.p) + np.diag(self._lam(k))
                B = m.permuted_rhs(mask, n_perm, rng)
                Znull[k] = zscore(m.values(np.linalg.solve(A, B).T), k)
            vnull = blend(Znull)
            null_q = {s: float(np.quantile(vnull[(side == s) & test].ravel(), P.gate_q)) if ((side == s) & test).any() else 0.0
                      for s in ("t", "s")}
        else:
            vnull, null_q = None, {"t": 0.0, "s": 0.0}
        # ---- watch (confidently harmful on understanding) and assembled table
        watch = np.zeros(ncell, bool)
        if raw_und_boot is not None:
            pw = np.nanmean(raw_und_boot <= P.watch_thr, axis=1)
            watch = (side == "s") & test & (pw >= P.watch_p)
        else:
            pw = np.zeros(ncell)
        out = dict(cells=cells, axis=axis, vfull=vfull, sd_b=sd_b, null_q=null_q, watch=watch, p_watch=pw,
                   test=test, side=side, stratum=(cells.subject + "|" + cells.grade_band).values,
                   fam=np.array([FAMILIES[x] for x in cells.purpose]), blend=blend,
                   Zfull=Zfull, Zboot=Zboot, Znull=Znull, vboot=vboot, vnull=vnull, params=P.as_dict(), n_fit_classes=len(base_idx))
        out["table"] = self.select(out)
        return out

    def select(self, r, kappa=None, perm_gate=None, gamma=None, flex=False, weights=None):
        """Selection from stored draws (cheap): used for the primary rule and the descriptive variants."""
        P = self.p
        kappa = P.kappa if kappa is None else kappa
        perm_gate = P.use_perm_gate if perm_gate is None else perm_gate
        gamma = P.gamma_rep if gamma is None else gamma
        cells, side, test = r["cells"], r["side"], r["test"]
        if weights is None:
            v, sd_b = r["vfull"], r["sd_b"]
            vnull = r["vnull"]
        else:
            v = r["blend"](r["Zfull"], weights)
            vb = r["blend"](r["Zboot"], weights) if r["Zboot"] else None
            sd_b = vb.std(axis=1, ddof=1) if vb is not None else np.zeros(len(v))
            vnull = r["blend"](r["Znull"], weights) if r["Znull"] else None
        u = v - kappa * sd_b
        if perm_gate and vnull is not None:
            q = {s: float(np.quantile(vnull[(side == s) & test].ravel(), P.gate_q)) if ((side == s) & test).any() else 0.0 for s in ("t", "s")}
        else:
            q = {"t": -np.inf, "s": -np.inf}
        qv = np.where(side == "t", q["t"], q["s"])
        beats = test & (u > qv)
        any_axis = np.array([any(r["axis"][(s, a)]["weight"] > 0 for a in ("time", "und")) for s in side])
        elig = beats & ~cells.bleached.values & ~r["watch"] & any_axis
        K = int(np.ceil(P.frac * len(cells) - 1e-9))
        if flex:
            sel = select_flex(u, r["stratum"], r["fam"], elig, K, P.flex_lo, P.flex_hi, gamma)
            b0, bonus = {}, []
        else:
            sel, b0, bonus = select_per_stratum(u, r["stratum"], r["fam"], elig, K, P.frac, gamma)
        t = cells.copy()
        t["value"], t["sd_boot"], t["risk_adj_value"] = v, sd_b, u
        t["null_q95"] = qv
        t["watch"] = r["watch"]
        t["p_watch"] = r["p_watch"]
        t["beats_null"] = beats
        t["eligible"] = elig
        t["selected"] = sel
        st = np.full(len(t), "not_enough_evidence", dtype=object)
        st[~test] = "untestable"
        st[cells.bleached.values] = "excluded_bleached"
        st[r["watch"] & ~cells.bleached.values] = "excluded_watch"
        st[elig & ~sel] = "eligible_not_chosen"
        st[sel] = "selected"
        t["status"] = st
        t["stratum"] = r["stratum"]
        t.attrs["strata_budget"] = b0
        t.attrs["bonus_strata"] = bonus
        return t


def strata_report(t: pd.DataFrame, frac=0.30) -> pd.DataFrame:
    """Per stratum: eligible, selected, budget, unspent and a 'not enough evidence' flag."""
    rows = []
    for s, g in t.groupby("stratum"):
        b = int(np.floor(frac * len(g) + 1e-9))
        rows.append(dict(stratum=s, n_cells=len(g), n_eligible=int(g.eligible.sum()), n_selected=int(g.selected.sum()),
                         budget=b, unspent=max(0, b - int(g.selected.sum())),
                         not_enough_evidence=bool(g.selected.sum() < b)))
    return pd.DataFrame(rows)
