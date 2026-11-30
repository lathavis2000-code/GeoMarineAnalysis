"""Energy scores and baselines. All scores: higher = more 'bad'. Pure functions of (U, operator)."""
import numpy as np
import scipy.sparse as sp


def dirichlet_energy(U, L):
    """E = u^T L u per row (L graph/mesh Laplacian, optionally c-weighted operator)."""
    return np.einsum("ij,ij->i", U, (L @ U.T).T)


def rayleigh(U, L):
    return dirichlet_energy(U, L) / (np.einsum("ij,ij->i", U, U) + 1e-12)


_cache = {}
def low_modes(L, k=8):
    key = (L.shape, L.nnz, round(float(L.diagonal().sum()), 6), round(float(abs(L).sum()), 6), k)
    if key not in _cache:
        w, V = np.linalg.eigh(L.toarray())
        _cache[key] = V[:, 1:k + 1]            # skip the constant mode
    return _cache[key]


def high_mode_fraction(U, L, k=8):
    """1 - (energy of u in the k lowest nontrivial modes) / (total energy after removing the mean)."""
    Uc = U - U.mean(1, keepdims=True)
    V = low_modes(L, k)
    low = ((Uc @ V) ** 2).sum(1)
    return 1.0 - low / ((Uc ** 2).sum(1) + 1e-12)


def edge_diffs(U, edges):
    r, c = edges
    return U[:, r] - U[:, c]


def max_grad(U, edges):
    return np.abs(edge_diffs(U, edges)).max(1)


def max_z_grad(U, edges):
    D = np.abs(edge_diffs(U, edges))
    return ((D - D.mean(1, keepdims=True)) / (D.std(1, keepdims=True) + 1e-12)).max(1)


def summary_features(U, edges):
    from scipy.stats import skew, kurtosis
    D = np.abs(edge_diffs(U, edges))
    return np.column_stack([U.mean(1), U.var(1), skew(U, 1), kurtosis(U, 1), U.max(1), U.min(1), D.max(1), D.mean(1)])


def energy_features(U, L, Lw=None):
    f = [dirichlet_energy(U, L), rayleigh(U, L), high_mode_fraction(U, L)]
    if Lw is not None:
        f += [dirichlet_energy(U, Lw)]
    return np.column_stack(f)
