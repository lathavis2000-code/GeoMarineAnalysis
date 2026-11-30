import numpy as np
import pytest

from bsp import degradation as dg
from bsp import design_field as dfld
from bsp.grid import Grid
from bsp.params import DegParams, EnzymeParams, MaterialParams


@pytest.fixture(scope="module")
def s_field():
    g = Grid(20, 400.0)
    s, _ = dfld.build(np.random.default_rng(0).normal(0, 0.4, (10, 10)), g, 4.0, 0.8)
    return s


def test_kcat_zero_static(s_field, mat, enz):
    r = dg.run(s_field, enz, mat, t_end=1e3, L=400.0, deg=DegParams.from_params(k_cat_mmp=0.0), n_snap=4)
    assert np.max(np.abs(r.X - 1.0)) <= 1e-12
    assert np.allclose(r.p, r.p[0], atol=1e-12, rtol=1e-12)
    assert np.isinf(r.t_breach)


def test_zero_enzyme_static(s_field, mat, enz):
    r = dg.run(s_field, enz, mat, t_end=1e3, L=400.0, deg=DegParams.from_params(S_hat=0.0), n_snap=4)
    assert np.max(np.abs(r.X - 1.0)) <= 1e-12
    assert np.max(np.abs(r.E_mass)) == 0.0


def test_monotone_and_bounds(s_field, mat, enz):
    deg = DegParams.from_params()
    r = dg.run(s_field, enz, mat, t_end=3e3, L=400.0, deg=deg, n_snap=8)
    assert np.all(r.X >= deg.X_floor - 1e-15) and np.all(r.X <= 1.0 + 1e-15)
    assert np.all(np.diff(r.X, axis=0) <= 1e-14)
    assert np.all(np.diff(r.G) <= 1e-14)


def test_uniform_enzyme_analytic_X(s_field, mat):
    enz = EnzymeParams.from_params(k_decay_s=0.0)          # loss=0, S=0: a uniform E stays exactly uniform
    deg = DegParams.from_params(S_hat=0.0)
    e0, t_end = 0.7, 400.0
    r = dg.run(s_field, enz, mat, t_end=t_end, L=400.0, deg=deg, n_snap=5, E0=e0, dt=2.0, compute_spectral=False)
    g = e0 / (1 + e0)
    ana = deg.X_floor + (1 - deg.X_floor) * np.exp(-deg.k_cat_mmp * g * r.t)
    assert np.max(np.abs(r.X - ana[:, None, None]) / ana[:, None, None]) < 1e-12


def test_cleavage_ledger(s_field, mat, enz):
    r = dg.run(s_field, enz, mat, t_end=2e3, L=400.0, n_snap=4)
    assert r.ledger["rel_diff"] < 1e-6 and r.ledger["cleaved_integral"] > 0


def test_dt_halving(s_field, mat, enz):
    deg = DegParams.from_params()
    r1 = dg.run(s_field, enz, mat, t_end=2e3, L=400.0, deg=deg, n_snap=4)
    r2 = dg.run(s_field, enz, mat, t_end=2e3, L=400.0, deg=deg, n_snap=4, dt=r1.meta["dt"] / 2)
    assert np.isfinite(r1.t_breach) and np.isfinite(r2.t_breach)
    assert abs(r1.t_breach - r2.t_breach) / r1.t_breach < 0.02
    d1 = r1.lam_hist[-1, 0] / r1.lam_hist[0, 0]
    d2 = r2.lam_hist[-1, 0] / r2.lam_hist[0, 0]
    assert abs(d1 - d2) / d1 < 0.02


def test_positive_feedback_sign(s_field, mat, enz):
    on = dg.run(s_field, enz, mat, t_end=3e3, L=400.0, n_snap=6, compute_spectral=False)
    off = dg.run(s_field, enz, mat, t_end=3e3, L=400.0, n_snap=6, feedback=False, compute_spectral=False)
    assert on.reach[-1, 0] >= off.reach[-1, 0] - 1e-9
    assert on.reach[-1, 1] >= off.reach[-1, 1] - 1e-9


def test_binding_slows_transient_effect(s_field, mat):
    deg = DegParams.from_params()
    fast = dg.run(s_field, EnzymeParams.from_params(K_bind=0.0), mat, t_end=3e3, L=400.0, deg=deg, n_snap=4, compute_spectral=False)
    slow = dg.run(s_field, EnzymeParams.from_params(K_bind=1000.0), mat, t_end=3e3, L=400.0, deg=deg, n_snap=4, compute_spectral=False)
    assert slow.X.mean() >= fast.X.mean() - 1e-12
