"""Frequency-domain forced Helmholtz solver (2D, nondimensional) for a panel in a rigid-walled duct.

Equation (acoustic mapping of the bsp scalar problem, K = 1 nondimensional):
    -div( c grad p ) - omega^2 m p = f,   c = 1/rho (design field), m = 1/(1 - i eta) inside the panel, 1 outside.
Time convention exp(-i omega t). Constant-eta (hysteretic) loss enters as a complex bulk modulus K* = K (1 - i eta).

Geometry (x = propagation direction, y = duct height Ly = Ny*h, rigid/Neumann top and bottom):
    [PML][lead-in][panel (design c, Lx != Ly)][lead-out][PML]       source: line (y-uniform) source in the lead-in.
Cell-centred finite volumes, harmonic-mean face coefficient (same as bsp.fv), second-order accurate for interfaces
that coincide with cell faces.

Absorbing layer: complex-coordinate PML in x, stretch s(x) = 1 + (alpha_max-1) xi^2 + i sigma0 xi^2/omega (xi = depth 0..1;
the real part damps evanescent modes),
    -d/dx( (c/s) dp/dx ) - s d/dy( c dp/dy ) - omega^2 m s p = s f     (symmetric, complex).
The far end of each PML is a hard wall (p = 0). The PML is verified by a reflection-coefficient test
(tests/test_reflection.py and `python -m acoustic.cli verify`).

Transmission is measured by the conserved time-averaged power flux F = sum_y Im( conj(p) c dp/dx ) through a cross
section in the lead-out, normalised by the same flux of a lossless uniform reference run (so the discrete source
normalisation and dispersion cancel): T = F_right / F_right_ref, TL = -10 log10 T. Higher modes (cutoff omega = n pi/Ly)
are included automatically because the flux integrates over the whole cross section.
"""
from dataclasses import dataclass

import numpy as np
from scipy.linalg import solve_banded

from .tm1d import loss_mass

SIGMA0_DEFAULT = 40.0
ALPHA_MAX_DEFAULT = 6.0   # real stretch at the PML end: damps evanescent (below-cutoff) modes that a pure imaginary stretch does not


@dataclass
class Geometry:
    h: float
    Ny: int
    n_panel: int
    n_lead: int
    n_pml: int
    source_offset: int      # source column = n_pml + source_offset
    sigma0: float = SIGMA0_DEFAULT
    alpha_max: float = ALPHA_MAX_DEFAULT      # real part of the stretch at the far end of the PML (1 = pure imaginary stretch)

    @property
    def Nxt(self):
        return self.n_panel + 2 * (self.n_lead + self.n_pml)

    @property
    def i_panel0(self):
        return self.n_pml + self.n_lead

    @property
    def i_source(self):
        return self.n_pml + self.source_offset

    @property
    def i_mon_left(self):       # face between columns i and i+1: monitor between source and panel
        return self.i_panel0 - 2

    @property
    def i_mon_right(self):
        return self.i_panel0 + self.n_panel + 1

    @property
    def Ly(self):
        return self.Ny * self.h

    @property
    def Lx_panel(self):
        return self.n_panel * self.h

    def x_cells(self):
        return (np.arange(self.Nxt) + 0.5) * self.h


def make_geometry(h, Ny, n_panel, lead=0.5, pml=0.5, source_from_pml=0.15, sigma0=SIGMA0_DEFAULT, alpha_max=ALPHA_MAX_DEFAULT):
    n_lead = max(4, int(round(lead / h)))
    n_pml = max(6, int(round(pml / h)))
    off = max(2, int(round(source_from_pml / h)))
    assert off < n_lead - 3
    return Geometry(h=float(h), Ny=int(Ny), n_panel=int(n_panel), n_lead=n_lead, n_pml=n_pml, source_offset=off,
                    sigma0=float(sigma0), alpha_max=float(alpha_max))


def _xi(x, geo):
    """Normalised depth into the PML, in [0, 1] (0 outside the absorbing layers)."""
    X = geo.Nxt * geo.h
    d = geo.n_pml * geo.h
    s = np.zeros_like(x)
    left = x < d
    right = x > X - d
    s[left] = (d - x[left]) / d
    s[right] = (x[right] - (X - d)) / d
    return s


