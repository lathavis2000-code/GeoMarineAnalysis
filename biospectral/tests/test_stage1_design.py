import hashlib

import numpy as np
import pytest

from bsp import materials, stage1
from bsp.grid import Grid
from bsp.params import ReachTarget


@pytest.fixture(scope="module")
def design(mat, mmp, enz):
    g = Grid(80, 400.0)
    tg = stage1.default_target(g, mat, mmp, enz)
    res = stage1.run_design(tg, mat, enz, seed=0, N=80, L=400.0, seeds=[0, 1], maxiter=150, solute=mmp)
    return res, tg


def test_anisotropic_target_hit_within_5pct(design):
    res, tg = design
    ex = abs(res.reach["Rx"] - tg.Rx_um) / tg.Rx_um
    ey = abs(res.reach["Ry"] - tg.Ry_um) / tg.Ry_um
    assert ex <= 0.05 and ey <= 0.05, (ex, ey, res.all_seed_J)


def test_uniform_baseline_cannot_do_anisotropy(design):
    res, _ = design
    assert res.baseline["err"] > 0.20


def test_cap_never_violated(design, mat):
    res, _ = design
    assert res.cap_ok
    assert materials.pore_size(res.s, mat).max() <= mat.pore_cap_um + 1e-12
    assert mat.pore_cap_um <= mat.d_squeeze_um - mat.margin_um + 1e-12
    assert res.feasible


def test_grid_independence_N_to_2N(design, mat, mmp, enz):
    res, tg = design
    R1, _ = stage1.reevaluate(res.theta, res.meta["beta"], res.meta["filter_radius_cells"], 80, 400.0, mat, mmp, enz, tg)
    R2, _ = stage1.reevaluate(res.theta, res.meta["beta"], 2 * res.meta["filter_radius_cells"], 160, 400.0, mat, mmp, enz, tg)
    ch = max(abs(R2["Rx"] - R1["Rx"]) / R1["Rx"], abs(R2["Ry"] - R1["Ry"]) / R1["Ry"])
    assert ch < 0.03


def test_infeasible_target_flagged_without_exception(mat, mmp, enz):
    tg = ReachTarget(Rx_um=1e4, Ry_um=1.0, E_thr_rel=enz.E_thr_rel)
    res = stage1.run_design(tg, mat, enz, seed=0, N=24, L=400.0, seeds=[0], maxiter=3, solute=mmp, betas=(4.0,))
    assert res.feasible is False and res.cap_ok


def test_seed_reproducible(mat, mmp, enz):
    g = Grid(24, 400.0)
    tg = stage1.default_target(g, mat, mmp, enz)
    h = []
    for _ in range(2):
        r = stage1.run_design(tg, mat, enz, seed=3, N=24, L=400.0, seeds=[3], maxiter=10, solute=mmp, betas=(4.0,))
        h.append(hashlib.sha256(r.s.tobytes()).hexdigest())
    assert h[0] == h[1]
