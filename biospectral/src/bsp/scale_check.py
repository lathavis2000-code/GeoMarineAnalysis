"""Scale check: eigenvalue -> Hz, damping, band labels. SI units. Pass criterion: table exists and is dimensionally verified,
not any particular outcome. RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED.
"""
import numpy as np

from . import fv, spectral
from .grid import Grid
from .params import PARAMS

BANDS = [("below 0.1 Hz", 0.0, 0.1), ("in 0.1-100 Hz", 0.1, 100.0), ("100 Hz-80 kHz", 100.0, 8e4),
         ("in 80 kHz-0.67 MHz", 8e4, 6.7e5), ("above 0.67 MHz", 6.7e5, np.inf)]


def band_label(f):
    for name, lo, hi in BANDS:
        if lo <= f < hi:
            return name
    return BANDS[-1][0]


def freq_hz(lam, G_Pa, rho, L_m, scheme="si"):
    """scheme 'si': lam in s^-2 -> f = sqrt(lam)/(2 pi).
    scheme 'nondim': lam = lam_hat c_ref/L^2 with c_ref = G/rho -> f = sqrt(lam_hat G/rho)/(2 pi L)."""
    lam = np.asarray(lam, float)
    if scheme == "si":
        return np.sqrt(lam) / (2 * np.pi)
    if scheme == "nondim":
        return np.sqrt(lam * G_Pa / rho) / (2 * np.pi * L_m)
    raise ValueError(scheme)


def f11_square(G_Pa, rho, L_m):
    return np.sqrt(G_Pa / rho) / (np.sqrt(2.0) * L_m)


def f11_rect(G_Pa, rho, Lx, Ly):
    return 0.5 * np.sqrt(G_Pa / rho) * np.sqrt(1 / Lx ** 2 + 1 / Ly ** 2)


def numeric_f11_check(G_Pa=1e4, rho=1000.0, L_m=1e-3, N=128, aspect=1.0):
    """Numeric lowest eigenvalue of K[G/rho] (SI grid) vs analytic. Returns (f_num, f_ana, rel_err)."""
    grid = Grid(N, L_m, Nx=int(round(aspect * N)))
    c = np.full((grid.Ny, grid.Nx), G_Pa / rho)
    lam, _, _ = spectral.eigen_solve(c, grid, fv.DIRICHLET, k=4)
    fn = float(freq_hz(lam[0], G_Pa, rho, L_m, "si"))
    fa = float(f11_rect(G_Pa, rho, grid.Lx, grid.Ly))
    return fn, fa, abs(fn - fa) / fa


def regime_map(G_range=(1e3, 1e4, 1e5), L_range=(1e-4, 1e-3, 1e-2, 1e-1), rho=None, eta=None, tan_delta=None,
               k_perm=None, mu=None, aspect=1.0):
    """Regime table for the lowest Dirichlet mode of a (aspect x 1) L x L-scale gel. Arrays shape (nG, nL).
    Damping: Kelvin-Voigt zeta = omega eta/(2G) (eta frequency independent: overstates damping at high f) and
    constant loss tangent zeta = tan_delta/2. Poroelastic: tau_p = L^2 mu/(k G); f*tau_p >> 1: fluid cannot redistribute within a cycle (undrained limit); << 1: drained. Indicator only (the model has no fluid phase)."""
    ps = PARAMS
    rho = ps.get("rho_kg_m3") if rho is None else rho
    eta = ps.get("eta_hydrogel_Pa_s") if eta is None else eta
    tan_delta = ps.get("tan_delta") if tan_delta is None else tan_delta
    k_perm = ps.get("k_perm_m2") if k_perm is None else k_perm
    mu = ps.get("mu_fluid_Pa_s") if mu is None else mu
    G = np.asarray(G_range, float)[:, None] * np.ones((1, len(L_range)))
    L = np.ones((len(G_range), 1)) * np.asarray(L_range, float)[None, :]
    if aspect == 1.0:
        f = f11_square(G, rho, L)
    else:
        f = f11_rect(G, rho, aspect * L, L)
    omega = 2 * np.pi * f
    zeta_kv = omega * eta / (2 * G)
    zeta_tan = tan_delta / 2 * np.ones_like(f)
    tau_p = L ** 2 * mu / (k_perm * G)
    labels = np.vectorize(band_label)(f)
    poro = np.where(f * tau_p > 1.0, "undrained", "drained")
    return dict(G_Pa=G, L_m=L, f11_Hz=f, band=labels, zeta_kv=zeta_kv, Q_kv=1 / (2 * zeta_kv),
                overdamped_kv=zeta_kv >= 1.0, zeta_tan=zeta_tan, Q_tan=1 / (2 * zeta_tan),
                overdamped_tan=zeta_tan >= 1.0, tau_p_s=tau_p, f_tau_p=f * tau_p, poroelastic=poro,
                params=dict(rho=rho, eta=eta, tan_delta=tan_delta, k_perm=k_perm, mu=mu),
                n_unverified=ps.n_unverified())


def required_L(G_Pa, rho, f_Hz):
    """Square-gel size for lowest Dirichlet mode at f: L = c_s/(sqrt2 f)."""
    return np.sqrt(G_Pa / rho) / (np.sqrt(2.0) * f_Hz)


def required_length_table(rho=None):
    rho = PARAMS.get("rho_kg_m3") if rho is None else rho
    rows = []
    for G in (1e3, 1e4, 1e5):
        rows.append(dict(G_Pa=G, L_for_0p1Hz_m=float(required_L(G, rho, 0.1)), L_for_100Hz_m=float(required_L(G, rho, 100.0)),
                         L_for_80kHz_m=float(required_L(G, rho, 8e4)), L_for_0p67MHz_m=float(required_L(G, rho, 6.7e5))))
    return rows


def eta_sensitivity(G_Pa=1e4, L_m=1e-3, rho=None):
    """zeta of the (G, L) gel for the low / nominal / high viscosity (unverified)."""
    ps = PARAMS
    rho = ps.get("rho_kg_m3") if rho is None else rho
    f = f11_square(G_Pa, rho, L_m)
    lo, hi = ps.range("eta_hydrogel_Pa_s")
    nom = ps.get("eta_hydrogel_Pa_s")
    return {k: dict(eta=e, zeta=2 * np.pi * f * e / (2 * G_Pa)) for k, e in (("low", lo), ("nominal", nom), ("high", hi))}