def stretch(x, geo, omega):
    """Complex stretch s(x) = 1 + (alpha_max - 1) xi^2 + i sigma0 xi^2 / omega (quadratic profiles)."""
    xi2 = _xi(x, geo) ** 2
    return 1.0 + (geo.alpha_max - 1.0) * xi2 + 1j * geo.sigma0 * xi2 / omega


def full_c(c_panel, geo):
    """(Nxt, Ny) coefficient array: 1 outside the panel, design c inside. c_panel has shape (Ny, n_panel) (bsp layout)."""
    c_panel = np.asarray(c_panel, float)
    if c_panel.shape != (geo.Ny, geo.n_panel):
        raise ValueError(f"c_panel shape {c_panel.shape} != {(geo.Ny, geo.n_panel)}")
    if not np.all(c_panel > 0):
        raise ValueError("c must be strictly positive")
    C = np.ones((geo.Nxt, geo.Ny))
    C[geo.i_panel0:geo.i_panel0 + geo.n_panel, :] = c_panel.T
    return C


def _harm(a, b):
    return 2.0 * a * b / (a + b)


def solve(C, geo, omega, eta=0.0, source_mode=0, source_col=None, m_extra=None):
    """Solve one frequency. C: (Nxt, Ny) real coefficient. Returns p of shape (Nxt, Ny) (complex).
    source_mode n: y-profile cos(n pi y / Ly) of the line source (n = 0 plane wave)."""
    Nxt, Ny, h = geo.Nxt, geo.Ny, geo.h
    n = Nxt * Ny
    xc = geo.x_cells()
    xf = np.arange(1, Nxt) * h
    s_c = stretch(xc, geo, omega)
    s_f = stretch(xf, geo, omega)
    m = np.ones((Nxt, Ny), complex)
    if eta != 0.0:
        m[geo.i_panel0:geo.i_panel0 + geo.n_panel, :] = loss_mass(eta)
    if m_extra is not None:
        m = m * m_extra
    ax = _harm(C[:-1, :], C[1:, :]) / s_f[:, None] / h ** 2          # coupling between columns i, i+1: (Nxt-1, Ny)
    by = _harm(C[:, :-1], C[:, 1:]) * s_c[:, None] / h ** 2          # coupling between rows j, j+1: (Nxt, Ny-1)
    diag = np.zeros((Nxt, Ny), complex)
    diag[:-1, :] += ax
    diag[1:, :] += ax
    diag[:, :-1] += by
    diag[:, 1:] += by
    diag[0, :] += C[0, :] / s_f[0] / h ** 2 * 1.0    # hard wall (p=0) one cell beyond the PML end
    diag[-1, :] += C[-1, :] / s_f[-1] / h ** 2
    diag -= omega ** 2 * m * s_c[:, None]
    # banded storage, unknown index r = i*Ny + j, bandwidth Ny
    u = l = Ny
    ab = np.zeros((l + u + 1, n), complex)
    ab[u, :] = diag.ravel()
    # y coupling (offset +-1): entries between (i,j),(i,j+1) -> r, r+1, valid for j < Ny-1
    if Ny > 1:
        yv = np.zeros((Nxt, Ny), complex)
        yv[:, :-1] = -by
        yv = yv.ravel()                      # yv[r] = A[r, r+1] = A[r+1, r]
        ab[u - 1, 1:] = yv[:-1]
        ab[u + 1, :-1] = yv[:-1]
    xv = (-ax).ravel()                       # A[r, r+Ny] for r in first (Nxt-1)*Ny
    ab[u - Ny, Ny:] = xv
    ab[u + Ny, :-Ny] = xv
    f = np.zeros((Nxt, Ny), complex)
    ic = geo.i_source if source_col is None else source_col
    y = (np.arange(Ny) + 0.5) * h
    f[ic, :] = np.cos(source_mode * np.pi * y / geo.Ly) / h * s_c[ic]
    p = solve_banded((l, u), ab, f.ravel()).reshape(Nxt, Ny)
    return p


