"""Forced solver: convergence order, PML reflection, analytic transfer matrix, energy conservation."""
import numpy as np
import pytest

from acoustic import forced, tm1d, verify


# ------------------------------------------------------------------ analytic transfer matrix
@pytest.mark.parametrize("kind,eta", [("uniform", 0.0), ("uniform", 0.1), ("two_layer", 0.0), ("two_layer", 0.05)])
def test_transfer_matrix_agreement(kind, eta):
    om = np.linspace(3.0, 8.0, 21)
    mx, rms = verify.tm_errors(64, kind, eta, om)
    assert mx < 0.03, (kind, eta, mx)          # dB; N = 64, observed ~0.014 for the two-layer case


def test_transfer_matrix_self_consistency():
    # lossless slab: |R|^2 + |T|^2 = 1 ; uniform slab with c = m = 1 transmits fully
    R, T = tm1d.slab_RT(5.0, [(3.0, 1.0, 0.4), (0.5, 1.0, 0.7)])
    assert abs(abs(R) ** 2 + abs(T) ** 2 - 1) < 1e-12
    R, T = tm1d.slab_RT(5.0, [(1.0, 1.0, 1.3)])
    assert abs(R) < 1e-12 and abs(abs(T) - 1) < 1e-12
    # lossy uniform slab: closed-form TL for exp(-2 Im k L) at weak mismatch is close to 8.686 Im(k) L
    eta, L, w = 0.05, 1.3, 5.0
    _, T = tm1d.slab_RT(w, [(1.0, tm1d.loss_mass(eta), L)])
    k = w * np.sqrt(tm1d.loss_mass(eta))
    assert abs(-20 * np.log10(abs(T)) - 8.686 * k.imag * L) < 0.5


# ------------------------------------------------------------------ convergence order
def test_convergence_order_1d_layers():
    conv = verify.convergence_table(np.linspace(3.0, 8.0, 11), Ns=(16, 32, 64))
    for row in conv:
        assert min(row["observed_order"]) > 1.8, row       # second order expected


def _smooth_c(h, ny, npn):
    x = (np.arange(npn) + 0.5) * h
    y = (np.arange(ny) + 0.5) * h
    X, Y = np.meshgrid(x, y)
    return 1.0 + 0.6 * np.sin(2.1 * X + 0.3) * np.cos(2 * np.pi * Y)


def test_convergence_order_2d_smooth_field():
    """Smooth y-dependent field, TL error vs a finer N = 128 solution decreases at close to second order."""
    om = np.array([4.2, 6.9])
    tl = {}
    for N in (16, 32, 64, 128):
        h = 1.0 / N
        npn = int(round(1.25 * N))
        geo = forced.make_geometry(h, N, npn)
        fp = forced.ForcedProblem(geo, om)
        tl[N] = fp.spectrum(_smooth_c(h, N, npn), 0.05, with_profile=False)["TL"]
    e = {N: np.max(np.abs(tl[N] - tl[128])) for N in (16, 32, 64)}
    assert e[16] > e[32] > e[64]
    # Richardson-type observed order from successive differences against the finest solution (128 is used as reference,
    # so the 64 -> 128 pair is biased low; use 16 -> 32 and 32 -> 64 relative to it)
    assert np.log2(e[16] / e[32]) > 1.7 and np.log2(e[32] / e[64]) > 1.5, e


# ------------------------------------------------------------------ PML reflection
@pytest.mark.parametrize("side", ["right", "left"])
def test_pml_reflection_small_for_propagating_modes(side):
    worst = 0.0
    for mode in (0, 1, 2, 3):
        for w in (3.5, 5.0, 7.0, 8.3, 9.8):
            if w <= 1.1 * mode * np.pi:
                continue
            R, _ = forced.pml_reflection(h=1 / 32, Ny=32, omega=w, mode=mode, side=side)
            worst = max(worst, R)
    assert worst < 1e-4, worst          # power reflection below -40 dB away from cutoff


def test_pml_near_cutoff_limit_is_reported_not_hidden():
    # grazing modes reflect more; documented limitation, bound only to catch regressions
    R, _ = forced.pml_reflection(omega=1.02 * np.pi, mode=1)
    assert R < 1e-2


def test_pml_better_than_hard_wall():
    # the same duct terminated without absorbing layer reflects fully
    geo = forced.make_geometry(1 / 32, 32, 8, sigma0=0.0, alpha_max=1.0)
    C = np.ones((geo.Nxt, geo.Ny))
    p = forced.solve(C, geo, 5.0)
    F_r = forced.face_flux(p, C, geo.i_mon_right)
    F_l = forced.face_flux(p, C, geo.i_source - 3)
    # no absorption: standing wave, almost no net flux to the right of the source; source radiates only leftwards net
    assert abs(F_r) < 1e-6 * abs(F_l) or abs(F_r) < 1e-9


# ------------------------------------------------------------------ energy conservation
def test_energy_conservation_lossless_and_dissipation_balance():
    rows = verify.energy_balance(N=24, seed=3, omegas=np.linspace(3.0, 9.5, 8))
    for r in rows:
        assert r["max_rel_imbalance"] < 1e-10, r      # F_left - F_right = dissipated power (zero when eta = 0)


def test_uniform_lossless_has_unit_transmission_and_random_lossless_conserves():
    N = 24
    h = 1.0 / N
    npn = int(round(1.3 * N))
    geo = forced.make_geometry(h, N, npn)
    om = np.linspace(3.5, 8.0, 7)
    fp = forced.ForcedProblem(geo, om)
    s0 = fp.spectrum(np.ones((N, npn)), 0.0, with_profile=False)
    assert np.allclose(s0["T"], 1.0, atol=1e-12)
    c = np.random.default_rng(1).uniform(0.3, 3.0, (N, npn))
    s = fp.spectrum(c, 0.0, with_profile=False)
    assert np.all(s["T"] <= 1 + 1e-6) and np.all(s["T"] > 0)
    # propagating-mode flux: transmitted ~ net forward flux (evanescent cross terms excluded); 1% of incident power
    assert np.max(np.abs(s["T"] - s["net_left"])) < 2e-2
    # damping reduces transmission monotonically in eta at every frequency
    s1 = fp.spectrum(c, 0.05, with_profile=False)
    s2 = fp.spectrum(c, 0.1, with_profile=False)
    assert np.all(s1["T"] < s["T"] + 1e-9) and np.all(s2["T"] < s1["T"] + 1e-9)


def test_input_validation():
    geo = forced.make_geometry(1 / 16, 16, 10)
    with pytest.raises(ValueError):
        forced.full_c(np.ones((16, 11)), geo)
    with pytest.raises(ValueError):
        forced.full_c(-np.ones((16, 10)), geo)
