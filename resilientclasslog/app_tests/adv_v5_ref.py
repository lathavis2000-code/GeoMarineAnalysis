"""TESTER: independent reference cases for adv_v5_parity.mjs. NEW weekly tables (own seeds 6501-6503, own random tables), never the golden ones.
SYNTHETIC. Writes app_tests/adv_v5_cases/*.csv and app_tests/adv_v5_cases/adv_v5_ref.json.  Run: PYTHONPATH=src python app_tests/adv_v5_ref.py"""
import json, os, sys, datetime as dt
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src"))
from rcl import forecast_v5 as F, synth_v5 as S                                   # noqa: E402
from rcl.ingest import TABLE_COLS, read_ai_class_log, weekly_table, FULL_COLUMNS_V5   # noqa: E402
OUT = os.path.join(HERE, "adv_v5_cases"); os.makedirs(OUT, exist_ok=True)
B = 40
START = dt.date(2025, 9, 1)

def rand_table(seed, ncell, weeks, p_miss, p_stu_fn, drop=None, pol=None, rate=3):
    rng = np.random.default_rng(seed)
    subj = ["Math", "ELA", "Science", "Social Studies", "Art"][:ncell]
    rows = []
    for ci in range(ncell):
        cls = f"R{seed}-{ci}"
        for w in range(weeks):
            if rng.random() < p_miss or (drop and ci == 0 and w >= drop):
                continue
            if w in (17, 18):
                continue
            n = rng.poisson(rate)
            for k in range(n):
                ps = p_stu_fn(ci, w)
                stu = rng.random() < ps
                use = ("students" if rng.random() < .6 else "both") if stu else ("teacher" if rng.random() < .25 else "none")
                inten = ["little", "half", "most"][rng.choice(3, p=[.4, .3, .3])] if stu and rng.random() < .85 else ""
                dose = {"little": .15, "half": .5, "most": .85}.get(inten, .5)
                imp = ""
                if stu:
                    eta = 0.8 * dose - 0.3 + 0.02 * w
                    pr = np.array([1 / (1 + np.exp(eta + .8)), 0, 0]); pr[0] = 1 / (1 + np.exp(-( -.8 - eta)))
                    a = 1 / (1 + np.exp(-(-.8 - eta))); b = 1 / (1 + np.exp(-(.9 - eta)))
                    u = rng.random(); imp = "hindered" if u < a else ("same" if u < b else "helped")
                    if rng.random() < .15: imp = "unsure" if rng.random() < .6 else ""
                task = str(rng.choice(["practice", "feedback", "quiz", "project", "assessment", "lesson_prep"], p=[.3, .2, .12, .1, .1, .18]))
                res = basis = ""
                if task in ("quiz", "project", "assessment") and rng.random() < .7:
                    res = str(rng.choice(["worse", "same", "better"], p=[.2, .5, .3]))
                    if rng.random() < .8: basis = "ai_free" if rng.random() < .3 else "usual"
                d = START + dt.timedelta(days=7 * w + int(rng.integers(0, 5)))
                rows.append(dict(date=d.isoformat(), **{"class": cls}, grades="9-12" if ci % 2 else "6-8", subject=subj[ci], ai_use=use,
                                 teacher_purposes="", student_purposes="", teacher_minutes_saved="", student_understanding=imp if stu else "",
                                 flag="none", note="", session_id=k + 1, task_type=task, arr_tags="", assessment_mode="", concern_resolved="", tool_problem="",
                                 schema_version="v5-proposed-1", ai_intensity=inten, result_vs_usual=res, result_basis=basis if res else "", policy_change=""))
    df = pd.DataFrame(rows, columns=FULL_COLUMNS_V5)
    if pol is not None and len(df):
        ix = df.index[pd.to_datetime(df.date) >= pd.Timestamp(START) + pd.Timedelta(days=7 * pol[0])]
        if len(ix): df.at[ix[0], "policy_change"] = pol[1]
    return df.sort_values(["date", "class", "session_id"], kind="stable").reset_index(drop=True)

sig = lambda x: 1 / (1 + np.exp(-x))
specs = [
 ("flat1", dict(seed=1, ncell=1, weeks=30, p_miss=.1, p_stu_fn=lambda c, w: .3, rate=4), 29),
 ("rise3", dict(seed=2, ncell=3, weeks=36, p_miss=.1, p_stu_fn=lambda c, w: .1 + .6 * sig(.25 * (w - 14 - 3 * c)), rate=4), 33),
 ("fall2", dict(seed=3, ncell=2, weeks=34, p_miss=.15, p_stu_fn=lambda c, w: .7 - .5 * sig(.3 * (w - 18)), rate=3), 30),
 ("drop4", dict(seed=4, ncell=4, weeks=40, p_miss=.08, p_stu_fn=lambda c, w: .2 + .02 * w * (c % 2), drop=22, rate=4), 38),
 ("pol3", dict(seed=5, ncell=3, weeks=32, p_miss=.1, p_stu_fn=lambda c, w: .5 if w < 16 else .1, pol=(16, "ban"), rate=4), 31),
 ("sparse5", dict(seed=6, ncell=5, weeks=26, p_miss=.4, p_stu_fn=lambda c, w: .4, rate=2), 25),
 ("dense2", dict(seed=7, ncell=2, weeks=44, p_miss=.02, p_stu_fn=lambda c, w: .05 + .8 * sig(.2 * (w - 20)), rate=5), 43),
 ("early", dict(seed=8, ncell=3, weeks=14, p_miss=.1, p_stu_fn=lambda c, w: .3, rate=3), 13),
 ("allstu", dict(seed=9, ncell=2, weeks=24, p_miss=.1, p_stu_fn=lambda c, w: 1.0, rate=3), 23),
 ("nostu", dict(seed=10, ncell=2, weeks=24, p_miss=.1, p_stu_fn=lambda c, w: 0.0, rate=3), 23),
]
cases_in = []
for name, kw, tn in specs:
    df = rand_table(**kw); p = os.path.join(OUT, f"adv_{name}.csv"); df.to_csv(p, index=False, lineterminator="\n"); cases_in.append((name, p, tn))
