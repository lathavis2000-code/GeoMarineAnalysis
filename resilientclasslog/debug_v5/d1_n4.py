"""N4 (null-world M1 of candidate vs Trail, pre-reg >= -0.01 nats) by c, for every candidate; fresh null seed 6798 (default generator rows;
usage rows are identical in the amended world). SYNTHETIC."""
import pandas as pd, numpy as np
from rcl import evaluate_v5 as E
r = pd.read_pickle("debug_v5/out/d1_default_rows.pkl")
for tgt, ms in E.TARGET_MODELS.items():
    for m in ms:
        out = []
        for c in (1.0, 1.5, 2.0):
            w, _ = E.unit_scores(r, tgt, 4, [m, "Trail", "Persist", "LinTrend"], c, False)
            if not len(w): out.append("n/a"); continue
            g = E.cluster_boot((w[m] - w["Trail"]).to_numpy(), np.array([f"{a}|{b}" for a, b, *_ in w.index]))
            out.append(f"c={c}: {g[0]:+.3f} [{g[1]:+.3f},{g[2]:+.3f}] n={len(w)}")
        print(f"{tgt:5s} {m:7s} vs Trail:", " | ".join(out))
