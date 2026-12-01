"""D1 diagnostic with the model: null world, DEFAULT generator vs AMENDED (u_c = 0), same fresh seed 6798, origins 24 and 28, h = 4,
G2 on, c in {1.0,1.5,2.0}. Reports N1/N3/N5-style rates and how many labels are TRUE for the generator's own truth.
Registered seeds are never touched. Usage: PYTHONPATH=src python debug_v5/d1_null_run.py [n_teachers] [workers]"""
import sys; sys.path.insert(0, "debug_v5")
import time, numpy as np, pandas as pd
from rcl import synth_v5 as S, evaluate_v5 as E, forecast_v5 as F
import synth_v5_amended as A
SEED = 6798; NT = int(sys.argv[1]) if len(sys.argv) > 1 else 45; WK = int(sys.argv[2]) if len(sys.argv) > 2 else 4
assert SEED not in S.REGISTERED and SEED not in (6099,)
out = {}
for name, mod in (("default", S), ("amended", A)):
    w = E.world_from_generated(mod.generate_world(SEED, null=True, n_teachers=NT))
    res = E.run_stage([w], {24: (4,), 28: (4,)}, B=200, c_list=(1.0, 1.5, 2.0), do_g2=True, workers=WK)
    res["rows"].to_pickle(f"debug_v5/out/d1_{name}_rows.pkl"); res["doses"].to_pickle(f"debug_v5/out/d1_{name}_doses.pkl")
    print(name, "done", round(res["seconds"]), flush=True)
