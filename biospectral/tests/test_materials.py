import numpy as np
import pytest

from bsp import materials
from bsp.params import MaterialParams, SoluteParams, EnzymeParams, check_cap, derive_cap


def test_monotone_in_s(mat):
    s = np.linspace(0, 1, 50)
    assert np.all(np.diff(materials.pore_size(s, mat)) > 0)
    assert np.all(np.diff(materials.porosity(s, mat)) > 0)
    assert np.all(np.diff(materials.mesh_size_nm(s, mat)) > 0)
    D = materials.D_eff(s, mat, SoluteParams.mmp())
    assert np.all(np.diff(D) >= 0)


def test_renkin_limits():
    assert materials.renkin(0.0) == 1.0
    l = np.linspace(0, 0.95, 100)
    H = materials.renkin(l)
    assert np.all(np.diff(H) < 0)
    assert materials.renkin(0.95) > 0


def test_pore_size_bounds_and_cap_enforcement(mat):
    s = np.linspace(-1, 2, 200)
    p = materials.pore_size(s, mat)
    assert p.min() >= mat.pore_min_um - 1e-12 and p.max() <= mat.pore_cap_um + 1e-12
    assert mat.pore_cap_um <= mat.d_squeeze_um - mat.margin_um + 1e-12


def test_cap_rules_raise():
    with pytest.raises(ValueError):
        check_cap(2.5, 3.0, 1.0)
    with pytest.raises(ValueError):
        MaterialParams(d_squeeze_um=3.0, margin_um=1.0, pore_cap_um=2.5)
    with pytest.raises(ValueError):
        derive_cap(1.0, 0.8, pore_min_um=1.0)
    assert check_cap(2.0, 3.0, 1.0) == 2.0       # edge: cap = threshold - margin is allowed


@pytest.mark.parametrize("solute", [SoluteParams.glucose(), SoluteParams.mmp()])
def test_analytic_derivatives_vs_fd(mat, solute):
    enz = EnzymeParams.from_params(theta_b=0.5)
    s = np.linspace(0.05, 0.95, 19)
    f = materials.fields(s, mat, solute, enz)
    e = 1e-6
    fp = materials.fields(s + e, mat, solute, enz)
    fm = materials.fields(s - e, mat, solute, enz)
    for key, dkey in (("D", "dD_ds"), ("cap", "dcap_ds"), ("loss", "dloss_ds")):
        fd = (fp[key] - fm[key]) / (2 * e)
        # kink where the Renkin argument clips (mmp at low s): skip those entries
        ok = f["lam"] < 0.94 if key == "D" else np.ones_like(s, bool)
        assert np.allclose(f[dkey][ok], fd[ok], rtol=1e-6, atol=1e-12)


def test_contrast_reports_reach_ratio(mat, mmp, enz):
    c = materials.contrast(mat, mmp, enz)
    assert c["D_ratio"] > 1 and c["ell_ratio"] > 1
    assert np.isclose(c["ell_ratio"], np.sqrt(c["D_ratio"]) / np.sqrt(
        materials.fields(np.array([1.0]), mat, mmp, enz)["loss"][0] / materials.fields(np.array([0.0]), mat, mmp, enz)["loss"][0]))
