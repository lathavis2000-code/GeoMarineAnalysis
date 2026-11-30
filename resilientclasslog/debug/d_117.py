import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from rcl import prioritize as P, generate as G
pp=P.PrioParams()
L,tc,tp=G.generate(seed=117)
t=P.practice_table(L,pp); sel=P.select_portfolio(t,'roi',.3,True,.5)
o=sel.merge(tp,on=P.CELL_KEYS)
print(len(L), t.testable.sum(), t.eligible.sum(), sel.selected.sum(), 'bleached flagged',t.bleached.sum(),'true bleached',tp.true_bleached.sum())
print(tc.district_policy.value_counts().to_dict())
print(L.groupby('district_policy').size().to_dict())
print("n_ai per cell median",t.n_ai.median(), "selected true_roi mean",o.true_roi[o.selected].mean(), "oracle top59 mean", tp.true_roi.nlargest(59).mean())
print(o[o.selected].reason.value_counts().to_dict())
print(o[o.selected].sort_values('true_roi').head(8)[['task_type','subject','grade_band','true_roi','true_delta','true_student_rate','n_ai','uc_shrunk','reason']].round(2).to_string())
