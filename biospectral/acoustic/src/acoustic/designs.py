"""Design generation: optimised (bsp stage-2 optimiser, read-only reuse), equal-volume random disorder, uniform.

Mapping: c(x,y) = 1/rho(x,y) in [kappa^-1/2, kappa^1/2] (bsp convention, c_ref = 1), K = 1. The eigenproblem
-div(c grad p) = lambda p with Dirichlet sides is the bsp stage-2 problem; lambda = omega^2.
Random baselines follow bsp.stage2.baselines (smooth: random node values, interpolated, Gaussian-filtered, sigmoid;
blocks: 4x4-cell random blocks, filtered, sigmoid) but are shifted by a constant so that mean(s) (hence mean(c),
the stiff-phase volume fraction) equals a requested value ("equal volume").
"""
import hashlib
import json
import os

import numpy as np

from bsp import design_field as dfld
from bsp import fv, spectral, stage2
from bsp.grid import Grid


def make_grid(N, aspect=1.3):
    return Grid(N, 1.0, Nx=int(round(aspect * N)))


def c_bounds(kappa):
    return float(kappa) ** -0.5, float(kappa) ** 0.5


def c_from_s(s, kappa):
    lo, hi = c_bounds(kappa)
    return lo + np.asarray(s) * (hi - lo)


def mode_ipr(c, grid, j=0, k=6):
    """IPR of Dirichlet eigenmode j and of the mean over the first 3 modes (bsp.spectral)."""
    lam, U, _ = spectral.eigen_solve(c, grid, fv.DIRICHLET, k=k)
    return dict(ipr1=float(spectral.ipr(U[:, j], grid)),
                ipr_mean3=float(np.mean([spectral.ipr(U[:, i], grid) for i in range(3)])),
                lam=[float(x) for x in lam[:k]])


# ------------------------------------------------------------------ optimised designs
def _cache_path(cache_dir, kappa, N, seed, maxiter, alpha, refine):
    key = dict(kappa=kappa, N=N, seed=seed, maxiter=maxiter, alpha=alpha, refine=refine)
    h = hashlib.sha1(json.dumps(key, sort_keys=True).encode()).hexdigest()[:10]
    return os.path.join(cache_dir, f"opt_k{kappa:g}_N{N}_s{seed}_{h}.npz")


def optimise_one(args):
    """One multi-start member (stage-2 optimiser with eigenvalue targets + IPR objective). Picklable for Pool.
    seed index 0 starts from the soft-island initial guess (as bsp run_localization), others from random theta."""
    kappa, N, seed, maxiter, alpha, refine, cache_dir = args
    path = _cache_path(cache_dir, kappa, N, seed, maxiter, alpha, refine) if cache_dir else None
    if path and os.path.exists(path):
        d = np.load(path)
        return {k: d[k] for k in d.files}
    bounds = stage2.default_bounds(kappa)
    targets = stage2.uniform_targets(N, bounds)
    prob = stage2.Stage2Problem(N, bounds, targets, 0, alpha, refine=refine)
    init = stage2.soft_inclusion_theta(prob) if seed == 0 else None
    r = stage2.optimise(prob, seed, maxiter=maxiter, init=init)
    out = dict(c=r["c"], s=r["s"], U=r["U"], lam=r["lam"], ipr=np.array(r["ipr"]), eig_err=r["eig_err"],
               eig_err_fine=r.get("eig_err_fine", r["eig_err"]), seed=np.array(seed))
    if path:
        os.makedirs(cache_dir, exist_ok=True)
        np.savez(path, **out)
    return out


def judge_optimised(kappa, N, runs, alpha, refine, n_baseline=20):
    """Apply the unchanged bsp stage-2 acceptance (`stage2.judge`) to each optimised run against bsp's own
    random baselines (n_baseline smooth + n_baseline blocks, NOT volume matched; that is bsp's definition)."""
    bounds = stage2.default_bounds(kappa)
    targets = stage2.uniform_targets(N, bounds)
    prob = stage2.Stage2Problem(N, bounds, targets, 0, alpha, refine=refine)
    base = stage2.baselines(prob, n_baseline)
    out = []
    for r in runs:
        run = dict(U=r["U"], ipr=float(r["ipr"]), eig_err=r["eig_err"], eig_err_fine=r["eig_err_fine"])
        v = stage2.judge(prob, run, base)
        v.pop("random_baseline_caveat", None)
        out.append(v)
    return out, dict(random_smooth_ipr=base["random_smooth"]["ipr"].tolist(),
                     random_blocks_ipr=base["random_blocks"]["ipr"].tolist(),
                     uniform_ipr=float(base["uniform"]["ipr"]))


# ------------------------------------------------------------------ random disorder (equal volume)
def _bisect_shift(f, target, lo=-6.0, hi=6.0, it=60):
    """f(b) increasing in b; find b with f(b) = target."""
    for _ in range(it):
        mid = 0.5 * (lo + hi)
        if f(mid) < target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def random_smooth(grid, kappa, seed, mean_s, Q=10, aspect=1.3, filt=1.5, beta=4.0):
    rng = np.random.default_rng(seed)
    th = rng.normal(0, 1.5, (Q, int(round(aspect * Q))))
    f = lambda b: dfld.build(th + b, grid, beta, filt)[0].mean()
    b = _bisect_shift(f, mean_s)
    s, _ = dfld.build(th + b, grid, beta, filt)
    return s


