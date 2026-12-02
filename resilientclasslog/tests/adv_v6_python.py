"""adv_v6_python: independent tester checks of the v6 Python reference (probe data only; no registered seed is touched).
Run: PYTHONPATH=src python -m pytest tests/adv_v6_python.py -q"""
import math, os, shutil, subprocess, sys, json, itertools
import numpy as np, pytest
from scipy.stats import betabinom, dirichlet_multinomial
from rcl import forecast_v6 as F, devstudy_v6 as D
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
rng = np.random.default_rng(7501)

def mkA(n, y=None, imp=None, doses=None):
    T = len(n); A = np.zeros((1, T, F.K)); A[0, :, F.CI["n"]] = n
    A[0, :, F.CI["y"]] = 0 if y is None else y
    if imp is not None:
        for j, k in enumerate(F.IMP3): A[0, :, F.CI[f"imp_{k}"]] = imp[:, j]
    return A

def rand_tab(T=None):
    T = T or int(rng.integers(1, 30)); n = rng.integers(0, 8, T).astype(float); y = np.minimum(n, rng.binomial(n.astype(int), rng.uniform(0.05, 0.95))).astype(float)
    imp = np.stack([rng.binomial(y.astype(int), p) for p in (0.2, 0.3, 0.4)], axis=1).astype(float); return n, y, imp

def test_f6_is_beta_counts_of_last_six_weeks_and_matches_scipy():
    for _ in range(30):
        n, y, imp = rand_tab(int(rng.integers(1, 25))); o = len(n); A = mkA(n, y)
        for h, phi in ((4, 32.0), (8, 16.0)):
            pred = F.predict(F.F6, A, o, h, "V-USE", {}, phi)
            a = 1 + y[-6:].sum(); b = 1 + (n - y)[-6:].sum(); s = a + b
            if s > phi: a, b = a * phi / s, b * phi / s
            for ne in (1, 5, 17):
                np.testing.assert_allclose(pred.marginal_pmf(ne, 0), betabinom.pmf(np.arange(ne + 1), ne, a, b), atol=1e-9)
            c = np.array([min(3, int(n.sum())), 0.0]); c = np.array([2.0, 5.0])
            np.testing.assert_allclose(F.logscore(pred, c, "V-USE"), betabinom.logpmf(2, 7, a, b), atol=1e-9)

def test_m1_decay_weighted_predictive_first_principles():
    for _ in range(30):
        n, y, imp = rand_tab(int(rng.integers(2, 25))); o = len(n); A = mkA(n, y)
        H = float(rng.choice([1, 2, 3, 6, 12])); kappa = float(rng.choice([2, 6, 20])); phi = float(rng.choice([8, 16, 32, 64, 128]))
        lag = (o - 1) - np.arange(o); w = 0.5 ** (lag / H)
        pi = (y.sum() + 1) / (n.sum() + 2); a = kappa * pi + (w * y).sum(); b = kappa * (1 - pi) + (w * (n - y)).sum(); s = a + b
        if s > phi: a, b = a * phi / s, b * phi / s
        pred = F.predict("M1", A, o, 4, "V-USE", dict(H=H, kappa=kappa), phi)
        np.testing.assert_allclose(pred.mean()[0], a / (a + b), atol=1e-10); np.testing.assert_allclose(pred.par.sum(), a + b, atol=1e-9)

def test_dirichlet_multinomial_logscore_matches_scipy():
    for _ in range(25):
        n, y, imp = rand_tab(int(rng.integers(3, 25))); o = len(n)
        if imp.sum() == 0: continue
        A = mkA(n, y, imp); pred = F.predict("M1", A, o, 4, "V-IMP", dict(H=12.0, kappa=20.0), 64.0)
        c = np.array([3, 4, 5.0]); N = c.sum(); coef = math.lgamma(N + 1) - sum(math.lgamma(x + 1) for x in c)
        want = (dirichlet_multinomial.logpmf(c.astype(int), pred.par, int(N)) - coef) / N
        np.testing.assert_allclose(F.logscore(pred, c, "V-IMP"), want, atol=1e-9)

