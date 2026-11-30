import numpy as np
import pytest

from rcl.generate import generate
from rcl.resilience import COMPS, DEFAULT_WEIGHTS, components, score, sensitivity, top_set


@pytest.fixture(scope="module")
def comps():
    logs, _, _ = generate(seed=5, n_classrooms=28, weeks=20)
    return components(logs)


def test_weights_sum_to_one():
    assert abs(sum(DEFAULT_WEIGHTS.values()) - 1) < 1e-9


def test_components_bounded(comps):
    for k in COMPS:
        assert comps[k].between(0, 1).all()


def test_score_range_and_weight_scale_invariance(comps):
    s = score(comps)
    assert s.between(0, 100).all()
    s2 = score(comps, {k: 10 * v for k, v in DEFAULT_WEIGHTS.items()})
    assert np.allclose(s, s2)


def test_higher_understanding_higher_score(comps):
    c = comps.copy()
    c.loc[0, "U"] = min(1.0, c.loc[0, "U"] + 0.2)
    assert score(c).iloc[0] >= score(comps).iloc[0]


def test_sensitivity_runs(comps):
    summ, df, freq = sensitivity(comps, n_draws=50, seed=1)
    assert -1 <= summ["spearman_median"] <= 1
    assert len(df) == 12 and freq.between(0, 1).all()
    assert len(top_set(score(comps))) == int(np.ceil(0.3 * len(comps)))
