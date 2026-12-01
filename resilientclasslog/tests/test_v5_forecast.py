"""v5 forecast reference: gradients, L-BFGS, bootstrap, baselines, scores, gate and claim rules, golden file (SYNTHETIC)."""
import json
import math
import os
import subprocess
import sys

import numpy as np
import pandas as pd
import pytest

from rcl import forecast_v5 as F
from rcl import synth_v5 as S
from rcl.ingest import TABLE_COLS, read_ai_class_log, weekly_table

GOLD = os.path.join(os.path.dirname(__file__), "golden_v5", "golden_v5.json")


@pytest.fixture(scope="module")
def tab():
    w = S.generate_world(6001, n_teachers=3)
    df, rep = read_ai_class_log(w["sessions"][0].to_csv(index=False, lineterminator="\n"))
    assert len(rep.issues) == 0
    return weekly_table(df)


def blank_table(rows):
    """rows: list of (class, cell, week, n, y) -> a table with every other column zero."""
    t = pd.DataFrame([dict(zip(["class", "cell", "week", "n", "y"], r)) for r in rows])
    for c in TABLE_COLS:
        if c not in t.columns:
            t[c] = "" if c == "policy_change" else 0
    return t[TABLE_COLS]


def fd_grad(mdl, x, w):
    g = np.zeros_like(x)
    for i in range(len(x)):
        e = np.zeros_like(x); h = 1e-6 * max(1.0, abs(x[i])); e[i] = h
        g[i] = (mdl.obj(x + e, w)[0] - mdl.obj(x - e, w)[0]) / (2 * h)
    return g


def all_models(tab, t_now=27):
    return [F.fit_usage(tab, "HLC", "U-A", t_now), F.fit_usage(tab, "HLC", "U-B", t_now), F.fit_usage(tab, "RW2", "U-A", t_now),
            F.fit_effect(tab, "HOD", "E-IMP", t_now), F.fit_effect(tab, "FRD", "E-IMP", t_now), F.fit_effect(tab, "LIN-D", "E-IMP", t_now),
            F.fit_effect(tab, "HOD", "E-RES", t_now), F.fit_effect(tab, "FRD", "E-RES", t_now), F.fit_effect(tab, "LIN-D", "E-RES", t_now)]


def test_analytic_gradients_match_central_differences(tab):
    rng = np.random.default_rng(5)
    for f in all_models(tab):
        m = f.mdl
        for trial in range(2):
            x = m.prior_x + rng.normal(0, 0.4, m.dim)
            w = rng.uniform(0.2, 2.5, m.nrows) if trial else None
            _, g = m.obj(x, w)
            gf = fd_grad(m, x, w)
            assert np.max(np.abs(g - gf) / np.maximum(1.0, np.abs(gf))) < 1e-5, (f.target, f.model)


def test_lbfgs_quadratic_and_monotone_improvement(tab):
    A = np.diag([1.0, 10.0, 100.0]); b = np.array([1.0, -2.0, 3.0])
    x, f, g, info = F.lbfgs(lambda v: (0.5 * v @ A @ v - b @ v, A @ v - b), np.zeros(3), 100)
    assert np.allclose(x, np.linalg.solve(A, b), atol=1e-6)
    m = F.fit_usage(tab, "HLC", "U-A", 27).mdl
    prev, x0 = np.inf, m.starts()[1]
    for k in (0, 1, 2, 3, 5, 8, 13, 21, 40):
        fx = F.lbfgs(lambda v: m.obj(v), x0, k)[1]
        assert fx <= prev + 1e-10
        prev = fx
    # the MAP agrees with scipy's optimiser (scipy is used in tests only)
    from scipy.optimize import minimize
    r = minimize(lambda v: m.obj(v)[0], x0, jac=lambda v: m.obj(v)[1], method="L-BFGS-B", options=dict(maxiter=5000, ftol=1e-14, gtol=1e-10))
    assert abs(F.fit_usage(tab, "HLC", "U-A", 27).F - r.fun) < 1e-5


