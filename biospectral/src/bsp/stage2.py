"""Stage 2: mechanical localisation (scalar anti-plane model). Nondimensional: Ly = 1, c_hat = c/c_ref in [kappa^-1/2, kappa^1/2].

Operator K[c] u = lam u; lam_hat = lam Ly^2 / c_ref; physical frequency only in scale_check.
Objective: J = sum_k w_k ((lam_k - lam_k*)/lam_k*)^2 - alpha IPR_j/2.25 + beta_v ((mean c - c_mean)/c_mean)^2.
RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED. Untuned outcomes are reported, including failures.
"""
from dataclasses import dataclass, field

import numpy as np
from scipy.optimize import minimize, differential_evolution

from . import design_field as dfld
from . import fv, spectral
from .grid import Grid
from .params import PARAMS

IPR_UNIFORM_11 = 2.25


def default_bounds(kappa=100.0, aspect=1.3, ps=None):
    ps = ps or PARAMS
    return dict(G_min_kPa=1.0, G_max_kPa=1.0 * kappa, rho=ps.get("rho_kg_m3"), aspect=aspect, kappa=float(kappa))


@dataclass
class LocResult:
    c: np.ndarray
    lam: np.ndarray
    U: np.ndarray
    ipr: float
    history: list
    baselines: dict
    s: np.ndarray = None
    theta: np.ndarray = None
    meta: dict = field(default_factory=dict)


class Stage2Problem:
    def __init__(self, N, bounds, targets, mode_index=0, alpha=1e-2, bc=None, Q=10, filt=1.5, beta_v=0.0, c_mean=None,
                 refine=0):
        self.bounds = bounds
        kappa = bounds["kappa"]
        self.cmin, self.cmax = kappa ** -0.5, kappa ** 0.5
        self.grid = Grid(N, 1.0, Nx=int(round(bounds["aspect"] * N)))
        self.bc = fv._bc(bc) if bc is not None else fv.DIRICHLET
        self.targets = np.asarray(targets, float)
        self.nT = len(self.targets)
        self.j = mode_index
        self.alpha = alpha
        self.Qy, self.Qx = Q, int(round(bounds["aspect"] * Q))
        self.filt = filt
        self.beta = 4.0
        self.beta_v = beta_v
        self.c_mean = c_mean
        self.k = self.nT + 3
        self.nevals = 0
        self.degenerate_hits = 0
        # optional fine grid (refine = integer factor, e.g. 2): the eigenvalue-target terms are enforced on BOTH the
        # design grid and the refined grid (same theta, physical filter radius scaled in cells), so the 1% eigenvalue
        # criterion holds on both and is not a discretisation artefact (defect D6).
        self.refine = int(refine)
        self.fine = None
        if self.refine > 1:
            Nf = N * self.refine
            self.fine = dict(grid=Grid(Nf, 1.0, Nx=int(round(bounds["aspect"] * Nf))), filt=filt * self.refine)

    def c_from_s(self, s):
        return self.cmin + s * (self.cmax - self.cmin)

    def evaluate_eig_only(self, c, grid, grad=True):
        """Eigenvalue-target residual sum_k r_k^2 on an arbitrary grid (used on the refined grid)."""
        lam, U, _ = spectral.eigen_solve(c, grid, self.bc, k=self.k)
        r = (lam[:self.nT] - self.targets) / self.targets
        J = float(np.sum(r ** 2))
        if not grad:
            return J, None, lam
        gc = np.zeros_like(c)
        for k in range(self.nT):
            gc += 2 * r[k] / self.targets[k] * spectral.lam_grad(U[:, k], c, grid, self.bc)
        return J, gc, lam

    def evaluate(self, c, grad=True):
        self.nevals += 1
        grid, bc = self.grid, self.bc
        lam, U, _ = spectral.eigen_solve(c, grid, bc, k=max(self.k, self.j + 3))
        r = (lam[:self.nT] - self.targets) / self.targets
        I = spectral.ipr(U[:, self.j], grid)
        J = float(np.sum(r ** 2) - self.alpha * I / IPR_UNIFORM_11)
        pen = 0.0
        if self.beta_v and self.c_mean:
            pen = self.beta_v * ((c.mean() - self.c_mean) / self.c_mean) ** 2
            J += pen
        if not grad:
            return J, None, lam, U, I
        gc = np.zeros_like(c)
        for k in range(self.nT):
            gc += 2 * r[k] / self.targets[k] * spectral.lam_grad(U[:, k], c, grid, bc)
        if self.alpha != 0:
            gi, deg = spectral.ipr_grad(lam, U, self.j, c, grid, bc)
            self.degenerate_hits += int(deg)
            gc -= self.alpha / IPR_UNIFORM_11 * gi
        if self.beta_v and self.c_mean:
            gc += 2 * self.beta_v * (c.mean() - self.c_mean) / self.c_mean ** 2 / c.size
        return J, gc, lam, U, I

    def objective(self, theta_flat, beta=None):
        theta = theta_flat.reshape(self.Qy, self.Qx)
        s, cache = dfld.build(theta, self.grid, beta or self.beta, self.filt)
        c = self.c_from_s(s)
        J, gc, *_ = self.evaluate(c)
        g_theta = dfld.vjp(cache, gc * (self.cmax - self.cmin)).ravel()
        if self.fine is not None:
            sf, cachef = dfld.build(theta, self.fine["grid"], beta or self.beta, self.fine["filt"])
            Jf, gcf, _ = self.evaluate_eig_only(self.c_from_s(sf), self.fine["grid"])
            J += Jf
            g_theta = g_theta + dfld.vjp(cachef, gcf * (self.cmax - self.cmin)).ravel()
        return J, g_theta


