"""v5 loader: 11/18/22-column headers, new validation rules, v2 default fill, weekly_table sums (SYNTHETIC)."""
import io

import numpy as np
import pandas as pd
import pytest

from rcl.ingest import (EXT_COLUMNS, FULL_COLUMNS_V5, HeaderError, IMP_COLS, REAL_COLUMNS, RES_COLS, V5_COLUMNS,
                        read_ai_class_log, weekly_table, week_index)

H22 = ",".join(FULL_COLUMNS_V5)


def row(date="2025-09-01", cls="C", ai="students", und="helped", sid=1, task="quiz", inten="half", res="better",
        basis="usual", pol="", ver="v5-proposed-1"):
    return (f"{date},{cls},6-8,Math,{ai},,,," + f"{und},none,,{sid},{task},,,,,{ver},{inten},{res},{basis},{pol}")


def load(*rows, header=H22):
    return read_ai_class_log(header + "\n" + "\n".join(rows) + "\n")


def codes(rep):
    return set(rep.issues.code) if len(rep.issues) else set()


def test_accepts_11_18_22_and_rejects_19_to_21():
    assert len(FULL_COLUMNS_V5) == 22 and FULL_COLUMNS_V5[18:] == V5_COLUMNS
    df, rep = load(row())
    assert rep.n_rows_kept == 1 and df.ai_intensity.iloc[0] == "half" and "week_index" in df.columns
    df, rep = read_ai_class_log(",".join(REAL_COLUMNS + EXT_COLUMNS) + "\n2025-09-01,C,6-8,Math,none,,,,,none,,1,,,,,,\n")
    assert "ai_intensity" not in df.columns and "week_index" not in df.columns      # 18-column behaviour unchanged
    df, rep = read_ai_class_log(",".join(REAL_COLUMNS) + "\n2025-09-01,C,6-8,Math,none,,,,,none,\n")
    assert rep.n_rows_kept == 1
    for k in (19, 20, 21):
        with pytest.raises(HeaderError):
            read_ai_class_log(",".join(FULL_COLUMNS_V5[:k]) + "\n")
    with pytest.raises(HeaderError):
        read_ai_class_log(",".join(FULL_COLUMNS_V5[:18] + V5_COLUMNS[::-1]) + "\n")
    with pytest.raises(HeaderError):
        read_ai_class_log(",".join(FULL_COLUMNS_V5 + ["extra"]) + "\n")


def test_each_v5_validation_rule():
    r = [row(sid=1, ai="none", und="", inten="little", res="", basis="", task="practice"),       # intensity without student use
         row(sid=2, inten="most", task="practice", res="better", basis="usual"),                  # result with a non-assessed task
         row(sid=3, res="", basis="ai_free"),                                                     # basis without result
         row(sid=4, pol="strike"),                                                                # bad policy_change
         row(sid=5, inten="lots"),                                                                # bad intensity
         row(sid=6, res="great"),                                                                 # bad result
         row(sid=7, basis="other"),                                                               # bad basis
         row(sid=8, ver="v9"),                                                                    # unknown schema_version
         row(sid=9, pol="ban"), row(sid=10, pol="mandate")]                                       # two policy_change same class+date
    df, rep = load(*r)
    assert {"intensity_without_student_use", "result_without_assessed_task", "basis_without_result", "bad_policy_change",
            "bad_ai_intensity", "bad_result_vs_usual", "bad_result_basis", "unknown_schema_version",
            "multiple_policy_change"} <= codes(rep)
    d = df.set_index("session_id")
    assert d.at[1, "ai_intensity"] == "" and d.at[2, "result_vs_usual"] == "" and d.at[3, "result_basis"] == ""
    assert d.at[4, "policy_change"] == "" and d.at[5, "ai_intensity"] == "" and d.at[6, "result_vs_usual"] == ""
    assert d.at[7, "result_basis"] == "" and d.at[9, "policy_change"] == "ban" and d.at[10, "policy_change"] == ""
    assert rep.n_rows_rejected == 0                                  # all are warnings (fields blanked), none rejected


