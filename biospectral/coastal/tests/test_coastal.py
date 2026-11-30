import numpy as np
import pytest
from coastal import solver as S, design as D, validate as V


def test_closed_modes_match_exact():
    num, ex = V.closed_modes(32)
    assert np.max(np.abs(num[1:] - ex[1:]) / ex[1:]) < 0.01


def test_open_1d_matches_analytic():
    ws = np.linspace(0.5, 2.8, 12)
    A, an = V.open_1d(24, ws)
    assert np.max(np.abs(A - an) / an) < 0.05


def test_eigen_Q_matches_forced_Q_flat_basin():
    g = S.Geometry(nh=24, mouth=0.2)
    h = np.ones((24, 24))
    w, _ = S.modes(h, g, target=0.8 - 0.1j, k=8)
    i = int(np.argmin(abs(w - 0.8)))
    wp, Qf, _ = V.q_forced(h, g, w[i].real)
    assert S.Q_of(w[i]) >= 3.0
    assert abs(S.Q_of(w[i]) / Qf - 1) < 0.10
    assert abs(wp / w[i].real - 1) < 0.02


def test_modes_are_decaying():
    g = S.Geometry(nh=16, mouth=0.25)
    w, _ = S.modes(np.ones((16, 16)), g, target=0.8 - 0.1j, k=8)
    assert np.all(w.imag < 0)


def test_projection_equal_volume_and_bounds():
    rng = np.random.default_rng(0)
    for _ in range(10):
        h = D.random_smooth(rng, 24)
        assert abs(h.mean() - D.MEAN) < 1e-9
        assert h.min() >= D.LO - 1e-12 and h.max() <= D.HI + 1e-12
        hb = D.random_blocks(rng, 24)
        assert abs(hb.mean() - D.MEAN) < 1e-9
        ht = D.translate(h, 2, -3)
        assert abs(ht.mean() - D.MEAN) < 1e-9


def test_mirror_symmetry_of_response():
    g = S.Geometry(nh=16, mouth=0.25)
    rng = np.random.default_rng(3)
    h = D.random_smooth(rng, 16)
    ws = np.array([0.6, 0.8])
    a = S.amplification(h, ws, g)
    b = S.amplification(D.mirror_x(h), ws, g)
    assert np.allclose(a, b, rtol=1e-6)


def test_es_reproducible_and_improves_on_flat():
    g = S.Geometry(nh=16, mouth=0.25)
    P = D.Problem(g, (0.6, 0.8), n_in=5, omega_ref=0.7)
    h1, f1, _ = D.es_minimize(P.J, 16, 24, seed=1)
    h2, f2, _ = D.es_minimize(P.J, 16, 24, seed=1)
    assert np.allclose(h1, h2) and f1 == f2
    assert f1 <= P.J(np.ones((16, 16))) + 1e-12
