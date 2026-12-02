"""v6 evaluation, generator identity, CLI guards, Amendment M mechanics, mutation and null-world behaviour (SYNTHETIC)."""
import hashlib
import json
import os
import shutil

import numpy as np
import pandas as pd
import pytest
from scipy import stats

from rcl import devstudy_v6 as D
from rcl import evaluate_v6 as E
from rcl import forecast_v6 as F
from rcl import synth_v5 as S5
from rcl import synth_v6 as S6
from rcl.cli import main
from rcl.forecast_v6 import CI, K, INF

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))


def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


# ---------------------------------------------------------------------------------------------------------
# generator: old seeds stay byte-identical
# ---------------------------------------------------------------------------------------------------------
V5_HASHES = {("seed_6001", "T000.csv"): "49f880f7c7a01b1d6ee1570834a862c3e91973c566cd81e2960fba941a5cd0b5",
             ("seed_6001", "T001.csv"): "76633a1f567d3c9e4f893647e68550b104ea7d0ba0b05a8bd5a9146ea144032a",
             ("seed_6003", "T002.csv"): "d53bd1abceeae53e70a5bec0c722a51af12dc7145d53937bcb4511abc69cb542",
             ("null_seed_6099", "T001.csv"): "e04549c5e37bedcc80c8d0272071b78b75d1d4f85144ce5406e2308421087982"}


def test_v5_generator_output_is_byte_identical_for_old_seeds(tmp_path):
    out = str(tmp_path / "g")
    for s, null in ((6001, False), (6003, False), (6099, True)):
        S5.write_world(out, S5.generate_world(s, null, 3))
    for (d, f), h in V5_HASHES.items():
        assert sha(os.path.join(out, d, "teachers", f)) == h, (d, f)
        ref = os.path.join(ROOT, "data_v5", "dev", d, "teachers", f)
        if os.path.exists(ref):
            assert sha(ref) == h


def test_v6_wrapper_writes_the_same_bytes_as_v5_generator(tmp_path):
    a, b = str(tmp_path / "a"), str(tmp_path / "b")
    S6.generate_all_v6(a, [7001], 7099, 3, 3, log=lambda *_: None)
    S5.write_world(b, S5.generate_world(7001, False, 3))
    S5.write_world(b, S5.generate_world(7099, True, 3))
    for d in ("seed_7001", "null_seed_7099"):
        for root, _, files in os.walk(os.path.join(b, d)):
            for f in files:
                p = os.path.join(root, f)
                assert sha(p) == sha(p.replace(b, a)), p


def test_generation_is_deterministic():
    w1, w2 = S5.generate_world(7002, False, 4), S5.generate_world(7002, False, 4)
    for t in range(4):
        assert w1["sessions"][t].equals(w2["sessions"][t])


# ---------------------------------------------------------------------------------------------------------
# CLI guards
# ---------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("seed", ["7101", "7105", "7199"])
def test_cli_refuses_registered_seeds_without_final(seed, tmp_path):
    with pytest.raises(SystemExit) as e:
        main(["generate", "--v6", "--seed", seed, "--null-seed", "-1", "--out", str(tmp_path / "x")])
    assert "refusing registered seeds" in str(e.value)
    with pytest.raises(SystemExit) as e:
        main(["analyze", "--v6", "--seed", "7101", "--null-seed", seed, "--out", str(tmp_path / "x"), "--results", str(tmp_path / "r")])
    assert "refusing registered seeds" in str(e.value)
    assert not os.path.exists(tmp_path / "x")