def test_task_vocabulary_and_clean_row():
    df, rep = load(row(task="project", res="worse", basis="ai_free", pol="neutral"))
    assert len(rep.issues) == 0
    r = df.iloc[0]
    assert (r.task_type, r.result_vs_usual, r.result_basis, r.policy_change) == ("project", "worse", "ai_free", "neutral")


def test_week_index_iso_weeks():
    w = week_index(pd.Series(pd.to_datetime(["2025-09-03", "2025-09-07", "2025-09-08", "2025-09-22"])))
    assert list(w) == [0, 0, 1, 3]


def _mini():
    rows = [row(date="2025-09-01", sid=1, ai="students", und="helped", inten="little", task="quiz", res="better", basis="usual"),
            row(date="2025-09-01", sid=2, ai="both", und="same", inten="most", task="practice", res="", basis=""),
            row(date="2025-09-02", sid=1, ai="none", und="", inten="", task="assessment", res="worse", basis="ai_free"),
            row(date="2025-09-03", sid=1, ai="teacher", und="", inten="", task="project", res="same", basis=""),
            row(date="2025-09-03", sid=2, ai="students", und="hindered", inten="", task="quiz", res="better", basis="usual"),
            row(date="2025-09-10", sid=1, ai="students", und="unsure", inten="half", task="practice", res="", basis="", pol="ban")]
    return load(*rows)


def test_weekly_table_sums_equal_raw_counts():
    df, rep = _mini()
    assert len(rep.issues) == 0
    t = weekly_table(df)
    assert list(t.week) == [0, 1] and t.n.sum() == len(df) == 6
    assert t.y.sum() == df.ai_use.isin(["students", "both"]).sum() == 4
    assert t.n_teacher.sum() == 1
    nod = t[[c for c in t.columns if c.startswith("imp_nodose_")]].to_numpy().sum()
    dosed = t[IMP_COLS].to_numpy().sum()
    assert (dosed, nod) == (2, 1)                     # helped(little), same(most) dosed; hindered has no intensity
    assert dosed + nod == df.understanding.isin(["helped", "same", "hindered"]).sum()
    # result chips: 4 answers (better/usual/little, worse/ai_free/free, same/unk/free, better/usual/nodose)
    res = t[RES_COLS].to_numpy().sum() + t[[c for c in t.columns if c.startswith("res_nodose_")]].to_numpy().sum()
    assert res == (df.result_vs_usual != "").sum() == 4
    assert t.loc[t.week == 0, "res_ai_free_free_worse"].iloc[0] == 1 and t.loc[t.week == 0, "res_unk_free_same"].iloc[0] == 1
    assert t.loc[t.week == 0, "imp_little_helped"].iloc[0] == 1 and t.loc[t.week == 0, "imp_nodose_hindered"].iloc[0] == 1
    assert t.policy_change.tolist() == ["", "ban"]
    assert t.int_little.sum() + t.int_half.sum() + t.int_most.sum() == (df.ai_intensity != "").sum() == 3


def test_weekly_table_on_synthetic_world_matches_raw_and_older_files():
    from rcl.synth_v5 import generate_world
    w = generate_world(6001, n_teachers=2)
    df, rep = read_ai_class_log(w["sessions"][1].to_csv(index=False, lineterminator="\n"))
    assert len(rep.issues) == 0
    t = weekly_table(df)
    assert t.n.sum() == len(df) and t.y.sum() == df.ai_use.isin(["students", "both"]).sum()
    assert t.int_most.sum() == (df.ai_intensity == "most").sum()
    # an 18-column (v2) file also works (new columns treated as blank)
    d18, _ = read_ai_class_log(",".join(REAL_COLUMNS + EXT_COLUMNS) + "\n2025-09-01,C,6-8,Math,students,,,,helped,none,,1,practice,,,,,v2-proposed-1\n")
    t18 = weekly_table(d18)
    assert t18.n.sum() == 1 and t18.y.sum() == 1 and t18[RES_COLS].to_numpy().sum() == 0
    assert len(weekly_table(pd.DataFrame())) == 0
