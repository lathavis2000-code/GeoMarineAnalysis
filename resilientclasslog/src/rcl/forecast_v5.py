"""v5 forecasting reference (docs/13_V5_PLAN.md section 4-6, docs/14b_V5_PREREGISTRATION.md). Pure numpy.

SYNTHETIC-data research prototype. The JS port (`window.RCLFore`) must mirror every numerical rule here; see
docs/14c_V5_CODER_NOTES.md section "JS parity".

Targets   U-A  student-AI share of sessions        (binomial)       models HLC (primary), RW2
          U-B  P(most | student AI, intensity answered)              models HLC, RW2
          E-IMP impressions hindered/same/helped by dose           models HOD (primary), FRD, LIN
          E-RES result worse/same/better by dose (incl. AI-free)   models HOD, FRD, LIN
Baselines Persist / Trail / LinTrend give predictive distributions too.
Fitting   MAP by hand-coded L-BFGS with analytic gradients; weighted-likelihood Bayesian bootstrap (mulberry32).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from statistics import NormalDist

import numpy as np

# ---------------------------------------------------------------------------------------------------------
# constants (ONE block; the HTML app carries the same block as `FC`)
# ---------------------------------------------------------------------------------------------------------
FC = dict(
    DOSE_VALUE=dict(little=0.15, half=0.5, most=0.85),
    DOSES_IMP=(0.15, 0.5, 0.85), DOSES_RES=(0.0, 0.15, 0.5, 0.85),
    # usage HLC
    TAU=dict(a=1.0, b=1.0, m=8.0, r=0.4),
    HYPER=dict(mu_a=(-1.5, 1.5), mu_b=(-0.5, 1.5), mu_m=(15.0, 12.0), mu_r=(math.log(0.15), 0.7), delta=(0.0, 1.0)),
    # usage RW2
    RW2=dict(lam=4.0, phi=0.9, level=(-1.0, 5.0)),
    # effect
    EFF=dict(u_sd=0.8, mu_u=(0.0, 1.0), s_sd=0.4, mu_s=(0.0, 0.3), cap=1.5, th0=(-1.0, 1.5), psi=(0.0, 1.0),
             beta=(0.0, 1.5), logh=(math.log(2.0), 0.5), logs=(math.log(0.4), 0.5), z=(-1.0, 1.5),
             omega=(0.0, 0.5), frd=(0.0, 1.0), lin=(0.0, 1.5)),
    LBFGS=dict(mem=8, c1=1e-4, shrink=0.5, max_shrinks=20, curv=1e-10, gtol=1e-6, xtol=1e-12,
               it_map=200, it_boot=30),
    B=200, B_INNER=50, INFLATION_GRID=(1.0, 1.25, 1.5, 2.0),
    # amendment A2 (docs/14b): one inflation c PER TARGET, chosen by the registered rule on the selection window;
    # 1.0 until the registered selection has run (the app then ships the selected values)
    INFLATION={"U-A": 1.0, "U-B": 1.0, "E-IMP": 1.0, "E-RES": 1.0},
    MIX=dict(trail_weeks=8, res_weeks=12),
    # baselines
    BASE=dict(usage_persist=3, usage_trail=6, usage_lin=12, usage_ridge=0.1,
              eff_persist=4, eff_trail=8, eff_lin=12, eff_floor=0.02),
    # gate (13 section 6)
    G1=dict(ua_weeks=12, ua_sessions=40, stale_weeks=3, gap_restart=4, ub_answers=20, imp_rated=30, imp_weeks=10,
            dose_n=8, res_n=20, res_dose_n=6, h_max=8, h_div=3),
    G2=dict(margin=0.01, experimental_mult=2.0, origins_back=(7, 5, 3), block=3, min_train_weeks=8),
    G3=dict(width80=0.5),
    CLAIM=dict(p_hi=0.90, p_lo=0.10, usage_delta=0.03, net_delta=0.05, label_delta=0.10, label_p=0.80),
    # verdict per target from the registered run; None = not yet decided (research evaluation treats as ADOPT)
    VERDICT=dict({"U-A": None, "U-B": None, "E-IMP": None, "E-RES": None}),
    SHAPE_TOL=0.15,
)
TARGETS = ("U-A", "U-B", "E-IMP", "E-RES")
IMP_CATS = ("hindered", "same", "helped")
RES_CATS = ("worse", "same", "better")
DOSE_NAMES = ("little", "half", "most")
EPS = 1e-12


# ---------------------------------------------------------------------------------------------------------
# RNG: mulberry32 and FNV-1a (the JS port uses the same integer arithmetic)
# ---------------------------------------------------------------------------------------------------------
class Mulberry32:
    def __init__(self, seed):
        self.a = int(seed) & 0xFFFFFFFF

    def next_u32(self):
        self.a = (self.a + 0x6D2B79F5) & 0xFFFFFFFF
        a = self.a
        t = ((a ^ (a >> 15)) * (1 | a)) & 0xFFFFFFFF                      # Math.imul
        t = (((t + (((t ^ (t >> 7)) * (61 | t)) & 0xFFFFFFFF)) & 0xFFFFFFFF) ^ t) & 0xFFFFFFFF
        return (t ^ (t >> 14)) & 0xFFFFFFFF

    def random(self):
        return self.next_u32() / 4294967296.0


def fnv1a32(s: str) -> int:
    h = 0x811C9DC5
    for b in s.encode("utf-8"):
        h = ((h ^ b) * 0x01000193) & 0xFFFFFFFF
    return h


def boot_weights(rng: Mulberry32, nrows: int) -> np.ndarray:
    """w_i = -log(U_i), normalised to mean 1 (Dirichlet(1) weights). U = 0 is replaced by 2^-32."""
    u = np.array([rng.random() for _ in range(nrows)])
    if nrows == 0:
        return u                                        # empty target: nothing to weight (no RuntimeWarning, D15)
    u = np.where(u <= 0.0, 2.0 ** -32, u)
    w = -np.log(u)
    return w / w.mean()


# ---------------------------------------------------------------------------------------------------------
# numerics
# ---------------------------------------------------------------------------------------------------------
def sigmoid(x):
    x = np.asarray(x, dtype=float)
    e = np.exp(-np.abs(x))
    return np.where(x >= 0, 1.0 / (1.0 + e), e / (1.0 + e))


def softplus(x):
    x = np.asarray(x, dtype=float)
    return np.maximum(x, 0.0) + np.log1p(np.exp(-np.abs(x)))


def logit(p):
    p = np.clip(p, 1e-9, 1 - 1e-9)
    return np.log(p) - np.log1p(-p)


def lbfgs(fun, x0, max_iter, cfg=None):
    """Minimise fun(x) -> (F, g). L-BFGS memory 8, first step 1/||g||, Armijo backtracking, curvature skip."""
    c = cfg or FC["LBFGS"]
    x = np.array(x0, dtype=float)
    f, g = fun(x)
    S, Y = [], []
    n_eval, it = 1, 0
    for it in range(max_iter):
        if np.max(np.abs(g), initial=0.0) < c["gtol"] * max(1.0, abs(f)):
            break
        if S:
            q = g.copy()
            al = []
            for s_, y_ in zip(reversed(S), reversed(Y)):
                a_ = float(s_ @ q) / float(y_ @ s_)
                al.append(a_)
                q = q - a_ * y_
            gam = float(S[-1] @ Y[-1]) / float(Y[-1] @ Y[-1])
            r = gam * q
            for (s_, y_), a_ in zip(zip(S, Y), reversed(al)):
                b_ = float(y_ @ r) / float(y_ @ s_)
                r = r + s_ * (a_ - b_)
            d = -r
            alpha = 1.0
        else:
            d = -g
            alpha = 1.0 / max(float(np.linalg.norm(g)), 1e-300)
        gd = float(g @ d)
        if gd >= 0:
            S, Y = [], []
            d = -g
            gd = -float(g @ g)
            alpha = 1.0 / max(float(np.linalg.norm(g)), 1e-300)
        ok = False
        for _ in range(c["max_shrinks"] + 1):
            xn = x + alpha * d
            with np.errstate(over="ignore", invalid="ignore"):      # benign line-search overflow: non-finite trials are rejected below (D15)
                fn, gn = fun(xn)
            n_eval += 1
            if np.isfinite(fn) and fn <= f + c["c1"] * alpha * gd:
                ok = True
                break
            alpha *= c["shrink"]
        if not ok:
            break
        s_, y_ = xn - x, gn - g
        step = float(np.max(np.abs(s_)))
        x, f, g = xn, fn, gn
        if float(s_ @ y_) > c["curv"]:
            S.append(s_)
            Y.append(y_)
            if len(S) > c["mem"]:
                S.pop(0)
                Y.pop(0)
        if step < c["xtol"]:
            break
    return x, f, g, dict(iters=it + 1, evals=n_eval)


def _quad(x, mean, sd):
    """prior term 0.5((x-m)/sd)^2 and its gradient (arrays ok)."""
    z = (x - mean) / sd
    return 0.5 * float(np.sum(z * z)), z / sd


# ---------------------------------------------------------------------------------------------------------
# data builders (table = ingest.weekly_table output of ONE teacher)
# ---------------------------------------------------------------------------------------------------------
def _agg_cell_week(table, t_now):
    t = table[table["week"] <= t_now]
    num = [c for c in t.columns if c not in ("class", "cell", "week", "policy_change")]
    return t, t.groupby(["cell", "week"], sort=True)[num].sum().reset_index()


def _policy_week(t):
    p = t[t["policy_change"] != ""]
    return int(p["week"].min()) if len(p) else None


def _trailing_mix(t, cells, t_now):
    """Per cell: trailing intensity counts (8 weeks) and result-stream statistics (12 weeks) for the dose mix."""
    mt, rt = FC["MIX"]["trail_weeks"], FC["MIX"]["res_weeks"]
    ci = {c: i for i, c in enumerate(cells)}
    C = len(cells)
    inten = np.zeros((C, 3)); res_free = np.zeros(C); res_stu = np.zeros(C); basis_free = np.zeros(C); basis_all = np.zeros(C)
    for r in t.itertuples(index=False):
        i = ci[r.cell]
        if r.week > t_now - mt:
            inten[i] += (r.int_little, r.int_half, r.int_most)
        if r.week > t_now - rt:
            for b in ("usual", "ai_free", "unk"):
                for dsn in ("free", "little", "half", "most"):
                    n = sum(getattr(r, f"res_{b}_{dsn}_{k}") for k in ("worse", "same", "better"))
                    if dsn == "free":
                        res_free[i] += n
                    else:
                        res_stu[i] += n
                    if b == "ai_free":
                        basis_free[i] += n
                    if b != "unk":
                        basis_all[i] += n
    return dict(inten=inten, pi0=(res_free + 1.0) / (res_free + res_stu + 2.0),
                q_free=(basis_free + 1.0) / (basis_all + 2.0))


def usage_data(table, target="U-A", t_now=None):
    if t_now is None:
        t_now = int(table["week"].max()) if len(table) else 0
    t, cw = _agg_cell_week(table, t_now)
    cells = sorted(t["cell"].unique()) if len(t) else []
    ci_map = {c: i for i, c in enumerate(cells)}
    if target == "U-A":
        n, y = cw["n"].to_numpy(float), cw["y"].to_numpy(float)
    else:
        n = (cw["int_little"] + cw["int_half"] + cw["int_most"]).to_numpy(float)
        y = cw["int_most"].to_numpy(float)
    keep = n > 0
    cwk = cw[keep]
    pw = _policy_week(t)
    tt = cwk["week"].to_numpy(float)
    return dict(kind="usage", target=target, cells=cells, ci=np.array([ci_map[c] for c in cwk["cell"]], dtype=int),
                t=tt, n=n[keep], y=y[keep], z=(tt >= pw).astype(float) if pw is not None else np.zeros(len(tt)),
                z_now=1.0 if pw is not None else 0.0, t_now=int(t_now),
                t_ref=int(t["week"].max()) if len(t) else 0, n_rows=int(keep.sum()),
                mix=_trailing_mix(t, cells, t_now) if len(cells) else None)


def effect_data(table, target="E-IMP", t_now=None):
    if t_now is None:
        t_now = int(table["week"].max()) if len(table) else 0
    t, cw = _agg_cell_week(table, t_now)
    cells = sorted(t["cell"].unique()) if len(t) else []
    ci_map = {c: i for i, c in enumerate(cells)}
    parts = []
    if target == "E-IMP":
        levels = list(FC["DOSES_IMP"])
        for li, dn in enumerate(DOSE_NAMES):
            parts.append((li, 0, cw[[f"imp_{dn}_{k}" for k in IMP_CATS]].to_numpy(float)))
    else:
        levels = list(FC["DOSES_RES"])
        for li, dn in enumerate(("free",) + DOSE_NAMES):
            for b, bn in ((0, ("usual", "unk")), (1, ("ai_free",))):
                a = sum(cw[[f"res_{x}_{dn}_{k}" for k in RES_CATS]].to_numpy(float) for x in bn)
                parts.append((li, b, a))
    cis = cw["cell"].map(ci_map).to_numpy(int) if len(cw) else np.zeros(0, int)
    wk = cw["week"].to_numpy(float)
    R_ci, R_t, R_l, R_b, R_c = [], [], [], [], []
    for li, b, a in parts:
        m = a.sum(axis=1) > 0
        R_ci.append(cis[m]); R_t.append(wk[m]); R_l.append(np.full(int(m.sum()), li)); R_b.append(np.full(int(m.sum()), b))
        R_c.append(a[m])
    ci = np.concatenate(R_ci) if R_ci else np.zeros(0, int)
    order = np.lexsort((np.concatenate(R_b), np.concatenate(R_l), np.concatenate(R_t), ci)) if len(ci) else np.zeros(0, int)
    cat = lambda L: (np.concatenate(L)[order] if L and len(ci) else np.zeros(0))
    pw = _policy_week(t)
    return dict(kind="effect", target=target, cells=cells, levels=levels, ci=ci[order].astype(int),
                t=cat(R_t), lvl=cat(R_l).astype(int), b=cat(R_b).astype(float),
                cnt=(np.concatenate(R_c)[order] if len(ci) else np.zeros((0, 3))), t_now=int(t_now),
                t_ref=int(t["week"].max()) if len(t) else 0, n_rows=int(len(ci)), z_now=1.0 if pw is not None else 0.0,
                mix=_trailing_mix(t, cells, t_now) if len(cells) else None)


def data_hash(d) -> int:
    """seed of the bootstrap RNG = FNV-1a of a canonical string of (target, cells, aggregated rows)."""
    if d["kind"] == "usage":
        rows = ";".join(f"{c},{int(t)},{int(n)},{int(y)}" for c, t, n, y in zip(d["ci"], d["t"], d["n"], d["y"]))
    else:
        rows = ";".join(f"{c},{int(t)},{l},{int(b)},{int(k[0])},{int(k[1])},{int(k[2])}"
                        for c, t, l, b, k in zip(d["ci"], d["t"], d["lvl"], d["b"], d["cnt"]))
    return fnv1a32(f"{d['target']}|{'/'.join(d['cells'])}|{rows}")


# ---------------------------------------------------------------------------------------------------------
# usage models
# ---------------------------------------------------------------------------------------------------------
class HLC:
    """Hierarchical logistic S-curve (13 section 4.1). x = [mu_a, mu_b, mu_m, mu_r, delta, a_c.., b_c.., m_c.., r_c..]."""
    name = "HLC"

    def __init__(self, d):
        self.d = d
        self.C = len(d["cells"])
        self.dim = 5 + 4 * self.C
        self.ci, self.t, self.n, self.y, self.z = d["ci"], d["t"], d["n"], d["y"], d["z"]
        self.nrows = len(self.t)
        H = FC["HYPER"]
        self.prior_x = np.concatenate([[H["mu_a"][0], H["mu_b"][0], H["mu_m"][0], H["mu_r"][0], 0.0],
                                       np.full(self.C, H["mu_a"][0]), np.full(self.C, H["mu_b"][0]),
                                       np.full(self.C, H["mu_m"][0]), np.full(self.C, H["mu_r"][0])])

    def starts(self):
        out = []
        for frac in (0.25, 0.5, 0.75):
            x = self.prior_x.copy()
            C = self.C
            for c in range(C):
                tc = self.t[self.ci == c]
                lo, hi = (float(tc.min()), float(tc.max())) if len(tc) else (0.0, float(self.d["t_now"]))
                x[5 + 2 * C + c] = lo + frac * (hi - lo)
            out.append(x)
        return out

    def obj(self, x, w=None):
        C = self.C
        mu_a, mu_b, mu_m, mu_r, delta = x[:5]
        a, b, m, r = (x[5 + i * C:5 + (i + 1) * C] for i in range(4))
        ci, t, n, y, z = self.ci, self.t, self.n, self.y, self.z
        lo, hi, k, mm = sigmoid(a)[ci], sigmoid(b)[ci], np.exp(r)[ci], m[ci]
        s = sigmoid(k * (t - mm))
        q = np.clip(lo + (hi - lo) * s, 1e-12, 1 - 1e-12)
        eta = np.log(q) - np.log1p(-q) + delta * z
        ww = 1.0 if w is None else w
        F = -float(np.sum(ww * (y * eta - n * softplus(eta))))
        dl = ww * (y - n * sigmoid(eta))                          # dLL/d eta
        dq = dl / (q * (1 - q))
        com = dq * (hi - lo) * s * (1 - s)
        g = np.zeros(self.dim)
        g[4] = -float(np.sum(dl * z))
        g[5:5 + C] = -np.bincount(ci, dq * lo * (1 - lo) * (1 - s), C)
        g[5 + C:5 + 2 * C] = -np.bincount(ci, dq * hi * (1 - hi) * s, C)
        g[5 + 2 * C:5 + 3 * C] = np.bincount(ci, com * k, C)
        g[5 + 3 * C:5 + 4 * C] = -np.bincount(ci, com * (t - mm) * k, C)
        H, T = FC["HYPER"], FC["TAU"]
        for j, (th, mu, key, tau) in enumerate(((a, mu_a, "mu_a", T["a"]), (b, mu_b, "mu_b", T["b"]),
                                                (m, mu_m, "mu_m", T["m"]), (r, mu_r, "mu_r", T["r"]))):
            f1, g1 = _quad(th, mu, tau)
            F += f1
            g[5 + j * C:5 + (j + 1) * C] += g1
            g[j] += -float(np.sum(th - mu)) / tau ** 2
            f2, g2 = _quad(mu, H[key][0], H[key][1])
            F += f2
            g[j] += float(g2)
        f3, g3 = _quad(delta, H["delta"][0], H["delta"][1])
        F += f3
        g[4] += float(g3)
        return F, g

    def curve(self, X, weeks, z_f):
        """X (B,dim) -> p (B,C,L) at the given week indices."""
        C = self.C
        X = np.atleast_2d(X)
        a, b, m, r = (X[:, 5 + i * C:5 + (i + 1) * C][:, :, None] for i in range(4))
        delta = X[:, 4][:, None, None]
        s = sigmoid(np.exp(r) * (np.asarray(weeks, float)[None, None, :] - m))
        q = np.clip(sigmoid(a) + (sigmoid(b) - sigmoid(a)) * s, 1e-12, 1 - 1e-12)
        return sigmoid(np.log(q) - np.log1p(-q) + delta * z_f)

    def forecast_p(self, X, weeks, z_f=None, now=None):
        z_f = self.d["z_now"] if z_f is None else z_f
        return self.curve(X, weeks, z_f)

    def p_now(self, X):
        return self.curve(X, [self.d["t_now"]], self.d["z_now"])[:, :, 0]

    def params(self, x):
        C = self.C
        return dict(mu=x[:4].copy(), delta=float(x[4]), lo=sigmoid(x[5:5 + C]), hi=sigmoid(x[5 + C:5 + 2 * C]),
                    m=x[5 + 2 * C:5 + 3 * C].copy(), k=np.exp(x[5 + 3 * C:5 + 4 * C]))


class RW2:
    """Second-difference (local linear trend) smoother on logit p, lambda = 4, damped extrapolation phi = 0.9."""
    name = "RW2"

    def __init__(self, d):
        self.d = d
        self.C = len(d["cells"])
        self.W = int(d["t_now"]) + 1
        self.dim = self.C * self.W
        self.idx = (d["ci"] * self.W + d["t"].astype(int)).astype(int)
        self.n, self.y = d["n"], d["y"]
        self.nrows = len(self.n)
        self.prior_x = np.full(self.dim, FC["RW2"]["level"][0])

    def starts(self):
        return [self.prior_x.copy()]

    def obj(self, x, w=None):
        lam = FC["RW2"]["lam"]
        m0, sd = FC["RW2"]["level"]
        eta = x[self.idx]
        ww = 1.0 if w is None else w
        F = -float(np.sum(ww * (self.y * eta - self.n * softplus(eta))))
        g = np.zeros(self.dim)
        np.add.at(g, self.idx, -(ww * (self.y - self.n * sigmoid(eta))))
        S = x.reshape(self.C, self.W)
        G = g.reshape(self.C, self.W)
        if self.W >= 3:
            d2 = S[:, 2:] - 2 * S[:, 1:-1] + S[:, :-2]
            F += lam * float(np.sum(d2 * d2))
            G[:, 2:] += 2 * lam * d2
            G[:, 1:-1] += -4 * lam * d2
            G[:, :-2] += 2 * lam * d2
        f1, g1 = _quad(x, m0, sd)
        F += f1
        g += g1
        return F, g

    def forecast_p(self, X, weeks, z_f=None, now=None):
        X = np.atleast_2d(X)
        S = X.reshape(len(X), self.C, self.W)
        last = S[:, :, -1]
        slope = (S[:, :, -1] - S[:, :, -2]) if self.W >= 2 else np.zeros_like(last)
        phi = FC["RW2"]["phi"]
        j = np.asarray(weeks, float) - (self.W - 1)                  # steps ahead (may be <= 0 inside the data)
        cum = np.array([sum(phi ** i for i in range(1, int(v) + 1)) if v > 0 else 0.0 for v in j])
        return sigmoid(last[:, :, None] + slope[:, :, None] * cum[None, None, :])

    def p_now(self, X):
        S = np.atleast_2d(X).reshape(len(np.atleast_2d(X)), self.C, self.W)
        return sigmoid(S[:, :, -1])


# ---------------------------------------------------------------------------------------------------------
# effect models: hierarchical ordinal logit with dose-response
# ---------------------------------------------------------------------------------------------------------
class Ordinal:
    """x = [mu_u, mu_s, th0, psi, (omega if E-RES), dose params, u_c.., s_c..]; kind in HOD | FRD | LIN."""

    def __init__(self, d, kind):
        self.d, self.kind, self.name = d, kind, {"HOD": "HOD", "FRD": "FRD", "LIN": "LIN-D"}[kind]
        self.C = len(d["cells"])
        self.res = d["target"] == "E-RES"
        self.levels = np.array(d["levels"], float)
        self.nl = len(self.levels)
        self.nd = {"HOD": 4, "FRD": self.nl - 1, "LIN": 1}[kind]
        self.k0 = 5 if self.res else 4
        self.dim = self.k0 + self.nd + 2 * self.C
        self.ci, self.lvl, self.b, self.cnt = d["ci"], d["lvl"], d["b"], d["cnt"]
        self.tt = (d["t"] - d["t_ref"]) / 10.0
        self.nrows = len(self.ci)
        E = FC["EFF"]
        base = [E["mu_u"][0], E["mu_s"][0], E["th0"][0], E["psi"][0]] + ([E["omega"][0]] if self.res else [])
        if kind == "HOD":
            dp = [E["beta"][0], E["logh"][0], E["logs"][0], E["z"][0]]
        elif kind == "FRD":
            dp = [E["frd"][0]] * (self.nl - 1)
        else:
            dp = [E["lin"][0]]
        self.prior_x = np.array(base + dp + [E["mu_u"][0]] * self.C + [E["mu_s"][0]] * self.C, dtype=float)
        lx = np.where(self.levels > 0, self.levels, 1.0)
        self.lnx = np.log(lx)
        self.pos = self.levels > 0

    def starts(self):
        return [self.prior_x.copy()]

    def f_levels(self, dp):
        """f at every dose level and a function mapping dLL/df_level to the dose-parameter gradient."""
        x, kind = self.levels, self.kind
        if kind == "LIN":
            return dp[0] * x, lambda gf: np.array([float(gf @ x)])
        if kind == "FRD":
            f = np.concatenate([[0.0], dp])
            return f, lambda gf: gf[1:].copy()
        beta, logh, logs, z = dp
        h = math.exp(logh)
        u = np.where(self.pos, h * (self.lnx - logs), 0.0)
        H = np.where(self.pos, sigmoid(u), 0.0)
        zeta = float(softplus(z))
        f = beta * H - zeta * x ** 2

        def back(gf):
            hh = H * (1 - H)
            return np.array([float(gf @ H), float(gf @ (beta * hh * u)), float(gf @ (-beta * hh * h)),
                             float(gf @ (-(x ** 2))) * float(sigmoid(z))])
        return f, back

    def unpack(self, x):
        k = self.k0
        mu_u, mu_s, th0, psi = x[:4]
        om = x[4] if self.res else 0.0
        dp = x[k:k + self.nd]
        u = x[k + self.nd:k + self.nd + self.C]
        s = x[k + self.nd + self.C:]
        return mu_u, mu_s, th0, psi, om, dp, u, s

    def obj(self, x, w=None):
        E = FC["EFF"]
        mu_u, mu_s, th0, psi, om, dp, u, sc = self.unpack(x)
        f, back = self.f_levels(dp)
        ci, lvl = self.ci, self.lvl
        eta = u[ci] + f[lvl] + sc[ci] * self.tt + om * self.b
        e_psi = math.exp(psi)
        th1 = th0 + e_psi
        A, Bq = sigmoid(th0 - eta), sigmoid(th1 - eta)
        p0 = np.maximum(A, EPS)
        p1 = np.maximum(Bq - A, EPS)
        p2 = np.maximum(sigmoid(eta - th1), EPS)
        c0, c1, c2 = self.cnt[:, 0], self.cnt[:, 1], self.cnt[:, 2]
        ww = 1.0 if w is None else w
        F = -float(np.sum(ww * (c0 * np.log(p0) + c1 * np.log(p1) + c2 * np.log(p2))))
        gA = c0 / p0 - c1 / p1
        gB = c1 / p1 - c2 / p2
        dA, dB = A * (1 - A), Bq * (1 - Bq)
        de = ww * (-gA * dA - gB * dB)                           # dLL/d eta
        dth0 = float(np.sum(ww * (gA * dA + gB * dB)))
        dpsi = float(np.sum(ww * gB * dB)) * e_psi
        g = np.zeros(self.dim)
        k, C = self.k0, self.C
        g[2], g[3] = -dth0, -dpsi
        if self.res:
            g[4] = -float(np.sum(de * self.b))
        gf = np.bincount(lvl, de, self.nl)
        g[k:k + self.nd] = -back(gf)
        g[k + self.nd:k + self.nd + C] = -np.bincount(ci, de, C)
        g[k + self.nd + C:] = -np.bincount(ci, de * self.tt, C)
        # priors
        f1, g1 = _quad(u, mu_u, E["u_sd"]); F += f1; g[k + self.nd:k + self.nd + C] += g1
        g[0] += -float(np.sum(u - mu_u)) / E["u_sd"] ** 2
        f1, g1 = _quad(mu_u, *E["mu_u"]); F += f1; g[0] += g1
        f1, g1 = _quad(sc, mu_s, E["s_sd"]); F += f1; g[k + self.nd + C:] += g1
        g[1] += -float(np.sum(sc - mu_s)) / E["s_sd"] ** 2
        f1, g1 = _quad(mu_s, *E["mu_s"]); F += f1; g[1] += g1
        f1, g1 = _quad(th0, *E["th0"]); F += f1; g[2] += g1
        f1, g1 = _quad(psi, *E["psi"]); F += f1; g[3] += g1
        if self.res:
            f1, g1 = _quad(om, *E["omega"]); F += f1; g[4] += g1
        if self.kind == "HOD":
            for j, key in enumerate(("beta", "logh", "logs", "z")):
                f1, g1 = _quad(dp[j], *E[key]); F += f1; g[k + j] += g1
        elif self.kind == "FRD":
            f1, g1 = _quad(dp, *E["frd"]); F += f1; g[k:k + self.nd] += g1
        else:
            f1, g1 = _quad(dp, *E["lin"]); F += f1; g[k:k + 1] += g1
        return F, g

    # ---- forecasting helpers (X: (B,dim)) ----
    def f_matrix(self, X):
        X = np.atleast_2d(X)
        return np.stack([self.f_levels(x[self.k0:self.k0 + self.nd])[0] for x in X])         # (B,nl)

    def cat_probs_grid(self, X, tf):
        """Category probs (B,C,L,nl,nb,3) at week indices tf (drift capped at +-1.5 logits)."""
        X = np.atleast_2d(X)
        k, C, nd = self.k0, self.C, self.nd
        u = X[:, k + nd:k + nd + C]
        s = X[:, k + nd + C:]
        th0 = X[:, 2]
        th1 = th0 + np.exp(X[:, 3])
        om = X[:, 4] if self.res else np.zeros(len(X))
        f = self.f_matrix(X)
        drift = np.clip(s[:, :, None] * ((np.asarray(tf, float)[None, None, :] - self.d["t_ref"]) / 10.0),
                        -FC["EFF"]["cap"], FC["EFF"]["cap"])                       # (B,C,L)
        nb = 2 if self.res else 1
        eta = (u[:, :, None, None, None] + f[:, None, None, :, None] + drift[:, :, :, None, None]
               + om[:, None, None, None, None] * np.arange(nb)[None, None, None, None, :])      # (B,C,L,nl,nb)
        t0, t1 = th0[:, None, None, None, None], th1[:, None, None, None, None]
        A, Bq = sigmoid(t0 - eta), sigmoid(t1 - eta)
        return np.stack([A, Bq - A, sigmoid(eta - t1)], axis=-1)

    def dose_f(self, X):
        """f at the dose levels (B,nl) relative to nothing (HOD/LIN absolute; FRD relative to the lowest dose)."""
        return self.f_matrix(X)


# ---------------------------------------------------------------------------------------------------------
# fitting
# ---------------------------------------------------------------------------------------------------------
@dataclass
class Fit:
    kind: str                # usage | effect
    target: str
    model: str
    mdl: object
    data: dict
    x: np.ndarray
    F: float
    seed: int
    info: dict = field(default_factory=dict)
    F_starts: list = field(default_factory=list)


def _fit(mdl, d, target, model_name, max_iter=None):
    it = FC["LBFGS"]["it_map"] if max_iter is None else max_iter
    best, Fs = None, []
    for x0 in mdl.starts():
        x, f, g, info = lbfgs(lambda v: mdl.obj(v), x0, it)
        Fs.append(f)
        if best is None or f < best[1]:
            best = (x, f, info)
    return Fit(d["kind"], target, model_name, mdl, d, best[0], best[1], data_hash(d), best[2], Fs)


def fit_usage(table, model="HLC", target="U-A", t_now=None) -> Fit:
    d = usage_data(table, target, t_now)
    mdl = {"HLC": HLC, "RW2": RW2}[model](d)
    return _fit(mdl, d, target, model)


def fit_effect(table, model="HOD", target="E-IMP", t_now=None) -> Fit:
    d = effect_data(table, target, t_now)
    mdl = Ordinal(d, {"HOD": "HOD", "FRD": "FRD", "LIN-D": "LIN", "LIN": "LIN"}[model])
    return _fit(mdl, d, target, mdl.name)


def bootstrap(fit: Fit, B=None, seed=None):
    """Weighted-likelihood Bayesian bootstrap: B refits warm-started at the MAP (<= 30 iterations each)."""
    B = FC["B"] if B is None else B
    rng = Mulberry32(fit.seed if seed is None else seed)
    X = np.empty((B, len(fit.x)))
    for b in range(B):
        w = boot_weights(rng, fit.mdl.nrows)
        x, _, _, _ = lbfgs(lambda v: fit.mdl.obj(v, w), fit.x, FC["LBFGS"]["it_boot"])
        X[b] = x
    return X


# ---------------------------------------------------------------------------------------------------------
# forecasts and block summaries
# ---------------------------------------------------------------------------------------------------------
def block_weeks(t_now, h, block=4):
    return np.arange(t_now + h - block + 1, t_now + h + 1)


def forecast_usage(fit: Fit, h=4, B=None, ens=None, seed=None, block=4):
    """Returns dict(p (B,C,L) weekly draws, p_map (C,L), p_now (B,C), weeks, cells)."""
    if ens is None:
        ens = bootstrap(fit, B, seed)
    wk = block_weeks(fit.data["t_now"], h, block)
    return dict(kind="usage", cells=fit.data["cells"], weeks=wk, p=fit.mdl.forecast_p(ens, wk),
                p_map=fit.mdl.forecast_p(fit.x[None], wk)[0], p_now=fit.mdl.p_now(ens), p_now_map=fit.mdl.p_now(fit.x[None])[0],
                target=fit.target, model=fit.model, h=h, B=len(ens))


def dose_mix(d, weeks, ub=None, ub_ok=None):
    """Dose mixture pi (B or 1, C, L, nl) over the effect model's dose levels for the future weeks.
    P(most) comes from the U-B ensemble for cells in `ub` (when ub_ok[cell]) else the trailing 8-week fraction."""
    C, L = len(d["cells"]), len(weeks)
    inten = d["mix"]["inten"] if d["mix"] is not None else np.zeros((C, 3))
    r = (inten[:, 0] + 1.0) / (inten[:, 0] + inten[:, 1] + 2.0)
    pm0 = (inten[:, 2] + 1.0) / (inten.sum(axis=1) + 3.0)
    Bn = ub["p"].shape[0] if ub is not None else 1
    pm = np.broadcast_to(pm0[None, :, None], (Bn, C, L)).copy()
    if ub is not None:
        idx = {c: i for i, c in enumerate(ub["cells"])}
        for ci_, c in enumerate(d["cells"]):
            if c in idx and (ub_ok is None or ub_ok.get(c, False)):
                pm[:, ci_, :] = ub["p"][:, idx[c], :]
    pl = (1 - pm) * r[None, :, None]
    ph = (1 - pm) * (1 - r)[None, :, None]
    pi3 = np.stack([pl, ph, pm], axis=-1)
    if d["target"] == "E-RES":
        pi0 = d["mix"]["pi0"][None, :, None, None] if d["mix"] is not None else np.full((1, C, 1, 1), 0.5)
        pi3 = np.concatenate([np.broadcast_to(pi0, (Bn, C, L, 1)), (1 - pi0) * pi3], axis=-1)
    return pi3


def forecast_effect(fit: Fit, h=4, B=None, ens=None, seed=None, block=4, ub=None, ub_ok=None):
    """Returns dict(probs (B,C,L,3), probs_map (C,L,3), now (B,C,3), f (B,nl), ...). `ub` = a U-B usage forecast
    (same B, same weeks) giving the dose mix; the effect ensemble draw b is paired with the U-B draw b."""
    if ens is None:
        ens = bootstrap(fit, B, seed)
    d, mdl = fit.data, fit.mdl
    C = len(d["cells"])
    wk = block_weeks(d["t_now"], h, block)

    def mix(X, tf, pi_):
        grid = mdl.cat_probs_grid(X, tf)                                  # (B,C,L,nl,nb,3)
        if mdl.res:
            q = d["mix"]["q_free"] if d["mix"] is not None else np.full(C, 0.5)
            qq = q[None, :, None, None, None]
            grid = (1 - qq) * grid[:, :, :, :, 0, :] + qq * grid[:, :, :, :, 1, :]
        else:
            grid = grid[:, :, :, :, 0, :]
        return np.einsum("bclx,bclxk->bclk", np.broadcast_to(pi_, grid.shape[:4]), grid)

    pi = dose_mix(d, wk, ub, ub_ok)
    ub_map = None if ub is None else dict(cells=ub["cells"], p=ub["p_map"][None])
    pi_map = dose_mix(d, wk, ub_map, ub_ok)
    ub_now = None if ub is None else dict(cells=ub["cells"], p=ub["p_now"][:, :, None])
    pi_now = dose_mix(d, np.array([d["t_now"]]), ub_now, ub_ok)
    return dict(kind="effect", cells=d["cells"], weeks=wk, probs=mix(ens, wk, pi),
                probs_map=mix(fit.x[None], wk, pi_map)[0], now=mix(ens, np.array([d["t_now"]]), pi_now)[:, :, 0, :],
                f=mdl.dose_f(ens), f_map=mdl.dose_f(fit.x[None])[0], levels=mdl.levels, target=fit.target,
                model=fit.model, h=h, B=len(ens))


def median_ax0(a):
    return np.median(a, axis=0)


def inflate_usage(p, c):
    """p (B,...) -> inflated draws: logit deviations from the ensemble median scaled by c."""
    if c == 1.0:
        return p
    l = logit(p)
    med = np.median(l, axis=0)
    return sigmoid(med + c * (l - med))


def inflate_probs(P, c):
    """P (B,...,3) category probabilities -> inflated via multinomial-logit components relative to the middle category."""
    if c == 1.0:
        return P
    P = np.clip(P, 1e-9, 1.0)
    l = np.log(P[..., [0, 2]] / P[..., [1]])
    med = np.median(l, axis=0)
    l2 = med + c * (l - med)
    e = np.exp(l2)
    den = 1.0 + e.sum(axis=-1, keepdims=True)
    return np.stack([e[..., 0] / den[..., 0], 1.0 / den[..., 0], e[..., 1] / den[..., 0]], axis=-1)


def block_usage(fc, wts=None, c=1.0):
    """Block-pooled rate per draw (B,C) (weights (C,L): observed n per week when known, else equal)."""
    p = fc["p"]
    w = np.ones(p.shape[1:]) if wts is None else np.asarray(wts, float)
    w = np.where(w.sum(axis=1, keepdims=True) > 0, w, 1.0)
    bp = (p * w[None]).sum(axis=2) / w.sum(axis=1)[None]
    return inflate_usage(bp, c)


def block_effect(fc, wts=None, c=1.0):
    """Block category probabilities per draw (B,C,3)."""
    P = fc["probs"]
    w = np.ones(P.shape[1:3]) if wts is None else np.asarray(wts, float)
    w = np.where(w.sum(axis=1, keepdims=True) > 0, w, 1.0)
    bp = (P * w[None, :, :, None]).sum(axis=2) / w.sum(axis=1)[None, :, None]
    return inflate_probs(bp, c)


# ---------------------------------------------------------------------------------------------------------
# baselines (predictive distributions)
# ---------------------------------------------------------------------------------------------------------
def _window_counts_usage(d, c, t_now, nweeks):
    m = (d["ci"] == c) & (d["t"] > t_now - nweeks) & (d["t"] <= t_now)
    return float(d["y"][m].sum()), float(d["n"][m].sum())


def usage_baselines(d, weeks, B=None, wts=None):
    """dict model -> list over cells of a predictive: ('beta', a, b) or ('ens', p (B,)). `weeks` = target weeks."""
    B = FC["B"] if B is None else B
    Cn = len(d["cells"])
    t_now = d["t_now"]
    out = {"Persist": [], "Trail": [], "LinTrend": []}
    for key, nw in (("Persist", FC["BASE"]["usage_persist"]), ("Trail", FC["BASE"]["usage_trail"])):
        for c in range(Cn):
            y, n = _window_counts_usage(d, c, t_now, nw)
            out[key].append(("beta", 1.0 + y, 1.0 + n - y))
    z = np.array([NormalDist().inv_cdf((b + 0.5) / B) for b in range(B)])
    nw = FC["BASE"]["usage_lin"]
    ridge = FC["BASE"]["usage_ridge"]
    wk = np.asarray(weeks, float)
    for c in range(Cn):
        m = (d["ci"] == c) & (d["t"] > t_now - nw) & (d["t"] <= t_now)
        x, n, y = d["t"][m] - t_now, d["n"][m], d["y"][m]
        beta = np.zeros(2)
        X = np.stack([np.ones(len(x)), x], axis=1)
        for _ in range(25):
            eta = X @ beta
            p = sigmoid(eta)
            gr = X.T @ (y - n * p) - ridge * beta
            Hm = X.T @ (X * (n * p * (1 - p))[:, None]) + ridge * np.eye(2)
            step = np.linalg.solve(Hm, gr)
            beta = beta + step
            if np.max(np.abs(step)) < 1e-10:
                break
        eta = X @ beta
        p = sigmoid(eta)
        Hm = X.T @ (X * (n * p * (1 - p))[:, None]) + ridge * np.eye(2)
        cov = np.linalg.inv(Hm)
        xf = np.stack([np.ones(len(wk)), wk - t_now], axis=1)
        mu = xf @ beta
        sd = np.sqrt(np.maximum(np.einsum("li,ij,lj->l", xf, cov, xf), 0.0))
        pb = sigmoid(mu[None, :] + z[:, None] * sd[None, :])                       # (B,L)
        w = np.ones(len(wk)) if wts is None else np.asarray(wts[c], float)
        w = w if w.sum() > 0 else np.ones(len(wk))
        out["LinTrend"].append(("ens", (pb * w[None]).sum(axis=1) / w.sum()))
    return out


def _window_counts_eff(d, c, t_now, nweeks):
    m = (d["ci"] == c) & (d["t"] > t_now - nweeks) & (d["t"] <= t_now)
    return d["cnt"][m].sum(axis=0)


def effect_baselines(d, weeks=None):
    """dict model -> list over cells of a category pmf (3,)"""
    Cn = len(d["cells"])
    t_now = d["t_now"]
    out = {"Persist": [], "Trail": [], "LinTrend": []}
    for key, nw in (("Persist", FC["BASE"]["eff_persist"]), ("Trail", FC["BASE"]["eff_trail"])):
        for c in range(Cn):
            k = _window_counts_eff(d, c, t_now, nw)
            out[key].append((1.0 + k) / (3.0 + k.sum()))
    nw = FC["BASE"]["eff_lin"]
    fl = FC["BASE"]["eff_floor"]
    wk = np.asarray(weeks, float) if weeks is not None else np.array([t_now + 4.0])
    xf = float(np.mean(wk) - t_now)
    for c in range(Cn):
        m = (d["ci"] == c) & (d["t"] > t_now - nw) & (d["t"] <= t_now)
        t, cnt = d["t"][m] - t_now, d["cnt"][m]
        tot = cnt.sum(axis=0)
        n = tot.sum()
        if n > 0:
            wts = cnt.sum(axis=1)
            code = (cnt[:, 2] - cnt[:, 0])                  # sum of +1/0/-1 per row
            xm = float((wts * t).sum() / n)
            ym = float(code.sum() / n)
            sxx = float((wts * (t - xm) ** 2).sum())
            sxy = float(((t - xm) * (code - ym * wts)).sum())
            slope = sxy / sxx if sxx > 1e-12 else 0.0
            mu = ym + slope * (xf - xm)
        else:
            mu = 0.0
        same = (tot[1] + 1.0) / (n + 3.0)
        mu = float(np.clip(mu, -(1 - same - 2 * fl), 1 - same - 2 * fl))
        ph = (1 - same + mu) / 2
        px = (1 - same - mu) / 2
        p = np.maximum(np.array([px, same, ph]), fl)
        out["LinTrend"].append(p / p.sum())
    return out


# ---------------------------------------------------------------------------------------------------------
# exact discrete log scores
# ---------------------------------------------------------------------------------------------------------
def _lbinom(n, y):
    return math.lgamma(n + 1) - math.lgamma(y + 1) - math.lgamma(n - y + 1)


def _logmeanexp(a):
    m = float(np.max(a))
    return m + math.log(float(np.mean(np.exp(a - m))))


def logscore_usage(pred, y, n):
    """pred: ('beta', a, b) -> beta-binomial log pmf; ('ens', p (B,)) -> log mean_b Binom(y | n, p_b)."""
    if pred[0] == "beta":
        a, b = pred[1], pred[2]
        lb = lambda x, z: math.lgamma(x) + math.lgamma(z) - math.lgamma(x + z)
        return _lbinom(n, y) + lb(a + y, b + n - y) - lb(a, b)
    p = np.clip(np.asarray(pred[1], float), 1e-9, 1 - 1e-9)
    return _logmeanexp(_lbinom(n, y) + y * np.log(p) + (n - y) * np.log1p(-p))


def logscore_effect(P, counts):
    """P: (B,3) ensemble category probs or (3,) pmf; counts (3,) ratings in the block; score per rating."""
    counts = np.asarray(counts, float)
    n = counts.sum()
    if n <= 0:
        return float("nan")
    P = np.asarray(P, float)
    pm = np.clip(P.mean(axis=0) if P.ndim == 2 else P, 1e-12, 1.0)
    return float((counts * np.log(pm)).sum() / n)


def crps_ens(x, y):
    """CRPS of an equally weighted ensemble: mean|x - y| - 0.5 mean|x - x'| (all n^2 pairs)."""
    x = np.sort(np.asarray(x, float))
    n = len(x)
    i = np.arange(1, n + 1)
    return float(np.mean(np.abs(x - y)) - np.sum((2 * i - n - 1) * x) / (n * n))


