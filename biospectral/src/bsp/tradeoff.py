"""Stage 1b: trade-off map with reduced models (radial 1D enzyme, 1D slab nutrient, analytic drug t90).

RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED.
Reduced model of the enzyme reach: uniform design s*, radial FV, Neumann at r = L/2 (valid when ell <= L/5, R <= 0.25 L).
Nutrient (oxygen by default, the only species with a sourced uptake rate): laterally perfused slab, Dirichlet at x=0,Lx.
"""
import hashlib
import io

import numpy as np
from scipy.linalg import solve_banded
from scipy.stats import qmc, spearmanr

from . import materials, transport
from .params import (PARAMS, MaterialParams, SoluteParams, EnzymeParams)
from .units import stokes_einstein_um2_s

# ----------------------------------------------------------------------------------------------
# sweep definition: name -> (low, high, kind) ; ranges are read from parameters.json where available

def default_ranges(ps=None, include_exploratory=False):
    ps = ps or PARAMS
    r = {}
    r["d_nucleus_squeeze_um"] = (*ps.range("d_nucleus_squeeze_um"), "lin")
    margin = ps.get("squeeze_margin_um")
    r["cap_fraction"] = (0.3, None, "lin")   # upper end depends on d (admissible) -> handled in sampler
    r["eps_max"] = (*ps.range("eps_max"), "lin")
    r["D_mmp_free_um2_s"] = (*ps.range("D_mmp_free_um2_s"), "log")
    r["k_mmp_decay_s"] = (*ps.range("k_mmp_decay_s"), "log")
    r["D_nutrient_free_um2_s"] = (ps.range("D_o2_free_um2_s")[0], ps.range("D_o2_free_um2_s")[1], "log")
    r["K_bind_mmp"] = (*ps.range("K_bind_mmp"), "log1p")
    r["K_bind_drug"] = (*ps.range("K_bind_drug"), "log1p")
    r["q_nutrient_demand"] = (*ps.range("q_nutrient_demand"), "log")
    r["r_mmp_nm"] = (*ps.range("r_mmp_nm"), "lin")
    r["r_drug_nm"] = (0.4, 50.0, "log")
    r["theta_b"] = (0.0, 1.0, "lin")
    r["pore_tail_factor"] = (1.0, 1.5, "lin")
    r["bruggeman_exp"] = (*ps.range("bruggeman_exp"), "lin")
    return r


SWEPT = ["d_nucleus_squeeze_um", "cap_fraction", "eps_max", "D_mmp_free_um2_s", "k_mmp_decay_s",
         "D_nutrient_free_um2_s", "K_bind_mmp", "K_bind_drug", "q_nutrient_demand", "r_mmp_nm", "r_drug_nm",
         "theta_b", "pore_tail_factor", "bruggeman_exp"]
REQUIRED = ["p_max_um", "R_um", "nutrient_frac", "t90_drug_s", "score_squeeze_block", "score_enzyme_reach_match",
            "score_nutrient", "score_drug", "squeeze_blocked", "viability_ok", "in_window"]
EXTRAS = ["cap_admissible", "reduced_valid", "D_over_SE", "se_consistent", "s_star", "ell_um", "R_capped",
          "fail_squeeze", "fail_viability", "fail_drug", "fail_reach", "composite"]
COLUMNS = SWEPT + REQUIRED + EXTRAS


def _map(u, lo, hi, kind):
    if kind == "lin":
        return lo + u * (hi - lo)
    if kind == "log":
        return np.exp(np.log(lo) + u * (np.log(hi) - np.log(lo)))
    if kind == "log1p":
        return np.expm1(np.log1p(lo) + u * (np.log1p(hi) - np.log1p(lo)))
    raise ValueError(kind)


