"""v6 forecast reference (SYNTHETIC): closed forms vs scipy, calibration identities, RNG, claims, gate, verdict logic."""
import hashlib
import math
import os

import numpy as np
import pytest
from scipy import stats

from rcl import forecast_v5 as F5
from rcl import forecast_v6 as F
from rcl.forecast_v6 import CI, K, INF

SRC = os.path.join(os.path.dirname(__file__), "..", "src", "rcl")


def _A(n, y, imp=None, T=None):
    """one-cell array (1,T,K) from weekly lists; imp = (T,3) hind/same/help pooled counts."""
    T = T or len(n)
    A = np.zeros((1, T, K))
    A[0, :len(n), CI["n"]] = n
    A[0, :len(y), CI["y"]] = y
    if imp is not None:
        for j, k in enumerate(F.IMP3):
            A[0, :len(imp), CI[f"imp_{k}"]] = np.asarray(imp)[:, j]
        for j, k in enumerate(F.IMP3):                                   # all dose-answered as "half" for simplicity
            A[0, :len(imp), CI[f"imp_half_{k}"]] = np.asarray(imp)[:, j]
        A[0, :len(imp), CI["int_half"]] = np.asarray(imp).sum(axis=1)
    return A


def _random_series(rng, T=30, p=0.4, rate=10):
    n = rng.poisson(rate, T)
    y = rng.binomial(n, p)
    imp = np.stack([rng.multinomial(int(m), [0.2, 0.3, 0.5]) for m in rng.binomial(y, 0.7)])
    return _A(n, y, imp)


# ---------------------------------------------------------------------------------------------------------
# exact scores vs scipy
# ---------------------------------------------------------------------------------------------------------
def test_pmfs_sum_to_one_and_match_scipy_betabinom():
    for a, b, n in [(0.7, 1.3, 0), (3.2, 5.1, 12), (30.0, 40.0, 57), (1e8, 3e8, 20), (0.05, 0.05, 9)]:
        p = F.bb_pmf(n, a, b)
        assert abs(p.sum() - 1) < 1e-12 and len(p) == n + 1
        if a + b < 1e7:
            assert np.allclose(p, stats.betabinom.pmf(np.arange(n + 1), n, a, b), atol=1e-10)


def test_logscore_matches_scipy_betabinom_and_dirichlet_multinomial():
    rng = np.random.default_rng(3)
    for _ in range(25):
        a = rng.uniform(0.3, 40, 2)
        y = int(rng.integers(0, 20)); n = int(y + rng.integers(0, 20))
        if n == 0:
            continue
        ls = F.logscore(F.Pred("dm", a), np.array([y, n - y], float), "V-USE")
        assert abs(ls - stats.betabinom.logpmf(y, n, a[0], a[1])) < 1e-9
        a3 = rng.uniform(0.3, 40, 3)
        c = rng.integers(0, 9, 3)
        if c.sum() == 0:
            continue
        seq = F.Pred("dm", a3).logseq(c)
        full = stats.dirichlet_multinomial.logpmf(c, a3, int(c.sum()))
        coef = math.lgamma(c.sum() + 1) - sum(math.lgamma(x + 1) for x in c)
        assert abs(seq + coef - full) < 1e-8
        assert abs(F.logscore(F.Pred("dm", a3), c, "V-IMP") - seq / c.sum()) < 1e-12


def test_marginal_pmf_of_dm_is_betabinomial_and_ensemble_mixture():
    a = np.array([2.0, 3.0, 5.0])
    p = F.Pred("dm", a).marginal_pmf(11, 2)
    assert np.allclose(p, stats.betabinom.pmf(np.arange(12), 11, 5.0, 5.0), atol=1e-10)
    P = np.random.default_rng(0).dirichlet([2, 3, 5], 50)
    e = F.Pred("ens", P).marginal_pmf(7, 0)
    assert abs(e.sum() - 1) < 1e-12
    assert np.allclose(e, np.mean([stats.binom.pmf(np.arange(8), 7, q) for q in P[:, 0]], axis=0), atol=1e-12)


# ---------------------------------------------------------------------------------------------------------
# calibration identities
# ---------------------------------------------------------------------------------------------------------
def test_phi_cap_keeps_the_mean_and_caps_the_concentration():
    a = np.array([12.0, 30.0, 18.0])
    c = F.cap_alpha(a, 16.0)
    assert abs(c.sum() - 16.0) < 1e-12 and np.allclose(c / c.sum(), a / a.sum())
    assert np.array_equal(F.cap_alpha(a, 100.0), a) and np.array_equal(F.cap_alpha(a, INF), a)


