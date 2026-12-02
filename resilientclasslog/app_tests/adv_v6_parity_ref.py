"""adv_v6_parity_ref: independent first-principles reference for the v6 app forecast (does NOT import rcl.forecast_v6).
Usage: python adv_v6_parity_ref.py cases.json   (cases written by adv_v6_parity_gen.mjs)."""
import json, sys, datetime as dt, numpy as np
from scipy.stats import betabinom
d = json.load(open(sys.argv[1])); MUT = sys.argv[2] if len(sys.argv) > 2 else ""
def mon(s): x = dt.date.fromisoformat(s); return (x - dt.timedelta(days=x.weekday())).toordinal()
def series(entries):
    ref = min(mon(e["date"]) for e in entries); T = max((mon(e["date"]) - ref) // 7 for e in entries) + 1
    n = np.zeros(T); y = np.zeros(T); imp = np.zeros((T, 3))   # hind, same, helped
    for e in entries:
        w = (mon(e["date"]) - ref) // 7; n[w] += 1; stu = e["use"] in ("students", "both")
        if stu: y[w] += 1
        if stu and e["comp"] in ("hindered", "same", "helped"): imp[w, ["hindered", "same", "helped"].index(e["comp"])] += 1
    return n, y, imp
def pad(a, L): a = np.asarray(a, float); return np.concatenate([a, np.zeros((L - len(a),) + a.shape[1:])]) if len(a) < L else a[:L]
def quant(a, b, n, qs=(0.1, 0.5, 0.9)):
    cdf = np.cumsum(betabinom.pmf(np.arange(n + 1), n, a, b)); return [int(np.searchsorted(cdf, q - 1e-12)) / n for q in qs]
def nexp(w6): return int(max(1, round(float(np.median(w6)) * 4)))
def fresh(n):
    L = len(n); later = [(n[t + 1:] > 0).any() for t in range(L)]
    eff = [t for t in range(L) if not (n[t] == 0 and later[t])]
    return bool(any(n[t] > 0 for t in eff[-2:]))
bad = []; ncmp = 0
def cmp(tag, a, b, tol=1e-9):
    global ncmp; ncmp += 1
    if a is None or b is None or abs(a - b) > tol: bad.append((tag, a, b))
for ci, c in enumerate(d["cases"]):
    n0, y0, imp0 = series(c["entries"])
    for run in c["runs"]:
        f = run["f"]; syn = run["syn"]; o = len(n0) if syn else len(n0) + run["off"]; t = o - 1
        n, y, imp = pad(n0, o), pad(y0, o), pad(imp0, o)
        W = int((n > 0).sum()); S8 = n[max(0, t - 7):t + 1].sum(); R12 = imp[max(0, t - 11):t + 1].sum(); F = fresh(n)
        tag = f"case{ci}/off{run['off']}/syn{syn}"
        cmp(tag + " W", f["gate"]["weeks"]["have"], W); cmp(tag + " S8", f["gate"]["lessons"]["have"], S8); cmp(tag + " R12", f["gate"]["rated"]["have"], R12)
        useOk = W >= 10 and S8 >= 15 and F; mixOk = useOk and R12 >= 15
        if (f["gate"]["usageOk"], f["gate"]["mixOk"]) != (useOk, mixOk): bad.append((tag + " gate", (f["gate"]["usageOk"], f["gate"]["mixOk"]), (useOk, mixOk)))
        ncmp += 1
        # expected visibility: KEEP verdict given; synthetic always draws
        want_use = useOk or syn; want_mix = mixOk or syn
        if (f["usage"] is not None) != want_use: bad.append((tag + " usage-shown", f["usage"] is not None, want_use))
        if (f["mix"] is not None) != want_mix: bad.append((tag + " mix-shown", f["mix"] is not None, want_mix))
        ncmp += 2
        if f["usage"]:
            a = 1 + y[t - 5:t + 1].sum() if t >= 5 else 1 + y[:t + 1].sum(); b = 1 + (n - y)[max(0, t - 5):t + 1].sum()
            ne = nexp(n[max(0, t - 5):t + 1])
            for h, phi, key in ((4, 32, "h4"), (8, 16, "h8")):
                s = a + b; aa, bb = (a * phi / s, b * phi / s) if s > phi else (a, b)
                q = quant(aa, bb, ne); u = f["usage"][key]
                cmp(tag + f" use{h}.q10", u["q10"], q[0]); cmp(tag + f" use{h}.q50", u["q50"], q[1]); cmp(tag + f" use{h}.q90", u["q90"], q[2]); cmp(tag + f" use{h}.mean", u["mean"], aa / (aa + bb)); cmp(tag + f" use{h}.n", u["n_exp"], ne)
        if f["mix"]:
            cnt = imp[:t + 1]; lag = t - np.arange(t + 1); w = 0.5 ** (lag / 12.0)
            tot = cnt.sum(0); pi = (tot + 1) / (tot.sum() + 3); al = 20 * pi + w @ cnt
            al = al * 64 / al.sum() if al.sum() > 64 else al
            r6 = imp[max(0, t - 5):t + 1].sum(1); ne = nexp(r6)
            for h, key in ((4, "h4"), (8, "h8")):
                m = f["mix"][key]; mean = al / al.sum(); q = quant(al[2], al.sum() - al[2], ne, (0.1, 0.9))
                cmp(tag + f" mix{h}.x", m["x"], mean[0]); cmp(tag + f" mix{h}.s", m["s"], mean[1]); cmp(tag + f" mix{h}.h", m["h"], mean[2])
                cmp(tag + f" mix{h}.q10", m["help_q10"], q[0]); cmp(tag + f" mix{h}.q90", m["help_q90"], q[1]); cmp(tag + f" mix{h}.n", m["n_exp"], ne)
print("comparisons", ncmp, "mismatches", len(bad))
for b in bad[:25]: print(" ", b)
