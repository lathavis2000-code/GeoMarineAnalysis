"""POST-HOC exploratory (not part of the pre-registered rule): D1 good fields have exactly zero mean
(low modes are orthogonal to the constant), so the 'mean' summary feature leaks the fault. Drop it and redo B4/B5."""
import numpy as np, datasets as D, scores as S
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score as A
res = {"rf_all": [], "rf_nomean": [], "lr_nomean": [], "energy": [], "maxgrad": []}
for s in range(10):
    d = D.make_d1(s); F = [S.summary_features(d[k], d["edges"]) for k in ("Xtr", "Xte")]
    rf = RandomForestClassifier(100, random_state=s).fit(F[0], d["ytr"]); res["rf_all"].append(A(d["yte"], rf.predict_proba(F[1])[:, 1]))
    rf = RandomForestClassifier(100, random_state=s).fit(F[0][:, 1:], d["ytr"]); res["rf_nomean"].append(A(d["yte"], rf.predict_proba(F[1][:, 1:])[:, 1]))
    lr = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)).fit(F[0][:, 1:], d["ytr"]); res["lr_nomean"].append(A(d["yte"], lr.predict_proba(F[1][:, 1:])[:, 1]))
    res["energy"].append(A(d["yte"], S.dirichlet_energy(d["Xte"], d["L"]))); res["maxgrad"].append(A(d["yte"], S.max_grad(d["Xte"], d["edges"])))
for k, v in res.items(): print(k, round(np.mean(v), 3))
e = np.array(res["energy"]) - np.array(res["rf_nomean"]); print("energy - rf_nomean mean", round(e.mean(), 3), "sd", round(e.std(ddof=1), 3))