def test_final_requires_amendment_m_and_matching_hashes(tmp_path):
    root = str(tmp_path / "root")
    os.makedirs(os.path.join(root, "docs"))
    os.makedirs(os.path.join(root, "results_v6", "dev"))
    os.makedirs(os.path.join(root, "src"))
    shutil.copytree(os.path.join(ROOT, "src", "rcl"), os.path.join(root, "src", "rcl"),
                    ignore=shutil.ignore_patterns("__pycache__"))
    pre = os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(pre).read()
    k = txt.find("### 15.2 Amendment M")
    base = txt if k < 0 else txt[:k]                                        # the frozen text without any amendment
    open(os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md"), "w").write(base)
    for f in ("selection.json", "mindata_rule.json"):
        shutil.copy(os.path.join(ROOT, "results_v6", "dev", f), os.path.join(root, "results_v6", "dev", f)) \
            if os.path.exists(os.path.join(ROOT, "results_v6", "dev", f)) else None
    if not os.path.exists(os.path.join(root, "results_v6", "dev", "selection.json")):
        pytest.skip("dev study not run yet")
    with pytest.raises(SystemExit) as e:
        D.check_amendment_m(root)
    assert "Amendment M is not appended" in str(e.value)
    D.append_amendment_m(root, date_str="2026-12-01")
    with pytest.raises(SystemExit):
        D.append_amendment_m(root)                                          # only once
    payload = D.check_amendment_m(root)
    assert set(payload["chosen_model"]) == set(F.TARGETS) and "sha256_src" in payload
    # the frozen text above section 15 is untouched
    assert open(os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")).read().startswith(base)
    # tampering with a frozen JSON breaks the check
    p = os.path.join(root, "results_v6", "dev", "mindata_rule.json")
    open(p, "a").write(" ")
    with pytest.raises(SystemExit) as e:
        D.check_amendment_m(root)
    assert "does not match" in str(e.value)
    # and --final generation refuses (registered seeds, hash mismatch) through the CLI helper
    with pytest.raises(SystemExit):
        D.check_amendment_m(root)


def test_real_preregistration_frozen_text_hash_is_recorded_prefix():
    pre = open(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")).read()
    k = pre.find("### 15.2 Amendment M")
    frozen = pre if k < 0 else pre[:k].rstrip("\n") + "\n"
    assert hashlib.sha256(frozen.encode()).hexdigest() == "9749572c148fd935440d400ccb7f5c27a0af8d4cadf270504a54d3f314b60d94"
    assert "(none yet; the frozen text above, sections 0-15, is unedited by any later change)" in pre


# ---------------------------------------------------------------------------------------------------------
# small worlds
# ---------------------------------------------------------------------------------------------------------
@pytest.fixture(scope="module")
def small():
    return E.world_from_generated(S5.generate_world(7001, False, 9))


@pytest.fixture(scope="module")
def small_null():
    return E.world_from_generated(S5.generate_world(7099, True, 12))


SPEC_MIN = None


def _spec(model="M1", phi=32.0):
    par = dict(H=6.0, kappa=6.0, kappa_p=10.0, kappa_s=15.0, base="M1", phi4=phi, phi8=phi)
    base = {b: dict(phi4=32.0, phi8=32.0) for b in F.BASELINES}
    return {tg: dict(candidates={"M1": par, "M2a": par, "M2b": par}, baselines=base, chosen=model) for tg in F.TARGETS}


def test_loader_has_no_issues_and_series_match_table(small):
    assert small["n_issues"] == 0
    tid = sorted(small["S"])[0]
    A, tab = small["S"][tid]["A"], small["tables"][tid]
    assert A.shape[2] == K and int(A[:, :, CI["n"]].sum()) == int(tab["n"].sum()) and int(A[:, :, CI["y"]].sum()) == int(tab["y"].sum())
    total = sum(int(tab[c].sum()) for c in tab.columns if c.startswith("imp_"))
    assert int(A[:, :, [CI[f"imp_{k}"] for k in F.IMP3]].sum()) == total


def test_unit_rows_are_deterministic_and_complete(small):
    r1 = E.eval_rows([small], {20: (4, 8), 28: (4, 8)}, _spec(), None, 1)
    r2 = E.eval_rows([small], {20: (4, 8), 28: (4, 8)}, _spec(), None, 1)
    pd.testing.assert_frame_equal(r1, r2)
    assert set(r1.model) == {"M1", "M2a", "M2b", *F.BASELINES}
    assert set(r1.target) == set(F.TARGETS)
    assert (r1.n_obs >= 1).all() and np.isfinite(r1.ls).all()
    assert r1.cov80.dtype == bool


def test_mutation_of_phi_or_rule_changes_the_verdict_inputs(small):
    base = E.eval_rows([small], {24: (4,)}, _spec(phi=32.0), None, 1)
    mut = E.eval_rows([small], {24: (4,)}, _spec(phi=8.0), None, 1)
    a = base[(base.model == "M1") & (base.target == "V-USE")].ls.mean()
    b = mut[(mut.model == "M1") & (mut.target == "V-USE")].ls.mean()
    assert abs(a - b) > 1e-4
    rule1 = {tg: {"4": dict(W=8, S8=10, R12=5), "8": dict(W=8, S8=10, R12=5)} for tg in F.TARGETS}
    rule2 = {tg: {"4": dict(W=30, S8=10, R12=5), "8": None} for tg in F.TARGETS}
    assert E.shown_mask(base, rule1).sum() > 0
    assert E.shown_mask(base, rule2).sum() == 0                              # W >= 30 impossible at origin 24


def test_score_pred_calibrated_model_covers_about_80_percent():
    rng = np.random.default_rng(9)
    cov = []
    for i in range(1500):
        p = rng.beta(4, 6)
        n = int(rng.integers(20, 60))
        y = rng.binomial(n, p)
        r = E.score_pred(F.Pred("dm", np.array([4.0, 6.0])), np.array([y, n - y], float), "V-USE", f"k{i}")
        cov.append(r["cov80"])
    assert 0.77 < np.mean(cov) < 0.83


def test_clopper_pearson_upper_matches_scipy():
    for k, n in [(0, 200), (3, 200), (10, 450), (20, 300)]:
        ref = stats.beta.ppf(0.95, k + 1, n - k) if k < n else 1.0
        assert abs(E.clopper_pearson_upper(k, n) - ref) < 1e-6


def test_thin_training_is_consistent(small):
    A = small["S"][sorted(small["S"])[0]]["A"]
    B = E.thin_training(A, 24, ("q", 0.4), "k")
    assert (B[:, :24, CI["n"]] >= B[:, :24, CI["y"]]).all() and (B[:, :24] <= A[:, :24]).all()
    assert np.array_equal(B[:, 24:], A[:, 24:])
    assert np.array_equal(E.thin_training(A, 24, ("q", 0.4), "k"), B)
    W = E.thin_training(A, 24, ("window", 6), "k")
    assert W[:, :18].sum() == 0 and np.array_equal(W[:, 18:], A[:, 18:])
    assert F.data_volume(W, 24, "V-USE")["W"] <= 6


def test_calibrate_selection_pipeline_smoke(small, tmp_path):
    out = str(tmp_path / "sel")
    sel = D.calibrate([small], out, workers=1, log=lambda *_: None)
    s = json.load(open(os.path.join(out, "selection.json")))
    assert set(s["spec"]) == set(F.TARGETS) and all(s["targets"][t]["model"] in ("M1", "M2a", "M2b", "M3", "F6") for t in F.TARGETS)
    for tg in F.TARGETS:
        par = s["targets"][tg]["params"]
        assert "phi4" in par or "c" in par
        assert set(s["spec"][tg]["baselines"]) == set(F.BASELINES)
    # deterministic: same inputs give identical files
    out2 = str(tmp_path / "sel2")
    D.calibrate([small], out2, workers=1, log=lambda *_: None)
    assert sha(os.path.join(out, "selection.json")) == sha(os.path.join(out2, "selection.json"))


def test_rehearsal_summary_has_every_criterion(small, small_null, tmp_path):
    frozen = dict(selection=dict(spec=_spec("M1")), rule=dict(rule={tg: {"4": dict(W=8, S8=10, R12=8), "8": dict(W=8, S8=10, R12=8)}
                                                                      for tg in F.TARGETS}))
    out = str(tmp_path / "reh")
    summ = E.analyze_worlds([small], [small_null], frozen, out, workers=1, log=lambda *_: None)
    assert set(summ["verdicts"]) == {f"{t}|{h}" for t in F.TARGETS for h in (4, 8)}
    T = summ["targets"]["V-IMP|4"]
    for key in ("skill", "coverage", "reliability", "criteria", "verdict", "null_skill", "null_coverage", "others", "baselines"):
        assert key in T
    for k in ("S1", "S2", "K1", "R1", "U1", "N"):
        assert k in T["verdict"]
    assert os.path.exists(os.path.join(out, "summary.json")) and os.path.exists(os.path.join(out, "breakdowns.csv"))
    # mutation: a different phi changes d
    frozen2 = json.loads(json.dumps(frozen))
    for tg in F.TARGETS:
        frozen2["selection"]["spec"][tg]["candidates"]["M1"]["phi4"] = 8.0
    summ2 = E.analyze_worlds([small], [small_null], frozen2, str(tmp_path / "reh2"), workers=1, log=lambda *_: None)
    assert summ2["targets"]["V-USE|4"]["skill"]["d"] != summ["targets"]["V-USE|4"]["skill"]["d"]


def test_null_world_trend_claims_rarely_fire_with_permutation_calibration(small_null):
    rule = {tg: {"4": dict(W=8, S8=10, R12=5), "8": None} for tg in F.TARGETS}
    spec = _spec("M1")
    ch = {tg: "M1" for tg in F.TARGETS}
    rows = E.claim_rows(small_null, rule, spec, ch, None, origins=(24, 28, 32), structured=False)
    tr = rows[rows.claim == "trend"]
    assert len(tr) > 20
    assert tr.issued.mean() <= 0.10


def test_frozen_dev_files_are_sane_and_selection_rule_was_followed():
    dev = os.path.join(ROOT, "results_v6", "dev")
    if not os.path.exists(os.path.join(dev, "mindata_rule.json")):
        pytest.skip("dev study not run")
    sel = json.load(open(os.path.join(dev, "selection.json")))
    rule = json.load(open(os.path.join(dev, "mindata_rule.json")))
    for c in sel["comparisons"]:
        assert c["replaced"] == bool(c["diff"] > 0.005 and c["lo"] > 0)               # champion-challenger rule of 20b section 4
    for tg in F.TARGETS:
        ch = sel["spec"][tg]["chosen"]
        assert ch in sel["spec"][tg]["candidates"] and sel["targets"][tg]["model"] == ch
        for b in F.BASELINES:
            assert sel["spec"][tg]["baselines"][b]["phi4"] in [8, 16, 32, 64, 128, "inf"]
    # the rule is a conjunction of the grid values, one safety step above a feasible point, or 'never'
    G = F.FC6["RULE_GRID"]
    for tg in F.TARGETS:
        for h in ("4", "8"):
            r = rule["rule"][tg][h]
            f = rule["feasible_before_safety"][f"{tg}|{h}"]
            assert (r is None) == (f is None)
            if r is not None:
                assert r["W"] in G["W"] and r["S8"] in G["S8"] and r["W"] >= f["W"] and r["S8"] >= f["S8"]
                assert r["W"] == G["W"][min(G["W"].index(f["W"]) + 1, len(G["W"]) - 1)]
    # calibration sanity on dev: the shown V-IMP units have honest observed coverage and no harm in the dev null world
    if rule["rule"]["V-IMP"]["4"] is not None:
        sh = rule["rule_checks"]["V-IMP|4|structured"]["shown"]
        assert 0.74 <= sh["cov80"] <= 0.86 and 0.92 <= sh["cov95"] <= 0.98
        nl = rule["rule_checks"]["V-IMP|4|null"]["shown"]
        assert nl["d"] >= -0.01


def test_analyze_final_chain_runs_on_dev_worlds_after_amendment_m(tmp_path):
    """The registered entry point (Amendment M check, frozen constants, integrity record) exercised on DEV data only."""
    doc = open(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")).read()
    if "Amendment M (dated" not in doc:
        pytest.skip("Amendment M not appended yet")
    out = str(tmp_path / "final_smoke")
    os.makedirs(out)
    summ = E.analyze_final(os.path.join(ROOT, "data_v6", "dev"), out, [7001], 7099, workers=1, max_teachers=6, log=lambda *_: None)
    assert summ["integrity"]["v5_files_unchanged"] and len(summ["integrity"]["sha256_src"]) > 10
    assert set(summ["verdicts"]) == {f"{t}|{h}" for t in F.TARGETS for h in (4, 8)}
    assert os.path.exists(os.path.join(out, "summary.json"))


def test_a4_guard_checks_the_a4_hashes_and_needs_15_3_before_15_4(tmp_path):
    root = str(tmp_path / "root")
    os.makedirs(os.path.join(root, "docs"))
    os.makedirs(os.path.join(root, "results_v6", "dev"))
    os.makedirs(os.path.join(root, "src"))
    shutil.copytree(os.path.join(ROOT, "src", "rcl"), os.path.join(root, "src", "rcl"), ignore=shutil.ignore_patterns("__pycache__"))
    pre = os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")
    txt = open(pre).read()
    base = txt[:txt.find("### 15.2 Amendment M")]
    doc = os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    open(doc, "w").write(base)
    for f in ("selection.json", "mindata_rule.json"):
        if not os.path.exists(os.path.join(ROOT, "results_v6", "dev", f)):
            pytest.skip("dev study not run yet")
        shutil.copy(os.path.join(ROOT, "results_v6", "dev", f), os.path.join(root, "results_v6", "dev", f))
    D.append_amendment_m(root, date_str="2026-12-01")
    with pytest.raises(SystemExit) as e:                                       # 15.4 needs the 15.3 text first
        D.append_amendment_a4(root, "results")
    assert "15.3" in str(e.value)
    open(doc, "a").write("\n### 15.3 Amendment A4 (dated 2026-12-02; test stand-in)\n")
    with pytest.raises(SystemExit) as e:                                       # text without numbers: --final refuses
        D.check_amendment_m(root)
    assert "frozen numbers" in str(e.value)
    # the dev files change (the A4 re-run) -> the old Amendment M hashes no longer match, A4 numbers do
    p = os.path.join(root, "results_v6", "dev", "selection.json")
    open(p, "a").write("\n")
    D.append_amendment_a4(root, "results text", date_str="2026-12-02")
    with pytest.raises(SystemExit):
        D.append_amendment_a4(root, "again")                                   # only once
    out = D.check_amendment_m(root)
    assert out["_checked_against"] == "Amendment A4" and out["sha256_selection_json"] == sha(p)
    open(p, "a").write(" ")
    with pytest.raises(SystemExit) as e:
        D.check_amendment_m(root)
    assert "does not match the hash in Amendment A4" in str(e.value)
    assert open(doc).read().startswith(base)                                   # nothing above was edited


def test_real_20b_a4_text_precedes_numbers_and_earlier_text_is_untouched():
    pre = open(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")).read()
    if D.A4_MARK not in pre:
        pytest.skip("A4 numbers not appended yet")
    assert pre.index("### 15.2 Amendment M") < pre.index("Amendment A4 (dated") < pre.index(D.A4_MARK)


def test_a5_selection_adds_only_f6_and_a5_off_reproduces_a4(small, tmp_path):
    out_on, out_off = str(tmp_path / "on"), str(tmp_path / "off")
    on = D.calibrate([small], out_on, workers=1, log=lambda *_: None, a5=True)
    off = D.calibrate([small], out_off, workers=1, log=lambda *_: None, a5=False)
    for tg in F.TARGETS:
        assert ("F6" in on["spec"][tg]["candidates"]) == (tg in ("V-USE", "V-HEAVY"))      # V-IMP candidate set untouched
        assert "F6" not in off["spec"][tg]["candidates"]
    assert "amendment_a5" in on and "amendment_a5" not in off
    assert on["spec"]["V-IMP"] == off["spec"]["V-IMP"]
    for m in ("M1", "M2a", "M2b"):                                                          # old members: identical parameters
        for tg in ("V-USE", "V-HEAVY"):
            assert on["spec"][tg]["candidates"][m] == off["spec"][tg]["candidates"][m]
    # F6's phi equals the calibrated Trail6 phi (same procedure, same units, same rule) and its score equals Trail6's
    for tg in ("V-USE", "V-HEAVY"):
        assert on["spec"][tg]["candidates"]["F6"] == on["spec"][tg]["baselines"]["Trail6"]
        assert abs(on["ranking"][tg]["scores"]["F6"] - on["ranking"][tg]["scores"]["Trail6"]) < 1e-12


def test_a5_f6_skill_against_best_baseline_is_zero_when_trail6_is_best(small):
    spec = _spec("M1")
    for tg in ("V-USE", "V-HEAVY"):
        spec[tg]["candidates"]["F6"] = dict(phi4=32.0, phi8=16.0)
        spec[tg]["baselines"]["Trail6"] = dict(phi4=32.0, phi8=16.0)
    rows = E.eval_rows([small], {24: (4,)}, spec, None, 1, models=["F6"])
    for tg in ("V-USE", "V-HEAVY"):
        f6 = rows[(rows.target == tg) & (rows.model == "F6")].set_index(["world", "teacher", "origin"]).ls
        t6 = rows[(rows.target == tg) & (rows.model == "Trail6")].set_index(["world", "teacher", "origin"]).ls
        assert len(f6) and (f6 - t6.loc[f6.index]).abs().max() == 0.0


def test_a5_guard_checks_a5_hashes_and_needs_15_5_before_15_6(tmp_path):
    root = str(tmp_path / "root")
    os.makedirs(os.path.join(root, "docs"))
    os.makedirs(os.path.join(root, "results_v6", "dev"))
    os.makedirs(os.path.join(root, "src"))
    shutil.copytree(os.path.join(ROOT, "src", "rcl"), os.path.join(root, "src", "rcl"), ignore=shutil.ignore_patterns("__pycache__"))
    txt = open(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")).read()
    base = txt[:txt.find("### 15.2 Amendment M")]
    doc = os.path.join(root, "docs", "20b_V6_PREREGISTRATION.md")
    open(doc, "w").write(base)
    for f in ("selection.json", "mindata_rule.json"):
        if not os.path.exists(os.path.join(ROOT, "results_v6", "dev", f)):
            pytest.skip("dev study not run yet")
        shutil.copy(os.path.join(ROOT, "results_v6", "dev", f), os.path.join(root, "results_v6", "dev", f))
    D.append_amendment_m(root, date_str="2026-12-01")
    with pytest.raises(SystemExit):
        D.append_amendment_a5_text(root, "### 15.5 Amendment A5 (dated x)")             # needs the A4 numbers first
    open(doc, "a").write("\n### 15.3 Amendment A4 (dated 2026-12-02; stand-in)\n")
    D.append_amendment_a4(root, "r4", date_str="2026-12-02")
    with pytest.raises(SystemExit):
        D.append_amendment_a5(root, "r5")                                              # numbers before text
    D.append_amendment_a5_text(root, "### 15.5 Amendment A5 (dated 2026-12-02; stand-in)")
    with pytest.raises(SystemExit):
        D.append_amendment_a5_text(root, "again")
    with pytest.raises(SystemExit) as e:
        D.check_amendment_m(root)
    assert "15.6" in str(e.value)
    p = os.path.join(root, "results_v6", "dev", "selection.json")
    open(p, "a").write("\n")                                                           # the re-run changes the dev files
    D.append_amendment_a5(root, "results", date_str="2026-12-02")
    out = D.check_amendment_m(root)
    assert out["_checked_against"] == "Amendment A5" and out["sha256_selection_json"] == sha(p)
    assert out["product_label"]["V-USE"] in ("simple recent-average forecast", "recent weeks, carried forward")
    open(p, "a").write(" ")
    with pytest.raises(SystemExit) as e:
        D.check_amendment_m(root)
    assert "does not match the hash in Amendment A5" in str(e.value)
    # a registered results directory blocks any further amendment
    os.makedirs(os.path.join(root, "results_v6", "final"))
    with pytest.raises(SystemExit):
        D.append_amendment_a5_text(os.path.join(root), "x")


def test_real_20b_a5_text_precedes_numbers_and_earlier_text_is_untouched():
    pre = open(os.path.join(ROOT, "docs", "20b_V6_PREREGISTRATION.md")).read()
    if D.A5_MARK not in pre:
        pytest.skip("A5 numbers not appended yet")
    assert pre.index(D.A4_MARK) < pre.index(D.A5_TEXT_MARK) < pre.index(D.A5_MARK)
    assert "KEEP-EXPERIMENTAL (baseline product)" in pre and "ADOPT is impossible" in pre
    assert D.check_amendment_m(ROOT)["_checked_against"] == "Amendment A5"