for seed, null in ((6501, False), (6502, False), (6599, True)):
    w = S.generate_world(seed, null, n_teachers=6)
    for ti in (0, 3, 5):
        p = os.path.join(OUT, f"adv_world{seed}_T{ti}.csv"); w["sessions"][ti].to_csv(p, index=False, lineterminator="\n"); cases_in.append((f"world{seed}_T{ti}", p, 24 + 4 * ti))

def q3(a): return np.quantile(a, (0.1, 0.5, 0.9), axis=0).tolist()
def trow(tab): return [[(v.item() if hasattr(v, "item") else v) for v in r] for r in tab[TABLE_COLS].itertuples(index=False)]
res = dict(cases=[])
for name, path, tn in cases_in:
    df, rep = read_ai_class_log(path); tab = weekly_table(df)
    t_now = min(tn, int(tab.week.max())); tt = tab[tab.week <= t_now]
    cells = sorted(tt.cell.unique()); stats = {c: F.cell_stats(tab, c, t_now) for c in cells}
    case = dict(name=name, file=os.path.basename(path), t_now=t_now, columns=TABLE_COLS, table=trow(tab), fits={},
                gate={c: {t: bool(F.g1(s, t)) for t in F.TARGETS} | dict(cap=F.horizon_cap(s["weeks_logged"]), weeks=s["weeks"], sessions=s["sessions"], fresh=s["fresh"],
                      dose2=bool(F.dose_panel_ok(s)), dose3=bool(F.dose_panel_ok(s, True))) for c, s in stats.items()})
    ok_ub = {c: s["int_answers"] >= F.FC["G1"]["ub_answers"] for c, s in stats.items()}
    fub = {}
    for tgt in ("U-B", "U-A"):
        for m in ("HLC", "RW2"):
            f = F.fit_usage(tab, m, tgt, t_now)
            e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows, forecast={})
            if f.data["n_rows"] > 0:
                ens = F.bootstrap(f, B)
                for h in (4, 8):
                    fc = F.forecast_usage(f, h, ens=ens)
                    e["forecast"][str(h)] = dict(block_q=q3(F.block_usage(fc, None, 1.0)), block_q_c15=q3(F.block_usage(fc, None, 1.5)), p_now_q=q3(fc["p_now"]), p_map=fc["p_map"].tolist())
                    if tgt == "U-B" and m == "HLC": fub[h] = fc
            bl = F.usage_baselines(f.data, F.block_weeks(t_now, 4), B=B)
            e["baselines"] = {k: [[v if isinstance(v, str) else (v.tolist() if hasattr(v, "tolist") else v) for v in p] for p in vv] for k, vv in bl.items()}
            case["fits"][f"{tgt}:{m}"] = e
    for tgt in ("E-IMP", "E-RES"):
        for m in ("HOD", "FRD", "LIN-D"):
            f = F.fit_effect(tab, m, tgt, t_now); e = dict(cells=f.data["cells"], seed=f.seed, x=f.x.tolist(), F=f.F, n_rows=f.mdl.nrows, forecast={})
            if f.data["n_rows"] > 0:
                ens = F.bootstrap(f, B); e["boot_first3"] = ens[:3].tolist()
                for h in (4, 8):
                    fc = F.forecast_effect(f, h, ens=ens, ub=fub.get(h), ub_ok=ok_ub)
                    e["forecast"][str(h)] = dict(block_q=q3(F.block_effect(fc, None, 1.0)), block_q_c15=q3(F.block_effect(fc, None, 1.5)), now_q=q3(fc["now"]), f_q=q3(fc["f"]), probs_map=fc["probs_map"].tolist())
            bl = F.effect_baselines(f.data, F.block_weeks(t_now, 4)); e["baselines"] = {k: [p.tolist() for p in vv] for k, vv in bl.items()}
            case["fits"][f"{tgt}:{m}"] = e
    gc = [c for c in cells if stats[c]["weeks"] >= 10]
    if t_now >= 20 and gc:
        for tgt, m in (("E-IMP", "HOD"), ("U-A", "HLC")):
            g = F.own_history_gain(tab, tgt, m, t_now, gc, B=F.FC["B_INNER"])
            case.setdefault("g2", {})[tgt] = {c: [None if np.isnan(cd[1.0][0]) else cd[1.0][0], cd[1.0][1]] for c, cd in g.items()}
    res["cases"].append(case); print("case", name, t_now, flush=True)
json.dump(res, open(os.path.join(OUT, "adv_v5_ref.json"), "w"), separators=(",", ":"))
print("wrote", os.path.getsize(os.path.join(OUT, "adv_v5_ref.json")) // 1024, "KB")
