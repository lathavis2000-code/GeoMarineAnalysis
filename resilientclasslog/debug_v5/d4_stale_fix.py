"""D4 prototype (NOT applied to src/): cell_stats with (a) restart of the history after a silent gap of >= GAP_RESTART teacher-weeks and
(b) optional `today_week` so a log that ended months ago is stale. Monkeypatches forecast_v5.cell_stats and runs the two failing
adversarial tests, then checks that gating is unchanged on dev worlds' teacher-origins (the registered evaluation path)."""
import sys, subprocess, numpy as np, pandas as pd
from rcl import forecast_v5 as F
GAP_RESTART = 4
_orig = F.cell_stats

def cell_stats_fixed(table, cell, t_now, today_week=None):
    t = table[table["week"] <= t_now]
    allw = sorted(set(int(x) for x in t["week"].unique()))
    start = 0                                       # first week of the current continuous run
    for a, b in zip(allw, allw[1:]):
        if b - a - 1 >= GAP_RESTART:
            start = b
    tt = t[t["week"] >= start]
    st = _orig(tt, cell, t_now)
    if today_week is not None and today_week - t_now > F.FC["G1"]["stale_weeks"]:
        st["fresh"] = False                         # log ended more than 3 weeks before "today"
    return st

if __name__ == "__main__":
    if sys.argv[1:] == ["tests"]:
        F.cell_stats = cell_stats_fixed
        import pytest
        sys.exit(pytest.main(["-q", "tests/adv_v5_python.py", "-k", "break_week or long_gap", "-p", "no:cacheprovider"]))
    # equivalence on generated data: old vs fixed rule for every teacher/cell/origin used by the evaluation
    from rcl import evaluate_v5 as E
    diff = tot = 0
    for name in ("seed_6001", "seed_6002", "null_seed_6099"):
        w = E.load_world_dir(f"data_v5/dev/{name}")
        for tid, tab in w["tables"].items():
            for o in (16, 20, 24, 28, 32):
                tn = o - 1
                for c in tab["cell"].unique():
                    a, b = _orig(tab[tab.week <= tn], c, tn), cell_stats_fixed(tab[tab.week <= tn], c, tn)
                    tot += 1; diff += int(any(a[k] != b[k] for k in ("weeks", "sessions", "fresh")))
    print("cells compared:", tot, " differing in weeks/sessions/fresh:", diff)
