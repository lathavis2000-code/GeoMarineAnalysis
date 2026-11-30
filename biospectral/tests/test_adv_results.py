"""Adversarial recomputation from saved results (Tester). RESEARCH SIMULATION, NOT A MEDICAL DEVICE, PARAMETERS UNVERIFIED."""
import csv
import json
import os

import numpy as np
import pytest

from bsp import fv, spectral, stage1, stage2, materials, transport
from bsp import design_field as dfld
from bsp.grid import Grid
from bsp.params import MaterialParams, SoluteParams, EnzymeParams, ReachTarget

R = os.path.join(os.path.dirname(__file__), "..", "results")


def _j(p):
    with open(os.path.join(R, p)) as f:
        return json.load(f)


def test_stage1_saved_design_recomputed_reach_and_cap(mat, mmp, enz):
    d = np.load(os.path.join(R, "stage1/design.npz"))
    s = d["s"]
    assert s.min() >= 0 and s.max() <= 1
    assert materials.pore_size(s, mat).max() <= mat.pore_cap_um <= mat.d_squeeze_um - mat.margin_um + 1e-12
    S = _j("stage1/summary.json")
    g = Grid(80, 400.0)
    f = materials.fields(s, mat, mmp, enz)
    gsrc, (i0, j0) = stage1.source_setup(g, enz, "center")
    E = transport.steady_state(f["D"], f["loss"], gsrc, g)
    r = stage1.measured_reach(E, g, gsrc, enz, i0, j0)
    assert abs(r["Rx"] - S["target"]["Rx_um"]) / S["target"]["Rx_um"] < 0.05
    assert abs(r["Ry"] - S["target"]["Ry_um"]) / S["target"]["Ry_um"] < 0.05


def test_stage1_best_uniform_baseline_really_best(mat, mmp, enz):
    """ADV: reported 'best uniform' error (0.25, 41-point s scan) vs the true best uniform design (bounded 1D minimisation)."""
    from scipy.optimize import minimize_scalar
    S = _j("stage1/summary.json")
    g = Grid(80, 400.0)
    Rx_t, Ry_t = S["target"]["Rx_um"], S["target"]["Ry_um"]

    def e(sv):
        r = stage1.uniform_reach(sv, g, mat, mmp, enz)
        return max(abs(r["Rx"] / Rx_t - 1), abs(r["Ry"] / Ry_t - 1))
    best = minimize_scalar(e, bounds=(0, 1), method="bounded", options=dict(xatol=1e-6)).fun
    assert best > 0.20                       # criterion 9 (baseline cannot do anisotropy) still holds
    assert abs(best - S["uniform_baseline"]["err"]) < 0.01, f"true best uniform err {best:.3f} vs reported {S['uniform_baseline']['err']:.3f}"


@pytest.mark.slow
def test_stage1_grid_refinement_trend(mat, mmp, enz):
    """ADV: re-evaluate (not re-optimise) the saved design with physically fixed filter radius on N=80..640.
    Criterion 9 (<=5% on each axis) should still hold on the refined grid."""
    S = _j("stage1/summary.json")
    d = np.load(os.path.join(R, "stage1/design.npz"))
    tgt = ReachTarget(**{k: S["target"][k] for k in ("Rx_um", "Ry_um", "E_thr_rel", "src")})
    out = {}
    for N in (80, 160, 320, 640):
        r, _ = stage1.reevaluate(d["theta"], 8.0, 2.0 * N / 80, N, 400.0, mat, mmp, enz, tgt)
        out[N] = (r["Rx"], r["Ry"])
    print("grid", out)
    err = {N: max(abs(v[0] / tgt.Rx_um - 1), abs(v[1] / tgt.Ry_um - 1)) for N, v in out.items()}
    print("target err", err)
    assert err[640] <= 0.05, f"target error at N=640 is {err[640]:.3%}"


def test_stage1_seed_reproducible_small(mat, enz):
    t = ReachTarget(Rx_um=30.0, Ry_um=22.0)
    a = stage1.run_design(t, mat, enz, seed=3, N=24, L=400.0, seeds=[3], maxiter=15)
    b = stage1.run_design(t, mat, enz, seed=3, N=24, L=400.0, seeds=[3], maxiter=15)
    c = stage1.run_design(t, mat, enz, seed=4, N=24, L=400.0, seeds=[4], maxiter=15)
    assert np.array_equal(a.s, b.s)
    assert not np.array_equal(a.s, c.s)
    assert a.cap_ok


