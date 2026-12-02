"""Export small JSON golden files for the JS parity test (tests/golden_v6/golden_v6.json).

Inputs (per-cell weekly channel arrays A (C,T,K) of DEV teachers), the frozen constants and minimum-data rule, RNG streams
(mulberry32, FNV-1a, Fisher-Yates permutations), closed-form alphas and bands for M1 / M2a / M2b and the four baselines,
claims (statistics, p-values, labels), gate decisions, display_forecast results and M3 ensemble quantiles (B = 40).
Deterministic: regenerating must reproduce the file (tests/test_v6_golden.py). SYNTHETIC.
Usage: PYTHONPATH=src python scripts/v6_golden.py
"""
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from rcl import evaluate_v6 as E            # noqa: E402
from rcl import forecast_v5 as F5           # noqa: E402
from rcl import forecast_v6 as F            # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
OUT = os.path.join(ROOT, "tests", "golden_v6", "golden_v6.json")
B_GOLD = 40
CASES = [("seed_7001", 0, 24), ("seed_7001", 5, 32), ("seed_7002", 7, 20), ("seed_7003", 11, 28), ("null_seed_7099", 2, 24),
         ("null_seed_7099", 9, 16), ("seed_7002", 20, 12)]
M3_CASES = {("seed_7001", 0, 24), ("seed_7003", 11, 28), ("null_seed_7099", 2, 24)}
FIXED = dict(M1=dict(H=6.0, kappa=6.0), M2a=dict(H=6.0, kappa=6.0, kappa_p=10.0),
             M2b=dict(H=12.0, kappa=6.0, kappa_s=15.0, base="M1"))


# Amendment A4 members (docs/20b section 15.3): extra keys only, the older golden entries are untouched
FIXED_A4 = {"M1_H2": ("M1", dict(H=2.0, kappa=6.0)), "M1_win6": ("M1", dict(H="win6", kappa=6.0)),
            "M2a_win6": ("M2a", dict(H="win6", kappa=6.0, kappa_p=10.0))}


def _l(a):
    return np.asarray(a).tolist()