def test_kappa_large_recovers_all_history_share_and_H_inf_is_uniform_weights():
    rng = np.random.default_rng(1)
    A = _random_series(rng)
    cnt = F.target_counts(F.pooled(A), "V-USE")
    t = 24
    a = F.m1_alpha(cnt, t, 6.0, 1e9)
    assert np.allclose(a / a.sum(), F.pi_all(cnt, t), atol=1e-6)
    a_inf = F.m1_alpha(cnt, t, INF, 4.0)
    manual = 4.0 * F.pi_all(cnt, t) + cnt[:t + 1].sum(axis=0)
    assert np.allclose(a_inf, manual)
    assert np.allclose(F.decay_weights(5, INF), 1.0)
    w = F.decay_weights(10, 3.0)
    assert abs(w[-1] - 1) < 1e-15 and abs(w[-4] - 0.5) < 1e-12                    # half-life 3 weeks


def test_m2a_with_large_kappa_p_equals_m1_and_m2b_with_zero_kappa_s_equals_m1():
    rng = np.random.default_rng(2)
    A = np.concatenate([_random_series(rng, p=0.2), _random_series(rng, p=0.7), _random_series(rng, p=0.4)], axis=0)
    for tg in F.TARGETS:
        cnt, cells = F.target_counts(F.pooled(A), tg), F.target_counts(A, tg)
        m1 = F.m1_alpha(cnt, 24, 6.0, 6.0)
        m2a = F.m2a_alpha(cells, 24, 6.0, 6.0, 1e9)
        assert np.allclose(m1, m2a, rtol=1e-6)
        par = dict(H=6.0, kappa=6.0, kappa_s=0.0, base="M1")
        a0 = F.model_alpha("M2b", A, 25, tg, par, np.array([0.3] * cnt.shape[1]) / 1.0, cnt, cells)
        assert np.allclose(a0, F.m1_alpha(cnt, 24, 6.0, 6.0))
        # with school information the reference moves toward the school share
        par2 = dict(par, kappa_s=40.0)
        pis = np.full(cnt.shape[1], 1.0 / cnt.shape[1])
        ref = F.pi_ref_school(cnt, 24, 40.0, pis)
        assert np.allclose(ref.sum(), 1.0)
        assert np.linalg.norm(ref - pis) < np.linalg.norm(F.pi_all(cnt, 24) - pis) + 1e-12


def test_school_prior_excludes_the_teacher_and_is_leave_one_out():
    c1 = np.array([[1.0, 9.0]] * 10); c2 = np.array([[5.0, 5.0]] * 10); c3 = np.array([[9.0, 1.0]] * 10)
    others = [c2, c3]
    p = F.school_prior(others, 5)
    tot = np.array([6 * 14.0, 6 * 6.0])
    assert np.allclose(p, (tot + 1) / (tot.sum() + 2))
    assert F.school_prior([], 5) is None
    # the evaluate-side helper never includes the teacher itself
    from rcl import evaluate_v6 as E
    w = dict(cum={"V-USE": {0: np.cumsum(c1, axis=0), 1: np.cumsum(c2, axis=0), 2: np.cumsum(c3, axis=0)}})
    pis = E._school_prior(w, "V-USE", 0, 5)
    assert np.allclose(pis, p)
    w2 = dict(cum={"V-USE": {0: np.cumsum(c1, axis=0)}})
    assert E._school_prior(w2, "V-USE", 0, 5) is None


def test_baselines_are_normalised_and_calibrated_by_phi():
    rng = np.random.default_rng(4)
    A = _random_series(rng)
    for tg in F.TARGETS:
        cnt = F.target_counts(F.pooled(A), tg)
        for b in F.BASELINES:
            for phi in (8.0, 64.0, INF):
                pr = F.baseline_predict(b, cnt, 25, 4, phi, tg)
                assert np.all(pr.par > 0)
                if phi != INF and b != "LinTrend12":
                    assert pr.par.sum() <= phi + 1e-9
                if tg != "V-IMP":
                    assert abs(pr.marginal_pmf(30, 0).sum() - 1) < 1e-10


def test_rpit_is_uniform_on_simulated_data():
    rng = np.random.default_rng(7)
    a, b, n = 3.0, 5.0, 25
    us = []
    for i in range(3000):
        p = rng.beta(a, b)
        y = rng.binomial(n, p)
        us.append(F.rpit(F.bb_pmf(n, a, b), y, rng.random()))
    assert stats.kstest(us, "uniform").pvalue > 0.01


def test_crps_matches_brute_force():
    pmf = F.bb_pmf(9, 2.0, 3.0)
    y = 4
    n = 9
    k = np.arange(n + 1) / n
    xs = k
    brute = float(np.sum(pmf * np.abs(xs - y / n)) - 0.5 * np.sum(pmf[:, None] * pmf[None, :] * np.abs(xs[:, None] - xs[None, :])))
    # the step-function CRPS of a discrete distribution on the grid k/n equals the energy form
    assert abs(F.crps_share(pmf, y) - brute) < 1e-12