def test_recovers_known_hlc_parameters_on_noise_free_data():
    lo, hi, m_, k = 0.1, 0.7, 15.0, 0.3
    wk = np.arange(0, 36)
    p = lo + (hi - lo) / (1 + np.exp(-k * (wk - m_)))
    n = 100000
    t = blank_table([("c", "Math|6-8", int(w), n, float(n * pp)) for w, pp in zip(wk, p)])
    f = F.fit_usage(t, "HLC", "U-A", 35)
    q = f.mdl.params(f.x)
    assert abs(q["lo"][0] - lo) < 5e-3 and abs(q["hi"][0] - hi) < 5e-3 and abs(q["m"][0] - m_) < 0.1 and abs(q["k"][0] - k) < 0.01


def test_recovers_known_ordinal_parameters_on_noise_free_data():
    u, th0, th1, beta, h, s, zeta = 0.3, -0.8, 0.9, 1.2, 2.0, 0.3, 0.0
    x = np.array([0.15, 0.5, 0.85])
    f = beta * x ** h / (x ** h + s ** h)
    eta = u + f
    A, Bq = 1 / (1 + np.exp(-(th0 - eta))), 1 / (1 + np.exp(-(th1 - eta)))
    P = np.stack([A, Bq - A, 1 - Bq], axis=1)
    N = 2e6
    t = blank_table([("c", "Math|6-8", w, 1, 0) for w in range(12)])
    names = ("little", "half", "most")
    for j, dn in enumerate(names):
        for kk, cat in enumerate(("hindered", "same", "helped")):
            t[f"imp_{dn}_{cat}"] = P[j, kk] * N
    fit = F.fit_effect(t, "FRD", "E-IMP", 11)
    dp = fit.x[fit.mdl.k0:fit.mdl.k0 + fit.mdl.nd]
    # FRD recovers the dose contrasts relative to the lowest dose; cutpoints are identified up to the level prior
    assert abs((dp[0]) - (f[1] - f[0])) < 0.02 and abs(dp[1] - (f[2] - f[0])) < 0.02


def test_prior_only_fit_returns_prior_mean():
    empty = pd.DataFrame(columns=TABLE_COLS)
    f = F.fit_usage(empty, "HLC", "U-A", 5)
    H = F.FC["HYPER"]
    assert np.allclose(f.x, [H["mu_a"][0], H["mu_b"][0], H["mu_m"][0], H["mu_r"][0], 0.0], atol=1e-4)
    for m in ("HOD", "FRD", "LIN-D"):
        fe = F.fit_effect(empty, m, "E-IMP", 5)
        assert np.allclose(fe.x, fe.mdl.prior_x, atol=1e-4)
    # cells but no counts: cell parameters sit at their population means
    t = blank_table([("c", "Math|6-8", 0, 3, 1)])
    t["n"] = 3
    fe = F.fit_effect(t, "HOD", "E-IMP", 3)
    assert np.allclose(fe.x, fe.mdl.prior_x, atol=1e-4)


def test_mulberry32_matches_reference_values():
    r = F.Mulberry32(12345)
    assert [round(r.random(), 12) for _ in range(4)] == [0.979728267761, 0.3067522645, 0.484205421526, 0.817934412509]
    r = F.Mulberry32(4294967295)
    assert [round(r.random(), 12) for _ in range(2)] == [0.896422614111, 0.18947825674]
    assert F.fnv1a32("") == 0x811C9DC5 and F.fnv1a32("a") == 0xE40C292C
    w = F.boot_weights(F.Mulberry32(1), 50)
    assert abs(w.mean() - 1) < 1e-12 and (w > 0).all()


def test_bootstrap_reproducible_and_spread_shrinks_with_data(tab):
    f = F.fit_usage(tab, "HLC", "U-A", 27)
    a, b = F.bootstrap(f, 12), F.bootstrap(f, 12)
    assert np.array_equal(a, b) and not np.array_equal(a, F.bootstrap(f, 12, seed=f.seed + 1))
    # more data (counts x6 on the same shape) -> smaller bootstrap spread of the block rate
    big = tab.copy()
    num = [c for c in TABLE_COLS if c not in ("class", "cell", "week", "policy_change")]
    big[num] = big[num] * 6
    fb = F.fit_usage(big, "HLC", "U-A", 27)
    sd = lambda ff: float(F.block_usage(F.forecast_usage(ff, 4, ens=F.bootstrap(ff, 40)), None, 1.0).std(axis=0).mean())
    assert sd(fb) < sd(f)


