"""v6 forecasting reference (docs/20b_V6_PREREGISTRATION.md, docs/20_V6_PLAN.md). Pure numpy (+ forecast_v5 for M3).

SYNTHETIC-data research prototype. Forecasts are about what a teacher will LOG (impressions, not test scores).
The JS port (`window.RCLFore6`) must mirror every numerical rule here; see docs/22_V6_BUILD_NOTES.md "JS port".

Targets (pooled over the teacher's classes)
    V-USE    share of sessions with student AI use                 (binary: y of n sessions)
    V-IMP    share helped / same / got in the way among ratings    (3 categories)
    V-HEAVY  share "most of the lesson" among intensity answers    (binary)
Models   M1 recent-share predictive | M2a teacher-pooled partial pooling | M2b leave-one-out school prior |
         M3 repaired ordinal effect model (V-IMP only; uses forecast_v5 unchanged)
Baselines Persist3 / Trail6 / AllMean / LinTrend12 with the same concentration-cap calibration phi_h.
Conventions
    origin o = number of weeks of data (v5 convention); t_now = o - 1 is the last week index; lag k = t_now - t.
    block for horizon h = week indices o+h-4 ... o+h-1 (4 weeks).
"""
from __future__ import annotations

import json
import math
import os
from contextlib import contextmanager

import numpy as np

from . import forecast_v5 as F5
from .forecast_v5 import Mulberry32, fnv1a32          # noqa: F401  (re-exported: the JS port mirrors these)

INF = math.inf
WIN6 = "win6"      # Amendment A4: hard trailing window of 6 weeks as a value of H (weight 1 for lag < 6, else 0)
F6 = "F6"          # Amendment A5: flat recent-average candidate = exactly Trail6's point forecast (Beta(1,1) prior, last 6 weeks), own phi
TARGETS = ("V-USE", "V-IMP", "V-HEAVY")
IMP3 = ("hindered", "same", "helped")
DOSES3 = ("little", "half", "most")
# channels of the per-cell weekly array A (C, T, K)
CH = (["n", "y", "int_little", "int_half", "int_most"] + [f"imp_{k}" for k in IMP3]
      + [f"imp_{d}_{k}" for d in DOSES3 for k in IMP3])
CI = {c: i for i, c in enumerate(CH)}
K = len(CH)
BIG = 1e7                                               # concentration above which the DM is replaced by its multinomial limit

# ---------------------------------------------------------------------------------------------------------
# constants (ONE block; the HTML app carries the same block as `FC6`)
# ---------------------------------------------------------------------------------------------------------
FC6 = dict(
    H_GRID=(3.0, 6.0, 12.0, INF), H_GRID_A4_EXTRA=(1.0, 2.0, WIN6), WINDOW_A4=6,   # A4 members are listed AFTER the old grid (ties keep the old value)
    KAPPA_GRID=(2.0, 6.0, 20.0), PHI_GRID=(8.0, 16.0, 32.0, 64.0, 128.0, INF),
    KAPPA_P_GRID=(3.0, 10.0, 30.0), KAPPA_S_GRID=(0.0, 5.0, 15.0, 40.0), INFLATION_GRID=(1.0, 1.25, 1.5, 2.0),
    BASE=dict(persist=3, trail=6, lin=12, ridge=0.1, floor=0.02, conc_min=1.0),
    M3=dict(u_sd=0.6, s_sd=0.2, mu_s=(0.0, 0.15), cap=0.75, lin=(0.0, 0.75), B=200, mix_weeks=12),
    SIZE=dict(omega_weeks=8, size_weeks=6, block=4),
    SCHOOL=dict(size=15),
    FLOOR=dict(W=8, S8=15, R12=10),                                         # provisional floor of the selection window
    F_WEEKS=2,
    RULE_GRID=dict(W=(8, 10, 12, 14, 16, 20, 24), S8=(10, 15, 20, 30, 40, 60), R12=(10, 15, 20, 30, 40)),
    CLAIM=dict(perms=4999, trend=dict(p=0.02, d_use=0.05, d_net=0.10, move=0.03, half=6),
               level=dict(p=0.02, n=0.10, shrink=10.0, weeks=12), dose=dict(p=0.01, diff=0.15, min_each=12, block=4)),
    CLAIM_PRECISION=dict(trend=0.85, level=0.85, dose=0.80, level_margin=0.05),
    VERDICT={f"{t}|{h}": None for t in TARGETS for h in (4, 8)},            # filled from the registered run only
    CLAIMS_ENABLED={f"{t}|{c}": None for t in TARGETS for c in ("trend", "level", "dose")},
    FROZEN=None,                                                            # selection + minimum-data rule (Amendment M)
    A5=dict(candidate=F6, targets=("V-USE", "V-HEAVY"), window=6,           # Amendment A5 (20b 15.5): one candidate added, nothing else
            label="simple recent-average forecast", verdict_suffix="(baseline product)"),
)
DISCLAIMER = ("SYNTHETIC DATA. Research prototype, not validated. No real student data. "
              "Impressions, not test scores. Association, not causation.")
RESULTS_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "results_v6", "dev")


def _dec(o):
    """JSON -> python: 'inf' strings become math.inf."""
    if isinstance(o, dict):
        return {k: _dec(v) for k, v in o.items()}
    if isinstance(o, list):
        return [_dec(v) for v in o]
    if o == "inf":
        return INF
    return o


