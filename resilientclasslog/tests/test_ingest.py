import io

import numpy as np
import pandas as pd
import pytest

from rcl.ingest import (CTX_COLUMNS, HeaderError, REAL_COLUMNS, join_context, read_ai_class_log,
                        read_context)

H = ",".join(REAL_COLUMNS)


def _csv(*rows):
    return H + "\n" + "\n".join(rows) + "\n"


GOOD = "2025-09-02,SYNTH A,6-8,Math,both,plan|materials,explain|steps,30,helped,good,worked well"


def test_exact_header_required():
    with pytest.raises(HeaderError):
        read_ai_class_log("date,class,grades\n2025-09-02,A,6-8\n")
    with pytest.raises(HeaderError):   # right columns, wrong order
        read_ai_class_log(",".join(reversed(REAL_COLUMNS)) + "\n")


def test_good_row_parsed_with_pipe_codes_and_blanks():
    df, rep = read_ai_class_log(_csv(GOOD, "2025-09-03,SYNTH A,6-8,Math,none,,,,,none,"))
    assert rep.n_rows_kept == 2 and rep.n_rows_rejected == 0 and rep.n_warnings == 0
    r = df.iloc[0]
    assert r.t_codes == ("plan", "materials") and r.s_codes == ("explain", "steps")
    assert r.minutes == 30 and r.und_score == 1.0 and r.flag == "good"
    n = df.iloc[1]
    assert n.t_codes == () and np.isnan(n.minutes) and np.isnan(n.und_score) and n.flag == "none"
    assert list(df.week) == [1, 1]


def test_malformed_rows_reported_and_rejected():
    rows = [GOOD,
            "2025-13-40,SYNTH B,6-8,Math,none,,,,,none,",          # bad date
            "2025-09-04,SYNTH B,K-2,Math,none,,,,,none,",          # K-5 not in the app
            "2025-09-04,SYNTH B,6-8,Physics,none,,,,,none,",       # bad subject
            "2025-09-04,SYNTH B,6-8,Math,sometimes,,,,,none,",     # bad ai_use
            "2025-09-04,SYNTH B,6-8,Math,none,,,,,maybe,",         # bad flag
            "2025-09-04,,6-8,Math,none,,,,,none,",                 # blank class
            "2025-09-04,SYNTH B,6-8,Math,none",                    # ragged
            ]
    df, rep = read_ai_class_log(_csv(*rows))
    assert len(df) == 1 and rep.n_rows_rejected == 7
    codes = set(rep.issues.code)
    assert {"bad_date", "k5_not_in_app", "bad_subject", "bad_ai_use", "bad_flag", "blank_class", "ragged_row"} <= codes
    assert (rep.issues.severity == "error").sum() == 7


def test_fixable_oddities_warn_and_clean():
    rows = ["2025-09-02,SYNTH C,9-12,ELA,teacher,plan|bogus,explain,12,helped,none,",   # codes/minutes/und
            "2025-09-03,SYNTH C,9-12,ELA,students,,study,45,same,,"]
    df, rep = read_ai_class_log(_csv(*rows))
    assert len(df) == 2 and rep.n_rows_rejected == 0
    c = set(rep.issues.code)
    assert {"unknown_purpose", "purposes_without_use", "bad_minutes", "understanding_without_students",
            "minutes_without_teacher_use", "blank_flag"} <= c
    r0 = df.iloc[0]
    assert r0.t_codes == ("plan",) and r0.s_codes == () and np.isnan(r0.minutes) and np.isnan(r0.und_score)
    assert df.iloc[1].flag == "none" and np.isnan(df.iloc[1].minutes)


def test_duplicate_class_date_dropped_and_k5_only_with_flag():
    df, rep = read_ai_class_log(_csv(GOOD, GOOD))
    assert len(df) == 1 and rep.n_duplicates_dropped == 1
    k5 = "2025-09-02,SYNTH-K5 A,K-2,Math,none,,,,,none,"
    assert len(read_ai_class_log(_csv(k5))[0]) == 0
    assert len(read_ai_class_log(_csv(k5), allow_k5=True)[0]) == 1


def test_unsure_not_scored_and_quoting_and_formula_guard():
    row = '2025-09-02,"\'=SYNTH, A",6-8,Math,students,,explain,,unsure,concern,"note, with comma"'
    df, rep = read_ai_class_log(_csv(row))
    assert df.iloc[0]["class"] == "=SYNTH, A" and np.isnan(df.iloc[0].und_score)
    assert df.iloc[0].note == "note, with comma"


def test_context_join_and_validation(tmp_path):
    log, _ = read_ai_class_log(_csv(GOOD))
    ctxcsv = ",".join(CTX_COLUMNS) + "\nSYNTH A,28,0.2,ban,4,3,2\nSYNTH Z,20,2.5,weird,3,3,3\n"
    p = tmp_path / "ctx.csv"; p.write_text(ctxcsv)
    ctx, iss = read_context(str(p), log)
    assert ctx.loc["SYNTH A", "ctx_district_policy"] == "ban"
    assert np.isnan(ctx.loc["SYNTH Z", "ctx_iep_share"])
    assert {"bad_ctx_value", "context_without_log"} <= set(iss.code)
    j = join_context(log, ctx)
    assert j.iloc[0].ctx_testing_pressure == 4
    with pytest.raises(HeaderError):
        q = tmp_path / "bad.csv"; q.write_text("class,ctx_class_size\nA,3\n")
        read_context(str(q))


def test_accepts_file_like_and_bom():
    df, _ = read_ai_class_log(io.StringIO("﻿" + _csv(GOOD)))
    assert len(df) == 1
