"""Loader tests for the v2 EXTENDED export (docs/09_LOADER_EXTENSION.md)."""
import os

import numpy as np
import pytest

from rcl.ingest import (CTX_COLUMNS, EXT_COLUMNS, HeaderError, REAL_COLUMNS, join_context,
                        read_ai_class_log, read_context)

H11 = ",".join(REAL_COLUMNS)
HX = ",".join(REAL_COLUMNS + EXT_COLUMNS)
FIX = os.path.join(os.path.dirname(__file__), "..", "app_tests", "fixtures")


def _x(*rows, header=HX):
    return header + "\n" + "\n".join(rows) + "\n"


def row(date="2025-09-02", cls="A", use="both", flag="none", sid="1", task="", tags="", mode="", res="",
        tp="", ver="v2-proposed-1", t="plan", s="explain", mins="30", und="helped"):
    return f"{date},{cls},6-8,Math,{use},{t},{s},{mins},{und},{flag},,{sid},{task},{tags},{mode},{res},{tp},{ver}"


def test_valid_extended_file_exposes_new_columns():
    df, rep = read_ai_class_log(_x(
        row(task="assessment", tags="redesigned_assessment|tried_new_workflow", mode="redesigned",
            flag="good", res="yes", tp="no")))
    assert rep.n_rows_kept == 1 and rep.n_rows_rejected == 0 and rep.n_warnings == 0
    r = df.iloc[0]
    assert r.session_id == 1 and r.task_type == "assessment" and r.assessment_mode == "redesigned"
    assert r.arr_tags == ("redesigned_assessment", "tried_new_workflow")
    assert r.concern_resolved == "yes" and r.tool_problem == "no" and r.schema_version == "v2-proposed-1"
    assert r.minutes == 30 and r.und_score == 1.0          # original fields parsed as before


def test_header_prefix_variants_and_wrong_order():
    df, _ = read_ai_class_log(_x("2025-09-02,A,6-8,Math,none,,,,,none,,2",
                                 header=",".join(REAL_COLUMNS + EXT_COLUMNS[:1])))
    assert list(df.session_id) == [2] and df.task_type.iloc[0] == "" and df.arr_tags.iloc[0] == ()
    with pytest.raises(HeaderError):    # extension columns out of order
        read_ai_class_log(",".join(REAL_COLUMNS + ["task_type", "session_id"]) + "\n")
    with pytest.raises(HeaderError):    # unknown trailing column
        read_ai_class_log(",".join(REAL_COLUMNS + EXT_COLUMNS + ["extra"]) + "\n")
    with pytest.raises(HeaderError):    # new columns first
        read_ai_class_log(",".join(EXT_COLUMNS + REAL_COLUMNS) + "\n")


def test_bad_values_reported():
    rows = [row(sid="0", cls="S0"), row(sid="x", cls="S1"), row(sid="-2", cls="S2"), row(sid="1.5", cls="S3"),
            row(cls="T", task="homework"),
            row(cls="U", tags="ai_free_by_design|bogus"),
            row(cls="V", task="assessment", mode="oral"),
            row(cls="W", task="practice", mode="traditional"),
            row(cls="X", flag="concern", res="yes"),
            row(cls="Y", flag="good", res="maybe"),
            row(cls="Z", tp="maybe")]
    df, rep = read_ai_class_log(_x(*rows))
    assert set(rep.issues[rep.issues.severity == "error"].code) == {"bad_session_id"}
    assert (rep.issues.code == "bad_session_id").sum() == 4 and rep.n_rows_rejected == 4
    assert {"bad_task_type", "bad_arr_tag", "bad_assessment_mode", "assessment_mode_without_assessment",
            "concern_resolved_without_good", "bad_concern_resolved", "bad_tool_problem"} <= set(rep.issues.code)
    d = df.set_index("class")
    assert d.at["T", "task_type"] == "" and d.at["U", "arr_tags"] == ("ai_free_by_design",)
    assert d.at["V", "assessment_mode"] == "" and d.at["W", "assessment_mode"] == ""
    assert d.at["X", "concern_resolved"] == "" and d.at["Y", "concern_resolved"] == "" and d.at["Z", "tool_problem"] == ""
    assert len(df) == 7


