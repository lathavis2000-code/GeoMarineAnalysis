"""Generate data for, and run, the v4 portfolio evaluation (docs/11_PREREGISTRATION_V4.md). SYNTHETIC prototype.

Layout: <root>/ext_r50_w10/<seed_N | null_seed_N>/ (primary extended view + truth files, written by
`synth_ext.write_world`; the portfolio reads no chip, so one reporting cell is enough).
Evaluation seeds 5101-5105 / 5199 are refused unless `final=True` (CLI `--final`), so the registered evaluation
cannot be triggered by accident; development seeds are 9201-9203 / 9299.
"""
from __future__ import annotations

import json
import os
import time

import numpy as np
import pandas as pd

from . import baselines, portfolio_ext as px
from . import evaluate_v4 as ev
from .ingest_ext import load_extended
from .pipeline import _clean
from .portfolio_real import PrioParamsReal, CELL_KEYS_V2 as KEYS, select_portfolio
from .portfolio_v4 import V4Fit, V4Params, strata_report, DISCLAIMER
from .synth_ext import PRIMARY, cell_tag, generate_world, write_world

DEV_SEEDS = [9201, 9202, 9203]
DEV_NULL = 9299
EVAL_SEEDS = [5101, 5102, 5103, 5104, 5105]
EVAL_NULL = 5199
FINAL = set(EVAL_SEEDS) | {EVAL_NULL}
CELL = cell_tag(*PRIMARY)
EXT_FILE = "ai_class_log_extended.csv"


def generate_v4(root, seeds, null_seed=None, n_classrooms=144, weeks=36):
    os.makedirs(root, exist_ok=True)
    for s in seeds:
        write_world(root, generate_world(s, False, n_classrooms, weeks), grid=[PRIMARY], write_core=False)
    if null_seed is not None and null_seed >= 0:
        write_world(root, generate_world(null_seed, True, n_classrooms, weeks), grid=[PRIMARY], write_core=False)
    with open(os.path.join(root, "README.txt"), "w") as f:
        f.write(DISCLAIMER + "\nSYNTHETIC v4 data (docs/11_PREREGISTRATION_V4.md): primary extended view, "
                "generator synth_ext unchanged. Deterministic; regenerate with `generate --portfolio-v4`.\n")


def _datasets(root, only=None):
    d = os.path.join(root, CELL)
    names = [n for n in sorted(os.listdir(d)) if n.startswith("seed_") or n.startswith("null_seed_")]
    if only:
        names = [n for n in names if any(n == o or n.endswith(f"_{o}") for o in only)]
    return d, names


def _seed_of(name):
    return int(name.split("_")[-1])


