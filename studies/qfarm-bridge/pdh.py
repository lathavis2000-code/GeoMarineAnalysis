"""Three-tone Pound-Drever-Hall (PDH) readout of a transmon, after Adisa, Lee, Cox & Kollár,
"The Pound-Drever-Hall Method for Superconducting-Qubit Readout", arXiv:2512.03138v2.

Everything in the section "Paper protocol" follows the paper's supplement (equation numbers in
comments).  Choices the paper does NOT fix are marked ASSUMPTION.  The section "Extension" is
NOT in the paper: it is this project's own derivation about squeezed tones, labelled as such.

Paper protocol
--------------
* Three co-propagating tones from ONE generator: carrier w0, sidebands w0 +/- w_m (S10).
  Ideal phase modulation: E+ = E-, phi+ = phi0, phi- = phi0 + pi.
* Each tone is multiplied by the resonator scattering coefficient S(w) (S11-S13).  The qubit
  state shifts the resonator frequency by +/- chi (S2).
* Beat notes B+- = E+- E0 exp(+-i(phi0 - phi+-))  (S17);  PDH error signal  eps = B+ + B-
  (S16), eps_I = Re eps (S18), eps_Q = Im eps (S19).
* Phase errors: common-mode alpha*(1,1,1) (S20), differential-mode beta*(-1,0,1) (S21).
  eps -> eps * exp(-i beta) (S22-S23).  Path length / timing: alpha = w0*dt, beta = w_m*dt.
* Scissors phase Sigma = 2 phi0 - (phi- + phi+) (S4), immune to both error types.
* The paper reconstructs eps from SIMULTANEOUS HETERODYNE detection of the three tones
  (S24-S25), so it inherits heterodyne noise (S5, Fig. S7): no SNR gain is demonstrated.

ASSUMPTIONS (not fixed by the paper): a generic single-port reflection
S(D) = 1 - coupling*kappa/(kappa/2 - iD) with coupling = 1 (all-pass); Gaussian white noise of
std `noise` per IQ quadrature of each digitised tone; qubit-state shift +/- chi.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# ------------------------------------------------------------------ paper protocol


@dataclass(frozen=True)
class PDHConfig:
    f0: float = 6.7725e9          # carrier, Hz (paper: resonator at 6.7725 GHz)
    f_m: float = 20e6             # modulation frequency, Hz (paper: 5-30 MHz)
    kappa: float = 0.6e6          # resonator linewidth, Hz (paper: 20 MHz ~ 33 kappa)
    chi: float = 0.15e6           # dispersive shift, Hz (paper wants ~kappa/2; see README on Sigma)
    carrier_detuning: float = 0.0  # carrier minus bare resonator, Hz
    e_carrier: float = 1.0
    side_ratio: float = 1.0       # E+/E0 = E-/E0
    noise: float = 0.3            # std per IQ quadrature of each tone, same units as E
    coupling: float = 1.0         # ASSUMPTION: kappa_ext/kappa (1 = lossless reflection)
    imbalance: float = 1.0        # E+/E- (1 = balanced sidebands; the talk's "sideband imbalance" error)

    @property
    def tones(self):
        return (-self.f_m, 0.0, self.f_m)  # lower sideband, carrier, upper sideband


def scattering(delta_hz, kappa, coupling=1.0):
    """ASSUMPTION: generic single-port reflection coefficient at detuning delta from resonance."""
    return 1.0 - coupling * kappa / (kappa / 2.0 - 1j * delta_hz)


def tone_fields(cfg: PDHConfig, qubit_state: str, alpha=0.0, beta=0.0):
    """Complex amplitudes E_t exp(i phi_t) of (lower, carrier, upper) at the detector, noise-free.

    alpha: common-mode phase error (S20); beta: differential-mode phase error (S21).
    """
    shift = {"g": -cfg.chi, "e": +cfg.chi}[qubit_state]
    e0 = cfg.e_carrier
    amps_in = (cfg.side_ratio * e0, e0, cfg.side_ratio * e0 * cfg.imbalance)
    phase_in = (np.pi, 0.0, 0.0)            # phi- = phi0 + pi, phi+ = phi0   (S10)
    diff = (-1.0, 0.0, 1.0)                 # S21
    out = []
    for df, a, p, d in zip(cfg.tones, amps_in, phase_in, diff):
        s = scattering(cfg.carrier_detuning + df - shift, cfg.kappa, cfg.coupling)
        out.append(a * s * np.exp(1j * (p + alpha + beta * d)))
    return tuple(out)


def timing_errors(cfg: PDHConfig, dt):
    """(alpha, beta) from a time delay / path-length change dt: alpha = w0 dt, beta = w_m dt (S2.4)."""
    return 2 * np.pi * cfg.f0 * dt, 2 * np.pi * cfg.f_m * dt


def pdh_error_signal(v_minus, v0, v_plus):
    """eps = B+ + B- = v0 conj(v+) + v- conj(v0)   (S16-S17, S24-S25).  Returns eps_I + i eps_Q."""
    return v0 * np.conj(v_plus) + v_minus * np.conj(v0)


def scissors_phase(v_minus, v0, v_plus):
    """Sigma = 2 phi0 - phi- - phi+ (mod 2 pi), computed without extracting phases individually."""
    return np.angle(v0 * v0 * np.conj(v_minus) * np.conj(v_plus))


def differential_phase_two_tone(v_minus, v0):
    """phi0 - phi- : the two-tone (carrier + lower sideband) quantity of the paper's Fig. 2(c)."""
    return np.angle(v0 * np.conj(v_minus))


