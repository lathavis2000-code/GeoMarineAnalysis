"""Tests for the v3 extended-field modules (SYNTHETIC prototype; docs/10, docs/10b)."""
import os

import numpy as np
import pandas as pd
import pytest

from rcl import arr_ext, evaluate_ext, portfolio_ext, resilience_ext, synth_ext as X
from rcl.arr_real import ARRParamsReal
from rcl.ingest import REAL_COLUMNS, EXT_COLUMNS, read_ai_class_log
from rcl.ingest_ext import load_extended
from rcl.portfolio_real import PrioParamsReal

ROOT = os.path.join(os.path.dirname(__file__), "..")


@pytest.fixture(scope="module")
def world():
    return X.generate_world(9501, n_classrooms=36, weeks=16)


@pytest.fixture(scope="module")
def dsdir(tmp_path_factory, world):
    d = str(tmp_path_factory.mktemp("v3"))
    X.write_world(d, world, grid=[X.PRIMARY, (1.0, 0.0), X.ABLATION])
    return d


# ---------------- generator ----------------
def test_old_seed_3101_byte_identical():
    ref = os.path.join(ROOT, "data_v2", "seed_3101", "ai_class_log.csv")
    if not os.path.exists(ref):
        pytest.skip("data_v2 not present")
    from rcl.synth import generate
    log = generate(seed=3101, n_classrooms=144, weeks=36)[0]
    got = log.to_csv(index=False, lineterminator="\n")
    assert got == open(ref, newline="").read()


def test_world_is_deterministic_and_grid_independent(world):
    w2 = X.generate_world(9501, n_classrooms=36, weeks=16)
    pd.testing.assert_frame_equal(world["sessions"], w2["sessions"])
    a, b = X.report_extended(world, 0.5, 0.1), X.report_extended(world, 0.5, 0.1)
    pd.testing.assert_frame_equal(a, b)
    c = X.report_extended(world, 0.8, 0.0)
    # the non-reporting columns do not depend on the grid cell
    cols = [x for x in X.REAL_COLUMNS]
    pd.testing.assert_frame_equal(a[cols], c[cols])
    assert (a.session_id == c.session_id).all()


def test_core_view_is_the_11_column_contract(dsdir):
    p = os.path.join(dsdir, "core", "seed_9501", "ai_class_log.csv")
    assert open(p).readline().strip() == ",".join(REAL_COLUMNS)
    df, rep = read_ai_class_log(p)
    assert rep.n_rows_rejected == 0 and rep.n_warnings == 0, rep.summary()
    ext = pd.read_csv(os.path.join(dsdir, "ext_r50_w10", "seed_9501", "ai_class_log_extended.csv"), dtype=str, keep_default_na=False)
    assert len(df) == (ext.session_id == "1").sum()          # first session per class+date only
    assert not os.path.exists(os.path.join(dsdir, "ext_r50_w10", "seed_9501", "ai_class_log.csv"))


def test_extended_file_loads_and_keeps_both_axes(dsdir):
    p = os.path.join(dsdir, "ext_r50_w10", "seed_9501", "ai_class_log_extended.csv")
    assert open(p).readline().strip() == ",".join(REAL_COLUMNS + EXT_COLUMNS)
    log, rep = read_ai_class_log(p)[0], read_ai_class_log(p)[1]
    assert rep.n_rows_rejected == 0
    assert log.groupby(["class", "date"]).session_id.max().max() >= 2        # several sessions per day exist
    ext, rep2, _ = load_extended(p)
    stu = ext[ext.ai_use == "students"]
    tea = ext[ext.ai_use == "teacher"]
    assert stu.minutes.notna().mean() > 0.5 and tea.und_score.notna().mean() > 0.5   # recovered by ingest_ext
    assert log[log.ai_use == "students"].minutes.isna().all()                 # the stock loader drops them
    assert ext[ext.ai_use == "none"].minutes.isna().all()
    assert len(ext) == len(log)


