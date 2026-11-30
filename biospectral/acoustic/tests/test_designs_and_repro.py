"""Designs, reproducibility with seed, equal volume, and no mutation of bsp."""
import glob
import hashlib
import os

import numpy as np

import acoustic
from acoustic import analysis, designs, forced, pipeline

BSP_ROOT = os.path.abspath(os.path.join(os.path.dirname(acoustic.__file__), "..", "..", "..", "src", "bsp"))
BSP_TESTS = os.path.abspath(os.path.join(BSP_ROOT, "..", "..", "tests"))


def _hash_tree(*roots):
    h = {}
    for root in roots:
        for f in sorted(glob.glob(os.path.join(root, "**", "*"), recursive=True)):
            if os.path.isfile(f) and "__pycache__" not in f and not f.endswith(".pyc"):
                h[f] = hashlib.sha256(open(f, "rb").read()).hexdigest()
    return h


def test_random_ensemble_equal_volume():
    grid = designs.make_grid(24)
    for kappa in (3.0, 10.0):
        ens = designs.random_ensemble(grid, kappa, 0.62, n=4)
        assert len(ens) == 8
        for e in ens:
            assert abs(e["s"].mean() - 0.62) < 1e-6
            lo, hi = designs.c_bounds(kappa)
            assert e["c"].min() >= lo - 1e-12 and e["c"].max() <= hi + 1e-12


def test_shuffle_preserves_histogram():
    c = np.random.default_rng(0).uniform(0.3, 3, (24, 31))
    s = designs.shuffle_blocks(c, 5)
    assert np.allclose(np.sort(s.ravel()), np.sort(c.ravel())) and not np.allclose(s, c)


def test_reproducible_with_seed_and_bsp_unmodified(tmp_path):
    before = _hash_tree(BSP_ROOT, BSP_TESTS)
    assert before
    args = (3.0, 16, 7, 6, 1e-2, 0, None)
    r1 = designs.optimise_one(args)
    r2 = designs.optimise_one(args)
    assert np.array_equal(r1["c"], r2["c"]) and float(r1["ipr"]) == float(r2["ipr"])
    r3 = designs.optimise_one((3.0, 16, 8, 6, 1e-2, 0, None))
    assert not np.array_equal(r1["c"], r3["c"])
    # cache round trip
    c1 = designs.optimise_one((3.0, 16, 7, 6, 1e-2, 0, str(tmp_path)))
    c2 = designs.optimise_one((3.0, 16, 7, 6, 1e-2, 0, str(tmp_path)))
    assert np.array_equal(c1["c"], c2["c"]) and np.array_equal(c1["c"], r1["c"])
    # forced spectra reproducible, and the design array is not mutated
    N = 16
    om = np.linspace(3.5, 8.0, 5)
    c = r1["c"].copy()
    key = tuple(om)
    a = pipeline.spectrum_job(("k", c, (0.05,), N, key))[1][0.05]
    b = pipeline.spectrum_job(("k", c, (0.05,), N, key))[1][0.05]
    assert np.array_equal(a["TL"], b["TL"]) and np.array_equal(c, r1["c"])
    ens1 = designs.random_ensemble(designs.make_grid(N), 10.0, 0.5, n=2)
    ens2 = designs.random_ensemble(designs.make_grid(N), 10.0, 0.5, n=2)
    assert all(np.array_equal(x["c"], y["c"]) for x, y in zip(ens1, ens2))
    assert _hash_tree(BSP_ROOT, BSP_TESTS) == before       # bsp sources and tests untouched


def test_kill_criterion_logic_synthetic():
    rng = np.random.default_rng(0)
    rnd = rng.normal(3.0, 0.5, 40)
    # designed clearly above everything and above uniform by > 1 dB
    r = analysis.compare(np.array([8.0, 8.5, 9.0]), rnd, 2.9)
    assert r["distinguishable_from_random"] and r["distinguishable_from_uniform"] and not r["kill_criterion_triggered"]
    assert r["frac_random_ge_designed_median"] == 0.0
    # designed sits inside the random cloud and near uniform -> kill criterion triggered
    r = analysis.compare(np.array([3.0, 3.1, 2.9]), rnd, 3.0)
    assert r["kill_criterion_triggered"] and not r["designed_useful"]
    # designed worse than random and distinguishable: distinguishable, but not "better"
    r = analysis.compare(np.array([0.5, 0.6, 0.4]), rnd, 3.0)
    assert r["distinguishable_from_random"] and not r["designed_better_than_random"]


def test_correlation_helper():
    x = np.arange(30.0)
    assert analysis.correlation(x, 2 * x)["correlates"]
    assert not analysis.correlation(x, np.random.default_rng(0).normal(size=30))["correlates"]
    assert np.isnan(analysis.correlation(np.ones(5), np.arange(5.0))["rho"])