def test_share_quantiles_and_expected_block_size():
    pmf = F.bb_pmf(20, 4.0, 6.0)
    q = F.share_quantiles(pmf)
    assert 0 <= q[0] <= q[1] <= q[2] <= 1
    assert F.expected_block_size([0, 0, 10, 10, 12, 8, 9, 11], 7) == 40
    assert F.expected_block_size([0, 0, 0, 0, 0, 0], 5) == 1


# ---------------------------------------------------------------------------------------------------------
# RNG and permutations
# ---------------------------------------------------------------------------------------------------------
def test_vectorised_mulberry_equals_sequential_and_v5():
    for seed in (0, 1, 12345, 4294967295, 777):
        r = F5.Mulberry32(seed)
        a = np.array([r.random() for _ in range(300)])
        assert np.array_equal(a, F.mulberry_stream(seed, 300))
    assert F.fnv1a32("v6|V-USE|trend|1,2") == F5.fnv1a32("v6|V-USE|trend|1,2")


def test_fisher_yates_perms_are_uniform_over_permutations():
    u = F.mulberry_stream(99, 60000 * 2).reshape(60000, 2)
    idx = F.fy_perms(u, 3)
    codes = idx[:, 0] * 9 + idx[:, 1] * 3 + idx[:, 2]
    cnt = np.bincount(codes)[np.unique(codes)]
    assert len(cnt) == 6
    assert stats.chisquare(cnt).pvalue > 0.001
    assert all(sorted(r) == [0, 1, 2] for r in idx[:50])


# ---------------------------------------------------------------------------------------------------------
# claims
# ---------------------------------------------------------------------------------------------------------
def test_claims_are_deterministic_for_the_same_data():
    rng = np.random.default_rng(5)
    A = _random_series(rng)
    cnt = F.target_counts(F.pooled(A), "V-USE")
    a, b = F.trend_claim(cnt, 28, "V-USE", 0.3), F.trend_claim(cnt, 28, "V-USE", 0.3)
    assert a == b
    cnt3 = F.target_counts(F.pooled(A), "V-IMP")
    assert F.level_claim(cnt3, 28) == F.level_claim(cnt3, 28)
    assert F.dose_claim(A, 28)["p"] == F.dose_claim(A, 28)["p"]


def test_trend_claim_edge_cases():
    T = 30
    n = np.full(T, 10.0)
    y = np.full(T, 3.0)
    y[T - 6:] = 8.0                                            # clear step up in the last 6 weeks
    cnt = F.target_counts(F.pooled(_A(n, y)), "V-USE")
    o = T
    up = F.trend_claim(cnt, o, "V-USE", 0.85)                    # last-6 share 0.8; forecast 0.85 moves up by 0.05
    assert up["label"] == "up" and up["p"] <= 0.02 and up["T"] > 0.05
    # forecast does not move in the same direction by >= 0.03 -> steady
    assert F.trend_claim(cnt, o, "V-USE", up["now"] - 0.1)["label"] == "steady"
    assert F.trend_claim(cnt, o, "V-USE", up["now"] + 0.02)["label"] == "steady"       # moves up by only 0.02
    assert F.trend_claim(cnt, o, "V-USE", up["now"] + 0.031)["label"] == "up"
    dn = np.full(T, 8.0); dn[T - 6:] = 3.0
    cnt_d = F.target_counts(F.pooled(_A(n, dn)), "V-USE")
    assert F.trend_claim(cnt_d, o, "V-USE", 0.25)["label"] == "down"
    flat = F.target_counts(F.pooled(_A(n, np.full(T, 4.0))), "V-USE")
    assert F.trend_claim(flat, o, "V-USE", 0.4)["label"] == "steady"
    # magnitude below 0.05 even if significant (huge n)
    n2 = np.full(T, 1000.0)
    y2 = np.full(T, 400.0); y2[T - 6:] = 430.0                  # +0.03 only
    c2 = F.target_counts(F.pooled(_A(n2, y2)), "V-USE")
    assert F.trend_claim(c2, o, "V-USE", 0.45)["label"] == "steady"


