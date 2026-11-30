"""Long-wave (shallow-water Helmholtz) solver with a sponge (Sommerfeld-like) open boundary.

Nondimensional, g = 1.  Equation (time dependence exp(-i w t)):
    -div(h grad eta) - w^2 eta - i w sigma(y) eta = f
Finite-volume, cell-centred, harmonic-mean face depth, walls = no-flux.
Geometry: sea strip (rows 0..ns-1, outer sponge) | thin wall with a mouth | harbor basin (nh x nh).
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla


class Geometry:
    def __init__(self, nh=32, mouth=0.3, sea_len=1.5, sponge_len=0.6, sigma_max=30.0, src_off=4):
        self.nh = nh
        self.nx = nh
        self.dx = 1.0 / nh
        self.ny_h = nh
        self.ns = int(round(sea_len * nh))
        self.nsp = int(round(sponge_len * nh))
        self.ny = self.ns + self.ny_h
        self.mouth = mouth
        nm = int(round(mouth * nh))
        if (nh - nm) % 2:
            nm += 1
        nm = min(max(nm, 1), nh)
        self.nm = nm
        c0 = (nh - nm) // 2
        self.mouth_cols = np.arange(c0, c0 + nm)
        self.sigma_max = sigma_max
        self.j_src = self.nsp + src_off
        sig = np.zeros(self.ny)
        j = np.arange(self.nsp)
        sig[:self.nsp] = sigma_max * ((self.nsp - j) / self.nsp) ** 3
        self.sigma_rows = sig
        self.n = self.ny * self.nx

    def full_depth(self, h_harbor, h_sea=1.0):
        H = np.empty((self.ny, self.nx))
        H[:self.ns] = h_sea
        H[self.ns:] = h_harbor
        return H


def _build_K(H, geo, closed_mouth=False, rows=None):
    """K = -div(h grad)/ (finite volume) on grid H (ny x nx). Optionally restrict to the first `rows` rows."""
    ny, nx = H.shape
    dx2 = geo.dx ** 2
    idx = np.arange(ny * nx).reshape(ny, nx)
    # x faces
    hx = 2 * H[:, :-1] * H[:, 1:] / (H[:, :-1] + H[:, 1:])
    # y faces (between row j and j+1)
    hy = 2 * H[:-1] * H[1:] / (H[:-1] + H[1:])
    wall = geo.ns - 1  # face between row ns-1 (sea) and ns (harbor)
    mask = np.zeros(nx, bool)
    mask[geo.mouth_cols] = True
    if wall < ny - 1:
        hy[wall] = np.where(mask & (not closed_mouth), hy[wall], 0.0)
    I, J, V = [], [], []
    diag = np.zeros(ny * nx)
    a, b = idx[:, :-1].ravel(), idx[:, 1:].ravel()
    g = hx.ravel() / dx2
    I += [a, b]; J += [b, a]; V += [-g, -g]
    np.add.at(diag, a, g); np.add.at(diag, b, g)
    a, b = idx[:-1].ravel(), idx[1:].ravel()
    g = hy.ravel() / dx2
    I += [a, b]; J += [b, a]; V += [-g, -g]
    np.add.at(diag, a, g); np.add.at(diag, b, g)
    I.append(idx.ravel()); J.append(idx.ravel()); V.append(diag)
    K = sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(ny * nx, ny * nx))
    return K


def sigma_vec(geo):
    return np.repeat(geo.sigma_rows, geo.nx)


def build(h_harbor, geo, h_sea=1.0):
    H = geo.full_depth(h_harbor, h_sea)
    return _build_K(H, geo), sigma_vec(geo)


_ref_cache = {}


def reference_wall_amp(omega, geo, h_sea=1.0):
    """|eta0| at the sea row adjacent to the wall for the closed-mouth sea with the same source."""
    key = (geo.nh, geo.ns, geo.nsp, geo.sigma_max, geo.j_src, float(omega), h_sea)
    if key in _ref_cache:
        return _ref_cache[key]
    H = np.full((geo.ns, geo.nx), h_sea)
    K = _build_K(H, geo)
    sig = np.repeat(geo.sigma_rows[:geo.ns], geo.nx)
    A = (K - omega ** 2 * sp.identity(K.shape[0]) - 1j * omega * sp.diags(sig)).tocsc()
    f = np.zeros(geo.ns * geo.nx, complex)
    f[geo.j_src * geo.nx:(geo.j_src + 1) * geo.nx] = 1.0
    e = sla.spsolve(A, f).reshape(geo.ns, geo.nx)
    v = np.mean(np.abs(e[-1]))
    _ref_cache[key] = v
    return v


def forced_field(h_harbor, omega, geo, K_sig=None):
    K, sig = K_sig if K_sig is not None else build(h_harbor, geo)
    A = (K - omega ** 2 * sp.identity(K.shape[0]) - 1j * omega * sp.diags(sig)).tocsc()
    f = np.zeros(geo.n, complex)
    f[geo.j_src * geo.nx:(geo.j_src + 1) * geo.nx] = 1.0
    return sla.spsolve(A, f).reshape(geo.ny, geo.nx)


def amplification(h_harbor, omegas, geo):
    """Harbor rms |eta| relative to the closed-wall standing-wave amplitude, per frequency."""
    ks = build(h_harbor, geo)
    out = np.empty(len(omegas))
    for i, w in enumerate(omegas):
        e = forced_field(h_harbor, w, geo, ks)
        out[i] = np.sqrt(np.mean(np.abs(e[geo.ns:]) ** 2)) / reference_wall_amp(w, geo)
    return out


def modes(h_harbor, geo, target, k=8):
    """Complex leaky modes (omega, eta) nearest `target` via the companion linearisation of the QEP."""
    K, sig = build(h_harbor, geo)
    n = geo.n
    Z = sp.csr_matrix((n, n))
    I = sp.identity(n, format='csr')
    Cm = sp.bmat([[Z, I], [K, -1j * sp.diags(sig)]], format='csc')
    w, V = sla.eigs(Cm, k=k, sigma=target, which='LM')
    sel = w.real > 0
    w, V = w[sel], V[:n, sel]
    o = np.argsort(np.abs(w - target))
    return w[o], V[:, o]


def Q_of(w):
    return w.real / (2 * abs(w.imag))


def mode_metrics(eta, geo):
    """IPR (over harbor cells) and mouth-coupling ratio for a mode vector."""
    e = eta.reshape(geo.ny, geo.nx)
    hh = np.abs(e[geo.ns:]) ** 2
    ipr = hh.size * np.sum(hh ** 2) / np.sum(hh) ** 2  # 1 = uniform, large = localised
    mouth = np.abs(e[geo.ns - 1, geo.mouth_cols]) ** 2
    coup = mouth.mean() / hh.mean()
    return ipr, coup