def test_tags_are_true_events_when_reporting_is_clean(world):
    ext = X.report_extended(world, 0.8, 0.0)
    s = world["sessions"]
    for chip, col in (("ai_free_by_design", "ev_free"), ("redesigned_assessment", "ev_red"), ("tried_new_workflow", "ev_trial")):
        tagged = ext.arr_tags.str.contains(chip).to_numpy()
        assert not (tagged & ~s[col].to_numpy()).any()                      # no spurious tag at w = 0
        assert tagged.sum() > 0
    none = X.report_extended(world, 0.0, 0.0)
    assert (none.arr_tags == "").all() and not (none.tool_problem == "yes").any()   # r = 0: chips absent


def test_wrong_rate_creates_wrong_tags(world):
    s = world["sessions"]
    ext = X.report_extended(world, 0.8, 0.2)
    bad = sum((ext.arr_tags.str.contains(c).to_numpy() & ~s[col].to_numpy()).sum()
              for c, col in (("ai_free_by_design", "ev_free"), ("redesigned_assessment", "ev_red"), ("tried_new_workflow", "ev_trial")))
    assert bad > 0


def test_null_world_has_no_planted_classes():
    w = X.generate_world(9502, null=True, n_classrooms=24, weeks=10)
    t = w["truth"]
    assert not (t.avoid.any() or t.resist.any() or t.recover.any())
    assert (w["cells"].true_roi == 0).all()


def test_cell_truth_has_both_axes(world):
    c = world["cells"]
    assert c.true_time.notna().all() and c.true_delta.notna().all()
    assert abs(c.true_roi.mean()) < 0.5 and c.true_roi.std() > 0.3


# ---------------- extended rules on hand-built logs ----------------
def _log(n_classes=30, n=60, seed=0, special=None):
    special = special or {}
    rows = []
    for ci in range(n_classes):
        cid = f"C{ci:02d}"
        spec = special.get(cid, {})
        for i in range(n):
            ai = ("teacher", "none", "both", "none")[(i + ci) % 4]       # identical peers: no chance flags
            r = dict(classroom_id=cid, grade_band="6-8", subject="ELA", date=pd.Timestamp("2025-09-01") + pd.Timedelta(days=i),
                     session_id=1, ai_use=ai, t_codes=("plan",) if ai in ("teacher", "both") else (),
                     s_codes=("explain",) if ai == "both" else (), minutes=10.0 if ai != "none" else np.nan,
                     und_score=(1.0, 0.0, 0.0, -1.0, 0.0)[(i + ci) % 5] if ai != "none" else np.nan,
                     flag="none", arr_tags=(), assessment_mode="", concern_resolved="", tool_problem="")
            if spec.get("free") and i % 2 == 0:
                r.update(ai_use="none", t_codes=(), s_codes=(), minutes=np.nan, und_score=np.nan, arr_tags=("ai_free_by_design",))
            if spec.get("redesign") and i % 6 == 0:
                r.update(assessment_mode="redesigned")
            if spec.get("trial") and ai != "none" and i % 3 == 0:
                r.update(arr_tags=("tried_new_workflow",))
            rows.append(r)
    log = pd.DataFrame(rows)
    log["week"] = 1 + (log.date - log.date.min()).dt.days // 7
    return log


FAST = arr_ext.ARRParamsExt(base=ARRParamsReal(n_perm=99))


def test_avoidance_from_free_chips():
    f = arr_ext.classify_arr_ext(_log(special={"C03": dict(free=True)}), FAST).set_index("classroom_id")
    assert f.loc["C03", "is_A"] and f.is_A.sum() == 1


def test_resistance_from_redesigned_assessments():
    f = arr_ext.classify_arr_ext(_log(special={"C04": dict(redesign=True)}), FAST).set_index("classroom_id")
    assert f.loc["C04", "is_R"] and f.is_R.sum() == 1


