import numpy as np
import pytest

from bsp import design_field as dfld
from bsp import spectral, stage1, stage2, fv
from bsp.grid import Grid
from bsp.params import ReachTarget


def test_stage1_adjoint_vs_central_fd(mat, mmp, enz, rng):
    g = Grid(24, 400.0)
    tg = stage1.default_target(g, mat, mmp, enz)
    prob = stage1.Stage1Problem(g, mat, mmp, enz, tg)
    th = rng.normal(0, 0.3, (10, 10)).ravel()
    f0, gr = prob.objective(th, (10, 10), 4.0)
    for _ in range(10):
        d = rng.standard_normal(th.size)
        d /= np.linalg.norm(d)
        e = 1e-6
        fd = (prob.objective(th + e * d, (10, 10), 4.0)[0] - prob.objective(th - e * d, (10, 10), 4.0)[0]) / (2 * e)
        an = gr @ d
        assert abs(fd - an) / max(abs(fd), 1e-3) < 1e-5, (fd, an)


def _eig_setup(rng):
    g = Grid(20, 1.0, Nx=26)
    c = 1 + 4 * rng.random((20, 26))
    bc = fv.DIRICHLET
    lam, U, _ = spectral.eigen_solve(c, g, bc, k=6)
    return g, c, bc, lam, U


def test_hellmann_feynman(rng):
    g, c, bc, lam, U = _eig_setup(rng)
    d = rng.standard_normal(c.shape)
    e = 1e-6
    for k in range(3):
        lp = spectral.eigen_solve(c + e * d, g, bc, k=6).lam[k]
        lm = spectral.eigen_solve(c - e * d, g, bc, k=6).lam[k]
        fd = (lp - lm) / (2 * e)
        an = np.sum(spectral.lam_grad(U[:, k], c, g, bc) * d)
        assert abs(fd - an) / abs(fd) < 1e-4


@pytest.mark.parametrize("j", [0, 1, 2])
def test_ipr_bordered_gradient(rng, j):
    g, c, bc, lam, U = _eig_setup(rng)
    d = rng.standard_normal(c.shape)
    e = 1e-6
    ip = lambda cc: spectral.ipr(spectral.eigen_solve(cc, g, bc, k=6).U[:, j], g)
    fd = (ip(c + e * d) - ip(c - e * d)) / (2 * e)
    grad, deg = spectral.ipr_grad(lam, U, j, c, g, bc)
    assert not deg
    assert abs(fd - np.sum(grad * d)) / abs(fd) < 1e-4


def test_stage2_objective_gradient_vs_fd(rng):
    b = stage2.default_bounds(100.0)
    tg = stage2.uniform_targets(24, b)
    prob = stage2.Stage2Problem(24, b, tg, 0, 1e-2)
    th = rng.normal(0, 0.5, prob.Qy * prob.Qx)
    f0, gr = prob.objective(th, 4.0)
    for _ in range(3):
        d = rng.standard_normal(th.size)
        d /= np.linalg.norm(d)
        e = 1e-6
        fd = (prob.objective(th + e * d, 4.0)[0] - prob.objective(th - e * d, 4.0)[0]) / (2 * e)
        assert abs(fd - gr @ d) / max(abs(fd), 1e-2) < 1e-4


def test_design_field_vjp_dot_product(rng):
    g = Grid(20, 1.0, Nx=26)
    th = rng.normal(0, 1, (6, 8))
    gs = rng.standard_normal((20, 26))
    d = rng.standard_normal(th.shape)
    e = 1e-6
    sp, cp = dfld.build(th + e * d, g, 4.0, 2.0)
    sm, cm = dfld.build(th - e * d, g, 4.0, 2.0)
    s0, c0 = dfld.build(th, g, 4.0, 2.0)
    lhs = np.sum(gs * (sp - sm)) / (2 * e)
    rhs = np.sum(dfld.vjp(c0, gs) * d)
    assert abs(lhs - rhs) < 1e-8 * max(1, abs(lhs))
    # filter matrices are exact transposes in the adjoint
    assert np.all((s0 >= 0) & (s0 <= 1))


def test_tv_gradient(rng):
    s = rng.random((12, 14))
    v, g = dfld.tv(s)
    d = rng.standard_normal(s.shape)
    e = 1e-6
    fd = (dfld.tv(s + e * d)[0] - dfld.tv(s - e * d)[0]) / (2 * e)
    assert abs(fd - np.sum(g * d)) < 1e-8
