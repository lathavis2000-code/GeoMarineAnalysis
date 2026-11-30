import numpy as np
import pandas as pd

from rcl.arr import ARRParams, classify_arr


def _rows(cid, policy="neutral", n=12, **over):
    base = dict(classroom_id=cid, district_policy=policy, task_type="lesson_prep", ai_user="teacher",
                time_saved_min=15.0, understanding=3.0, understanding_change=0.0,
                assessment_mode=np.nan, bad_episode=False, failure_logged=False,
                days_to_recover=np.nan, new_workflow_trial=False)
    base.update(over)
    return [dict(base) for _ in range(n)]


def test_avoidance_resistance_recovery_and_ban_exclusion():
    rows = []
    rows += _rows("A", task_type="foundational_skill_work", ai_user="none", time_saved_min=0.0, n=6)
    rows += _rows("A", n=6)
    rows += _rows("A_ban", policy="ban", task_type="foundational_skill_work", ai_user="none", time_saved_min=0.0, n=6)
    rows += _rows("A_ban", policy="ban", n=6)
    rows += _rows("R", task_type="assessment", assessment_mode="redesigned", n=6)
    rows += _rows("Rec", bad_episode=True, failure_logged=True, days_to_recover=4.0, new_workflow_trial=True, n=3)
    rows += _rows("Rec", n=3)
    rows += _rows("N", n=8)
    out = classify_arr(pd.DataFrame(rows)).set_index("classroom_id")
    assert out.loc["A", "is_A"] and not out.loc["A_ban", "is_A"]
    assert out.loc["R", "is_R"]
    assert out.loc["Rec", "is_Rec"]
    assert out.loc["N", "arr_labels"] == "none"
    p = ARRParams(exclude_ban=False)
    assert classify_arr(pd.DataFrame(rows), p).set_index("classroom_id").loc["A_ban", "A_contrast"] is not None


def test_inconsistent_ai_free_not_counted():
    rows = _rows("X", task_type="foundational_skill_work", ai_user="none", time_saved_min=30.0, n=6)
    rows += _rows("X", n=6)
    out = classify_arr(pd.DataFrame(rows)).set_index("classroom_id")
    assert not out.loc["X", "is_A"]
