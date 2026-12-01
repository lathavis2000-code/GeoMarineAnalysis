"""D3: is the B=100 ensemble exactly the first 100 draws of the B=200 ensemble (same seed stream)? If yes the app can show B=100 first and
refine to B=200 later with NO change to registered statistics."""
import numpy as np
from rcl import synth_v5 as S, evaluate_v5 as E, forecast_v5 as F
w = E.world_from_generated(S.generate_world(6701, n_teachers=3)); tab = w["tables"][0]; tn = 27
f = F.fit_usage(tab, "HLC", "U-A", tn); e100, e200 = np.asarray(F.bootstrap(f, 100)), np.asarray(F.bootstrap(f, 200))
print("usage prefix identical:", np.array_equal(e100, e200[:100]), "max abs diff", float(np.abs(e100 - e200[:100]).max()))
g = F.fit_effect(tab, "HOD", "E-IMP", tn); a, b = np.asarray(F.bootstrap(g, 100)), np.asarray(F.bootstrap(g, 200))
print("effect prefix identical:", np.array_equal(a, b[:100]))