# ---------------------------------------------------------------------------------------------------------
# gate G1-G4 and claim rules (13 section 6)
# ---------------------------------------------------------------------------------------------------------
def cell_stats(table, cell, t_now):
    """Counts the gate reads for one cell up to week index t_now."""
    t = table[table["week"] <= t_now]
    # bug fix D4 (docs/14b A3b): the history restarts after a silent gap of >= gap_restart consecutive weeks of the
    # teacher (the registered break is 2 weeks; a long silence is not a break). Gaps up to gap_restart - 1 are unchanged.
    ws = sorted(int(x) for x in t["week"].unique())
    start = 0
    for a, b in zip(ws, ws[1:]):
        if b - a - 1 >= FC["G1"]["gap_restart"]:
            start = b
    if start:
        t = t[t["week"] >= start]
    allw = set(t["week"].unique())
    c = t[t["cell"] == cell]
    first_later = max(allw) if allw else -1
    fresh = True
    for w in range(max(0, t_now - FC["G1"]["stale_weeks"] + 1), t_now + 1):
        if int((c["week"] == w).sum()) > 0:
            continue
        teacher_zero = w not in allw
        later_logs = any(x > w for x in allw)
        if teacher_zero and later_logs:
            continue                                   # a break week: not counted against the cell
        fresh = False
    imp = c[[f"imp_{d}_{k}" for d in DOSE_NAMES for k in IMP_CATS]].to_numpy().reshape(-1, 3, 3)
    imp_by_dose = imp.sum(axis=(0, 2))
    res_dose = np.zeros(4)                              # free, little, half, most
    for b in ("usual", "ai_free", "unk"):
        for j, dn in enumerate(("free",) + DOSE_NAMES):
            for k in RES_CATS:
                res_dose[j] += c[f"res_{b}_{dn}_{k}"].sum()
    imp_w = (imp.sum(axis=(1, 2)) > 0)
    return dict(weeks=int(c["week"].nunique()), sessions=int(c["n"].sum()), fresh=bool(fresh),
                int_answers=int(c[["int_little", "int_half", "int_most"]].to_numpy().sum()),
                rated=int(imp_by_dose.sum()), rated_weeks=int(imp_w.sum()), imp_by_dose=imp_by_dose,
                res_n=int(res_dose.sum()), res_by_dose=res_dose, weeks_logged=int(c["week"].nunique()))


