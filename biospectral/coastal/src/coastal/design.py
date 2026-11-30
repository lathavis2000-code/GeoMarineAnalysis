"""Bathymetry parametrisation, equal-volume projection, objectives, nulls and a shared (1+lambda)-ES."""
import numpy as np
from . import solver as S

LO, HI, MEAN = 0.5, 1.5, 1.0   # depth bounds and mean depth (equal volume), nondimensional
NB = 5                          # cosine basis 5x5, minus the constant -> 24 parameters


def _basis(nh):
    xs = (np.arange(nh) + 0.5) / nh
    ms = [(m, n) for m in range(NB) for n in range(NB) if (m, n) != (0, 0)]
    B = np.array([np.outer(np.cos(n * np.pi * xs), np.cos(m * np.pi * xs)) / np.sqrt(1 + m * m + n * n) for m, n in ms])
    return B * 0.4


_B = {}


def basis(nh):
    if nh not in _B:
        _B[nh] = _basis(nh)
    return _B[nh]


def project(h, lo=LO, hi=HI, mean=MEAN):
    """Shift by t and clip so that mean(h) = mean exactly with lo<=h<=hi (bisection)."""
    a, b = lo - h.max() - 1.0, hi - h.min() + 1.0
    for _ in range(80):
        t = 0.5 * (a + b)
        if np.clip(h + t, lo, hi).mean() > mean:
            b = t
        else:
            a = t
    return np.clip(h + 0.5 * (a + b), lo, hi)


def from_params(x, nh):
    return project(MEAN + np.tensordot(x, basis(nh), axes=1))


def random_smooth(rng, nh):
    s = np.exp(rng.uniform(np.log(0.3), np.log(3.0)))
    return from_params(rng.normal(0, s, basis(nh).shape[0]), nh)


def random_blocks(rng, nh, nb=6):
    c = rng.uniform(LO, HI, (nb, nb))
    h = np.kron(c, np.ones((int(np.ceil(nh / nb)),) * 2))[:nh, :nh]
    return project(h)


def translate(h, dy, dx):
    p = np.pad(h, ((abs(dy), abs(dy)), (abs(dx), abs(dx))), mode='edge')
    ny, nx = h.shape
    return project(p[abs(dy) - dy:abs(dy) - dy + ny, abs(dx) - dx:abs(dx) - dx + nx])


def mirror_x(h):
    return h[:, ::-1].copy()   # mouth is x-symmetric, so a mirrored design is a physically equivalent null


class Problem:
    def __init__(self, geo, band, n_in=12, n_wide=24, wide=(0.5, 1.4), omega_ref=None):
        self.geo = geo
        self.band = band
        self.w_in = np.linspace(band[0], band[1], n_in)
        dw = (band[1] - band[0]) / (n_in - 1)
        self.w_out = self.w_in[:-1] + 0.5 * dw          # out-of-sample (interleaved)
        self.w_wide = np.linspace(wide[0] * omega_ref, wide[1] * omega_ref, n_wide)
        self.omega_c = 0.5 * (band[0] + band[1])
        self.half = 0.5 * (band[1] - band[0])
        self.n_eval = 0

    # forced-response metrics
    def J(self, h):
        self.n_eval += 1
        return float(S.amplification(h, self.w_in, self.geo).max())

    def metrics(self, h):
        a_in = S.amplification(h, self.w_in, self.geo)
        a_out = S.amplification(h, self.w_out, self.geo)
        a_w = S.amplification(h, self.w_wide, self.geo)
        return dict(J_in=float(a_in.max()), J_out=float(a_out.max()), mean_in=float(a_in.mean()),
                    J_wide=float(a_w.max()))

    # eigen objectives (never call the forced solve)
    def _modes(self, h):
        w, V = S.modes(h, self.geo, target=self.omega_c - 0.1j, k=10)
        return w, V

    def E_detune(self, h):
        self.n_eval += 1
        w, V = self._modes(h)
        g = np.exp(-(((w.real - self.omega_c) / (self.half + np.abs(w.imag))) ** 2))
        return float(g.sum())

    def E_localise(self, h):
        """in-band modes weighted by their mouth coupling (IPR-type localisation away from the mouth)."""
        self.n_eval += 1
        w, V = self._modes(h)
        g = np.exp(-(((w.real - self.omega_c) / (self.half + np.abs(w.imag))) ** 2))
        c = np.array([S.mode_metrics(V[:, i], self.geo)[1] for i in range(len(w))]) if len(w) else np.array([])
        return float((g * c).sum() * 10.0 + 0.1 * g.sum())


def es_minimize(fun, nh, budget, seed, sigma0=1.0, lam=4):
    """(1+lambda)-ES with 1/5 success rule on the 24 cosine coefficients, started from the flat basin."""
    rng = np.random.default_rng(seed)
    d = basis(nh).shape[0]
    x = np.zeros(d)
    fx = fun(from_params(x, nh))
    n = 1
    sig = sigma0
    while n + lam <= budget:
        best, bx = fx, None
        for _ in range(lam):
            y = x + sig * rng.normal(size=d)
            fy = fun(from_params(y, nh))
            n += 1
            if fy < best:
                best, bx = fy, y
        if bx is not None:
            x, fx = bx, best
            sig *= 1.5
        else:
            sig *= 0.85
        sig = float(np.clip(sig, 0.05, 3.0))
    return from_params(x, nh), fx, n
