"""Conservative cell-centred finite-volume operator K[c] u ~ -div(c grad u) (pointwise, h^-2 included).

Face coefficient: harmonic mean of the two adjacent cell values. Neumann face: no flux term.
Dirichlet face (value g): h^-2 * 2 c_P (u_P - g)  (half-cell distance), symmetry preserved.
`mass(grid)` = h^2 I is for integrals / inner products only.
"""
import numpy as np
import scipy.sparse as sp

NEUMANN = {"left": "neumann", "right": "neumann", "bottom": "neumann", "top": "neumann"}
DIRICHLET = {"left": "dirichlet", "right": "dirichlet", "bottom": "dirichlet", "top": "dirichlet"}


def _bc(bc):
    if bc is None:
        return NEUMANN
    out = dict(NEUMANN)
    out.update(bc)
    return out


def _harm(a, b):
    return 2.0 * a * b / (a + b)


def _check_c(c, grid):
    c = np.asarray(c, float)
    if c.shape != (grid.Ny, grid.Nx):
        raise ValueError(f"c has shape {c.shape}, expected {(grid.Ny, grid.Nx)}")
    if not np.all(c > 0):
        raise ValueError("coefficient field must be strictly positive")
    return c


def assemble_K(c, grid, bc=None):
    bc = _bc(bc)
    c = _check_c(c, grid)
    Ny, Nx = c.shape
    h2 = grid.h ** 2
    idx = np.arange(grid.n).reshape(Ny, Nx)
    cx = _harm(c[:, :-1], c[:, 1:])
    cy = _harm(c[:-1, :], c[1:, :])
    diag = np.zeros((Ny, Nx))
    diag[:, :-1] += cx
    diag[:, 1:] += cx
    diag[:-1, :] += cy
    diag[1:, :] += cy
    if bc["left"] == "dirichlet":
        diag[:, 0] += 2 * c[:, 0]
    if bc["right"] == "dirichlet":
        diag[:, -1] += 2 * c[:, -1]
    if bc["bottom"] == "dirichlet":
        diag[0, :] += 2 * c[0, :]
    if bc["top"] == "dirichlet":
        diag[-1, :] += 2 * c[-1, :]
    ix, jx = idx[:, :-1].ravel(), idx[:, 1:].ravel()
    iy, jy = idx[:-1, :].ravel(), idx[1:, :].ravel()
    rows = np.concatenate([idx.ravel(), ix, jx, iy, jy])
    cols = np.concatenate([idx.ravel(), jx, ix, jy, iy])
    vals = np.concatenate([diag.ravel(), -cx.ravel(), -cx.ravel(), -cy.ravel(), -cy.ravel()])
    K = sp.coo_matrix((vals / h2, (rows, cols)), shape=(grid.n, grid.n)).tocsc()
    return K


def mass(grid):
    return (grid.h ** 2) * sp.identity(grid.n, format="csc")


def bc_rhs(c, grid, bc=None, values=None):
    """Right-hand side contribution of nonhomogeneous Dirichlet values (dict side -> value or array)."""
    bc = _bc(bc)
    values = values or {}
    c = _check_c(c, grid)
    r = np.zeros((grid.Ny, grid.Nx))
    h2 = grid.h ** 2
    for side, sl in (("left", (slice(None), 0)), ("right", (slice(None), -1)),
                     ("bottom", (0, slice(None))), ("top", (-1, slice(None)))):
        if bc[side] == "dirichlet":
            g = values.get(side, 0.0)
            r[sl] += 2 * c[sl] * g / h2
    return r.ravel()


def flux(u, c, grid, bc=None):
    """Face fluxes F = -c_f (u_Q - u_P)/h through interior faces; boundary faces: Dirichlet flux with g=0, Neumann 0.
    Returns (Fx (Ny,Nx+1), Fy (Ny+1,Nx)); positive = towards +x / +y."""
    bc = _bc(bc)
    c = _check_c(c, grid)
    u = np.asarray(u, float).reshape(grid.Ny, grid.Nx)
    h = grid.h
    Fx = np.zeros((grid.Ny, grid.Nx + 1))
    Fy = np.zeros((grid.Ny + 1, grid.Nx))
    Fx[:, 1:-1] = -_harm(c[:, :-1], c[:, 1:]) * (u[:, 1:] - u[:, :-1]) / h
    Fy[1:-1, :] = -_harm(c[:-1, :], c[1:, :]) * (u[1:, :] - u[:-1, :]) / h
    if bc["left"] == "dirichlet":
        Fx[:, 0] = -2 * c[:, 0] * (u[:, 0] - 0.0) / h
    if bc["right"] == "dirichlet":
        Fx[:, -1] = 2 * c[:, -1] * (u[:, -1] - 0.0) / h
    if bc["bottom"] == "dirichlet":
        Fy[0, :] = -2 * c[0, :] * (u[0, :] - 0.0) / h
    if bc["top"] == "dirichlet":
        Fy[-1, :] = 2 * c[-1, :] * (u[-1, :] - 0.0) / h
    return Fx, Fy


def dK_dc_apply(u, v, c, grid, bc=None):
    """Gradient of the bilinear form v^T K[c] u with respect to each cell coefficient c (shape (Ny,Nx))."""
    bc = _bc(bc)
    c = _check_c(c, grid)
    Ny, Nx = c.shape
    u = np.asarray(u, float).reshape(Ny, Nx)
    v = np.asarray(v, float).reshape(Ny, Nx)
    h2 = grid.h ** 2
    g = np.zeros((Ny, Nx))
    cP, cQ = c[:, :-1], c[:, 1:]
    t = (v[:, :-1] - v[:, 1:]) * (u[:, :-1] - u[:, 1:]) / h2
    s2 = (cP + cQ) ** 2
    g[:, :-1] += t * 2 * cQ ** 2 / s2
    g[:, 1:] += t * 2 * cP ** 2 / s2
    cP, cQ = c[:-1, :], c[1:, :]
    t = (v[:-1, :] - v[1:, :]) * (u[:-1, :] - u[1:, :]) / h2
    s2 = (cP + cQ) ** 2
    g[:-1, :] += t * 2 * cQ ** 2 / s2
    g[1:, :] += t * 2 * cP ** 2 / s2
    for side, sl in (("left", (slice(None), 0)), ("right", (slice(None), -1)),
                     ("bottom", (0, slice(None))), ("top", (-1, slice(None)))):
        if bc[side] == "dirichlet":
            g[sl] += 2 * u[sl] * v[sl] / h2
    return g
