"""Paired comparison (extended minus CSV-only) and drop/verdict rules of docs/10_PREREGISTRATION_V3.md.

Reads only metrics dicts produced by the pipelines. Original C1-C7 live in `evaluate.py` (unchanged).
SYNTHETIC prototype; conditional on the ASSUMED reporting model.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats

# (name, getter, pre-registered id, minimum mean difference)  -- thresholds fixed in docs/10 section 3b
PAIRED = [
    ("macro_f1", lambda m: m["arr"]["macro_f1"], "P1", 0.10),
    ("spearman_theta", lambda m: m["resilience"]["spearman_theta"], "P2", 0.05),
    ("jaccard_oracle", lambda m: m["portfolio"]["pipeline"]["jaccard_oracle"], "P3", 0.03),
    ("f1_avoidance", lambda m: m["arr"]["avoidance"]["f1"], "", None),
    ("f1_resistance", lambda m: m["arr"]["resistance"]["f1"], "", None),
    ("f1_recovery", lambda m: m["arr"]["recovery"]["f1"], "", None),
    ("spearman_U_adj", lambda m: m["resilience"]["spearman_theta_U_adj"], "", None),
    ("gain_captured", lambda m: m["portfolio"]["pipeline"]["gain_captured"], "", None),
    ("bleached_precision", lambda m: m["bleached"]["precision"], "", None),
    ("bleached_recall", lambda m: m["bleached"]["recall"], "", None),
]


def _ci(d):
    d = np.asarray(d, float)
    n = len(d)
    mean = float(d.mean())
    if n < 2:
        return mean, float("nan"), float("nan"), float("nan")
    sd = float(d.std(ddof=1))
    h = float(stats.t.ppf(0.975, n - 1) * sd / np.sqrt(n))
    return mean, sd, mean - h, mean + h


def paired_table(ext: dict, csv: dict) -> pd.DataFrame:
    """ext, csv: {dataset name: metrics} for structured seeds. Rows: one per metric."""
    names = sorted(set(ext) & set(csv))
    rows = []
    for name, get, pid, thr in PAIRED:
        e = np.array([get(ext[k]) for k in names], float)
        c = np.array([get(csv[k]) for k in names], float)
        d = e - c
        ok = ~np.isnan(d)
        if not ok.any():
            continue
        mean, sd, lo, hi = _ci(d[ok])
        row = dict(id=pid, metric=name, n_seeds=int(ok.sum()), mean_ext=float(np.nanmean(e)), mean_csv=float(np.nanmean(c)),
                   mean_diff=mean, sd=sd, ci95_lo=lo, ci95_hi=hi, n_seeds_positive=int((d[ok] > 0).sum()),
                   per_seed_diff=";".join(f"{k.split('_')[-1]}:{x:+.3f}" for k, x in zip(names, d)),
                   threshold_mean=thr)
        row["passed"] = bool(pid and mean >= thr and lo > 0) if pid else None
        rows.append(row)
    return pd.DataFrame(rows)


def _row(crit, name_part):
    for r in crit:
        if name_part in r["name"] and not r["name"].startswith("["):
            return r
    return None


def component_status(paired: pd.DataFrame, ext_crit: list, null_ok: dict) -> dict:
    """DROP / KEEP-EXPERIMENTAL / ADOPT-CONDITIONAL per component (docs/10 section 5)."""
    def better(metric):
        r = paired[paired.metric == metric]
        return bool(len(r) and r.mean_diff.iloc[0] > 0 and r.ci95_lo.iloc[0] > 0)
    f1 = {lab: _row(ext_crit, f"mean F1 {lab}") for lab in ("avoidance", "resistance", "recovery")}
    spec = {
        "avoidance": (better("f1_avoidance"), null_ok.get("avoidance", True), f1["avoidance"] and f1["avoidance"]["passed"]),
        "resistance": (better("f1_resistance"), null_ok.get("resistance", True), f1["resistance"] and f1["resistance"]["passed"]),
        "recovery": (better("f1_recovery"), null_ok.get("recovery", True), f1["recovery"] and f1["recovery"]["passed"]),
        "resilience_score": (better("spearman_theta"), True, (_row(ext_crit, "min Spearman") or {}).get("passed", False)),
        "portfolio_roi": (better("jaccard_oracle"), null_ok.get("portfolio", True), (_row(ext_crit, "mean Jaccard with oracle") or {}).get("passed", False)),
    }
    out = {}
    for comp, (gain, nul, thr) in spec.items():
        out[comp] = "DROP" if (not gain or not nul) else ("ADOPT-CONDITIONAL" if thr else "KEEP-EXPERIMENTAL")
    return out


def overall_verdict(paired: pd.DataFrame, ext_crit: list) -> str:
    p = paired[paired.id != ""].set_index("id").passed
    n_pass = int(sum(bool(v) for v in p.values))
    macro = paired[paired.metric == "macro_f1"]
    worse = bool(len(macro) and macro.mean_diff.iloc[0] < 0)
    crit = {k: (_row(ext_crit, nm) or {}).get("passed", False)
            for k, nm in (("C1", "mean ARR macro F1"), ("C2", "min Spearman"), ("C4", "mean Jaccard with oracle"))}
    if n_pass == 3 and all(crit.values()):
        return "V-A target reached (conditional on the assumed reporting model)"
    if n_pass == 3:
        return "V-B improves, below original target (" + ",".join(k for k, v in crit.items() if not v) + " not met)"
    if n_pass == 0 or worse:
        return "V-D no demonstrated gain: drop the extension"
    return f"V-C partial ({n_pass} of 3 paired criteria pass)"


def robustness(p1_by_cell: dict) -> str:
    """p1_by_cell: {(rate, wrong): bool P1 passed}. Labels per docs/10 section 5."""
    hi = [v for (r, w), v in p1_by_cell.items() if r >= 0.5]
    if hi and all(hi):
        return "robust"
    passing = [k for k, v in p1_by_cell.items() if v]
    if not passing or passing == [(0.8, 0.0)]:
        return "fragile"
    return "moderate"


def min_rate_p1(p1_by_cell: dict) -> dict:
    out = {}
    for w in sorted({w for _, w in p1_by_cell}):
        rs = sorted(r for (r, ww), v in p1_by_cell.items() if ww == w and v and r > 0)
        out[f"w={w:.2f}"] = rs[0] if rs else None
    return out