def test_stage1b_csv_recompute():
    with open(os.path.join(R, "stage1b/sweep.csv")) as f:
        rows = list(csv.DictReader(f))
    A = {k: np.array([float(r[k]) for r in rows]) for k in rows[0]}
    for k in ("score_squeeze_block", "score_enzyme_reach_match", "score_nutrient", "score_drug"):
        assert A[k].min() >= 0 and A[k].max() <= 1
    adm = A["cap_admissible"] == 1
    w = A["in_window"] == 1
    cond = ((A["squeeze_blocked"] == 1) & (A["viability_ok"] == 1) & (A["score_drug"] >= 0.5)
            & (A["score_enzyme_reach_match"] >= 0.5) & adm)
    assert np.array_equal(cond, w)
    # FIXER NOTE (D4): the old hard-coded 26 was the pre-fix window count; the window definition now also requires
    # d - p_max >= margin including the pore tail (see docs/06_FIX_LOG.md), so the count is read from the saved summary.
    n_win_summary = _j("stage1b/summary.json")["window_all"]["n_window"]
    assert w.sum() == n_win_summary and adm.sum() == 2000
    # cap: window rows never at/above the threshold; exploratory rows never in window
    assert np.all(A["p_max_um"][w] < A["d_nucleus_squeeze_um"][w])
    assert not np.any(w & ~adm)


def test_stage1b_exploratory_rows_not_flagged_blocked():
    """ADV: design R10 says exploratory (cap_admissible=0) rows have squeeze_blocked=0 by construction."""
    with open(os.path.join(R, "stage1b/sweep.csv")) as f:
        rows = list(csv.DictReader(f))
    bad = [r for r in rows if r["cap_admissible"] == "0" and r["squeeze_blocked"] == "1"]
    assert not bad, f"{len(bad)} exploratory rows have squeeze_blocked=1"


def test_stage1b_window_margin_to_threshold_at_least_design_margin():
    """ADV: designs in window should keep the squeeze margin (1 um) even with pore tail factor."""
    with open(os.path.join(R, "stage1b/sweep.csv")) as f:
        rows = list(csv.DictReader(f))
    m = [float(r["d_nucleus_squeeze_um"]) - float(r["p_max_um"]) for r in rows if r["in_window"] == "1"]
    assert min(m) >= 1.0 - 1e-9, f"min margin in window {min(m):.3f} um"


def test_stage1b_sweep_deterministic_and_seed_sensitive():
    from bsp import tradeoff
    a = tradeoff.run_sweep(n_samples=60, seed=5, n_explore=10)
    b = tradeoff.run_sweep(n_samples=60, seed=5, n_explore=10)
    c = tradeoff.run_sweep(n_samples=60, seed=6, n_explore=10)
    assert tradeoff.to_csv_text(a) == tradeoff.to_csv_text(b)
    assert tradeoff.to_csv_text(a) != tradeoff.to_csv_text(c)


@pytest.mark.parametrize("name", ["kappa3", "kappa10", "kappa100"])
def test_stage2_saved_design_recomputed(name):
    S = _j("stage2/summary.json")[name]
    d = np.load(os.path.join(R, f"stage2/design_{name}.npz"))
    kappa = S["kappa"]
    g = Grid(40, 1.0, Nx=52)
    c = d["c"]
    assert c.min() >= kappa ** -0.5 - 1e-9 and c.max() <= kappa ** 0.5 + 1e-9
    lam, U, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=6)
    tg = np.array(S["targets"])
    assert np.max(np.abs(lam[:3] - tg) / tg) < 0.01
    I = spectral.ipr(U[:, 0], g)
    assert I == pytest.approx(S["verdict"]["ipr"], rel=1e-6)
    a80 = spectral.area_fraction_for_energy(U[:, 0], g, 0.8)
    assert a80 == pytest.approx(S["verdict"]["area80"], rel=1e-6)
    # ADV: independent check that mode 1 is not a degenerate/ghost mode
    assert lam[1] > lam[0] * 1.001


def test_stage2_kappa100_best_random_beats_optimised_and_claim_wording():
    """ADV: honest reporting. Best random smooth baseline > optimised IPR at kappa=100; documented, not hidden."""
    S = _j("stage2/summary.json")["kappa100"]
    b = S["baselines"]
    assert b["random_smooth_max"] > S["verdict"]["ipr"]
    # absolute threshold of 6 is ~ random median: not a discriminating threshold
    assert b["random_smooth_median"] < 6.5


def test_stage2_recompute_random_baseline_median_kappa100():
    prob = stage2.Stage2Problem(40, stage2.default_bounds(100.0), stage2.uniform_targets(40, stage2.default_bounds(100.0)))
    base = stage2.baselines(prob, n=20)
    S = _j("stage2/summary.json")["kappa100"]["baselines"]
    assert base["random_smooth"]["median"] == pytest.approx(S["random_smooth_median"], rel=1e-6)