def _enc(o):
    """python -> JSON-safe: math.inf -> 'inf'; numpy scalars -> python."""
    if isinstance(o, dict):
        return {str(k): _enc(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_enc(v) for v in o]
    if isinstance(o, (np.floating, float)):
        o = float(o)
        return "inf" if o == INF else (None if o != o else o)
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    return o


def load_frozen(path=None):
    """Load results_v6/dev/{selection,mindata_rule}.json into FC6['FROZEN'] (None when absent)."""
    d = path or RESULTS_DIR
    sp, mp = os.path.join(d, "selection.json"), os.path.join(d, "mindata_rule.json")
    if not (os.path.exists(sp) and os.path.exists(mp)):
        FC6["FROZEN"] = None
        return None
    FC6["FROZEN"] = dict(selection=_dec(json.load(open(sp))), rule=_dec(json.load(open(mp))))
    return FC6["FROZEN"]


# ---------------------------------------------------------------------------------------------------------
# RNG: vectorised mulberry32 (identical stream to the sequential generator), permutations
# ---------------------------------------------------------------------------------------------------------
_M32 = np.uint64(0xFFFFFFFF)


def mulberry_stream(seed, n):
    """First n outputs of Mulberry32(seed) as floats in [0,1); state a_i = seed + i*0x6D2B79F5 (mod 2^32) is closed form."""
    i = np.arange(1, int(n) + 1, dtype=np.uint64)
    a = (np.uint64(int(seed) & 0xFFFFFFFF) + i * np.uint64(0x6D2B79F5)) & _M32
    t = ((a ^ (a >> np.uint64(15))) * (np.uint64(1) | a)) & _M32
    t = (((t + (((t ^ (t >> np.uint64(7))) * (np.uint64(61) | t)) & _M32)) & _M32) ^ t) & _M32
    return ((t ^ (t >> np.uint64(14))) & _M32).astype(np.float64) / 4294967296.0


def fy_perms(u, n):
    """Fisher-Yates shuffles of 0..n-1 for many permutations at once. u: (nperm, n-1) uniforms, row r step i = n-1..1 uses
    u[r, n-1-i]; j = floor(u*(i+1)); swap(i, j). Returns (nperm, n) index arrays (the JS port loops r, then i)."""
    nperm = u.shape[0]
    idx = np.tile(np.arange(n), (nperm, 1))
    rows = np.arange(nperm)
    for i in range(n - 1, 0, -1):
        j = np.minimum((u[:, n - 1 - i] * (i + 1)).astype(np.int64), i)
        a, b = idx[rows, i].copy(), idx[rows, j].copy()
        idx[rows, i], idx[rows, j] = b, a
    return idx


# ---------------------------------------------------------------------------------------------------------
# series (per teacher) from ingest.weekly_table
# ---------------------------------------------------------------------------------------------------------
def series_from_table(table, T=None):
    """dict(cells, A (C,T,K) float array). A[c, t, :] follows CH. imp_<cat> pools the dose-answered and the
    no-dose-answer impressions; imp_<dose>_<cat> keep the dose split (dose claims)."""
    if len(table) == 0:
        return dict(cells=[], A=np.zeros((0, T or 1, K)), T=T or 1)
    cells = sorted(table["cell"].unique())
    T = int(max(T or 0, table["week"].max() + 1))
    A = np.zeros((len(cells), T, K))
    ci = {c: i for i, c in enumerate(cells)}
    c_idx = table["cell"].map(ci).to_numpy()
    w = table["week"].to_numpy()
    for j, name in enumerate(CH):
        if name in ("n", "y", "int_little", "int_half", "int_most") or name.count("_") == 2:
            col = table[name].to_numpy(float)
        else:                                                   # imp_<cat> = sum over doses + nodose
            cat = name.split("_", 1)[1]
            col = sum(table[f"imp_{d}_{cat}"].to_numpy(float) for d in DOSES3) + table[f"imp_nodose_{cat}"].to_numpy(float)
        np.add.at(A[:, :, j], (c_idx, w), col)
    return dict(cells=cells, A=A, T=T)


def pooled(A):
    return A.sum(axis=0)


def target_counts(P, target):
    """P (..., T, K) -> (..., T, J) category counts of a target: V-USE [y, n-y]; V-HEAVY [most, little+half];
    V-IMP [hindered, same, helped]."""
    g = lambda n: P[..., CI[n]]
    if target == "V-USE":
        return np.stack([g("y"), g("n") - g("y")], axis=-1)
    if target == "V-HEAVY":
        return np.stack([g("int_most"), g("int_little") + g("int_half")], axis=-1)
    if target == "V-IMP":
        return np.stack([g("imp_hindered"), g("imp_same"), g("imp_helped")], axis=-1)
    raise ValueError(target)


def event_index(target):
    """Index of the headline category (the share that is forecast): y, most, helped."""
    return 2 if target == "V-IMP" else 0


def block_weeks(o, h, block=4):
    """week indices of the target block for origin o (number of weeks of data) and horizon h."""
    return np.arange(o + h - block, o + h)


def block_counts(cnt, o, h):
    """Observed block counts (J,) from a (T,J) array (weeks beyond T count as 0)."""
    bw = block_weeks(o, h)
    bw = bw[bw < cnt.shape[0]]
    return cnt[bw].sum(axis=0) if len(bw) else np.zeros(cnt.shape[1])


# ---------------------------------------------------------------------------------------------------------
# data volume and the minimum-data rule (section 5)
# ---------------------------------------------------------------------------------------------------------
def data_volume(A, o, target="V-USE"):
    """W logged weeks, S8 sessions in the last 8 weeks, R12 ratings (V-IMP) / intensity answers (V-HEAVY) in the last 12
    weeks, F fresh (>= 1 session in the last F_WEEKS non-break weeks), plus per-dose rating counts."""
    t_now = o - 1
    P = pooled(A)[:o] if o <= A.shape[1] else pooled(A)
    n = P[:, CI["n"]]
    if len(n) < o:
        n = np.concatenate([n, np.zeros(o - len(n))])
        P = np.vstack([P, np.zeros((o - len(P), K))])
    W = int((n > 0).sum())
    S8 = float(n[max(0, t_now - 7):t_now + 1].sum())
    if target == "V-IMP":
        r = P[:, [CI[f"imp_{k}"] for k in IMP3]].sum(axis=1)
    elif target == "V-HEAVY":
        r = P[:, [CI["int_little"], CI["int_half"], CI["int_most"]]].sum(axis=1)
    else:
        r = np.zeros(len(n))
    R12 = float(r[max(0, t_now - 11):t_now + 1].sum())
    return dict(W=W, S8=S8, R12=R12, F=fresh(n), by_dose=dose_rating_counts(P))


def fresh(n_weekly, f_weeks=None):
    """Freshness: >= 1 session in the last F_WEEKS 'effective' weeks. A week with no sessions in any class that is
    followed by later sessions is a school break and is skipped (it does not count against the teacher)."""
    f_weeks = FC6["F_WEEKS"] if f_weeks is None else f_weeks
    n = np.asarray(n_weekly, float)
    L = len(n)
    later = np.cumsum((n > 0)[::-1])[::-1]                       # sessions in weeks >= t
    later_after = np.concatenate([later[1:], [0]])
    eff = [t for t in range(L) if not (n[t] == 0 and later_after[t] > 0)]
    last = eff[-f_weeks:]
    return bool(any(n[t] > 0 for t in last))


def dose_rating_counts(P):
    """Dose-answered ratings in the history by dose (little, half, most)."""
    return [float(P[:, [CI[f"imp_{d}_{k}"] for k in IMP3]].sum()) for d in DOSES3]


def rule_for(rule, target, h):
    """thresholds dict {W,S8,R12} for (target, h), or None when the rule is 'never'."""
    r = (rule or {}).get(target, {})
    return r.get(str(h), r.get(h))


def unlocked(A, o, target, h, rule=None):
    """(bool, progress). progress = dict(weeks=(done, need), sessions=(done, need), ratings=(done, need) | None,
    fresh=bool, reason). `rule` = {target: {"4": {W,S8,R12}, "8": ...}} (None entries = never)."""
    rule = (FC6["FROZEN"] or {}).get("rule", {}).get("rule", {}) if rule is None else rule
    r = rule_for(rule, target, h)
    v = data_volume(A, o, target)
    if r is None:
        return False, dict(weeks=(v["W"], None), sessions=(v["S8"], None), ratings=None, fresh=v["F"], reason="never")
    need_r = r.get("R12") if target != "V-USE" else None
    prog = dict(weeks=(v["W"], r["W"]), sessions=(v["S8"], r["S8"]),
                ratings=((v["R12"], need_r) if need_r is not None else None), fresh=v["F"])
    ok = v["W"] >= r["W"] and v["S8"] >= r["S8"] and (need_r is None or v["R12"] >= need_r) and v["F"]
    prog["reason"] = "ok" if ok else ("stale" if (v["W"] >= r["W"] and not v["F"]) else "thin")
    return bool(ok), prog


# ---------------------------------------------------------------------------------------------------------
# predictive distributions (closed form) and exact discrete scores
# ---------------------------------------------------------------------------------------------------------
def h_grid(a4=True):
    """Half-life grid of M1 (and of M2a / M2b, which use M1's H): the pre-registered values, then (Amendment A4) H = 1, 2 and
    the hard 6-week window. a4=False returns the original grid of 20b section 4."""
    return tuple(FC6["H_GRID"]) + (tuple(FC6["H_GRID_A4_EXTRA"]) if a4 else ())


def decay_weights(t_now, H):
    lag = t_now - np.arange(t_now + 1)
    if isinstance(H, str):
        if H != WIN6:
            raise ValueError(f"unknown H {H!r}")
        return (lag < FC6["WINDOW_A4"]).astype(float)               # A4 hard window: the same trailing weeks as Trail6
    return np.ones(t_now + 1) if H == INF else 0.5 ** (lag / H)


def f6_alpha(cnt, t_now):
    """Amendment A5 member F6: Beta(1,1) / Dirichlet(1) prior plus the counts of the last 6 weeks, i.e. exactly the Trail6 baseline
    (uncapped). Its own concentration cap phi_4, phi_8 is chosen by the same calibration as every other member."""
    return 1.0 + _win(cnt, t_now, FC6["A5"]["window"])


def cap_alpha(alpha, phi):
    """Concentration cap: total min(sum, phi), mean kept."""
    s = float(alpha.sum())
    return alpha * (phi / s) if (phi != INF and s > phi) else alpha


def pi_all(cnt, t_now):
    """Reference share from all history (weight 1): (C_j + 1) / (N + J)."""
    tot = cnt[:t_now + 1].sum(axis=0)
    return (tot + 1.0) / (tot.sum() + cnt.shape[1])


def pi_ref_school(cnt, t_now, kappa_s, pi_school):
    """M2b reference: (C_j + 1 + kappa_s * pi_school_j) / (N + J + kappa_s); kappa_s = 0 or no school info = pi_all."""
    if pi_school is None or kappa_s == 0:
        return pi_all(cnt, t_now)
    tot = cnt[:t_now + 1].sum(axis=0)
    return (tot + 1.0 + kappa_s * np.asarray(pi_school, float)) / (tot.sum() + cnt.shape[1] + kappa_s)


def school_prior(others_cnt, t_now):
    """pi_school from the OTHER teachers of the school (leave-one-out): list of (T,J) arrays -> (tot+1)/(N+J) over
    weeks <= t_now; None when there are no others or no data."""
    if not others_cnt:
        return None
    tot = sum(c[:t_now + 1].sum(axis=0) for c in others_cnt)
    if tot.sum() <= 0:
        return None
    return (tot + 1.0) / (tot.sum() + len(tot))


def m1_alpha(cnt, t_now, H, kappa, pi_ref=None):
    """Posterior Dirichlet parameters before the cap: kappa * pi_ref + decayed counts."""
    w = decay_weights(t_now, H)
    ref = pi_all(cnt, t_now) if pi_ref is None else pi_ref
    return kappa * ref + w @ cnt[:t_now + 1]


def m2a_alpha(cells_cnt, t_now, H, kappa, kappa_p, pi_ref=None):
    """Teacher-pooled partial pooling. cells_cnt (C,T,J). Cell shares are shrunk to the teacher's M1 posterior mean
    pi_T; the pooled mean is the omega-weighted sum (omega = cell share of units in the last 8 weeks); the total
    concentration is kappa + sum of the cell effective sizes (so kappa_p -> inf gives M1)."""
    C, _, J = cells_cnt.shape
    w = decay_weights(t_now, H)
    a_c = np.einsum("t,ctj->cj", w, cells_cnt[:, :t_now + 1, :])
    pooled_cnt = cells_cnt.sum(axis=0)
    ref = pi_all(pooled_cnt, t_now) if pi_ref is None else pi_ref
    alpha_T = kappa * ref + a_c.sum(axis=0)
    pi_T = alpha_T / alpha_T.sum()
    n_c = a_c.sum(axis=1)
    pi_c = (a_c + kappa_p * pi_T[None, :]) / (n_c[:, None] + kappa_p)
    lo = max(0, t_now - FC6["SIZE"]["omega_weeks"] + 1)
    u = cells_cnt[:, lo:t_now + 1, :].sum(axis=(1, 2))
    if u.sum() <= 0:
        u = cells_cnt[:, :t_now + 1, :].sum(axis=(1, 2))
    omega = u / u.sum() if u.sum() > 0 else np.full(C, 1.0 / C)
    mean = omega @ pi_c
    return (kappa + float(n_c.sum())) * mean / mean.sum()


class Pred:
    """Predictive distribution of the OBSERVED block counts given the block size. kind 'dm' (Dirichlet-multinomial, alpha) or
    'ens' (equal-weight mixture of multinomials, P (B,J))."""

    def __init__(self, kind, par):
        self.kind, self.par = kind, np.asarray(par, float)
        self.J = len(par) if kind == "dm" else self.par.shape[1]

    def mean(self):
        return self.par / self.par.sum() if self.kind == "dm" else self.par.mean(axis=0)

    def marginal_pmf(self, n, j):
        """pmf of the count of category j among n units, k = 0..n."""
        n = int(n)
        if self.kind == "dm":
            a = float(self.par[j])
            return bb_pmf(n, a, float(self.par.sum()) - a)
        p = np.clip(self.par[:, j], 1e-12, 1 - 1e-12)
        return _binom_mix(n, p)

    def logseq(self, c):
        """log probability of one observed sequence with counts c (no multinomial coefficient)."""
        c = np.asarray(c, float)
        if self.kind == "dm":
            a = self.par
            A = float(a.sum())
            if A > BIG:
                return float((c * np.log(a / A)).sum())
            return (math.lgamma(A) - math.lgamma(A + c.sum())
                    + sum(math.lgamma(aj + cj) - math.lgamma(aj) for aj, cj in zip(a, c)))
        lp = (c[None, :] * np.log(np.clip(self.par, 1e-12, 1.0))).sum(axis=1)
        m = lp.max()
        return float(m + math.log(np.mean(np.exp(lp - m))))


def bb_pmf(n, a, b):
    """Beta-binomial pmf over 0..n (multinomial limit when a + b is huge)."""
    n = int(n)
    k = np.arange(n + 1)
    if a + b > BIG or n == 0:
        return _binom_mix(n, np.array([a / (a + b)]))
    lp0 = math.lgamma(b + n) + math.lgamma(a + b) - math.lgamma(a + b + n) - math.lgamma(b)
    kk = k[:-1]
    steps = np.log(n - kk) - np.log(kk + 1.0) + np.log(a + kk) - np.log(b + n - kk - 1.0)
    lp = lp0 + np.concatenate([[0.0], np.cumsum(steps)])
    p = np.exp(lp - lp.max())
    return p / p.sum()


def _binom_mix(n, p):
    """mean over p (B,) of Binomial(n, p) pmf over 0..n."""
    k = np.arange(n + 1)
    lg = np.array([math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) for i in k])
    p = np.clip(np.asarray(p, float), 1e-12, 1 - 1e-12)
    lp = lg[None, :] + k[None, :] * np.log(p)[:, None] + (n - k)[None, :] * np.log1p(-p)[:, None]
    out = np.exp(lp).mean(axis=0)
    return out / out.sum()


