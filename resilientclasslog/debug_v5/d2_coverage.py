"""D2 diagnostic: selection-window (origins 16, 20) 80/95% latent coverage by inflation c, per target / model / horizon.
FRESH diagnostic seeds 6701-6703 only (never 6101-6105/6199, never dev seeds as evidence). SYNTHETIC.
Usage: PYTHONPATH=src python debug_v5/d2_coverage.py [n_teachers_per_world] [workers]"""
import sys, pickle, time
import numpy as np, pandas as pd
from rcl import synth_v5 as S, evaluate_v5 as E, forecast_v5 as F
SEEDS = (6701, 6702, 6703)
assert not set(SEEDS) & (set(S.REGISTERED) | {6001, 6002, 6003, 6099, 6199})
NT = int(sys.argv[1]) if len(sys.argv) > 1 else 21
WK = int(sys.argv[2]) if len(sys.argv) > 2 else 4
CS = (1.0, 1.25, 1.5, 2.0, 2.5, 3.0, 4.0)
worlds = [E.world_from_generated(S.generate_world(s, n_teachers=NT)) for s in SEEDS]
t0 = time.time()
res = E.run_stage(worlds, E.SEL_ORIGINS, B=200, c_list=CS, do_g2=False, workers=WK, progress=lambda i, n, t: print(i, n, round(t), flush=True) if i % 20 == 1 else None)
rows = res["rows"]
cl = pd.concat([w["classes"][["class", "usage_family", "dose_family"]].assign(world=w["name"]) for w in worlds])
rows.to_pickle("debug_v5/out/d2_rows.pkl"); print("done", res["seconds"], len(rows))
