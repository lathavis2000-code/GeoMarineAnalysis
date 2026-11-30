"""Long-wave (shallow-water Helmholtz) solver with a Sommerfeld (radiation) open boundary.

Nondimensional, g = 1 (wave speed sqrt(g h) = sqrt(h), sea depth 1).  Time dependence exp(-i w t):
    -div(h grad eta) - w^2 eta - i w sigma eta = b
Finite volume, cell-centred, harmonic-mean face depth, solid walls = no flux.
Geometry: open sea strip (rows 0..ns-1, width sea_w) | thin wall with a mouth | harbor basin (nh x nh,
design region) centred below the sea.  The outer end and the two sea sides carry a first-order Sommerfeld
condition (sigma = 1/dx on boundary cells) applied to the SCATTERED field; the forcing is a unit-amplitude
plane wave travelling toward the harbor (total = incident + scattered).
Response measure: harbor rms |eta| / (closed-wall standing-wave amplitude 2).
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla


class Geometry:
    def __init__(self, nh=24, mouth=0.2, sea_w=3.0, sea_len=1.25, side_robin=True):
        self.nh = nh
        self.side_robin = side_robin
        self.dx = 1.0 / nh
        nsx = int(round(sea_w * nh))
        if (nsx - nh) % 2:
            nsx += 1
        self.nx = nsx
        self.c0 = (nsx - nh) // 2
        self.ns = int(round(sea_len * nh))
        self.ny = self.ns + nh
        self.mouth = mouth
        nm = max(1, int(round(mouth * nh)))
        if (nh - nm) % 2:
            nm += 1
        self.nm = min(nm, nh)
        m0 = (nh - self.nm) // 2
        self.mouth_cols = np.arange(self.c0 + m0, self.c0 + m0 + self.nm)
        # active (water) cells
        act = np.zeros((self.ny, self.nx), bool)
        act[:self.ns] = True
        act[self.ns:, self.c0:self.c0 + nh] = True
        self.active = act
        self.idx = -np.ones((self.ny, self.nx), int)
        self.idx[act] = np.arange(act.sum())
        self.n = int(act.sum())
        # Sommerfeld boundary weights
        sig = np.zeros((self.ny, self.nx))
        sig[0, :] += 1 / self.dx
        if side_robin:
            sig[:self.ns, 0] += 1 / self.dx
            sig[:self.ns, -1] += 1 / self.dx
        self.sigma = sig[act]
        self.harbor_sel = np.zeros((self.ny, self.nx), bool)
        self.harbor_sel[self.ns:, self.c0:self.c0 + nh] = True
        self.harbor_idx = self.idx[self.harbor_sel]
        self.mouth_idx = self.idx[self.ns, self.mouth_cols]  # first harbor row below the wall
        self.sea_wall_idx = self.idx[self.ns - 1, self.mouth_cols]

    def depth(self, h_harbor, h_sea=1.0):
        H = np.zeros((self.ny, self.nx))
        H[:self.ns] = h_sea
        H[self.ns:, self.c0:self.c0 + self.nh] = h_harbor
        return H


def build_K(H, geo):
    ny, nx = H.shape
    dx2 = geo.dx ** 2
    idx = geo.idx
    with np.errstate(divide='ignore', invalid='ignore'):
        hx = np.where((H[:, :-1] > 0) & (H[:, 1:] > 0), 2 * H[:, :-1] * H[:, 1:] / (H[:, :-1] + H[:, 1:]), 0.0)
        hy = np.where((H[:-1] > 0) & (H[1:] > 0), 2 * H[:-1] * H[1:] / (H[:-1] + H[1:]), 0.0)
    w = geo.ns - 1
    keep = np.zeros(nx, bool)
    keep[geo.mouth_cols] = True
    hy[w] = np.where(keep, hy[w], 0.0)
    I, J, V = [], [], []
    diag = np.zeros(geo.n)
    for (a, b, g) in ((idx[:, :-1], idx[:, 1:], hx), (idx[:-1], idx[1:], hy)):
        m = g > 0
        a, b, g = a[m], b[m], g[m] / dx2
        I += [a, b]; J += [b, a]; V += [-g, -g]
        np.add.at(diag, a, g); np.add.at(diag, b, g)
    ar = np.arange(geo.n)
    I.append(ar); J.append(ar); V.append(diag)
    return sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(geo.n, geo.n))


def rhs(omega, geo):
    """Plane-wave forcing b (see module docstring); eta_inc = exp(i w y), y from the outer end."""
    act = geo.active
    y = (np.arange(geo.ny)[:, None] + 0.5) * geo.dx * np.ones((1, geo.nx))
    inc = np.exp(1j * omega * y)
    b = np.zeros((geo.ny, geo.nx), complex)
    # sides (outward normal derivative of eta_inc is 0): b = i w eta_inc / dx
    if geo.side_robin:
        b[:geo.ns, 0] += 1j * omega * inc[:geo.ns, 0] / geo.dx
        b[:geo.ns, -1] += 1j * omega * inc[:geo.ns, -1] / geo.dx
    # outer end: d_n eta_inc = -i w (face value 1)
    b[0, :] += (1j * omega * inc[0, :] + 1j * omega) / geo.dx
    return b[act]


def amplification(h_harbor, omegas, geo, return_field=False):
    K = build_K(geo.depth(h_harbor), geo)
    I = sp.identity(geo.n, format='csr')
    S = sp.diags(geo.sigma)
    out = np.empty(len(omegas))
    fields = []
    for i, w in enumerate(omegas):
        A = (K - w ** 2 * I - 1j * w * S).tocsc()
        e = sla.spsolve(A, rhs(w, geo))
        out[i] = np.sqrt(np.mean(np.abs(e[geo.harbor_idx]) ** 2)) / (2 * np.cos(w * geo.dx / 2))
        if return_field:
            fields.append(e)
    return (out, fields) if return_field else out


def modes(h_harbor, geo, target, k=8):
    """Complex leaky modes nearest `target` (companion linearisation of K - w^2 - i w S)."""
    K = build_K(geo.depth(h_harbor), geo)
    n = geo.n
    Z = sp.csr_matrix((n, n))
    I = sp.identity(n, format='csr')
    Cm = sp.bmat([[Z, I], [K, -1j * sp.diags(geo.sigma)]], format='csc')
    w, V = sla.eigs(Cm, k=k, sigma=target, which='LM')
    sel = (w.real > 0.02) & (w.imag < 0)
    w, V = w[sel], V[:n, sel]
    o = np.argsort(np.abs(w - target))
    return w[o], V[:, o]


def Q_of(w):
    return w.real / (2 * abs(w.imag))


def mode_metrics(eta, geo):
    """IPR over harbor cells (1 = uniform, large = localised) and mouth-energy ratio."""
    hh = np.abs(eta[geo.harbor_idx]) ** 2
    ipr = hh.size * np.sum(hh ** 2) / np.sum(hh) ** 2
    coup = np.mean(np.abs(eta[geo.mouth_idx]) ** 2) / hh.mean()
    return ipr, coup
