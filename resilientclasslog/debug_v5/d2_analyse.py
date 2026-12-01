import pandas as pd, numpy as np
r = pd.read_pickle("debug_v5/out/d2_rows.pkl")
c = r[r.c.notna() & r.cov80.notna()].copy()
c["cov80"] = c.cov80.astype(float); c["cov95"] = c.cov95.astype(float)
def tab(g, label):
    t = c.groupby(g + ["c"])[["cov80", "cov95"]].mean().unstack("c")
    print(f"\n== {label} (cov80 | cov95 by c)"); print(t.round(2).to_string())
    return t
tab(["target", "h"], "target x horizon")
tab(["target", "model", "h"], "target x model x h (h=4 only below)") if False else None
print("\n== pooled over all targets/models (what select() uses; h=4,8 pooled):", c.groupby("c").cov80.mean().round(3).to_dict())
print("n units per target/h:", c[c.c == 1.0].groupby(["target", "h"]).size().to_dict())
m = c[c.model.isin(["HLC", "HOD"])]
print("\nPrimary models only (HLC/HOD), cov80 by c:\n", m.groupby(["target", "h", "c"]).cov80.mean().unstack("c").round(2).to_string())
print("\nPrimary only, cov95:\n", m.groupby(["target", "h", "c"]).cov95.mean().unstack("c").round(2).to_string())
# bias check: truth above/below the ensemble median at c=1
b = m[m.c == 1.0].copy(); b["below"] = (b.p_true < b.med).astype(float); b["above80"] = (b.p_true > b.hi80).astype(float); b["below80"] = (b.p_true < b.lo80).astype(float)
print("\nWhere misses fall (c=1, primary): share p_true<lo80 / >hi80 / median width80\n", b.groupby(["target", "h"])[["below80", "above80", "width80"]].mean().round(3).to_string())
# which c is chosen by the registered rule (pooled all candidates, h 4 and 8)
for g in ["all"]:
    cs = sorted(c.c.unique()); cov = {k: c[c.c == k].cov80.mean() for k in cs}
    print("registered rule (pooled): cov by c", {k: round(v, 3) for k, v in cov.items()}, "-> c* =", next((k for k in cs if k <= 2.0 and cov[k] >= .78), 2.0))
# per-target smallest c reaching [0.78 ... ] with extended grid, and resulting 95% / h-specific
print("\nPer-target-family smallest c with pooled cov80>=0.78 (primary models, h pooled), and its cov80/cov95 per h")
for fam, tg in (("usage", ["U-A", "U-B"]), ("effect", ["E-IMP", "E-RES"])):
    x = m[m.target.isin(tg)]
    cov = x.groupby("c").cov80.mean(); cs_ = [k for k in cov.index if cov[k] >= .78]
    k = min(cs_) if cs_ else None
    print(fam, "cov80 by c", cov.round(3).to_dict(), "-> c =", k)
    if k: print(x[x.c == k].groupby(["target", "h"])[["cov80", "cov95"]].mean().round(3).to_string())
for tg in ("U-A", "U-B", "E-IMP", "E-RES"):
    x = m[m.target == tg]; cov = x.groupby("c").cov80.mean(); cs_ = [k for k in cov.index if cov[k] >= .78]
    k = min(cs_) if cs_ else None
    print(tg, "own c =", k, "cov80/95 by h at that c:", (x[x.c == k].groupby("h")[["cov80", "cov95"]].mean().round(3).to_dict() if k else None))
