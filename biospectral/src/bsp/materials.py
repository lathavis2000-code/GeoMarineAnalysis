"""Design variable s in [0,1] -> pore size, porosity, mesh size, effective diffusivity, binding.

Units: um, s (nm for mesh and solute radius). All constants unverified (see params).
Hindrance length r_h = 0.5*min(p(s)*1e3 nm, xi(s) nm): pore size p enters transport only if p < xi
(design R5: for micron pores Renkin hindrance is ~1, the gel mesh xi dominates). Renkin constants unverified.
"""
import numpy as np

from .params import MaterialParams, SoluteParams, EnzymeParams, PARAMS, check_cap

LAM_MAX = 0.95


def renkin(l):
    """Renkin partition/hindrance H(l), l = r_solute/r_pore (clipped at LAM_MAX by caller)."""
    l = np.asarray(l, float)
    return (1 - l) ** 2 * (1 - 2.104 * l + 2.09 * l ** 3 - 0.95 * l ** 5)


def drenkin(l):
    l = np.asarray(l, float)
    poly = 1 - 2.104 * l + 2.09 * l ** 3 - 0.95 * l ** 5
    dpoly = -2.104 + 6.27 * l ** 2 - 4.75 * l ** 4
    return -2 * (1 - l) * poly + (1 - l) ** 2 * dpoly


def _mat(mat):
    return mat if mat is not None else MaterialParams.from_params()


def pore_size(s, mat=None):
    """Limiting constriction size p(s) in um, pore_min <= p <= pore_cap for any s (clipped to [0,1])."""
    mat = _mat(mat)
    # defence in depth (D1/D3): re-validate the hard rule at the point of use, in case the frozen dataclass
    # was bypassed (e.g. object.__setattr__).
    check_cap(mat.pore_cap_um, mat.d_squeeze_um, mat.margin_um)
    s = np.clip(np.asarray(s, float), 0.0, 1.0)
    p = mat.pore_min_um + s * (mat.pore_cap_um - mat.pore_min_um)
    assert np.all(p <= mat.d_squeeze_um - mat.margin_um + 1e-12)
    assert np.all(p <= mat.pore_cap_um + 1e-12) and np.all(p >= mat.pore_min_um - 1e-12)
    return p


def porosity(s, mat=None):
    mat = _mat(mat)
    s = np.clip(np.asarray(s, float), 0.0, 1.0)
    return mat.eps_min + s * (mat.eps_max - mat.eps_min)


def mesh_size_nm(s, mat=None):
    mat = _mat(mat)
    s = np.clip(np.asarray(s, float), 0.0, 1.0)
    return mat.xi_lo_nm + s * (mat.xi_hi_nm - mat.xi_lo_nm)


def _core(p_um, xi_nm, eps, mat, solute, enz, with_deriv=False, dp=None, dxi=None, deps=None):
    r_h = 0.5 * np.minimum(p_um * 1e3, xi_nm)
    l_raw = solute.r_nm / r_h
    l = np.minimum(l_raw, LAM_MAX)
    H = renkin(l)
    b = mat.bruggeman_exp
    D = solute.D_free_um2_s * eps ** b * H
    cap = eps * (1.0 + enz.K_bind)
    loss = eps * enz.k_decay_s * (1.0 + enz.theta_b * enz.K_bind)
    out = dict(D=D, cap=cap, loss=loss, H=H, r_h=r_h, lam=l_raw, eps=eps)
    if with_deriv:
        use_p = (p_um * 1e3 < xi_nm)
        dr_h = 0.5 * np.where(use_p, dp * 1e3, dxi)
        unclipped = l_raw < LAM_MAX
        dl = np.where(unclipped, -solute.r_nm / r_h ** 2 * dr_h, 0.0)
        out["dD_ds"] = solute.D_free_um2_s * (b * eps ** (b - 1) * deps * H + eps ** b * drenkin(l) * dl)
        out["dcap_ds"] = deps * (1.0 + enz.K_bind) * np.ones_like(eps)
        out["dloss_ds"] = deps * enz.k_decay_s * (1.0 + enz.theta_b * enz.K_bind) * np.ones_like(eps)
    return out


def fields(s, mat=None, solute=None, enz=None):
    """Transport coefficient fields for design s: dict(D, cap, loss, dD_ds, dcap_ds, dloss_ds, ...).
    cap dE/dt = div(D grad E) - loss E + source. Derivatives are analytic (kinks where r_h switches or l clips)."""
    mat = _mat(mat)
    solute = solute or SoluteParams.mmp()
    enz = enz or EnzymeParams.from_params()
    s = np.clip(np.asarray(s, float), 0.0, 1.0)
    p = pore_size(s, mat)
    xi = mesh_size_nm(s, mat)
    eps = porosity(s, mat)
    f = _core(p, xi, eps, mat, solute, enz, True, dp=mat.pore_cap_um - mat.pore_min_um,
              dxi=mat.xi_hi_nm - mat.xi_lo_nm, deps=mat.eps_max - mat.eps_min)
    f["p"] = p
    f["xi"] = xi
    assert np.all(p <= mat.pore_cap_um + 1e-12)
    return f


def fields_from_pxi(p_um, xi_nm, eps, mat, solute, enz):
    """Coefficients from explicit pore/mesh size (stage 3, degraded gel)."""
    return _core(np.asarray(p_um, float), np.asarray(xi_nm, float), np.asarray(eps, float), mat, solute, enz)


def D_eff(s, mat=None, solute=None):
    return fields(s, mat, solute, None)["D"]


def contrast(mat=None, solute=None, enz=None):
    """Achievable D_eff contrast and reach contrast (reach ~ sqrt(D/loss)) between s=0 and s=1."""
    f0 = fields(np.array([0.0]), mat, solute, enz)
    f1 = fields(np.array([1.0]), mat, solute, enz)
    ell0 = np.sqrt(f0["D"] / f0["loss"])[0] if f0["loss"][0] > 0 else np.inf
    ell1 = np.sqrt(f1["D"] / f1["loss"])[0] if f1["loss"][0] > 0 else np.inf
    return dict(D_ratio=float(f1["D"][0] / f0["D"][0]), ell_ratio=float(ell1 / ell0), ell0_um=float(ell0),
                ell1_um=float(ell1), D0=float(f0["D"][0]), D1=float(f1["D"][0]))