def build():
    frozen = F.load_frozen(os.path.join(ROOT, "results_v6", "dev"))
    assert frozen is not None, "run the dev study first"
    sel, rule = frozen["selection"], frozen["rule"]
    out = dict(disclaimer=F.DISCLAIMER, FC6=json.loads(json.dumps(F._enc(F.FC6))), CH=list(F.CH),
               frozen=json.loads(json.dumps(F._enc(frozen))), rng={}, cases=[])
    out["rng"]["mulberry32"] = {str(s): [F5.Mulberry32(s).random()] + [] for s in ()}
    rng = {}
    for seed in (0, 1, 12345, 4294967295):
        r = F.Mulberry32(seed)
        rng[str(seed)] = [r.random() for _ in range(12)]
    out["rng"]["mulberry32"] = rng
    out["rng"]["stream"] = {str(s): _l(F.mulberry_stream(s, 25)) for s in (7, 123456789)}
    out["rng"]["fnv1a32"] = {s: F.fnv1a32(s) for s in ("", "v6|V-USE|trend|1,2;3,4", "v6|V-IMP|level|3,4,5")}
    u = F.mulberry_stream(2024, 5 * 11).reshape(5, 11)
    out["rng"]["fy_perms_n12_seed2024"] = _l(F.fy_perms(u, 12))
    worlds = {n: E.load_world(os.path.join(ROOT, "data_v6", "dev", n)) for n in sorted({c[0] for c in CASES})}
    for wn, tid, o in CASES:
        w = worlds[wn]
        S = w["S"][tid]
        A = S["A"]
        case = dict(world=wn, teacher=tid, o=o, cells=S["cells"], A=_l(A.astype(int)), targets={})
        for tg in F.TARGETS:
            cnt, cells = F.target_counts(F.pooled(A), tg), F.target_counts(A, tg)
            pis = E._school_prior(w, tg, tid, o - 1)
            t = dict(volume={k: v for k, v in F.data_volume(A, o, tg).items()}, school=None if pis is None else _l(pis),
                     counts_tail=_l(cnt[max(0, o - 12):o]), models={}, baselines={}, unlocked={}, claims={}, display={})
            for h in (4, 8):
                ok, pr = F.unlocked(A, o, tg, h, rule["rule"])
                t["unlocked"][str(h)] = dict(ok=bool(ok), progress=json.loads(json.dumps(F._enc(pr))))
                n_exp = F.expected_block_size(cnt.sum(axis=1), o - 1)
                t["n_exp"] = n_exp
                bc = F.block_counts(cnt, o, h)
                for m, par in FIXED.items():
                    for phi in (16.0, 64.0, float("inf")):
                        a0 = F.model_alpha(m, A, o, tg, par, pis, cnt, cells)
                        pred = F.predict(m, A, o, h, tg, par, phi, pis, cnt, cells)
                        j = F.event_index(tg)
                        e = dict(alpha=_l(a0), capped=_l(pred.par), mean=_l(pred.mean()),
                                 band=F.share_quantiles(pred.marginal_pmf(n_exp, j)), pmf_event_n_exp_sum=float(pred.marginal_pmf(n_exp, j).sum()))
                        if bc.sum() >= 1:
                            e["logscore_block"] = F.logscore(pred, bc, tg)
                            e["block_counts"] = _l(bc)
                        t["models"][f"{m}|{h}|{'inf' if phi == float('inf') else int(phi)}"] = e
                for nm, (m, par) in FIXED_A4.items():
                    pred = F.predict(m, A, o, h, tg, par, 32.0, pis, cnt, cells)
                    j = F.event_index(tg)
                    t.setdefault("models_a4", {})[f"{nm}|{h}|32"] = dict(
                        alpha=_l(F.model_alpha(m, A, o, tg, par, pis, cnt, cells)), capped=_l(pred.par),
                        band=F.share_quantiles(pred.marginal_pmf(n_exp, j)))
                # Amendment A5 member F6 (= Trail6's point forecast): extra key only
                pred = F.predict(F.F6, A, o, h, tg, {}, 32.0, pis, cnt, cells)
                t.setdefault("models_a5", {})[f"F6|{h}|32"] = dict(
                    alpha=_l(F.model_alpha(F.F6, A, o, tg, {}, pis, cnt, cells)), capped=_l(pred.par),
                    band=F.share_quantiles(pred.marginal_pmf(n_exp, F.event_index(tg))))
                for b in F.BASELINES:
                    phi = 32.0
                    pred = F.baseline_predict(b, cnt, o, h, phi, tg)
                    j = F.event_index(tg)
                    t["baselines"][f"{b}|{h}"] = dict(alpha=_l(pred.par), band=F.share_quantiles(pred.marginal_pmf(n_exp, j)))
                # display for the frozen chosen model (if closed form)
                for verdict in ("ADOPT", "KEEP-EXPERIMENTAL", "DROP-FORECAST"):
                    d = F.display_forecast(A, o, tg, h, verdict, rule["rule"], sel["targets"][tg], pis)
                    t["display"][f"{verdict}|{h}"] = None if d is None else dict(band=d["band"], n_exp=d["n_exp"], mean=d["mean"],
                                                                                  ribbon=d["permission"]["ribbon"], label=d["label"],
                                                                                  verdict_label=d["verdict_label"])
                    d = F.display_forecast(A, o, tg, h, verdict, rule["rule"], sel["targets"][tg], pis, synthetic=True)
                    t["display"][f"{verdict}|{h}|synthetic"] = None if d is None else dict(band=d["band"], tag=d["permission"]["tag"],
                                                                                            ribbon=d["permission"]["ribbon"])
            t["product_label"] = F.product_label(sel["targets"][tg]["params"], sel["targets"][tg]["model"])
            t["baseline_product"] = bool(F.is_baseline_product(sel["targets"][tg]["model"], sel["targets"][tg]["params"]))
            t["verdict_label_keep"] = F.verdict_label("KEEP-EXPERIMENTAL", sel["targets"][tg]["model"])
            tr = F.trend_claim(cnt, o, tg, 0.5 if tg != "V-IMP" else 0.1)
            t["claims"]["trend"] = tr
            if tg == "V-IMP":
                t["claims"]["level"] = F.level_claim(cnt, o)
                ds = F.dose_claim(A, o)
                t["claims"]["dose"] = ds
            case["targets"][tg] = json.loads(json.dumps(F._enc(t)))
        if (wn, tid, o) in M3_CASES:
            tab = w["tables"][tid]
            tab = tab[tab.week <= o - 1]
            with F.v6_effect_priors():
                d = F5.effect_data(tab, "E-IMP", o - 1)
                fit = F5.fit_effect(tab, "LIN-D", "E-IMP", o - 1)
                ens = F5.bootstrap(fit, B_GOLD)
                m3 = dict(cells=d["cells"], seed=fit.seed, x=_l(fit.x), F=float(fit.F), n_rows=int(fit.mdl.nrows), boot_first3=_l(ens[:3]))
            P = F.m3_ensemble(tab, o - 1, (4, 8), B_GOLD)
            m3["ensemble"] = {str(h): dict(q=_l(np.quantile(P[h], (0.1, 0.5, 0.9), axis=0)), mean=_l(P[h].mean(axis=0)),
                                           q_c15=_l(np.quantile(F5.inflate_probs(P[h], 1.5), (0.1, 0.5, 0.9), axis=0)),
                                           first3=_l(P[h][:3])) for h in (4, 8)}
            case["m3"] = m3
        out["cases"].append(case)
    return out


if __name__ == "__main__":
    g = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w") as f:
        json.dump(g, f, separators=(",", ":"), sort_keys=True)
    print(f"wrote {os.path.abspath(OUT)} ({os.path.getsize(OUT) // 1024} KB)")