def scissors_quadrature(v_minus, v0, v_plus):
    """S_Q = E- E+ E0^2 sin(Sigma) = Im(v0^2 conj(v-) conj(v+)).

    The "scissors phase 2.0" on the talk slide ("easy to compute: +/-, x of heterodyne components;
    never directly find Sigma"). The paper behind it (arXiv:2608.21512) was read only as an abstract,
    so this follows the slide's formula, not that paper's derivation.
    """
    return np.imag(v0 * v0 * np.conj(v_minus) * np.conj(v_plus))


def noisy_tones(cfg: PDHConfig, qubit_state, alpha, beta, rng):
    """Single-shot digitised tones with per-shot alpha, beta arrays and heterodyne noise."""
    alpha = np.asarray(alpha, float)
    beta = np.broadcast_to(np.asarray(beta, float), alpha.shape)
    vs = tone_fields(cfg, qubit_state, alpha, beta)  # works elementwise on arrays
    return [v + cfg.noise * (rng.standard_normal(v.shape) + 1j * rng.standard_normal(v.shape)) for v in vs]


def _midpoint_error(g, e):
    """Assignment error of the best 1-D threshold at the midpoint of the two means."""
    mg, me = g.mean(), e.mean()
    thr, sgn = 0.5 * (mg + me), np.sign(me - mg) or 1.0
    return 0.5 * (np.mean(sgn * (g - thr) > 0) + np.mean(sgn * (e - thr) < 0))


def _project_2d(zg, ze):
    """Project complex points onto the axis joining the two centroids (the paper's post-processing)."""
    axis = ze.mean() - zg.mean()
    if abs(axis) < 1e-12:
        axis = 1.0 + 0j
    u = axis / abs(axis)
    return (zg * np.conj(u)).real, (ze * np.conj(u)).real


def _circular_1d(pg, pe):
    ref = np.angle(np.mean(np.exp(1j * np.concatenate([pg, pe]))))
    wrap = lambda x: np.angle(np.exp(1j * (x - ref)))
    return wrap(pg), wrap(pe)


def simulate_readout(cfg: PDHConfig, n_shots=20000, alpha_mode="free", beta_max=0.0, seed=1):
    """Single-shot assignment error of three readouts under phase errors.

    alpha_mode: "locked" (alpha = 0) or "free" (alpha uniform on [0, 2pi): free-running generators,
    paper Fig. 3a).  beta ~ U(-beta_max, beta_max) per shot (timing errors, paper Fig. 3b).
    Returns dict with error rates and the per-shot scalars used.
    """
    rng = np.random.default_rng(seed)
    alpha = np.zeros(n_shots) if alpha_mode == "locked" else rng.uniform(0, 2 * np.pi, n_shots)
    beta = rng.uniform(-beta_max, beta_max, n_shots) if beta_max > 0 else np.zeros(n_shots)
    out = {}
    tones = {s: noisy_tones(cfg, s, alpha, beta, rng) for s in ("g", "e")}
    het = {s: tones[s][1] for s in tones}                               # carrier IQ only
    pdh = {s: pdh_error_signal(*tones[s]) for s in tones}
    sig = {s: scissors_phase(*tones[s]) for s in tones}
    out["heterodyne"] = _midpoint_error(*_project_2d(het["g"], het["e"]))
    out["pdh"] = _midpoint_error(*_project_2d(pdh["g"], pdh["e"]))
    out["scissors"] = _midpoint_error(*_circular_1d(sig["g"], sig["e"]))
    out["samples"] = {"heterodyne": het, "pdh": pdh, "scissors": sig}
    return out


def synthetic_pdh_snr(cfg: PDHConfig, n_shots=40000, seed=2):
    """Separation / noise of the reconstructed eps_Q for the two states, at zero phase error.

    Paper S5: reconstruction happens AFTER heterodyne detection, so SNR cannot beat that of the
    carrier alone no matter how strong the sidebands are.
    """
    rng = np.random.default_rng(seed)
    z = np.zeros(n_shots)
    snr = {}
    q = {}
    for s in ("g", "e"):
        t = noisy_tones(cfg, s, z, z, rng)
        q[s] = pdh_error_signal(*t).imag
    snr["pdh"] = abs(q["e"].mean() - q["g"].mean()) / np.sqrt(0.5 * (q["g"].var() + q["e"].var()))
    c = {s: noisy_tones(cfg, s, z, z, rng)[1] for s in ("g", "e")}
    pg, pe = _project_2d(c["g"], c["e"])
    snr["heterodyne"] = abs(pe.mean() - pg.mean()) / np.sqrt(0.5 * (pg.var() + pe.var()))
    return snr


