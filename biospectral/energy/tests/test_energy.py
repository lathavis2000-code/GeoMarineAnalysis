import os, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, ".."))
import datasets as D, scores as S


def test_energy_equals_sum_sq_neighbour_diffs():
    L = D.grid_laplacian(8); r, c = D.edges_of(L)
    U = np.random.default_rng(0).normal(size=(5, 64))
    E = S.dirichlet_energy(U, L)
    assert np.allclose(E, (S.edge_diffs(U, (r, c)) ** 2).sum(1))   # energy IS the sum of squared neighbour differences


def test_constant_has_zero_energy_and_scaling():
    L = D.grid_laplacian(6); u = np.ones((1, 36))
    assert abs(S.dirichlet_energy(u, L)[0]) < 1e-10
    v = np.random.default_rng(1).normal(size=(1, 36))
    assert np.isclose(S.dirichlet_energy(3 * v, L)[0], 9 * S.dirichlet_energy(v, L)[0])
    assert np.isclose(S.rayleigh(3 * v, L)[0], S.rayleigh(v, L)[0])


def test_low_mode_fraction_range_and_smooth_field():
    L = D.grid_laplacian(10)
    w, V = np.linalg.eigh(L.toarray())
    smooth = V[:, 2][None]; rough = V[:, -1][None]
    assert S.high_mode_fraction(smooth, L)[0] < 1e-8
    assert S.high_mode_fraction(rough, L)[0] > 0.99


def test_rayleigh_bounds():
    L = D.grid_laplacian(10); w = np.linalg.eigvalsh(L.toarray())
    U = np.random.default_rng(2).normal(size=(20, 100)); R = S.rayleigh(U, L)
    assert (R >= -1e-9).all() and (R <= w.max() + 1e-9).all()


def test_generators_deterministic_balanced_and_split():
    for mk in (D.make_d1, D.make_d2):
        a = mk(0); b = mk(0)
        assert np.array_equal(a["Xte"], b["Xte"])
        assert a["ytr"].mean() == 0.25 and a["yte"].mean() == 0.25
        assert a["Xtr"].shape[0] == D.N_TR and not np.array_equal(a["Xtr"][:5], a["Xte"][:5])


def test_label_shuffle_gives_chance():
    from sklearn.metrics import roc_auc_score
    d = D.make_d1(0); rng = np.random.default_rng(0)
    s = S.dirichlet_energy(d["Xte"], d["L"]); a = []
    for _ in range(50):
        a.append(roc_auc_score(rng.permutation(d["yte"]), s))
    assert abs(np.mean(a) - 0.5) < 0.03


def test_energy_separates_localised_fault_above_chance_noiseless():
    d = D.make_d1(0, noise=0.01)
    from sklearn.metrics import roc_auc_score
    assert roc_auc_score(d["yte"], S.rayleigh(d["Xte"], d["L"])) > 0.65
