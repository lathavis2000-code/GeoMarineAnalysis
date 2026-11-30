import numpy as np
import pytest
import scipy.sparse as sp

from bsp import fv
from bsp.grid import Grid


def rand_c(g, rng, ratio=1e4):
    return np.exp(rng.uniform(0, np.log(ratio), (g.Ny, g.Nx)))


def test_symmetry(rng):
    g = Grid(12, 1.0, Nx=15)
    for bc in (fv.NEUMANN, fv.DIRICHLET, {"left": "dirichlet"}):
        K = fv.assemble_K(rand_c(g, rng), g, bc)
        assert abs(K - K.T).max() <= 1e-14 * max(1.0, abs(K).max())


def test_neumann_row_sums_and_null_vector(rng):
    g = Grid(12, 1.0, Nx=15)
    c = rand_c(g, rng, 1e4)
    K = fv.assemble_K(c, g, fv.NEUMANN)
    rs = np.asarray(K.sum(axis=1)).ravel()
    assert np.abs(rs).max() <= 1e-12 * abs(K).max()
    assert np.allclose(K @ np.ones(g.n), 0, atol=1e-12 * abs(K).max())


def test_spd_with_shift_and_dirichlet(rng):
    g = Grid(12, 1.0)
    c = rand_c(g, rng, 100)
    Kn = fv.assemble_K(c, g, fv.NEUMANN).toarray() + 1e-3 * np.eye(g.n)
    np.linalg.cholesky(Kn)
    Kd = fv.assemble_K(c, g, fv.DIRICHLET).toarray()
    np.linalg.cholesky(Kd)


def test_flux_continuity_at_interface():
    g = Grid(16, 1.0)
    c = np.ones((16, 16))
    c[:, 8:] = 100.0          # interface on a cell face
    u = np.sin(3 * g.X) + g.Y
    Fx, _ = fv.flux(u, c, g, fv.NEUMANN)
    h = g.h
    cP, cQ = 1.0, 100.0
    uP, uQ = u[:, 7], u[:, 8]
    uf = (cP * uP + cQ * uQ) / (cP + cQ)           # interface value from flux balance
    flux_left = -cP * (uf - uP) / (h / 2)
    flux_right = -cQ * (uQ - uf) / (h / 2)
    assert np.max(np.abs(flux_left - flux_right) / np.abs(flux_left)) < 1e-10
    assert np.max(np.abs(Fx[:, 8] - flux_left) / np.abs(flux_left)) < 1e-10


def test_Ku_equals_negative_flux_divergence(rng):
    g = Grid(10, 1.0)
    c = rand_c(g, rng, 50)
    u = rng.standard_normal((10, 10))
    Fx, Fy = fv.flux(u, c, g, fv.NEUMANN)
    div = (Fx[:, 1:] - Fx[:, :-1] + Fy[1:, :] - Fy[:-1, :]) / g.h
    assert np.allclose(fv.assemble_K(c, g, fv.NEUMANN) @ u.ravel(), div.ravel(), atol=1e-10)


@pytest.mark.parametrize("bc", [fv.NEUMANN, fv.DIRICHLET, {"left": "dirichlet", "top": "dirichlet"}])
def test_dK_dc_apply_vs_finite_difference(rng, bc):
    g = Grid(8, 1.0, Nx=10)
    c = 1 + rng.random((8, 10)) * 5
    u, v = rng.standard_normal(g.n), rng.standard_normal(g.n)
    d = rng.standard_normal(c.shape)
    e = 1e-6
    f = lambda cc: v @ (fv.assemble_K(cc, g, bc) @ u)
    fd = (f(c + e * d) - f(c - e * d)) / (2 * e)
    an = np.sum(fv.dK_dc_apply(u, v, c, g, bc) * d)
    assert abs(fd - an) <= 1e-7 * max(1, abs(fd))


def test_bc_rhs_dirichlet_value():
    g = Grid(10, 1.0)
    c = np.ones((10, 10))
    bc = {"left": "dirichlet", "right": "dirichlet"}
    K = fv.assemble_K(c, g, bc)
    r = fv.bc_rhs(c, g, bc, {"left": 1.0, "right": 1.0})
    import scipy.sparse.linalg as spla
    u = spla.spsolve(K.tocsc(), r)
    assert np.allclose(u, 1.0, atol=1e-10)    # constant Dirichlet data -> constant solution


def test_positive_c_required():
    g = Grid(6, 1.0)
    with pytest.raises(ValueError):
        fv.assemble_K(np.zeros((6, 6)), g)
