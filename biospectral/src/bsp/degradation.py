"""Stage 3: crude enzyme-driven crosslink loss -> stiffness loss and pore growth.

State: X in [X_floor,1] (crosslink fraction), E_hat = E/K_M (dimensionless).
dX/dt = -k_cat g(E_hat) (X - X_floor),  g = E_hat/(1+E_hat)     (X >= X_floor and monotone by construction)
G = G0 X^alpha_G, p = p0 X^-beta (capped at pore_max_phys), xi = xi0 X^-beta; eps held at its design value (limitation).
Lie splitting, constant dt: (1) coefficients from X (refactor only if the max relative change > refresh_tol),
(2) Crank-Nicolson step of E with frozen coefficients, (3) exact exponential X update with trapezoid g.
Single substrate, first-order cleavage, no cell traction/secretion feedback. RESEARCH SIMULATION, NOT A MEDICAL DEVICE,
PARAMETERS UNVERIFIED.
"""
from dataclasses import dataclass, field

import numpy as np

from . import fv, materials, spectral, stage1, transport
from .grid import Grid
from .params import DegParams, EnzymeParams, MaterialParams, SoluteParams


@dataclass
class DegResult:
    t: np.ndarray
    X: np.ndarray            # snapshots (m, Ny, Nx)
    G: np.ndarray            # G/G0 mean per snapshot
    p: np.ndarray            # max pore size per snapshot (um)
    E_mass: np.ndarray
    reach: np.ndarray        # (m, 2): Rx, Ry in um
    t_breach: float
    lam_hist: np.ndarray     # (m_eig, k)
    ipr_hist: np.ndarray
    t_eig: np.ndarray = None
    ledger: dict = field(default_factory=dict)
    meta: dict = field(default_factory=dict)
    breach_msg: str = ""


def _coeffs(X, s, mat, solute, enz, deg, eps_design):
    p0 = materials.pore_size(s, mat)
    xi0 = materials.mesh_size_nm(s, mat)
    p = np.minimum(p0 * X ** (-deg.beta_pore), mat.pore_max_phys_um)
    xi = xi0 * X ** (-deg.beta_pore)
    f = materials.fields_from_pxi(p, xi, eps_design, mat, solute, enz)
    return f, p