def test_inflation_scales_deviations_and_keeps_median(tab):
    f = F.fit_usage(tab, "HLC", "U-A", 27)
    fc = F.forecast_usage(f, 4, ens=F.bootstrap(f, 30))
    a, b = F.block_usage(fc, None, 1.0), F.block_usage(fc, None, 2.0)
    assert np.allclose(np.median(F.logit(a), axis=0), np.median(F.logit(b), axis=0), atol=1e-9)
    assert (F.logit(b).std(axis=0) > 1.9 * F.logit(a).std(axis=0) - 1e-9).all()
    P = np.random.default_rng(0).dirichlet([4, 3, 3], size=(30, 2))
    for c in (1.0, 1.5):
        Q = F.inflate_probs(P, c)
        assert np.allclose(Q.sum(axis=-1), 1)
    assert F.inflate_probs(P, 1.0) is P


def test_predictive_pmfs_normalised(tab):
    f = F.fit_usage(tab, "HLC", "U-A", 27)
    fc = F.forecast_usage(f, 4, ens=F.bootstrap(f, 20))
    bl = F.usage_baselines(f.data, fc["weeks"], B=20)
    for n in (1, 7, 25):
        for k in bl:
            for ci in range(len(f.data["cells"])):
                tot = sum(math.exp(F.logscore_usage(bl[k][ci], y, n)) for y in range(n + 1))
                assert abs(tot - 1) < 1e-9, k
        bp = F.block_usage(fc, None, 1.0)[:, 0]
        assert abs(sum(math.exp(F.logscore_usage(("ens", bp), y, n)) for y in range(n + 1)) - 1) < 1e-9
    fe = F.fit_effect(tab, "HOD", "E-IMP", 27)
    be = F.effect_baselines(fe.data, fc["weeks"])
    for k, v in be.items():
        for p in v:
            assert abs(p.sum() - 1) < 1e-12 and (p >= F.FC["BASE"]["eff_floor"] - 1e-12).all() or k != "LinTrend"
            assert abs(p.sum() - 1) < 1e-12 and (p > 0).all()
    fce = F.forecast_effect(fe, 4, ens=F.bootstrap(fe, 15))
    assert np.allclose(fce["probs"].sum(axis=-1), 1) and np.allclose(F.block_effect(fce, None, 1.5).sum(axis=-1), 1)


def test_logscore_matches_scipy():
    from scipy import stats
    for n, y, p in ((10, 3, 0.2), (1, 1, 0.9), (40, 0, 0.05)):
        assert abs(F.logscore_usage(("ens", np.full(4, p)), y, n) - stats.binom.logpmf(y, n, p)) < 1e-10
    assert abs(F.logscore_usage(("beta", 2.5, 4.0), 3, 9) - stats.betabinom.logpmf(3, 9, 2.5, 4.0)) < 1e-10
    ens = np.array([0.1, 0.3, 0.6])
    ref = math.log(np.mean([stats.binom.pmf(2, 6, q) for q in ens]))
    assert abs(F.logscore_usage(("ens", ens), 2, 6) - ref) < 1e-10
    assert abs(F.logscore_effect(np.array([0.2, 0.3, 0.5]), [1, 1, 2]) - (math.log(0.2) + math.log(0.3) + 2 * math.log(0.5)) / 4) < 1e-12
    x = np.array([0.1, 0.4, 0.2, 0.9]); y0 = 0.3
    assert abs(F.crps_ens(x, y0) - (np.mean(np.abs(x - y0)) - 0.5 * np.mean(np.abs(x[:, None] - x[None]))) ) < 1e-12


