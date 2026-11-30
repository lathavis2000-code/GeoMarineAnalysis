"""Analytic 1D layered-slab transfer matrix (reference for the forced solver).

Equation per layer: c p'' + omega^2 m p = 0, time convention exp(-i omega t). c = 1/rho (real),
m = K_ref/K* = 1/(1 - i eta) for a constant-eta complex bulk modulus K* = K (1 - i eta); outside the slab c = m = 1.
State vector (p, q = c p'); layer matrix [[cos kd, sin kd/(c k)], [-c k sin kd, cos kd]], k = omega sqrt(m/c).
"""
import numpy as np


def loss_mass(eta):
    """Complex mass-term factor m = 1/(1 - i eta) (K* = K (1 - i eta), e^{-i omega t})."""
    return 1.0 / (1.0 - 1j * eta)


def slab_RT(omega, layers):
    """layers: list of (c, m, d). Incident unit plane wave from the left in a c = m = 1 medium.
    Returns complex (R, T); power transmission = |T|^2 (outer media identical)."""
    M = np.eye(2, dtype=complex)
    for c, m, d in layers:
        k = omega * np.sqrt(complex(m) / c)
        ck = c * k
        L = np.array([[np.cos(k * d), np.sin(k * d) / ck], [-ck * np.sin(k * d), np.cos(k * d)]], dtype=complex)
        M = L @ M
    k0 = omega
    # p_L = 1 + R, q_L = i k0 (1 - R); p_R = T, q_R = i k0 T ; (p_R, q_R) = M (p_L, q_L)
    # unknowns R, T:  T = M00 (1+R) + M01 i k0 (1-R) ; i k0 T = M10 (1+R) + M11 i k0 (1-R)
    A = np.array([[M[0, 0] - 1j * k0 * M[0, 1], -1.0],
                  [M[1, 0] - 1j * k0 * M[1, 1], -1j * k0]], dtype=complex)
    b = -np.array([M[0, 0] + 1j * k0 * M[0, 1], M[1, 0] + 1j * k0 * M[1, 1]], dtype=complex)
    R, T = np.linalg.solve(A, b)
    return R, T


def slab_TL(omegas, layers_fn):
    """TL(omega) = -10 log10 |T|^2 for layers_fn(omega) -> layer list (allows omega-dependent data)."""
    return np.array([-10.0 * np.log10(abs(slab_RT(w, layers_fn(w))[1]) ** 2) for w in omegas])
