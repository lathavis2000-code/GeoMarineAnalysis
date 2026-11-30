import numpy as np
import pytest

from bsp import tradeoff, transport


@pytest.fixture(scope="module")
def sweep():
    return tradeoff.run_sweep(n_samples=150, n_explore=40, seed=1)


def test_scores_in_unit_interval(sweep):
    for k in ("score_squeeze_block", "score_enzyme_reach_match", "score_nutrient", "score_drug"):
        assert sweep[k].min() >= 0 and sweep[k].max() <= 1, k


def test_columns_present(sweep):
    for c in tradeoff.REQUIRED + tradeoff.SWEPT:
        assert c in sweep


def test_squeeze_score_formula_and_decreasing_in_pmax(sweep):
    d, p = sweep["d_nucleus_squeeze_um"], sweep["p_max_um"]
    ref = np.clip((d - p) / d, 0, 1) * (p < d)
    assert np.allclose(sweep["score_squeeze_block"], ref)
    # decreasing in p_max at fixed d
    pp = np.linspace(0.1, 6, 50)
    sc = np.clip((3.0 - pp) / 3.0, 0, 1) * (pp < 3.0)
    assert np.all(np.diff(sc) <= 0)


def test_admissible_rows_never_violate_cap_and_exploratory_never_in_window(sweep):
    adm = sweep["cap_admissible"] > 0
    cap = sweep["p_max_um"] / sweep["pore_tail_factor"]
    assert np.all(cap[adm] <= sweep["d_nucleus_squeeze_um"][adm] - 1.0 + 1e-9)
    assert adm.sum() >= 150
    expl = ~adm
    assert expl.sum() == 40
    assert np.all(sweep["in_window"][expl] == 0)


def test_empty_window_reported_not_crash():
    res = tradeoff.run_sweep(n_samples=60, n_explore=0, seed=2, R_target=1e6)
    assert res["in_window"].sum() == 0
    txt = tradeoff.summary_text(res)
    assert "EMPTY WINDOW" in txt
    st = tradeoff.window_stats(res)
    assert st["window_fraction"] == 0.0
    fc = tradeoff.failure_counts(res)
    assert fc["counts"]["fail_reach"] == 60


def test_csv_hash_reproducible_and_seed_sensitive(tmp_path):
    h = []
    for sd in (4, 4, 5):
        r = tradeoff.run_sweep(n_samples=40, n_explore=10, seed=sd)
        h.append(tradeoff.write_csv(str(tmp_path / f"s{sd}.csv"), r))
    assert h[0] == h[1] and h[0] != h[2]


def test_bootstrap_ci_contains_estimate(sweep):
    st = tradeoff.window_stats(sweep, sweep["cap_admissible"] > 0)
    assert st["ci95"][0] <= st["window_fraction"] <= st["ci95"][1]


def test_reduced_vs_2d_validation(sweep):
    rows = tradeoff.validate_reduced(sweep, n=6, seed=0)
    assert len(rows) == 6
    assert max(r["R_relerr"] for r in rows) < 0.05
    assert max(r["nf_abserr"] for r in rows) < 0.02


def test_binding_constraint_and_correlations(sweep):
    fc = tradeoff.failure_counts(sweep, sweep["cap_admissible"] > 0)
    assert fc["binding_constraint"] in fc["counts"]
    rho = tradeoff.rank_correlation(sweep)
    assert all(-1 <= v <= 1 for v in rho.values())