def test_gate_rules_edge_cases():
    def cell(weeks, per=4, last=None):
        rows = [("c", "Math|6-8", w, per, 1) for w in weeks]
        return blank_table(rows)
    t12 = cell(range(0, 12), per=4)                         # 12 weeks x 4 = 48 sessions
    t11 = cell(range(0, 11), per=4)
    s12, s11 = F.cell_stats(t12, "Math|6-8", 11), F.cell_stats(t11, "Math|6-8", 10)
    assert F.g1(s12, "U-A") and not F.g1(s11, "U-A")
    t12b = cell(range(0, 12), per=3)                        # 36 sessions < 40
    assert not F.g1(F.cell_stats(t12b, "Math|6-8", 11), "U-A")
    # stale: the cell was not logged in the last 3 calendar weeks while the teacher stopped altogether
    tst = cell(list(range(0, 12)), per=5)
    assert not F.g1(F.cell_stats(tst, "Math|6-8", 14), "U-A")
    # a break week (no logs anywhere, later logs exist) is not counted against the cell
    tb = cell([w for w in range(0, 12) if w not in (9, 10)] + [12], per=5)
    sb = F.cell_stats(tb, "Math|6-8", 12)
    assert sb["fresh"]
    # ... but a missed week with a trailing gap is
    tb2 = cell([w for w in range(0, 12) if w != 11], per=5)
    assert not F.cell_stats(tb2, "Math|6-8", 11)["fresh"]
    # U-B needs 20 intensity answers
    t12["int_most"] = 1
    assert not F.g1(F.cell_stats(t12, "Math|6-8", 11), "U-B")
    t12["int_most"] = 2
    assert F.g1(F.cell_stats(t12, "Math|6-8", 11), "U-B")
    # E-IMP: 30 rated and 10 weeks with a rating; dose panel: >= 8 in each of >= 2 (3) doses; one dose only fails
    te = cell(range(0, 12), per=4)
    te["imp_half_helped"] = 3
    se = F.cell_stats(te, "Math|6-8", 11)
    assert F.g1(se, "E-IMP") and not F.dose_panel_ok(se) and not F.dose_panel_ok(se, shape=True)
    te["imp_little_same"] = 1                                  # 12 ratings in "little", 36 in "half"
    se = F.cell_stats(te, "Math|6-8", 11)
    assert F.dose_panel_ok(se) and not F.dose_panel_ok(se, shape=True)
    te.loc[te.week < 7, "imp_most_same"] = 1                   # only 7 in "most": still short of 8
    assert F.dose_panel_ok(F.cell_stats(te, "Math|6-8", 11), shape=True) is False
    te.loc[te.week < 8, "imp_most_same"] = 1                   # 8 in "most"
    assert F.dose_panel_ok(F.cell_stats(te, "Math|6-8", 11), shape=True)
    te2 = cell(range(0, 9), per=4); te2["imp_half_helped"] = 4
    assert not F.g1(F.cell_stats(te2, "Math|6-8", 8), "E-IMP")               # 36 rated but only 9 weeks
    # E-RES: >= 20 results and >= 6 at each of >= 2 doses (free counts)
    tr = cell(range(0, 12), per=4)
    tr["res_usual_free_same"] = 2; tr["res_usual_half_better"] = 0
    assert not F.g1(F.cell_stats(tr, "Math|6-8", 11), "E-RES")             # 24 but one dose
    tr["res_ai_free_most_worse"] = 1
    assert F.g1(F.cell_stats(tr, "Math|6-8", 11), "E-RES")                  # free 24, most 12
    # horizon cap
    assert [F.horizon_cap(w) for w in (5, 8, 9, 23, 24, 40)] == [1, 2, 3, 7, 8, 8]


def test_claim_rules_at_the_90_percent_edge():
    n = 1000
    now = np.zeros(n)
    for q, want in ((0.89, "steady"), (0.901, "rising")):
        fut = np.where(np.arange(n) < q * n, 0.1, -0.1)
        assert F.trend_claim(now, fut, "usage") == want
    fut = np.where(np.arange(n) < 0.099 * n, 0.1, -0.1)
    assert F.trend_claim(now, fut, "usage") == "falling"
    fut = np.where(np.arange(n) < 0.11 * n, 0.1, -0.1)
    assert F.trend_claim(now, fut, "usage") == "steady"
    assert F.trend_claim(now, np.full(n, 0.02), "usage") == "steady"          # median change too small (<= 0.03)
    assert F.trend_claim(now, np.full(n, 0.04), "net") == "steady"            # net needs > 0.05
    assert F.trend_claim(now, np.full(n, 0.06), "net") == "rising"
    net = np.where(np.arange(n) < 0.79 * n, 0.2, 0.0)
    assert F.level_label(net) == "unclear"
    assert F.level_label(np.where(np.arange(n) < 0.81 * n, 0.2, 0.0)) == "looks helpful"
    assert F.level_label(np.where(np.arange(n) < 0.81 * n, -0.2, 0.0)) == "looks in the way"
    levels = np.array([0.15, 0.5, 0.85])
    f = np.stack([np.zeros(n), np.where(np.arange(n) < 0.95 * n, 0.5, -1), np.where(np.arange(n) < 0.95 * n, 1.0, -2)], axis=1)
    assert F.dose_claim(f, levels) in ("more helps", "levels off")
    g = np.stack([np.zeros(n), np.where(np.arange(n) < 0.95 * n, -0.5, 1), np.where(np.arange(n) < 0.95 * n, -1.0, 2)], axis=1)
    assert F.dose_claim(g, levels) == "more hurts"
    h = np.stack([np.zeros(n), np.where(np.arange(n) < 0.89 * n, -0.5, 1), np.where(np.arange(n) < 0.89 * n, -1.0, 2)], axis=1)
    assert F.dose_claim(h, levels) is None
    assert [F.shape_label(v) for v in ([0, 0.05, 0.1], [0, 0.64, 0.83], [0, 0.37, 0.18], [0, 0.8, 0.8], [0, 0.3, 0.6], [-0.07, -0.25, -0.43])] == \
        ["flat", "plateau", "rise-then-fall", "plateau", "rising", "falling"]