def test_band_coverage_equals_bruteforce_mass():
    for _ in range(40):
        a, b, n = float(rng.uniform(0.5, 30)), float(rng.uniform(0.5, 30)), int(rng.integers(1, 40))
        pmf = betabinom.pmf(np.arange(n + 1), n, a, b); q10, q50, q90 = F.share_quantiles(pmf)
        lo, hi = round(q10 * n), round(q90 * n); mass = pmf[lo:hi + 1].sum()
        # smallest k with cdf>=q (re-derived): both ends belong to the band, so mass >= 0.8 unless the tails are heavy
        cdf = np.cumsum(pmf); k10 = int(np.argmax(cdf >= 0.1 - 1e-12)); k90 = int(np.argmax(cdf >= 0.9 - 1e-12))
        assert (k10, k90) == (lo, hi); assert mass >= 0.8 - 1e-9 - pmf[lo] * 0, (mass, a, b, n)
        # empirical coverage by sampling
        s = betabinom.rvs(n, a, b, size=20000, random_state=int(rng.integers(1e9))); emp = np.mean((s >= lo) & (s <= hi)); assert abs(emp - mass) < 0.02

@pytest.mark.parametrize("kind", ["one_week", "missing_weeks", "all_same_yes", "all_same_no", "huge", "dropout", "empty_weeks_only", "single_rating"])
def test_fuzz_all_models_finite(kind):
    T = {"one_week": 1, "single_rating": 12}.get(kind, 20)
    n = rng.integers(1, 6, T).astype(float); y = np.minimum(n, rng.integers(0, 6, T)).astype(float)
    if kind == "missing_weeks": n[2:15:2] = 0; y[2:15:2] = 0
    if kind == "all_same_yes": y = n.copy()
    if kind == "all_same_no": y = np.zeros(T)
    if kind == "huge": n = n * 1e6; y = np.round(y * 1e6)
    if kind == "dropout": n[10:] = 0; y[10:] = 0
    if kind == "empty_weeks_only": n[:] = 0; y[:] = 0
    imp = np.stack([np.floor(y * 0.3), np.floor(y * 0.3), np.floor(y * 0.3)], axis=1)
    if kind == "single_rating": imp[:] = 0; imp[5, 2] = 1
    A = mkA(n, y, imp)
    for o_ in (1, T, T + 3):
      for o in ([o_] if o_ <= T else []):
        for target in F.TARGETS:
            for model, par in (("M1", dict(H=12.0, kappa=20.0)), ("M2a", dict(H=6.0, kappa=6.0, kappa_p=10.0)), ("M2b", dict(H=12.0, kappa=20.0, kappa_s=40.0)), (F.F6, {})) + tuple((b, {}) for b in F.BASELINES):
                for h in (4, 8):
                    for phi in (8.0, 64.0, F.INF):
                        try: p = F.predict(model, A, o, h, target, par, phi, pi_school=None)
                        except Exception as e: pytest.fail(f"{kind} o={o} {target} {model} h={h} phi={phi}: {type(e).__name__} {e}")
                        m = p.mean(); assert np.all(np.isfinite(m)) and abs(m.sum() - 1) < 1e-9, (kind, o, target, model)
                        j = F.event_index(target); pm = p.marginal_pmf(7, j); assert np.all(np.isfinite(pm)) and abs(pm.sum() - 1) < 1e-6
                        q = F.share_quantiles(pm); assert 0 <= q[0] <= q[1] <= q[2] <= 1
        ok, prog = F.unlocked(A, o_, "V-USE", 4); assert isinstance(ok, bool)

@pytest.mark.xfail(strict=True, reason='tester defect 23-P1: predict() raises when origin > weeks of data while unlocked() pads')
def test_predict_with_origin_beyond_data_is_inconsistent_with_unlocked():
    """unlocked()/data_volume() pad weeks after the data (stale teacher) but predict() raises for o > T: latent API inconsistency (the app's JS pads)."""
    A = mkA(np.array([3., 4, 5, 3, 4, 5, 3, 4, 5, 3, 4, 5]), np.array([1., 2, 2, 1, 2, 2, 1, 2, 2, 1, 2, 2]))
    assert F.unlocked(A, 14, "V-USE", 4)[0] is False
    F.predict("M1", A, 14, 4, "V-USE", dict(H=12.0, kappa=20.0), 64.0)