def sample_params(ranges, n, seed, admissible=True, margin=None, f_hi_expl=1.3):
    """Latin hypercube sample (scipy.stats.qmc, seeded). Admissible rows have cap_fraction <= 1 - margin/d."""
    margin = PARAMS.get("squeeze_margin_um") if margin is None else margin
    eng = qmc.LatinHypercube(d=len(SWEPT), seed=seed)
    U = eng.random(n)
    out = {}
    for k, name in enumerate(SWEPT):
        lo, hi, kind = ranges[name]
        if name == "cap_fraction":
            continue
        out[name] = _map(U[:, k], lo, hi, kind)
    d = out["d_nucleus_squeeze_um"]
    k = SWEPT.index("cap_fraction")
    f_lo = ranges["cap_fraction"][0]
    if admissible:
        f_hi = 1.0 - margin / d
    else:  # exploratory block: cap fraction beyond the admissible limit, flagged cap_admissible = 0
        f_lo, f_hi = 1.0 - margin / d, np.full_like(d, f_hi_expl)
        f_lo = f_lo + 1e-9
    out["cap_fraction"] = f_lo + U[:, k] * (f_hi - f_lo)
    return out


# ----------------------------------------------------------------------------------------------
# reduced models

class RadialReach:
    """Radial 1D enzyme reach table R(ell) for uniform D, loss = D/ell^2 (reach is independent of D)."""

    def __init__(self, sigma_um, rmax_um, E_thr_rel, dr=0.5, n_ell=140, ell_range=(0.05, 2e4)):
        self.sigma, self.rmax, self.thr, self.dr = sigma_um, rmax_um, E_thr_rel, dr
        m = int(round(rmax_um / dr))
        self.r = (np.arange(m) + 0.5) * dr
        rf = (np.arange(m + 1)) * dr
        self.V = np.pi * (rf[1:] ** 2 - rf[:-1] ** 2)
        self.T = 2 * np.pi * rf[1:-1] / dr             # interior face conductances (D=1)
        g = np.exp(-0.5 * self.r ** 2 / sigma_um ** 2)
        self.g = g / np.sum(g * self.V)
        self.ells = np.exp(np.linspace(np.log(ell_range[0]), np.log(ell_range[1]), n_ell))
        res = [self._solve(e) for e in self.ells]
        self.R_tab = np.array([x[0] for x in res])
        self.cap_tab = np.array([x[1] for x in res])

    def _solve(self, ell):
        m = len(self.r)
        diag = self.V / ell ** 2
        diag[:-1] += self.T
        diag[1:] += self.T
        ab = np.zeros((3, m))
        ab[0, 1:] = -self.T
        ab[1] = diag
        ab[2, :-1] = -self.T
        E = solve_banded((1, 1), ab, self.g * self.V)
        tau = self.thr * np.sum(self.g * E * self.V)
        below = np.nonzero(E < tau)[0]
        if len(below) == 0:
            return self.r[-1], True
        k = below[0]
        if k == 0:
            return 0.0, False
        f = (E[k - 1] - tau) / (E[k - 1] - E[k])
        return self.r[k - 1] + f * self.dr, False

    def R(self, ell):
        return np.interp(np.log(ell), np.log(self.ells), self.R_tab)

    def is_capped(self, ell):
        return np.interp(np.log(ell), np.log(self.ells), self.cap_tab.astype(float)) > 0.5


def nutrient_1d(D, eps, q, K_m, C0, L, N=200, tol=1e-12):
    """Steady Michaelis-Menten slab, Dirichlet C0 at both faces, uniform coefficients. Newton (banded)."""
    h = L / N
    a = D / h ** 2
    C = np.full(N, float(C0))
    diag0 = np.full(N, 2 * a)
    diag0[0] = diag0[-1] = 3 * a
    rhs = np.zeros(N)
    rhs[0] = rhs[-1] = 2 * a * C0

    def resid(C):
        r = diag0 * C - rhs
        r[:-1] -= a * C[1:]
        r[1:] -= a * C[:-1]
        return r + eps * q * C / (K_m + C)

    r = resid(C)
    for _ in range(80):
        if np.linalg.norm(r) <= tol * (np.linalg.norm(rhs) + eps * q * np.sqrt(N)):
            break
        ab = np.zeros((3, N))
        ab[0, 1:] = -a
        ab[2, :-1] = -a
        ab[1] = diag0 + eps * q * K_m / (K_m + C) ** 2
        dC = solve_banded((1, 1), ab, -r)
        t = 1.0
        for _ in range(40):
            Cn = np.maximum(C + t * dC, 0.0)
            rn = resid(Cn)
            if np.linalg.norm(rn) < np.linalg.norm(r) or t < 1e-8:
                break
            t *= 0.5
        C, r = Cn, rn
    return C