def test_level_claim_edge_cases():
    T = 20
    mk = lambda hi, sa, he: F.target_counts(F.pooled(_A(np.full(T, 10.0), np.full(T, 5.0), np.tile([hi, sa, he], (T, 1)))), "V-IMP")
    assert F.level_claim(mk(0, 0, 3), T)["label"] == "helpful"
    assert F.level_claim(mk(3, 0, 0), T)["label"] == "in_the_way"
    assert F.level_claim(mk(1, 1, 1), T)["label"] == "unclear"
    r = F.level_claim(mk(0, 0, 0), T)
    assert r["label"] == "unclear" and r["p"] == 1.0
    # |N| just below 0.10: N = (he - hi)/(R + 10) over 12 weeks; R=12*3=36 -> need he-hi >= 4.6
    c = mk(0, 3, 0).copy()
    c[T - 12, 2], c[T - 12, 1] = 4, 0                          # R = 12*3 - 3 + 4 = 37, helped 4 -> N = 4 / 47 = 0.085 < 0.10
    lv = F.level_claim(c, T)
    assert lv["N"] == pytest.approx(4 / 47) and lv["label"] == "unclear"
    c[T - 12, 2] = 6                                           # R = 39, N = 6 / 49 = 0.122 >= 0.10 and p small
    lv = F.level_claim(c, T)
    assert lv["N"] == pytest.approx(6 / 49) and lv["label"] == "helpful"


def test_dose_claim_detects_a_planted_effect_and_requires_data():
    rng = np.random.default_rng(6)
    T = 32
    A = np.zeros((2, T, K))
    for c in range(2):
        for t in range(T):
            for di, d in enumerate(F.DOSES3):
                m = rng.poisson(2.0)
                p = [0.5, 0.3, 0.2] if d == "little" else ([0.2, 0.3, 0.5] if d == "most" else [0.3, 0.4, 0.3])  # most = better
                cts = rng.multinomial(m, p)
                for j, k in enumerate(F.IMP3):
                    A[c, t, CI[f"imp_{d}_{k}"]] = cts[j]
    r = F.dose_claim(A, T)
    assert r["eligible"] and r["label"] == "more_better" and r["p"] <= 0.01 and r["diff"] >= 0.15
    A2 = A.copy()
    A2[:, :, [CI[f"imp_most_{k}"] for k in F.IMP3]] = 0                        # no 'most' ratings
    assert F.dose_claim(A2, T)["label"] == "none" and not F.dose_claim(A2, T)["eligible"]


def test_permutation_pvalues_are_uniform_under_the_null_and_claim_false_positive_rate_on_noise():
    rng = np.random.default_rng(11)
    ps, pl, fp_trend, fp_level, fp_dose, n_el = [], [], 0, 0, 0, 0
    for i in range(300):
        A = _random_series(rng, T=40, p=0.35, rate=10)
        # add dose-answered ratings at random (no relation to the score)
        for t in range(40):
            for d in F.DOSES3:
                cts = rng.multinomial(int(rng.poisson(1.2)), [0.2, 0.3, 0.5])
                for j, k in enumerate(F.IMP3):
                    A[0, t, CI[f"imp_{d}_{k}"]] = cts[j]
        o = 32
        cnt = F.target_counts(F.pooled(A), "V-USE")
        tr = F.trend_claim(cnt, o, "V-USE", float(cnt[o - 6:o, 0].sum() / cnt[o - 6:o].sum() + rng.choice([-0.1, 0.1])))
        ps.append(tr["p"])
        fp_trend += tr["label"] != "steady"
        cnt3 = F.target_counts(F.pooled(A), "V-IMP")
        lv = F.level_claim(cnt3, o)
        fp_level += lv["label"] != "unclear"
        ds = F.dose_claim(A, o)
        if ds["eligible"]:
            n_el += 1
            fp_dose += ds["label"] != "none"
            pl.append(ds["p"])
    assert np.mean(np.array(ps) <= 0.05) < 0.09                                        # roughly uniform
    assert fp_trend / 300 <= 0.05
    assert n_el > 100 and fp_dose / n_el <= 0.05
    # the level claim has a real signal here (0.5 helped vs 0.2 in the way), so it is allowed to fire; it never fires on all
    assert 0 < fp_level


# ---------------------------------------------------------------------------------------------------------
# data volume, freshness, gate
# ---------------------------------------------------------------------------------------------------------
RULE = {"V-USE": {"4": dict(W=12, S8=40), "8": dict(W=14, S8=50)},
        "V-IMP": {"4": dict(W=14, S8=40, R12=25), "8": None},
        "V-HEAVY": {"4": dict(W=14, S8=40, R12=25), "8": dict(W=16, S8=50, R12=30)}}


