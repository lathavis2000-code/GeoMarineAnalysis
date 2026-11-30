"""Stage 1: design c(x,y) (via s) so a diffusing enzyme (MMP class) reaches a target distance, with a pore-size cap.

Steady model: -div(D grad E) + loss E = g(x - x_s) (g normalised, S=1; only ratios matter).
Reach is measured along +x and +y from the source cell with threshold tau = E_thr_rel * sum(g E h^2).
RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED.
"""
from collections import namedtuple
from dataclasses import dataclass, field

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.optimize import minimize, minimize_scalar

from . import design_field as dfld
from . import fv, materials, transport
from .grid import Grid
from .params import (MaterialParams, EnzymeParams, SoluteParams, ReachTarget, PARAMS)

OMEGA = 0.05


@dataclass
class DesignResult:
    s: np.ndarray
    theta: np.ndarray
    E: np.ndarray
    J_hist: list
    reach: dict
    cap_ok: bool
    baseline: dict
    feasible: bool
    all_seed_J: list
    meta: dict = field(default_factory=dict)


REACH_STRIP_HALFWIDTH_UM = 5.0   # physical half-width of the averaging strip (um); NOT a number of cells (fix D2)


def source_centre(grid, src="center"):
    """Physical source centre (um): exact, independent of the grid (fix D2: it used to snap to a cell centre,
    which moved the source by up to h/2 relative to the design field and made the reach mesh-dependent)."""
    if src == "left":
        return 0.15 * grid.Lx, 0.5 * grid.Ly
    return 0.5 * grid.Lx, 0.5 * grid.Ly


def source_setup(grid, enz, src="center"):
    x0, y0 = source_centre(grid, src)
    i0 = int(np.clip(np.floor(x0 / grid.h), 0, grid.Nx - 1))
    j0 = int(np.clip(np.floor(y0 / grid.h), 0, grid.Ny - 1))
    g = transport.source_blob(grid, enz.src_sigma_um, center=(x0, y0))
    return g, (i0, j0)


def _centroid(grid, g):
    w = g / g.sum()
    return float((w * grid.X).sum()), float((w * grid.Y).sum())


def ray_geometry(grid, x0, y0, halfwidth_um=None):
    """Strips along +x and +y from the physical source centre (x0, y0).

    The strip half-width is a PHYSICAL length (cells whose centre lies within halfwidth of the axis), so the
    measured reach does not depend on the number of cells in the strip. Returns (X, Y, d0x, d0y): flat index arrays
    (n_rows, m) and the distance of the first profile sample from the source centre.
    """
    hw = REACH_STRIP_HALFWIDTH_UM if halfwidth_um is None else halfwidth_um
    cols = np.nonzero(grid.xc >= x0)[0]
    rows = np.nonzero(grid.yc >= y0)[0]
    band_y = np.nonzero(np.abs(grid.yc - y0) <= hw)[0]
    band_x = np.nonzero(np.abs(grid.xc - x0) <= hw)[0]
    if len(band_y) == 0:
        band_y = np.array([int(np.argmin(np.abs(grid.yc - y0)))])
    if len(band_x) == 0:
        band_x = np.array([int(np.argmin(np.abs(grid.xc - x0)))])
    X = np.stack([j * grid.Nx + cols for j in band_y])
    Y = np.stack([rows * grid.Nx + i for i in band_x])
    return X, Y, float(grid.xc[cols[0]] - x0), float(grid.yc[rows[0]] - y0)


def ray_indices(grid, i0, j0):
    """Compatibility wrapper (strips about the cell-index source position); prefer ray_geometry."""
    X, Y, _, _ = ray_geometry(grid, grid.xc[i0], grid.yc[j0])
    return X, Y