def continuum_uniform_eigs(grid, nT=3):
    """Analytic Dirichlet eigenvalues pi^2 (m^2/Lx^2 + n^2/Ly^2) of the uniform c = 1 rectangle (nT smallest).
    Mesh independent (defect D6: the targets used to be the N=40 DISCRETE eigenvalues, which carry an O(h^2)
    error, so the 1% criterion was only met on the design grid)."""
    mm = np.arange(1, 8)
    lam = np.sort((np.pi ** 2 * (mm[:, None] ** 2 / grid.Lx ** 2 + mm[None, :] ** 2 / grid.Ly ** 2)).ravel())
    return lam[:nT]


def uniform_targets(N, bounds, scale=1.0, nT=3, gap=False, continuum=True):
    """lam*_k = scale * lam_k^uniform(c_ref), c_ref = 1 in nondimensional units.
    continuum=True (default): analytic continuum eigenvalues, so the target does not depend on the design mesh.
    continuum=False reproduces the earlier discrete-N targets (kept only for comparison)."""
    grid = Grid(N, 1.0, Nx=int(round(bounds["aspect"] * N)))
    if continuum:
        lam = continuum_uniform_eigs(grid, nT + 2)
    else:
        lam, _, _ = spectral.eigen_solve(np.ones((grid.Ny, grid.Nx)), grid, fv.DIRICHLET, k=nT + 2)
    t = scale * lam[:nT]
    if gap:
        t = t.copy()
        t[1] = 1.4 * t[0]
        t[2] = max(t[2], 1.2 * t[1])
    return t