def test_mixed_sessions_kept_and_keyed_by_session_id():
    rows = [row(sid="2", task="practice"), row(sid="1", task="assessment"), row(sid="1", task="feedback"),   # dup key
            row(date="2025-09-03", sid="1")]
    df, rep = read_ai_class_log(_x(*rows))
    assert list(df.session_id) == [1, 2, 1] and list(df.date.dt.day) == [2, 2, 3]   # sorted class,date,session
    assert df.task_type.iloc[0] == "assessment"            # first kept
    assert rep.n_duplicates_dropped == 1 and rep.n_rows_kept == 3
    assert list(rep.issues.code) == ["duplicate_class_date"]


def test_eleven_col_file_still_dedupes_per_day_and_has_no_new_columns():
    r = "2025-09-02,A,6-8,Math,none,,,,,none,"
    df, rep = read_ai_class_log(H11 + "\n" + r + "\n" + r + "\n")
    assert len(df) == 1 and rep.n_duplicates_dropped == 1
    assert not set(EXT_COLUMNS) & set(df.columns)


def test_apostrophe_class_names_stripped_in_log_and_context_and_join():
    df, rep = read_ai_class_log(_x(row(cls="'=Math 1"), row(cls="'+Bio", sid="1", date="2025-09-03"),
                                   row(cls="it's fine", date="2025-09-04")))
    assert sorted(df["class"]) == ["+Bio", "=Math 1", "it's fine"]
    ctx_csv = ",".join(CTX_COLUMNS) + "\n'=Math 1,28,0.15,ban,3,3,3\n'+Bio,30,0,,1,1,1\nit's fine,20,0.4,neutral,2,2,2\n"
    ctx, iss = read_context(__import__("io").StringIO(ctx_csv), df)
    assert sorted(ctx.index) == ["+Bio", "=Math 1", "it's fine"] and len(iss) == 0
    assert list(ctx.ctx_iep_share.sort_values()) == [0.0, 0.15, 0.4]      # app IEP mapping accepted
    j = join_context(df, ctx)
    assert j.ctx_class_size.notna().all()


def test_roundtrip_app_export():
    """CSVs produced by the real app UI (node app_tests/export_extended.mjs)."""
    lp, cp = os.path.join(FIX, "extended_log.csv"), os.path.join(FIX, "extended_context.csv")
    if not (os.path.exists(lp) and os.path.exists(cp)):
        pytest.skip("run `node app_tests/export_extended.mjs` first")
    df, rep = read_ai_class_log(lp)
    assert rep.n_rows_read == 6 and rep.n_rows_kept == 6 and rep.n_rows_rejected == 0
    assert set(rep.issues.severity) <= {"warning"} and rep.n_warnings == 0
    assert sorted(df["class"].unique()) == ['+Bio', '=Period 1 Math', 'Period 2, "English"']
    m = df[df["class"] == "=Period 1 Math"]
    assert len(m) == 3 and list(m.session_id) == [1, 2, 1]               # both same-day sessions kept
    s2 = m.iloc[1]
    assert s2.task_type == "assessment" and s2.assessment_mode == "redesigned" and s2.concern_resolved == "yes"
    assert s2.arr_tags == ("redesigned_assessment", "tried_new_workflow")
    assert m.iloc[0].tool_problem == "yes" and m.iloc[2].arr_tags == ("ai_free_by_design",)
    assert (df.schema_version == "v2-proposed-1").all()
    ctx, iss = read_context(cp, df)
    assert len(iss) == 0 and sorted(ctx.index) == sorted(df["class"].unique())
    assert ctx.at["=Period 1 Math", "ctx_iep_share"] == 0.15 and ctx.at['Period 2, "English"', "ctx_iep_share"] == 0.4
    assert ctx.at["+Bio", "ctx_iep_share"] == 0.0
    assert np.isnan(ctx.at['Period 2, "English"', "ctx_district_policy"])   # app exports "unsure" as blank
    assert join_context(df, ctx).ctx_class_size.notna().all()