def logscore(pred, c, target):
    """Exact discrete log score of the observed block: binary targets log pmf(y | n) (with the binomial coefficient);
    V-IMP the log probability of the observed sequence of ratings per rating (c: (J,) counts, event = last category)."""
    c = np.asarray(c, float)
    if target == "V-IMP":
        return pred.logseq(c) / c.sum()
    n = int(c.sum())
    pm = pred.marginal_pmf(n, 0)
    return math.log(max(float(pm[int(c[0])]), 1e-300))


def rpit(pmf, y, v):
    """Randomised PIT for a discrete outcome: u = F(y-1) + v p(y)."""
    cdf = np.cumsum(pmf)
    below = float(cdf[int(y) - 1]) if y > 0 else 0.0
    return below + v * float(pmf[int(y)])


def crps_share(pmf, y):
    """Exact discrete CRPS of the predictive distribution of the block SHARE k/n: sum_k (F(k) - 1[k>=y])^2 / n."""
    n = len(pmf) - 1
    cdf = np.cumsum(pmf)
    ind = (np.arange(n + 1) >= y).astype(float)
    return float(((cdf - ind) ** 2).sum() / max(n, 1)) if n > 0 else float(((cdf - ind) ** 2).sum())


def share_quantiles(pmf, qs=(0.1, 0.5, 0.9)):
    """Quantile shares k/n of the predictive count distribution (smallest k with F(k) >= q)."""
    n = len(pmf) - 1
    cdf = np.cumsum(pmf)
    return [float(int(np.searchsorted(cdf, q - 1e-12)) / max(n, 1)) if n > 0 else float(pmf[0] * 0) for q in qs]