def test_unlocked_edge_cases_weeks_stale_break_and_single_dose():
    T = 40
    n = np.full(T, 6.0); n[20:] = 0
    # W = 11 weeks logged: closed; W = 12: open
    n11 = np.zeros(T); n11[:11] = 6.0
    ok, pr = F.unlocked(_A(n11, n11 * 0.4), 11, "V-USE", 4, RULE)
    assert not ok and pr["weeks"] == (11, 12)
    n12 = np.zeros(T); n12[:12] = 6.0
    ok, pr = F.unlocked(_A(n12, n12 * 0.4), 12, "V-USE", 4, RULE)
    assert ok and pr["reason"] == "ok" and pr["fresh"]
    # S8 just below 40 (39) with enough weeks
    n39 = np.zeros(T); n39[:20] = 5.0; n39[12] = 4.0                                  # last 8 weeks (12..19): 7*5+4 = 39
    ok, pr = F.unlocked(_A(n39, n39 * 0.4), 20, "V-USE", 4, RULE)
    assert not ok and pr["sessions"] == (39, 40)
    # stale: data stop and the origin is 3 weeks later
    ok, pr = F.unlocked(_A(n12, n12 * 0.4), 15, "V-USE", 4, RULE)
    assert not ok and not pr["fresh"] and pr["reason"] in ("stale", "thin")
    # a school break (two empty weeks followed by sessions) does not count against freshness
    nb = np.full(T, 6.0); nb[18:20] = 0
    assert F.fresh(nb[:21])                 # latest week has sessions
    assert F.fresh(np.concatenate([np.full(18, 6.0), [0, 0, 5]]))
    # break that is NOT followed by sessions is stale
    assert not F.fresh(np.concatenate([np.full(18, 6.0), [0, 0, 0]]))
    # never-rule: closed with reason never
    ok, pr = F.unlocked(_A(n12, n12 * 0.4), 12, "V-IMP", 8, RULE)
    assert not ok and pr["reason"] == "never"
    # ratings requirement: V-IMP with too few ratings
    imp = np.zeros((T, 3)); imp[:20, 2] = 1
    A = _A(np.full(T, 6.0), np.full(T, 3.0), imp)
    ok, pr = F.unlocked(A, 20, "V-IMP", 4, RULE)
    assert not ok and pr["ratings"] == (12, 25)
    imp[:20, 2] = 3
    A = _A(np.full(T, 6.0), np.full(T, 3.0), imp)
    assert F.unlocked(A, 20, "V-IMP", 4, RULE)[0]
    # one dose only: forecast unlock does not need doses, dose claim does
    assert not F.dose_claim(A, 20)["eligible"]


def test_gating_never_shows_a_forecast_when_closed():
    rng = np.random.default_rng(21)
    sel = {"V-USE": dict(model="M1", params=dict(H=6.0, kappa=6.0, phi4=32.0, phi8=16.0)),
           "V-IMP": dict(model="M2a", params=dict(H=6.0, kappa=6.0, kappa_p=10.0, phi4=64.0, phi8=64.0))}
    n_open = n_closed = 0
    for i in range(80):
        A = _random_series(rng, T=40, p=rng.uniform(0.1, 0.8), rate=rng.uniform(1, 12))
        if i % 3 == 0:
            A[:, 25 + int(rng.integers(0, 10)):, :] = 0                       # dropout
        for o in (10, 16, 20, 24, 28, 32):
            for tg in ("V-USE", "V-IMP"):
                for h in (4, 8):
                    for verdict in ("ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST", None):
                        ok, _ = F.unlocked(A, o, tg, h, RULE)
                        fc = F.display_forecast(A, o, tg, h, verdict, RULE, sel.get(tg), None)
                        if not ok or verdict in ("DROP-FORECAST", None):
                            assert fc is None
                        else:
                            assert fc is not None and 0 <= fc["band"][0] <= fc["band"][1] <= fc["band"][2] <= 1
                            n_open += 1
                        if not ok:
                            n_closed += 1
    assert n_open > 20 and n_closed > 20


def test_synthetic_demo_always_draws_with_ribbon_and_tag_for_drop():
    rng = np.random.default_rng(22)
    A = _random_series(rng, T=40, rate=11)
    sel = dict(model="M1", params=dict(H=6.0, kappa=6.0, phi4=32.0, phi8=16.0))
    for v, tag in (("ADOPT", ""), ("KEEP-EXPERIMENTAL", ""), ("DROP-FORECAST", "illustration, model not validated"), (None, "illustration, model not validated")):
        fc = F.display_forecast(A, 28, "V-USE", 4, v, RULE, sel, None, synthetic=True)
        assert fc and fc["permission"]["ribbon"] == "SYNTHETIC" and fc["permission"]["tag"] == tag
        assert not any(fc["permission"]["claims"].values())


def test_app_permission_per_verdict():
    p = F.app_permission("ADOPT", {"trend": True, "level": False})
    assert p["show_band"] and p["claims"] == dict(trend=True, level=False, dose=False) and p["ribbon"] == ""
    k = F.app_permission("KEEP-EXPERIMENTAL", {"trend": True})
    assert k["show_band"] and k["ribbon"] == "EXPERIMENTAL" and not any(k["claims"].values())
    d = F.app_permission("DROP-FORECAST", {"trend": True})
    assert not d["show_band"] and not any(d["claims"].values())
    assert not F.app_permission(None)["show_band"]


