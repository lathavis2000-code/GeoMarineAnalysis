"""Verification of the forced solver: PML reflection, analytic transfer-matrix agreement, convergence order, energy balance."""
import numpy as np

from . import forced, tm1d


def pml_table(N=32, omegas=(3.5, 5.0, 7.0, 8.3, 9.8), modes=(0, 1, 2, 3), sigma0=forced.SIGMA0_DEFAULT):
    """Power reflection of the PML for propagating duct modes with omega >= 1.1 x cutoff (n pi/Ly). Closer to cutoff the
    mode is grazing and the reflection grows (see near_cutoff_table); that is a stated limitation of the layer."""
    rows = []
    for mode in modes:
        for w in omegas:
            if w <= mode * np.pi * 1.1:
                continue
            for side in ("right", "left"):
                R, kx = forced.pml_reflection(h=1.0 / N, Ny=N, omega=w, mode=mode, side=side, sigma0=sigma0)
                rows.append(dict(mode=mode, omega=w, side=side, kx=kx, R_power=R, R_dB=10 * np.log10(max(R, 1e-300))))
    return rows


def near_cutoff_table(N=32):
    out = []
    for mode, w in ((1, 1.02 * np.pi), (2, 1.02 * 2 * np.pi), (3, 1.02 * 3 * np.pi)):
        out.append(dict(mode=mode, omega=float(w), R_power=forced.pml_reflection(h=1.0 / N, Ny=N, omega=w, mode=mode)[0]))
    for mode, w in ((1, 0.95 * np.pi), (2, 0.95 * 2 * np.pi)):
        out.append(dict(mode=mode, omega=float(w), evanescent_return=forced.evanescent_return(h=1.0 / N, Ny=N, omega=w, mode=mode)[0]))
    return out


def _layers(kind, npn, h, eta):
    m = tm1d.loss_mass(eta) if eta else 1.0
    if kind == "uniform":
        return [(1.0, m, npn * h)], np.ones(npn)
    n1 = npn // 2
    return [(3.0, m, n1 * h), (0.5, m, (npn - n1) * h)], np.r_[np.full(n1, 3.0), np.full(npn - n1, 0.5)]


def tm_errors(N, kind, eta, omegas, Lp=1.25):
    """Max and RMS |TL_fd - TL_analytic| (dB) for a y-uniform panel (interfaces on cell faces)."""
    h = 1.0 / N
    npn = int(round(Lp / h))
    geo = forced.make_geometry(h, 3, npn)
    fp = forced.ForcedProblem(geo, omegas)
    layers, cprof = _layers(kind, npn, h, eta)
    sp = fp.spectrum(np.tile(cprof, (3, 1)), eta, with_profile=False)
    ana = np.array([-10 * np.log10(abs(tm1d.slab_RT(w, layers)[1]) ** 2) for w in omegas])
    e = sp["TL"] - ana
    return float(np.max(np.abs(e))), float(np.sqrt(np.mean(e ** 2)))


def convergence_table(omegas=None, Ns=(16, 32, 64, 128)):
    omegas = np.linspace(3.0, 8.0, 17) if omegas is None else omegas
    out = []
    for kind, eta in (("uniform", 0.05), ("two_layer", 0.0), ("two_layer", 0.05)):
        errs = [tm_errors(N, kind, eta, omegas)[1] for N in Ns]
        orders = [float(np.log2(errs[i] / errs[i + 1])) for i in range(len(errs) - 1)]
        out.append(dict(kind=kind, eta=eta, N=list(Ns), rms_dB=errs, observed_order=orders))
    return out


def energy_balance(N=32, aspect=1.3, seed=0, omegas=None):
    """eta = 0: net forward flux left of the panel == transmitted flux (no absorption). eta > 0: the difference equals
    the independently computed dissipation omega^2 Im(m) sum |p|^2 (normalised by the reference flux)."""
    omegas = np.linspace(3.0, 8.0, 9) if omegas is None else omegas
    h = 1.0 / N
    npn = int(round(aspect * N))
    geo = forced.make_geometry(h, N, npn)
    fp = forced.ForcedProblem(geo, omegas)
    rng = np.random.default_rng(seed)
    c = 0.3 + 2.7 * rng.random((N, npn))
    c = np.clip(c, 0.3, 3.0)
    C = forced.full_c(c, geo)
    rows = []
    for eta in (0.0, 0.05, 0.1):
        errs = []
        for k, w in enumerate(omegas):
            p = forced.solve(C, geo, w, eta)
            FL = forced.face_flux(p, C, geo.i_mon_left)
            FR = forced.face_flux(p, C, geo.i_mon_right)
            D = forced.dissipated_power(p, geo, w, eta)
            errs.append(abs((FL - FR) - D) / fp.F_ref[k])
        rows.append(dict(eta=eta, max_rel_imbalance=float(np.max(errs))))
    return rows


def run_all(N=32, quick=False):
    om = np.linspace(3.0, 8.0, 9 if quick else 17)
    pml = pml_table(N=N)
    conv = convergence_table(om, Ns=(16, 32, 64) if quick else (16, 32, 64, 128))
    tm = []
    for kind, eta in (("uniform", 0.0), ("uniform", 0.05), ("two_layer", 0.0), ("two_layer", 0.05)):
        mx, rms = tm_errors(N, kind, eta, om)
        tm.append(dict(kind=kind, eta=eta, N=N, max_abs_err_dB=mx, rms_err_dB=rms))
    eb = energy_balance(N=N)
    return dict(pml_reflection=pml, near_cutoff=near_cutoff_table(N), pml_max_R_power=float(max(r["R_power"] for r in pml)),
                transfer_matrix=tm, convergence=conv, energy_balance=eb, sigma0=forced.SIGMA0_DEFAULT, alpha_max=forced.ALPHA_MAX_DEFAULT)