def expected_block_size(cnt_units_weekly, t_now):
    """Median weekly number of units over the last 6 weeks x 4 (at least 1)."""
    lo = max(0, t_now - FC6["SIZE"]["size_weeks"] + 1)
    wk = np.asarray(cnt_units_weekly, float)[lo:t_now + 1]
    return int(max(1, round(float(np.median(wk)) * 4))) if len(wk) else 1


# ---------------------------------------------------------------------------------------------------------
# baselines
# ---------------------------------------------------------------------------------------------------------
BASELINES = ("Persist3", "Trail6", "AllMean", "LinTrend12")


def _win(cnt, t_now, nw):
    lo = 0 if nw is None else max(0, t_now - nw + 1)
    return cnt[lo:t_now + 1].sum(axis=0)


def _lin_binary(cnt, t_now, o, h, phi):
    B = FC6["BASE"]
    lo = max(0, t_now - B["lin"] + 1)
    x = np.arange(lo, t_now + 1, dtype=float) - t_now
    y, n = cnt[lo:t_now + 1, 0], cnt[lo:t_now + 1].sum(axis=1)
    X = np.stack([np.ones(len(x)), x], axis=1)
    beta = np.zeros(2)
    for _ in range(25):
        p = F5.sigmoid(X @ beta)
        gr = X.T @ (y - n * p) - B["ridge"] * beta
        Hm = X.T @ (X * (n * p * (1 - p))[:, None]) + B["ridge"] * np.eye(2)
        step = np.linalg.solve(Hm, gr)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-10:
            break
    p = F5.sigmoid(X @ beta)
    Hm = X.T @ (X * (n * p * (1 - p))[:, None]) + B["ridge"] * np.eye(2)
    cov = np.linalg.inv(Hm)
    xf = np.stack([np.ones(4), block_weeks(o, h).astype(float) - t_now], axis=1)
    pl = F5.sigmoid(xf @ beta)
    mu = float(np.clip(pl.mean(), 1e-6, 1 - 1e-6))
    grad = (xf * (pl * (1 - pl))[:, None]).mean(axis=0)
    var = float(grad @ cov @ grad)
    conc = mu * (1 - mu) / var - 1.0 if var > 0 else INF
    conc = min(max(conc, B["conc_min"]), phi)
    conc = min(conc, 1e9)
    return np.array([mu, 1 - mu]) * conc


