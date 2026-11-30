"""End-to-end analysis of one dataset directory. SYNTHETIC data research prototype."""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd

from . import baselines, evaluate, prioritize, resilience, viz
from .arr import ARRParams, classify_arr
from .schema import DISCLAIMER

BASE_NAMES = ["pipeline", "pipeline_unconstrained", "naive_time_only", "time_only_constrained",
              "understanding_only"]


def _clean(o):
    if isinstance(o, dict):
        return {str(k): _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        return None if np.isnan(o) else float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    return o


def run_analysis(data_dir, out_dir, n_draws=1000, sens_draws=1000, make_figs=True, seed=0):
    os.makedirs(out_dir, exist_ok=True)
    logs = pd.read_csv(os.path.join(data_dir, "ai_class_log.csv"))
    meta = {}
    if os.path.exists(os.path.join(data_dir, "meta.json")):
        meta = json.load(open(os.path.join(data_dir, "meta.json")))
    null = bool(meta.get("null", False))
    pp = prioritize.PrioParams()

    arr = classify_arr(logs, ARRParams())
    arr.to_csv(os.path.join(out_dir, "arr_classification.csv"), index=False)

    comps = resilience.components(logs)
    scores = resilience.score(comps)
    comps.assign(resilience=scores.values, top30=comps.classroom_id.isin(resilience.top_set(scores)).values) \
         .to_csv(os.path.join(out_dir, "resilience_scores.csv"), index=False)
    sens, sens_df, freq = resilience.sensitivity(comps, n_draws=sens_draws, seed=seed)
    sens_df.to_csv(os.path.join(out_dir, "sensitivity_variants.csv"), index=False)
    freq.to_csv(os.path.join(out_dir, "top30_frequency.csv"))
    hl = resilience.halflife_sensitivity(logs)
    hl.to_csv(os.path.join(out_dir, "sensitivity_halflife.csv"), index=False)

    tbl = prioritize.practice_table(logs, pp)
    sel = prioritize.select_portfolio(tbl, "roi", pp.frac, True, pp.min_share)
    rep = prioritize.check_representation(sel, pp.frac, pp.min_share)
    sel.to_csv(os.path.join(out_dir, "practice_portfolio.csv"), index=False)
    sel[sel.bleached].sort_values("uc_shrunk").to_csv(os.path.join(out_dir, "bleached_pd_list.csv"), index=False)

    masks, draws = baselines.all_baselines(sel.drop(columns=["selected", "reason"]), pp, n_draws, seed)
    sh = prioritize.split_half_jaccard(logs, pp)

    m = dict(disclaimer=DISCLAIMER, dataset=os.path.basename(os.path.normpath(data_dir)), null=null,
             seed=meta.get("seed"), n_rows=len(logs), n_classrooms=int(logs.classroom_id.nunique()),
             arr_params=ARRParams().as_dict(), res_params=resilience.ResParams().as_dict(),
             prio_params=pp.as_dict(), weights=resilience.DEFAULT_WEIGHTS,
             sensitivity=sens, representation=rep, split_half_jaccard=sh,
             n_flagged_bleached=int(tbl.bleached.sum()), n_testable=int(tbl.testable.sum()),
             n_eligible=int(tbl.eligible.sum()),
             arr_counts=arr.arr_labels.value_counts().to_dict())
    # truth-free portfolio summaries
    m["portfolio_est"] = {n: dict(mean_uc=float(sel.uc_mean[mk.values].mean()),
                                  mean_time=float(sel.time_mean[mk.values].mean()),
                                  n=int(mk.sum()), n_flagged_bleached=int(sel.bleached[mk.values].sum()))
                          for n, mk in masks.items()}
    pd.DataFrame({n: mk.values for n, mk in masks.items()}).assign(
        task_type=sel.task_type, subject=sel.subject, grade_band=sel.grade_band) \
        .to_csv(os.path.join(out_dir, "baseline_masks.csv"), index=False)

    tc_path, tp_path = (os.path.join(data_dir, f) for f in ("truth_classrooms.csv", "truth_practices.csv"))
    gains, rnd_pool = {}, None
    if os.path.exists(tc_path) and os.path.exists(tp_path):
        tc, tp = pd.read_csv(tc_path), pd.read_csv(tp_path)
        m["arr"] = evaluate.arr_eval(arr, tc)
        m["resilience"] = evaluate.resilience_eval(scores, tc)
        m["bleached"] = evaluate.bleached_eval(tbl, tp)
        if not null:
            m["portfolio"] = {n: evaluate.portfolio_eval(mk, tbl, tp, pp) for n, mk in masks.items()}
            m["random"] = {k: evaluate.random_gain_stats(v, tbl, tp, pp) for k, v in draws.items()}
            gains = {n: m["portfolio"][n]["gain_captured"] for n in BASE_NAMES}
            rnd_pool = m["random"]["random_pool"]
        crit = evaluate.null_criteria(m) if null else evaluate.seed_criteria(m)
        pd.DataFrame(crit).to_csv(os.path.join(out_dir, "criteria_seed.csv"), index=False)
        m["criteria_seed"] = crit

    if make_figs:
        fd = os.path.join(out_dir, "figures")
        tag = "(SYNTHETIC null)" if null else "(SYNTHETIC)"
        viz.plot_resilience(scores, arr, os.path.join(fd, "resilience_ranking.png"), tag)
        viz.plot_sensitivity(sens_df, freq, os.path.join(fd, "sensitivity.png"))
        viz.plot_quadrant(sel, os.path.join(fd, "quadrant_bleached.png"))
        viz.plot_portfolio_heatmap(sel, os.path.join(fd, "portfolio_heatmap.png"))
        if gains:
            viz.plot_baselines(gains, rnd_pool, os.path.join(fd, "baselines.png"))
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(_clean(m), f, indent=2)
    return m


def analyze_all(data_root, out_root, only=None, **kw):
    """Analyze every dataset dir under data_root; write aggregate criteria."""
    results = {}
    for name in sorted(os.listdir(data_root)):
        d = os.path.join(data_root, name)
        if not os.path.exists(os.path.join(d, "ai_class_log.csv")):
            continue
        if only and not any(name == o or name.endswith(f"_{o}") for o in only):
            continue
        results[name] = run_analysis(d, os.path.join(out_root, name), **kw)
    structured = {k: v for k, v in results.items() if not v["null"] and "portfolio" in v}
    rows = evaluate.aggregate(structured) if structured else []
    for k, v in results.items():
        if v["null"] and "arr" in v:
            rows += [dict(r, name=f"[{k}] " + r["name"]) for r in evaluate.null_criteria(v)]
    os.makedirs(out_root, exist_ok=True)
    pd.DataFrame(rows).to_csv(os.path.join(out_root, "criteria_summary.csv"), index=False)
    with open(os.path.join(out_root, "criteria_summary.json"), "w") as f:
        json.dump(_clean(dict(disclaimer=DISCLAIMER, criteria=rows, datasets=list(results))), f, indent=2)
    return results, rows