def measured_reach(E, grid, g, enz, i0=None, j0=None):
    """Grid-measured reach: first downward crossing of tau with linear interpolation (um), per axis.
    Distances are measured from the physical source centre (centroid of g); strip width is physical."""
    E = E.ravel()
    tau = enz.E_thr_rel * float(np.sum(g.ravel() * E) * grid.h ** 2)
    x0, y0 = _centroid(grid, g)
    X, Y, d0x, d0y = ray_geometry(grid, x0, y0)
    out = {"tau": tau}
    for name, S, d0 in (("x", X, d0x), ("y", Y, d0y)):
        prof = E[S].mean(axis=0)
        if prof[0] < tau:
            out["R" + name] = 0.0
            continue
        below = np.nonzero(prof < tau)[0]
        if len(below) == 0:
            out["R" + name] = d0 + (len(prof) - 1) * grid.h
            out["R" + name + "_capped"] = True
            continue
        k = below[0]
        f = (prof[k - 1] - tau) / (prof[k - 1] - prof[k])
        out["R" + name] = d0 + (k - 1 + f) * grid.h
    return out


def uniform_reach(s_val, grid, mat, solute, enz, src="center", bc=None):
    f = materials.fields(np.full((grid.Ny, grid.Nx), s_val), mat, solute, enz)
    g, (i0, j0) = source_setup(grid, enz, src)
    E = transport.steady_state(f["D"], f["loss"], g, grid, bc)
    return measured_reach(E, grid, g, enz, i0, j0)


class Stage1Problem:
    def __init__(self, grid, mat, solute, enz, target, bc=None, reg_tv=None):
        self.grid, self.mat, self.solute, self.enz, self.target = grid, mat, solute, enz, target
        self.bc = fv._bc(bc)
        self.g, (self.i0, self.j0) = source_setup(grid, enz, target.src)
        x0, y0 = _centroid(grid, self.g)
        self.X, self.Y, self.d0x, self.d0y = ray_geometry(grid, x0, y0)
        self.reg_tv = PARAMS.get("reg_tv") if reg_tv is None else reg_tv
        self.beta = 4.0
        self.filt = PARAMS.get("filter_radius_cells")

    def evaluate(self, s, want_grad=True, tv_weight=None):
        grid, enz = self.grid, self.enz
        f = materials.fields(s, self.mat, self.solute, enz)
        A = fv.assemble_K(f["D"], grid, self.bc) + sp.diags(f["loss"].ravel())
        lu = spla.splu(A.tocsc())
        E = lu.solve(self.g.ravel())
        Ef = E
        h = grid.h
        tau = enz.E_thr_rel * float(np.sum(self.g.ravel() * Ef) * h ** 2)
        J = 0.0
        dJdE = np.zeros_like(Ef)
        dJdtau = 0.0
        Rs = {}
        for name, S, Rt, d0 in (("x", self.X, self.target.Rx_um, self.d0x), ("y", self.Y, self.target.Ry_um, self.d0y)):
            prof = Ef[S].mean(axis=0)
            z = (prof / tau - 1.0) / OMEGA
            sg = 1.0 / (1.0 + np.exp(-z))
            R = d0 + h * (sg.sum() - 0.5)
            Rs[name] = R
            J += (R / Rt - 1.0) ** 2
            dJdR = 2 * (R / Rt - 1.0) / Rt
            dsg = sg * (1 - sg)
            dR_dprof = h * dsg / (OMEGA * tau)
            dR_dtau = -h * np.sum(dsg * prof) / (OMEGA * tau ** 2)
            for r in range(S.shape[0]):
                np.add.at(dJdE, S[r], dJdR * dR_dprof / S.shape[0])
            dJdtau += dJdR * dR_dtau
        dJdE = dJdE + dJdtau * enz.E_thr_rel * self.g.ravel() * h ** 2
        tvw = self.reg_tv if tv_weight is None else tv_weight
        tvv, tvg = dfld.tv(s)
        J += tvw * tvv
        if not want_grad:
            return J, None, E.reshape(grid.Ny, grid.Nx), Rs
        lam = lu.solve(dJdE)
        lam2 = lam.reshape(grid.Ny, grid.Nx)
        E2 = E.reshape(grid.Ny, grid.Nx)
        gD = -fv.dK_dc_apply(E2, lam2, f["D"], grid, self.bc)
        gl = -lam2 * E2
        gs = gD * f["dD_ds"] + gl * f["dloss_ds"] + tvw * tvg
        return J, gs, E2, Rs

    def objective(self, theta_flat, shape, beta=None, filt=None):
        theta = theta_flat.reshape(shape)
        s, cache = dfld.build(theta, self.grid, beta or self.beta, filt if filt is not None else self.filt)
        J, gs, _, _ = self.evaluate(s)
        return J, dfld.vjp(cache, gs).ravel()