def _lin_imp(cnt, t_now, o, h, phi):
    B = FC6["BASE"]
    lo = max(0, t_now - B["lin"] + 1)
    t = np.arange(lo, t_now + 1, dtype=float) - t_now
    c = cnt[lo:t_now + 1]
    tot = c.sum(axis=0)
    n = tot.sum()
    xf = float(block_weeks(o, h).mean() - t_now)
    if n > 0:
        wts = c.sum(axis=1)
        code = c[:, 2] - c[:, 0]
        xm = float((wts * t).sum() / n)
        ym = float(code.sum() / n)
        sxx = float((wts * (t - xm) ** 2).sum())
        sxy = float(((t - xm) * (code - ym * wts)).sum())
        slope = sxy / sxx if sxx > 1e-12 else 0.0
        mu = ym + slope * (xf - xm)
    else:
        mu = 0.0
    same = (tot[1] + 1.0) / (n + 3.0)
    fl = B["floor"]
    mu = float(np.clip(mu, -(1 - same - 2 * fl), 1 - same - 2 * fl))
    p = np.maximum(np.array([(1 - same - mu) / 2, same, (1 - same + mu) / 2]), fl)
    p = p / p.sum()
    return p * (min(phi, 1e9))


def baseline_predict(name, cnt, o, h, phi, target):
    """Predictive of a calibrated baseline from a pooled (T,J) count array (rows beyond o-1 are never read)."""
    t_now = o - 1
    B = FC6["BASE"]
    J = cnt.shape[1]
    if name == "LinTrend12":
        alpha = (_lin_imp if target == "V-IMP" else _lin_binary)(cnt, t_now, o, h, phi)
        return Pred("dm", alpha)
    nw = {"Persist3": B["persist"], "Trail6": B["trail"], "AllMean": None}[name]
    return Pred("dm", cap_alpha(1.0 + _win(cnt, t_now, nw), phi))


# ---------------------------------------------------------------------------------------------------------
# model dispatch (closed forms)
# ---------------------------------------------------------------------------------------------------------
def model_alpha(model, A, o, target, par, pi_school=None, cnt=None, cells_cnt=None):
    """Uncapped Dirichlet parameters of M1 / M2a / M2b. par: dict(H, kappa, [kappa_p], [kappa_s], [base='M1'|'M2a'])."""
    t_now = o - 1
    cnt = target_counts(pooled(A), target) if cnt is None else cnt
    if model == F6:
        return f6_alpha(cnt, t_now)
    if model == "M1":
        return m1_alpha(cnt, t_now, par["H"], par["kappa"])
    cells_cnt = target_counts(A, target) if cells_cnt is None else cells_cnt
    if model == "M2a":
        return m2a_alpha(cells_cnt, t_now, par["H"], par["kappa"], par["kappa_p"])
    if model == "M2b":
        ref = pi_ref_school(cnt, t_now, par["kappa_s"], pi_school)
        if par.get("base", "M1") == "M2a":
            return m2a_alpha(cells_cnt, t_now, par["H"], par["kappa"], par["kappa_p"], ref)
        return m1_alpha(cnt, t_now, par["H"], par["kappa"], ref)
    raise ValueError(model)


def predict(model, A, o, h, target, par, phi, pi_school=None, cnt=None, cells_cnt=None):
    """Capped closed-form predictive (M1, M2a, M2b) or a baseline (name in BASELINES; par ignored)."""
    if model in BASELINES:
        cnt = target_counts(pooled(A), target) if cnt is None else cnt
        return baseline_predict(model, cnt, o, h, phi, target)
    if model == F6:                                                 # Amendment A5: the Trail6 computation, byte for byte
        cnt = target_counts(pooled(A), target) if cnt is None else cnt
        return baseline_predict("Trail6", cnt, o, h, phi, target)
    return Pred("dm", cap_alpha(model_alpha(model, A, o, target, par, pi_school, cnt, cells_cnt), phi))


