import numpy as np
import pytest

from bsp import fv, tradeoff, transport
from bsp.grid import Grid


def make(N=24, L=100.0):
    g = Grid(N, L)
    return g, transport.source_blob(g, 8.0)


@pytest.mark.parametrize("theta", [0.5, 1.0])
def test_mass_conservation(theta, rng):
    g, src = make()
    D = 1 + rng.random((24, 24))
    R = 1 + 5 * rng.random((24, 24))
    t_end, dt = 40.0, 0.5
    t, E, m = transport.transient(D, R, 0.0, src, t_end, dt, g, fv.NEUMANN, theta=theta, n_snap=5)
    injected = np.arange(len(m)) * dt * np.sum(src) * g.h ** 2
    err = np.abs((m - m[0]) - injected) / np.maximum(injected, 1e-300)
    assert np.max(err[1:]) < 1e-10


def test_steady_vs_long_time_transient():
    g, src = make()
    D, k = np.full((24, 24), 2.0), 0.05
    Es = transport.steady_state(D, k, src, g)
    tau = 1 / k
    t, E, m = transport.transient(D, 1.0, k, src, 20 * tau, 1.0, g, n_snap=3)
    assert np.max(np.abs(E[-1] - Es)) / np.max(Es) < 1e-6


def test_retardation_arrival_scaling():
    g = Grid(24, 100.0, Nx=24)
    src = transport.source_blob(g, 6.0)
    D = np.full((24, 24), 1.0)
    probe = (12, 18)
    Rs = [1, 3, 10, 30]
    arr = []
    ref = None
    for R in Rs:
        t, E, _ = transport.transient(D, float(R), 0.0, src, 400.0 * R, 2.0 * R, g, n_snap=400)
        series = E[:, probe[0], probe[1]]
        thr = 0.2 * series[-1] if ref is None else ref
        ref = thr if ref is None else ref
        k = np.nonzero(series >= thr)[0][0]
        f = (thr - series[k - 1]) / (series[k] - series[k - 1])
        arr.append(t[k - 1] + f * (t[k] - t[k - 1]))
    slope = np.polyfit(np.log(Rs), np.log(arr), 1)[0]
    assert abs(slope - 1.0) < 0.05, (arr, slope)


def test_nutrient_first_order_analytic():
    h = 5.0
    g = Grid(4, 4 * h, Nx=200)
    Lx = g.Lx
    D, eps, q, Km, C0 = 600.0, 0.9, 1e-2, 1e6, 0.13
    C = transport.nutrient(np.full((4, 200), D), eps, q, Km, C0, g)
    m = np.sqrt(eps * q / (Km * D))
    ana = C0 * np.cosh(m * (g.xc - Lx / 2)) / np.cosh(m * Lx / 2)
    # with Km huge the uptake is first order with rate eps q / Km
    assert np.max(np.abs(C[1] - ana) / C0) < 1e-3
    C1 = tradeoff.nutrient_1d(D, eps, q, Km, C0, Lx, 200)
    assert np.max(np.abs(C1 - C[1])) < 1e-9 * C0


def test_nutrient_newton_michaelis_menten_converges_and_positive():
    g = Grid(4, 20.0, Nx=200)
    C = transport.nutrient(np.full((4, 200), 1700.0 * 0.5), 0.9, 6.7e-3, 1.3e-3, 0.13, g)
    assert np.all(C >= 0) and np.all(C <= 0.13 + 1e-12)
    # residual check
    K = fv.assemble_K(np.full((4, 200), 850.0), g, {"left": "dirichlet", "right": "dirichlet"})
    r = K @ C.ravel() + 0.9 * 6.7e-3 * C.ravel() / (1.3e-3 + C.ravel()) - fv.bc_rhs(np.full((4, 200), 850.0), g, {"left": "dirichlet", "right": "dirichlet"}, {"left": 0.13, "right": 0.13})
    assert np.max(np.abs(r)) < 1e-8 * 0.9 * 6.7e-3


def test_drug_t90_series_vs_numerical():
    h = 1.0
    g = Grid(4, 4 * h, Nx=100)
    L = g.Lx
    D, cap = 5.0, 2.0
    bc = {"left": "dirichlet", "right": "dirichlet", "bottom": "neumann", "top": "neumann"}
    w0 = np.ones((4, 100))                 # deviation w = C0 - C, zero Dirichlet
    t_ana = transport.drug_t90(D, cap, L)
    t_end = 1.5 * t_ana
    t, E, _ = transport.transient(np.full((4, 100), D), cap, 0.0, 0.0, t_end, t_end / 3000, g, bc, E0=w0, n_snap=600)
    mid = 0.5 * (E[:, 1, 49] + E[:, 1, 50])
    k = np.nonzero(mid <= 0.1)[0][0]
    f = (mid[k - 1] - 0.1) / (mid[k - 1] - mid[k])
    t_num = t[k - 1] + f * (t[k] - t[k - 1])
    assert abs(t_num - t_ana) / t_ana < 0.01


def test_zero_source_gives_zero_and_singular_raises():
    g, _ = make()
    E = transport.steady_state(np.ones((24, 24)), 0.1, 0.0, g)
    assert np.all(E == 0.0)
    with pytest.raises(ValueError):
        transport.steady_state(np.ones((24, 24)), 0.0, np.ones((24, 24)), g)


def test_nutrient_fraction_nonincreasing_in_q():
    fr = []
    for q in np.logspace(-4, -1, 8):
        C = tradeoff.nutrient_1d(850.0, 0.9, q, 1.3e-3, 0.13, 1000.0, 200)
        fr.append(np.mean(C >= 0.05 * 0.13))
    assert np.all(np.diff(fr) <= 1e-12)


def test_drug_t90_increases_with_binding():
    t = [transport.drug_t90(50.0, 0.9 * (1 + K), 1000.0) for K in (0, 1, 10, 100)]
    assert np.all(np.diff(t) > 0)
