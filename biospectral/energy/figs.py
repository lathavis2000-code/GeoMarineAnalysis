import json, os
import numpy as np
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = os.path.dirname(os.path.abspath(__file__))
R = json.load(open(os.path.join(HERE, "results", "summary.json")))
STAMP = "RESEARCH SIMULATION: D1, D2 synthetic; D3 real images + injected synthetic faults. Not validated on real fault data."
names = ["D1", "D2", "D3"]
fig, ax = plt.subplots(1, 3, figsize=(13, 4.2))
for a, n in zip(ax, names):
    m = R["primary"][n]["mean"]
    ks = ["E1_dirichlet", "E2_rayleigh", "E3_highmode", "B1_variance", "B2_maxgrad", "B3_maxz", "B4_logreg", "B5_rf", "B6_mlp", "X5_rf+E"]
    ks = [k for k in ks if k in m]
    cols = ["#c0392b" if k.startswith("E") else ("#7f8c8d" if k.startswith("B") else "#2c7fb8") for k in ks]
    a.barh(ks, [m[k] for k in ks], color=cols); a.axvline(0.5, color="k", lw=.8, ls=":"); a.set_xlim(0.3, 1.0)
    a.set_title(f"{n}: test AUROC (mean of 10 seeds)", fontsize=10); a.invert_yaxis()
fig.text(0.5, 0.01, STAMP, ha="center", fontsize=8); fig.tight_layout(rect=(0, .04, 1, 1))
fig.savefig(os.path.join(HERE, "results", "fig_auroc.png"), dpi=130)
fig, ax = plt.subplots(1, 3, figsize=(13, 4))
for a, n in zip(ax, names):
    nz = R["noise"][n]; x = sorted(nz, key=float)
    a.plot([float(k) for k in x], [nz[k]["energy"] for k in x], "o-", color="#c0392b", label="energy score")
    a.plot([float(k) for k in x], [nz[k]["best_unsup"] for k in x], "s--", color="#7f8c8d", label="best unsupervised baseline")
    a.plot([float(k) for k in x], [nz[k]["best_baseline"] for k in x], "^-", color="#2c7fb8", label="best baseline (train-selected)")
    a.set_xscale("log", base=2); a.set_xlabel("noise multiplier"); a.set_ylabel("AUROC"); a.set_title(n); a.set_ylim(0.4, 1.02)
ax[0].legend(fontsize=7); fig.text(0.5, 0.01, STAMP, ha="center", fontsize=8); fig.tight_layout(rect=(0, .04, 1, 1))
fig.savefig(os.path.join(HERE, "results", "fig_noise.png"), dpi=130)