def face_flux(p, C, face):
    """Power flux sum_y Im(conj(p_i) a (p_{i+1} - p_i)) through the face between columns `face` and `face+1`
    (valid in unstretched regions; conserved in the discrete sense)."""
    a = _harm(C[face, :], C[face + 1, :])
    return float(np.sum(np.imag(np.conj(p[face, :]) * a * (p[face + 1, :] - p[face, :]))))


def face_flux_prop(p, geo, omega, face):
    """Flux carried by PROPAGATING duct modes only (omega^2 > mu_n) through the face between columns face, face+1 in a
    c = 1 region. The total flux (face_flux) is exactly conserved but also contains cross terms of the evanescent
    modes with their (spurious, exponentially small) reflection from the far end of the domain; those carry no power
    and are dropped here, which matters where the transmitted power is tiny. Equals face_flux when no evanescent
    mode is excited."""
    Ny, h = geo.Ny, geo.h
    y = (np.arange(Ny) + 0.5) * h
    tot = 0.0
    for n in range(Ny):
        mu = 2.0 / h ** 2 * (1.0 - np.cos(n * np.pi * h / geo.Ly))
        if omega ** 2 <= mu:
            break
        prof = np.cos(n * np.pi * y / geo.Ly)
        nn = prof @ prof
        a0 = (p[face, :] @ prof) / nn
        a1 = (p[face + 1, :] @ prof) / nn
        tot += nn * np.imag(np.conj(a0) * (a1 - a0))
    return float(tot)


def dissipated_power(p, geo, omega, eta):
    """omega^2 Im(m) * integral |p|^2 dA over the panel (same units as face_flux): F_left - F_right must equal this."""
    if eta == 0.0:
        return 0.0
    mi = float(np.imag(loss_mass(eta)))
    blk = p[geo.i_panel0:geo.i_panel0 + geo.n_panel, :]
    return float(omega ** 2 * mi * geo.h ** 2 * np.sum(np.abs(blk) ** 2))


class ForcedProblem:
    """Convenience wrapper: reference flux cache + spectra. One instance per geometry and frequency list."""

    def __init__(self, geo, omegas):
        self.geo = geo
        self.omegas = np.asarray(omegas, float)
        C0 = np.ones((geo.Nxt, geo.Ny))
        self.Cref = C0
        self.F_ref = np.array([face_flux_prop(solve(C0, geo, w), geo, w, geo.i_mon_right) for w in self.omegas])

    def spectrum(self, c_panel, eta=0.0, with_profile=True):
        geo = self.geo
        C = full_c(c_panel, geo)
        T = np.empty(len(self.omegas))
        Rnet = np.empty(len(self.omegas))
        gam = np.full(len(self.omegas), np.nan)
        xp = (np.arange(geo.n_panel) + 0.5) * geo.h
        for k, w in enumerate(self.omegas):
            p = solve(C, geo, w, eta)
            T[k] = face_flux_prop(p, geo, w, geo.i_mon_right) / self.F_ref[k]
            Rnet[k] = face_flux_prop(p, geo, w, geo.i_mon_left) / self.F_ref[k]   # net forward flux = 1 - R_power
            if with_profile:
                amp = np.sqrt(np.mean(np.abs(p[geo.i_panel0:geo.i_panel0 + geo.n_panel, :]) ** 2, axis=1))
                slope = np.polyfit(xp, np.log(amp), 1)[0]
                gam[k] = -slope
        return dict(T=T, TL=-10 * np.log10(np.maximum(T, 1e-12)), net_left=Rnet, gamma=gam)


def discrete_kx(omega, mode, geo):
    """Discrete axial wavenumber (possibly complex/evanescent) of duct mode n for the FV scheme:
    cos(kx h) = 1 - h^2 (omega^2 - mu_n)/2, mu_n = (2/h^2)(1 - cos(n pi h/Ly))."""
    mu = 2.0 / geo.h ** 2 * (1.0 - np.cos(mode * np.pi * geo.h / geo.Ly))
    arg = 1.0 - geo.h ** 2 * (omega ** 2 - mu) / 2.0
    return np.arccos(complex(arg)) / geo.h


