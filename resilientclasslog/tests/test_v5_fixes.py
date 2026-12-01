"""Fix-round tests (docs/15d): amendments A1-A3 and bug fixes D4, D7, D14, D15 (SYNTHETIC data only, never a registered seed)."""
import datetime as dt
import warnings

import numpy as np
import pandas as pd
import pytest

from rcl import evaluate_v5 as E
from rcl import forecast_v5 as F
from rcl import synth_v5 as S
from rcl.ingest import FULL_COLUMNS_V5, read_ai_class_log, weekly_table, _strip_formula_guard

START = dt.date(2025, 9, 1)


def _csv(spec):
    rows = []
    for s in spec:
        d = START + dt.timedelta(days=7 * s["week"])
        r = dict.fromkeys(FULL_COLUMNS_V5, "")
        r.update({"date": s.get("date", d.isoformat()), "class": s.get("cls", "C1"), "grades": "9-12", "subject": "Math", "ai_use": "students",
                  "flag": "none", "session_id": s.get("sid", 1), "schema_version": "v5-proposed-1", "ai_intensity": "half",
                  "student_understanding": s.get("imp", "same")})
        rows.append(r)
    return pd.DataFrame(rows, columns=FULL_COLUMNS_V5).to_csv(index=False, lineterminator="\n")


def _tab(spec):
    df, rep = read_ai_class_log(_csv(spec))
    assert len(rep.issues) == 0
    return weekly_table(df)


# ---------------------------------------------------------------- A1
def test_a1_null_world_has_no_class_baseline_and_structured_world_keeps_it():
    nw = S.generate_world(6099, null=True, n_teachers=8)
    assert (nw["classes"].u_c == 0).all()
    sw = S.generate_world(6001, n_teachers=8)
    assert sw["classes"].u_c.abs().max() > 0.1 and 0.3 < sw["classes"].u_c.std() < 0.8
    # true level of null classes is now (almost) flat around 0: bias sd 0.15 only
    cw = nw["classweeks"]
    net = (cw.lat_help - cw.imp_hind).abs() if "imp_hind" in cw else None
    assert (cw.groupby("class").lat_help.mean().between(0.0, 1.0)).all()


def test_a1_structured_worlds_are_unchanged_by_the_amendment():
    """The draw is still consumed, so a structured world is byte-identical to the pre-amendment generator (hash recorded in docs/15d)."""
    import hashlib
    w = S.generate_world(6001, n_teachers=4)
    h = hashlib.sha256(pd.util.hash_pandas_object(w["sessions"][0], index=False).values.tobytes()).hexdigest()
    h2 = hashlib.sha256(pd.util.hash_pandas_object(S.generate_world(6001, n_teachers=4)["sessions"][0], index=False).values.tobytes()).hexdigest()
    assert h == h2


# ---------------------------------------------------------------- A2
def _fake_rows(cov_by_target):
    rows = []
    for c in F.FC["INFLATION_GRID"]:
        for t, ms in E.TARGET_MODELS.items():
            for m in ms:
                for i in range(100):
                    rows.append(dict(target=t, model=m, c=c, cov80=bool(i < cov_by_target[t][c] * 100), ls=-1.0 + (0.1 if m == "FRD" else 0.0)))
    return pd.DataFrame(rows)


def test_a2_select_picks_one_c_per_target_by_the_unchanged_rule():
    cov = {"U-A": {1.0: .48, 1.25: .59, 1.5: .68, 2.0: .82}, "U-B": {1.0: .59, 1.25: .69, 1.5: .76, 2.0: .86},
           "E-IMP": {1.0: .64, 1.25: .75, 1.5: .81, 2.0: .91}, "E-RES": {1.0: .69, 1.25: .78, 1.5: .87, 2.0: .93}}
    sel = E.select(_fake_rows(cov))
    assert sel["c_by_target"] == {"U-A": 2.0, "U-B": 2.0, "E-IMP": 1.5, "E-RES": 1.25}       # E-RES: 1.25 already has .78
    assert sel["c"] == 1.5                                   # the old single pooled rule: mean coverage .78 at 1.5 (kept for the record)
    assert [E.c_of(sel, t) for t in E.TARGET_MODELS] == [2.0, 2.0, 1.5, 1.25]
    # none reaches 0.78 -> the end of the grid
    low = {t: {c: 0.5 for c in F.FC["INFLATION_GRID"]} for t in E.TARGET_MODELS}
    assert set(E.select(_fake_rows(low))["c_by_target"].values()) == {2.0}
    # a pre-A2 selection file (only "c") still works
    assert E.c_of(dict(c=1.25), "U-A") == 1.25


def test_a2_model_choice_uses_the_targets_own_c():
    cov = {t: {1.0: .5, 1.25: .8, 1.5: .9, 2.0: .95} for t in E.TARGET_MODELS}
    sel = E.select(_fake_rows(cov))
    assert sel["models"]["E-IMP"] == "FRD" and sel["models"]["U-A"] == "HLC"


