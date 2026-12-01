"""D1 diagnostic, TRUTH ONLY (no model): in null worlds, what share of classes / teachers have a true level that a correct
'looks helpful / looks in the way' label (|net| > 0.10) would describe? default generator vs u_c = 0 amendment.
Fresh null seeds 6711-6730 (never 6199 / 6099). SYNTHETIC."""
import sys; sys.path.insert(0, "debug_v5")
import numpy as np, pandas as pd
from rcl import synth_v5 as S
import synth_v5_amended as A
SEEDS = range(6711, 6731)
assert 6199 not in SEEDS and 6099 not in SEEDS
def stats(mod):
    out = []
    for s in SEEDS:
        w = mod.generate_world(s, null=True, n_teachers=60)
        cw = w["classweeks"]
        net = (cw.imp_help - cw.imp_hind).groupby(cw["class"]).mean()           # null truth is flat in time
        lat = (cw.lat_help - cw.lat_hind).groupby(cw["class"]).mean()
        out.append(pd.DataFrame(dict(seed=s, net=net.values, lat=lat.values)))
    return pd.concat(out)
for name, mod in (("default (u_c ~ N(0,.5^2))", S), ("amended (u_c = 0)", A)):
    d = stats(mod)
    print(f"{name}: classes={len(d)} share |net_imp|>0.10: {np.mean(abs(d.net)>0.10):.3f}  >0.15: {np.mean(abs(d.net)>0.15):.3f}  "
          f"sd(net)={d.net.std():.3f}  share |net_latent|>0.10: {np.mean(abs(d.lat)>0.10):.3f}")
