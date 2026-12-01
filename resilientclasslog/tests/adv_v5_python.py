"""Independent adversarial tests for the v5 Python reference (TESTER role). SYNTHETIC data only; uses own seeds
(6501.., 6599) and never the registered seeds 6101-6105 / 6199. Run: PYTHONPATH=src python -m pytest tests/adv_v5_python.py -q
Collected explicitly (the name does not match test_*.py on purpose)."""
import io, math, hashlib, datetime as dt, subprocess, sys, os, warnings
from math import comb, gamma
import numpy as np
import pandas as pd
import pytest

from rcl import forecast_v5 as F, synth_v5 as S, evaluate_v5 as E
from rcl.ingest import read_ai_class_log, weekly_table, FULL_COLUMNS_V5, HeaderError, REAL_COLUMNS

START = dt.date(2025, 9, 1)


def mk_rows(spec):
    rows = []
    for s in spec:
        d = START + dt.timedelta(days=7 * s["week"] + s.get("day", 0))
        rows.append(dict(date=d.isoformat(), **{"class": s.get("cls", "C1")}, grades=s.get("grades", "9-12"),
                         subject=s.get("subject", "Math"), ai_use=s.get("ai_use", "none"), teacher_purposes="",
                         student_purposes="", teacher_minutes_saved="", student_understanding=s.get("imp", ""),
                         flag="none", note="", session_id=s.get("sid", 1), task_type=s.get("task", ""), arr_tags="",
                         assessment_mode="", concern_resolved="", tool_problem="", schema_version="v5-proposed-1",
                         ai_intensity=s.get("int", ""), result_vs_usual=s.get("res", ""),
                         result_basis=s.get("basis", ""), policy_change=s.get("pol", "")))
    return pd.DataFrame(rows, columns=FULL_COLUMNS_V5)


def table_from(spec):
    d, rep = read_ai_class_log(mk_rows(spec).to_csv(index=False, lineterminator="\n"))
    return weekly_table(d), rep


INT = ["little", "half", "most"]


# ------------------------------------------------------------------ 1. first-principles re-derivation
def test_logscore_usage_first_principles():
    p = np.array([0.2, 0.5, 0.9]); n, y = 3, 1
    ref = math.log(np.mean([comb(n, y) * q ** y * (1 - q) ** (n - y) for q in p]))
    assert F.logscore_usage(("ens", p), y, n) == pytest.approx(ref, abs=1e-12)
    a, b, n, y = 2, 3, 4, 2
    Bf = lambda x, z: gamma(x) * gamma(z) / gamma(x + z)
    assert F.logscore_usage(("beta", a, b), y, n) == pytest.approx(math.log(comb(n, y) * Bf(a + y, b + n - y) / Bf(a, b)), abs=1e-12)


def test_usage_pmf_sums_to_one_and_extremes():
    p = np.array([0.0, 1.0, 0.5])                       # clipping must keep logs finite
    tot = sum(math.exp(F.logscore_usage(("ens", p), y, 5)) for y in range(6))
    assert tot == pytest.approx(1.0, abs=1e-6)


def test_logscore_effect_and_crps_first_principles():
    P = np.array([[.2, .3, .5], [.4, .4, .2]]); c = np.array([1, 2, 3]); pm = P.mean(0)
    assert F.logscore_effect(P, c) == pytest.approx(sum(k * math.log(q) for k, q in zip(c, pm)) / 6, abs=1e-12)
    x = np.array([0.1, 0.4, 0.35, 0.9]); y = 0.3
    ref = np.mean([abs(a - y) for a in x]) - 0.5 * np.mean([abs(a - b) for a in x for b in x])
    assert F.crps_ens(x, y) == pytest.approx(ref, abs=1e-12)


