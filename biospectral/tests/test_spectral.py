import numpy as np
import pytest

from bsp import fv, spectral
from bsp.grid import Grid


def test_eigenvalues_vs_analytic_rectangle_N128():
    g = Grid(128, 1.0, Nx=int(round(1.3 * 128)))
    c = np.full((g.Ny, g.Nx), 2.5)
    lam, U, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=10)
    modes = sorted(2.5 * np.pi ** 2 * (m * m / g.Lx ** 2 + n * n / g.Ly ** 2) for m in range(1, 8) for n in range(1, 8))[:10]
    assert np.max(np.abs(lam - modes) / modes) < 0.005


def test_eigsh_vs_dense():
    g = Grid(20, 1.0, Nx=26)
    rng = np.random.default_rng(0)
    c = 1 + rng.random((20, 26))
    a = spectral.eigen_solve(c, g, fv.DIRICHLET, k=8)
    b = spectral.eigen_solve(c, g, fv.DIRICHLET, k=8, dense=True)
    assert np.max(np.abs(a.lam - b.lam) / b.lam) < 1e-8


def test_orthonormality_and_ipr_sine_mode():
    g = Grid(128, 1.0, Nx=128)
    c = np.ones((128, 128))
    lam, U, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=6)
    G = U.T @ U * g.h ** 2
    assert np.max(np.abs(G - np.eye(6))) < 1e-8
    assert abs(spectral.ipr(U[:, 0], g) - 2.25) < 0.02


def test_ipr_extremes():
    g = Grid(16, 1.0)
    assert abs(spectral.ipr(np.ones(g.n), g) - 1.0) < 1e-12
    d = np.zeros(g.n)
    d[37] = 1.0
    assert abs(spectral.ipr(d, g) - g.n) < 1e-9


def test_neumann_zero_mode_flagged_and_degenerate_square_flagged():
    g = Grid(24, 1.0)
    c = np.ones((24, 24))
    r = spectral.eigen_solve(c, g, fv.NEUMANN, k=6)
    assert r.zero_mode and abs(r.lam[0]) < 1e-6
    r2 = spectral.eigen_solve(c, g, fv.DIRICHLET, k=6)
    assert not r2.zero_mode
    _, deg = spectral.ipr_grad(r2.lam, r2.U, 1, c, g, fv.DIRICHLET)     # (1,2)/(2,1) degenerate on the square
    assert deg


def test_area_fraction_and_energy_fraction():
    g = Grid(10, 1.0)
    u = np.zeros(g.n)
    u[:10] = 1.0
    assert abs(spectral.area_fraction_for_energy(u, g, 0.8) - 0.08) < 1e-12
    m = np.zeros(g.n, bool)
    m[:10] = True
    assert spectral.energy_fraction_in_region(u, m) == 1.0


def test_eigenvector_sign_fixed():
    g = Grid(20, 1.0, Nx=26)
    c = 1 + np.random.default_rng(1).random((20, 26))
    U = spectral.eigen_solve(c, g, fv.DIRICHLET, k=4).U
    for j in range(4):
        assert U[np.argmax(np.abs(U[:, j])), j] > 0