def test_stage2_ipr_ratio_vs_equal_volume_random_not_just_median():
    """ADV: fraction of random-smooth baselines (kappa=100) that match or beat the optimised IPR."""
    prob = stage2.Stage2Problem(40, stage2.default_bounds(100.0), stage2.uniform_targets(40, stage2.default_bounds(100.0)))
    base = stage2.baselines(prob, n=20)
    I = _j("stage2/summary.json")["kappa100"]["verdict"]["ipr"]
    frac = float(np.mean(base["random_smooth"]["ipr"] >= I))
    print("fraction of random-smooth baselines with IPR >= optimised:", frac)
    assert frac == 0.0, f"{frac:.0%} of random baselines beat/equal optimised design at kappa=100"


def test_stage2_grid_refinement_ipr_and_eigs():
    """ADV: rebuild saved kappa100 design from theta on 4N (filter radius scaled), eigenvalue errors must stay <=1%."""
    S = _j("stage2/summary.json")["kappa100"]
    d = np.load(os.path.join(R, "stage2/design_kappa100.npz"))
    N = 160
    g = Grid(N, 1.0, Nx=int(round(1.3 * N)))
    s, _ = dfld.build(d["theta"], g, 8.0, 1.5 * N / 40)
    c = 0.1 + s * (10.0 - 0.1)
    lam, U, _ = spectral.eigen_solve(c, g, fv.DIRICHLET, k=5)
    assert abs(spectral.ipr(U[:, 0], g) / S["verdict"]["ipr"] - 1) < 0.10
    tg = np.array(S["targets"])
    err = np.abs(lam[:3] - tg) / tg
    assert np.max(err) <= 0.01, f"eigenvalue errors at 4N: {err}"


def test_stage2_bounds_cannot_be_violated_by_construction():
    g = Grid(20, 1.0, Nx=26)
    prob = stage2.Stage2Problem(20, stage2.default_bounds(10.0), np.array([10.0, 20.0, 30.0]))
    for seed in range(5):
        th = np.random.default_rng(seed).normal(0, 50.0, (prob.Qy, prob.Qx))   # absurd amplitude
        s, _ = dfld.build(th, prob.grid, 8.0, prob.filt)
        c = prob.c_from_s(s)
        assert c.min() >= prob.cmin - 1e-12 and c.max() <= prob.cmax + 1e-12


def test_stage3_monotone_extreme_inputs(mat, enz):
    from bsp import degradation as dg
    from bsp.params import DegParams
    s = np.full((24, 24), 0.5)
    for kc in (1e-6, 10.0):
        r = dg.run(s, enz, mat, t_end=500.0, L=400.0, deg=DegParams.from_params(k_cat_mmp=kc), n_snap=6,
                   compute_spectral=False)
        assert np.all(np.diff(r.X.reshape(len(r.t), -1), axis=0) <= 1e-12)
        assert r.X.min() >= DegParams().X_floor - 1e-12
        assert np.all(np.diff(r.p) >= -1e-9)
        assert r.ledger["rel_diff"] < 1e-9


def test_stage3_zero_enzyme_static(mat, enz):
    from bsp import degradation as dg
    r = dg.run(np.full((16, 16), 0.5), EnzymeParams.from_params(), mat, t_end=200.0, L=400.0,
               deg=__import__("bsp.params", fromlist=["DegParams"]).DegParams(S_hat=0.0), n_snap=3, compute_spectral=False)
    assert np.all(r.X == 1.0)


def test_stage3_lam_ratio_monotone_in_saved_run():
    d = np.load(os.path.join(R, "stage3/stage3_run.npz"))
    lam = d["lam"]
    assert np.all(np.diff(lam[:, 0]) <= 1e-9 * lam[0, 0]), "lambda_1 should not increase while G only decreases"
    X = d["X"].reshape(len(d["t"]), -1)
    assert np.all(np.diff(X, axis=0) <= 1e-12)


def test_stage3_breach_time_resolution_dt_quarter(mat, enz):
    from bsp import degradation as dg
    s = np.full((24, 24), 0.5)
    t = [dg.run(s, enz, mat, t_end=3000.0, L=400.0, dt=dt, n_snap=3, compute_spectral=False).t_breach for dt in (10.0, 5.0, 2.5)]
    print("t_breach vs dt", t)
    assert abs(t[2] / t[1] - 1) < abs(t[1] / t[0] - 1) + 1e-12 and abs(t[2] / t[1] - 1) < 0.02