def pml_reflection(h=1.0 / 32, Ny=32, omega=5.0, mode=0, side="right", sigma0=SIGMA0_DEFAULT, n_panel=8,
                   lead=0.5, pml=0.5, alpha_max=ALPHA_MAX_DEFAULT):
    """Power reflection coefficient of a PML, measured in a uniform lossless duct (c = 1, no panel contrast).
    A y-profile cos(n pi y/Ly) line source is placed in the lead region next to the tested PML ('right': source in
    the left lead radiating right, 'left': source in the right lead radiating left). The axial profile of the
    mode-n projection is fitted to a e^{i kx x} + b e^{-i kx x} with the discrete wavenumber; R = |reflected/outgoing|^2.
    Returns (R, kx) ; mode must be propagating (omega > n pi/Ly)."""
    geo = make_geometry(h, Ny, n_panel, lead=lead, pml=pml, sigma0=sigma0, alpha_max=alpha_max)
    C = np.ones((geo.Nxt, geo.Ny))
    kx = discrete_kx(omega, mode, geo)
    if abs(kx.imag) > 1e-9:
        raise ValueError("mode is evanescent at this frequency")
    kx = kx.real
    if side == "right":
        ic = geo.i_source
        lo, hi = ic + 3, geo.Nxt - geo.n_pml - 1
        sgn = 1.0
    else:
        ic = geo.Nxt - 1 - geo.i_source
        lo, hi = geo.n_pml, ic - 3
        sgn = -1.0
    p = solve(C, geo, omega, 0.0, source_mode=mode, source_col=ic)
    y = (np.arange(geo.Ny) + 0.5) * geo.h
    prof = np.cos(mode * np.pi * y / geo.Ly)
    a = p @ prof / (prof @ prof)                    # mode amplitude vs column
    x = geo.x_cells()[lo:hi + 1]
    Bmat = np.stack([np.exp(1j * sgn * kx * x), np.exp(-1j * sgn * kx * x)], axis=1)   # outgoing, reflected
    coef, *_ = np.linalg.lstsq(Bmat, a[lo:hi + 1], rcond=None)
    return float(abs(coef[1] / coef[0]) ** 2), float(kx)


def evanescent_return(h=1.0 / 32, Ny=32, omega=6.0, mode=2, side="right", sigma0=SIGMA0_DEFAULT, n_panel=8, lead=0.5, pml=0.5,
                      alpha_max=ALPHA_MAX_DEFAULT):
    """Below cutoff (omega^2 < mu_n) the mode decays like exp(-kappa x); the finite domain end returns a growing component.
    Fits a(x) = A e^{-kappa x'} + B e^{+kappa x'} (x' = distance from the source) and returns |B e^{kappa X}/(A e^{-kappa X})|
    at X = distance source -> start of the absorbing layer: the relative size of the spurious returning field there."""
    geo = make_geometry(h, Ny, n_panel, lead=lead, pml=pml, sigma0=sigma0, alpha_max=alpha_max)
    C = np.ones((geo.Nxt, geo.Ny))
    kx = discrete_kx(omega, mode, geo)
    kap = abs(kx.imag)
    if kap < 1e-9:
        raise ValueError("mode propagates")
    ic = geo.i_source if side == "right" else geo.Nxt - 1 - geo.i_source
    p = solve(C, geo, omega, 0.0, source_mode=mode, source_col=ic)
    y = (np.arange(geo.Ny) + 0.5) * geo.h
    prof = np.cos(mode * np.pi * y / geo.Ly)
    a = p @ prof / (prof @ prof)
    if side == "right":
        lo, hi = ic + 2, geo.Nxt - geo.n_pml - 1
        x = geo.x_cells()[lo:hi + 1] - geo.x_cells()[ic]
    else:
        lo, hi = geo.n_pml, ic - 2
        x = geo.x_cells()[ic] - geo.x_cells()[lo:hi + 1]
    Bm = np.stack([np.exp(-kap * x), np.exp(kap * x)], axis=1)
    coef, *_ = np.linalg.lstsq(Bm, a[lo:hi + 1], rcond=None)
    X = x.max()
    return float(abs(coef[1] * np.exp(kap * X)) / abs(coef[0] * np.exp(-kap * X))), float(kap)
