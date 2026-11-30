"""Generators for the pre-registered datasets (energy/PREREGISTRATION.txt).
D1, D2, D2 are SYNTHETIC (physics-based, labelled as such). D3 = real public images + injected faults.
Each returns dict(Xtr,ytr,Xte,yte, L (unweighted graph Laplacian), Kw (weighted operator or None), edges)."""
import os, sys
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "src")))
from bsp.grid import Grid  # noqa: E402
from bsp.fv import assemble_K, DIRICHLET  # noqa: E402

N_TR, N_TE, PREV = 400, 400, 0.25


def _labels(rng, n, prev=PREV):
    y = np.zeros(n, int)
    y[: int(round(n * prev))] = 1
    rng.shuffle(y)
    return y


def edges_of(L):
    C = sp.triu(L, k=1).tocoo()
    return C.row.copy(), C.col.copy()


def grid_laplacian(N):
    g = Grid(N, 1.0)
    K = assemble_K(np.ones((N, N)), g)       # Neumann, includes h^-2
    return (K * g.h ** 2).tocsr()            # combinatorial graph Laplacian


# ---------------------------------------------------------------- D1
def _rgg(n, rng, k=5):
    P = rng.random((n, 2))
    d = np.linalg.norm(P[:, None] - P[None], axis=-1)
    np.fill_diagonal(d, np.inf)
    A = np.zeros((n, n))
    nn = np.argsort(d, 1)[:, :k]
    for i in range(n):
        A[i, nn[i]] = 1
    A = np.maximum(A, A.T)
    # connect components if needed
    from scipy.sparse.csgraph import connected_components
    nc, lab = connected_components(sp.csr_matrix(A))
    while nc > 1:
        a = np.where(lab == 0)[0]; b = np.where(lab != 0)[0]
        dd = d[np.ix_(a, b)]; i, j = np.unravel_index(np.argmin(dd), dd.shape)
        A[a[i], b[j]] = A[b[j], a[i]] = 1
        nc, lab = connected_components(sp.csr_matrix(A))
    L = sp.csr_matrix(np.diag(A.sum(1)) - A)
    return P, A, L


def make_d1(seed, noise=1.0, fault="local"):
    """fault='local': offset on a connected patch (6-12 nodes). fault='smooth': abnormal low-mode amplitude."""
    rng = np.random.default_rng(1000 + seed)
    n = 150
    P, A, L = _rgg(n, rng)
    w, V = np.linalg.eigh(L.toarray())
    Vlow = V[:, 1:13]
    sd_noise = 0.08 * noise

    def sample(bad):
        coef = rng.normal(size=12) / (1 + np.arange(12)) ** 0.5
        u = Vlow @ coef * np.exp(0.5 * rng.normal()) * 3.0
        if bad:
            if fault == "local":
                s = rng.integers(n); m = int(rng.integers(6, 13))
                order = np.argsort(np.linalg.norm(P - P[s], axis=1))[:m]   # spatially connected patch
                u[order] += rng.choice([-1, 1]) * 0.35 * rng.uniform(1, 2)
            else:
                u = u + Vlow[:, :3] @ rng.normal(size=3) * 3.0 * rng.uniform(1, 2) * 0.6
        return u + sd_noise * rng.normal(size=n)

    def block(m):
        y = _labels(rng, m)
        return np.array([sample(b) for b in y]), y
    Xtr, ytr = block(N_TR); Xte, yte = block(N_TE)
    r, c = edges_of(L)
    return dict(Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, L=L, Kw=None, edges=(r, c), name="D1")


# ---------------------------------------------------------------- D2
def make_d2(seed, noise=1.0):
    rng = np.random.default_rng(2000 + seed)
    N = 20
    g = Grid(N, 1.0)
    c0 = 1.0 + 0.5 * np.exp(-((g.X - 0.5) ** 2 + (g.Y - 0.4) ** 2) / 0.08)   # nominal ribbed/stiffened plate
    ks = np.arange(1, 4)
    def smooth(amp):
        f = np.zeros((N, N))
        for a in ks:
            for b in ks:
                f += rng.normal() / (a * b) * np.cos(a * np.pi * g.X) * np.cos(b * np.pi * g.Y)
        return f * amp
    Kn = assemble_K(c0, g, DIRICHLET).tocsc()
    sd_noise = 0.004 * noise

    def sample(bad):
        c = c0 * (1.0 + np.clip(smooth(0.03), -0.05, 0.05))      # temperature/baseline drift
        if bad:
            sz = int(rng.integers(3, 6)); i0 = int(rng.integers(1, N - sz - 1)); j0 = int(rng.integers(1, N - sz - 1))
            c = c.copy(); c[j0:j0 + sz, i0:i0 + sz] *= 1 - rng.uniform(0.25, 0.45)
        K = assemble_K(c, g, DIRICHLET).tocsc()
        f = smooth(1.0) + 0.5 * rng.normal() + 2.0
        u = spla.spsolve(K, f.ravel())
        u = u / 1.0
        return u + sd_noise * np.abs(u).max() * rng.normal(size=u.size) / 1.0

    def block(m):
        y = _labels(rng, m)
        return np.array([sample(b) for b in y]), y
    Xtr, ytr = block(N_TR); Xte, yte = block(N_TE)
    L = grid_laplacian(N)
    return dict(Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, L=L, Kw=Kn, edges=edges_of(L), name="D2")


# ---------------------------------------------------------------- D3
def make_d3(seed, noise=1.0):
    import scipy.datasets as sd
    rng = np.random.default_rng(3000 + seed)
    imgs = [sd.ascent().astype(float) / 255, sd.face(gray=True).astype(float) / 255]
    P = 24

    def inject(p):
        p = p.copy()
        kind = rng.integers(3)
        amp = 0.12 * rng.uniform(1, 2)
        if kind == 0:     # scratch
            t = rng.uniform(0, np.pi); cx, cy = rng.uniform(6, 18, 2)
            for s in np.linspace(-14, 14, 80):
                x, y = int(round(cx + s * np.cos(t))), int(round(cy + s * np.sin(t)))
                if 0 <= x < P and 0 <= y < P:
                    p[y, x] += rng.choice([-1, 1]) * amp * 2
        elif kind == 1:   # dead-pixel cluster
            i, j = rng.integers(0, P - 4, 2); p[j:j + 3, i:i + 3] += rng.choice([-1, 1]) * amp * 2.5
        else:             # jagged edge corruption in a band
            j = int(rng.integers(0, P - 5)); p[j:j + 4, :] += rng.choice([-1, 1], size=(4, P)) * amp * 1.2
        return p

    def block(m, half):
        y = _labels(rng, m); X = []
        for b in y:
            im = imgs[rng.integers(2)]; H, W = im.shape
            x0 = rng.integers(0, W // 2 - P) + (0 if half == 0 else W // 2)
            y0 = rng.integers(0, H - P)
            p = im[y0:y0 + P, x0:x0 + P]
            if b:
                p = inject(p)
            p = p + 0.01 * noise * rng.normal(size=p.shape)
            X.append(p.ravel())
        return np.array(X), y
    Xtr, ytr = block(N_TR, 0); Xte, yte = block(N_TE, 1)
    L = grid_laplacian(P)
    return dict(Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, L=L, Kw=None, edges=edges_of(L), name="D3")


MAKERS = {"D1": make_d1, "D2": make_d2, "D3": make_d3}
