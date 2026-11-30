"""Adversarial tests (Tester). RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED."""
import numpy as np
import pytest
import scipy.sparse.linalg as spla

from bsp import fv, spectral, materials, transport, scale_check
from bsp.grid import Grid
from bsp.params import MaterialParams, check_cap


@pytest.mark.parametrize("N,Nx", [(7, 7), (13, 9), (17, 23)])
def test_odd_nonsquare_symmetry_rowsum(N, Nx):
    g = Grid(N, 1.0, Nx=Nx)
    c = np.random.default_rng(0).uniform(0.1, 10, (g.Ny, g.Nx))
    K = fv.assemble_K(c, g)
    assert abs(K - K.T).max() < 1e-12
    assert np.abs(K @ np.ones(g.n)).max() < 1e-10


def test_extreme_contrast_spd_dirichlet():
    g = Grid(20, 1.0)
    c = np.where(np.random.default_rng(1).random((20, 20)) > 0.5, 1e-6, 1e6)
    K = fv.assemble_K(c, g, fv.DIRICHLET).toarray()
    assert abs(K - K.T).max() / abs(K).max() < 1e-12
    assert np.linalg.eigvalsh(K).min() > 0


@pytest.mark.parametrize("bad", [0.0, -1.0, np.nan])
def test_nonpositive_or_nan_c_rejected(bad):
    g = Grid(8, 1.0)
    c = np.ones((8, 8)); c[3, 3] = bad
    with pytest.raises(ValueError):
        fv.assemble_K(c, g)


def test_neumann_zero_mode_eigsh_path_odd_grid():
    g = Grid(33, 1.0)   # n=1089 > 400 -> eigsh shift-invert path
    lam, U, z = spectral.eigen_solve(np.ones((33, 33)), g, fv.NEUMANN, k=6)
    assert z and abs(lam[0]) < 1e-8 and lam[1] > 1


def test_degenerate_square_modes_flagged():
    g = Grid(24, 1.0)
    lam, U, _ = spectral.eigen_solve(np.ones((24, 24)), g, fv.DIRICHLET, k=6)
    assert abs(lam[1] - lam[2]) < 1e-8 * lam[1]
    gr, deg = spectral.ipr_grad(lam, U, 1, np.ones((24, 24)), g, fv.DIRICHLET)
    assert deg and np.all(gr == 0)


def test_eigsh_vs_dense_large_contrast():
    g = Grid(24, 1.0, Nx=31)
    c = np.exp(np.random.default_rng(2).normal(0, 2.0, (24, 31)))
    l1, _, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=6)
    l2, _, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=6, dense=True)
    assert np.max(np.abs(l1 - l2) / l2) < 1e-8


def test_ipr_bounds():
    g = Grid(16, 1.0)
    u = np.zeros(g.n); u[5] = 1.0
    assert spectral.ipr(u, g) == pytest.approx(g.n)
    assert spectral.ipr(np.ones(g.n), g) == pytest.approx(1.0)


# ---------------- cap violation attempts ----------------
def test_cap_exactly_at_limit_ok_and_over_rejected():
    MaterialParams(d_squeeze_um=3.0, margin_um=1.0, pore_cap_um=2.0)
    with pytest.raises(ValueError):
        MaterialParams(d_squeeze_um=3.0, margin_um=1.0, pore_cap_um=2.0001)


def test_cap_negative_margin_rejected():
    """ADV: margin<=0 lets cap reach/exceed the nuclear squeeze threshold."""
    with pytest.raises(ValueError):
        MaterialParams(d_squeeze_um=3.0, margin_um=-1.0, pore_cap_um=4.0)


def test_cap_zero_margin_rejected():
    with pytest.raises(ValueError):
        MaterialParams(d_squeeze_um=3.0, margin_um=0.0, pore_cap_um=3.0)


def test_cap_mutation_after_construction_caught():
    """ADV: cap must not be raisable after validation; pore_size must never exceed d-margin.

    FIXER NOTE (test changed, see docs/06_FIX_LOG.md D3): the original body assigned `m.pore_cap_um = 10.0` and
    expected the assignment to succeed. The required behaviour (immutable cap) makes that assignment raise, so the
    test now asserts the rejection; the original invariant (pore_size <= d - margin) is kept and additionally
    checked after a forced bypass of the frozen dataclass."""
    m = MaterialParams()
    with pytest.raises((AttributeError, TypeError, ValueError)):
        m.pore_cap_um = 10.0
    assert m.pore_cap_um == 2.0
    p = materials.pore_size(np.array([1.0]), m)
    assert p.max() <= m.d_squeeze_um - m.margin_um + 1e-12
    # forced bypass of immutability: the point-of-use re-validation in pore_size must still refuse
    object.__setattr__(m, "pore_cap_um", 10.0)
    with pytest.raises(ValueError):
        materials.pore_size(np.array([1.0]), m)