def test_resistance_vetoed_by_hindered_outcomes():
    log = _log(special={"C04": dict(redesign=True)})
    m = (log.classroom_id == "C04") & log.und_score.notna()
    log.loc[m, "und_score"] = -1.0
    f = arr_ext.classify_arr_ext(log, FAST).set_index("classroom_id")
    assert not f.loc["C04", "is_R"]


def test_recovery_from_trial_chips_and_veto_by_unresolved_answers():
    f = arr_ext.classify_arr_ext(_log(special={"C05": dict(trial=True)}), FAST).set_index("classroom_id")
    assert f.loc["C05", "is_Rec"] and f.is_Rec.sum() == 1
    log = _log(special={"C05": dict(trial=True)})
    idx = log.index[log.classroom_id == "C05"][:6]
    log.loc[idx, ["flag", "concern_resolved"]] = [["good", "no"]] * 6
    f2 = arr_ext.classify_arr_ext(log, FAST).set_index("classroom_id")
    assert not f2.loc["C05", "is_Rec"]


def test_no_flags_without_extended_signal():
    f = arr_ext.classify_arr_ext(_log(), FAST)
    assert not f[["is_A", "is_R", "is_Rec"]].any().any()


def test_tool_problem_sequence_feature():
    g = pd.DataFrame(dict(flag=["none", "good", "none", "none", "none", "none"],
                          concern_resolved=[""] * 6, tool_problem=["yes", "no", "yes", "", "", ""]))
    assert arr_ext._seq_features(g, 4) == (2, 1)


# ---------------- resilience and portfolio ----------------
def test_resolution_events_answers_and_fallback():
    g = pd.DataFrame(dict(date=pd.date_range("2025-09-01", periods=8), session_id=1,
                          flag=["concern", "good", "none", "none", "concern", "good", "none", "none"],
                          concern_resolved=["", "no", "", "", "", "yes", "", ""],
                          tool_problem=["", "", "", "", "", "", "yes", ""]))
    n_e, n_r = resilience_ext.resolution_events(g, 4)
    assert n_e == 3 and n_r == 1            # first concern answered "no", second "yes", tool problem unresolved
    g2 = g.assign(concern_resolved=[""] * 8)
    assert resilience_ext.resolution_events(g2, 4) == (3, 2)   # unanswered good flags count (sequence fallback)


def test_portfolio_scores_both_axes_for_every_cell():
    rows = []
    for i in range(12):
        rows.append(dict(subject="ELA", grade_band="6-8", ai_use="students", t_codes=(), s_codes=("explain",),
                         minutes=8.0, und_score=1.0, week=1))
        rows.append(dict(subject="ELA", grade_band="6-8", ai_use="teacher", t_codes=("plan",), s_codes=(),
                         minutes=20.0, und_score=0.0, week=1))
    t = portfolio_ext.practice_table_ext(pd.DataFrame(rows), PrioParamsReal())
    s = t[(t.purpose == "s:explain") & (t.subject == "ELA") & (t.grade_band == "6-8")].iloc[0]
    p = t[(t.purpose == "t:plan") & (t.subject == "ELA") & (t.grade_band == "6-8")].iloc[0]
    assert s.n_time == 12 and s.n_uc == 12 and p.n_time == 12 and p.n_uc == 12
    assert s.time_mean == 8.0 and p.uc_mean == 0.0 and len(t) == 306


# ---------------- paired statistics and verdicts ----------------
def _m(f1, sp, jac, fl=(0.5, 0.5, 0.5)):
    return dict(arr=dict(macro_f1=f1, avoidance=dict(f1=fl[0]), resistance=dict(f1=fl[1]), recovery=dict(f1=fl[2])),
                resilience=dict(spearman_theta=sp, spearman_theta_U_adj=sp), portfolio=dict(pipeline=dict(jaccard_oracle=jac, gain_captured=0.6)),
                bleached=dict(precision=0.8, recall=0.7))