# ---------------------------------------------------------------------------------------------------------
# verdict logic
# ---------------------------------------------------------------------------------------------------------
def _crit(**kw):
    c = dict(rule_never=False, d=0.03, lo=0.01, per_world_d=[0.03] * 5, cov80=0.8, cov95=0.95, cov80_by_world=[0.8] * 5, n_units=400,
             n_teachers=120, ece=0.02, slope=1.0, nf1=True, nf2=True)
    c.update(kw)
    return c


def test_verdict_rules():
    assert F.verdict(_crit())["verdict"] == "ADOPT"
    assert F.verdict(_crit(d=0.019))["verdict"] == "KEEP-EXPERIMENTAL"
    assert F.verdict(_crit(lo=-0.001))["verdict"] == "KEEP-EXPERIMENTAL"
    assert F.verdict(_crit(n_units=249))["verdict"] == "KEEP-EXPERIMENTAL"
    assert F.verdict(_crit(ece=0.06))["verdict"] == "KEEP-EXPERIMENTAL"
    assert F.verdict(_crit(per_world_d=[0.03, 0.03, 0.03, -0.001, -0.001]))["verdict"] == "KEEP-EXPERIMENTAL"   # S1 needs 4 of 5, S2 needs >=-0.01
    assert F.verdict(_crit(d=-0.001, lo=-0.01, per_world_d=[-0.001] * 5))["verdict"] == "DROP-FORECAST"        # S2 needs d >= 0
    assert F.verdict(_crit(d=0.0, lo=-0.01, per_world_d=[0.0] * 5))["verdict"] == "KEEP-EXPERIMENTAL"
    assert F.verdict(_crit(cov80=0.72))["verdict"] == "DROP-FORECAST"
    assert F.verdict(_crit(cov80_by_world=[0.8, 0.8, 0.8, 0.8, 0.67]))["verdict"] == "DROP-FORECAST"
    assert F.verdict(_crit(cov95=[0.95, 0.90]))["verdict"] == "DROP-FORECAST"                  # V-IMP: both marginals
    assert F.verdict(_crit(nf1=False))["verdict"] == "DROP-FORECAST"
    assert F.verdict(_crit(nf2=False))["verdict"] == "DROP-FORECAST"
    assert F.verdict(_crit(rule_never=True))["verdict"] == "DROP-FORECAST"


def test_horizon_8_only_if_horizon_4_at_least_as_good():
    v = {"V-USE|4": "KEEP-EXPERIMENTAL", "V-USE|8": "ADOPT"}
    assert not F.horizon_ok(v, "V-USE", 8) and F.horizon_ok(v, "V-USE", 4)
    v = {"V-USE|4": "ADOPT", "V-USE|8": "KEEP-EXPERIMENTAL"}
    assert F.horizon_ok(v, "V-USE", 8)
    v = {"V-USE|4": "DROP-FORECAST", "V-USE|8": "KEEP-EXPERIMENTAL"}
    assert not F.horizon_ok(v, "V-USE", 8) and not F.horizon_ok(v, "V-USE", 4)


# ---------------------------------------------------------------------------------------------------------
# M3 (v6 priors) and the frozen v5 files
# ---------------------------------------------------------------------------------------------------------
def test_m3_priors_restored_and_gradient_checks():
    from rcl import synth_v5 as S
    from rcl.ingest import read_ai_class_log, weekly_table
    w = S.generate_world(7001, n_teachers=1)
    df, _ = read_ai_class_log(w["sessions"][0].to_csv(index=False, lineterminator="\n"))
    tab = weekly_table(df)
    before = dict(F5.FC["EFF"])
    with F.v6_effect_priors():
        assert F5.FC["EFF"]["u_sd"] == 0.6 and F5.FC["EFF"]["s_sd"] == 0.2 and F5.FC["EFF"]["cap"] == 0.75
        fit = F5.fit_effect(tab, "LIN-D", "E-IMP", 27)
        m = fit.mdl
        rng = np.random.default_rng(5)
        for trial in range(2):
            x = m.prior_x + rng.normal(0, 0.4, m.dim)
            wts = rng.uniform(0.2, 2.5, m.nrows) if trial else None
            _, g = m.obj(x, wts)
            gf = np.zeros_like(x)
            for i in range(len(x)):
                e = np.zeros_like(x); h = 1e-6 * max(1.0, abs(x[i])); e[i] = h
                gf[i] = (m.obj(x + e, wts)[0] - m.obj(x - e, wts)[0]) / (2 * h)
            assert np.max(np.abs(g - gf) / np.maximum(1.0, np.abs(gf))) < 1e-5
    assert F5.FC["EFF"] == before


