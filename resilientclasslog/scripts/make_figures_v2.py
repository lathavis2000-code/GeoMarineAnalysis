"""v2 figures (quadrant/bleached map, ARR subject x grade heatmap, portfolio vs baselines).
Reads results_v2/ + data_v2/ (truth used ONLY for overlay/evaluation). Lives outside src/ on purpose
(post-registration; src/ is unchanged). Usage: PYTHONPATH=src python3 scripts/make_figures_v2.py
SYNTHETIC DATA. Research prototype, not validated."""
import json, os, sys
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from rcl.viz import C, _finish

R, D = "results_v2", "data_v2"
SEEDS = [3101, 3102, 3103, 3104, 3105]
OUT = os.path.join(R, "figures"); os.makedirs(OUT, exist_ok=True)
SUBJ = ["ELA", "Math", "Science", "Social studies", "World languages", "Arts", "CTE", "Special ed", "Other"]
GR = ["6-8", "9-12"]
TAG = "SYNTHETIC "

def quadrant(seed, mode="csv_only"):
    t = pd.read_csv(f"{R}/{mode}/seed_{seed}/practice_portfolio.csv")
    tp = pd.read_csv(f"{D}/seed_{seed}/truth_practices.csv")
    t = t.merge(tp[["purpose", "subject", "grade_band", "true_bleached"]], on=["purpose", "subject", "grade_band"], how="left")
    s = t[(t.side == "s") & t.testable & t.uc_contrast.notna()]
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    ax.scatter(s.r_hat, s.uc_contrast, s=16, c=C["grey"], alpha=.6, label="tested student-AI practice")
    sel = s[s.selected]
    ax.scatter(sel.r_hat, sel.uc_shrunk * 0 + sel.uc_contrast, s=26, c=C["blue"], label="in 30% portfolio")
    tb = s[s.true_bleached == True]
    ax.scatter(tb.r_hat, tb.uc_contrast, s=110, facecolors="none", edgecolors="k", lw=1.2, label="planted bleached (truth)")
    b = s[s.bleached]
    ax.scatter(b.r_hat, b.uc_contrast, s=48, c=C["verm"], marker="X", label="flagged bleached")
    ax.axhline(-0.25, color="k", ls=":", lw=.8); ax.axvline(0.30, color="k", ls=":", lw=.8)
    ax.set_xlabel("AI use share r_hat (share of student-AI sessions listing the purpose)")
    ax.set_ylabel("shrunk understanding contrast vs other sessions")
    ax.set_title("high use x low understanding contrast: targeted PD, not bans", fontsize=8)
    ax.legend(fontsize=7, loc="upper right")
    return _finish(fig, f"{OUT}/quadrant_bleached_seed{seed}.png",
                   f"SYNTHETIC: bleached-zone map, seed {seed} (CSV-only)")

def class_table(seed, mode="csv_only"):
    a = pd.read_csv(f"{R}/{mode}/seed_{seed}/arr_classification.csv")
    tc = pd.read_csv(f"{D}/seed_{seed}/truth_classrooms.csv").rename(columns={"class": "classroom_id"})
    m = tc.merge(a[["classroom_id", "arr_labels"]], on="classroom_id")
    for k, lab in (("avoid", "avoidance"), ("resist", "resistance"), ("recover", "recovery")):
        m["det_" + lab] = m.arr_labels.str.contains(lab); m["tru_" + lab] = m[k].astype(bool)
    return m

def heat(mode="csv_only"):
    m = pd.concat([class_table(s, mode) for s in SEEDS])
    labs = ["avoidance", "resistance", "recovery"]
    fig, axs = plt.subplots(2, 3, figsize=(11, 8))
    for r, (pre, nm) in enumerate((("tru_", "planted (truth)"), ("det_", "detected from CSV" + (" + context" if mode == "with_context" else " only")))):
        for c, lab in enumerate(labs):
            ax = axs[r, c]
            g = m.groupby(["subject", "grade_band"])[pre + lab].agg(["mean", "size"]).reset_index()
            M = g.pivot(index="subject", columns="grade_band", values="mean").reindex(index=SUBJ, columns=GR)
            N = g.pivot(index="subject", columns="grade_band", values="size").reindex(index=SUBJ, columns=GR)
            im = ax.imshow(M.values, cmap="Blues", vmin=0, vmax=0.6, aspect="auto")
            ax.set_xticks(range(2), GR); ax.set_yticks(range(len(SUBJ)), SUBJ, fontsize=8)
            for i in range(len(SUBJ)):
                for j in range(2):
                    v, n = M.values[i, j], N.values[i, j]
                    if not np.isnan(v):
                        ax.text(j, i, f"{v:.2f}\nn={int(n)}", ha="center", va="center", fontsize=7,
                                color="white" if v > 0.35 else "black")
            ax.set_title(f"{lab}: {nm}", fontsize=9)
    fig.subplots_adjust(left=0.1, right=0.88, top=0.9, bottom=0.07, hspace=0.3, wspace=0.6)
    cax = fig.add_axes([0.91, 0.2, 0.015, 0.6])
    fig.colorbar(im, cax=cax, label="share of classrooms (5 seeds pooled)")
    fig.suptitle("SYNTHETIC: ARR share by subject x grade band, planted vs recovered (5 fresh seeds)", fontsize=11, x=0.01, ha="left")
    from rcl.schema import DISCLAIMER_SHORT
    fig.text(0.01, 0.005, DISCLAIMER_SHORT, fontsize=6.5, color="#555555")
    path = f"{OUT}/arr_heatmap_{mode}.png"; fig.savefig(path, dpi=130); plt.close(fig)
    return path

def baselines():
    names = ["pipeline", "pipeline_unconstrained", "naive_time_only", "time_only_constrained", "understanding_only"]
    cols = [C["blue"], C["sky"], C["orange"], C["yellow"], C["purple"]]
    fig, ax = plt.subplots(figsize=(9, 4.4))
    w = 0.16
    p95 = []
    for i, s in enumerate(SEEDS):
        m = json.load(open(f"{R}/csv_only/seed_{s}/metrics.json"))
        for k, n in enumerate(names):
            ax.bar(i + (k - 2) * w, m["portfolio"][n]["gain_captured"], w, color=cols[k], label=n if i == 0 else None)
        p95.append(m["random"]["random_pool"]["p95"]); 
        ax.hlines(m["random"]["random_pool"]["p95"], i - .45, i + .45, colors=C["verm"], ls="--", lw=1,
                  label="random p95 (pool)" if i == 0 else None)
    ax.set_xticks(range(5), [f"seed {s}" for s in SEEDS]); ax.set_ylabel("gain captured vs oracle (planted truth)")
    ax.legend(fontsize=7, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.set_ylim(0, 1)
    return _finish(fig, f"{OUT}/portfolio_vs_baselines.png",
                   "SYNTHETIC: 30% practice portfolio vs fair baselines (CSV-only, fresh seeds)")

if __name__ == "__main__":
    for s in SEEDS: print(quadrant(s))
    print(heat("csv_only")); print(heat("with_context")); print(baselines())
