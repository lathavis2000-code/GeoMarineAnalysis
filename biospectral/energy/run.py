"""Pre-registered evaluation. python run.py [--quick]. Outputs results/*.json and figures."""
import os, sys, json, argparse, warnings
import numpy as np
from scipy import stats
from sklearn.metrics import roc_auc_score, average_precision_score
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.model_selection import cross_val_predict, StratifiedKFold

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import datasets as D, scores as S
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
MARGIN = 0.02


def auc(y, s):
    return float(roc_auc_score(y, s))


def ap(y, s):
    return float(average_precision_score(y, s))


def unsup_scores(d, X):
    L, Kw, e = d["L"], d["Kw"], d["edges"]
    out = {"E1_dirichlet": S.dirichlet_energy(X, L), "E2_rayleigh": S.rayleigh(X, L),
           "E3_highmode": S.high_mode_fraction(X, L)}
    if Kw is not None:
        out["E1w_dirichlet_cweighted"] = S.dirichlet_energy(X, Kw)
    base = {"B1_variance": X.var(1), "B2_maxgrad": S.max_grad(X, e), "B3_maxz": S.max_z_grad(X, e)}
    return out, base


def models(seed):
    return {
        "B4_logreg": make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000)),
        "B5_rf": RandomForestClassifier(100, random_state=seed, n_jobs=1),
        "B6_mlp": make_pipeline(StandardScaler(), MLPClassifier((32,), max_iter=400, random_state=seed, alpha=1e-2)),
    }


def run_one(name, seed, noise=1.0, shuffle=False, extra=True):
    kw = {} if name == "D1" else {}
    d = D.MAKERS[name](seed, noise=noise) if name != "D1" else D.make_d1(seed, noise=noise)
    return evaluate(d, seed, shuffle, extra)


def evaluate(d, seed, shuffle=False, extra=True):
    rng = np.random.default_rng(99 + seed)
    ytr, yte = d["ytr"].copy(), d["yte"].copy()
    if shuffle:
        ytr = rng.permutation(ytr); yte = rng.permutation(yte)
    Xtr, Xte = d["Xtr"], d["Xte"]
    Etr, Btr = unsup_scores(d, Xtr); Ete, Bte = unsup_scores(d, Xte)
    # energy selection on train
    en_tr = {k: auc(ytr, v) for k, v in Etr.items()}
    e_best = max(en_tr, key=en_tr.get)
    res = {"energy_selected": e_best, "energy_all_test_auc": {k: auc(yte, Ete[k]) for k in Ete}}
    test_auc, test_ap, train_auc = {}, {}, {}
    for k in Ete:
        test_auc[k] = auc(yte, Ete[k]); test_ap[k] = ap(yte, Ete[k])
    for k in Bte:
        train_auc[k] = auc(ytr, Btr[k]); test_auc[k] = auc(yte, Bte[k]); test_ap[k] = ap(yte, Bte[k])
    # supervised baselines on simple summary features / raw values
    Ftr, Fte = S.summary_features(Xtr, d["edges"]), S.summary_features(Xte, d["edges"])
    skf = StratifiedKFold(5, shuffle=True, random_state=seed)
    for k, m in models(seed).items():
        A, B = (Xtr, Xte) if k == "B6_mlp" else (Ftr, Fte)
        oof = cross_val_predict(m, A, ytr, cv=skf, method="predict_proba")[:, 1]
        train_auc[k] = auc(ytr, oof)
        m.fit(A, ytr); p = m.predict_proba(B)[:, 1]
        test_auc[k] = auc(yte, p); test_ap[k] = ap(yte, p)
    if extra:   # diagnostic: summary + energy features
        Gtr = np.column_stack([Ftr, S.energy_features(Xtr, d["L"], d["Kw"])])
        Gte = np.column_stack([Fte, S.energy_features(Xte, d["L"], d["Kw"])])
        for k, m in [("X4_logreg+E", models(seed)["B4_logreg"]), ("X5_rf+E", models(seed)["B5_rf"])]:
            m.fit(Gtr, ytr); p = m.predict_proba(Gte)[:, 1]
            test_auc[k] = auc(yte, p); test_ap[k] = ap(yte, p)
    best_b = max(train_auc, key=train_auc.get)
    best_u = max([k for k in train_auc if k.startswith(("B1", "B2", "B3"))], key=train_auc.get)
    res.update(test_auc=test_auc, test_ap=test_ap, train_auc_baselines=train_auc, best_baseline=best_b,
               best_unsup=best_u, energy_auc=test_auc[e_best], energy_ap=test_ap[e_best],
               bb_auc=test_auc[best_b], bb_ap=test_ap[best_b], bu_auc=test_auc[best_u], bu_ap=test_ap[best_u],
               # oracle diagnostics (selected on TEST, optimistic, reporting only)
               oracle_best_baseline_auc=max(test_auc[k] for k in train_auc))
    return res


