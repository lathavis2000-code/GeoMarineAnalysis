"""Reference values for app_tests/parity_v6.mjs: NEW random weekly tables (not the golden file) pushed through rcl.forecast_v6.

Usage: PYTHONPATH=src python app_tests/parity_ref_v6.py OUT.json [seed] [n_tables]
Writes {tables: [...], expected: [...]}; every table is a list of rows in the app's weekly-table shape (cell, week, n, y, int_*, imp_<dose>_<cat>,
imp_nodose_<cat>). SYNTHETIC. Deterministic for a seed.
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rcl import forecast_v6 as F  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
SUBJ = ["Math", "ELA", "Science", "Arts", "Special ed", "Social studies"]
BANDS = ["6-8", "9-12"]
DOSES = ["little", "half", "most"]
CATS = ["hindered", "same", "helped"]


def make_table(rng, kind):
    """kind: thin | rich | nullish | scurve | breaks | nodose | stale | doses | single."""
    T = int(rng.integers(6, 44)) if kind not in ("thin",) else int(rng.integers(4, 14))
    if kind in ("rich", "doses", "scurve", "stale"):
        T = int(rng.integers(26, 48))
    ncell = 1 if kind == "single" else int(rng.integers(1, 5))
    cells = [f"{SUBJ[i]}|{BANDS[int(rng.integers(0, 2))]}" for i in rng.permutation(len(SUBJ))[:ncell]]
    rows = []
    breaks = set(rng.integers(3, max(4, T - 3), size=2).tolist()) if kind == "breaks" else set()
    last_active = T - 1 - (int(rng.integers(3, 6)) if kind == "stale" else 0)
    for ci, cell in enumerate(cells):
        freq = {"thin": 0.35, "rich": 0.8, "doses": 0.85}.get(kind, float(rng.uniform(0.4, 0.85)))
        for t in range(T):
            if t in breaks or t > last_active:
                continue
            if rng.random() > (0.9 if freq > 0.6 else 0.7):
                continue
            n = int(rng.binomial(5, freq))
            if n == 0:
                continue
            if kind == "scurve":
                p = 0.1 + 0.6 / (1 + np.exp(-0.25 * (t - T / 2)))
            elif kind == "nullish":
                p = 0.3
            else:
                p = float(rng.uniform(0.1, 0.7))
            y = int(rng.binomial(n, p))
            r = dict(cell=cell, week=t, n=n, y=y)
            for d in DOSES:
                r[f"int_{d}"] = 0
                for k in CATS:
                    r[f"imp_{d}_{k}"] = 0
            for k in CATS:
                r[f"imp_nodose_{k}"] = 0
            for _ in range(y):
                if kind == "nodose" and rng.random() < 0.7:
                    d = None
                elif rng.random() < 0.88:
                    d = DOSES[int(rng.choice(3, p=[0.45, 0.35, 0.2]))]
                else:
                    d = None
                if d:
                    r[f"int_{d}"] += 1
                if rng.random() < (0.9 if kind in ("rich", "doses") else 0.6):
                    pr = {"little": [0.1, 0.35, 0.55], "half": [0.2, 0.35, 0.45], "most": [0.5, 0.3, 0.2]}[d] if (d and kind == "doses") else [0.2, 0.35, 0.45]
                    k = CATS[int(rng.choice(3, p=pr))]
                    r[f"imp_{d}_{k}" if d else f"imp_nodose_{k}"] += 1
            rows.append(r)
    if not rows:
        rows.append(dict(cell=cells[0], week=0, n=1, y=0, **{f"int_{d}": 0 for d in DOSES}, **{f"imp_{d}_{k}": 0 for d in DOSES for k in CATS},
                         **{f"imp_nodose_{k}": 0 for k in CATS}))
    return rows, T


def _plain(o):
    if isinstance(o, np.ndarray):
        return o.tolist()
    if isinstance(o, dict):
        return {k: _plain(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_plain(v) for v in o]
    return o


def table_df(rows):
    return pd.DataFrame(rows)


def main():
    out_path = sys.argv[1]
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 424242
    ntab = int(sys.argv[3]) if len(sys.argv) > 3 else 36
    rng = np.random.default_rng(seed)
    frozen = F.load_frozen(os.path.join(ROOT, "results_v6", "dev"))
    rule, sel = frozen["rule"]["rule"], frozen["selection"]["targets"]
    kinds = ["thin", "rich", "nullish", "scurve", "breaks", "nodose", "stale", "doses", "single"]
    Hs = [1.0, 2.0, 3.0, 6.0, 12.0, F.INF, F.WIN6]
    tables, expected = [], []
    for i in range(ntab):
        kind = kinds[i % len(kinds)]
        rows, T = make_table(rng, kind)
        df = table_df(rows)
        S = F.series_from_table(df, T=T)
        A = S["A"]
        T = A.shape[1]
        origins = sorted({int(x) for x in rng.integers(max(2, T // 3), T + 1, size=2)} | {T})
        piS = {tg: (None if rng.random() < 0.4 else (lambda v: (v / v.sum()).tolist())(rng.dirichlet(np.ones(2 if tg != "V-IMP" else 3) * 4))) for tg in F.TARGETS}
        ent = dict(kind=kind, T=T, pi_school={k: v for k, v in piS.items()}, origins=[])
        for o in origins:
            eo = dict(o=o, targets={})
            for tg in F.TARGETS:
                cnt, cells = F.target_counts(F.pooled(A), tg), F.target_counts(A, tg)
                pis = None if piS[tg] is None else np.array(piS[tg])
                n_exp = F.expected_block_size(cnt.sum(axis=1), o - 1)
                t = dict(n_exp=n_exp, volume=F.data_volume(A, o, tg), models={}, baselines={}, unlocked={}, display={}, claims={})
                for h in (4, 8):
                    ok, pr = F.unlocked(A, o, tg, h, rule)
                    t["unlocked"][str(h)] = dict(ok=bool(ok), progress=pr)
                    bc = F.block_counts(cnt, o, h)
                    j = F.event_index(tg)
                    combos = []
                    H = Hs[int(rng.integers(0, len(Hs)))]
                    kap = float(rng.choice([2.0, 6.0, 20.0]))
                    combos.append(("M1", dict(H=H, kappa=kap)))
                    combos.append(("M2a", dict(H=H, kappa=kap, kappa_p=float(rng.choice([3.0, 10.0, 30.0])))))
                    ks = float(rng.choice([0.0, 5.0, 15.0, 40.0]))
                    combos.append(("M2b", dict(H=H, kappa=kap, kappa_s=ks, base="M1")))
                    combos.append(("M2b", dict(H=H, kappa=kap, kappa_s=ks, kappa_p=10.0, base="M2a")))
                    combos.append((F.F6, {}))
                    for ci, (m, par) in enumerate(combos):
                        phi = float(rng.choice([8.0, 16.0, 32.0, 64.0, 128.0, F.INF]))
                        a0 = F.model_alpha(m, A, o, tg, par, pis, cnt, cells)
                        pred = F.predict(m, A, o, h, tg, par, phi, pis, cnt, cells)
                        e = dict(model=m, par=par, phi=phi, alpha=a0, capped=pred.par, band=F.share_quantiles(pred.marginal_pmf(n_exp, j)))
                        if bc.sum() >= 1:
                            e["logscore_block"] = F.logscore(pred, bc, tg)
                        t["models"][f"{ci}|{h}"] = e
                    for b in F.BASELINES:
                        phi = float(rng.choice([8.0, 16.0, 32.0, 64.0]))
                        pred = F.baseline_predict(b, cnt, o, h, phi, tg)
                        t["baselines"][f"{b}|{h}"] = dict(phi=phi, alpha=pred.par, band=F.share_quantiles(pred.marginal_pmf(n_exp, j)))
                    for v in ("ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST", None):
                        for syn in (False, True):
                            d = F.display_forecast(A, o, tg, h, v, rule, sel[tg], pis, synthetic=syn)
                            t["display"][f"{v}|{h}|{int(syn)}"] = None if d is None else dict(
                                band=d["band"], n_exp=d["n_exp"], mean=d["mean"], ribbon=d["permission"]["ribbon"], tag=d["permission"]["tag"], label=d["label"],
                                verdict_label=d["verdict_label"], baseline_product=d["baseline_product"])
                fc = 0.5 if tg != "V-IMP" else 0.1
                t["claims"]["trend"] = F.trend_claim(cnt, o, tg, fc)
                t["claims"]["trend_fc"] = fc
                if tg == "V-IMP":
                    t["claims"]["level"] = F.level_claim(cnt, o)
                    t["claims"]["dose"] = F.dose_claim(A, o)
                eo["targets"][tg] = t
            ent["origins"].append(eo)
        tables.append(dict(rows=rows, T=T))
        expected.append(ent)
    with open(out_path, "w") as f:
        json.dump(dict(tables=tables, expected=F._enc(_plain(expected)), seed=seed), f, separators=(",", ":"))
    print(f"wrote {out_path}: {ntab} tables")


if __name__ == "__main__":
    main()
