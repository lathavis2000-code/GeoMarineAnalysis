"""Tests for the v4 portfolio (SYNTHETIC prototype; docs/11, docs/11b)."""
import os

import numpy as np
import pytest

from rcl import portfolio_v4 as V
from rcl import pipeline_v4 as PV
from rcl import synth_ext as X
from rcl.ingest_ext import load_extended

SRC = os.path.join(os.path.dirname(__file__), "..", "src", "rcl")


@pytest.fixture(scope="module")
def ds(tmp_path_factory):
    d = str(tmp_path_factory.mktemp("v4"))
    PV.generate_v4(d, [9601], 9699, n_classrooms=144, weeks=36)
    return d


def _fit(ds, name):
    log, _, _ = load_extended(os.path.join(ds, PV.CELL, name, PV.EXT_FILE))
    f = V.V4Fit(log, V.V4Params(n_boot=30, n_perm=30, n_skill_splits=3))
    return f, f.run(n_boot=30, n_perm=30, n_skill=3)


@pytest.fixture(scope="module")
def structured(ds):
    return _fit(ds, "seed_9601")


def test_milp_feasible_budget_and_representation():
    u = np.array([1.0, .99, .98, .97, .5, .4])
    stratum = np.array(["a"] * 6)
    fam = np.array(["x", "x", "x", "x", "y", "z"])
    x0, _ = V.solve_ilp(u, stratum, fam, {"a": (0, 3)}, 0.0)
    assert x0.sum() == 3 and x0[:3].all()
    x1, _ = V.solve_ilp(u, stratum, fam, {"a": (0, 3)}, 2.0)      # sqrt returns favour diversity
    assert x1.sum() == 3 and (x1[4] or x1[5])
    assert V.solve_ilp(np.zeros(0), np.zeros(0), np.zeros(0), {}, 0.1)[0].size == 0


def test_budget_respected(structured):
    t = structured[1]["table"]
    assert t.selected.sum() <= 92
    per = t[t.selected].groupby("stratum").size()
    assert per.max() <= 6 and (per > 5).sum() <= 2
    assert not (t.selected & (t.bleached | t.watch | ~t.eligible)).any()


def test_stratum_representation(structured):
    t = structured[1]["table"]
    for s, g in t.groupby("stratum"):
        assert g.selected.sum() >= min(g.eligible.sum(), 5)


def test_determinism(ds, structured):
    _, r2 = _fit(ds, "seed_9601")
    a, b = structured[1]["table"], r2["table"]
    assert (a.selected.values == b.selected.values).all()
    assert np.allclose(a.risk_adj_value, b.risk_adj_value)


def test_null_selects_little(ds):
    _, r = _fit(ds, "null_seed_9699")
    assert r["table"].selected.mean() <= 0.05


def test_no_truth_access():
    src = open(os.path.join(SRC, "portfolio_v4.py")).read()
    assert "truth_practices" not in src and "read_csv" not in src
    assert "true_roi" not in src


def test_eval_seeds_guarded(tmp_path):
    PV.generate_v4(str(tmp_path), [5101], None, n_classrooms=36, weeks=8)
    with pytest.raises(PermissionError):
        PV.analyze_v4(str(tmp_path), str(tmp_path / "r"))
