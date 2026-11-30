import numpy as np
import pytest
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from bsp import fv, spectral, stage1
from bsp.grid import Grid


def manufactured(N, L=1.0):
    g = Grid(N, L)
    k = np.pi / L
    X, Y = g.X, g.Y
    u = np.cos(k * X) * np.cos(k * Y)
    c = 1 + 0.5 * np.sin(2 * k * X) * np.sin(2 * k * Y)
    ux = -k * np.sin(k * X) * np.cos(k * Y)
    uy = -k * np.cos(k * X) * np.sin(k * Y)
    cx = 0.5 * 2 * k * np.cos(2 * k * X) * np.sin(2 * k * Y)
    cy = 0.5 * 2 * k * np.sin(2 * k * X) * np.cos(2 * k * Y)
    lap = -2 * k ** 2 * u
    f = -(c * lap + cx * ux + cy * uy) + u
    A = (fv.assemble_K(c, g, fv.NEUMANN) + sp.identity(g.n)).tocsc()
    uh = spla.spsolve(A, f.ravel()).reshape(N, N)
    return g, np.sqrt(np.sum((uh - u) ** 2) * g.h ** 2)


def order(Ns):
    errs = [manufactured(N)[1] for N in Ns]
    return errs, np.polyfit(np.log([1.0 / n for n in Ns]), np.log(errs), 1)[0]


def test_smooth_order_two():
    errs, p = order([16, 32, 64, 128])
    assert p >= 1.9, (errs, p)


@pytest.mark.slow
def test_smooth_order_two_to_256():
    errs, p = order([16, 32, 64, 128, 256])
    assert p >= 1.9, (errs, p)


def disc_error(N):
    g = Grid(N, 1.0)
    X = g.X
    c = np.where(X < 0.5, 1.0, 100.0)
    gam = -0.01
    uL = 1.0 + X ** 2
    uR = 1.25 + 0.01 * (X - 0.5) + gam * (X - 0.5) ** 2
    u = np.where(X < 0.5, uL, uR)
    f = np.where(X < 0.5, -2.0 + uL, 2.0 + uR)
    A = (fv.assemble_K(c, g, fv.NEUMANN) + sp.identity(g.n)).tocsc()
    uh = spla.spsolve(A, f.ravel()).reshape(N, N)
    return np.sqrt(np.sum((uh - u) ** 2) * g.h ** 2), g, uh, c


def test_discontinuous_coefficient_order_and_flux():
    Ns = [16, 32, 64, 128]
    errs = [disc_error(N)[0] for N in Ns]
    p = np.polyfit(np.log([1.0 / n for n in Ns]), np.log(errs), 1)[0]
    assert p >= 0.9, (errs, p)
    _, g, uh, c = disc_error(32)
    Fx, _ = fv.flux(uh, c, g, fv.NEUMANN)
    h = g.h
    i = 16
    uf = (1.0 * uh[:, i - 1] + 100.0 * uh[:, i]) / 101.0
    left = -1.0 * (uf - uh[:, i - 1]) / (h / 2)
    right = -100.0 * (uh[:, i] - uf) / (h / 2)
    scale = np.maximum(np.abs(left), 1e-12)
    assert np.max(np.abs(Fx[:, i] - left) / scale) < 1e-10 or np.max(np.abs(Fx[:, i] - left)) < 1e-10 * np.abs(left).max()
    assert np.max(np.abs(left - right)) < 1e-10 * max(np.abs(left).max(), 1e-12)


def test_point_source_K0_reference():
    errs = {}
    for N in (64, 128, 256):
        r, e = stage1.point_source_check(N)
        errs[N] = e.max()
    assert errs[256] < 0.03, errs
    assert errs[64] > errs[128] > errs[256], errs


def test_eigenvalue_second_order():
    errs = []
    Ns = [20, 40, 80]
    for N in Ns:
        g = Grid(N, 1.0, Nx=int(round(1.3 * N)))
        lam, _, _ = spectral.eigen_solve(np.ones((g.Ny, g.Nx)), g, fv.DIRICHLET, k=4)
        ana = np.pi ** 2 * (1 / g.Lx ** 2 + 1 / g.Ly ** 2)
        errs.append(abs(lam[0] - ana) / ana)
    p = np.polyfit(np.log([1.0 / n for n in Ns]), np.log(errs), 1)[0]
    assert 1.8 <= p <= 2.3, (errs, p)