def test_paired_table_and_thresholds():
    ext = {f"seed_{i}": _m(0.6 + 0.01 * i, 0.55, 0.45) for i in range(5)}
    csv = {f"seed_{i}": _m(0.3, 0.40, 0.44) for i in range(5)}
    t = evaluate_ext.paired_table(ext, csv).set_index("metric")
    assert t.loc["macro_f1", "passed"] and abs(t.loc["macro_f1", "mean_diff"] - 0.32) < 1e-9
    assert t.loc["spearman_theta", "passed"]
    assert not t.loc["jaccard_oracle", "passed"]          # +0.01 < +0.03 minimum
    # CI uses t (df = n-1): mean +/- 2.776 sd / sqrt(5)
    d = np.array([0.30 + 0.01 * i for i in range(5)])
    assert abs(t.loc["macro_f1", "ci95_lo"] - (d.mean() - 2.7764451 * d.std(ddof=1) / np.sqrt(5))) < 1e-6


def test_noisy_difference_fails_ci_rule():
    ext = {f"s{i}": _m(0.3 + x, 0.5, 0.45) for i, x in enumerate([0.4, -0.2, 0.3, -0.1, 0.2])}
    csv = {f"s{i}": _m(0.3, 0.5, 0.45) for i in range(5)}
    t = evaluate_ext.paired_table(ext, csv).set_index("metric")
    assert t.loc["macro_f1", "mean_diff"] >= 0.10 and not t.loc["macro_f1", "passed"]   # CI lower bound <= 0


def test_verdict_and_robustness_rules():
    crit_pass = [dict(name="mean ARR macro F1", passed=True), dict(name="min Spearman(score, theta)", passed=True),
                 dict(name="mean Jaccard with oracle", passed=True)]
    good = pd.DataFrame([dict(id="P1", metric="macro_f1", passed=True, mean_diff=.3, ci95_lo=.1),
                         dict(id="P2", metric="spearman_theta", passed=True, mean_diff=.1, ci95_lo=.05),
                         dict(id="P3", metric="jaccard_oracle", passed=True, mean_diff=.1, ci95_lo=.05)])
    assert evaluate_ext.overall_verdict(good, crit_pass).startswith("V-A")
    assert evaluate_ext.overall_verdict(good, crit_pass[:2] + [dict(name="mean Jaccard with oracle", passed=False)]).startswith("V-B")
    none = good.assign(passed=False, mean_diff=-0.1)
    assert evaluate_ext.overall_verdict(none, crit_pass).startswith("V-D")
    assert evaluate_ext.robustness({(0.5, 0.1): True, (0.8, 0.0): True, (0.2, 0.0): False}) == "robust"
    assert evaluate_ext.robustness({(0.5, 0.1): False, (0.8, 0.0): True}) == "fragile"
    assert evaluate_ext.robustness({(0.5, 0.1): True, (0.8, 0.1): False}) == "moderate"
    assert evaluate_ext.min_rate_p1({(0.2, 0.0): False, (0.5, 0.0): True, (0.8, 0.0): True}) == {"w=0.00": 0.5}


# ---------------- end to end (tiny) ----------------
def test_cli_extended_generate_and_analyze_smoke(tmp_path):
    from rcl.cli import main
    out, res = str(tmp_path / "d"), str(tmp_path / "r")
    main(["generate", "--extended", "--seed", "9601", "--null-seed", "9699", "--n-classrooms", "40", "--weeks", "14", "--out", out])
    assert os.path.exists(os.path.join(out, "core", "seed_9601", "ai_class_log.csv"))
    assert os.path.exists(os.path.join(out, "ext_r50_w10", "null_seed_9699", "ai_class_log_extended.csv"))
    main(["analyze", "--extended", "--out", out, "--results", res, "--seed", "9601", "--null-seed", "9699",
          "--only-seeds", "--draws", "30", "--sens-draws", "30", "--no-figs"])
    assert os.path.exists(os.path.join(res, "summary.json"))
    assert os.path.exists(os.path.join(res, "ext_r50_w10", "paired.csv"))
    assert os.path.exists(os.path.join(res, "csv_only", "seed_9601", "metrics.json"))