def run(design_s, enzyme=None, mat=None, t_end=5e4, dt=None, G0_field=None, deg=None, solute=None, L=400.0,
        feedback=True, n_snap=20, refresh_tol=0.01, eig_k=4, src="center", compute_spectral=True, max_steps=40000,
        eig_every_snap=True, E0=None):
    """Run the degradation test on the design field design_s (Ny,Nx) over a grid of size L (um)."""
    enz = enzyme or EnzymeParams.from_params()
    mat = mat or MaterialParams.from_params()
    deg = deg or DegParams.from_params()
    solute = solute or SoluteParams.mmp()
    s = np.asarray(design_s, float)
    Ny, Nx = s.shape
    grid = Grid(Ny, L, Nx=Nx)
    h2 = grid.h ** 2
    eps_d = materials.porosity(s, mat)
    g_src, (i0, j0) = stage1.source_setup(grid, enz, src)
    b = (deg.S_hat * g_src).ravel()
    Xf = deg.X_floor
    X = np.ones_like(s)
    E = np.zeros(grid.n) if E0 is None else np.broadcast_to(np.asarray(E0, float), (Ny, Nx)).ravel().copy()
    f0, p0 = _coeffs(X, s, mat, solute, enz, deg, eps_d)
    f_cur, p_cur = f0, p0
    # time step guideline
    tau_tr = float(np.min(f0["cap"] / np.maximum(f0["loss"], 1e-300)))   # ell^2 cap / D = cap/loss
    tau_cl = 1.0 / max(deg.k_cat_mmp, 1e-300)  # g_max <= 1 (conservative upper bound on cleavage rate)
    if dt is None:
        dt = 0.1 * min(tau_cl, tau_tr)
    nsteps = int(min(max(1, round(t_end / dt)), max_steps))
    dt = t_end / nsteps
    stepper = transport.TransientStepper(f_cur["D"], f_cur["cap"], f_cur["loss"], grid, fv.NEUMANN, dt)
    coeff_ref = (f_cur["D"].copy(), f_cur["loss"].copy())
    snap_steps = np.unique(np.round(np.linspace(0, nsteps, n_snap)).astype(int))
    snap_set = set(snap_steps.tolist())
    # spectral
    G0 = np.ones((Ny, Nx)) if G0_field is None else np.asarray(G0_field, float)
    g_prev = E / (1 + E)
    cleaved = 0.0
    X0_mass = X.sum() * h2
    t_breach, breach_msg = np.inf, "no breach within t_end"
    ts, Xs, Gs, pmax, Em, reach, lam_h, ipr_h, t_eig = [], [], [], [], [], [], [], [], []
    n_refresh = 0

    def record(n, E):
        Ef = E.reshape(Ny, Nx)
        ts.append(n * dt)
        Xs.append(X.copy())
        Gs.append(float(np.mean(X ** deg.alpha_G)))
        pmax.append(float(p_cur.max()))
        Em.append(float(np.sum(f_cur["cap"].ravel() * E) * h2))
        Rm = stage1.measured_reach(Ef, grid, g_src, enz, i0, j0) if np.any(E > 0) else dict(Rx=0.0, Ry=0.0)
        reach.append((Rm["Rx"], Rm["Ry"]))
        if compute_spectral:
            c = G0 * X ** deg.alpha_G
            lam, U, _ = spectral.eigen_solve(c, grid, fv.DIRICHLET, k=eig_k)
            lam_h.append(lam.copy())
            ipr_h.append(spectral.ipr(U[:, 0], grid))
            t_eig.append(n * dt)

    record(0, E)
    p_prev_max = float(p_cur.max())
    for n in range(1, nsteps + 1):
        if feedback and n > 1:
            f_new, p_new = _coeffs(X, s, mat, solute, enz, deg, eps_d)
            dD = np.max(np.abs(f_new["D"] - coeff_ref[0]) / coeff_ref[0])
            dl = np.max(np.abs(f_new["loss"] - coeff_ref[1]) / np.maximum(coeff_ref[1], 1e-300))
            if max(dD, dl) > refresh_tol:
                stepper = transport.TransientStepper(f_new["D"], f_new["cap"], f_new["loss"], grid, fv.NEUMANN, dt)
                coeff_ref = (f_new["D"].copy(), f_new["loss"].copy())
                f_cur = f_new
                n_refresh += 1
            p_cur = p_new
        elif not feedback:
            _, p_cur = _coeffs(X, s, mat, solute, enz, deg, eps_d)   # reported only; transport coefficients frozen
        E = stepper.step(E, b)
        g_new = E / (1 + E)
        a = deg.k_cat_mmp * 0.5 * (g_prev + g_new).reshape(Ny, Nx)
        Xn = Xf + (X - Xf) * np.exp(-a * dt)
        cleaved += float(np.sum(X - Xn) * h2)
        X = Xn
        g_prev = g_new
        pm = float(p_cur.max())
        if not np.isfinite(t_breach) and pm >= mat.d_squeeze_um:
            t_breach = (n - 1) * dt + dt * (mat.d_squeeze_um - p_prev_max) / max(pm - p_prev_max, 1e-300)
            breach_msg = f"breach at t={t_breach:.4g} s"
        p_prev_max = pm
        if n in snap_set:
            record(n, E)
    # mass change evaluated as sum(1 - X) h^2 (elementwise differences first): X0_mass - X.sum()*h2 subtracts two large
    # nearly equal numbers and its float round-off alone reached ~1e-9 relative for tiny k_cat (ledger conditioning)
    mass_change = float(np.sum(1.0 - X) * h2)
    ledger = dict(cleaved_integral=cleaved, X_mass_change=mass_change,
                  rel_diff=abs(cleaved - mass_change) / max(abs(cleaved), 1e-300))
    lam_arr = np.array(lam_h) if lam_h else np.zeros((0, eig_k))
    return DegResult(t=np.array(ts), X=np.array(Xs), G=np.array(Gs), p=np.array(pmax), E_mass=np.array(Em),
                     reach=np.array(reach), t_breach=float(t_breach), lam_hist=lam_arr, ipr_hist=np.array(ipr_h),
                     t_eig=np.array(t_eig), ledger=ledger, breach_msg=breach_msg,
                     meta=dict(dt=dt, nsteps=nsteps, refactorisations=n_refresh, feedback=feedback, t_end=t_end,
                               tau_cleave=tau_cl, tau_transport=tau_tr, deg=deg.__dict__))
