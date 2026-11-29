import numpy as np
import pytest

import physics as P

ALPHA, KAPPA = 0.05, 0.05
N_MC = 200_000


@pytest.fixture(scope="module")
def noise():
    return P.draw_noise(N_MC, seed=7)


def mse(e):
    return P._mse_se(e)


def test_db_conversion():
    assert P.squeeze_r_from_db(P.DB_PER_R) == pytest.approx(1.0)
    r = P.squeeze_r_from_db(10.0)
    assert -10 * np.log10(np.exp(-2 * r)) == pytest.approx(10.0)


def test_read_quadrature_is_the_squeezed_one():
    # Regression for the original bug: squeezing went into P while X was read.
    _, vx, vp = P.quadrature_variances(1.2, 0.0)
    assert vx < P.VACUUM_VAR < vp
    assert vx == pytest.approx(np.exp(-2.4) / 2)


def test_zero_db_squeezed_equals_classical(noise):
    for s in (0.0, 0.2, 0.4):
        e = P.error_samples(ALPHA, 0.0, KAPPA, s, 0.0, noise)
        (mc, sc), (ms, ss) = mse(e["classical"]), mse(e["squeezed"])
        assert abs(mc - ms) < 4 * np.hypot(sc, ss)
        assert P.mse_single_shot_analytic(ALPHA, 0.0, KAPPA, s) == pytest.approx(mc, abs=4 * sc)


def test_lossless_zero_drift_gain_is_e_to_2r():
    for db in (3.0, 6.0, 10.5):
        r = P.squeeze_r_from_db(db)
        ratio = P.mse_single_shot_analytic(0, 0, 0, 0) / P.mse_single_shot_analytic(0, r, 0, 0)
        assert ratio == pytest.approx(np.exp(2 * r))


def test_squeezing_beats_classical_at_zero_drift_with_loss():
    # Screenshot parameters: 10.5 dB, kappa=0.2 -> should be several times better, not 8x worse.
    r = P.squeeze_r_from_db(10.5)
    assert P.mse_single_shot_analytic(0.13, r, 0.2, 0) < 0.5 * P.mse_single_shot_analytic(0.13, 0, 0.2, 0)


def test_loss_erases_advantage():
    r = P.squeeze_r_from_db(10.0)
    gain = lambda k: P.mse_single_shot_analytic(0, 0, k, 0) / P.mse_single_shot_analytic(0, r, k, 0)
    assert gain(0.0) > gain(0.2) > gain(2.0) > 1.0
    assert gain(8.0) == pytest.approx(1.0, rel=1e-2)


@pytest.mark.parametrize("sigma", [0.0, 0.1, 0.3, 0.5])
def test_monte_carlo_matches_analytic(noise, sigma):
    r = P.squeeze_r_from_db(9.0)
    e = P.error_samples(ALPHA, 9.0, KAPPA, sigma, 0.0, noise)
    for key, rr in (("classical", 0.0), ("squeezed", r)):
        m, se = mse(e[key])
        assert abs(m - P.mse_single_shot_analytic(ALPHA, rr, KAPPA, sigma)) < 4 * se


def test_squeezed_mse_rises_with_drift_and_crosses_classical():
    r = P.squeeze_r_from_db(10.5)
    sig = np.linspace(0, 0.5, 40)
    m = np.array([P.mse_single_shot_analytic(ALPHA, r, 0.2, s) for s in sig])
    assert np.all(np.diff(m) > 0)
    x = P.crossover_sigma(ALPHA, r, 0.2)
    assert x is not None and 0.02 < x < 0.5
    assert P.mse_single_shot_analytic(ALPHA, r, 0.2, x * 0.9) < P.mse_single_shot_analytic(ALPHA, 0, 0.2, x * 0.9)
    assert P.mse_single_shot_analytic(ALPHA, r, 0.2, x * 1.1) > P.mse_single_shot_analytic(ALPHA, 0, 0.2, x * 1.1)


def test_more_squeezing_means_earlier_crossover():
    xs = [P.crossover_sigma(ALPHA, P.squeeze_r_from_db(d), 0.05) for d in (4, 8, 12)]
    assert xs[0] > xs[1] > xs[2]


def test_no_crossover_without_squeezing_advantage():
    assert P.crossover_sigma(ALPHA, 0.0, 0.1) is None


