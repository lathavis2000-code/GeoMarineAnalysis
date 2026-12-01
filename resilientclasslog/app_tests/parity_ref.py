"""Reference side of the Resilience-tab parity test. Writes cases/*.csv (synthetic) and cases/ref.json
using the real rcl loader and rcl.portfolio_real / rcl.prioritize (src/ is imported, never edited).
Run: PYTHONPATH=src python3 app_tests/parity_ref.py"""
import csv, json, os, random, datetime
import numpy as np
from rcl.ingest import read_ai_class_log, SUBJECTS_REAL, S_CODES, T_CODES, MINUTES, REAL_COLUMNS
from rcl.portfolio_real import practice_table, PrioParamsReal
from rcl.prioritize import select_portfolio

HERE = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(HERE, "cases"); os.makedirs(OUT, exist_ok=True)
TC = [c for c in T_CODES]; SC = [c for c in S_CODES]

def make_case(seed, n_classes, days, plant):
    rnd = random.Random(seed)
    classes = [(f"C{i}, \"{seed}\"" if i == 0 else f"C{i}", rnd.choice(["6-8", "9-12"]), rnd.choice(["ELA", "Math", "Science", "Social studies", "Arts", "Other"])) for i in range(n_classes)]
    rows = []
    d0 = datetime.date(2025, 9, 1)
    for name, gb, sj in classes:
        for k in range(days):
            if rnd.random() < 0.15: continue
            d = (d0 + datetime.timedelta(days=k)).isoformat()
            use = rnd.choices(["none", "teacher", "students", "both"], [2, 3, 4, 3])[0]
            t = s = ""; mins = ""; und = ""
            if use in ("teacher", "both"):
                t = "|".join(rnd.sample(TC, rnd.choice([1, 1, 2, 3])))
                mins = rnd.choice(MINUTES) if rnd.random() < 0.9 else ""
            if use in ("students", "both"):
                pool = SC if not plant else ["copied"] * 4 + ["explain"] * 3 + SC
                s = "|".join(dict.fromkeys(rnd.sample(pool, rnd.choice([1, 2, 2]))))
                bad = plant and "copied" in s.split("|")
                und = rnd.choices(["helped", "same", "hindered", "unsure", ""], [1, 2, 6, 1, 1] if bad else [4, 3, 1, 1, 1])[0]
            rows.append([d, name, gb, sj, use, t, s, mins, und, rnd.choice(["none", "none", "good", "concern"]), rnd.choice(["", "ok, fine", "note"])])
    p = os.path.join(OUT, f"case_{seed}.csv")
    with open(p, "w", newline="") as f:
        w = csv.writer(f); w.writerow(REAL_COLUMNS); w.writerows(rows)
    return p

def nn(x):
    return None if (x is None or (isinstance(x, float) and np.isnan(x))) else (bool(x) if isinstance(x, (np.bool_, bool)) else float(x) if isinstance(x, (float, np.floating)) else int(x) if isinstance(x, (int, np.integer)) else x)

def keys(sel):
    return [f"{r.purpose}|{r.subject}|{r.grade_band}" for r in sel[sel.selected].itertuples()]

ref = {}
cases = [(1, 5, 90, True), (2, 6, 100, False), (3, 3, 40, True), (4, 8, 120, True), (5, 2, 25, False), (6, 4, 60, True), (7, 10, 110, False), (8, 1, 10, False)]
cases += [(100 + i, 3 + i % 6, 40 + 10 * i, i % 2 == 0) for i in range(12)]
for seed, nc, days, plant in cases:
    path = make_case(seed, nc, days, plant)
    log, rep = read_ai_class_log(path)
    t = practice_table(log, PrioParamsReal())
    P = PrioParamsReal()
    sel_all = select_portfolio(t, frac=P.frac, min_share=P.min_share)
    tt = t[t.testable]
    sel_t = select_portfolio(tt, frac=P.frac, min_share=P.min_share) if len(tt) else tt.assign(selected=False)
    cells = [{k: nn(r[k]) for k in ["purpose", "subject", "grade_band", "n_ai", "n_time", "n_uc", "r_hat", "time_shrunk", "uc_shrunk", "z_time", "z_uc", "roi", "uc_contrast", "testable", "bleached", "eligible"]} for _, r in t.iterrows()]
    ref[str(seed)] = dict(csv=os.path.basename(path), kept=len(log), rejected=rep.n_rows_rejected, cells=cells,
                          sel_all=keys(sel_all),
                          sel_tested=keys(sel_t) if len(tt) else [],
                          n_testable=int(t.testable.sum()), n_bleached=int(t.bleached.sum()))
json.dump(ref, open(os.path.join(OUT, "ref.json"), "w"))
print({k: (v["kept"], v["n_testable"], v["n_bleached"], len(v["sel_tested"])) for k, v in ref.items()})