def ci(diffs):
    x = np.asarray(diffs, float); n = len(x)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(n)
    t = stats.t.ppf(0.975, n - 1)
    return float(m), float(m - t * se), float(m + t * se)


def summarize(rs, key_e="energy_auc", key_b="bb_auc"):
    d = [r[key_e] - r[key_b] for r in rs]
    m, lo, hi = ci(d)
    return dict(diff=m, lo=lo, hi=hi, win=bool(m >= MARGIN and lo > 0))


def main():
    ap_ = argparse.ArgumentParser(); ap_.add_argument("--quick", action="store_true")
    a = ap_.parse_args()
    seeds = list(range(3 if a.quick else 10)); sweep_seeds = seeds[:3 if a.quick else 5]
    names = ["D1", "D2", "D3"]
    out = {"primary": {}, "shuffle": {}, "noise": {}, "supplementary_smooth_fault": {}}
    for nm in names:
        rs = [run_one(nm, s) for s in seeds]
        P = {"seeds": rs}
        for lab, (ka, kb) in {"vs_best_baseline": ("energy_auc", "bb_auc"), "vs_best_unsup": ("energy_auc", "bu_auc"),
                              "ap_vs_best_baseline": ("energy_ap", "bb_ap")}.items():
            P[lab] = summarize(rs, ka, kb)
        P["mean"] = {k: float(np.mean([r["test_auc"][k] for r in rs])) for k in rs[0]["test_auc"]}
        P["mean_ap"] = {k: float(np.mean([r["test_ap"][k] for r in rs])) for k in rs[0]["test_ap"]}
        P["energy_selected"] = [r["energy_selected"] for r in rs]; P["best_baseline"] = [r["best_baseline"] for r in rs]
        out["primary"][nm] = P
        print(nm, P["vs_best_baseline"], P["vs_best_unsup"], flush=True)
        # shuffle null
        sh = [run_one(nm, s, shuffle=True, extra=False) for s in seeds]
        out["shuffle"][nm] = {"energy_auc_mean": float(np.mean([r["energy_auc"] for r in sh])),
                              "bb_auc_mean": float(np.mean([r["bb_auc"] for r in sh])),
                              "energy_auc_ci": ci([r["energy_auc"] for r in sh]), "bb_auc_ci": ci([r["bb_auc"] for r in sh])}
        # noise sweep
        out["noise"][nm] = {}
        for nz in [0.5, 1.0, 2.0, 4.0]:
            rr = [run_one(nm, s, noise=nz, extra=False) for s in sweep_seeds]
            out["noise"][nm][str(nz)] = dict(energy=float(np.mean([r["energy_auc"] for r in rr])),
                                             best_baseline=float(np.mean([r["bb_auc"] for r in rr])),
                                             best_unsup=float(np.mean([r["bu_auc"] for r in rr])),
                                             **{"diff": summarize(rr)})
        print(nm, "noise", {k: (round(v["energy"], 3), round(v["best_baseline"], 3)) for k, v in out["noise"][nm].items()}, flush=True)
    # supplementary (NOT in drop rule): D1 with smooth fault
    rs = [evaluate(D.make_d1(s, fault="smooth"), s) for s in seeds]
    out["supplementary_smooth_fault"] = {"vs_best_baseline": summarize(rs), "vs_best_unsup": summarize(rs, "energy_auc", "bu_auc"),
                                         "mean": {k: float(np.mean([r["test_auc"][k] for r in rs])) for k in rs[0]["test_auc"]}}
    wins = sum(out["primary"][n]["vs_best_baseline"]["win"] for n in names)
    wins_u = sum(out["primary"][n]["vs_best_unsup"]["win"] for n in names)
    shuffle_ok = all(abs(out["shuffle"][n]["energy_auc_mean"] - 0.5) < 0.05 for n in names)
    out["rule"] = {"wins_vs_best_baseline": int(wins), "wins_vs_best_unsup": int(wins_u), "shuffle_null_ok": bool(shuffle_ok),
                   "primary_rule_met": bool(wins >= 2 and shuffle_ok)}
    print(out["rule"])
    os.makedirs(os.path.join(HERE, "results"), exist_ok=True)
    json.dump(out, open(os.path.join(HERE, "results", "quick.json" if a.quick else "summary.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
