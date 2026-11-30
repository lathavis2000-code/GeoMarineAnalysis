"""End-to-end analysis of one dataset directory that holds a REAL-format AI Class Log (v2).

SYNTHETIC data research prototype. Input contract: `ai_class_log.csv` with the exact app header;
optional `ai_class_log_context_PROPOSED.csv` (used only when use_context=True).
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
from scipy import stats

from . import baselines, evaluate, resilience, viz
from . import arr_real, resilience_real as rr, portfolio_real as pr
from .ingest import join_context, read_ai_class_log, read_context
from .pipeline import _clean
from .schema import DISCLAIMER

BASE_NAMES = ["pipeline", "pipeline_unconstrained", "naive_time_only", "time_only_constrained",
              "understanding_only"]
CTX_FILE = "ai_class_log_context_PROPOSED.csv"


def load_dataset(data_dir, use_context=False):
    log, rep = read_ai_class_log(os.path.join(data_dir, "ai_class_log.csv"))
    ctx_issues = None
    if use_context:
        ctx, ctx_issues = read_context(os.path.join(data_dir, CTX_FILE), log)
        log = join_context(log, ctx)
    return log, rep, ctx_issues


def run_analysis(data_dir, out_dir, use_context=False, n_draws=1000, sens_draws=1000,
                 make_figs=True, seed=0):
    os.makedirs(out_dir, exist_ok=True)
    log, rep, ctx_issues = load_dataset(data_dir, use_context)
    allissues = pd.concat([rep.issues] + ([ctx_issues.assign(source="context")] if ctx_issues is not None else []),
                          ignore_index=True)
    allissues.to_csv(os.path.join(out_dir, "load_report.csv"), index=False)
    meta = {}
    if os.path.exists(os.path.join(data_dir, "meta.json")):
        meta = json.load(open(os.path.join(data_dir, "meta.json")))
    null = bool(meta.get("null", False))
    pp = pr.PrioParamsReal()

    arr = arr_real.classify_arr(log, arr_real.ARRParamsReal(), context=use_context)
    arr.to_csv(os.path.join(out_dir, "arr_classification.csv"), index=False)
    comps = rr.components(log, context=use_context)
    scores = resilience.score(comps)
    comps.assign(resilience=scores.values, top30=comps.classroom_id.isin(resilience.top_set(scores)).values) \
         .to_csv(os.path.join(out_dir, "resilience_scores.csv"), index=False)
    sens, sens_df, freq = resilience.sensitivity(comps, n_draws=sens_draws, seed=seed)
    sens_df.to_csv(os.path.join(out_dir, "sensitivity_variants.csv"), index=False)
    freq.to_csv(os.path.join(out_dir, "top30_frequency.csv"))
    rr.window_sensitivity(log, context=use_context).to_csv(os.path.join(out_dir, "sensitivity_window.csv"), index=False)

    tbl = pr.practice_table(log, pp)
    sel = pr.select_portfolio(tbl, "roi", pp.frac, True, pp.min_share)
    repr_ = pr.check_representation(sel, pp.frac, pp.min_share)
    sel.to_csv(os.path.join(out_dir, "practice_portfolio.csv"), index=False)
    sel[sel.bleached].sort_values("uc_shrunk").to_csv(os.path.join(out_dir, "bleached_pd_list.csv"), index=False)
    masks, draws = baselines.all_baselines(sel.drop(columns=["selected", "reason"]), pp, n_draws, seed)
    sh = pr.split_half_jaccard(log, pp)

    m = dict(disclaimer=DISCLAIMER, interface="real AI Class Log CSV (docs/00b)", use_context=use_context,
             dataset=os.path.basename(os.path.normpath(data_dir)), null=null, seed=meta.get("seed"),
             load_report=rep.summary(), n_rows=len(log), n_classrooms=int(log.classroom_id.nunique()),
             arr_params=arr_real.ARRParamsReal().as_dict(), res_params=rr.ResParamsReal().as_dict(),
             prio_params=pp.as_dict(), weights=resilience.DEFAULT_WEIGHTS, sensitivity=sens,
             representation=repr_, split_half_jaccard=sh, n_flagged_bleached=int(tbl.bleached.sum()),
             n_testable=int(tbl.testable.sum()), n_eligible=int(tbl.eligible.sum()),
             arr_counts=arr.arr_labels.value_counts().to_dict())
    pd.DataFrame({n: mk.values for n, mk in masks.items()}).assign(
        purpose=sel.purpose, subject=sel.subject, grade_band=sel.grade_band) \
        .to_csv(os.path.join(out_dir, "baseline_masks.csv"), index=False)

    tc_p, tp_p = (os.path.join(data_dir, f) for f in ("truth_classrooms.csv", "truth_practices.csv"))
    gains, rnd_pool = {}, None
    if os.path.exists(tc_p) and os.path.exists(tp_p):
        tc = pd.read_csv(tc_p).rename(columns={"class": "classroom_id"})
        tp = pd.read_csv(tp_p)
        K = pr.CELL_KEYS_V2
        m["arr"] = evaluate.arr_eval(arr, tc)
        m["resilience"] = evaluate.resilience_eval(scores, tc)
        uadj = comps.set_index("classroom_id").U
        m["resilience"]["spearman_theta_U_adj"] = float(stats.spearmanr(uadj, tc.set_index("classroom_id").theta.reindex(uadj.index))[0])
        m["resilience"]["spearman_theta_U_raw"] = float(stats.spearmanr(comps.set_index("classroom_id").U_raw, tc.set_index("classroom_id").theta.reindex(uadj.index))[0])
        m["bleached"] = evaluate.bleached_eval(tbl, tp, K)
        if not null:
            m["portfolio"] = {n: evaluate.portfolio_eval(mk, tbl, tp, pp, K) for n, mk in masks.items()}
            m["random"] = {k: evaluate.random_gain_stats(v, tbl, tp, pp, K) for k, v in draws.items()}
            gains = {n: m["portfolio"][n]["gain_captured"] for n in BASE_NAMES}
            rnd_pool = m["random"]["random_pool"]
        crit = evaluate.null_criteria(m) if null else evaluate.seed_criteria(m)   # ORIGINAL C1-C6 definitions
        pd.DataFrame(crit).to_csv(os.path.join(out_dir, "criteria_seed.csv"), index=False)
        m["criteria_seed"] = crit
    if make_figs:
        fd = os.path.join(out_dir, "figures")
        tag = "(SYNTHETIC null)" if null else "(SYNTHETIC)"
        viz.plot_resilience(scores, arr, os.path.join(fd, "resilience_ranking.png"), tag)
        viz.plot_sensitivity(sens_df, freq, os.path.join(fd, "sensitivity.png"))
        if gains:
            viz.plot_baselines(gains, rnd_pool, os.path.join(fd, "baselines.png"))
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(_clean(m), f, indent=2)
    return m


def analyze_all(data_root, out_root, only=None, with_context_run=True, **kw):
    """Primary run = CSV only (real interface). Secondary run = with the optional context file.
    Writes results_root/{csv_only,with_context}/<dataset>/ and criteria_summary.* in each."""
    modes = [("csv_only", False)] + ([("with_context", True)] if with_context_run else [])
    out = {}
    for mode, use_ctx in modes:
        res = {}
        for name in sorted(os.listdir(data_root)):
            d = os.path.join(data_root, name)
            if not os.path.exists(os.path.join(d, "ai_class_log.csv")):
                continue
            if only and not any(name == o or name.endswith(f"_{o}") for o in only):
                continue
            res[name] = run_analysis(d, os.path.join(out_root, mode, name), use_context=use_ctx, **kw)
        out[mode] = res
    rows_by_mode = {}
    for mode, res in out.items():
        structured = {k: v for k, v in res.items() if not v["null"] and "portfolio" in v}
        nulls = {k: v for k, v in res.items() if v["null"] and "arr" in v}
        rows = evaluate.aggregate(structured) if structured else []        # ORIGINAL C1-C6 aggregate
        for k, v in nulls.items():
            rows += [dict(r, name=f"[{k}] " + r["name"]) for r in evaluate.null_criteria(v)]
        if mode == "csv_only" and structured:
            ctxres = {k: v for k, v in out.get("with_context", {}).items() if k in structured}
            rows += evaluate.secondary_criteria(structured, ctxres or None, nulls)
        rows_by_mode[mode] = rows
        os.makedirs(os.path.join(out_root, mode), exist_ok=True)
        pd.DataFrame(rows).to_csv(os.path.join(out_root, mode, "criteria_summary.csv"), index=False)
        with open(os.path.join(out_root, mode, "criteria_summary.json"), "w") as f:
            json.dump(_clean(dict(disclaimer=DISCLAIMER, mode=mode, criteria=rows, datasets=list(res))), f, indent=2)
    return out, rows_by_mode
