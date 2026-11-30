"""Truth-based evaluation against planted ground truth and the pre-registered criteria.

Only this module reads truth files. SYNTHETIC data; passing means the pipeline
recovers planted structure, nothing about the real world.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

from .prioritize import PrioParams, CELL_KEYS, select_portfolio
from .resilience import top_set


def _prf(pred, true):
    pred, true = np.asarray(pred, bool), np.asarray(true, bool)
    tp = int((pred & true).sum())
    prec = tp / pred.sum() if pred.sum() else np.nan
    rec = tp / true.sum() if true.sum() else np.nan
    f1 = 2 * prec * rec / (prec + rec) if (prec == prec and rec == rec and prec + rec > 0) else 0.0
    return dict(precision=prec, recall=rec, f1=f1, n_pred=int(pred.sum()), n_true=int(true.sum()))


def arr_eval(arr: pd.DataFrame, truth: pd.DataFrame) -> dict:
    m = arr.merge(truth, on="classroom_id", suffixes=("", "_t"))
    out = {}
    for lab, pcol, tcol in (("avoidance", "is_A", "avoid"), ("resistance", "is_R", "resist"),
                            ("recovery", "is_Rec", "recover")):
        out[lab] = _prf(m[pcol], m[tcol])
    out["macro_f1"] = float(np.mean([out[k]["f1"] for k in ("avoidance", "resistance", "recovery")]))
    pol = m["district_policy"] if "district_policy" in m else m["policy"]   # truth policy when available
    nb = m[pol != "ban"]
    out["avoidance_nonban"] = _prf(nb.is_A, nb.avoid)
    out["flag_rate"] = {k: float(m[c].mean()) for k, c in
                        (("avoidance", "is_A"), ("resistance", "is_R"), ("recovery", "is_Rec"))}
    return out


def resilience_eval(scores: pd.Series, truth: pd.DataFrame, frac: float = 0.30) -> dict:
    th = truth.set_index("classroom_id").theta.reindex(scores.index)
    rho = stats.spearmanr(scores, th)[0]
    a, b = top_set(scores, frac), top_set(th, frac)
    return dict(spearman_theta=float(rho), top30_precision=len(a & b) / max(1, len(a)))


def oracle_table(tbl: pd.DataFrame, tp: pd.DataFrame, keys=None) -> pd.DataFrame:
    keys = keys or CELL_KEYS
    return tbl[keys].merge(tp, on=keys, how="left")


def portfolio_eval(mask: pd.Series, tbl: pd.DataFrame, tp: pd.DataFrame, p: PrioParams | None = None, keys=None) -> dict:
    p = p or PrioParams()
    o = oracle_table(tbl, tp, keys)
    o["eligible"] = ~o.true_bleached
    orc = select_portfolio(o, "true_roi", p.frac, True, p.min_share)
    omask = orc.selected.values
    m = np.asarray(mask, bool)
    om = float(o.true_roi[omask].mean())
    return dict(mean_true_roi=float(o.true_roi[m].mean()),
                oracle_mean_true_roi=om,
                gain_captured=float(o.true_roi[m].mean() / om) if om else np.nan,
                jaccard_oracle=float((m & omask).sum() / max(1, (m | omask).sum())),
                frac_true_bleached=float(o.true_bleached[m].mean()) if m.any() else np.nan,
                n_selected=int(m.sum()))


def random_gain_stats(draws: np.ndarray, tbl, tp, p=None, keys=None) -> dict:
    p = p or PrioParams()
    o = oracle_table(tbl, tp, keys)
    g = np.array([o.true_roi.values[d].mean() for d in draws])
    o2 = o.assign(eligible=~o.true_bleached)
    orc = select_portfolio(o2, "true_roi", p.frac, True, p.min_share)
    denom = float(o2.true_roi[orc.selected.values].mean())
    gg = g / denom if denom else g
    return dict(mean=float(gg.mean()), p95=float(np.percentile(gg, 95)), sd=float(gg.std()))


def bleached_eval(tbl: pd.DataFrame, tp: pd.DataFrame, keys=None) -> dict:
    o = oracle_table(tbl, tp, keys)
    testable = tbl.testable.values
    res = _prf(tbl.bleached.values[testable], o.true_bleached.values[testable])
    res["flagged_frac_cells"] = float(tbl.bleached.mean())
    res["recall_all_true"] = _prf(tbl.bleached.values, o.true_bleached.values)["recall"]
    return res


def seed_criteria(m: dict) -> list:
    """Per-seed pass/fail rows (aggregate criteria use aggregate())."""
    rows = []
    add = lambda cid, name, val, thr, ok: rows.append(dict(criterion=cid, name=name, value=val, threshold=thr, passed=bool(ok)))
    add("C1", "ARR macro F1", m["arr"]["macro_f1"], ">=0.70", m["arr"]["macro_f1"] >= 0.70)
    add("C2", "Spearman(score, theta)", m["resilience"]["spearman_theta"], ">=0.60", m["resilience"]["spearman_theta"] >= 0.60)
    s = m["sensitivity"]
    add("C3", "weight-sensitivity Spearman median", s["spearman_median"], ">=0.90", s["spearman_median"] >= 0.90)
    add("C3", "weight-sensitivity top30 Jaccard median", s["jaccard_median"], ">=0.70", s["jaccard_median"] >= 0.70)
    pf = m["portfolio"]["pipeline"]
    add("C4", "representation satisfied", m["representation"]["satisfied"], "True", m["representation"]["satisfied"])
    add("C4", "gain captured", pf["gain_captured"], ">=0.60", pf["gain_captured"] >= 0.60)
    add("C4", "gain > naive time-only", pf["gain_captured"] - m["portfolio"]["naive_time_only"]["gain_captured"], ">0", pf["gain_captured"] > m["portfolio"]["naive_time_only"]["gain_captured"])
    add("C4", "gain > random p95", pf["gain_captured"] - m["random"]["random_pool"]["p95"], ">0", pf["gain_captured"] > m["random"]["random_pool"]["p95"])
    add("C4", "frac truly bleached in portfolio", pf["frac_true_bleached"], "<=0.05", pf["frac_true_bleached"] <= 0.05)
    b = m["bleached"]
    add("C5", "bleached precision", b["precision"], ">=0.60", b["precision"] >= 0.60)
    add("C5", "bleached recall", b["recall"], ">=0.60", b["recall"] >= 0.60)
    return rows


def null_criteria(m: dict) -> list:
    rows = []
    add = lambda name, val, thr, ok: rows.append(dict(criterion="C6", name=name, value=val, threshold=thr, passed=bool(ok)))
    for k, v in m["arr"]["flag_rate"].items():
        add(f"null ARR flag rate {k}", v, "<=0.10", v <= 0.10)
    add("null flagged bleached frac", m["bleached"]["flagged_frac_cells"], "<=0.05", m["bleached"]["flagged_frac_cells"] <= 0.05)
    add("null split-half Jaccard", m["split_half_jaccard"], "<=0.30", m["split_half_jaccard"] <= 0.30)
    return rows


def aggregate(per_seed: dict) -> list:
    """per_seed: {dataset_name: metrics} for structured seeds. Returns criteria rows."""
    ms = list(per_seed.values())
    f = lambda fn: float(np.mean([fn(m) for m in ms]))
    rows = []
    add = lambda cid, name, val, thr, ok: rows.append(dict(criterion=cid, name=name, value=val, threshold=thr, passed=bool(ok)))
    mf1 = f(lambda m: m["arr"]["macro_f1"])
    add("C1", "mean ARR macro F1", mf1, ">=0.70", mf1 >= 0.70)
    for lab in ("avoidance", "resistance", "recovery"):
        v = f(lambda m: m["arr"][lab]["f1"])
        add("C1", f"mean F1 {lab}", v, ">=0.60", v >= 0.60)
    rhos = [m["resilience"]["spearman_theta"] for m in ms]
    add("C2", "min Spearman(score, theta)", float(min(rhos)), ">=0.60", min(rhos) >= 0.60)
    v = f(lambda m: m["resilience"]["top30_precision"])
    add("C2", "mean top30 precision", v, ">=0.50", v >= 0.50)
    v = float(np.median([m["sensitivity"]["spearman_median"] for m in ms]))
    add("C3", "median Dirichlet Spearman", v, ">=0.90", v >= 0.90)
    v = float(np.median([m["sensitivity"]["jaccard_median"] for m in ms]))
    add("C3", "median Dirichlet top30 Jaccard", v, ">=0.70", v >= 0.70)
    add("C4", "representation satisfied all seeds", all(m["representation"]["satisfied"] for m in ms), "True",
        all(m["representation"]["satisfied"] for m in ms))
    g = [m["portfolio"]["pipeline"]["gain_captured"] for m in ms]
    add("C4", "min gain captured", float(min(g)), ">=0.60", min(g) >= 0.60)
    n_beat = sum(m["portfolio"]["pipeline"]["gain_captured"] > m["portfolio"]["naive_time_only"]["gain_captured"] for m in ms)
    add("C4", "seeds beating naive time-only", n_beat, f">={max(1, int(np.ceil(0.8 * len(ms))))}", n_beat >= int(np.ceil(0.8 * len(ms))))
    n_r = sum(m["portfolio"]["pipeline"]["gain_captured"] > m["random"]["random_pool"]["p95"] for m in ms)
    add("C4", "seeds above random p95", n_r, f"={len(ms)}", n_r == len(ms))
    v = f(lambda m: m["portfolio"]["pipeline"]["jaccard_oracle"])
    add("C4", "mean Jaccard with oracle", v, ">=0.50", v >= 0.50)
    v = f(lambda m: m["portfolio"]["pipeline"]["frac_true_bleached"])
    add("C4", "mean frac truly bleached in portfolio", v, "<=0.05", v <= 0.05)
    for k in ("precision", "recall"):
        v = f(lambda m: m["bleached"][k])
        add("C5", f"mean bleached {k}", v, ">=0.60", v >= 0.60)
    v = f(lambda m: m["split_half_jaccard"])
    add("C6", "structured split-half Jaccard", v, ">=0.40", v >= 0.40)
    return rows


# ---------------------------------------------------------------------------------------------
# SECONDARY criteria (v2, added AFTER the original C1-C7 failed; labelled S1-S4; never replace C1-C7).
# Defined in docs/05c_PREREGISTRATION_V2.md before the fresh seeds were generated.
# ---------------------------------------------------------------------------------------------
def secondary_criteria(per_seed: dict, per_seed_ctx: dict | None, nulls: dict) -> list:
    """per_seed / per_seed_ctx: {dataset: metrics} (structured; CSV-only and with-context runs)."""
    rows = []
    add = lambda cid, name, val, thr, ok: rows.append(dict(criterion=cid, name=name, value=val, threshold=thr, passed=bool(ok)))
    ms = list(per_seed.values())
    # S1: like-for-like portfolio comparison (constrained vs constrained)
    n_beat = sum(m["portfolio"]["pipeline"]["gain_captured"] >= m["portfolio"]["time_only_constrained"]["gain_captured"] for m in ms)
    need = int(np.ceil(0.8 * len(ms)))
    add("S1", "seeds with pipeline >= time_only_constrained (SECONDARY)", n_beat, f">={need}", n_beat >= need)
    # S2: adjusted-U tracks the latent factor
    rho = [m["resilience"]["spearman_theta_U_adj"] for m in ms]
    add("S2", "mean Spearman(U_adj, theta) (SECONDARY)", float(np.mean(rho)), ">=0.60", np.mean(rho) >= 0.60)
    add("S2", "min Spearman(U_adj, theta) (SECONDARY)", float(np.min(rho)), ">=0.50", np.min(rho) >= 0.50)
    # S3: optional context file adds value to U_adj
    if per_seed_ctx:
        d = np.mean([c["resilience"]["spearman_theta_U_adj"] - m["resilience"]["spearman_theta_U_adj"]
                     for m, c in zip(ms, per_seed_ctx.values())])
        add("S3", "mean gain in Spearman(U_adj, theta) from context file (SECONDARY)", float(d), ">=0.02", d >= 0.02)
    # S4: stricter null control for the exact-test ARR labels
    for k, m in nulls.items():
        mx = max(m["arr"]["flag_rate"].values())
        add("S4", f"[{k}] max null ARR flag rate (SECONDARY)", mx, "<=0.05", mx <= 0.05)
    return rows
