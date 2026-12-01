"""Reference values for app_tests/parity_v5.mjs beyond tests/golden_v5/golden_v5.json (SYNTHETIC; dev worlds 6001-6003/6099 only).

Writes app_tests/cases/ref_v5.json: 32 weekly tables (teacher files under data_v5/dev) with
  * the weekly table, G1 gate facts, MAP fits (objective + parameters) of all 10 target:model pairs,
  * bootstrap draws (B = 20, first 3) and forecasts WITHOUT the U-B dose pairing for the effect models (these are
    deterministic to ~1e-12 across implementations; the usage ensembles are not: see docs/15_V5_APP_NOTES.md section 3),
  * own-history (G2) gains for E-IMP/HOD, baselines,
  * unit vectors: inflation, claim rules, shape labels, log scores.
Run: PYTHONPATH=src python3 app_tests/parity_ref_v5.py
"""
import json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from rcl import forecast_v5 as F                       # noqa: E402
from rcl.ingest import TABLE_COLS, read_ai_class_log, weekly_table   # noqa: E402

DEV = os.path.join(ROOT, "data_v5", "dev")
B_REF = 20


def world_dir(seed):
    return os.path.join(DEV, "null_seed_6099" if seed == 6099 else f"seed_{seed}", "teachers")


def cases():
    out, tn = [], [15, 19, 23, 27, 31, 35, 38, 21]
    k = 0
    for seed in (6001, 6002, 6003, 6099):
        for tid in (1, 2, 3, 4, 6, 8, 9, 10):
            out.append((seed, tid, tn[k % len(tn)])); k += 1
    return out


def table_rows(tab):
    return [[(v.item() if hasattr(v, "item") else v) for v in r] for r in tab[TABLE_COLS].itertuples(index=False)]


def q3(a):
    return np.quantile(a, (0.1, 0.5, 0.9), axis=0).tolist()