def test_m3_ensemble_is_deterministic_and_normalised():
    from rcl import synth_v5 as S
    from rcl.ingest import read_ai_class_log, weekly_table
    w = S.generate_world(7001, n_teachers=2)
    df, _ = read_ai_class_log(w["sessions"][1].to_csv(index=False, lineterminator="\n"))
    tab = weekly_table(df)
    t = tab[tab.week <= 23]
    a = F.m3_ensemble(t, 23, (4, 8), B=12)
    b = F.m3_ensemble(t, 23, (4, 8), B=12)
    for h in (4, 8):
        assert np.array_equal(a[h], b[h]) and np.allclose(a[h].sum(axis=1), 1.0)
    assert F.m3_ensemble(t.iloc[0:0], 23) is None


def test_v5_frozen_files_unchanged():
    expected = {"synth_v5.py": "c14872f4544c873f2be4d4f792d838ca2e62ab60fcf36847351d2966ef259158",
                "forecast_v5.py": "73341cf0d1a80569e82dac891ec67fae5a4cfa036228b2de11f95b0c5ddeed79",
                "evaluate_v5.py": "d1d13713683c9ff7b27ff5dfea317a51aa6132f8db62f73fcf818417f308432d"}
    for f, h in expected.items():
        assert hashlib.sha256(open(os.path.join(SRC, f), "rb").read()).hexdigest() == h, f


def test_disclaimer_strings():
    assert "SYNTHETIC" in F.DISCLAIMER and "Impressions, not test scores" in F.DISCLAIMER
    from rcl.schema import DISCLAIMER
    assert "SYNTHETIC" in DISCLAIMER


def test_json_roundtrip_of_constants():
    enc = F._enc(dict(phi=[8.0, INF], x=np.float64(1.5), n=np.int64(3)))
    assert enc == {"phi": [8.0, "inf"], "x": 1.5, "n": 3}
    assert F._dec(enc)["phi"][1] == INF


# ---------------------------------------------------------------------------------------------------------
# Amendment A4 (docs/20b section 15.3): shorter half-lives and the hard 6-week window in M1's H grid
# ---------------------------------------------------------------------------------------------------------
def test_a4_grid_extends_the_old_grid_and_keeps_old_values_first():
    old = F.h_grid(False)
    new = F.h_grid(True)
    assert old == (3.0, 6.0, 12.0, INF)                                   # the pre-registered grid, unchanged
    assert new[:4] == old and new[4:] == (1.0, 2.0, F.WIN6)               # A4 members are listed after (ties keep the old value)
    from rcl import devstudy_v6 as D
    for model in ("M1", "M2a", "M2b"):
        assert D._combos(model, a4=True)[:len(D._combos(model, a4=False))] != [] and \
            [c for c in D._combos(model, a4=True) if c["H"] in old] == D._combos(model, a4=False)


def test_a4_hard_window_weights_are_the_trail6_weeks_and_old_h_unchanged():
    t_now = 20
    w = F.decay_weights(t_now, F.WIN6)
    assert w.sum() == 6 and w[-6:].all() and not w[:-6].any()
    assert np.array_equal(F.decay_weights(t_now, 3.0), 0.5 ** ((t_now - np.arange(t_now + 1)) / 3.0))
    assert np.array_equal(F.decay_weights(t_now, INF), np.ones(t_now + 1))
    with pytest.raises(ValueError):
        F.decay_weights(t_now, "win7")
    # short series: the window is simply all the weeks there are
    assert F.decay_weights(3, F.WIN6).sum() == 4


def test_a4_hard_window_m1_equals_trail6_up_to_the_reference_prior():
    rng = np.random.default_rng(5)
    A = _random_series(rng, T=30)
    o = 24
    cnt = F.target_counts(F.pooled(A), "V-USE")
    for kappa in (2.0, 6.0):
        a = F.model_alpha("M1", A, o, "V-USE", dict(H=F.WIN6, kappa=kappa))
        win = cnt[o - 6:o].sum(axis=0)
        assert np.allclose(a - kappa * F.pi_all(cnt, o - 1), win)             # window counts + kappa * (all-history share)
    # a flat reference (kappa * 1/2) would be exactly Trail6: the difference is the prior only
    base = F.baseline_predict("Trail6", cnt, o, 4, INF, "V-USE").par
    a = F.model_alpha("M1", A, o, "V-USE", dict(H=F.WIN6, kappa=2.0))
    assert np.abs(a - base).max() < 2.0
    # M2a with the hard window runs and M2a(kappa_p large) = M1 still holds for it
    m2 = F.model_alpha("M2a", A, o, "V-USE", dict(H=F.WIN6, kappa=2.0, kappa_p=1e9))
    m1 = F.model_alpha("M1", A, o, "V-USE", dict(H=F.WIN6, kappa=2.0))
    assert np.allclose(m2 / m2.sum(), m1 / m1.sum(), atol=1e-6)


