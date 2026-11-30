"""Design parameterisation: theta (Qy,Qx) -> bilinear interpolation -> Gaussian filter -> sigmoid projection.

s in [0,1] by construction (so pore size is capped by construction). vjp gives exact adjoint of build.
"""
import numpy as np


def _interp_matrix(Ncell, Q, h):
    """1D linear interpolation from Q nodes spanning [0, Ncell*h] to Ncell cell centres."""
    xc = (np.arange(Ncell) + 0.5) * h
    nodes = np.linspace(0.0, Ncell * h, Q)
    M = np.zeros((Ncell, Q))
    for i, x in enumerate(xc):
        k = min(int(np.searchsorted(nodes, x, side="right") - 1), Q - 2)
        w = (x - nodes[k]) / (nodes[k + 1] - nodes[k])
        M[i, k] = 1 - w
        M[i, k + 1] = w
    return M


def _filter_matrix(N, sigma):
    """Row-normalised 1D Gaussian filter (convex weights, boundary aware)."""
    if sigma <= 0:
        return np.eye(N)
    i = np.arange(N)
    W = np.exp(-0.5 * ((i[:, None] - i[None, :]) / sigma) ** 2)
    W[np.abs(i[:, None] - i[None, :]) > 3 * sigma + 1] = 0.0
    return W / W.sum(axis=1, keepdims=True)


def build(theta, grid, beta=4.0, filter_radius_cells=2.0):
    theta = np.asarray(theta, float)
    Qy, Qx = theta.shape
    Iy = _interp_matrix(grid.Ny, Qy, grid.h)
    Ix = _interp_matrix(grid.Nx, Qx, grid.h)
    Wy = _filter_matrix(grid.Ny, filter_radius_cells)
    Wx = _filter_matrix(grid.Nx, filter_radius_cells)
    z = Iy @ theta @ Ix.T
    zt = Wy @ z @ Wx.T
    s = 1.0 / (1.0 + np.exp(-beta * zt))
    s = np.clip(s, 0.0, 1.0)
    assert np.all((s >= 0) & (s <= 1))
    cache = dict(Iy=Iy, Ix=Ix, Wy=Wy, Wx=Wx, s=s, beta=beta)
    return s, cache


def vjp(cache, g_s):
    s, beta = cache["s"], cache["beta"]
    g_zt = beta * s * (1 - s) * g_s
    g_z = cache["Wy"].T @ g_zt @ cache["Wx"]
    return cache["Iy"].T @ g_z @ cache["Ix"]


def tv(s):
    """Smoothed total variation (mean over cells) and gradient."""
    eps = 1e-6
    dx = np.zeros_like(s)
    dy = np.zeros_like(s)
    dx[:, :-1] = s[:, 1:] - s[:, :-1]
    dy[:-1, :] = s[1:, :] - s[:-1, :]
    nrm = np.sqrt(dx ** 2 + dy ** 2 + eps)
    val = nrm.mean()
    gx = dx / nrm / s.size
    gy = dy / nrm / s.size
    g = np.zeros_like(s)
    g[:, :-1] -= gx[:, :-1]
    g[:, 1:] += gx[:, :-1]
    g[:-1, :] -= gy[:-1, :]
    g[1:, :] += gy[:-1, :]
    return val, g