# ---------------------------------------------------------------------------------------------------------
# M3: repaired ordinal effect model (V-IMP) on top of forecast_v5 (unchanged)
# ---------------------------------------------------------------------------------------------------------
@contextmanager
def v6_effect_priors():
    """Temporarily set forecast_v5's effect priors to the v6 values (stronger shrinkage); restored on exit."""
    E = F5.FC["EFF"]
    m = FC6["M3"]
    old = {k: E[k] for k in ("u_sd", "s_sd", "mu_s", "cap", "lin")}
    E.update(u_sd=m["u_sd"], s_sd=m["s_sd"], mu_s=m["mu_s"], cap=m["cap"], lin=m["lin"])
    try:
        yield
    finally:
        E.update(old)


def m3_ensemble(table, t_now, hs=(4, 8), B=None):
    """Weighted-likelihood bootstrap ensemble of the LIN-D ordinal model with v6 priors; returns
    dict(h -> P (B,3) teacher-level block category probabilities) or None when there are no dose-answered ratings.
    Cell forecasts are mixed with weights = each cell's share of ratings over the last 12 weeks (equal weights when none)."""
    B = FC6["M3"]["B"] if B is None else B
    d = F5.effect_data(table, "E-IMP", t_now)
    if d["n_rows"] == 0:
        return None
    with v6_effect_priors():
        fit = F5.fit_effect(table, "LIN-D", "E-IMP", t_now)
        ens = F5.bootstrap(fit, B)
        lo = t_now - FC6["M3"]["mix_weeks"] + 1
        tt = table[(table["week"] >= lo) & (table["week"] <= t_now)]
        cols = [f"imp_{d_}_{k}" for d_ in DOSES3 for k in IMP3] + [f"imp_nodose_{k}" for k in IMP3]
        per = tt.groupby("cell")[cols].sum().sum(axis=1)
        w = np.array([float(per.get(c, 0.0)) for c in fit.data["cells"]])
        omega = w / w.sum() if w.sum() > 0 else np.full(len(w), 1.0 / len(w))
        out = {}
        for h in hs:
            fc = F5.forecast_effect(fit, h, ens=ens)
            bp = F5.block_effect(fc, None, 1.0)                           # (B,C,3)
            out[h] = np.einsum("bcj,c->bj", bp, omega)
    return out


def m3_predict(P, c):
    """Ensemble predictive with interval inflation c (forecast_v5.inflate_probs)."""
    return Pred("ens", F5.inflate_probs(P, c) if c != 1.0 else P)


# ---------------------------------------------------------------------------------------------------------
# claims (section 9): permutation-calibrated, mulberry32 seeded by FNV-1a of the data summary
# ---------------------------------------------------------------------------------------------------------
def _seed(target, claim, rows):
    return fnv1a32(f"v6|{target}|{claim}|{rows}")


def p_value(count_extreme, nperm=None):
    nperm = FC6["CLAIM"]["perms"] if nperm is None else nperm
    return (1.0 + count_extreme) / (nperm + 1.0)


def _trend_stat(cnt12, perm_idx, target):
    """T = share(last 6) - share(preceding 6) (V-IMP: net score) for each permutation of the 12 weekly rows."""
    half = FC6["CLAIM"]["trend"]["half"]
    c = cnt12[perm_idx]                                               # (P,12,J)
    a, b = c[:, half:, :].sum(axis=1), c[:, :half, :].sum(axis=1)
    if target == "V-IMP":
        f = lambda s: np.where(s.sum(axis=1) > 0, (s[:, 2] - s[:, 0]) / np.maximum(s.sum(axis=1), 1e-12), 0.0)
        ok = (a.sum(axis=1) > 0) & (b.sum(axis=1) > 0)
        return np.where(ok, f(a) - f(b), 0.0)
    f = lambda s: s[:, 0] / np.maximum(s.sum(axis=1), 1e-12)
    ok = (a.sum(axis=1) > 0) & (b.sum(axis=1) > 0)
    return np.where(ok, f(a) - f(b), 0.0)


def trend_claim(cnt, o, target, fc_value=None):
    """cnt (T,J) pooled target counts. Returns dict(label 'up'|'down'|'steady', T, p, now, ok_data)."""
    t_now = o - 1
    C = FC6["CLAIM"]["trend"]
    lo = t_now - 11
    cnt12 = np.vstack([np.zeros((max(0, -lo), cnt.shape[1])), cnt[max(0, lo):t_now + 1]])
    rows = ";".join(",".join(str(int(v)) for v in r) for r in cnt12)
    nperm = FC6["CLAIM"]["perms"]
    u = mulberry_stream(_seed(target, "trend", rows), nperm * 11).reshape(nperm, 11)
    perms = fy_perms(u, 12)
    obs = float(_trend_stat(cnt12, np.arange(12)[None, :], target)[0])
    perm = _trend_stat(cnt12, perms, target)
    p = p_value(int((np.abs(perm) >= abs(obs) - 1e-12).sum()))
    half = C["half"]
    last = cnt12[half:].sum(axis=0)
    now = float((last[2] - last[0]) / last.sum()) if (target == "V-IMP" and last.sum() > 0) else (
        float(last[0] / last.sum()) if last.sum() > 0 else float("nan"))
    delta = C["d_net"] if target == "V-IMP" else C["d_use"]
    move = None if (fc_value is None or now != now) else float(fc_value - now)
    label = "steady"
    if p <= C["p"] and abs(obs) >= delta and move is not None and abs(move) >= C["move"] and np.sign(move) == np.sign(obs):
        label = "up" if obs > 0 else "down"
    return dict(label=label, T=obs, p=p, now=now, move=move)