def soft_inclusion_theta(prob, area=0.12, depth=-2.0):
    Qy, Qx = prob.Qy, prob.Qx
    th = np.full((Qy, Qx), 2.0)
    wy = max(1, int(round(np.sqrt(area) * Qy)))
    wx = max(1, int(round(np.sqrt(area) * Qx)))
    th[Qy // 2 - wy // 2:Qy // 2 - wy // 2 + wy, Qx // 2 - wx // 2:Qx // 2 - wx // 2 + wx] = depth
    return th


def optimise(prob, seed, maxiter=200, betas=(2.0, 4.0, 8.0), init=None):
    rng = np.random.default_rng(seed)
    theta = init.copy() if init is not None else rng.normal(0, 0.5, (prob.Qy, prob.Qx))
    hist = []
    for beta in betas:
        prob.beta = beta
        res = minimize(prob.objective, theta.ravel(), args=(beta,), jac=True, method="L-BFGS-B",
                       bounds=[(-3, 3)] * theta.size, options=dict(maxiter=maxiter, ftol=1e-12, gtol=1e-8))
        theta = res.x.reshape(prob.Qy, prob.Qx)
        hist.append(dict(beta=beta, J=float(res.fun), nit=int(res.nit), nfev=int(res.nfev)))
    prob.beta = betas[-1]
    s, _ = dfld.build(theta, prob.grid, betas[-1], prob.filt)
    c = prob.c_from_s(s)
    J, _, lam, U, I = prob.evaluate(c, grad=False)
    out = dict(seed=seed, theta=theta, s=s, c=c, J=J, lam=lam, U=U, ipr=I, history=hist,
               eig_err=np.abs(lam[:prob.nT] - prob.targets) / prob.targets)
    if prob.fine is not None:
        sf, _ = dfld.build(theta, prob.fine["grid"], betas[-1], prob.fine["filt"])
        _, _, lamf = prob.evaluate_eig_only(prob.c_from_s(sf), prob.fine["grid"], grad=False)
        out["eig_err_fine"] = np.abs(lamf[:prob.nT] - prob.targets) / prob.targets
    return out


def optimise_de(prob, seed, Q=(4, 5), maxiter=30, popsize=8):
    """Fallback: differential evolution on a Qy x Qx = 4x5 coefficient set (20 coefficients)."""
    qy, qx = Q
    old = (prob.Qy, prob.Qx)
    prob.Qy, prob.Qx = qy, qx
    prob.beta = 4.0

    def f(x):
        th = x.reshape(qy, qx)
        s, _ = dfld.build(th, prob.grid, 4.0, prob.filt)
        return prob.evaluate(prob.c_from_s(s), grad=False)[0]

    r = differential_evolution(f, [(-3, 3)] * (qy * qx), seed=seed, maxiter=maxiter, popsize=popsize, tol=1e-10,
                               polish=False)
    th = r.x.reshape(qy, qx)
    s, _ = dfld.build(th, prob.grid, 4.0, prob.filt)
    c = prob.c_from_s(s)
    J, _, lam, U, I = prob.evaluate(c, grad=False)
    prob.Qy, prob.Qx = old
    return dict(seed=seed, theta=th, s=s, c=c, J=J, lam=lam, U=U, ipr=I, history=[dict(method="DE", J=float(r.fun), nfev=int(r.nfev))],
                eig_err=np.abs(lam[:prob.nT] - prob.targets) / prob.targets)


def baselines(prob, n=20, seed=100):
    """(a) uniform, (b1) random smooth, (b2) correlated blocks, (c) hand-made soft inclusion. IPR of mode j."""
    grid = prob.grid
    out = {}
    c0 = np.ones((grid.Ny, grid.Nx))
    lam, U, _ = spectral.eigen_solve(c0, grid, prob.bc, k=prob.j + 3)
    out["uniform"] = dict(ipr=spectral.ipr(U[:, prob.j], grid), area80=spectral.area_fraction_for_energy(U[:, prob.j], grid))
    b1, a1, b2, a2 = [], [], [], []
    for k in range(n):
        rng = np.random.default_rng(seed + k)
        th = rng.normal(0, 1.5, (prob.Qy, prob.Qx))
        s, _ = dfld.build(th, grid, 4.0, prob.filt)
        lam, U, _ = spectral.eigen_solve(prob.c_from_s(s), grid, prob.bc, k=prob.j + 3)
        b1.append(spectral.ipr(U[:, prob.j], grid))
        a1.append(spectral.area_fraction_for_energy(U[:, prob.j], grid))
        rng = np.random.default_rng(seed + 1000 + k)
        bl = 4
        w = rng.normal(0, 1.0, (int(np.ceil(grid.Ny / bl)), int(np.ceil(grid.Nx / bl))))
        z = np.kron(w, np.ones((bl, bl)))[:grid.Ny, :grid.Nx]
        Wy, Wx = dfld._filter_matrix(grid.Ny, 1.0), dfld._filter_matrix(grid.Nx, 1.0)
        z = Wy @ z @ Wx.T
        s = 1 / (1 + np.exp(-4.0 * 2.0 * z))
        lam, U, _ = spectral.eigen_solve(prob.c_from_s(s), grid, prob.bc, k=prob.j + 3)
        b2.append(spectral.ipr(U[:, prob.j], grid))
        a2.append(spectral.area_fraction_for_energy(U[:, prob.j], grid))
    out["random_smooth"] = dict(ipr=np.array(b1), area80=np.array(a1), median=float(np.median(b1)))
    out["random_blocks"] = dict(ipr=np.array(b2), area80=np.array(a2), median=float(np.median(b2)))
    th = soft_inclusion_theta(prob)
    s, _ = dfld.build(th, grid, 8.0, prob.filt)
    lam, U, _ = spectral.eigen_solve(prob.c_from_s(s), grid, prob.bc, k=prob.j + 3)
    out["soft_inclusion"] = dict(ipr=spectral.ipr(U[:, prob.j], grid),
                                 area80=spectral.area_fraction_for_energy(U[:, prob.j], grid))
    return out


RANDOM_BASELINE_CAVEAT = ("localisation is judged against the distribution of random-disorder designs with the SAME stiffness "
                          "bounds: it is claimed only if the optimised IPR exceeds EVERY sampled random baseline (n given in "
                          "random_baseline_n). Random designs are unconstrained (they do not hit the eigenvalue targets), the "
                          "optimised design is; a soft island is the known soft-defect mode, not a new effect.")


def judge(prob, run, base, thr_ipr=6.0, thr_ratio=2.0, thr_area=0.15):
    """Acceptance verdict (thresholds never loosened): eigen errors <=1% (on the design grid and, if used, the refined grid),
    IPR>=6, >=2x median of both random baselines, area80<=15%, AND (fix D5) IPR above every sampled random-smooth and
    random-block baseline. `localized_vs_median_only` keeps the earlier weaker definition for transparency."""
    u = run["U"][:, prob.j]
    a80 = spectral.area_fraction_for_energy(u, prob.grid, 0.8)
    med = max(base["random_smooth"]["median"], base["random_blocks"]["median"])
    rs, rb = np.asarray(base["random_smooth"]["ipr"]), np.asarray(base["random_blocks"]["ipr"])
    I = float(run["ipr"])
    eig_fine = run.get("eig_err_fine")
    v = dict(eig_ok=bool(np.all(run["eig_err"][:3] <= 0.01) and (eig_fine is None or np.all(eig_fine[:3] <= 0.01))),
             eig_err=[float(x) for x in run["eig_err"][:3]],
             eig_err_refined_grid=None if eig_fine is None else [float(x) for x in eig_fine[:3]],
             ipr=I, ipr_ge_6=bool(I >= thr_ipr),
             ipr_over_median_random=float(I / med), beats_random_2x=bool(I >= thr_ratio * med),
             area80=float(a80), area80_le_15=bool(a80 <= thr_area),
             random_baseline_n=int(len(rs)), random_smooth_max=float(rs.max()), random_blocks_max=float(rb.max()),
             random_smooth_frac_ge_optimised=float(np.mean(rs >= I)),
             random_blocks_frac_ge_optimised=float(np.mean(rb >= I)),
             beats_all_random_baselines=bool(I > rs.max() and I > rb.max()),
             random_baseline_caveat=RANDOM_BASELINE_CAVEAT)
    v["localized_vs_median_only"] = bool(v["eig_ok"] and v["ipr_ge_6"] and v["beats_random_2x"] and v["area80_le_15"])
    v["localized_claim_valid"] = bool(v["localized_vs_median_only"] and v["beats_all_random_baselines"])
    return v


def run_localization(targets=None, mode_index=0, bounds=None, seed=0, N=40, alpha=1e-2, n_seeds=5, maxiter=200,
                     scale=1.0, gap=False, n_baseline=20, verbose=False, use_de=False, refine=0):
    """Multi-start L-BFGS-B localisation. Returns LocResult (best by judged eigen error then IPR) with all seeds in meta."""
    bounds = bounds or default_bounds(100.0)
    if targets is None:
        targets = uniform_targets(N, bounds, scale=scale, gap=gap)
    prob = Stage2Problem(N, bounds, targets, mode_index, alpha, refine=refine)
    runs = []
    for k in range(n_seeds):
        init = soft_inclusion_theta(prob) if k == 0 else None
        r = optimise(prob, seed + k, maxiter=maxiter, init=init)
        runs.append(r)
        if verbose:
            print(f"  seed {seed + k}: J={r['J']:.4f} IPR={r['ipr']:.3f} eig_err={np.round(r['eig_err'], 4)}")
    base = baselines(prob, n_baseline)
    if use_de:
        runs.append(optimise_de(prob, seed))
    ok = [r for r in runs if np.all(r["eig_err"][:3] <= 0.01) and np.all(r.get("eig_err_fine", r["eig_err"])[:3] <= 0.01)]
    best = max(ok, key=lambda r: r["ipr"]) if ok else min(runs, key=lambda r: float(max(np.max(r["eig_err"][:3]), np.max(r.get("eig_err_fine", r["eig_err"])[:3]))))
    verdict = judge(prob, best, base)
    return LocResult(c=best["c"], lam=best["lam"], U=best["U"], ipr=best["ipr"], history=best["history"],
                     baselines=base, s=best["s"], theta=best["theta"],
                     meta=dict(N=N, alpha=alpha, kappa=bounds["kappa"], targets=list(map(float, targets)),
                               verdict=verdict, mode_index=mode_index, degenerate_hits=prob.degenerate_hits,
                               all_seeds=[dict(seed=r["seed"], J=float(r["J"]), ipr=float(r["ipr"]),
                                               eig_err=[float(x) for x in r["eig_err"]]) for r in runs],
                               G_in_bounds=bool(np.all(best["c"] >= prob.cmin - 1e-12) and np.all(best["c"] <= prob.cmax + 1e-12)),
                               n_unverified=PARAMS.n_unverified()))


def pareto(N=40, kappa=100.0, alphas=None, seed=0, maxiter=150, scale=1.0, n_seeds=2, verbose=False, refine=0):
    """Weighted-sum sweep over alpha. Returns list of dict(alpha, ipr, max_eig_err, ...) and the best runs."""
    alphas = np.logspace(-5, -1, 9) if alphas is None else alphas
    bounds = default_bounds(kappa)
    targets = uniform_targets(N, bounds, scale=scale)
    out = []
    for a in alphas:
        prob = Stage2Problem(N, bounds, targets, 0, a, refine=refine)
        runs = [optimise(prob, seed + k, maxiter=maxiter, init=soft_inclusion_theta(prob) if k == 0 else None)
                for k in range(n_seeds)]
        r = min(runs, key=lambda r: r["J"])
        out.append(dict(alpha=float(a), ipr=float(r["ipr"]), eig_err=[float(x) for x in r["eig_err"][:3]],
                        max_eig_err=float(max(np.max(r["eig_err"][:3]), np.max(r.get("eig_err_fine", r["eig_err"])[:3]))),
                        J=float(r["J"]), run=r))
        if verbose:
            print(f"  alpha={a:.1e} IPR={r['ipr']:.3f} max eig err={out[-1]['max_eig_err']:.4f}")
    return out
