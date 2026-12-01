"""Export small JSON golden files for the JS parity test (tests/golden_v5/golden_v5.json).

Inputs (weekly-table rows), MAP parameters and objective, bootstrap RNG streams, ensemble quantiles of the
block rate / category probabilities at h = 4 and 8, baseline predictive parameters, gate and claim decisions.
Deterministic: regenerating must reproduce the file (tests/test_v5_forecast.py::test_golden_regenerates).
SYNTHETIC. Usage: PYTHONPATH=src python scripts/v5_golden.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rcl import forecast_v5 as F                      # noqa: E402
from rcl import synth_v5 as S                         # noqa: E402
from rcl.ingest import TABLE_COLS, read_ai_class_log, weekly_table   # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "..", "tests", "golden_v5", "golden_v5.json")
B_GOLD = 40
CASES = [(6001, 0, 27), (6001, 5, 31), (6002, 7, 23), (6003, 11, 27), (6099, 2, 27), (6099, 9, 19)]   # (seed, teacher, t_now)


def _q(a, qs=(0.1, 0.5, 0.9)):
    return np.quantile(a, qs, axis=0).tolist()


def _w80(a):
    """G3 width per cell: 80% interval width (q0.9 - q0.1) of the block rate (usage) or of P(helped) (effect)."""
    q = np.quantile(a, (0.1, 0.9), axis=0)
    return (q[1] - q[0]).tolist()


def table_rows(tab):
    return [[(v.item() if hasattr(v, "item") else v) for v in r] for r in tab[TABLE_COLS].itertuples(index=False)]


def build():
    out = dict(disclaimer="SYNTHETIC DATA. Research prototype, not validated.", FC=_fc(), rng={}, cases=[])
    rng = {}
    for seed in (0, 1, 12345, 4294967295):
        r = F.Mulberry32(seed)
        rng[str(seed)] = [r.random() for _ in range(10)]
    out["rng"]["mulberry32"] = rng
    out["rng"]["fnv1a32"] = {s: F.fnv1a32(s) for s in ("", "U-A|a/b|0,1,2,3", "E-IMP|x")}
    r = F.Mulberry32(777)
    out["rng"]["boot_weights_seed777_n7"] = F.boot_weights(r, 7).tolist()
    out["rng"]["inv_cdf"] = {str(p): float(F.NormalDist().inv_cdf(p)) for p in (0.0125, 0.25, 0.5, 0.975)}
    for seed, tid, t_now in CASES:
        w = S.generate_world(seed, null=seed in (6099,), n_teachers=tid + 1)
        df, _ = read_ai_class_log(w["sessions"][tid].to_csv(index=False, lineterminator="\n"))
        tab = weekly_table(df)
        case = dict(seed=seed, teacher=tid, t_now=t_now, columns=TABLE_COLS, table=table_rows(tab), fits={})
        tt = tab[tab["week"] <= t_now]
        stats = {c: F.cell_stats(tab, c, t_now) for c in sorted(tt["cell"].unique())}
        case["gate"] = {c: {t: bool(F.g1(s, t)) for t in F.TARGETS} | {"cap": F.horizon_cap(s["weeks_logged"]),
                                                                           "weeks": s["weeks"], "sessions": s["sessions"], "fresh": s["fresh"]}
                        for c, s in stats.items()}
        fub = {}
        for tgt in ("U-A", "U-B"):
            for m in ("HLC", "RW2"):
                f = F.fit_usage(tab, m, tgt, t_now)
                ens = F.bootstrap(f, B_GOLD)
                e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows,
                         boot_first3=ens[:3].tolist(), forecast={})
                for h in (4, 8):
                    fc = F.forecast_usage(f, h, ens=ens)
                    e["forecast"][str(h)] = dict(weeks=fc["weeks"].tolist(), block_q=_q(F.block_usage(fc, None, 1.0)),
                                                 block_q_c15=_q(F.block_usage(fc, None, 1.5)), p_now_q=_q(fc["p_now"]),
                                                 p_map=fc["p_map"].tolist(), w80=_w80(F.block_usage(fc, None, 1.0)))
                    if tgt == "U-B" and m == "HLC":
                        fub[h] = fc
                d = f.data
                bw = F.block_weeks(t_now, 4)
                bl = F.usage_baselines(d, bw, B=B_GOLD)
                e["baselines"] = {k: [list(map(lambda v: (v if isinstance(v, str) else (v.tolist() if hasattr(v, "tolist") else v)), p)) for p in v]
                                  for k, v in bl.items()}
                case["fits"][f"{tgt}:{m}"] = e
        ok_ub = {c: s["int_answers"] >= F.FC["G1"]["ub_answers"] for c, s in stats.items()}
        for tgt in ("E-IMP", "E-RES"):
            for m in ("HOD", "FRD", "LIN-D"):
                f = F.fit_effect(tab, m, tgt, t_now)
                ens = F.bootstrap(f, B_GOLD)
                e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows,
                         boot_first3=ens[:3].tolist(), forecast={})
                for h in (4, 8):
                    fc = F.forecast_effect(f, h, ens=ens, ub=fub.get(h), ub_ok=ok_ub)
                    e["forecast"][str(h)] = dict(weeks=fc["weeks"].tolist(), block_q=_q(F.block_effect(fc, None, 1.0)),
                                                 block_q_c15=_q(F.block_effect(fc, None, 1.5)), now_q=_q(fc["now"]),
                                                 f_q=_q(fc["f"]), probs_map=fc["probs_map"].tolist(),
                                                 w80=_w80(F.block_effect(fc, None, 1.0)[..., 2]))
                e["baselines"] = {k: [p.tolist() for p in v] for k, v in F.effect_baselines(f.data, F.block_weeks(t_now, 4)).items()}
                case["fits"][f"{tgt}:{m}"] = e
        out["cases"].append(case)
    return out


def _fc():
    """The constants block as JSON (tuples -> lists)."""
    return json.loads(json.dumps(F.FC))


if __name__ == "__main__":
    g = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(g, f, separators=(",", ":"), sort_keys=True)
    print(f"wrote {os.path.abspath(OUT)} ({os.path.getsize(OUT)//1024} KB)")
