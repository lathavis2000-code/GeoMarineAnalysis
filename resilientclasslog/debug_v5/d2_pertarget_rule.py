"""D2: apply the REGISTERED selection rule (smallest c in {1,1.25,1.5,2} with pooled h=4+8 selection coverage(80%) >= 0.78) (a) pooled over all
targets as coded (registered) and (b) per target on that target's candidates, then show the resulting cov80/cov95 per target and horizon against
the P3 bands [0.70,0.88] / [0.90,0.985]. Fresh seeds 6701-6703 (origins 16, 20). SYNTHETIC."""
import pandas as pd, numpy as np
from rcl import evaluate_v5 as E
r = pd.read_pickle("debug_v5/out/d2_rows.pkl"); r = r[r.c.notna() & r.cov80.notna()].copy(); r["cov80"] = r.cov80.astype(float); r["cov95"] = r.cov95.astype(float)
GRID = (1.0, 1.25, 1.5, 2.0)
def pick(x): 
    cov = x.groupby("c").cov80.mean(); return next((c for c in GRID if cov.get(c, 0) >= 0.78), GRID[-1])
def show(label, cmap):
    print(f"\n{label}")
    ok_all = True
    for tgt in E.TARGET_MODELS:
        c = cmap[tgt]; x = r[(r.target == tgt) & (r.c == c) & r.model.isin([E.PRIMARY[tgt]])]
        for h in (4, 8):
            y = x[x.h == h]; a, b = y.cov80.mean(), y.cov95.mean(); ok = 0.70 <= a <= 0.88 and 0.90 <= b <= 0.985; ok_all &= ok
            print(f"  {tgt:5s} c={c:<4} h={h}: cov80={a:.3f} cov95={b:.3f} n={len(y):3d} {'P3 ok' if ok else 'P3 FAIL'}")
    print("  all four targets P3-compatible (selection window):", ok_all)
cs = pick(r)
show(f"(a) registered single c = {cs}", {t: cs for t in E.TARGET_MODELS})
show("(b) per-target c (rule unchanged, applied to each target's candidates)", {t: pick(r[r.target == t]) for t in E.TARGET_MODELS})
