import numpy as np

from bsp import scale_check as sc


def test_known_case():
    f = sc.f11_square(1e4, 1000.0, 1e-3)
    assert abs(f - 2236.07) < 0.1
    assert abs(np.sqrt(1e4 / 1000.0) - 3.1623) < 1e-3


def test_numeric_vs_analytic_f11():
    fn, fa, err = sc.numeric_f11_check(N=128)
    assert err < 0.005


def test_dimensional_scaling_exact():
    f = sc.f11_square(np.array([1e3, 1e5]), 1000.0, 1e-3)
    assert abs(f[1] / f[0] - 10.0) < 1e-12                # f ~ sqrt(G)
    f = sc.f11_square(1e4, 1000.0, np.array([1e-3, 1e-2]))
    assert abs(f[0] / f[1] - 10.0) < 1e-12                # f ~ 1/L
    f = sc.f11_square(1e4, np.array([1000.0, 4000.0]), 1e-3)
    assert abs(f[0] / f[1] - 2.0) < 1e-12                 # f ~ 1/sqrt(rho)


def test_freq_hz_schemes_consistent():
    lam_hat = 7.3
    G, rho, L = 1e4, 1000.0, 2e-3
    f1 = sc.freq_hz(lam_hat, G, rho, L, "nondim")
    f2 = sc.freq_hz(lam_hat * (G / rho) / L ** 2, G, rho, L, "si")
    assert abs(f1 - f2) / f2 < 1e-14


def test_regime_table_shape_labels_and_Q():
    t = sc.regime_map()
    assert t["f11_Hz"].shape == (3, 4)
    allowed = {b[0] for b in sc.BANDS}
    assert set(np.unique(t["band"])) <= allowed
    assert np.allclose(t["Q_kv"], 1 / (2 * t["zeta_kv"]))
    assert np.array_equal(t["overdamped_kv"], t["zeta_kv"] >= 1.0)
    assert np.array_equal(t["overdamped_tan"], t["zeta_tan"] >= 1.0)
    assert "n_unverified" in t and t["n_unverified"] > 0
    assert sc.band_label(5.0) == "in 0.1-100 Hz" and sc.band_label(1e5) == "in 80 kHz-0.67 MHz"
    assert sc.band_label(0.01) == "below 0.1 Hz" and sc.band_label(1e7) == "above 0.67 MHz"


def test_required_length_inverts_f11():
    L = sc.required_L(1e4, 1000.0, 80e3)
    assert abs(sc.f11_square(1e4, 1000.0, L) - 80e3) < 1e-6
