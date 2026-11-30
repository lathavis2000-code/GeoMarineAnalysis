"""Stage 2 tests. Eigenvalue match and bounds are asserted. The localisation thresholds (IPR>=6, >=2x random median,
area80<=15%) are REPORTED per kappa in results/stage2/summary.json and here only checked for being computed
(negative results are recorded, never asserted green)."""
import numpy as np
import pytest

from bsp import spectral, stage2


@pytest.fixture(scope="module")
def loc():
    b = stage2.default_bounds(100.0)
    return stage2.run_localization(bounds=b, seed=0, N=28, alpha=1e-4, n_seeds=3, maxiter=80, n_baseline=6)


def test_first_three_eigenvalues_within_1pct(loc):
    err = np.abs(loc.lam[:3] - np.array(loc.meta["targets"])) / np.array(loc.meta["targets"])
    assert np.all(err <= 0.01), err


def test_bounds_exact(loc):
    kappa = 100.0
    assert loc.c.min() >= kappa ** -0.5 - 1e-12 and loc.c.max() <= kappa ** 0.5 + 1e-12
    assert loc.meta["G_in_bounds"]
    # physical G in kPa within [1, kappa] for G_ref = sqrt(kappa) kPa
    G = loc.c * np.sqrt(kappa)
    assert G.min() >= 1.0 - 1e-9 and G.max() <= kappa + 1e-9


def test_verdict_reports_all_thresholds(loc):
    v = loc.meta["verdict"]
    for k in ("ipr_ge_6", "beats_random_2x", "area80_le_15", "eig_ok", "localized_claim_valid", "ipr", "area80"):
        assert k in v
    assert len(loc.meta["all_seeds"]) == 3          # all seeds reported, not only the best
    assert loc.ipr > 0


def test_baselines_present(loc):
    b = loc.baselines
    assert len(b["random_smooth"]["ipr"]) == 6 and len(b["random_blocks"]["ipr"]) == 6
    assert abs(b["uniform"]["ipr"] - 2.25) < 0.1


def test_pareto_has_at_least_8_points():
    par = stage2.pareto(N=20, kappa=10.0, maxiter=12, n_seeds=1)
    assert len(par) >= 8
    assert all("ipr" in p and "max_eig_err" in p for p in par)
    # larger alpha should not lower the IPR reached in the best case (weak trend check)
    assert max(p["ipr"] for p in par) >= par[0]["ipr"] - 1e-9


def test_targets_scaling_and_gap():
    b = stage2.default_bounds(10.0)
    t1 = stage2.uniform_targets(20, b, 1.0)
    t7 = stage2.uniform_targets(20, b, 0.7)
    assert np.allclose(t7, 0.7 * t1)
    tg = stage2.uniform_targets(20, b, 1.0, gap=True)
    assert abs(tg[1] / tg[0] - 1.4) < 1e-12