def random_blocks(grid, kappa, seed, mean_s, bl=4, beta=8.0):
    rng = np.random.default_rng(seed)
    w = rng.normal(0, 1.0, (int(np.ceil(grid.Ny / bl)), int(np.ceil(grid.Nx / bl))))
    z = np.kron(w, np.ones((bl, bl)))[:grid.Ny, :grid.Nx]
    Wy, Wx = dfld._filter_matrix(grid.Ny, 1.0), dfld._filter_matrix(grid.Nx, 1.0)
    z = Wy @ z @ Wx.T
    f = lambda b: (1 / (1 + np.exp(-beta * (z + b)))).mean()
    b = _bisect_shift(f, mean_s)
    return 1 / (1 + np.exp(-beta * (z + b)))


def random_ensemble(grid, kappa, mean_s, n=20, seed0=100):
    """n smooth + n block designs with mean(s) == mean_s. Returns list of dict(kind, seed, c, s)."""
    out = []
    for k in range(n):
        s = random_smooth(grid, kappa, seed0 + k, mean_s)
        out.append(dict(kind="smooth", seed=seed0 + k, s=s, c=c_from_s(s, kappa)))
    for k in range(n):
        s = random_blocks(grid, kappa, seed0 + 1000 + k, mean_s)
        out.append(dict(kind="blocks", seed=seed0 + 1000 + k, s=s, c=c_from_s(s, kappa)))
    return out


def uniform(grid, value=1.0):
    return np.full((grid.Ny, grid.Nx), float(value))


def shuffle_blocks(c, seed, bl=2):
    """Equal-histogram control: randomly permute bl x bl blocks of the (cropped) design c (same volume fraction and same
    value distribution, spatial arrangement destroyed; leftover edge rows/columns stay in place)."""
    rng = np.random.default_rng(seed)
    Ny, Nx = c.shape
    ny, nx = Ny // bl, Nx // bl
    out = c.copy()
    blocks = [c[i * bl:(i + 1) * bl, j * bl:(j + 1) * bl].copy() for i in range(ny) for j in range(nx)]
    perm = rng.permutation(len(blocks))
    for k, (i, j) in enumerate((i, j) for i in range(ny) for j in range(nx)):
        out[i * bl:(i + 1) * bl, j * bl:(j + 1) * bl] = blocks[perm[k]]
    return out


# ------------------------------------------------------------------ soft-island nulls (same structure type as the optimised design)
def island_field(shape, cy, cx, ry, rx, ang, mean_s, s_in=0.0, w=0.15):
    """Soft elliptical island (s = s_in, low c) in a stiff matrix (s = 1), edge width w (units of the panel height).
    The size scale of the ellipse is bisected so that mean(s) equals `mean_s` (equal volume). Returns None if that
    mean is not reachable for the given shape/contrast (caller resamples). Coordinates: panel height = 1."""
    Ny, Nx = shape
    X, Y = np.meshgrid((np.arange(Nx) + .5) / Ny, (np.arange(Ny) + .5) / Ny)
    u = (X - cx) * np.cos(ang) + (Y - cy) * np.sin(ang)
    v = -(X - cx) * np.sin(ang) + (Y - cy) * np.cos(ang)
    d = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    f = lambda k: s_in + (1.0 - s_in) / (1 + np.exp(-(d * k - 1) / w))
    lo, hi = .05, 60.
    if not (f(hi).mean() >= mean_s >= f(lo).mean()):
        return None
    for _ in range(60):
        mid = .5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid).mean() < mean_s else (lo, mid)
    return f(.5 * (lo + hi))


def sample_island_params(rng, s_in_max=0.0):
    """Random island: centre inside the panel, semi-axes, orientation and (optionally) contrast s_in in [0, s_in_max]."""
    return dict(cy=float(rng.uniform(.3, .7)), cx=float(rng.uniform(.3, 1.0)), ry=float(rng.uniform(.2, .45)),
                rx=float(rng.uniform(.2, .55)), ang=float(rng.uniform(0, np.pi)),
                s_in=float(rng.uniform(0, s_in_max)) if s_in_max > 0 else 0.0)


def random_island(shape, mean_s, rng, s_in_max=0.0, tries=50):
    """Draw random island parameters until an equal-volume field exists. Returns (s, params)."""
    for _ in range(tries):
        p = sample_island_params(rng, s_in_max)
        s = island_field(shape, mean_s=mean_s, **p)
        if s is not None:
            return s, p
    raise RuntimeError("no equal-volume island found")


def random_island_ensemble(grid, kappa, mean_s, n=40, seed0=700):
    """Fair null: n random equal-volume soft islands (same structure type as the optimised design: one low-c island
    in a stiff matrix, contrast s_in = 0, random position / size / aspect / angle). Mean(s) matched to ~1e-10."""
    out = []
    for k in range(n):
        s, p = random_island((grid.Ny, grid.Nx), mean_s, np.random.default_rng(seed0 + k))
        out.append(dict(kind="island", seed=seed0 + k, s=s, c=c_from_s(s, kappa), params=p))
    return out


def translate_ensemble(grid, kappa, s_opt, n=40, seed0=900, max_dmean=0.005):
    """Position-only null: the optimised field itself (same size, shape, contrast, nearly the same area) moved by a
    random integer shift (|dy| <= 10, |dx| <= 12 cells, edge-replicated). Shifts that change mean(s) by more than
    max_dmean are redrawn. Shift (0, 0) is excluded."""
    from scipy import ndimage
    rng = np.random.default_rng(seed0)
    out, target = [], float(s_opt.mean())
    while len(out) < n:
        dy, dx = int(rng.integers(-10, 11)), int(rng.integers(-12, 13))
        if dy == 0 and dx == 0:
            continue
        s = ndimage.shift(s_opt, (dy, dx), order=0, mode="nearest")
        if abs(s.mean() - target) > max_dmean:
            continue
        out.append(dict(kind="translated", seed=seed0 + len(out), s=s, c=c_from_s(s, kappa), shift=(dy, dx)))
    return out