def level_claim(cnt, o):
    """V-IMP level claim from the last 12 weeks of ratings (sign-flip permutation of helped <-> in the way)."""
    C = FC6["CLAIM"]["level"]
    t_now = o - 1
    c = cnt[max(0, t_now - C["weeks"] + 1):t_now + 1].sum(axis=0)
    hi, sa, he = int(c[0]), int(c[1]), int(c[2])
    R = hi + sa + he
    N = (he - hi) / (R + C["shrink"])
    Kn = hi + he
    nperm = FC6["CLAIM"]["perms"]
    if Kn == 0:
        return dict(label="unclear", N=N, p=1.0, R=R)
    s = np.concatenate([np.ones(he), -np.ones(hi)])
    u = mulberry_stream(_seed("V-IMP", "level", f"{hi},{sa},{he}"), nperm * Kn).reshape(nperm, Kn)
    eps = np.where(u < 0.5, -1.0, 1.0)
    Nstar = (eps * s[None, :]).sum(axis=1) / (R + C["shrink"])
    sg = 1.0 if N >= 0 else -1.0
    p = p_value(int((sg * Nstar >= sg * N - 1e-12).sum()))
    label = "unclear"
    if p <= C["p"] and abs(N) >= C["n"]:
        label = "helpful" if N > 0 else "in_the_way"
    return dict(label=label, N=N, p=p, R=R)


