"""Tests of the three-tone PDH model against claims made in arXiv:2512.03138v2 (equation numbers in comments)."""
import numpy as np
import pytest

import pdh as H

CFG = H.PDHConfig()


def tones(state="g", alpha=0.0, beta=0.0, cfg=CFG):
    return H.tone_fields(cfg, state, alpha, beta)


# ---- exact algebra of the protocol -------------------------------------------------------------

def test_eps_matches_closed_form_S19():
    # eps_Q = E+E0 sin(phi0-phi+) - E-E0 sin(phi0-phi-)
    vm, v0, vp = tones("e", 0.3, 0.2)
    phi = [np.angle(v) for v in (vm, v0, vp)]
    eps = H.pdh_error_signal(vm, v0, vp)
    q = abs(vp) * abs(v0) * np.sin(phi[1] - phi[2]) - abs(vm) * abs(v0) * np.sin(phi[1] - phi[0])
    i = abs(vp) * abs(v0) * np.cos(phi[1] - phi[2]) + abs(vm) * abs(v0) * np.cos(phi[1] - phi[0])
    assert eps.imag == pytest.approx(q) and eps.real == pytest.approx(i)


def test_eps_I_ideally_vanishes():
    for s in "ge":
        eps = H.pdh_error_signal(*tones(s))
        assert abs(eps.real) < 0.05 * abs(eps.imag)


def test_common_mode_error_cancels_S20():
    for s in "ge":
        base = tones(s)
        shifted = tones(s, alpha=1.234)
        assert H.pdh_error_signal(*shifted) == pytest.approx(H.pdh_error_signal(*base), abs=1e-12)
        # while the heterodyne carrier phase moves by exactly alpha
        assert np.angle(shifted[1] / base[1]) == pytest.approx(1.234)


def test_differential_error_rotates_eps_S22_S23():
    for beta in (0.1, 0.7, 2.0):
        e0 = H.pdh_error_signal(*tones("e"))
        e1 = H.pdh_error_signal(*tones("e", beta=beta))
        assert e1.real == pytest.approx(e0.real * np.cos(beta) + e0.imag * np.sin(beta))
        assert e1.imag == pytest.approx(e0.imag * np.cos(beta) - e0.real * np.sin(beta))
        assert abs(e1) == pytest.approx(abs(e0))


def test_scissors_phase_immune_to_both_S4():
    for s in "ge":
        ref = H.scissors_phase(*tones(s))
        for a, b in [(0.9, 0.0), (0.0, 1.7), (2.5, -3.0), (6.0, 0.4)]:
            assert H.scissors_phase(*tones(s, a, b)) == pytest.approx(ref, abs=1e-12)


def test_two_tone_differential_phase():
    # carrier + lower sideband (paper Fig. 2c): invariant to alpha, shifted by +beta under beta (phi- -> phi- - beta)
    s = "g"
    d0 = H.differential_phase_two_tone(tones(s)[0], tones(s)[1])
    d_a = H.differential_phase_two_tone(tones(s, alpha=2.2)[0], tones(s, alpha=2.2)[1])
    d_b = H.differential_phase_two_tone(tones(s, beta=0.3)[0], tones(s, beta=0.3)[1])
    assert d_a == pytest.approx(d0)
    assert np.angle(np.exp(1j * (d_b - d0))) == pytest.approx(0.3)


def test_path_length_error_is_mostly_common_mode():
    a, b = H.timing_errors(CFG, 1e-9)
    assert b / a == pytest.approx(CFG.f_m / CFG.f0)
    assert b / a == pytest.approx(2.95e-3, rel=0.01)  # "beta << alpha"


def test_paper_phase_drift_arithmetic():
    # Main text: 400 deg over 2 h from a frequency offset of ~154 uHz, relative error 2.27e-14 at 6.7 GHz.
    df = 400 / 360 / 7200
    assert df * 1e6 == pytest.approx(154, abs=1)
    assert df / 6.7e9 == pytest.approx(2.27e-14, rel=0.03)
    # The paper prints "7600" in the denominator; that would give 146 uHz, not 154.
    assert 400 / 360 / 7600 * 1e6 == pytest.approx(146, abs=1)


# ---- single-shot behaviour reproducing the paper's qualitative figures -------------------------

def test_locked_heterodyne_reads_out_fine():
    r = H.simulate_readout(CFG, alpha_mode="locked")
    assert r["heterodyne"] < 0.02 and r["pdh"] < 0.02


def test_free_running_generators_break_heterodyne_not_pdh_fig3a():
    r = H.simulate_readout(CFG, alpha_mode="free")
    assert r["heterodyne"] > 0.4          # states collapse into overlapping rings
    assert r["pdh"] < 0.05                # carrier-sideband coherence preserved
    assert r["scissors"] < 0.2


def test_timing_errors_hurt_pdh_but_not_scissors_fig3b():
    beta_max = H.timing_errors(CFG, 32e-9)[1]   # AWG delay up to 32 ns, as in the paper
    r = H.simulate_readout(CFG, alpha_mode="free", beta_max=beta_max)
    assert r["pdh"] > 0.3                 # quadrature mixing
    assert r["scissors"] < 0.2            # orthogonal to both error types