@pytest.mark.parametrize("s", [-5.0, 0.0, 1.0, 7.0, 1e300])
def test_pore_size_clipped(s, mat):
    p = materials.pore_size(np.array([s]), mat)
    assert mat.pore_min_um <= p[0] <= mat.pore_cap_um


def test_pore_size_nan_not_silently_passed(mat):
    try:
        p = materials.pore_size(np.array([np.nan]), mat)
    except (AssertionError, ValueError):
        return          # failing loudly is acceptable
    assert not np.isfinite(p[0])


def test_pore_size_does_not_change_transport_when_p_gg_xi(mat, mmp, enz):
    """Stage 1b finding: p (um) irrelevant to D when p >> mesh xi. Verify the claim and that it reverses for p < xi."""
    s = np.linspace(0, 1, 11)
    D1 = materials.fields(s, mat, mmp, enz)["D"]
    m2 = MaterialParams(pore_min_um=1.0, pore_cap_um=2.0, d_squeeze_um=3.0, margin_um=1.0)
    m2 = MaterialParams(**{**mat.__dict__, "pore_cap_um": 1.5, "pore_min_um": 0.5})
    D2 = materials.fields(s, m2, mmp, enz)["D"]
    assert np.allclose(D1, D2, rtol=1e-12)
    m3 = MaterialParams(**{**mat.__dict__, "pore_cap_um": 0.01, "pore_min_um": 0.002})
    D3 = materials.fields(s, m3, mmp, enz)["D"]
    assert D3.max() < D1.max()          # real effect appears only for nm-scale pores


# ---------------- transport ----------------
def test_zero_source_zero_field():
    g = Grid(10, 100.0)
    assert np.all(transport.steady_state(np.ones((10, 10)), 1.0, 0.0, g) == 0)


def test_k0_neumann_steady_raises():
    g = Grid(10, 100.0)
    with pytest.raises(ValueError):
        transport.steady_state(np.ones((10, 10)), 0.0, np.ones((10, 10)), g)


@pytest.mark.parametrize("theta", [0.5, 1.0])
def test_mass_conservation_variable_cap_nonsquare(theta):
    g = Grid(14, 70.0, Nx=21)
    rng = np.random.default_rng(3)
    D = rng.uniform(0.5, 50, (g.Ny, g.Nx)); cap = rng.uniform(1, 20, (g.Ny, g.Nx))
    src = np.zeros((g.Ny, g.Nx)); src[4, 5] = 3.0
    t, H, m = transport.transient(D, cap, 0.0, src, 50.0, 0.5, g, theta=theta)
    inj = np.sum(src) * g.h ** 2 * 50.0
    assert abs(m[-1] - inj) / inj < 1e-10
    assert np.all(np.diff(m) >= -1e-12)


def test_steady_nonneg_for_positive_source():
    g = Grid(20, 100.0)
    s = np.zeros((20, 20)); s[10, 10] = 1
    D = np.where(np.arange(20)[None, :] < 10, 1.0, 100.0) * np.ones((20, 20))
    E = transport.steady_state(D, 0.01, s, g)
    assert E.min() >= -1e-14


# ---------------- Hz unit consistency ----------------
def test_hz_mapping_nondim_vs_si_rect():
    G, rho, Ly = 1e4, 1020.0, 2e-3
    gn = Grid(32, 1.0, Nx=42)
    ln, _, _ = spectral.eigen_solve(np.ones((32, 42)), gn, fv.DIRICHLET, k=3)
    gs = Grid(32, Ly, Nx=42)
    ls, _, _ = spectral.eigen_solve(np.full((32, 42), G / rho), gs, fv.DIRICHLET, k=3)
    f_si = scale_check.freq_hz(ls, G, rho, Ly, "si")
    f_nd = scale_check.freq_hz(ln, G, rho, Ly, "nondim")
    assert np.allclose(f_si, f_nd, rtol=1e-10)


def test_hz_scaling_laws():
    f = scale_check.f11_square
    assert f(4e4, 1000, 1e-3) == pytest.approx(2 * f(1e4, 1000, 1e-3))
    assert f(1e4, 1000, 2e-3) == pytest.approx(0.5 * f(1e4, 1000, 1e-3))
    assert f(1e4, 1000, 1e-3) == pytest.approx(2236.0679775)


def test_numeric_f11_rect_aspect():
    fn, fa, err = scale_check.numeric_f11_check(N=64, aspect=1.3)
    assert err < 2e-3


def test_regime_table_edges_labelled():
    assert scale_check.band_label(0.1) == "in 0.1-100 Hz"
    assert scale_check.band_label(100.0) == "100 Hz-80 kHz"
    assert scale_check.band_label(8e4) == "in 80 kHz-0.67 MHz"
    assert scale_check.band_label(6.7e5) == "above 0.67 MHz"
    assert scale_check.band_label(0.0999) == "below 0.1 Hz"