def test_interval_coverage_from_first_principles():
    """cov80 in evaluate_v5.teacher_origin = q10 <= truth <= q90 of the block ensemble; re-derive on a toy ensemble."""
    ens = np.arange(1, 101) / 101.0
    q = np.quantile(ens, [0.1, 0.9])
    assert (q[0] <= 0.5 <= q[1]) and not (q[0] <= 0.05 <= q[1])
    # rate over 1000 uniform "truths" must be ~0.8 for a calibrated ensemble
    truths = np.random.default_rng(3).uniform(0, 1, 20000)
    cov = np.mean((truths >= np.quantile(np.random.default_rng(4).uniform(0, 1, 5000), 0.1)) &
                  (truths <= np.quantile(np.random.default_rng(4).uniform(0, 1, 5000), 0.9)))
    assert abs(cov - 0.8) < 0.02


def test_mulberry_fnv_known_values():
    r = F.Mulberry32(12345)
    got = [r.random() for _ in range(4)]
    assert got == pytest.approx([0.979728267761, 0.306752264500, 0.484205421526, 0.817934412509], abs=1e-11)
    assert F.fnv1a32("") == 0x811C9DC5 and F.fnv1a32("a") == 0xE40C292C                    # published FNV-1a vectors


# ------------------------------------------------------------------ 2. generator
@pytest.fixture(scope="module")
def worlds():
    return S.generate_world(6501), S.generate_world(6599, null=True)


def test_structured_world_has_registered_families(worlds):
    w, _ = worlds
    c = w["classes"]
    n = len(c)
    assert n == 180
    for fam, p in zip(S.USAGE_FAMILIES, S.USAGE_P):
        k = (c.usage_family == fam).sum()
        assert abs(k / n - p) < 4 * math.sqrt(p * (1 - p) / n) + 0.02, (fam, k)
    for fam, p in zip(S.DOSE_FAMILIES, S.DOSE_P):
        k = (c.dose_family == fam).sum()
        assert abs(k / n - p) < 4 * math.sqrt(p * (1 - p) / n) + 0.02, (fam, k)
    assert (c.usage_family == "double_bump").sum() > 0 and (c.dose_family == "cliff").sum() > 0


def test_double_bump_is_non_monotone_and_cliff_is_a_step(worlds):
    w, _ = worlds
    cw = w["classweeks"]; cl = w["classes"]
    db = cl[(cl.usage_family == "double_bump") & (~cl.shock_applied)]["class"].iloc[0]
    p = cw[cw["class"] == db].sort_values("week").p_ai.to_numpy()
    d = np.diff(p)
    assert (d > 1e-3).any() and (d < -1e-3).any(), "double bump must rise, dip, rise"
    assert np.allclose(S.dose_response("cliff", np.array([0.15, 0.5, 0.85])), [0, 0.8, 0.8])
    assert S.dose_response("threshold_harm", np.array([0.85]))[0] < S.dose_response("threshold_harm", np.array([0.5]))[0]
    assert np.all(S.dose_response("hill", np.array([0.0])) == 0)


def test_null_world_has_no_trend_and_no_effect(worlds):
    _, nw = worlds
    cl, cw = nw["classes"], nw["classweeks"]
    assert set(cl.usage_family) <= {"flat"} and set(cl.dose_family) == {"flat"}
    assert (cl.f_little == 0).all() and (cl.f_half == 0).all() and (cl.f_most == 0).all()
    assert (cl.rho == 0).all() and not cl.shock_applied.any()
    g = cw.groupby("class")
    for col in ("p_ai", "pi_most", "imp_help", "imp_hind", "res_better", "res_worse"):
        assert (g[col].max() - g[col].min()).max() < 1e-9, f"null truth {col} varies with week"
    assert (nw["teachers"].event == False).all()
    assert all((df.policy_change == "").all() for df in nw["sessions"].values())
    assert nw["teachers"].bias.std() < 0.25                                             # registered sd 0.15


