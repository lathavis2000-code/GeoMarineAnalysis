"""Solver validation: closed exact modes, 1D open analytic, eigen-Q vs forced-response half-width, mouth scan."""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as sla
from scipy.signal import find_peaks
from . import solver as S


def closed_modes(nh, h0=1.0, nev=6):
    """Closed rectangular basin 1x1, depth h0: exact omega = pi sqrt(h0 (m^2+n^2))."""
    g = S.Geometry(nh=nh, mouth=0.2)
    H = g.depth(np.full((nh, nh), h0))
    H = H.copy()
    H[:g.ns] = 0.0  # drop the sea: harbor alone
    sub = np.zeros_like(g.active); sub[g.ns:, g.c0:g.c0 + nh] = True
    # build a harbor-only geometry-free Laplacian
    dx2 = (1.0 / nh) ** 2
    idx = np.arange(nh * nh).reshape(nh, nh)
    I, J, V = [], [], []
    d = np.zeros(nh * nh)
    for a, b in ((idx[:, :-1], idx[:, 1:]), (idx[:-1], idx[1:])):
        a, b = a.ravel(), b.ravel()
        gcond = h0 / dx2
        I += [a, b]; J += [b, a]; V += [np.full(a.size, -gcond)] * 2
        np.add.at(d, a, gcond); np.add.at(d, b, gcond)
    I.append(idx.ravel()); J.append(idx.ravel()); V.append(d)
    K = sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), shape=(nh * nh,) * 2)
    lam = np.sort(np.linalg.eigvalsh(K.toarray()))[:nev]
    num = np.sqrt(np.maximum(lam, 0))
    ex = np.sort([np.pi * np.sqrt(h0 * (m * m + n * n)) for m in range(6) for n in range(6)])[:nev]
    return num, ex


def open_1d(nh, ws):
    h1 = 2.0
    g = S.Geometry(nh=nh, mouth=1.0, sea_w=1.0, side_robin=False)
    A = S.amplification(np.full((nh, nh), h1), ws, g)
    y = np.linspace(0, 1, 2001)
    an = []
    for w in ws:
        k1 = w / np.sqrt(h1)
        T = 2 / (np.cos(k1) + h1 * k1 * np.sin(k1) / (1j * w))
        an.append(np.sqrt(np.mean(np.abs(T * np.cos(k1 * (y - 1))) ** 2)) / 2)
    an = np.array(an)
    return A, an


def q_forced(h, geo, w0, width=0.5, n=241):
    """Peak frequency and Q = w_peak / FWHM(A^2) near the mode w0 from the forced response."""
    ws = np.linspace(w0 * (1 - width), w0 * (1 + width), n)
    A = S.amplification(h, ws, geo)
    i = int(np.argmax(A))
    p2 = A ** 2
    half = p2[i] / 2
    l = i
    while l > 0 and p2[l] > half:
        l -= 1
    r = i
    while r < n - 1 and p2[r] > half:
        r += 1
    if l == 0 or r == n - 1:
        return ws[i], np.nan, A[i]
    wl = np.interp(half, [p2[l], p2[l + 1]], [ws[l], ws[l + 1]])
    wr = np.interp(half, [p2[r], p2[r - 1]], [ws[r], ws[r - 1]])
    return ws[i], ws[i] / (wr - wl), A[i]