def g1(stats, target):
    G = FC["G1"]
    if target == "U-A":
        return stats["weeks"] >= G["ua_weeks"] and stats["sessions"] >= G["ua_sessions"] and stats["fresh"]
    if target == "U-B":
        return (stats["weeks"] >= G["ua_weeks"] and stats["sessions"] >= G["ua_sessions"] and stats["fresh"]
                and stats["int_answers"] >= G["ub_answers"])
    if target == "E-IMP":
        return stats["rated"] >= G["imp_rated"] and stats["rated_weeks"] >= G["imp_weeks"]
    if target == "E-RES":
        r = stats["res_by_dose"]
        return stats["res_n"] >= G["res_n"] and int((r >= G["res_dose_n"]).sum()) >= 2
    raise ValueError(target)


def horizon_cap(weeks_logged):
    return int(min(FC["G1"]["h_max"], weeks_logged // FC["G1"]["h_div"]))


def dose_panel_ok(stats, shape=False):
    """Dose-response panel: >= 8 ratings in each of >= 2 doses (3 for the curve shape)."""
    k = int((np.asarray(stats["imp_by_dose"]) >= FC["G1"]["dose_n"]).sum())
    return k >= (3 if shape else 2)


def g2_margin(verdict):
    m = FC["G2"]["margin"]
    return m * FC["G2"]["experimental_mult"] if verdict == "KEEP-EXPERIMENTAL" else m


def g2(mean_gain, verdict=None):
    return mean_gain is not None and not (isinstance(mean_gain, float) and math.isnan(mean_gain)) and mean_gain >= g2_margin(verdict)


def g3_wide(width80):
    return width80 >= FC["G3"]["width80"]


def g4(target, verdict=None):
    v = FC["VERDICT"][target] if verdict is None else verdict
    return v in (None, "ADOPT", "KEEP-EXPERIMENTAL")


def gate_state(stats_ok, h, cap, g2_ok, wide, g4_ok, weeks_logged_ok=True):
    """HIDDEN-THIN | DESCRIPTIVE ONLY | SHOWN | SHOWN-WIDE | NOT AVAILABLE (13 section 6.5)."""
    if not g4_ok:
        return "NOT AVAILABLE"
    if not stats_ok:
        return "HIDDEN-THIN"
    if h > cap or not g2_ok:
        return "DESCRIPTIVE ONLY"
    return "SHOWN-WIDE" if wide else "SHOWN"


def trend_claim(now, fut, kind="usage"):
    """now, fut: per-draw rates (B,). 'rising'|'falling'|'steady' (13 section 6.3). Net uses delta 0.05."""
    C = FC["CLAIM"]
    p_up = float(np.mean(fut > now))
    delta = C["usage_delta"] if kind == "usage" else C["net_delta"]
    med = float(np.median(fut - now))
    if p_up >= C["p_hi"] and med > delta:
        return "rising"
    if p_up <= C["p_lo"] and med < -delta:
        return "falling"
    return "steady"


def level_label(net_draws):
    """'looks helpful' / 'looks in the way' / 'unclear' from the ensemble of the net effect N = P(helped) - P(hindered)."""
    C = FC["CLAIM"]
    if float(np.mean(net_draws > C["label_delta"])) >= C["label_p"]:
        return "looks helpful"
    if float(np.mean(net_draws < -C["label_delta"])) >= C["label_p"]:
        return "looks in the way"
    return "unclear"


def dose_claim(f_draws, levels):
    """Dose-shape words from the ensemble of f at the three non-zero doses (f_draws (B,nl); levels (nl,)).
    Returns one of 'more helps', 'more hurts', 'best in the middle', 'levels off', None (P >= 0.90 required)."""
    P = FC["CLAIM"]["p_hi"]
    idx = [int(np.argmin(np.abs(levels - v))) for v in (0.15, 0.5, 0.85)]
    f1, f2, f3 = (f_draws[:, i] for i in idx)
    if np.mean(f3 > f1) >= P:
        if np.mean(f3 - f2 < 0.5 * (f2 - f1)) >= P and np.mean(f2 > f1) >= P:
            return "levels off"
        return "more helps"
    if np.mean(f3 < f1) >= P:
        return "more hurts"
    if np.mean((f2 > f1) & (f2 > f3)) >= P:
        return "best in the middle"
    return None


def shape_label(f3, tol=None):
    """3-way-ish label of a dose-response from f at the three doses: flat|rising|plateau|rise-then-fall|falling."""
    tol = FC["SHAPE_TOL"] if tol is None else tol
    f = np.asarray(f3, float)
    if f.max() - f.min() < 2 * tol:
        return "flat"
    d1, d2 = f[1] - f[0], f[2] - f[1]
    if d1 > tol and d2 < -tol:
        return "rise-then-fall"
    if d1 > tol:
        return "rising" if d2 > 0.5 * d1 else "plateau"
    if d1 <= tol and d2 > tol:
        return "rising"
    if d1 < -tol and d2 <= tol:
        return "falling"
    return "falling" if f[2] < f[0] - tol else "flat"


def observed_block(table, cell, weeks, target):
    """Observed block for one cell: usage -> (y, n, per-week n); effect -> (counts(3), per-week rating counts).
    Effect counts include ratings without a dose (they are still ratings the forecaster is scored on)."""
    weeks = list(weeks)
    t = table[(table["cell"] == cell) & table["week"].isin(weeks)]
    g = t.groupby("week").sum(numeric_only=True).reindex(weeks, fill_value=0)
    if target == "U-A":
        return float(g["y"].sum()), float(g["n"].sum()), g["n"].to_numpy(float)
    if target == "U-B":
        n = g["int_little"] + g["int_half"] + g["int_most"]
        return float(g["int_most"].sum()), float(n.sum()), n.to_numpy(float)
    if target == "E-IMP":
        cols = [[f"imp_{d}_{k}" for d in DOSE_NAMES] + [f"imp_nodose_{k}"] for k in IMP_CATS]
    else:
        cols = [[f"res_{b}_{dn}_{k}" for b in ("usual", "ai_free", "unk") for dn in ("free",) + DOSE_NAMES]
                + [f"res_nodose_{k}"] for k in RES_CATS]
    mat = np.stack([g[c].sum(axis=1).to_numpy(float) for c in cols], axis=1)          # (L,3)
    return mat.sum(axis=0), mat.sum(axis=1)


def own_history_gain(table, target, model, t_now, cells, B=None, c_list=(1.0,)):
    """G2: mean log-score gain of `model` over Trail per cell on the teacher's own history (13 section 6.2).
    Three inner origins W-3-4, W-3-2, W-3 (W = weeks logged = t_now + 1), horizon 3, block of 3 weeks, B_INNER
    bootstrap draws, no U-B dose mix (trailing mix). Returns {cell: {c: (mean gain or nan, valid origins)}}."""
    B = FC["B_INNER"] if B is None else B
    G = FC["G2"]
    W = t_now + 1
    gains = {cell: {c: [] for c in c_list} for cell in cells}
    for back in G["origins_back"]:
        o = W - back                                   # origin = number of weeks of training data
        if o < G["min_train_weeks"]:
            continue
        tgt = list(range(o, o + G["block"]))
        usage = target in ("U-A", "U-B")
        f = fit_usage(table, model, target, o - 1) if usage else fit_effect(table, model, target, o - 1)
        fc = (forecast_usage if usage else forecast_effect)(f, G["block"], B=B, block=G["block"])
        d = f.data
        base = (usage_baselines(d, fc["weeks"], B=B) if usage else effect_baselines(d, fc["weeks"]))["Trail"]
        for ci, cell in enumerate(d["cells"]):
            if cell not in gains:
                continue
            ob = observed_block(table, cell, tgt, target)
            wts = np.zeros((len(d["cells"]), len(tgt)))
            if usage:
                y, n, wn = ob
                if n < 1:
                    continue
                wts[ci] = wn
                for c in c_list:
                    bp = block_usage(fc, wts, c)[:, ci]
                    gains[cell][c].append(logscore_usage(("ens", bp), y, n) - logscore_usage(base[ci], y, n))
            else:
                cnt, wn = ob
                if cnt.sum() < 1:
                    continue
                wts[ci] = wn
                for c in c_list:
                    P = block_effect(fc, wts, c)[:, ci, :]
                    gains[cell][c].append(logscore_effect(P, cnt) - logscore_effect(base[ci], cnt))
    return {cell: {c: (float(np.mean(v)) if v else float("nan"), len(v)) for c, v in cd.items()}
            for cell, cd in gains.items()}