def test_a4_product_label_for_the_hard_window():
    assert F.product_label(dict(H=F.WIN6, kappa=2.0, phi4=32.0)) == "simple recent-average forecast"
    assert F.product_label(dict(H=3.0, kappa=2.0)) == "recent weeks, carried forward"
    assert F.product_label(dict(H=INF)) == "recent weeks, carried forward"
    assert F.product_label(None) == "recent weeks, carried forward"


# ---------------------------------------------------------------------------------------------------------
# Amendment A5 (docs/20b section 15.5): F6, a flat recent-average member (exactly Trail6's point forecast)
# ---------------------------------------------------------------------------------------------------------
def test_a5_f6_is_trail6_exactly_and_old_models_unchanged():
    rng = np.random.default_rng(11)
    A = _random_series(rng, T=30)
    for tg in ("V-USE", "V-HEAVY"):
        cnt = F.target_counts(F.pooled(A), tg)
        for o in (10, 24):
            for phi in (8.0, 32.0, INF):
                a = F.predict(F.F6, A, o, 4, tg, {}, phi)
                b = F.baseline_predict("Trail6", cnt, o, 4, phi, tg)
                assert np.array_equal(a.par, b.par)
            assert np.array_equal(F.model_alpha(F.F6, A, o, tg, {}), 1.0 + cnt[max(0, o - 6):o].sum(axis=0))   # Beta(1,1) + last 6 weeks
        # a longer history changes nothing about F6 (no all-history reference)
        A2 = A.copy()
        A2[:, :10, :] += 5.0                                                   # older history: F6 does not read it
        assert np.array_equal(F.model_alpha(F.F6, A2, 24, tg, {}), F.model_alpha(F.F6, A, 24, tg, {}))
    # the old members are untouched by the new one
    assert F.predict("M1", A, 24, 4, "V-USE", dict(H=6.0, kappa=6.0), 32.0).par.sum() <= 32.0 + 1e-9


def test_a5_labels_and_verdict_wording():
    assert F.product_label({}, F.F6) == "simple recent-average forecast"
    assert F.product_label(dict(H=3.0)) == "recent weeks, carried forward" and F.product_label(dict(H=3.0), "M1") == "recent weeks, carried forward"
    assert F.verdict_label("KEEP-EXPERIMENTAL", F.F6) == "KEEP-EXPERIMENTAL (baseline product)"
    assert F.verdict_label("KEEP-EXPERIMENTAL", "M2b") == "KEEP-EXPERIMENTAL"
    assert F.verdict_label("DROP-FORECAST", F.F6) == "DROP-FORECAST"
    assert F.is_baseline_product(F.F6) and not F.is_baseline_product("M2b", dict(H=12.0))


def test_a5_adopt_is_impossible_when_d_is_zero_and_keep_rests_on_real_criteria():
    base = dict(rule_never=False, d=0.0, lo=0.0, per_world_d=[0.0] * 5, cov80=[0.80], cov95=[0.95], cov80_by_world=[0.8] * 5,
                n_units=700, n_teachers=300, ece=0.01, slope=1.0, nf1=True, nf2=True)
    assert F.verdict(base)["verdict"] == "KEEP-EXPERIMENTAL" and not F.verdict(base)["S1"]
    for k, v in (("cov80", [0.60]), ("nf2", False), ("rule_never", True)):
        assert F.verdict(dict(base, **{k: v}))["verdict"] == "DROP-FORECAST"          # the real criteria still bite
    assert F.verdict(dict(base, d=-0.02, lo=-0.03))["verdict"] == "DROP-FORECAST"      # a better baseline on the evaluated units
    # the app: F6 carries its label, the baseline flag and the 'baseline product' wording; no claims without ADOPT
    sel = dict(model=F.F6, params=dict(phi4=32.0, phi8=16.0))
    rng = np.random.default_rng(3)
    A = _random_series(rng, T=40)
    d = F.display_forecast(A, 30, "V-USE", 4, "KEEP-EXPERIMENTAL", None, sel, synthetic=True)
    assert d["label"] == "simple recent-average forecast" and d["baseline_product"]
    assert d["verdict_label"] == "KEEP-EXPERIMENTAL (baseline product)" and not any(d["permission"]["claims"].values())
    assert F.app_permission("KEEP-EXPERIMENTAL", dict(trend=True), synthetic=False)["claims"] == dict(trend=False, level=False, dose=False)