def _objects(p, i, ps=PARAMS, admissible_cap=True):
    """Material/solute/enzyme objects for sample i of parameter dict p."""
    d = p["d_nucleus_squeeze_um"][i]
    margin = ps.get("squeeze_margin_um")
    cap = p["cap_fraction"][i] * d
    cap_phys = min(cap, d - margin)       # exploratory rows: physics object is kept inside the legal cap
    pmin = min(ps.get("pore_min_um"), 0.5 * cap_phys)
    eps_max = p["eps_max"][i]
    mat = MaterialParams(d_squeeze_um=d, margin_um=margin, pore_min_um=pmin, pore_cap_um=cap_phys,
                         eps_min=min(ps.get("eps_min"), eps_max - 0.1), eps_max=eps_max,
                         bruggeman_exp=p["bruggeman_exp"][i], xi_lo_nm=ps.range("mesh_size_nm")[0],
                         xi_hi_nm=ps.range("mesh_size_nm")[1])
    sol = SoluteParams("mmp", p["D_mmp_free_um2_s"][i], p["r_mmp_nm"][i])
    enz = EnzymeParams(k_decay_s=p["k_mmp_decay_s"][i], K_bind=p["K_bind_mmp"][i], theta_b=p["theta_b"][i],
                       E_thr_rel=ps.get("E_thr_rel"), src_sigma_um=ps.get("src_sigma_um"))
    return mat, sol, enz, cap