def test_gates_closed_never_display():
    rule = {t: {"4": dict(W=10, S8=15, R12=15), "8": dict(W=10, S8=15, R12=15)} for t in F.TARGETS}
    sel = {"model": F.F6, "params": dict(phi4=32.0, phi8=16.0)}
    seen_open = seen_closed = 0
    for _ in range(300):
        n, y, imp = rand_tab(int(rng.integers(1, 30)));
        if rng.random() < 0.3: n[-int(rng.integers(1, 5)):] = 0; y[-int(rng.integers(1, 5)):] = 0
        y = np.minimum(y, n); A = mkA(n, y, np.minimum(imp, y[:, None])); o = len(n) + int(rng.integers(0, 3))
        ok, prog = F.unlocked(A, o, "V-USE", 4, rule)
        for v in (None, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"):
            r = F.display_forecast(A, o, "V-USE", 4, v, rule, sel)
            if v in (None, "DROP-FORECAST") or not ok: assert r is None, (v, ok)
            else: assert r is not None; seen_open += 1
            if not ok: seen_closed += 1
        # explicit independent rule: W>=10 weeks with sessions, S8>=15 in last 8 weeks, fresh
        nn = np.concatenate([n, np.zeros(max(0, o - len(n)))]); W = (nn > 0).sum(); S8 = nn[max(0, o - 8):o].sum()
        L = len(nn); eff = [t for t in range(L) if not (nn[t] == 0 and (nn[t + 1:] > 0).any())]; fr = any(nn[t] > 0 for t in eff[-2:])
        assert ok == (W >= 10 and S8 >= 15 and fr), (W, S8, fr, ok)
    assert seen_open > 5 and seen_closed > 5

def indep_verdict(c):
    # 20b section 8, written independently
    if c.get("rule_never") or c["d"] is None or c["d"] != c["d"]: return "DROP-FORECAST"
    pw = c["per_world_d"]
    s1 = c["d"] >= 0.02 and c["lo"] > 0 and sum(x > 0 for x in pw) >= 4
    s2 = c["d"] >= 0 and c["lo"] >= -0.01 and sum(x >= -0.01 for x in pw) >= 4
    k1 = 0.73 <= c["cov80"] <= 0.87 and 0.91 <= c["cov95"] <= 0.985 and all(0.68 <= x <= 0.92 for x in c["cov80_by_world"])
    r1 = c["ece"] <= 0.05 and 0.8 <= c["slope"] <= 1.2; u1 = c["n_units"] >= 250 and c["n_teachers"] >= 100; n = c["nf1"] and c["nf2"]
    if s1 and k1 and r1 and u1 and n: return "ADOPT"
    if k1 and n and s2: return "KEEP-EXPERIMENTAL"
    return "DROP-FORECAST"

def test_drop_verdict_logic_matches_20b_including_boundaries():
    edge = [0.0, 0.02, 0.019999, -0.01, -0.0100001, 0.05]
    cnt = {"ADOPT": 0, "KEEP-EXPERIMENTAL": 0, "DROP-FORECAST": 0}
    for _ in range(4000):
        c = dict(d=float(rng.choice(edge + [rng.normal(0, 0.03)])), lo=float(rng.choice(edge + [rng.normal(0, 0.03)])), per_world_d=[float(rng.choice(edge + [rng.normal(0, 0.03)])) for _ in range(5)],
                 cov80=float(rng.choice([0.73, 0.87, 0.7299, 0.8701, rng.uniform(0.7, 0.9)])), cov95=float(rng.choice([0.91, 0.985, 0.9099, 0.9851, rng.uniform(0.9, 0.99)])),
                 cov80_by_world=[float(rng.choice([0.68, 0.92, 0.6799, 0.9201, rng.uniform(0.66, 0.94)])) for _ in range(5)], ece=float(rng.choice([0.05, 0.0501, 0.02])), slope=float(rng.choice([0.8, 1.2, 0.7999, 1.2001, 1.0])),
                 n_units=int(rng.choice([249, 250, 600])), n_teachers=int(rng.choice([99, 100, 120])), nf1=bool(rng.random() < 0.9), nf2=bool(rng.random() < 0.9), rule_never=bool(rng.random() < 0.03))
        if rng.random() < 0.4: c.update(rule_never=False, nf1=True, nf2=True, n_units=600, n_teachers=120, ece=0.02, slope=1.0, cov80=0.8, cov95=0.95, cov80_by_world=[0.8] * 5, d=float(rng.choice([0.03, 0.02, 0.0, 0.019999])), lo=float(rng.choice([0.001, 0.0, -0.005, -0.0100001])), per_world_d=[float(rng.choice([0.01, 0.01, 0.01, 0.01, -0.02, 0.0])) for _ in range(5)])
        got = F.verdict(c)["verdict"]; want = indep_verdict(c); cnt[want] += 1; assert got == want, (got, want, c)
    assert all(v > 20 for v in cnt.values()), cnt
    assert F.verdict(dict(rule_never=True, d=0.1))["verdict"] == "DROP-FORECAST" and F.verdict(dict(d=float("nan")))["verdict"] == "DROP-FORECAST"

def test_horizon_rule():
    V = {"V-USE|4": "KEEP-EXPERIMENTAL", "V-USE|8": "ADOPT"}; assert F.horizon_ok(V, "V-USE", 8) is False and F.horizon_ok(V, "V-USE", 4) is True
    V = {"V-USE|4": "DROP-FORECAST", "V-USE|8": "KEEP-EXPERIMENTAL"}; assert F.horizon_ok(V, "V-USE", 8) is False

def test_app_permission_table():
    for v in (None, "DROP-FORECAST", "KEEP-EXPERIMENTAL", "ADOPT"):
        r = F.app_permission(v, {"trend": True, "level": True, "dose": True}, False); assert r["show_band"] == (v in ("KEEP-EXPERIMENTAL", "ADOPT")); assert all(r["claims"][k] == (v == "ADOPT") for k in r["claims"])
        s = F.app_permission(v, {"trend": True}, True); assert s["show_band"] and s["ribbon"] == "SYNTHETIC" and not any(s["claims"].values()); assert (s["tag"] != "") == (v not in ("KEEP-EXPERIMENTAL", "ADOPT"))

def test_determinism_of_claims_and_display():
    n, y, imp = rand_tab(24); cnt = F.target_counts(F.pooled(mkA(n, y, imp)), "V-USE")
    a = F.trend_claim(cnt, 24, "V-USE", 0.4); np.random.seed(1); b = F.trend_claim(cnt, 24, "V-USE", 0.4); np.random.seed(99); c = F.trend_claim(cnt, 24, "V-USE", 0.4)
    assert json.dumps(a, default=str) == json.dumps(b, default=str) == json.dumps(c, default=str)

def test_cli_refuses_registered_seeds_without_final_and_final_checks_hashes(tmp_path):
    env = dict(os.environ, PYTHONPATH=os.path.join(ROOT, "src"))
    for args in (["generate", "--v6", "--seed", "7101", "--out", str(tmp_path / "o")], ["analyze", "--v6", "--seed", "7102", "--out", str(tmp_path / "o"), "--results", str(tmp_path / "r")], ["generate", "--v6", "--null-seed", "7199", "--seed", "7001", "--out", str(tmp_path / "o2")]):
        r = subprocess.run([sys.executable, "-m", "rcl.cli"] + args, cwd=ROOT, env=env, capture_output=True, text=True, timeout=120)
        assert r.returncode != 0 and "refusing registered seeds" in (r.stderr + r.stdout), (args, r.stdout[-200:], r.stderr[-300:])
    assert not (tmp_path / "o").exists() or not any((tmp_path / "o").iterdir())
    # guard function against a tampered copy (no evaluation is run)
    for tamper in ("selection", "mindata", "v5file", "no_amendment"):
        t = tmp_path / tamper; (t / "docs").mkdir(parents=True); (t / "results_v6" / "dev").mkdir(parents=True); (t / "src" / "rcl").mkdir(parents=True)
        shutil.copy(os.path.join(ROOT, "docs/20b_V6_PREREGISTRATION.md"), t / "docs"); 
        for f in ("selection.json", "mindata_rule.json"): shutil.copy(os.path.join(ROOT, "results_v6/dev", f), t / "results_v6/dev")
        for f in D.V5_FROZEN: shutil.copy(os.path.join(ROOT, "src/rcl", f), t / "src/rcl")
        D.check_amendment_m(str(t))                                   # untouched copy passes
        if tamper == "selection": (t / "results_v6/dev/selection.json").write_text((t / "results_v6/dev/selection.json").read_text().replace("32.0", "33.0", 1))
        if tamper == "mindata": (t / "results_v6/dev/mindata_rule.json").write_text((t / "results_v6/dev/mindata_rule.json").read_text() + " ")
        if tamper == "v5file": (t / "src/rcl" / D.V5_FROZEN[0]).write_text((t / "src/rcl" / D.V5_FROZEN[0]).read_text() + "\n#")
        if tamper == "no_amendment": (t / "docs/20b_V6_PREREGISTRATION.md").write_text((t / "docs/20b_V6_PREREGISTRATION.md").read_text().replace("Amendment M (dated", "Amendment X (dated"))
        with pytest.raises(SystemExit): D.check_amendment_m(str(t))

def test_final_guard_does_not_pin_v6_source_files():
    """Documents a gap: the guard checks the v5 frozen files and the two JSON hashes only; v6 source edits after the freeze pass the guard."""
    import inspect; src = inspect.getsource(D.check_amendment_m)
    assert "forecast_v6" not in src and "sha256_20b" not in src and "manifest" not in src   # passes today: nothing pins v6 code, 20b text or the registered data manifest
