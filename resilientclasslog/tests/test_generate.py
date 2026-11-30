import pandas as pd
import pytest

from rcl.generate import generate
from rcl.schema import GRADES, LOG_COLUMNS, SUBJECTS, TASKS


@pytest.fixture(scope="module")
def small():
    return generate(seed=1, n_classrooms=28, weeks=20)


def test_columns_and_origin(small):
    logs, tc, tp = small
    assert list(logs.columns) == LOG_COLUMNS
    assert (logs.data_origin == "SYNTHETIC").all()
    assert len(tp) == len(TASKS) * len(SUBJECTS) * len(GRADES)


def test_deterministic():
    a = generate(seed=3, n_classrooms=28, weeks=10)[0]
    b = generate(seed=3, n_classrooms=28, weeks=10)[0]
    c = generate(seed=4, n_classrooms=28, weeks=10)[0]
    pd.testing.assert_frame_equal(a, b)
    assert not a.equals(c)


def test_ranges_and_missing(small):
    logs, _, _ = small
    assert logs.understanding.dropna().between(1, 5).all()
    assert logs.understanding_change.dropna().between(-2, 2).all()
    assert (logs.time_saved_min.dropna() >= 0).all()
    assert 0 < logs.understanding.isna().mean() < 0.3
    assert set(logs.grade_band) <= set(GRADES)


def test_all_strata_present(small):
    logs, tc, _ = small
    assert tc.groupby(["subject", "grade_band"]).ngroups == 28


def test_null_has_no_planted_structure():
    _, tc, tp = generate(seed=2, n_classrooms=28, weeks=10, null=True)
    assert not tc[["avoid", "resist", "recover"]].any().any()
    assert not tp.true_bleached.any()


def test_structured_has_planted_bleached():
    _, _, tp = generate(seed=2, n_classrooms=28, weeks=10)
    assert tp.true_bleached.sum() >= 20