def run_sweep(ranges=None, n_samples=2000, seed=0, n_explore=500, L=None, nutrient_N=200, ps=None,
              R_target=None, budget_s=None):
    """Reduced-model sweep. Returns dict of arrays (columns in COLUMNS) plus 'meta' entry."""
    ps = ps or PARAMS
    ranges = ranges or default_ranges(ps)
    L = ps.get("L_scaffold_um") if L is None else L
    Rstar = ps.get("spread_target_um") if R_target is None else R_target
    budget = ps.get("drug_time_budget_s") if budget_s is None else budget_s
    C0 = ps.get("nutrient_boundary_conc")
    Km = ps.get("K_m_nutrient")
    crit = ps.get("nutrient_crit_frac")
    ps.get("D_o2_free_um2_s"), ps.get("mmp_source_rate"), ps.get("eps_min"), ps.get("pore_min_um")
    table = RadialReach(ps.get("src_sigma_um"), L / 2.0, ps.get("E_thr_rel"))
    blocks = []
    for admissible, n in ((True, n_samples), (False, n_explore)):
        if n <= 0:
            continue
        p = sample_params(ranges, n, seed + (0 if admissible else 1000), admissible, ps.get("squeeze_margin_um"))
        p["_adm"] = np.full(n, admissible)
        blocks.append(p)
    p = {k: np.concatenate([b[k] for b in blocks]) for k in blocks[0]}
    n = len(p["cap_fraction"])
    out = {c: np.zeros(n) for c in COLUMNS}
    for k in SWEPT:
        out[k] = p[k].copy()
    sgrid = np.linspace(0.0, 1.0, 201)
    margin = ps.get("squeeze_margin_um")
    for i in range(n):
        mat, sol, enz, cap = _objects(p, i, ps)
        f = materials.fields(sgrid, mat, sol, enz)
        ell = np.sqrt(f["D"] / f["loss"])
        R = table.R(ell)
        # s*: argmin |R - R*| with linear refinement inside the bracketing interval
        j = int(np.argmin(np.abs(R - Rstar)))
        s_star = sgrid[j]
        for a in (j - 1, j):
            if 0 <= a < len(sgrid) - 1 and (R[a] - Rstar) * (R[a + 1] - Rstar) < 0:
                s_star = sgrid[a] + (Rstar - R[a]) / (R[a + 1] - R[a]) * (sgrid[a + 1] - sgrid[a])
                break
        fs = materials.fields(np.array([s_star]), mat, sol, enz)
        ell_s = float(np.sqrt(fs["D"][0] / fs["loss"][0]))
        R_s = float(table.R(ell_s))
        capped = bool(table.is_capped(ell_s))
        p_max = cap * p["pore_tail_factor"][i]
        d = p["d_nucleus_squeeze_um"][i]
        sq = float(np.clip((d - p_max) / d, 0, 1) * (p_max < d))
        score_reach = float(np.exp(-((R_s - Rstar) / (0.25 * Rstar)) ** 2))
        # nutrient
        solN = SoluteParams("o2", p["D_nutrient_free_um2_s"][i], ps.get("r_nutrient_nm"))
        fn = materials.fields(np.array([s_star]), mat, solN, enz)
        C = nutrient_1d(float(fn["D"][0]), float(fn["eps"][0]), p["q_nutrient_demand"][i], Km, C0, L, nutrient_N)
        nfrac = float(np.mean(C >= crit * C0))
        # drug
        solD = SoluteParams.drug(ps, r_nm=p["r_drug_nm"][i])
        encD = EnzymeParams(k_decay_s=0.0, K_bind=p["K_bind_drug"][i], theta_b=0.0)
        fd = materials.fields(np.array([s_star]), mat, solD, encD)
        t90 = transport.drug_t90(float(fd["D"][0]), float(fd["cap"][0]), L)
        sdrug = float(1 - np.clip(t90 / budget, 0, 1))
        viab = nfrac >= 0.9
        adm = bool(p["_adm"][i]) and (p["cap_fraction"][i] <= 1 - margin / d + 1e-12)
        # fix D4/D7: 'blocked' means the hard rule holds INCLUDING the pore-size tail: p_max <= d - margin, and the
        # row is cap-admissible. Exploratory (non-admissible) rows are therefore never 'blocked' (design R10).
        blocked = bool(adm and p_max <= d - margin + 1e-12)
        valid = (ell_s <= L / 5) and (R_s <= 0.25 * L) and not capped
        DSE = float(stokes_einstein_um2_s(p["r_mmp_nm"][i]))
        ratio = p["D_mmp_free_um2_s"][i] / DSE
        sq_ok = bool(blocked and adm)
        win = bool(sq_ok and viab and sdrug >= 0.5 and score_reach >= 0.5)
        vals = dict(p_max_um=p_max, R_um=R_s, nutrient_frac=nfrac, t90_drug_s=t90, score_squeeze_block=sq,
                    score_enzyme_reach_match=score_reach, score_nutrient=nfrac, score_drug=sdrug,
                    squeeze_blocked=float(blocked), viability_ok=float(viab), in_window=float(win),
                    cap_admissible=float(adm), reduced_valid=float(valid), D_over_SE=ratio,
                    se_consistent=float(0.3 <= ratio <= 1.5), s_star=s_star, ell_um=ell_s, R_capped=float(capped),
                    fail_squeeze=float(not sq_ok), fail_viability=float(not viab), fail_drug=float(sdrug < 0.5),
                    fail_reach=float(score_reach < 0.5),
                    composite=min(sq if adm else 0.0, score_reach, min(nfrac / 0.9, 1.0), sdrug))
        for k, v in vals.items():
            out[k][i] = v
        if adm:  # hard assert: admissible rows never violate the cap
            assert cap <= d - margin + 1e-9
    out["meta"] = dict(seed=seed, n_admissible=n_samples, n_explore=n_explore, L_um=L, R_target_um=Rstar,
                       budget_s=budget, nutrient="o2", C0=C0, K_m=Km, crit=crit,
                       n_unverified=ps.n_unverified(), unverified=ps.unverified_names())
    return out