def run_dataset(data_dir, out_dir, params: V4Params | None = None, n_splits=6, n_random=200, truth=True):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    P = params or V4Params()
    pp = PrioParamsReal()
    meta = json.load(open(os.path.join(data_dir, "meta.json"))) if os.path.exists(os.path.join(data_dir, "meta.json")) else {}
    null = bool(meta.get("null", False))
    log, rep, _ = load_extended(os.path.join(data_dir, EXT_FILE))
    fit = V4Fit(log, P, pp)
    res = fit.run()
    t = res["table"]
    t.to_csv(os.path.join(out_dir, "portfolio_v4.csv"), index=False)
    t[t.watch | t.bleached].to_csv(os.path.join(out_dir, "watch_and_bleached_pd_list.csv"), index=False)
    sr = strata_report(t, P.frac)
    sr.to_csv(os.path.join(out_dir, "strata_report.csv"), index=False)
    t3 = px.practice_table_ext(log, pp)
    v3 = select_portfolio(t3, "roi", pp.frac, True, pp.min_share).selected.values
    K = int(np.ceil(pp.frac * len(t3) - 1e-9))
    raw = t3.time_mean.where(t3.n_ai > 0)
    naive = np.zeros(len(t3), bool)
    naive[np.argsort(-raw.fillna(-1e9).values, kind="stable")[:K]] = True
    m = dict(disclaimer=DISCLAIMER, dataset=os.path.basename(os.path.normpath(data_dir)), null=null, seed=meta.get("seed"),
             params=P.as_dict(), n_rows=len(log), n_classrooms=len(fit.classes),
             axis_gates={f"{k[0]}_{k[1]}": v for k, v in res["axis"].items()},
             null_q95=res["null_q"], n_selected=int(t.selected.sum()), v4_selected_frac=float(t.selected.mean()),
             filled_share=float(t.selected.sum() / K), n_strata_not_enough_evidence=int(sr.not_enough_evidence.sum()),
             n_watch=int(t.watch.sum()), n_bleached=int(t.bleached.sum()), n_beats_null=int(t.beats_null.sum()),
             status_counts=t.status.value_counts().to_dict(), bonus_strata=t.attrs.get("bonus_strata"),
             v3_n_selected=int(v3.sum()), naive_n_selected=int(naive.sum()))
    tp_path = os.path.join(data_dir, "truth_practices.csv")
    o = None
    if truth and os.path.exists(tp_path) and not null:
        o, glob, strat = ev.oracles(res["cells"], pd.read_csv(tp_path), pp)
        m["oracle_n_selected"] = int(glob.sum())
        m["v4"] = ev.portfolio_metrics(t.selected.values, o, glob, strat)
        m["v3"] = ev.portfolio_metrics(v3, o, glob, strat)
        m["naive"] = ev.portfolio_metrics(naive, o, glob, strat)
        m["random"] = ev.random_stats(t3, o, glob, strat, pp, n_random, P.seed)
        m["oracle_cells_wrongly_excluded_by_watch"] = int((glob & t.watch.values).sum())
        m["oracle_cells_not_enough_evidence"] = int((glob & (t.status == "not_enough_evidence").values).sum())
        base = {"t_time": P.w_time, "s_time": P.w_time, "s_und": P.w_und, "t_und": P.w_und}
        var = {}
        for name, kw in dict(kappa0=dict(kappa=0.0), kappa1=dict(kappa=1.0), no_perm_gate=dict(perm_gate=False),
                             gamma0=dict(gamma=0.0), flex=dict(flex=True)).items():
            var[name] = ev.portfolio_metrics(fit.select(res, **kw).selected.values, o, glob, strat)
        for name, (wt, wu) in {"blend_70_30": (0.7, 0.3), "blend_30_70": (0.3, 0.7)}.items():
            w = {k: (res["axis"][k]["weight"] / (P.w_time if k[1] == "time" else P.w_und)) * (wt if k[1] == "time" else wu) for k in res["axis"]}
            var[name] = ev.portfolio_metrics(fit.select(res, weights=w).selected.values, o, glob, strat)
        m["variants"] = var
    m["blocked"] = ev.blocked_validation(fit, log, pp, n_splits=n_splits, seed=P.seed, o=o)
    m["seconds"] = float(time.time() - t0)
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(_clean(m), f, indent=2)
    return m


def analyze_v4(data_root, out_root, only=None, params: V4Params | None = None, final=False, n_splits=6, n_random=200):
    d, names = _datasets(data_root, only)
    bad = [n for n in names if _seed_of(n) in FINAL]
    if bad and not final:
        raise PermissionError(f"{bad} are the registered v4 EVALUATION seeds (docs/11); run them once, deliberately, with final=True / --final")
    res = {}
    for n in names:
        res[n] = run_dataset(os.path.join(d, n), os.path.join(out_root, n), params, n_splits, n_random)
    structured = {k: v for k, v in res.items() if not v["null"] and "v4" in v}
    nulls = [v for v in res.values() if v["null"]]
    summary = dict(disclaimer=DISCLAIMER, datasets=names, params=(params or V4Params()).as_dict(), final_run=bool(final))
    if structured:
        paired, verdict = ev.paired_and_verdict(structured, nulls[0] if nulls else None)
        paired.to_csv(os.path.join(out_root, "paired.csv"), index=False)
        summary["paired"] = paired.to_dict("records")
        summary["verdict"] = verdict
        summary["per_seed"] = {k: dict(v4=v["v4"], v3=v["v3"], naive=v["naive"], random=v["random"], blocked=v["blocked"],
                                       variants=v.get("variants"), n_selected=v["n_selected"], filled_share=v["filled_share"],
                                       axis_gates=v["axis_gates"], strata_nee=v["n_strata_not_enough_evidence"]) for k, v in structured.items()}
    if nulls:
        summary["null"] = dict(dataset=nulls[0]["dataset"], v4_selected_frac=nulls[0]["v4_selected_frac"],
                               n_selected=nulls[0]["n_selected"], blocked=nulls[0]["blocked"],
                               axis_gates=nulls[0]["axis_gates"], n_watch=nulls[0]["n_watch"])
    os.makedirs(out_root, exist_ok=True)
    with open(os.path.join(out_root, "summary.json"), "w") as f:
        json.dump(_clean(summary), f, indent=2, default=str)
    return res, summary
