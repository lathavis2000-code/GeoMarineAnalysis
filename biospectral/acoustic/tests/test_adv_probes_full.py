"""Heavy adversarial probes (several minutes, 4 processes). Run: ADV_FULL=1 python -m pytest tests/test_adv_probes_full.py -q -s
These tests ASSERT THE FINDINGS OF THE VERIFICATION (some unfavourable to the 'optimiser beats random' claim)."""
import concurrent.futures as cf
import os

import numpy as np
import pytest

import acoustic
from acoustic import designs, forced, pipeline

pytestmark = pytest.mark.skipif(not os.environ.get("ADV_FULL"), reason="set ADV_FULL=1 (slow)")
ROOT = os.path.abspath(os.path.join(os.path.dirname(acoustic.__file__), "..", ".."))
FULL = os.path.join(ROOT, "results", "full")
N = 32


def opt_c(kappa, seed=0):
    p = designs._cache_path(os.path.join(FULL, "design_cache"), float(kappa), N, seed, 120, 1e-2, 2)
    return np.load(p)["c"]


def mean_s(kappa):
    return float(np.mean([np.load(designs._cache_path(os.path.join(FULL, "design_cache"), float(kappa), N, s, 120, 1e-2, 2))["s"].mean()
                          for s in range(8)]))


def island(shape, cy, cx, ry, rx, ang, ms, w=0.15):
    """Soft ellipse (s = 0, low c) in a stiff matrix (s = 1); radius scale bisected so that mean(s) == ms (equal volume)."""
    Ny, Nx = shape
    X, Y = np.meshgrid((np.arange(Nx) + .5) / Ny, (np.arange(Ny) + .5) / Ny)
    u = (X - cx) * np.cos(ang) + (Y - cy) * np.sin(ang)
    v = -(X - cx) * np.sin(ang) + (Y - cy) * np.cos(ang)
    d = np.sqrt((u / rx) ** 2 + (v / ry) ** 2)
    f = lambda k: 1 / (1 + np.exp(-(d * k - 1) / w))
    lo, hi = .05, 60.
    for _ in range(60):
        mid = .5 * (lo + hi)
        lo, hi = (mid, hi) if f(mid).mean() < ms else (lo, mid)
    return f(.5 * (lo + hi))


def _tl(a):
    c, eta, n_freq = a
    om, _ = pipeline.band(N, n_freq=n_freq)
    return pipeline._problem(N, c.shape[1], tuple(om)).spectrum(c, eta, False)["TL"].mean()


def pmap(cs, eta, n_freq=240):
    with cf.ProcessPoolExecutor(4) as ex:
        return np.array(list(ex.map(_tl, [(c, eta, n_freq) for c in cs], chunksize=1)))


def test_fair_null_equal_volume_random_soft_islands_kappa10():
    kap, ms = 10, mean_s(10)
    r = np.random.default_rng(7)
    cs = []
    for _ in range(24):
        ry, rx = r.uniform(.2, .45), r.uniform(.2, .55)
        cs.append(designs.c_from_s(island((N, 42), r.uniform(.3, .7), r.uniform(.3, 1.0), ry, rx, r.uniform(0, np.pi), ms), kap))
    o = pmap([opt_c(kap)], 0.05)[0]
    v = pmap(cs, 0.05)
    print("kappa10 eta0.05 optimised %.2f, islands median %.2f max %.2f, n>=opt %d/24" % (o, np.median(v), v.max(), (v >= o).sum()))
    assert (v >= o).sum() >= 1          # FINDING: the optimised design is not separable from equal-volume random soft islands
    assert o > np.median(v)             # but it is above their median


def test_direct_tl_random_search_beats_eigen_ipr_optimiser_kappa10():
    kap, ms = 10, mean_s(10)
    r = np.random.default_rng(123)
    cs = []
    for _ in range(60):
        ry, rx = r.uniform(.2, .45), r.uniform(.2, .55)
        cs.append(designs.c_from_s(island((N, 42), r.uniform(.3, .7), r.uniform(.3, 1.0), ry, rx, r.uniform(0, np.pi), ms), kap))
    proxy = pmap(cs, 0.05, n_freq=96)
    best = cs[int(np.argmax(proxy))]
    full = pmap([best, opt_c(kap)], 0.05)
    print("best of 60 random islands (TL-selected) %.2f vs eigen-IPR optimised %.2f" % tuple(full))
    assert full[0] > full[1]            # FINDING (60 forward-solve trials, no eigen/IPR machinery)


def test_resampled_N_refinement_band_tl_stable():
    from scipy import ndimage
    kap = 10
    c32 = opt_c(kap)
    om32, _ = pipeline.band(N, n_freq=240)
    vals = []
    for n in (32, 48, 64):
        npn = int(round(1.3 * n))
        c = c32 if n == 32 else ndimage.zoom(c32, (n / 32, npn / c32.shape[1]), order=1, mode="nearest")
        fp = forced.ForcedProblem(forced.make_geometry(1.0 / n, n, npn), om32)
        vals.append(fp.spectrum(c, 0.05, False)["TL"].mean())
    print("band TL N=32/48/64:", vals)
    assert max(vals) - min(vals) < 0.3