# ----------------------------------------------------------------------------------------------
# outputs

def to_csv_text(res):
    buf = io.StringIO()
    buf.write(",".join(COLUMNS) + "\n")
    n = len(res["cap_fraction"])
    M = np.column_stack([res[c] for c in COLUMNS])
    for i in range(n):
        buf.write(",".join("%.10g" % v for v in M[i]) + "\n")
    return buf.getvalue()


def write_csv(path, res):
    txt = to_csv_text(res)
    with open(path, "w") as f:
        f.write(txt)
    return hashlib.sha256(txt.encode()).hexdigest()


def window_stats(res, mask=None, n_boot=200, seed=0):
    w = res["in_window"].astype(bool)
    if mask is not None:
        w = w[mask]
    n = len(w)
    frac = float(w.mean()) if n else float("nan")
    rng = np.random.default_rng(seed)
    bs = [w[rng.integers(0, n, n)].mean() for _ in range(n_boot)] if n else [float("nan")]
    return dict(n=int(n), window_fraction=frac, ci95=(float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))),
                n_window=int(w.sum()))


def failure_counts(res, mask=None):
    m = np.ones(len(res["in_window"]), bool) if mask is None else mask
    fl = {k: res[k][m].astype(bool) for k in ("fail_squeeze", "fail_viability", "fail_drug", "fail_reach")}
    counts = {k: int(v.sum()) for k, v in fl.items()}
    stack = np.column_stack(list(fl.values()))
    sole = stack.sum(axis=1) == 1
    sole_counts = {k: int((stack[:, j] & sole).sum()) for j, k in enumerate(fl)}
    allfail = int((stack.sum(axis=1) == 4).sum())
    binding = max(sole_counts, key=sole_counts.get) if sole.any() else max(counts, key=counts.get)
    return dict(counts=counts, sole_failure_counts=sole_counts, n_sole=int(sole.sum()), binding_constraint=binding,
                n_all_fail=allfail, n=int(m.sum()))


def rank_correlation(res, mask=None):
    m = np.ones(len(res["in_window"]), bool) if mask is None else mask
    out = {}
    for k in SWEPT:
        x = res[k][m]
        if np.ptp(x) == 0:
            out[k] = 0.0
            continue
        r = spearmanr(x, res["composite"][m]).statistic
        out[k] = float(0.0 if np.isnan(r) else r)
    return out


def slice2d(res, xname, yname, nb=10, mask=None, xlog=False, ylog=False):
    m = np.ones(len(res["in_window"]), bool) if mask is None else mask
    x, y = res[xname][m], res[yname][m]
    if xlog:
        x = np.log10(1 + x if xname.startswith("K_") else x)
    if ylog:
        y = np.log10(1 + y if yname.startswith("K_") else y)
    xe = np.linspace(x.min(), x.max(), nb + 1)
    ye = np.linspace(y.min(), y.max(), nb + 1)
    w = res["in_window"][m]
    cnt, _, _ = np.histogram2d(x, y, bins=[xe, ye])
    win, _, _ = np.histogram2d(x, y, bins=[xe, ye], weights=w)
    with np.errstate(invalid="ignore", divide="ignore"):
        prob = np.where(cnt > 0, win / cnt, np.nan)
    return dict(xe=xe, ye=ye, prob=prob, count=cnt)