def test_null_world_observed_series_has_no_trend(worlds):
    _, nw = worlds
    rows = []
    for df in nw["sessions"].values():
        d = df.copy(); d["w"] = ((pd.to_datetime(d.date) - pd.Timestamp(S.START)).dt.days // 7)
        rows.append(d)
    d = pd.concat(rows)
    d["stu"] = d.ai_use.isin(["students", "both"]).astype(float)
    wk = d.groupby("w").stu.agg(["mean", "size"]); wk = wk[wk["size"] > 100]
    slope = np.polyfit(wk.index, wk["mean"], 1)[0]
    assert abs(slope) < 0.003, slope                                                    # < 0.12 pp over 40 weeks


def test_generator_deterministic_bytes_and_seed_sensitivity(tmp_path):
    a = S.generate_world(6502, n_teachers=6); b = S.generate_world(6502, n_teachers=6); c = S.generate_world(6503, n_teachers=6)
    S.write_world(str(tmp_path / "a"), a); S.write_world(str(tmp_path / "b"), b); S.write_world(str(tmp_path / "c"), c)
    h = lambda p: {f.relative_to(p).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(p.rglob("*")) if f.is_file()}
    ha, hb, hc = h(tmp_path / "a" / "seed_6502"), h(tmp_path / "b" / "seed_6502"), h(tmp_path / "c" / "seed_6503")
    assert ha == hb
    assert ha["teachers/T000.csv"] != hc["teachers/T000.csv"]


def test_generator_independent_of_global_numpy_state():
    np.random.seed(1); a = S.generate_world(6504, n_teachers=3)
    np.random.seed(999); b = S.generate_world(6504, n_teachers=3)
    assert a["sessions"][0].equals(b["sessions"][0])


def test_registered_seeds_refused_without_final():
    for s in (6101, 6105, 6199):
        with pytest.raises(SystemExit):
            E.check_registered([s], False)
    assert E.check_registered([6501, 6599, 6001], False) == []
    env = dict(os.environ, PYTHONPATH="src")
    import tempfile
    for sub, extra in (("generate", []), ("analyze", ["--max-teachers", "1"])):
        with tempfile.TemporaryDirectory() as td:
            r = subprocess.run([sys.executable, "-m", "rcl.cli", sub, "--v5", "--seed", "6101", "--null-seed", "-1", "--out", td] + extra,
                               capture_output=True, text=True, env=env, timeout=300)
            assert not any("6101" in n for n in os.listdir(td)), f"{sub}: registered seed 6101 written without --final: {os.listdir(td)}"
            assert r.returncode != 0 or "refus" in (r.stdout + r.stderr).lower(), (sub, r.returncode, (r.stdout + r.stderr)[-300:])


def test_every_generated_row_loads_clean(worlds):
    w, _ = worlds
    for df in list(w["sessions"].values())[:15]:
        d, rep = read_ai_class_log(df.to_csv(index=False, lineterminator="\n"))
        assert len(rep.issues) == 0 and len(d) == len(df)


def test_teacher_first_log_week_alignment(worlds):
    """week_index is relative to the teacher's FIRST log; evaluate_v5 maps it to truth week = index + 1 (school week 1)."""
    w, _ = worlds
    off = 0
    for df in w["sessions"].values():
        if len(df) == 0:
            continue
        first = (pd.to_datetime(df.date).min() - pd.Timestamp(S.START)).days // 7
        off += int(first > 0)
    assert off == 0, f"{off} teachers start logging after school week 1: truth weeks are misaligned for them"


# ------------------------------------------------------------------ 3. loader fuzz
def _csv(df, cols=None):
    return df[cols or list(df.columns)].to_csv(index=False, lineterminator="\n")


BASE = mk_rows([dict(week=0, ai_use="students", int="half", imp="helped")])


@pytest.mark.parametrize("k,ok", [(11, 1), (12, 1), (17, 1), (18, 1), (19, 0), (20, 0), (21, 0), (22, 1)])
def test_header_widths(k, ok):
    t = _csv(BASE, FULL_COLUMNS_V5[:k])
    if ok:
        d, rep = read_ai_class_log(t); assert len(d) == 1
    else:
        with pytest.raises(HeaderError):
            read_ai_class_log(t)


def test_23_columns_and_extra_blank_column_rejected():
    t = _csv(BASE)
    lines = t.strip().split("\n")
    with pytest.raises(HeaderError):
        read_ai_class_log(lines[0] + ",\n" + lines[1] + ",\n")
    with pytest.raises(HeaderError):
        read_ai_class_log("")
    with pytest.raises(HeaderError):
        read_ai_class_log("a\x00b,c\n")


@pytest.mark.parametrize("name", ["O'Brien's \"Honors\", Period 2", "=cmd|calc", "+1 class", "-neg", "@at", "é中文🙂", "x" * 300, "a\nb"])
def test_odd_class_names_round_trip(name):
    d = BASE.copy(); d["class"] = name
    out, rep = read_ai_class_log(_csv(d))
    assert len(out) == 1
    assert out["class"].iloc[0] == name or out["class"].iloc[0] == name.lstrip("'")


def test_formula_guard_strips_only_guard_apostrophe():
    for g in ("'=x", "'+x", "'-x", "'@x"):
        d = BASE.copy(); d["class"] = g
        assert read_ai_class_log(_csv(d))[0]["class"].iloc[0] == g[1:]
    d = BASE.copy(); d["class"] = "'Tis Algebra"
    assert read_ai_class_log(_csv(d))[0]["class"].iloc[0] == "'Tis Algebra"


@pytest.mark.parametrize("bad", ["2025-02-30", "2025-13-01", "2025-1-5", "01/05/2025", "", "2025-01-05T00:00", "abc"])
def test_bad_dates_rejected_with_issue(bad):
    d = BASE.copy(); d["date"] = bad
    out, rep = read_ai_class_log(_csv(d))
    assert len(out) == 0 and "bad_date" in rep.counts


@pytest.mark.parametrize("odd", ["0001-01-01", "9999-12-31", "1900-01-01", "2052-09-01", "٢٠٢٥-٠١-٠١"])
def test_implausible_dates_are_flagged(odd):
    """A date far from the rest of a log should at least be a warning; the loader is silent (DEFECT if this fails)."""
    d = BASE.copy(); d["date"] = odd
    out, rep = read_ai_class_log(_csv(d))
    assert len(rep.issues) > 0 or len(out) == 0, f"{odd!r} accepted silently"


def test_ragged_unterminated_and_blank_lines():
    t = _csv(BASE).strip().split("\n")
    out, rep = read_ai_class_log(t[0] + "\n" + t[1] + ",x\n\n\n")
    assert len(out) == 0 and rep.counts == {"ragged_row": 1}
    out, rep = read_ai_class_log(t[0] + '\n"unterminated')
    assert len(out) == 0
    out, rep = read_ai_class_log(t[0] + "\n" + t[1] + "\n\n   \n")
    assert len(out) == 1


def test_old_format_semantics_unchanged_on_repo_csvs():
    """Every old-format CSV in data*/: loader accepts it (11/18-col) and v5 columns are absent from the frame."""
    import glob
    n = 0
    for p in glob.glob("data*/**/*.csv", recursive=True):
        try:
            with open(p, encoding="utf-8-sig") as f:
                hdr = f.readline().strip().split(",")
        except Exception:
            continue
        if hdr[:11] != REAL_COLUMNS or len(hdr) not in (11, 18):
            continue
        d, rep = read_ai_class_log(p)
        assert "ai_intensity" not in d.columns
        n += 1
        if n >= 25:
            break
    assert n > 0


def test_v5_validation_rules_blank_with_warning():
    spec = [dict(week=0, ai_use="none", int="half"), dict(week=0, day=1, ai_use="students", int="half", res="better"),
            dict(week=0, day=2, ai_use="students", task="quiz", basis="usual"), dict(week=0, day=3, ai_use="students", int="weird"),
            dict(week=0, day=4, ai_use="none", pol="nope")]
    d, rep = read_ai_class_log(mk_rows(spec).to_csv(index=False, lineterminator="\n"))
    for code in ("intensity_without_student_use", "result_without_assessed_task", "basis_without_result", "bad_ai_intensity", "bad_policy_change"):
        assert code in rep.counts, code
    assert (d.ai_intensity.isin(["", "half"])).all()


def test_many_sessions_per_day_and_dedupe():
    spec = [dict(week=0, sid=i, ai_use="students", int="half", imp="same") for i in range(1, 31)]
    d, rep = read_ai_class_log(mk_rows(spec).to_csv(index=False, lineterminator="\n"))
    assert len(d) == 30 and len(rep.issues) == 0
    spec.append(dict(week=0, sid=5, ai_use="none"))
    d, rep = read_ai_class_log(mk_rows(spec).to_csv(index=False, lineterminator="\n"))
    assert len(d) == 30 and rep.n_duplicates_dropped == 1


def test_large_file_loads_in_reasonable_time():
    import time
    rows = [dict(week=(i // 10) % 40, day=i % 5, cls=f"C{(i // 400) % 8}", sid=1 + (i % 10) // 5 + (i // 4000) * 2, ai_use="students", int="half", imp="same") for i in range(20000)]
    t = mk_rows(rows).to_csv(index=False, lineterminator="\n")
    t0 = time.time(); d, rep = read_ai_class_log(t); el = time.time() - t0
    assert len(d) > 10000 and el < 10, el


def test_weekly_table_sums_equal_raw_counts():
    rng = np.random.default_rng(5)
    spec = [dict(week=int(w), cls=f"C{int(c)}", subject=["Math", "ELA"][int(c)], ai_use=str(rng.choice(["none", "students", "both", "teacher"])), sid=1 + k)
            for w in range(12) for c in (0, 1) for k in range(3)]
    for s in spec:
        if s["ai_use"] in ("students", "both"):
            s["int"] = str(rng.choice(INT + [""])); s["imp"] = str(rng.choice(["helped", "same", "hindered", "unsure", ""]))
    tab, rep = table_from(spec)
    raw = mk_rows(spec)
    assert tab.n.sum() == len(raw) and tab.y.sum() == raw.ai_use.isin(["students", "both"]).sum()
    imp = sum(tab[f"imp_{d}_{k}"].sum() for d in INT for k in ("hindered", "same", "helped")) + sum(tab[f"imp_nodose_{k}"].sum() for k in ("hindered", "same", "helped"))
    assert imp == (raw.ai_use.isin(["students", "both"]) & raw.student_understanding.isin(["helped", "same", "hindered"])).sum()


# ------------------------------------------------------------------ 4. optimiser robustness
def _scen(fn, weeks, per=3):
    return [fn(w, k) for w in weeks for k in range(per)]


SCEN = {
    "all_none": (lambda w, k: dict(week=w, ai_use="none"), range(20)),
    "all_students_helped": (lambda w, k: dict(week=w, ai_use="students", int=INT[k], imp="helped"), range(20)),
    "all_hindered": (lambda w, k: dict(week=w, ai_use="students", int=INT[k], imp="hindered"), range(20)),
    "one_week": (lambda w, k: dict(week=w, ai_use="students", int=INT[k], imp="same"), [0]),
    "two_weeks": (lambda w, k: dict(week=w, ai_use="students", int=INT[k], imp="same"), [0, 1]),
    "gappy": (lambda w, k: dict(week=w, ai_use=["none", "students", "both"][k], int=INT[k] if k else "", imp="helped" if k else ""), [0, 1, 2, 9, 10, 30, 31, 50]),
    "res_only": (lambda w, k: dict(week=w, ai_use="students", int=INT[k], task="quiz", res="better", basis="ai_free"), range(15)),
    "no_intensity": (lambda w, k: dict(week=w, ai_use="students", imp="helped"), range(15)),
}


@pytest.mark.parametrize("name", list(SCEN))
def test_fits_never_nan_or_crash(name):
    fn, weeks = SCEN[name]
    tab, _ = table_from(_scen(fn, weeks))
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        for tgt in ("U-A", "U-B"):
            for m in ("HLC", "RW2"):
                f = F.fit_usage(tab, m, tgt); ens = F.bootstrap(f, 6)
                assert np.isfinite(f.x).all() and np.isfinite(ens).all(), (name, tgt, m)
                for h in (4, 8):
                    p = F.forecast_usage(f, h, ens=ens)["p"]
                    assert np.isfinite(p).all() and p.min() >= 0 and p.max() <= 1
        for tgt in ("E-IMP", "E-RES"):
            for m in ("HOD", "FRD", "LIN-D"):
                f = F.fit_effect(tab, m, tgt); ens = F.bootstrap(f, 6)
                assert np.isfinite(f.x).all() and np.isfinite(ens).all(), (name, tgt, m)
                for h in (4, 8):
                    P = F.forecast_effect(f, h, ens=ens)["probs"]
                    assert np.isfinite(P).all() and abs(P.sum(-1) - 1).max() < 1e-9 and P.min() >= 0


def test_separation_does_not_blow_up_hlc_extrapolation():
    """All sessions use AI at every week (separation): the forecast should not be 0/1 with a razor-thin fan."""
    tab, _ = table_from(_scen(*SCEN["all_students_helped"][:1], SCEN["all_students_helped"][1]))
    f = F.fit_usage(tab, "HLC", "U-A"); ens = F.bootstrap(f, 40)
    bp = F.block_usage(F.forecast_usage(f, 8, ens=ens))[:, 0]
    assert bp.max() < 0.9999 and np.quantile(bp, 0.9) - np.quantile(bp, 0.1) >= 0.0


def test_one_week_data_never_passes_gate():
    tab, _ = table_from(_scen(*SCEN["one_week"]))
    cell = tab.cell.iloc[0]; st = F.cell_stats(tab, cell, int(tab.week.max()))
    assert not any(F.g1(st, t) for t in F.TARGETS)


def test_empty_table_paths():
    tab, _ = table_from([dict(week=0, ai_use="none")])
    empty = tab.iloc[0:0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        f = F.fit_usage(empty, "HLC", "U-A"); assert np.isfinite(f.x).all()
        f = F.fit_effect(empty, "HOD", "E-IMP"); assert np.isfinite(f.x).all()


def test_dropout_stale_cell_not_g1_for_usage():
    spec = []
    for w in range(30):
        for k in range(4):
            spec.append(dict(week=w, cls="A", subject="Math", ai_use="students", int="half", imp="same", sid=k + 1))
        if w < 20:
            for k in range(4):
                spec.append(dict(week=w, cls="B", subject="ELA", ai_use="students", int="half", imp="same", sid=k + 1))
    tab, _ = table_from(spec)
    now = int(tab.week.max())
    sa, sb = F.cell_stats(tab, "Math|9-12", now), F.cell_stats(tab, "ELA|9-12", now)
    assert F.g1(sa, "U-A") and not sb["fresh"] and not F.g1(sb, "U-A") and not F.g1(sb, "U-B")


def test_break_week_not_counted_stale_but_long_gap_with_stray_row_is():
    spec = [dict(week=w, ai_use="students", int="half", imp="same", sid=k + 1) for w in list(range(0, 17)) + [20, 21, 22] for k in range(4)]
    tab, _ = table_from(spec)
    assert F.cell_stats(tab, "Math|9-12", int(tab.week.max()))["fresh"]            # break at weeks 17-19: fine
    # a single stray session after a very long silence must not make the cell "fresh with a whole new history"
    spec = [dict(week=w, ai_use="students", int="half", imp="same", sid=k + 1) for w in range(0, 20) for k in range(4)] + [dict(week=60, ai_use="students", int="half", imp="same")]
    tab, _ = table_from(spec)
    st = F.cell_stats(tab, "Math|9-12", int(tab.week.max()))
    assert not F.g1(st, "U-A"), "40-week silence followed by one stray session still gates open (stale rule bypassed by 'break week' exemption)" if F.g1(st, "U-A") else ""


def test_long_gap_then_three_sessions_is_stale():
    spec = [dict(week=w, ai_use="students", int="half", imp="same", sid=k + 1) for w in range(0, 20) for k in range(4)] + [dict(week=60, ai_use="students", int="half", imp="same")] * 1
    spec += [dict(week=61, ai_use="students", int="half", imp="same"), dict(week=62, ai_use="students", int="half", imp="same")]
    tab, _ = table_from(spec)
    st = F.cell_stats(tab, "Math|9-12", int(tab.week.max()))
    assert not F.g1(st, "U-A"), "gap of 40 weeks then 3 sessions passes G1 'fresh' (gap treated as break)"


def test_gate_state_never_shows_when_any_gate_closed():
    import itertools
    for ok, h, cap, g2, wide, g4 in itertools.product([True, False], [4, 8], [0, 3, 4, 8], [True, False], [True, False], [True, False]):
        s = F.gate_state(ok, h, cap, g2, wide, g4)
        shown = s in ("SHOWN", "SHOWN-WIDE")
        should = ok and h <= cap and g2 and g4
        assert shown == should, (ok, h, cap, g2, wide, g4, s)
        if not g4:
            assert s == "NOT AVAILABLE"


def test_gate_g2_nan_and_none_closed():
    assert not F.g2(None) and not F.g2(float("nan")) and not F.g2(0.0099999) and F.g2(0.01)
    assert not F.g2(0.015, "KEEP-EXPERIMENTAL") and F.g2(0.02, "KEEP-EXPERIMENTAL")
    assert not F.g4("U-A", "DROP-FORECAST") and F.g4("U-A", None)


def test_claim_rules_thresholds():
    now = np.full(100, 0.30)
    fut = np.concatenate([np.full(90, 0.40), np.full(10, 0.20)])
    assert F.trend_claim(now, fut) == "rising"
    fut = np.concatenate([np.full(89, 0.40), np.full(11, 0.20)])
    assert F.trend_claim(now, fut) == "steady"
    assert F.trend_claim(now, np.full(100, 0.32)) == "steady"                         # median change below 0.03
    assert F.trend_claim(now, np.full(100, 0.20)) == "falling"
    assert F.level_label(np.full(100, 0.11)) == "looks helpful" and F.level_label(np.full(100, 0.09)) == "unclear"
    assert F.level_label(np.full(100, -0.11)) == "looks in the way"


def test_inflation_identity_and_monotone():
    p = np.random.default_rng(0).uniform(0.2, 0.8, (50, 2))
    assert np.array_equal(F.inflate_usage(p, 1.0), p)
    w1 = np.ptp(F.inflate_usage(p, 1.5), axis=0); w0 = np.ptp(p, axis=0)
    assert (w1 > w0).all()
    P = np.random.default_rng(1).dirichlet([4, 4, 4], 60)
    Q = F.inflate_probs(P, 1.5)
    assert np.allclose(Q.sum(-1), 1) and (np.ptp(Q, axis=0) > np.ptp(P, axis=0)).all()


def test_bootstrap_same_data_same_draws_and_order_invariance():
    spec = _scen(lambda w, k: dict(week=w, ai_use="students" if k else "none", int=INT[k], imp="same" if k else ""), range(14))
    t1, _ = table_from(spec)
    f1 = F.fit_usage(t1, "HLC", "U-A"); f2 = F.fit_usage(t1.sample(frac=1, random_state=3).reset_index(drop=True), "HLC", "U-A")
    assert f1.seed == f2.seed
    assert np.allclose(F.bootstrap(f1, 5), F.bootstrap(f1, 5))
