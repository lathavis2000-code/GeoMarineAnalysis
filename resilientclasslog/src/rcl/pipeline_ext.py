"""End-to-end analysis of the v3 EXTENDED datasets and the paired comparison against the CSV-only pipeline.

SYNTHETIC research prototype. Layout (written by `synth_ext.generate_all`):
  <data>/core/<dataset>/ai_class_log.csv                 11-column view (existing pipeline, unchanged)
  <data>/<ext_rXX_wYY>/<dataset>/ai_class_log_extended.csv   extended view (new rules)
Results go to <results>/csv_only/<dataset>/ and <results>/<cell>/<dataset>/, plus paired / criteria tables.
Every number is conditional on the ASSUMED teacher reporting model (docs/10_PREREGISTRATION_V3.md).
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
from scipy import stats

from . import baselines, evaluate, evaluate_ext, resilience, viz
from . import arr_ext, resilience_ext as rx, portfolio_ext as px, portfolio_real as pr, resilience_real as rr
from . import pipeline_real
from .ingest_ext import load_extended
from .pipeline import _clean
from .schema import DISCLAIMER
from .synth_ext import GRID, PRIMARY, cell_tag

BASE_NAMES = pipeline_real.BASE_NAMES
CTX_FILE = pipeline_real.CTX_FILE
EXT_FILE = "ai_class_log_extended.csv"


def run_analysis_ext(data_dir, out_dir, use_context=False, n_draws=1000, sens_draws=1000, make_figs=False, seed=0):
    os.makedirs(out_dir, exist_ok=True)
    log, rep, ctx_issues = load_extended(os.path.join(data_dir, EXT_FILE),
                                         os.path.join(data_dir, CTX_FILE) if use_context else None)
    allissues = pd.concat([rep.issues] + ([ctx_issues.assign(source="context")] if ctx_issues is not None else []),
                          ignore_index=True)
    allissues.to_csv(os.path.join(out_dir, "load_report.csv"), index=False)
    meta = json.load(open(os.path.join(data_dir, "meta.json"))) if os.path.exists(os.path.join(data_dir, "meta.json")) else {}
    null = bool(meta.get("null", False))
    pp = pr.PrioParamsReal()

    arr = arr_ext.classify_arr_ext(log, arr_ext.ARRParamsExt(), context=use_context)
    arr.to_csv(os.path.join(out_dir, "arr_classification.csv"), index=False)
    comps = rx.components_ext(log, rr.ResParamsReal(), context=use_context)
    scores = resilience.score(comps)
    comps.assign(resilience=scores.values, top30=comps.classroom_id.isin(resilience.top_set(scores)).values) \
         .to_csv(os.path.join(out_dir, "resilience_scores.csv"), index=False)
    sens, sens_df, freq = resilience.sensitivity(comps, n_draws=sens_draws, seed=seed)
    sens_df.to_csv(os.path.join(out_dir, "sensitivity_variants.csv"), index=False)
    freq.to_csv(os.path.join(out_dir, "top30_frequency.csv"))

    tbl = px.practice_table_ext(log, pp)
    sel = pr.select_portfolio(tbl, "roi", pp.frac, True, pp.min_share)
    repr_ = pr.check_representation(sel, pp.frac, pp.min_share)
    sel.to_csv(os.path.join(out_dir, "practice_portfolio.csv"), index=False)
    sel[sel.bleached].sort_values("uc_shrunk").to_csv(os.path.join(out_dir, "bleached_pd_list.csv"), index=False)
    masks, draws = baselines.all_baselines(sel.drop(columns=["selected", "reason"]), pp, n_draws, seed)
    sh = px.split_half_jaccard_ext(log, pp)

    m = dict(disclaimer=DISCLAIMER, interface="v2-app EXTENDED export (docs/08, docs/09)", use_context=use_context,
             dataset=os.path.basename(os.path.normpath(data_dir)), null=null, seed=meta.get("seed"),
             chip_rate=meta.get("chip_rate"), wrong_rate=meta.get("wrong_rate"),
             load_report=rep.summary(), n_rows=len(log), n_classrooms=int(log.classroom_id.nunique()),
             arr_params=arr_ext.ARRParamsExt().as_dict(), res_params=rr.ResParamsReal().as_dict(),
             prio_params=pp.as_dict(), weights=resilience.DEFAULT_WEIGHTS, sensitivity=sens,
             representation=repr_, split_half_jaccard=sh, n_flagged_bleached=int(tbl.bleached.sum()),
             n_testable=int(tbl.testable.sum()), n_eligible=int(tbl.eligible.sum()),
             arr_counts=arr.arr_labels.value_counts().to_dict())
    pd.DataFrame({n: mk.values for n, mk in masks.items()}).assign(
        purpose=sel.purpose, subject=sel.subject, grade_band=sel.grade_band) \
        .to_csv(os.path.join(out_dir, "baseline_masks.csv"), index=False)
    _evaluate_into(m, data_dir, arr, comps, scores, tbl, masks, draws, pp, null, out_dir)
    if make_figs:
        fd = os.path.join(out_dir, "figures")
        tag = "(SYNTHETIC null, extended)" if null else "(SYNTHETIC, extended)"
        viz.plot_resilience(scores, arr, os.path.join(fd, "resilience_ranking.png"), tag)
    with open(os.path.join(out_dir, "metrics.json"), "w") as f:
        json.dump(_clean(m), f, indent=2)
    return m


def _evaluate_into(m, data_dir, arr, comps, scores, tbl, masks, draws, pp, null, out_dir):
    tc_p, tp_p = (os.path.join(data_dir, f) for f in ("truth_classrooms.csv", "truth_practices.csv"))
    if not (os.path.exists(tc_p) and os.path.exists(tp_p)):
        return
    tc = pd.read_csv(tc_p).rename(columns={"class": "classroom_id"})
    tp = pd.read_csv(tp_p)
    K = pr.CELL_KEYS_V2
    m["arr"] = evaluate.arr_eval(arr, tc)
    m["resilience"] = evaluate.resilience_eval(scores, tc)
    th = tc.set_index("classroom_id").theta
    uadj = comps.set_index("classroom_id").U
    m["resilience"]["spearman_theta_U_adj"] = float(stats.spearmanr(uadj, th.reindex(uadj.index))[0])
    m["resilience"]["spearman_theta_U_raw"] = float(stats.spearmanr(comps.set_index("classroom_id").U_raw, th.reindex(uadj.index))[0])
    m["bleached"] = evaluate.bleached_eval(tbl, tp, K)
    if not null:
        m["portfolio"] = {n: evaluate.portfolio_eval(mk, tbl, tp, pp, K) for n, mk in masks.items()}
        m["random"] = {k: evaluate.random_gain_stats(v, tbl, tp, pp, K) for k, v in draws.items()}
        sp = os.path.join(data_dir, "truth_practices_singleaxis.csv")
        if os.path.exists(sp):                     # diagnostic only: v2's single-axis oracle, no pass/fail
            tps = pd.read_csv(sp)
            m["portfolio_singleaxis_diag"] = {n: evaluate.portfolio_eval(masks[n], tbl, tps, pp, K) for n in ("pipeline",)}
    crit = evaluate.null_criteria(m) if null else evaluate.seed_criteria(m)
    pd.DataFrame(crit).to_csv(os.path.join(out_dir, "criteria_seed.csv"), index=False)
    m["criteria_seed"] = crit


def _datasets(root, only):
    names = []
    for name in sorted(os.listdir(root)):
        if os.path.isdir(os.path.join(root, name)) and (name.startswith("seed_") or name.startswith("null_seed_")):
            if only and not any(name == o or name.endswith(f"_{o}") for o in only):
                continue
            names.append(name)
    return names


def _singleaxis_diag_core(data_dir, out_dir, m, pp):
    """Same single-axis diagnostic for the CSV-only run (reads its saved portfolio and the shared truth)."""
    sp = os.path.join(data_dir, "truth_practices_singleaxis.csv")
    pf = os.path.join(out_dir, "practice_portfolio.csv")
    if "portfolio" in m and os.path.exists(sp) and os.path.exists(pf):
        sel = pd.read_csv(pf)
        m["portfolio_singleaxis_diag"] = {"pipeline": evaluate.portfolio_eval(sel.selected.astype(bool), sel, pd.read_csv(sp), pp, pr.CELL_KEYS_V2)}


def _aggregate(res: dict) -> list:
    structured = {k: v for k, v in res.items() if not v["null"] and "portfolio" in v}
    nulls = {k: v for k, v in res.items() if v["null"] and "arr" in v}
    rows = evaluate.aggregate(structured) if structured else []
    for k, v in nulls.items():
        rows += [dict(r, name=f"[{k}] " + r["name"]) for r in evaluate.null_criteria(v)]
    if structured:
        rows += evaluate.secondary_criteria(structured, None, nulls)
    return rows


def _null_ok(res: dict) -> dict:
    """docs/10 3c: null flag-rate limit (<=0.05 primary / <=0.10 any cell is applied by the caller)."""
    out = {}
    for k, v in res.items():
        if v["null"] and "arr" in v:
            out = dict(rates=v["arr"]["flag_rate"], bleached_frac=v["bleached"]["flagged_frac_cells"],
                       split_half=v["split_half_jaccard"])
    return out


def analyze_extended(data_root, out_root, grid=None, only=None, n_draws=1000, sens_draws=1000, make_figs=False,
                     with_context=False):
    """Run the CSV-only comparator once, then every requested grid cell; write paired/criteria/verdict files."""
    grid = grid or [PRIMARY]
    pp = pr.PrioParamsReal()
    os.makedirs(out_root, exist_ok=True)
    kw = dict(n_draws=n_draws, sens_draws=sens_draws)
    core_root = os.path.join(data_root, "core")
    names = _datasets(core_root, only)
    csv_res = {}
    for n in names:
        d, o = os.path.join(core_root, n), os.path.join(out_root, "csv_only", n)
        csv_res[n] = pipeline_real.run_analysis(d, o, use_context=False, make_figs=False, **kw)
        _singleaxis_diag_core(d, o, csv_res[n], pp)
        json.dump(_clean(csv_res[n]), open(os.path.join(o, "metrics.json"), "w"), indent=2)
    csv_rows = _aggregate(csv_res)
    os.makedirs(os.path.join(out_root, "csv_only"), exist_ok=True)
    pd.DataFrame(csv_rows).to_csv(os.path.join(out_root, "csv_only", "criteria_summary.csv"), index=False)
    summary = dict(disclaimer=DISCLAIMER, primary_cell=cell_tag(*PRIMARY), cells={})
    p1_by_cell = {}
    for rate, wrong in grid:
        tag = cell_tag(rate, wrong)
        res = {}
        for n in names:
            d, o = os.path.join(data_root, tag, n), os.path.join(out_root, tag, n)
            res[n] = run_analysis_ext(d, o, use_context=with_context,
                                      make_figs=make_figs and (rate, wrong) == PRIMARY, **kw)
        rows = _aggregate(res)
        os.makedirs(os.path.join(out_root, tag), exist_ok=True)
        pd.DataFrame(rows).to_csv(os.path.join(out_root, tag, "criteria_summary.csv"), index=False)
        s_ext = {k: v for k, v in res.items() if not v["null"] and "portfolio" in v}
        s_csv = {k: v for k, v in csv_res.items() if not v["null"] and "portfolio" in v}
        paired = evaluate_ext.paired_table(s_ext, s_csv)
        paired.to_csv(os.path.join(out_root, tag, "paired.csv"), index=False)
        nul = _null_ok(res)
        lim = 0.05 if (rate, wrong) == PRIMARY else 0.10
        rates = nul.get("rates", {})
        null_ok = {k: (rates.get(k, 0.0) <= lim) for k in ("avoidance", "resistance", "recovery")}
        null_ok["portfolio"] = nul.get("bleached_frac", 0.0) <= 0.05
        p1 = paired[paired.id == "P1"]
        p1_by_cell[(rate, wrong)] = bool(len(p1) and p1.passed.iloc[0])
        cell = dict(rate=rate, wrong=wrong, paired={r.metric: dict(mean_diff=r.mean_diff, ci95=[r.ci95_lo, r.ci95_hi],
                                                                    n_pos=r.n_seeds_positive, passed=r.passed)
                                                      for r in paired.itertuples()},
                    null=nul, null_limits_ok=null_ok,
                    component_status=evaluate_ext.component_status(paired, rows, null_ok) if len(paired) else {},
                    verdict=evaluate_ext.overall_verdict(paired, rows) if len(paired) else "n/a",
                    criteria_ext={f'{r["criterion"]} {r["name"]}': (r["value"], r["passed"]) for r in rows if not r["name"].startswith("[")})
        summary["cells"][tag] = cell
    summary["csv_only_criteria"] = {f'{r["criterion"]} {r["name"]}': (r["value"], r["passed"]) for r in csv_rows if not r["name"].startswith("[")}
    summary["robustness"] = evaluate_ext.robustness(p1_by_cell) if len(p1_by_cell) > 1 else "n/a (single cell)"
    summary["min_rate_P1_by_wrong"] = evaluate_ext.min_rate_p1(p1_by_cell)
    with open(os.path.join(out_root, "summary.json"), "w") as f:
        json.dump(_clean(summary), f, indent=2, default=str)
    return csv_res, summary