def test_bridge_with_useless_pilot_equals_squeezed(noise):
    e = P.error_samples(ALPHA, 9.0, KAPPA, 0.3, 0.0, noise)
    assert np.array_equal(e["bridge"], e["squeezed"])


def test_bridge_never_hurts(noise):
    for pilot in (0.5, 2.0, 10.0):
        for s in (0.0, 0.05, 0.1, 0.2, 0.35):
            e = P.error_samples(ALPHA, 9.0, KAPPA, s, pilot, noise)
            ms, ses = mse(e["squeezed"])
            mb, _ = mse(e["bridge"])
            assert mb <= ms + 4 * ses, (pilot, s)


def test_strong_pilot_recovers_zero_drift_floor(noise):
    floor = P.mse_single_shot_analytic(ALPHA, P.squeeze_r_from_db(9.0), KAPPA, 0.0)
    e = P.error_samples(ALPHA, 9.0, KAPPA, 0.35, 200.0, noise)
    mb, se = mse(e["bridge"])
    assert mb < floor * 1.05 + 4 * se
    ms, _ = mse(e["squeezed"])
    assert ms > 2 * floor  # and drift really was destroying the advantage


def test_bridge_cannot_beat_the_no_drift_floor(noise):
    floor = P.mse_single_shot_analytic(ALPHA, P.squeeze_r_from_db(9.0), KAPPA, 0.0)
    for pilot in (1.0, 20.0, 1e4):
        e = P.error_samples(ALPHA, 9.0, KAPPA, 0.35, pilot, noise)
        mb, se = mse(e["bridge"])
        assert mb > floor - 4 * se


def test_weak_pilot_helps_less_than_strong_pilot(noise):
    m = {}
    for pilot in (0.5, 3.0, 30.0):
        m[pilot] = mse(P.error_samples(ALPHA, 9.0, KAPPA, 0.35, pilot, noise)["bridge"])[0]
    assert m[0.5] > m[3.0] > m[30.0]


def test_sweep_deterministic_and_shapes():
    a = P.sweep(ALPHA, 9.0, KAPPA, 0.3, 3.0, n_points=6, n_mc=2000, seed=1)
    b = P.sweep(ALPHA, 9.0, KAPPA, 0.3, 3.0, n_points=6, n_mc=2000, seed=1)
    for k in a.mse:
        assert a.mse[k].shape == (6,)
        assert np.array_equal(a.mse[k], b.mse[k])
    assert a.guess_zero == pytest.approx(ALPHA**2)


def test_sweep_curves_are_smooth_under_common_random_numbers():
    s = P.sweep(ALPHA, 9.0, KAPPA, 0.3, 3.0, n_points=30, n_mc=50_000)
    steps = np.diff(np.log(s.mse["squeezed"]))
    assert np.all(steps > -0.02)  # monotone up to MC noise (original plot was jagged)


def test_mse_scales_as_one_over_n_until_bias_floor(noise):
    e = P.error_samples(0.5, 9.0, KAPPA, 0.2, 0.0, noise)["squeezed"]
    ns = np.array([1, 10, 100])
    m = P.mse_vs_shots(e, ns)
    assert m[0] / m[1] == pytest.approx(10, rel=0.05)
    assert m[1] / m[2] == pytest.approx(10, rel=0.15)
    huge = P.mse_vs_shots(e, [10**9])[0]
    assert huge == pytest.approx(e.mean() ** 2, rel=1e-3)  # bias floor


def test_mse_change_text_sign_matches_direction():
    assert P.mse_change_text(0.5, 1.0) == "-50% MSE vs classical"
    assert P.mse_change_text(1.5, 1.0) == "+50% MSE vs classical"
    assert P.mse_change_text(1.0, 1.0).startswith("+0%")


def test_sweep_exposes_closed_form_that_matches_monte_carlo():
    sw = P.sweep(ALPHA, 9.5, KAPPA, 0.35, 3.0, n_points=8, n_mc=200_000)
    r = P.squeeze_r_from_db(9.5)
    for key, rr in (("classical", 0.0), ("squeezed", r)):
        exact = np.array([P.mse_single_shot_analytic(ALPHA, rr, KAPPA, s) for s in sw.drifts])
        assert np.array_equal(sw.analytic[key], exact)
        assert np.all(np.abs(sw.mse[key] - exact) < 4 * sw.se[key])
    assert "bridge" not in sw.analytic