def summary_text(res, seed_hash=None):
    adm = res["cap_admissible"].astype(bool)
    st_all = window_stats(res)
    st_adm = window_stats(res, adm)
    st_se = window_stats(res, adm & res["se_consistent"].astype(bool))
    fc = failure_counts(res, adm)
    lines = ["Stage 1b trade-off map (research simulation, not a medical device, parameters unverified)",
             f"n_unverified_params_used = {res['meta']['n_unverified']}",
             f"scaffold thickness L = {res['meta']['L_um']} um; reach target R* = {res['meta']['R_target_um']} um; nutrient = oxygen (Michaelis-Menten)",
             f"window fraction (all samples, n={st_all['n']}): {st_all['window_fraction']:.4f}  CI95 {st_all['ci95']}",
             f"window fraction (admissible cap rows, n={st_adm['n']}): {st_adm['window_fraction']:.4f}  CI95 {st_adm['ci95']}  (n_window={st_adm['n_window']})",
             f"window fraction (admissible and Stokes-Einstein-consistent D, n={st_se['n']}): {st_se['window_fraction']:.4f}  CI95 {st_se['ci95']}",
             f"failure counts among admissible rows: {fc['counts']}",
             f"sole-failure counts: {fc['sole_failure_counts']}; most frequent sole failure / binding constraint: {fc['binding_constraint']}",
             f"rows failing all four constraints: {fc['n_all_fail']} of {fc['n']}"]
    lines.insert(1, "NOTE: 'window' = fraction of the swept, UNVERIFIED parameter box that passes the screening criteria (with an arbitrary "
                    "reach target R*). It is not a statement that any scaffold is workable.")
    if st_all["n_window"] == 0:
        lines.insert(1, "RESULT: EMPTY WINDOW - no sample satisfied all constraints (valid negative result).")
    if seed_hash:
        lines.append(f"csv sha256 = {seed_hash}")
    return "\n".join(lines)


def validate_reduced(res, n=20, seed=0, ps=None, N2d=200, Nn2d=100):
    """Compare reduced (radial 1D / 1D slab) results with full 2D solves at uniform s*.
    Reach: 2D square Neumann domain N2d x N2d; nutrient: 2D slab (Dirichlet x, Neumann y) with the SAME h as the
    1D slab, so the comparison tests code consistency (design R11)."""
    from . import stage1 as s1
    from .grid import Grid
    ps = ps or PARAMS
    L = res["meta"]["L_um"]
    ranges = None
    p = {k: res[k] for k in SWEPT}
    valid = np.nonzero((res["reduced_valid"] > 0) & (res["cap_admissible"] > 0) & (res["R_capped"] == 0))[0]
    rng = np.random.default_rng(seed)
    pick = rng.choice(valid, size=min(n, len(valid)), replace=False)
    rows = []
    for i in pick:
        mat, sol, enz, cap = _objects(p, i, ps)
        s = res["s_star"][i]
        grid = Grid(N2d, L)
        f = materials.fields(np.full((N2d, N2d), s), mat, sol, enz)
        g, (i0, j0) = s1.source_setup(grid, enz, "center")
        E = transport.steady_state(f["D"], f["loss"], g, grid)
        Rm = s1.measured_reach(E, grid, g, enz, i0, j0)
        R2 = 0.5 * (Rm["Rx"] + Rm["Ry"])
        solN = SoluteParams("o2", p["D_nutrient_free_um2_s"][i], ps.get("r_nutrient_nm"))
        fn = materials.fields(np.full((Nn2d, Nn2d), s), mat, solN, enz)
        g2 = Grid(Nn2d, L)
        C2 = transport.nutrient(fn["D"], fn["eps"], p["q_nutrient_demand"][i], res["meta"]["K_m"], res["meta"]["C0"], g2)
        nf2 = float(np.mean(C2 >= res["meta"]["crit"] * res["meta"]["C0"]))
        fn1 = materials.fields(np.array([s]), mat, solN, enz)
        C1 = nutrient_1d(float(fn1["D"][0]), float(fn1["eps"][0]), p["q_nutrient_demand"][i], res["meta"]["K_m"],
                         res["meta"]["C0"], L, Nn2d)
        nf1 = float(res["nutrient_frac"][i])      # the sweep's own value (1D, different h than the 2D check; D9)
        rows.append(dict(i=int(i), R_reduced=float(res["R_um"][i]), R_2d=float(R2),
                         R_relerr=float(abs(R2 - res["R_um"][i]) / res["R_um"][i]),
                         nf_reduced=nf1, nf_2d=nf2, nf_abserr=abs(nf1 - nf2),
                         C_maxdiff=float(np.max(np.abs(C2[Nn2d // 2] - C1)) / res["meta"]["C0"])))
    return rows