def build():
    res = dict(disclaimer="SYNTHETIC DATA. Research prototype, not validated.", cases=[], units={})
    for seed, tid, t_now in cases():
        df, _ = read_ai_class_log(os.path.join(world_dir(seed), f"T{tid:03d}.csv"))
        tab = weekly_table(df)
        if tab["week"].max() < t_now:
            t_now = int(tab["week"].max())
        tt = tab[tab["week"] <= t_now]
        stats = {c: F.cell_stats(tab, c, t_now) for c in sorted(tt["cell"].unique())}
        case = dict(seed=seed, teacher=tid, t_now=t_now, columns=TABLE_COLS, table=table_rows(tab), fits={},
                    gate={c: {t: bool(F.g1(s, t)) for t in F.TARGETS} | dict(cap=F.horizon_cap(s["weeks_logged"]), weeks=s["weeks"],
                                                                              sessions=s["sessions"], fresh=s["fresh"]) for c, s in stats.items()})
        for tgt in ("U-A", "U-B"):
            for m in ("HLC", "RW2"):
                f = F.fit_usage(tab, m, tgt, t_now)
                e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows)
                bl = F.usage_baselines(f.data, F.block_weeks(t_now, 4), B=B_REF)
                e["baselines"] = {k: [[v if isinstance(v, str) else (v.tolist() if hasattr(v, "tolist") else v) for v in p] for p in vv] for k, vv in bl.items()}
                case["fits"][f"{tgt}:{m}"] = e
        for tgt in ("E-IMP", "E-RES"):
            for m in ("HOD", "FRD", "LIN-D"):
                f = F.fit_effect(tab, m, tgt, t_now)
                ens = F.bootstrap(f, B_REF)
                e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows, boot_first3=ens[:3].tolist(), forecast={})
                for h in (4, 8):
                    fc = F.forecast_effect(f, h, ens=ens, ub=None, ub_ok=None)
                    e["forecast"][str(h)] = dict(block_q=q3(F.block_effect(fc, None, 1.0)), block_q_c15=q3(F.block_effect(fc, None, 1.5)),
                                                 now_q=q3(fc["now"]), f_q=q3(fc["f"]), probs_map=fc["probs_map"].tolist())
                bl = F.effect_baselines(f.data, F.block_weeks(t_now, 4))
                e["baselines"] = {k: [p.tolist() for p in vv] for k, vv in bl.items()}
                case["fits"][f"{tgt}:{m}"] = e
        if t_now >= 20:
            cells = sorted(tt["cell"].unique())
            g = F.own_history_gain(tab, "E-IMP", "HOD", t_now, cells, B=F.FC["B_INNER"])
            case["g2_eimp"] = {c: [None if np.isnan(v[0]) else v[0], v[1]] for c, v in g[1.0 if 1.0 in next(iter(g.values())) else next(iter(next(iter(g.values()))))].items()} if False else \
                {c: [None if np.isnan(cd[1.0][0]) else cd[1.0][0], cd[1.0][1]] for c, cd in g.items()}
        res["cases"].append(case)
        print("case", seed, tid, t_now, flush=True)
    rng = np.random.default_rng(99)
    U = {}
    p = rng.uniform(0.02, 0.98, size=(7, 3))
    U["inflate_usage"] = [dict(c=c, inp=p.tolist(), out=F.inflate_usage(p, c).tolist()) for c in (1.0, 1.25, 1.5, 2.0)]
    P = rng.dirichlet([2, 3, 2], size=(9, 2))
    U["inflate_probs"] = [dict(c=c, inp=P.tolist(), out=F.inflate_probs(P, c).tolist()) for c in (1.0, 1.25, 1.5, 2.0)]
    claims = []
    for i in range(40):
        now = rng.uniform(0.2, 0.6, 50)
        fut = now + rng.normal(0.01 * (i - 20), 0.04 + 0.002 * i, 50)
        claims.append(dict(now=now.tolist(), fut=fut.tolist(), usage=F.trend_claim(now, fut, "usage"), net=F.trend_claim(now, fut, "net"), label=F.level_label(fut - 0.4)))
    U["claims"] = claims
    dc = []
    for i in range(30):
        f = np.stack([rng.normal(0.1 * (i % 5 - 2), 0.2, 60), rng.normal(0.3 * ((i // 5) % 4 - 1), 0.2, 60), rng.normal(0.2 * (i % 7 - 3), 0.2, 60)], axis=1)
        dc.append(dict(f=f.tolist(), levels=[0.15, 0.5, 0.85], claim=F.dose_claim(f, np.array([0.15, 0.5, 0.85]))))
    U["dose_claim"] = dc
    U["shape"] = [dict(f=f, label=F.shape_label(np.array(f))) for f in ([0, 0.1, 0.05], [0, 0.5, 1.0], [0, 0.6, 0.7], [0, 0.6, 0.0], [0, -0.4, -0.8], [0.5, 0.2, 0.3], [0, 0.0, 0.5])]
    U["logscore_usage"] = [dict(a=a, b=b, y=y, n=n, v=F.logscore_usage(("beta", a, b), y, n)) for a, b, y, n in ((1, 1, 3, 10), (4.5, 7.5, 0, 12), (2, 9, 5, 5), (30, 20, 17, 40))]
    ensp = rng.uniform(0.1, 0.9, 30)
    U["logscore_ens"] = dict(p=ensp.tolist(), y=4, n=11, v=F.logscore_usage(("ens", ensp), 4, 11))
    U["logscore_effect"] = dict(P=P[:, 0].tolist(), counts=[3, 5, 2], v=F.logscore_effect(P[:, 0], np.array([3, 5, 2])))
    U["quantile"] = dict(a=rng.normal(size=37).tolist(), q=[0.1, 0.25, 0.5, 0.75, 0.9], v=np.quantile(0 + np.array(0), 0).tolist() if False else None)
    a = np.array(U["quantile"]["a"]); U["quantile"]["v"] = np.quantile(a, [0.1, 0.25, 0.5, 0.75, 0.9]).tolist()
    res["units"] = U
    return res


if __name__ == "__main__":
    r = build()
    out = os.path.join(HERE, "cases", "ref_v5.json")
    with open(out, "w") as fh:
        json.dump(r, fh, separators=(",", ":"))
    print("wrote", os.path.abspath(out), os.path.getsize(out) // 1024, "KB")