def feasible_range(grid, mat, solute, enz, target):
    r0 = uniform_reach(0.0, grid, mat, solute, enz, target.src)
    r1 = uniform_reach(1.0, grid, mat, solute, enz, target.src)
    ok = (min(r0["Rx"], r1["Rx"]) <= target.Rx_um <= max(r0["Rx"], r1["Rx"]) and
          min(r0["Ry"], r1["Ry"]) <= target.Ry_um <= max(r0["Ry"], r1["Ry"]))
    return ok, r0, r1


def default_target(grid, mat, solute, enz, ax=1.25, ay=0.8, src="center"):
    Ru = uniform_reach(0.5, grid, mat, solute, enz, src)
    return ReachTarget(Rx_um=ax * Ru["Rx"], Ry_um=ay * Ru["Ry"], E_thr_rel=enz.E_thr_rel, src=src)


def run_design(target, mat=None, enzyme=None, seed=0, N=80, L=400.0, Q=10, seeds=None, maxiter=150,
               betas=(2.0, 4.0, 8.0), solute=None, bc=None, verbose=False):
    """Optimise theta for the reach target. Returns DesignResult; all seeds' final J are kept."""
    mat = mat or MaterialParams.from_params()
    enz = enzyme or EnzymeParams.from_params()
    solute = solute or SoluteParams.mmp()
    grid = Grid(N, L)
    prob = Stage1Problem(grid, mat, solute, enz, target, bc)
    feasible, r0, r1 = feasible_range(grid, mat, solute, enz, target)
    seeds = list(seeds) if seeds is not None else [seed + k for k in range(5)]
    runs = []
    for sd in seeds:
        rng = np.random.default_rng(sd)
        theta = rng.normal(0, 0.3, (Q, Q))
        Jh = []
        for beta in betas:
            res = minimize(prob.objective, theta.ravel(), args=((Q, Q), beta), jac=True, method="L-BFGS-B",
                           bounds=[(-3, 3)] * (Q * Q), options=dict(maxiter=maxiter, ftol=1e-12, gtol=1e-8))
            theta = res.x.reshape(Q, Q)
            Jh.append(float(res.fun))
        s, _ = dfld.build(theta, grid, betas[-1], prob.filt)
        J, _, E, _ = prob.evaluate(s, want_grad=False)
        R = measured_reach(E, grid, prob.g, enz, prob.i0, prob.j0)
        err = max(abs(R["Rx"] - target.Rx_um) / target.Rx_um, abs(R["Ry"] - target.Ry_um) / target.Ry_um)
        runs.append(dict(seed=sd, theta=theta, s=s, E=E, J_hist=Jh, J=float(J), reach=R, err=float(err)))
        if verbose:
            print(f"seed {sd}: J={J:.3e} Rx={R['Rx']:.1f}/{target.Rx_um:.1f} Ry={R['Ry']:.1f}/{target.Ry_um:.1f} err={err:.3f}")
    best = min(runs, key=lambda r: r["err"])
    s = best["s"]
    p = materials.pore_size(s, mat)
    cap_ok = bool(np.all(p <= mat.pore_cap_um + 1e-12) and mat.pore_cap_um <= mat.d_squeeze_um - mat.margin_um + 1e-12)
    # uniform baseline: best uniform s = coarse scan, then bounded 1D refinement (fix D8: the 41-point scan alone
    # overstated the baseline error, 25% vs the true optimum ~22%)
    def _uerr(sv):
        Ru = uniform_reach(float(sv), grid, mat, solute, enz, target.src, bc)
        e = max(abs(Ru["Rx"] - target.Rx_um) / target.Rx_um, abs(Ru["Ry"] - target.Ry_um) / target.Ry_um)
        return float(e), Ru
    scan = np.linspace(0, 1, 41)
    errs = [_uerr(sv)[0] for sv in scan]
    k = int(np.argmin(errs))
    lo, hi = scan[max(k - 1, 0)], scan[min(k + 1, len(scan) - 1)]
    ref = minimize_scalar(lambda v: _uerr(v)[0], bounds=(lo, hi), method="bounded", options=dict(xatol=1e-6))
    sbest = float(ref.x) if ref.fun <= errs[k] else float(scan[k])
    e_best, R_best = _uerr(sbest)
    best_u = dict(s=sbest, err=e_best, reach=R_best)
    return DesignResult(s=s, theta=best["theta"], E=best["E"], J_hist=best["J_hist"], reach=best["reach"],
                        cap_ok=cap_ok, baseline=best_u, feasible=bool(feasible),
                        all_seed_J=[dict(seed=r["seed"], J=r["J"], err=r["err"], Rx=r["reach"]["Rx"],
                                         Ry=r["reach"]["Ry"]) for r in runs],
                        meta=dict(N=N, L=L, Q=Q, beta=betas[-1], filter_radius_cells=prob.filt,
                                  R_uniform_s0=(r0["Rx"], r0["Ry"]), R_uniform_s1=(r1["Rx"], r1["Ry"]),
                                  p_max_um=float(p.max()), pore_cap_um=mat.pore_cap_um, d_squeeze_um=mat.d_squeeze_um, target=target.__dict__))