# ------------------------------------------------------------------ extension (NOT in the paper)


def tone_phase_noise_var(amp, r, misalign=0.0, loss=0.0, detection="heterodyne"):
    """Variance of the phase estimate of one tone whose phase quadrature is squeezed.

    NOT FROM THE PAPER.  Units: vacuum variance 1/2 per quadrature, mean-field amplitude `amp`.
    The tone is squeezed along the quadrature orthogonal to its own mean field (so the squeezing
    angle is referenced to the tone, not to a lab LO), misaligned by `misalign` rad.
    * homodyne:   phase-quadrature variance only.
    * heterodyne: both quadratures recorded simultaneously -> every recorded quadrature carries
      an extra vacuum variance 1/2 (50:50 split with vacuum), the paper's detection scheme.
    Phase variance = quadrature variance / amp^2 for small phase.
    """
    eta = np.exp(-loss)
    vs = eta * np.exp(-2 * r) * 0.5 + (1 - eta) * 0.5
    va = eta * np.exp(2 * r) * 0.5 + (1 - eta) * 0.5
    v = vs * np.cos(misalign) ** 2 + va * np.sin(misalign) ** 2
    if detection == "heterodyne":
        v = v + 0.5
    elif detection != "homodyne":
        raise ValueError(detection)
    return v / amp**2


def squeezing_gain(r, misalign=0.0, loss=0.0, detection="heterodyne"):
    """Phase-noise variance of a coherent tone divided by that of a squeezed tone (same detection)."""
    return tone_phase_noise_var(1.0, 0.0, 0.0, 0.0, detection) / tone_phase_noise_var(1.0, r, misalign, loss, detection)


# ------------------------------------------------------------------ systematic-error table

OBSERVABLES = ("Heterodyne carrier phase", "PDH error signal", "Scissors phase", "Scissors quadrature")
ERRORS = ("Global phase", "Modulation phase", "Sideband imbalance", "Path length")


def _apply_error(cfg: PDHConfig, v, error: str, strength: float, imbalance: float):
    vm, v0, vp = v
    if error == "Global phase":
        ph = np.exp(1j * strength)
        return vm * ph, v0 * ph, vp * ph
    if error == "Modulation phase":          # differential mode: opposite phases on the sidebands (S21)
        return vm * np.exp(-1j * strength), v0, vp * np.exp(1j * strength)
    if error == "Sideband imbalance":        # lower sideband amplitude scaled
        return vm * imbalance, v0, vp
    if error == "Path length":               # phase proportional to tone frequency (S2.4)
        f = cfg.f_m / cfg.f0
        return (vm * np.exp(1j * strength * (1 - f)), v0 * np.exp(1j * strength), vp * np.exp(1j * strength * (1 + f)))
    raise ValueError(error)


def _observable(name: str, v):
    vm, v0, vp = v
    if name == "Heterodyne carrier phase":
        return v0, "angle"
    if name == "PDH error signal":
        return pdh_error_signal(vm, v0, vp), "vector"
    if name == "Scissors phase":
        return v0 * v0 * np.conj(vm) * np.conj(vp), "angle"
    if name == "Scissors quadrature":
        return complex(scissors_quadrature(vm, v0, vp)), "vector"
    raise ValueError(name)


def systematic_error_table(cfg: PDHConfig = PDHConfig(), qubit_state="e", strength=0.9, imbalance=0.6):
    """Which observables survive which systematic errors, derived from the model.

    Labels: "immune", "mostly immune" (change < 1% of the error strength), "scale only" (direction/sign
    kept, magnitude changed), "affected", and "n/a" (heterodyne carrier phase does not involve the sidebands).
    Compare with the "Systematic Error Syndromes" table on the Kollár talk slide; the slide's last row
    (scissors phase 2.0) was hidden by the video subtitle, so that row here is model-derived only.
    """
    base_v = tone_fields(cfg, qubit_state)
    out = {}
    for obs in OBSERVABLES:
        base, kind = _observable(obs, base_v)
        row = {}
        for err in ERRORS:
            if obs == "Heterodyne carrier phase" and err in ("Modulation phase", "Sideband imbalance"):
                row[err] = "n/a"
                continue
            new, _ = _observable(obs, _apply_error(cfg, base_v, err, strength, imbalance))
            ang = abs(np.angle(new / base)) if abs(new) > 0 else np.pi
            mag = abs(abs(new) - abs(base)) / abs(base)
            if ang < 1e-9 and (kind == "angle" or mag < 1e-9):
                row[err] = "immune"
            elif ang < 1e-9:
                row[err] = "scale only"
            elif ang / strength < 0.01:
                row[err] = "mostly immune"
            else:
                row[err] = "affected"
        out[obs] = row
    return out
