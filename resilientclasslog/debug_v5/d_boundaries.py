"""Which gate/parity boundaries do the existing parity tables actually sit on? (explains the 3 unexercised mutations + G3).
Scans adv_v5_ref.json, ref_v5.json and golden_v5.json tables. Read-only. SYNTHETIC."""
import json, collections, numpy as np, pandas as pd
from rcl import forecast_v5 as F
sess, weeks, trainw, drift = collections.Counter(), collections.Counter(), collections.Counter(), 0
ncells = 0; w80 = []
for path in ("app_tests/adv_v5_cases/adv_v5_ref.json", "app_tests/cases/ref_v5.json", "tests/golden_v5/golden_v5.json"):
    for c in json.load(open(path))["cases"]:
        t = pd.DataFrame(c["table"], columns=c["columns"]) if not isinstance(c["table"], dict) else pd.DataFrame(c["table"])
        if "cell" not in t.columns: continue
        for cell in t.cell.unique():
            st = F.cell_stats(t, cell, c["t_now"]); ncells += 1
            sess[st["sessions"]] += 1; weeks[st["weeks"]] += 1
print("cells scanned:", ncells)
print("cells with sessions in 38..42:", {k: sess[k] for k in range(38, 43)}, " (G1 ua_sessions = 40: need 39 AND 40 present, mutation 40->41 flips only a cell with exactly 40)")
print("cells with weeks in 10..14:", {k: weeks[k] for k in range(10, 15)}, " (G1 ua_weeks = 12)")
# refine: cells where every OTHER U-A condition holds, so the sessions threshold is the deciding one
import copy
hit = []
for path in ("app_tests/adv_v5_cases/adv_v5_ref.json", "app_tests/cases/ref_v5.json", "tests/golden_v5/golden_v5.json"):
    for c in json.load(open(path))["cases"]:
        t = pd.DataFrame(c["table"], columns=c["columns"]) if not isinstance(c["table"], dict) else pd.DataFrame(c["table"])
        if "cell" not in t.columns: continue
        for cell in t.cell.unique():
            st = F.cell_stats(t, cell, c["t_now"])
            if st["weeks"] >= 12 and st["fresh"] and 39 <= st["sessions"] <= 41: hit.append((path.split("/")[-1], cell, st["sessions"]))
print("cells where sessions is the deciding G1 term (weeks>=12 & fresh & 39..41 sessions):", hit or "NONE -> mutation 40->41 cannot be seen")
