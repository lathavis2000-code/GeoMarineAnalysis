"""Transport solvers on the FV operator.

Equation: cap dE/dt = div(D grad E) - loss E + b(x); b = pointwise source rate (um, s units).
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
from scipy.optimize import brentq

from . import fv


def source_blob(grid, sigma_um, center=None):
    """Gaussian blob g normalised so sum(g h^2) = 1; centred on a cell centre."""
    if center is None:
        center = (grid.xc[grid.Nx // 2], grid.yc[grid.Ny // 2])
    r2 = (grid.X - center[0]) ** 2 + (grid.Y - center[1]) ** 2
    g = np.exp(-0.5 * r2 / sigma_um ** 2)
    return g / (g.sum() * grid.h ** 2)


def _full(x, grid):
    x = np.asarray(x, float)
    if x.ndim == 0:
        return np.full((grid.Ny, grid.Nx), float(x))
    return x


def _assemble(D, loss, grid, bc):
    A = fv.assemble_K(D, grid, bc) + sp.diags(_full(loss, grid).ravel())
    return A.tocsc()


def make_steady_factor(D, k_decay, grid, bc=None):
    bc = fv._bc(bc)
    k = _full(k_decay, grid)
    all_neu = all(v == "neumann" for v in bc.values())
    if all_neu and not np.any(k > 0):
        raise ValueError("singular steady problem: all-Neumann with zero loss")
    return spla.splu(_assemble(D, k, grid, bc))


def steady_state(D, k_decay, source, grid, bc=None, R=1):
    """Solve (K[D] + diag(k)) E = source (pointwise rate). R is unused at steady state."""
    src = _full(source, grid)
    if not np.any(src != 0):
        return np.zeros((grid.Ny, grid.Nx))
    lu = make_steady_factor(D, k_decay, grid, bc)
    return lu.solve(src.ravel()).reshape(grid.Ny, grid.Nx)


class TransientStepper:
    """theta-method stepper with a reusable factorisation."""

    def __init__(self, D, cap, loss, grid, bc, dt, theta=0.5):
        self.grid, self.dt, self.theta = grid, dt, theta
        self.C = sp.diags(_full(cap, grid).ravel())
        A = _assemble(D, loss, grid, fv._bc(bc))
        self.rhs_mat = (self.C / dt - (1 - theta) * A).tocsr()
        self.lu = spla.splu((self.C / dt + theta * A).tocsc())

    def step(self, E, b):
        return self.lu.solve(self.rhs_mat @ E + b)


def transient(D, R, k, source, t_end, dt, grid, bc=None, E0=None, theta=0.5, n_snap=50):
    """Returns (t_snap, E_hist (m,Ny,Nx), mass_hist (nsteps+1,)); mass = sum(R E h^2). Constant source."""
    nsteps = max(1, int(round(t_end / dt)))
    dt = t_end / nsteps
    st = TransientStepper(D, R, k, grid, bc, dt, theta)
    b = _full(source, grid).ravel()
    E = np.zeros(grid.n) if E0 is None else np.asarray(E0, float).ravel().copy()
    Cd = _full(R, grid).ravel()
    h2 = grid.h ** 2
    mass_hist = [np.sum(Cd * E) * h2]
    snap_steps = set(np.unique(np.round(np.linspace(0, nsteps, n_snap)).astype(int)))
    ts, hist = [], []
    if 0 in snap_steps:
        ts.append(0.0)
        hist.append(E.reshape(grid.Ny, grid.Nx).copy())
    for n in range(1, nsteps + 1):
        E = st.step(E, b)
        mass_hist.append(np.sum(Cd * E) * h2)
        if n in snap_steps:
            ts.append(n * dt)
            hist.append(E.reshape(grid.Ny, grid.Nx).copy())
    return np.array(ts), np.array(hist), np.array(mass_hist)


def nutrient(D, eps, q, K_m, C_bc, grid, bc=None, tol=1e-10, maxit=60):
    """Steady Michaelis-Menten uptake: K[D] C + eps q C/(K_m + C) = bc terms. Newton with backtracking.
    bc: Dirichlet sides get value C_bc (default: left/right Dirichlet, top/bottom Neumann)."""
    if bc is None:
        bc = {"left": "dirichlet", "right": "dirichlet", "bottom": "neumann", "top": "neumann"}
    bc = fv._bc(bc)
    K = fv.assemble_K(D, grid, bc)
    vals = {s: C_bc for s in bc if bc[s] == "dirichlet"}
    rhs = fv.bc_rhs(D, grid, bc, vals)
    eq = _full(eps, grid).ravel() * q
    C = np.full(grid.n, float(C_bc))

    def resid(C):
        return K @ C + eq * C / (K_m + C) - rhs

    r = resid(C)
    ref = np.linalg.norm(rhs) + np.linalg.norm(eq) + 1e-300
    for _ in range(maxit):
        if np.linalg.norm(r) <= 1e-12 * ref:
            break
        J = (K + sp.diags(eq * K_m / (K_m + C) ** 2)).tocsc()
        dC = spla.spsolve(J, -r)
        a = 1.0
        for _ in range(30):
            Cn = np.maximum(C + a * dC, 0.0)
            rn = resid(Cn)
            if np.linalg.norm(rn) < np.linalg.norm(r) or a < 1e-6:
                break
            a *= 0.5
        C, r = Cn, rn
    return C.reshape(grid.Ny, grid.Nx)


def drug_midpoint_series(t, D_app, L, nterms=50):
    n = np.arange(nterms)
    return 1.0 - (4 / np.pi) * np.sum(((-1.0) ** n / (2 * n + 1)) * np.exp(-D_app * (2 * n + 1) ** 2 * np.pi ** 2 * t / L ** 2))


def drug_t90(D_eff, cap, L, frac=0.9):
    """Time for the slab midpoint to reach frac of the boundary value (Dirichlet both faces, 1D)."""
    D_app = D_eff / cap
    f = lambda t: drug_midpoint_series(t, D_app, L) - frac
    t_ref = L ** 2 / (np.pi ** 2 * D_app)
    hi = t_ref
    while f(hi) < 0:
        hi *= 2
        if hi > 1e30:
            return np.inf
    lo = hi * 1e-8
    while f(lo) > 0:
        lo *= 1e-3
    return brentq(f, lo, hi, xtol=1e-12 * hi, rtol=1e-12)