def test_synthetic_pdh_gives_no_snr_gain_over_heterodyne_S5():
    het = None
    prev_sig = 0.0
    for ratio in (0.3, 1.0, 10.0, 100.0):
        cfg = H.PDHConfig(side_ratio=ratio)
        s = H.synthetic_pdh_snr(cfg)
        het = s["heterodyne"]
        assert s["pdh"] <= het * 1.03     # never beats heterodyne of the carrier alone
        assert s["pdh"] >= prev_sig * 0.97  # monotone, saturating
        prev_sig = s["pdh"]
    assert prev_sig == pytest.approx(het, rel=0.06)  # saturates AT the heterodyne SNR


# ---- extension (NOT in the paper): what squeezed tones could do under heterodyne -----------------

def test_squeezing_at_r0_changes_nothing():
    for det in ("heterodyne", "homodyne"):
        assert H.squeezing_gain(0.0, detection=det) == pytest.approx(1.0)


def test_homodyne_gain_is_e2r_but_heterodyne_is_capped_at_3dB():
    for r in (0.5, 1.0, 2.0, 4.0):
        assert H.squeezing_gain(r, detection="homodyne") == pytest.approx(np.exp(2 * r))
        assert H.squeezing_gain(r, detection="heterodyne") < 2.0
    assert H.squeezing_gain(6.0, detection="heterodyne") == pytest.approx(2.0, rel=1e-3)


def test_misaligned_squeezing_can_hurt_under_heterodyne():
    assert H.squeezing_gain(1.2, misalign=0.0) > 1.0
    assert H.squeezing_gain(1.2, misalign=0.6) < 1.0


def test_loss_removes_even_the_capped_gain():
    g = [H.squeezing_gain(1.2, loss=k) for k in (0.0, 0.2, 1.0, 6.0)]
    assert g[0] > g[1] > g[2] > g[3] > 1.0 - 1e-6
    assert g[3] == pytest.approx(1.0, abs=1e-2)


def test_unknown_detection_rejected():
    with pytest.raises(ValueError):
        H.tone_phase_noise_var(1.0, 1.0, detection="photon-counting")


# ---- the talk's "Systematic Error Syndromes" table (slide: Robust Cavity Metrology Beyond PDH) ----------

def test_model_reproduces_the_slide_table_rows_that_are_visible():
    tab = H.systematic_error_table(CFG)
    g, m, s_, p_ = H.ERRORS
    het, pdh_, sig = tab["Heterodyne carrier phase"], tab["PDH error signal"], tab["Scissors phase"]
    # slide: heterodyne fails on global phase and path length; sideband errors do not apply to it
    assert (het[g], het[m], het[s_], het[p_]) == ("affected", "n/a", "n/a", "affected")
    # slide: PDH ok for global phase, fails on modulation phase and sideband imbalance, "mostly" ok on path length
    assert (pdh_[g], pdh_[m], pdh_[s_], pdh_[p_]) == ("immune", "affected", "affected", "mostly immune")
    # slide: the scissors phase passes everything
    assert all(sig[e] == "immune" for e in H.ERRORS)


def test_scissors_quadrature_row_is_model_derived():
    # Hidden on the slide. In this model S_Q ignores phase errors and only rescales under sideband imbalance.
    row = H.systematic_error_table(CFG)["Scissors quadrature"]
    assert row == {"Global phase": "immune", "Modulation phase": "immune",
                   "Sideband imbalance": "scale only", "Path length": "immune"}


def test_scissors_quadrature_matches_its_definition():
    vm, v0, vp = tones("e")
    sigma = H.scissors_phase(vm, v0, vp)
    assert H.scissors_quadrature(vm, v0, vp) == pytest.approx(abs(vm) * abs(vp) * abs(v0) ** 2 * np.sin(sigma))


def test_sideband_imbalance_knob():
    bal = tones("e")
    imb = tones("e", cfg=H.PDHConfig(imbalance=0.5))
    assert abs(imb[2]) == pytest.approx(0.5 * abs(bal[2])) and abs(imb[0]) == pytest.approx(abs(bal[0]))
    # Sigma is a phase combination: unchanged by amplitude imbalance
    assert H.scissors_phase(*imb) == pytest.approx(H.scissors_phase(*bal))
    # PDH is not: eps_I no longer vanishes
    e_bal, e_imb = H.pdh_error_signal(*bal), H.pdh_error_signal(*imb)
    assert abs(e_bal.real) < 0.05 * abs(e_bal.imag)      # balanced: eps_I ideally vanishes
    assert abs(e_imb.real) > 0.15 * abs(e_imb.imag)      # imbalanced: eps_I leaks in (here ~22% of eps_Q)


def test_table_strength_validation():
    with pytest.raises(ValueError):
        H._apply_error(CFG, tones("g"), "Cosmic rays", 0.9, 0.6)
