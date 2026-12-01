"""TESTER: build app-state fixtures (JSON of the v5 storage object) from my own synthetic worlds/tables. SYNTHETIC. Own seeds only.
Writes app_tests/adv_v5_cases/fx_*.json.  Run: PYTHONPATH=src python app_tests/adv_v5_fixtures.py"""
import json, os, sys, datetime as dt
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, "..", "src"))
from rcl import synth_v5 as S                                                         # noqa: E402
OUT = os.path.join(HERE, "adv_v5_cases"); os.makedirs(OUT, exist_ok=True)

def rich(ncell=8, weeks=52, seed=1):
    rng = np.random.default_rng(seed)
    subs = ["Math", "ELA", "Science", "Social studies", "World languages", "Arts", "CTE", "Special ed"]
    rows = []
    for ci in range(ncell):
        for w in range(weeks):
            if w in (17, 18) or rng.random() < 0.06: continue
            for k in range(rng.poisson(3)):
                p = 0.08 + 0.6 / (1 + np.exp(-0.2 * (w - 18 - 2 * ci)))
                stu = rng.random() < p
                use = ("students" if rng.random() < .6 else "both") if stu else "none"
                inten = ["little", "half", "most"][rng.choice(3, p=[.4, .3, .3])] if stu and rng.random() < .85 else ""
                dose = {"little": .15, "half": .5, "most": .85}.get(inten, .5)
                imp = ""
                if stu and rng.random() < .85:
                    eta = 1.0 * dose ** 2 / (dose ** 2 + .09) * 1.2 - .1
                    a = 1 / (1 + np.exp(-(-.8 - eta))); b = 1 / (1 + np.exp(-(.9 - eta))); u = rng.random()
                    imp = "hindered" if u < a else ("same" if u < b else "helped")
                task = str(rng.choice(["practice", "feedback", "quiz", "project", "assessment", "lesson_prep"], p=[.3, .2, .12, .1, .1, .18]))
                res = basis = ""
                if task in ("quiz", "project", "assessment") and rng.random() < .7:
                    res = str(rng.choice(["worse", "same", "better"], p=[.2, .5, .3]))
                    basis = "ai_free" if rng.random() < .3 else "usual"
                rows.append(dict(date=(dt.date(2025, 9, 1) + dt.timedelta(days=7 * w + int(rng.integers(0, 5)))).isoformat(), **{"class": f"P{ci+1} {subs[ci]}"}, grades="9-12" if ci % 2 else "6-8", subject=subs[ci], ai_use=use, student_understanding=imp, session_id=k + 1, task_type=task, ai_intensity=inten, result_vs_usual=res, result_basis=basis))
    df = pd.DataFrame(rows)
    for c in ("task_type", "ai_intensity", "result_vs_usual", "result_basis", "student_understanding"): df[c] = df[c].fillna("")
    return df.sort_values(["date", "class", "session_id"]).reset_index(drop=True)

def conv(df, **kw):
    cols = ["date", "class", "grades", "subject", "ai_use", "student_understanding", "session_id", "task_type", "ai_intensity", "result_vs_usual", "result_basis"]
    d = df[cols].copy(); d.columns = ["date", "cname", "grades", "subject", "ai_use", "und", "sid", "task", "inten", "res", "rb"]
    shift = kw.get("shift_days", 0); mw = kw.get("max_week")
    d["date"] = (pd.to_datetime(d["date"]) + pd.Timedelta(days=shift)).dt.strftime("%Y-%m-%d")
    if mw is not None:
        wk = (pd.to_datetime(d["date"]) - pd.to_datetime(d["date"]).min()).dt.days // 7; d = d[wk < mw]
    names = list(dict.fromkeys(d["cname"]))
    classes = [dict(id=f"c{i}", name=n, band=d[d.cname == n].grades.iloc[0], subject=d[d.cname == n].subject.iloc[0], ctx={}) for i, n in enumerate(names)]
    ent = []
    for i, r in enumerate(d.itertuples(index=False)):
        stu = r.ai_use in ("students", "both")
        ent.append(dict(id=f"e{i}", date=r.date, sid=int(r.sid), classId=f"c{names.index(r.cname)}", cname=r.cname, band=r.grades, subject=r.subject, use=r.ai_use, t=[], s=[], mins=None,
                        comp=(r.und or None) if stu else None, flag="none", note="", ts=1 + i, task=r.task or None, arr=[], amode=None, resolved="", tp="",
                        int=(r.inten or None) if stu else None, res=r.res or None, rb=(r.rb or None) if r.res else None))
    return dict(v=5, classes=classes, entries=ent, events=[], hintSeen=True)

if __name__ == "__main__":
    ws = S.generate_world(6501, n_teachers=6); nw = S.generate_world(6599, True, n_teachers=6)
    fx = {"rich8x52": conv(rich()), "struct40": conv(ws["sessions"][3]), "null40": conv(nw["sessions"][3]), "struct12": conv(ws["sessions"][3], max_week=12),
          "thin6": conv(ws["sessions"][3], max_week=6), "stale": conv(ws["sessions"][3], shift_days=-420), "struct24": conv(ws["sessions"][3], max_week=24)}
    for k, v in fx.items():
        json.dump(v, open(os.path.join(OUT, f"fx_{k}.json"), "w"), separators=(",", ":")); print(k, len(v["classes"]), len(v["entries"]))