def test_no_forecast_when_gate_closed(tab):
    assert F.gate_state(False, 4, 8, True, False, True) == "HIDDEN-THIN"
    assert F.gate_state(True, 4, 8, False, False, True) == "DESCRIPTIVE ONLY"
    assert F.gate_state(True, 8, 7, True, False, True) == "DESCRIPTIVE ONLY"       # horizon cap
    assert F.gate_state(True, 4, 8, True, True, True) == "SHOWN-WIDE"
    assert F.gate_state(True, 4, 8, True, False, True) == "SHOWN"
    assert F.gate_state(True, 4, 8, True, False, False) == "NOT AVAILABLE"         # target dropped by verdict
    assert not F.g4("U-A", "DROP-FORECAST") and F.g4("U-A", "ADOPT") and F.g4("E-IMP", "KEEP-EXPERIMENTAL")
    assert F.g2(0.0101, None) and not F.g2(0.0099, None) and not F.g2(0.0199, "KEEP-EXPERIMENTAL") and F.g2(0.0201, "KEEP-EXPERIMENTAL")
    assert not F.g2(float("nan"))
    assert F.g3_wide(0.5) and not F.g3_wide(0.4999)
    # with a gate of 12 weeks, a table of 9 weeks reports closed for every usage target
    t9 = tab[tab.week <= 8]
    for c in t9.cell.unique():
        assert not F.g1(F.cell_stats(t9, c, 8), "U-A")


def test_own_history_gain_runs_and_is_finite(tab):
    cells = sorted(tab[tab.week <= 27].cell.unique())
    g = F.own_history_gain(tab, "U-A", "HLC", 27, cells, B=10, c_list=(1.0, 1.5))
    assert set(g) == set(cells)
    for cell, d in g.items():
        assert set(d) == {1.0, 1.5} and all(n <= 3 for _, n in d.values())
    short = F.own_history_gain(tab, "U-A", "HLC", 9, cells, B=10)          # W = 10: no inner origin has 8 training weeks
    assert all(math.isnan(v[0]) and v[1] == 0 for d in short.values() for v in d.values())


def test_golden_regenerates():
    """The JS parity file must be reproducible; a changed rule or constant changes it (mutation check)."""
    script = os.path.join(os.path.dirname(__file__), "..", "scripts", "v5_golden.py")
    import importlib.util
    spec = importlib.util.spec_from_file_location("v5_golden", script)
    mod = importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
    mod.CASES = mod.CASES[:2]
    new = json.loads(json.dumps(mod.build()))
    old = json.load(open(GOLD))
    assert new["rng"] == old["rng"] and new["FC"] == old["FC"]
    for a, b in zip(new["cases"], old["cases"]):
        for k, e in a["fits"].items():
            assert np.allclose(e["x"], b["fits"][k]["x"], atol=1e-9) and abs(e["F"] - b["fits"][k]["F"]) < 1e-9
            assert np.allclose(e["forecast"]["4"]["block_q"], b["fits"][k]["forecast"]["4"]["block_q"], atol=1e-9)
    # mutation: a different seed rule changes the bootstrap draws and therefore the quantiles
    f = F.fit_usage(weekly_table(read_ai_class_log(S.generate_world(6001, n_teachers=1)["sessions"][0].to_csv(index=False))[0]), "HLC", "U-A", 27)
    assert not np.allclose(F.bootstrap(f, 10), F.bootstrap(f, 10, seed=f.seed ^ 1))
