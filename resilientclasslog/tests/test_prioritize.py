import numpy as np
import pandas as pd

from rcl.baselines import all_baselines, random_masks
from rcl.generate import generate
from rcl.prioritize import (PrioParams, check_representation, n_slots, practice_table,
                            select_portfolio)


def _tbl():
    logs, _, _ = generate(seed=7, n_classrooms=56, weeks=24)
    return practice_table(logs, PrioParams())


def test_table_covers_all_cells():
    t = _tbl()
    assert len(t) == 196 and not t.duplicated(["task_type", "subject", "grade_band"]).any()


def test_selection_size_and_representation():
    t = _tbl()
    sel = select_portfolio(t, "roi")
    assert sel.selected.sum() == n_slots(196, 0.3) == 59
    assert not (sel.selected & ~sel.eligible).any()
    assert check_representation(sel)["satisfied"]


def test_representation_forces_coverage_on_skewed_scores():
    t = _tbl()
    t["eligible"] = True
    t["skew"] = np.where(t.subject == "math", 10.0, 0.0) + np.random.default_rng(0).random(len(t))
    free = select_portfolio(t, "skew", representation=False)
    cons = select_portfolio(t, "skew", representation=True)
    assert free.groupby("subject").selected.sum().min() < cons.groupby("subject").selected.sum().min()
    assert check_representation(cons)["satisfied"]


def test_bleached_rule_on_constructed_table():
    t = _tbl()
    # a cell is bleached only if testable, high use, and low understanding gain
    assert (t.bleached <= t.testable).all()
    b = t[t.bleached]
    assert (b.uc_shrunk <= -0.4).all() and (b.ai_use_share >= b.bleach_share_threshold).all()
    assert not t[t.bleached].eligible.any()


def test_baselines_same_k_and_reproducible():
    t = select_portfolio(_tbl(), "roi").drop(columns=["selected", "reason"])
    masks, draws = all_baselines(t, n_draws=20, seed=3)
    for n in ("pipeline", "pipeline_unconstrained", "naive_time_only", "time_only_constrained", "understanding_only"):
        assert masks[n].sum() == 59, n
    assert (draws["random_pool"].sum(axis=1) == min(59, int(t.eligible.sum()))).all()
    again = random_masks(t, 20, 3, 0.3, False)
    assert (again == draws["random_pool"]).all()
