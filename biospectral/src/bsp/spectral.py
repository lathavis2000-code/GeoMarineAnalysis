"""Eigenproblem K[c] u = lam u, IPR measures and gradients (Hellmann-Feynman, exact bordered IPR gradient).

Eigenvectors are M-orthonormal (M = h^2 I): h^2 sum(u^2) = 1, ascending lam, sign fixed (largest |component| > 0).
"""
from collections import namedtuple

import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from . import fv

EigResult = namedtuple("EigResult", "lam U zero_mode")


def eigen_solve(c, grid, bc=None, k=12, sigma=None, dense=False):
    bc = fv._bc(bc)
    K = fv.assemble_K(c, grid, bc)
    all_neu = all(v == "neumann" for v in bc.values())
    n = grid.n
    if dense or n <= 400:
        w, V = np.linalg.eigh(K.toarray())
        lam, V = w[:k], V[:, :k]
    else:
        if sigma is None:
            if all_neu:
                cm = float(np.mean(c))
                sigma = -1e-6 * cm * (np.pi / max(grid.Lx, grid.Ly)) ** 2
            else:
                sigma = 0.0
        v0 = np.random.default_rng(20240601).standard_normal(n)   # fixed start vector: bitwise reproducible
        lam, V = spla.eigsh(K, k=k, sigma=sigma, which="LM", v0=v0)
        o = np.argsort(lam)
        lam, V = lam[o], V[:, o]
    U = V / grid.h
    for j in range(U.shape[1]):
        if U[np.argmax(np.abs(U[:, j])), j] < 0:
            U[:, j] = -U[:, j]
    zero_mode = bool(all_neu and k > 1 and abs(lam[0]) < 1e-8 * abs(lam[1]))
    return EigResult(lam, U, zero_mode)


def ipr(u, grid):
    """Area-normalised inverse participation ratio: uniform = 1, (1,1) sine = 2.25, delta-like = n."""
    u = np.asarray(u, float).ravel()
    h2 = grid.h ** 2
    return float(grid.area * np.sum(u ** 4) * h2 / (np.sum(u ** 2) * h2) ** 2)


def energy_fraction_in_region(u, mask):
    u2 = np.asarray(u, float).ravel() ** 2
    m = np.asarray(mask, bool).ravel()
    return float(u2[m].sum() / u2.sum())


def area_fraction_for_energy(u, grid, frac=0.8):
    """Smallest fraction of the area that holds `frac` of the energy sum(u^2)."""
    u2 = np.sort(np.asarray(u, float).ravel() ** 2)[::-1]
    cs = np.cumsum(u2) / u2.sum()
    m = int(np.searchsorted(cs, frac - 1e-15) + 1)
    return m / u2.size


def lam_grad(U_k, c, grid, bc=None):
    """d lam_k / d c (per cell) = h^2 * dK_dc_apply(U_k, U_k) with M-normalised U_k."""
    return grid.h ** 2 * fv.dK_dc_apply(U_k, U_k, c, grid, bc)


def ipr_grad(lam, U, j, c, grid, bc=None, tol=1e-6):
    """Exact gradient of IPR(u_j) wrt c via a bordered solve. Returns (grad (Ny,Nx), degenerate flag).
    If lam_j is (nearly) degenerate with a neighbour the gradient is not defined: zeros + flag."""
    bc = fv._bc(bc)
    lj = lam[j]
    gaps = [abs(lj - lam[i]) for i in (j - 1, j + 1) if 0 <= i < len(lam)]
    if gaps and min(gaps) < tol * abs(lj):
        return np.zeros((grid.Ny, grid.Nx)), True
    u = U[:, j]
    h2 = grid.h ** 2
    A = grid.area
    val = ipr(u, grid)
    g = 4 * h2 * (A * u ** 3 - val * u)
    K = fv.assemble_K(c, grid, bc)
    n = grid.n
    Mu = (h2 * u)[:, None]
    B = sp.bmat([[K - lj * sp.identity(n), sp.csc_matrix(Mu)], [sp.csc_matrix(Mu.T), None]], format="csc")
    sol = spla.splu(B).solve(np.concatenate([g, [0.0]]))
    w = sol[:n]
    return -fv.dK_dc_apply(u, w, c, grid, bc), False


def ipr_grad_modes(lam, U, j, c, grid, bc=None, m=20):
    """Diagnostic truncated-mode-sum approximation of the IPR gradient (not used in optimisation)."""
    u = U[:, j]
    h2 = grid.h ** 2
    g = 4 * h2 * (grid.area * u ** 3 - ipr(u, grid) * u)
    out = np.zeros((grid.Ny, grid.Nx))
    for i in range(min(m, U.shape[1])):
        if i == j or abs(lam[j] - lam[i]) < 1e-6 * lam[j]:
            continue
        coef = (U[:, i] @ g) * h2 / (lam[j] - lam[i])
        out += coef * fv.dK_dc_apply(u, U[:, i], c, grid, bc)
    return out
