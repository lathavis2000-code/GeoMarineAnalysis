"""Unit constants and converters. All conversions live here only."""
UM = 1e-6            # m per um
KPA = 1e3            # Pa per kPa
KT_298 = 4.11e-21    # J, kT at 298 K
MU_WATER = 0.89e-3   # Pa s at 298 K


def um_to_m(x):
    return x * UM


def m_to_um(x):
    return x / UM


def kpa_to_pa(x):
    return x * KPA


def pa_to_kpa(x):
    return x / KPA


def um2s_to_m2s(D):
    return D * 1e-12


def stokes_einstein_um2_s(r_nm, mu=MU_WATER, kT=KT_298):
    """Stokes-Einstein free diffusion coefficient in um^2/s for hydrodynamic radius r_nm."""
    import numpy as np
    D = kT / (6.0 * np.pi * mu * (np.asarray(r_nm) * 1e-9))
    return D * 1e12
