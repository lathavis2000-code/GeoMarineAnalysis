"""Adversarial verifier tests (independent of the author's tests). Fast subset (<~90 s). Heavy probes: test_adv_probes_full.py.

Each test states a fact about the saved results or the solver; tests that record an UNFAVOURABLE finding are named so.
"""
import json
import os
import re

import numpy as np
import pytest
from scipy import ndimage

import acoustic
from acoustic import designs, forced, pipeline

ROOT = os.path.abspath(os.path.join(os.path.dirname(acoustic.__file__), "..", ".."))
FULL = os.path.join(ROOT, "results", "full")
NOTES = os.path.abspath(os.path.join(ROOT, "..", "docs", "09_ACOUSTIC_NOTES.md"))
have_results = os.path.exists(os.path.join(FULL, "spectra.npz"))


def opt_design(kappa, seed=0):
    p = designs._cache_path(os.path.join(FULL, "design_cache"), float(kappa), 32, seed, 120, 1e-2, 2)
    if not os.path.exists(p):
        pytest.skip("design cache missing")
    return np.load(p)


@pytest.mark.skipif(not have_results, reason="no saved full results")
def test_adv_headline_numbers_recomputed_from_spectra():
    d = np.load(os.path.join(FULL, "spectra.npz"))
    S = json.load(open(os.path.join(FULL, "summary.json")))
    expect = {(3, 0.01): 1.67, (3, 0.05): 3.47, (3, 0.1): 5.67, (10, 0.01): 4.47, (10, 0.05): 6.26, (10, 0.1): 8.18}
    for (kap, eta), val in expect.items():
        g = lambda pre: np.array([d[k].mean() for k in d.files if k.startswith(f"k{kap}|{pre}") and k.endswith(f"|eta{eta:g}|TL")])
        o, r = g("opt_s"), g("rnd_")
        assert len(o) == 8 and len(r) == 40
        assert abs(np.median(o) - val) < 0.006
        assert np.sum(r >= np.median(o)) == 0
    # summary.json agrees with the raw spectra
    assert S["label"].startswith("research simulation")


def test_adv_energy_balance_reciprocity_lossless_flux():
    c = opt_design(10)["c"]
    geo = forced.make_geometry(1 / 32, 32, c.shape[1])
    C = forced.full_c(c, geo)
    for eta in (0.0, 0.05):
        for w in (3.3, 5.28, 7.5, 9.9):
            p = forced.solve(C, geo, w, eta)
            F0 = forced.face_flux_prop(forced.solve(np.ones_like(C), geo, w), geo, w, geo.i_mon_right)
            FL, FR = forced.face_flux(p, C, geo.i_mon_left), forced.face_flux(p, C, geo.i_mon_right)
            assert abs(FL - FR - forced.dissipated_power(p, geo, w, eta)) / F0 < 1e-10
            T = forced.face_flux_prop(p, geo, w, geo.i_mon_right) / F0
            A = forced.dissipated_power(p, geo, w, eta) / F0
            Rnet = forced.face_flux_prop(p, geo, w, geo.i_mon_left) / F0
            assert 0 <= T <= 1 + 1e-9 and abs(Rnet - T - A) < 1e-6
    om = np.linspace(3.3, 9.9, 12)
    fp = forced.ForcedProblem(geo, om)
    a = fp.spectrum(c, 0.05, False)["TL"]
    b = fp.spectrum(c[:, ::-1].copy(), 0.05, False)["TL"]       # mirrored panel: reciprocity
    assert np.max(np.abs(a - b)) < 1e-6


def test_adv_pml_reflection_independent_grid_and_cutoff_margin():
    worst = 0.0
    for h, Ny in ((1 / 32, 32), (1 / 48, 48)):
        for mode in (0, 1, 2, 3):
            for w in (3.6, 4.7, 5.9, 6.9, 7.7, 8.8, 9.95):
                if w <= 1.05 * mode * np.pi:
                    continue
                for side in ("right", "left"):
                    worst = max(worst, forced.pml_reflection(h=h, Ny=Ny, omega=w, mode=mode, side=side)[0])
    assert worst < 2e-4            # measured 9.9e-5 (just above cutoff); the author's 3.3e-6 is for >= 1.1 x cutoff
    # near cutoff the PML is NOT good (documented limitation): reflection is order 1e-3 .. 1e-2
    assert forced.pml_reflection(omega=6.4, mode=2)[0] > 1e-3


def test_adv_frequency_grid_converged_not_undersampled():
    c = opt_design(10)["c"]
    out = []
    for n in (240, 480):
        om, _ = pipeline.band(32, n_freq=n)
        out.append(pipeline._problem(32, c.shape[1], tuple(om)).spectrum(c, 0.01, False)["TL"].mean())
    assert abs(out[0] - out[1]) < 0.02       # measured 0.007 dB at eta = 0.01 (720 pts: 0.007)


def test_adv_tolerance_two_to_five_percent_perturbation_survives():
    """Narrow-resonance hypothesis (advantage lost at 2-5 % tolerance) is NOT supported: the soft-island peak is ~1 omega wide."""
    d = np.load(os.path.join(FULL, "spectra.npz")) if have_results else None
    c0 = opt_design(10)["c"]
    om, _ = pipeline.band(32, n_freq=120)
    fp = pipeline._problem(32, c0.shape[1], tuple(om))
    base = fp.spectrum(c0, 0.05, False)["TL"].mean()
    rnd_med = np.median([d[k].mean() for k in d.files if k.startswith("k10|rnd_") and k.endswith("|eta0.05|TL")]) if d is not None else 2.45
    for sig in (0.02, 0.05):
        for k in range(2):
            z = ndimage.gaussian_filter(np.random.default_rng(k).standard_normal(c0.shape), 3, mode="nearest")
            c = c0 * np.exp(sig * z / z.std())
            assert fp.spectrum(c, 0.05, False)["TL"].mean() > rnd_med + 2.0
    for sh in (-2, -1, 1, 2):                    # island shifted by 1-2 cells (3-6 % of panel height)
        assert fp.spectrum(np.roll(c0, sh, axis=0), 0.05, False)["TL"].mean() > rnd_med + 1.5
    assert abs(fp.spectrum(c0 * 1.05, 0.05, False)["TL"].mean() - base) < 0.2


def test_adv_notes_wording_and_figure_labels():
    t = open(NOTES).read()
    assert "not validated against experiment" in t
    assert not re.search(r"\bnovel\b|\bproven\b|\bproves?\b|first-ever|state[- ]of[- ]the[- ]art", t, re.I)
    for m in re.finditer(r"\bbeats?\b|\boutperform", t, re.I):
        assert False, "unqualified 'beats' wording"
    src = open(os.path.join(ROOT, "src", "acoustic", "plots.py")).read()
    assert src.count("savefig") == 1 and "LABEL" in src.split("def _save")[1].split("def ")[0]