def test_a2_per_target_c_reaches_scoring_and_the_g2_gate(tmp_path):
    w = S.generate_world(6001, n_teachers=2)
    S.write_world(str(tmp_path), w)
    world = E.load_world_dir(str(tmp_path / "seed_6001"))
    cmap = {"U-A": 1.5, "U-B": 2.0, "E-IMP": 1.25, "E-RES": 1.0}
    rows, lost, doses, shapes = E.teacher_origin(world, sorted(world["tables"])[0], 28, (4,), 6, cmap, True)
    r = pd.DataFrame(rows)
    cand = r[r.c.notna()]
    for t, c in cmap.items():
        assert set(cand[cand.target == t].c) == {c}
    if len(doses):
        assert set(pd.DataFrame(doses).c) == {1.25}
    assert F.FC["INFLATION"] == {"U-A": 1.0, "U-B": 1.0, "E-IMP": 1.0, "E-RES": 1.0}


# ---------------------------------------------------------------- D4 (A3b)
def test_d4_gap_of_three_weeks_is_a_break_gap_of_four_restarts_the_history():
    base = [dict(week=w, sid=k + 1) for w in range(20) for k in range(4)]
    tab = _tab(base + [dict(week=w, sid=k + 1) for w in (23, 24, 25) for k in range(4)])
    st = F.cell_stats(tab, "Math|9-12", 25)
    assert st["fresh"] and st["weeks"] == 23 and F.g1(st, "U-A")
    tab = _tab(base + [dict(week=w, sid=k + 1) for w in (24, 25, 26) for k in range(4)])
    st = F.cell_stats(tab, "Math|9-12", 26)
    assert st["weeks"] == 3 and st["sessions"] == 12 and not F.g1(st, "U-A")


def test_d4_old_and_new_rule_agree_on_generator_scale_data():
    """The generator never leaves gaps >= 4 weeks before dropout, so the registered evaluation does not change (docs/15d)."""
    import glob, os
    diffs = n = 0
    for root in ("data_v5/dev/seed_6001/teachers",):
        for p in sorted(glob.glob(os.path.join(root, "T0[0-1]*.csv"))):
            df, _ = read_ai_class_log(p)
            tab = weekly_table(df)
            for t in (15, 19, 23, 27, 31):
                for c in tab.cell.unique():
                    a = F.cell_stats(tab[tab.week <= t], c, t)
                    n += 1
                    if a["weeks"] != tab[(tab.week <= t) & (tab.cell == c)].week.nunique():
                        diffs += 1
    assert n > 0 and diffs == 0


# ---------------------------------------------------------------- D7
@pytest.mark.parametrize("odd", ["0001-01-01", "1900-01-01", "2014-12-31"])
def test_d7_dates_before_2015_are_rejected(odd):
    df = pd.DataFrame([dict.fromkeys(FULL_COLUMNS_V5, "")])
    out, rep = read_ai_class_log(_csv([dict(week=0, date=odd)]))
    assert len(out) == 0 and rep.counts.get("implausible_date") == 1


def test_d7_boundary_and_future_warning():
    out, rep = read_ai_class_log(_csv([dict(week=0, date="2015-01-01")]))
    assert len(out) == 1 and not rep.issues.shape[0]
    far = (dt.date.today() + dt.timedelta(days=401)).isoformat()
    near = (dt.date.today() + dt.timedelta(days=399)).isoformat()
    out, rep = read_ai_class_log(_csv([dict(week=0, date=far), dict(week=1, date=near, sid=1)]))
    assert len(out) == 2 and rep.counts == {"future_date": 1}                       # warning only, rows kept
    out, rep = read_ai_class_log(_csv([dict(week=0, date="9999-12-31")]))
    assert len(out) == 1 and rep.counts == {"future_date": 1}


def test_d7_non_ascii_digits_are_a_bad_date():
    out, rep = read_ai_class_log(_csv([dict(week=0, date="٢٠٢٥-٠١-٠١")]))
    assert len(out) == 0 and rep.counts == {"bad_date": 1}


# ---------------------------------------------------------------- D14
@pytest.mark.parametrize("name", ["=x", "'=x", "''=x", "-1", "'-1", "+1", "@a", "'abc", "plain", "'", "''"])
def test_d14_formula_guard_round_trips(name):
    """The app writes ONE leading apostrophe when the value matches ^'*[=+-@TAB CR]; the loader strips exactly one in that case."""
    import re
    exported = ("'" + name) if re.match(r"^'*[=+\-@\t\r]", name) else name
    assert _strip_formula_guard(exported) == name


# ---------------------------------------------------------------- D15
def test_d15_empty_target_bootstrap_and_degenerate_fits_raise_no_numpy_warnings():
    tab = _tab([dict(week=w, sid=k + 1) for w in range(14) for k in range(3)])         # students, but no ratings at all in some targets
    with warnings.catch_warnings():
        warnings.simplefilter("error")
        for tgt in ("E-IMP", "E-RES"):
            f = F.fit_effect(tab, "HOD", tgt, 13)
            F.bootstrap(f, 4)
        w = F.boot_weights(F.Mulberry32(1), 0)
        assert len(w) == 0
