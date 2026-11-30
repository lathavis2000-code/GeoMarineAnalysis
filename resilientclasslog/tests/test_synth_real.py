import os

import pandas as pd
import pytest

from rcl.ingest import GRADES_REAL, REAL_COLUMNS, SUBJECTS_REAL, read_ai_class_log, read_context
from rcl.synth import generate, write_dataset


@pytest.fixture(scope="module")
def ds(tmp_path_factory):
    d = str(tmp_path_factory.mktemp("ds"))
    write_dataset(d, 4, n_classrooms=36, weeks=14, n_k5=4)
    return d


def test_exact_real_header_and_loads_clean(ds):
    with open(os.path.join(ds, "ai_class_log.csv")) as f:
        assert f.readline().strip() == ",".join(REAL_COLUMNS)
    df, rep = read_ai_class_log(os.path.join(ds, "ai_class_log.csv"))
    assert rep.n_rows_rejected == 0 and rep.n_warnings == 0, rep.summary()
    assert set(df.grades) <= set(GRADES_REAL) and set(df.subject) <= set(SUBJECTS_REAL)
    assert df["class"].str.startswith("SYNTH").all()


def test_k5_rows_only_in_labelled_extension_file(ds):
    ext = os.path.join(ds, "synthetic_k5_extension_log.csv")
    assert os.path.exists(ext)
    main_rows, _ = read_ai_class_log(os.path.join(ds, "ai_class_log.csv"))
    assert not main_rows["class"].str.contains("K5").any()
    assert len(read_ai_class_log(ext)[0]) == 0                 # strict loader rejects K-5
    k5, rep = read_ai_class_log(ext, allow_k5=True)
    assert len(k5) > 0 and k5["class"].str.startswith("SYNTH-K5").all()


def test_context_and_truth_joined_by_class(ds):
    log, _ = read_ai_class_log(os.path.join(ds, "ai_class_log.csv"))
    ctx, iss = read_context(os.path.join(ds, "ai_class_log_context_PROPOSED.csv"), log)
    assert len(iss) == 0 and set(ctx.index) == set(log["class"])
    tc = pd.read_csv(os.path.join(ds, "truth_classrooms.csv"))
    assert set(tc["class"]) == set(log["class"])
    assert not {"avoid", "resist", "recover", "theta"} & set(log.columns)   # no truth in the input


def test_deterministic_and_seed_sensitive():
    a = generate(seed=3, n_classrooms=18, weeks=8)[0]
    b = generate(seed=3, n_classrooms=18, weeks=8)[0]
    c = generate(seed=4, n_classrooms=18, weeks=8)[0]
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_one_row_per_class_date_and_field_rules(ds):
    raw = pd.read_csv(os.path.join(ds, "ai_class_log.csv"), dtype=str, keep_default_na=False)
    assert not raw.duplicated(["class", "date"]).any()
    assert (raw.loc[raw.ai_use.isin(["none", "students"]), "teacher_minutes_saved"] == "").all()
    assert (raw.loc[~raw.ai_use.isin(["students", "both"]), "student_understanding"] == "").all()


def test_null_has_no_planted_structure():
    _, _, tc, tp, _, _ = generate(seed=2, n_classrooms=18, weeks=8, null=True)
    assert not tc[["avoid", "resist", "recover"]].any().any() and not tp.true_bleached.any()
    _, _, _, tp2, _, _ = generate(seed=2, n_classrooms=18, weeks=8)
    assert tp2.true_bleached.sum() >= 10
