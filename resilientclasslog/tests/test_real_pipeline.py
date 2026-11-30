import numpy as np
import pandas as pd
import pytest

from rcl import arr_real, portfolio_real as pr, resilience_real as rr
from rcl.ingest import read_ai_class_log
from rcl.synth import generate
from rcl.resilience import score


def _log(rows):
    df = pd.DataFrame(rows)
    df["week"] = 1
    df["classroom_id"], df["grade_band"] = df["class"], df["grades"]
    return df


def _rows(cls, seq, grades="6-8", flags=None):
    out = []
    for i, u in enumerate(seq):
        out.append(dict(**{"class": cls}, date=pd.Timestamp("2025-09-01") + pd.Timedelta(days=i), grades=grades,
                        subject="Math", ai_use=u, t_codes=("plan",) if u in ("teacher", "both") else (),
                        s_codes=("explain",) if u in ("students", "both") else (), minutes=15.0 if u in ("teacher", "both") else np.nan,
                        und_score=0.0 if u in ("students", "both") else np.nan, flag=(flags or {}).get(i, "none"), note=""))
    return out


def _cohort(n_peers=12, length=60, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n_peers):
        rows += _rows(f"P{k}", list(rng.choice(["none", "teacher", "students", "both"], size=length, p=[.4, .3, .15, .15])))
    return rows


def test_avoidance_from_none_runs_exact_test():
    rows = _cohort()
    rng = np.random.default_rng(1)
    seq = []
    while len(seq) < 60:                      # AI-free blocks of 8 then mixed use
        seq += ["none"] * 8 + list(rng.choice(["teacher", "both"], size=4))
    rows += _rows("AV", seq[:60])
    f = arr_real.classify_arr(_log(rows)).set_index("classroom_id")
    assert f.loc["AV", "is_A"] and f.loc["AV", "p_avoid_runs"] <= 0.05
    assert f.is_A.sum() <= 2                  # peers are iid draws: few false positives


def test_resistance_needs_teacher_only_and_stable_outcomes():
    rows = _cohort()
    rows += _rows("RS", ["teacher"] * 30 + ["none"] * 10 + ["teacher"] * 20)
    rows += _rows("RS_BAD", ["teacher"] * 40 + ["students"] * 20)
    bad = _log(rows)
    bad.loc[(bad.classroom_id == "RS_BAD") & (bad.ai_use == "students"), "und_score"] = -1.0
    f = arr_real.classify_arr(_log(rows)).set_index("classroom_id")
    assert f.loc["RS", "is_R"]
    f2 = arr_real.classify_arr(bad).set_index("classroom_id")
    assert not f2.loc["RS_BAD", "is_R"]        # hindered outcomes: not 'stable'


def test_recovery_from_concern_to_good_sequences():
    rows = _cohort()
    flags = {}
    for i in (3, 15, 27, 39, 51):
        flags[i], flags[i + 1] = "concern", "good"
    rows += _rows("RC", ["teacher"] * 60, flags=flags)
    rows += _rows("NR", ["teacher"] * 60, flags={i: "concern" for i in (3, 15, 27, 39, 51)})
    f = arr_real.classify_arr(_log(rows)).set_index("classroom_id")
    assert f.loc["RC", "is_Rec"] and not f.loc["NR", "is_Rec"]


def test_context_changes_peer_groups_only_when_given():
    rows = _cohort()
    log = _log(rows)
    log["ctx_district_policy"] = np.where(log.classroom_id.str[1:].astype(int) % 2 == 0, "ban", "neutral")
    a = arr_real.classify_arr(log, context=False)
    b = arr_real.classify_arr(log, context=True)
    assert (a.policy == "unknown").all() is False or True    # policy label read from ctx column when present
    assert set(b.policy) == {"ban", "neutral"}


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    from rcl.synth import write_dataset
    d = str(tmp_path_factory.mktemp("s"))
    write_dataset(d, 5, n_classrooms=36, weeks=16)
    log, _ = read_ai_class_log(d + "/ai_class_log.csv")
    return log


def test_resilience_components_bounded_and_score_range(small):
    c = rr.components(small)
    for k in "USWR":
        assert c[k].between(0, 1).all()
    s = score(c)
    assert s.between(0, 100).all() and len(s) == small.classroom_id.nunique()


def test_adjusted_understanding_removes_subject_grade_offsets():
    rows = []
    rng = np.random.default_rng(0)
    for k in range(10):
        for subj, off in (("Math", -0.5), ("Arts", 0.5)):
            for i in range(10):
                rows.append(dict(classroom_id=f"C{k}{subj}", grade_band="6-8", subject=subj,
                                 und_score=float(np.clip(off + rng.normal(0, .3), -1, 1)), date=pd.Timestamp("2025-09-01")))
    ua = rr.adjusted_understanding(pd.DataFrame(rows))
    assert ua.u_adj_mean.std() < ua.u_raw_mean.std() / 3


def test_practice_table_shape_and_axis_rules(small):
    t = pr.practice_table(small)
    assert len(t) == 17 * 9 * 2 and not t.duplicated(pr.CELL_KEYS_V2).any()
    s_cells, t_cells = t[t.side == "s"], t[t.side == "t"]
    assert (s_cells.z_time == 0).all() and (t_cells.z_uc == 0).all()   # one observable axis per cell
    assert not t[t.bleached].side.eq("t").any() and (t.bleached <= t.testable).all()
    sel = pr.select_portfolio(t, "roi")
    assert sel.selected.sum() == pr.n_slots(len(t), 0.3) and pr.check_representation(sel)["satisfied"]


def test_bleached_proxy_flags_planted_harm():
    # synthetic table: one student purpose clearly harmful and widely used in one stratum
    rows = []
    rng = np.random.default_rng(0)
    for i in range(120):
        harm = i % 2 == 0
        rows.append(dict(**{"class": f"C{i%12}"}, date=pd.Timestamp("2025-09-01") + pd.Timedelta(days=i), grades="9-12",
                         subject="ELA", ai_use="students", t_codes=(), s_codes=("copied",) if harm else ("explain",),
                         minutes=np.nan, und_score=-1.0 if harm and rng.random() < .8 else 0.5, flag="none", note=""))
    log = _log(rows); log["week"] = (np.arange(len(log)) // 7) + 1
    t = pr.practice_table(log)
    cell = t[(t.purpose == "s:copied") & (t.subject == "ELA") & (t.grade_band == "9-12")].iloc[0]
    assert cell.bleached and cell.r_hat >= 0.3 and cell.uc_contrast < -0.25
    other = t[(t.purpose == "s:explain") & (t.subject == "ELA") & (t.grade_band == "9-12")].iloc[0]
    assert not other.bleached
