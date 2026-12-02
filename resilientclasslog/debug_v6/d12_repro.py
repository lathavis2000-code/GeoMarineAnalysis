# 23-12 repro: predict() with origin beyond the data (stale teacher). Run: python3 -I debug_v6/d12_repro.py  (needs src on path)
import sys, os, numpy as np, traceback
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "tests"))
import adv_v6_python as T
F = T.F
A = T.mkA(np.array([3.,4,5,3,4,5,3,4,5,3,4,5]), np.array([1.,2,2,1,2,2,1,2,2,1,2,2]))
for o in (12, 13, 14):
    try: F.predict("M1", A, o, 4, "V-USE", dict(H=12.0, kappa=20.0), 64.0); print("o", o, "ok")
    except Exception: print("o", o, "FAILS:", traceback.format_exc().strip().splitlines()[-1])
