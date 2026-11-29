"""Gaussian toy model of displacement sensing with a squeezed probe under LO phase drift.

Pure numpy (no QuTiP / Streamlit) so it can be unit-tested.  Conventions:

* X = (a + a†)/√2, P = -i(a - a†)/√2, vacuum variance 1/2.
* The probe is squeezed along **X** (Var X = e^{-2r}/2) and anti-squeezed along P.
  This matches ``qutip.squeeze(N, +r)``.  (``-r`` squeezes P, which is the bug
  the first version of the app had: it read the anti-squeezed quadrature.)
* Loss: transmissivity eta = exp(-kappa), i.e. the t=1 solution of a Lindblad
  loss master equation with rate kappa.  Var -> eta*Var + (1-eta)/2.
* Signal: coherent displacement with <X> = alpha, <P> = 0.
* One shot = one homodyne outcome of the quadrature X cos(phi) + P sin(phi),
  where phi is the LO phase error of that shot, phi ~ N(0, sigma^2).
* Estimator: alpha_hat = outcome / sqrt(eta).  Error statistics are per shot.

The "bridge" here is a GENERIC pilot-tone lock.  It is NOT Kollar's PDH protocol (that is modelled
in pdh.py, from arXiv:2512.03138); it is kept as a simple reference for "what would a perfect-ish
phase lock buy a squeezed homodyne probe": a
second tone carrying a known displacement beta is read in the same shot (so no
extra shots) through the same drifting LO, and gives a noisy phase estimate.
A Wiener-weighted copy of that estimate steers the LO.  Cancellation is
therefore an output (set by pilot SNR), not a slider, and it has a cost: pilot
noise.  Caveat from pdh.py: the paper detects its tones by heterodyne, which is phase-insensitive,
so this homodyne-plus-lock picture is NOT what the paper implements.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

VACUUM_VAR = 0.5
DB_PER_R = 20.0 * np.log10(np.e)  # 8.6859 dB per unit squeezing parameter r


def squeeze_r_from_db(db: float) -> float:
    return db / DB_PER_R


def quadrature_variances(r: float, kappa: float):
    """Return (eta, Var X, Var P) after loss.  X is the squeezed quadrature."""
    eta = float(np.exp(-kappa))
    vx = eta * np.exp(-2 * r) * VACUUM_VAR + (1 - eta) * VACUUM_VAR
    vp = eta * np.exp(2 * r) * VACUUM_VAR + (1 - eta) * VACUUM_VAR
    return eta, vx, vp


def mse_single_shot_analytic(alpha: float, r: float, kappa: float, sigma: float) -> float:
    """Exact per-shot MSE of the plain homodyne estimator under Gaussian drift."""
    eta, vx, vp = quadrature_variances(r, kappa)
    c1 = np.exp(-sigma**2 / 2)             # E cos(phi)
    c2 = (1 + np.exp(-2 * sigma**2)) / 2   # E cos^2(phi)
    s2 = 1 - c2                            # E sin^2(phi)
    bias_sq_term = alpha**2 * (c2 - 2 * c1 + 1)   # E[(alpha cos(phi) - alpha)^2]
    noise = (vx * c2 + vp * s2) / eta
    return float(bias_sq_term + noise)


def crossover_sigma(alpha: float, r: float, kappa: float, hi: float = 3.0):
    """Smallest drift where the squeezed probe stops beating the coherent one.

    Returns None if squeezing never helps (even at zero drift) or always helps up to `hi`.
    """
    f = lambda s: mse_single_shot_analytic(alpha, r, kappa, s) - mse_single_shot_analytic(alpha, 0.0, kappa, s)
    if f(0.0) >= 0:
        return None
    if f(hi) < 0:
        return None
    lo_s, hi_s = 0.0, hi
    for _ in range(60):
        mid = 0.5 * (lo_s + hi_s)
        lo_s, hi_s = (mid, hi_s) if f(mid) < 0 else (lo_s, mid)
    return 0.5 * (lo_s + hi_s)


@dataclass(frozen=True)
class Noise:
    """Standard-normal draws shared by every curve and every drift value (common random numbers)."""
    z_phi: np.ndarray
    z_meas_c: np.ndarray
    z_meas_s: np.ndarray
    z_pilot: np.ndarray


def draw_noise(n_mc: int = 20000, seed: int = 42) -> Noise:
    rng = np.random.default_rng(seed)
    z = rng.standard_normal((4, n_mc))
    return Noise(*z)


def _errors(alpha, vx, vp, eta, phi, z_meas):
    var = vx * np.cos(phi) ** 2 + vp * np.sin(phi) ** 2
    outcome = np.sqrt(eta) * alpha * np.cos(phi) + np.sqrt(var) * z_meas
    return outcome / np.sqrt(eta) - alpha


def bridge_residual_phase(phi, sigma, pilot_amp, n_pilot, eta, z_pilot):
    """LO phase error left after a Wiener-weighted pilot-tone lock.

    Pilot (coherent, <X>=beta) is read in the quadrature orthogonal to the
    signal: u = sin(phi) + eps, eps ~ N(0, 1/(2 eta beta^2 n_pilot)).
    The lock steers the LO by w*u with w = sigma^2/(sigma^2+sigma_eps^2), so
    the lock never hurts (w -> 0 when drift is zero or the pilot is useless).
    """
    if pilot_amp <= 0 or sigma <= 0:
        return phi
    sigma_eps = np.sqrt(VACUUM_VAR / eta / n_pilot) / pilot_amp
    w = sigma**2 / (sigma**2 + sigma_eps**2)
    u = np.sin(phi) + sigma_eps * z_pilot
    return phi - w * u


def error_samples(alpha, squeeze_db, kappa, sigma, pilot_amp, noise: Noise, n_pilot: int = 1):
    """Per-shot estimator errors for the three configurations at one drift value."""
    r = squeeze_r_from_db(squeeze_db)
    eta, vx_c, vp_c = quadrature_variances(0.0, kappa)
    _, vx_s, vp_s = quadrature_variances(r, kappa)
    phi = sigma * noise.z_phi
    e_c = _errors(alpha, vx_c, vp_c, eta, phi, noise.z_meas_c)
    e_s = _errors(alpha, vx_s, vp_s, eta, phi, noise.z_meas_s)
    phi_res = bridge_residual_phase(phi, sigma, pilot_amp, n_pilot, eta, noise.z_pilot)
    e_b = _errors(alpha, vx_s, vp_s, eta, phi_res, noise.z_meas_s)  # same shot noise as squeezed
    return {"classical": e_c, "squeezed": e_s, "bridge": e_b}


def _mse_se(err):
    sq = err**2
    return float(sq.mean()), float(sq.std(ddof=1) / np.sqrt(sq.size))


@dataclass(frozen=True)
class Sweep:
    drifts: np.ndarray
    mse: dict   # name -> array of per-shot MSE
    se: dict    # name -> array of standard errors
    guess_zero: float   # MSE of always answering 0 (= alpha^2)
    crossover: float | None  # analytic drift where squeezing stops helping
    analytic: dict           # name -> exact per-shot MSE (classical and squeezed only; the lock has no closed form)


def sweep(alpha, squeeze_db, kappa, max_drift, pilot_amp, n_pilot=1, n_points=15, n_mc=20000, seed=42) -> Sweep:
    noise = draw_noise(n_mc, seed)
    drifts = np.linspace(0.0, max_drift, n_points)
    mse = {k: [] for k in ("classical", "squeezed", "bridge")}
    se = {k: [] for k in mse}
    for s in drifts:
        for k, e in error_samples(alpha, squeeze_db, kappa, s, pilot_amp, noise, n_pilot).items():
            m, d = _mse_se(e)
            mse[k].append(m)
            se[k].append(d)
    r = squeeze_r_from_db(squeeze_db)
    analytic = {
        "classical": np.array([mse_single_shot_analytic(alpha, 0.0, kappa, s) for s in drifts]),
        "squeezed": np.array([mse_single_shot_analytic(alpha, r, kappa, s) for s in drifts]),
    }
    return Sweep(
        drifts,
        {k: np.array(v) for k, v in mse.items()},
        {k: np.array(v) for k, v in se.items()},
        float(alpha**2),
        crossover_sigma(alpha, r, kappa),
        analytic,
    )


def mse_change_text(mse: float, reference: float) -> str:
    """Signed percent change vs a reference, e.g. '-50% MSE vs classical'.

    The leading sign drives Streamlit's arrow (down for '-', up for '+'); with delta_color="inverse"
    a lower MSE is therefore a green down arrow and a higher MSE a red up arrow.
    """
    return f"{(mse - reference) / reference * 100:+.0f}% MSE vs classical"


def mse_vs_shots(errors: np.ndarray, ns):
    """MSE of the N-shot average when drift is independent shot to shot: bias^2 + var/N."""
    b, v = float(errors.mean()), float(errors.var(ddof=1))
    return np.array([b * b + v / n for n in ns])