def dose_strata(A, o):
    """List of strata (cell, 4-week block) -> (scores (m,), dose labels (m,)) in canonical order (week, dose, category).
    Scores: in the way 0, same 1, helped 2; dose labels 0 little, 1 half, 2 most. Only dose-answered ratings."""
    block = FC6["CLAIM"]["dose"]["block"]
    out = []
    for ci in range(A.shape[0]):
        for b0 in range(0, o, block):
            sc, dl = [], []
            for w in range(b0, min(o, b0 + block)):
                for di, d in enumerate(DOSES3):
                    for ki, k in enumerate(IMP3):
                        n = int(A[ci, w, CI[f"imp_{d}_{k}"]])
                        sc += [ki] * n
                        dl += [di] * n
            if len(sc) >= 2:
                out.append((ci, b0 // block, np.array(sc, float), np.array(dl, int)))
    return out


def _dose_stat(strata, labels_list):
    """stratified difference of mean scores most - little; precision weights n_l n_m / (n_l + n_m). labels_list: per stratum
    a (P, m) label matrix. Returns (P,) statistic."""
    P = labels_list[0].shape[0] if labels_list else 1
    num, den = np.zeros(P), np.zeros(P)
    for (ci, b, sc, _), lab in zip(strata, labels_list):
        il, im = (lab == 0), (lab == 2)
        nl, nm = il.sum(axis=1), im.sum(axis=1)
        ok = (nl > 0) & (nm > 0)
        ml = (il * sc[None, :]).sum(axis=1) / np.maximum(nl, 1)
        mm = (im * sc[None, :]).sum(axis=1) / np.maximum(nm, 1)
        w = np.where(ok, nl * nm / np.maximum(nl + nm, 1), 0.0)
        num += w * (mm - ml)
        den += w
    return np.where(den > 0, num / np.maximum(den, 1e-12), 0.0)


def dose_claim(A, o):
    """Dose claim: stratified most-minus-little score difference; label 'more_better' | 'more_worse' | 'none'."""
    C = FC6["CLAIM"]["dose"]
    P = pooled(A)[:o]
    by = dose_rating_counts(P)
    elig = by[0] >= C["min_each"] and by[2] >= C["min_each"]
    strata = dose_strata(A, o)
    if not elig or not strata:
        return dict(label="none", diff=float("nan"), p=1.0, eligible=bool(elig), by_dose=by)
    obs = float(_dose_stat(strata, [s[3][None, :] for s in strata])[0])
    nperm = FC6["CLAIM"]["perms"]
    rows = ";".join(f"{ci}:{b}:" + "".join(str(int(x)) for x in sc.astype(int)) + ":" + "".join(str(x) for x in dl)
                    for ci, b, sc, dl in strata)
    total = sum((len(s[2]) - 1) * nperm for s in strata)
    u_all = mulberry_stream(_seed("V-IMP", "dose", rows), total)
    pos, labs = 0, []
    for ci, b, sc, dl in strata:
        m = len(sc)
        u = u_all[pos:pos + (m - 1) * nperm].reshape(nperm, m - 1)
        pos += (m - 1) * nperm
        idx = fy_perms(u, m)
        labs.append(dl[idx])
    perm = _dose_stat(strata, labs)
    p = p_value(int((np.abs(perm) >= abs(obs) - 1e-12).sum()))
    label = "none"
    if p <= C["p"] and abs(obs) >= C["diff"]:
        label = "more_better" if obs > 0 else "more_worse"
    return dict(label=label, diff=obs, p=p, eligible=True, by_dose=by)


# ---------------------------------------------------------------------------------------------------------
# verdicts (section 8) and what the app may show (section 14)
# ---------------------------------------------------------------------------------------------------------
def verdict(c):
    """c: dict(rule_never, d, lo, per_world_d (list), cov80, cov95, cov80_by_world (list), n_units, n_teachers, ece, slope,
    nf1 (bool), nf2 (bool)); the V-IMP marginal checks are folded into cov80/cov95/cov80_by_world by the caller
    (all must hold). Returns dict(verdict, S1, S2, K1, R1, U1, N)."""
    if c.get("rule_never") or c.get("d") is None or c["d"] != c["d"]:
        return dict(verdict="DROP-FORECAST", S1=False, S2=False, K1=False, R1=False, U1=False, N=False)
    pw = [v for v in c["per_world_d"] if v == v]
    nw = len(pw)
    S1 = c["d"] >= 0.02 and c["lo"] > 0 and sum(v > 0 for v in pw) >= min(4, nw)
    S2 = c["d"] >= 0.0 and c["lo"] >= -0.01 and sum(v >= -0.01 for v in pw) >= min(4, nw)
    flat = lambda x: [float(v) for v in np.ravel(np.asarray(x, dtype=float))]
    K1 = (all(0.73 <= v <= 0.87 for v in flat(c["cov80"])) and all(0.91 <= v <= 0.985 for v in flat(c["cov95"]))
          and all(0.68 <= v <= 0.92 for v in flat(c["cov80_by_world"])))
    R1 = c["ece"] <= 0.05 and 0.8 <= c["slope"] <= 1.2
    U1 = c["n_units"] >= 250 and c["n_teachers"] >= 100
    N = bool(c["nf1"] and c["nf2"])
    if S1 and K1 and R1 and U1 and N:
        v = "ADOPT"
    elif K1 and N and S2:
        v = "KEEP-EXPERIMENTAL"
    else:
        v = "DROP-FORECAST"
    return dict(verdict=v, S1=bool(S1), S2=bool(S2), K1=bool(K1), R1=bool(R1), U1=bool(U1), N=N)


def horizon_ok(verdicts, target, h):
    """h = 8 may be shown only if h = 4 of the same target has a verdict at least as good."""
    order = {"DROP-FORECAST": 0, "KEEP-EXPERIMENTAL": 1, "ADOPT": 2}
    v4, v8 = verdicts.get(f"{target}|4"), verdicts.get(f"{target}|8")
    if h == 4:
        return v4 in ("ADOPT", "KEEP-EXPERIMENTAL")
    return v8 in ("ADOPT", "KEEP-EXPERIMENTAL") and v4 in order and order[v4] >= order[v8]


def app_permission(verdict_, claims_enabled=None, synthetic=False):
    """What the app may draw. REAL data: band only for ADOPT / KEEP-EXPERIMENTAL (KEEP carries the permanent EXPERIMENTAL
    ribbon and no claim words); claim words only for ADOPT and enabled claim types. SYNTHETIC demo: always the band with
    the SYNTHETIC ribbon, plus 'illustration, model not validated' when the verdict is not ADOPT/KEEP (incl. undecided)."""
    claims_enabled = claims_enabled or {}
    ok = verdict_ in ("ADOPT", "KEEP-EXPERIMENTAL")
    if synthetic:
        return dict(show_band=True, ribbon="SYNTHETIC", experimental=(verdict_ == "KEEP-EXPERIMENTAL"),
                    tag=("" if ok else "illustration, model not validated"),
                    claims={k: False for k in ("trend", "level", "dose")})
    return dict(show_band=ok, ribbon=("EXPERIMENTAL" if verdict_ == "KEEP-EXPERIMENTAL" else ""), experimental=(verdict_ == "KEEP-EXPERIMENTAL"),
                tag="", claims={k: bool(verdict_ == "ADOPT" and claims_enabled.get(k)) for k in ("trend", "level", "dose")})


def product_label(selection_params, model=None):
    """Plain-words name of the product (Amendments A4, A5): the F6 member (flat recent average, exactly Trail6) and a selected hard-window
    member are essentially the Trail6 baseline, so the app must call them a 'simple recent-average forecast', never a model, a learned
    pattern or evidence of skill; every other choice keeps 'recent weeks, carried forward'."""
    if model == F6:
        return FC6["A5"]["label"]
    if isinstance(selection_params, dict) and selection_params.get("H") == WIN6:
        return "simple recent-average forecast"
    return "recent weeks, carried forward"


def is_baseline_product(model, selection_params=None):
    """True when the shown forecast IS a simple baseline (F6, or an A4 hard-window member): its margin over the best baseline is 0 by
    construction, ADOPT is impossible and only the 'baseline product' wording is allowed."""
    return model == F6 or (isinstance(selection_params, dict) and selection_params.get("H") == WIN6)


def verdict_label(verdict_, model=None, selection_params=None):
    """Reporting label of a verdict (20b 15.5): KEEP-EXPERIMENTAL of a baseline product is reported as
    'KEEP-EXPERIMENTAL (baseline product)'; every other verdict is reported as it is."""
    if verdict_ == "KEEP-EXPERIMENTAL" and model == F6:
        return verdict_ + " " + FC6["A5"]["verdict_suffix"]
    return verdict_


def display_forecast(A, o, target, h, verdict_=None, rule=None, selection=None, pi_school=None, synthetic=False,
                     claims_enabled=None):
    """The ONLY entry point the app uses to obtain a band. Returns None whenever the screen must not show a forecast:
    verdict DROP / undecided on real data, minimum-data rule not met (unlocked() False), stale, rule 'never'.
    Closed-form models only (M3 needs the worker path). Returns dict(band=(q10,q50,q90) shares, n_exp, perm, progress)."""
    perm = app_permission(verdict_, claims_enabled, synthetic)
    if not perm["show_band"]:
        return None
    ok, prog = unlocked(A, o, target, h, rule)
    if not ok and not synthetic:
        return None
    sel = selection or (FC6["FROZEN"] or {}).get("selection", {}).get("targets", {}).get(target)
    if sel is None or sel["model"] == "M3":
        return None
    par = sel["params"]
    pred = predict(sel["model"], A, o, h, target, par, par[f"phi{h}"], pi_school)
    cnt = target_counts(pooled(A), target)
    n_exp = expected_block_size(cnt.sum(axis=1), o - 1)
    j = event_index(target)
    band = share_quantiles(pred.marginal_pmf(n_exp, j))
    return dict(band=band, n_exp=n_exp, permission=perm, progress=prog, mean=float(pred.mean()[j]),
                label=product_label(par, sel["model"]), baseline_product=bool(is_baseline_product(sel["model"], par)),
                verdict_label=verdict_label(verdict_, sel["model"], par))
