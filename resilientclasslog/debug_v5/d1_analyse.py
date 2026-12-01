import sys, pandas as pd, numpy as np
from rcl import forecast_v5 as F, evaluate_v5 as E
for name in sys.argv[1:] or ["default", "amended"]:
    r = pd.read_pickle(f"debug_v5/out/d1_{name}_rows.pkl"); d = pd.read_pickle(f"debug_v5/out/d1_{name}_doses.pkl")
    print(f"\n===== null world, {name} generator (seed 6798, origins 24/28, h=4)")
    for tgt, cand in (("U-A", "HLC"), ("U-B", "HLC"), ("E-IMP", "HOD"), ("E-RES", "HOD")):
        for c in (1.0, 1.5, 2.0):
            x = r[(r.target == tgt) & (r.model == cand) & (r.c == c) & (r.h == 4)]
            g = x[x.g1 & x.h_ok & x.g4 & E.unit_g2(x)]
            claim = g.claim.isin(["rising", "falling"]).mean() if len(g) else np.nan
            line = f"{tgt:5s} c={c:<3} units={len(x):4d} shown={len(g):3d} ({len(g)/max(len(x),1):.2f})  trend-claim={claim:.3f}"
            if tgt.startswith("E"):
                lab = g.label.isin(["looks helpful", "looks in the way"])
                good = lab & (g.net_true.abs() > 0.10) & (np.sign(g.net_true) == np.where(g.label == "looks helpful", 1, -1))
                line += f"  N3 label-rate={lab.mean() if len(g) else np.nan:.3f} (n labelled {int(lab.sum())}, true-direction {int(good.sum())})  share of shown units with |true net|>0.10: {(g.net_true.abs()>0.10).mean() if len(g) else np.nan:.2f}"
            print(line)
    dd = d[(d.model == "HOD") & d.panel3]
    for c in (1.0, 1.5, 2.0):
        z = dd[dd.c == c]; print(f"N2 dose claims c={c}: n={len(z)} claim rate={z.claim.isin(['more helps','more hurts']).mean() if len(z) else np.nan:.3f}")
    # N4 vs Trail
    for tgt, cand in (("U-A","HLC"),("E-IMP","HOD")):
        w, _ = E.unit_scores(r, tgt, 4, [cand, "Trail"], 1.5, False); print(tgt, "N4 mean M1 cand - Trail (c=1.5):", round(float((w[cand]-w["Trail"]).mean()),4), "n", len(w))