def reevaluate(theta, beta, filt, N, L, mat, solute, enz, target):
    """Re-evaluate (not re-optimise) a design on another grid; filter radius scales with N to stay physical."""
    grid = Grid(N, L)
    prob = Stage1Problem(grid, mat, solute, enz, target)
    s, _ = dfld.build(theta, grid, beta, filt)
    _, _, E, _ = prob.evaluate(s, want_grad=False)
    return measured_reach(E, grid, prob.g, enz, prob.i0, prob.j0), s


def point_source_check(N=256, L=1000.0, ell_frac=1 / 12, nimg=3):
    """Single-cell source in a Neumann square vs image-sum K0 reference. Returns (r, rel_err) arrays for r in [5h,0.4L]."""
    from scipy.special import k0
    grid = Grid(N, L)
    D = 1.0
    ell = L * ell_frac
    k = D / ell ** 2
    src = np.zeros((N, N))
    i0 = N // 2
    src[i0, i0] = 1.0 / grid.h ** 2
    E = transport.steady_state(np.full((N, N), D), k, src, grid)
    x0 = grid.xc[i0]
    X, Y = grid.X - x0, grid.Y - x0
    ref = np.zeros_like(E)
    # image positions of a Neumann box: reflections x -> +-x0 + 2mL
    for mx in range(-nimg, nimg + 1):
        for sx in (1, -1):
            for my in range(-nimg, nimg + 1):
                for sy in (1, -1):
                    xi = sx * x0 + 2 * mx * L
                    yi = sy * x0 + 2 * my * L
                    r = np.sqrt((grid.X - xi) ** 2 + (grid.Y - yi) ** 2)
                    r = np.maximum(r, 1e-12)
                    ref += k0(r / ell) / (2 * np.pi * D)
    r = np.sqrt(X ** 2 + Y ** 2)
    row = i0
    rr = r[row, i0:]
    sel = (rr >= 5 * grid.h) & (rr <= 0.4 * L)
    err = np.abs(E[row, i0:] - ref[row, i0:]) / ref[row, i0:]
    return rr[sel], err[sel]
