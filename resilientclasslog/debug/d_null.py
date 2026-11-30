import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from rcl.arr import classify_arr
from rcl import prioritize as P
from scipy import stats
L=pd.read_csv('../data/null_seed_99/ai_class_log.csv')
f=classify_arr(L)
print(f[f.is_A][['classroom_id','policy','n_foundational','A_score','none_elsewhere','A_contrast']].round(2).to_string())
# how many classrooms are even eligible to be flagged, and chance of A_score>=.7 & contrast>=.3 under their own pooled none rate
el=f[(f.n_foundational>=4)&(f.policy!='ban')]; print('eligible nonban n_found>=4:',len(el),' flagged:',el.is_A.sum())
# binomial p of observing found AI-free count under classroom's own 'other' none share
from scipy.stats import fisher_exact
pv=[]
for cid,g in L.groupby('classroom_id'):
    fo=g[g.task_type=='foundational_skill_work']; ot=g[g.task_type!='foundational_skill_work']
    a=((fo.ai_user=='none')&~(fo.time_saved_min>=10)).sum(); b=len(fo)-a; c=(ot.ai_user=='none').sum(); d=len(ot)-c
    pv.append((cid,fisher_exact([[a,b],[c,d]],alternative='greater')[1] if len(fo)>=4 else np.nan))
pv=pd.DataFrame(pv,columns=['classroom_id','p']).merge(f[['classroom_id','is_A']])
print('Fisher p of flagged:',pv[pv.is_A].p.round(3).tolist(),' number of tested classrooms',pv.p.notna().sum(),' expected FP at p<.05',round(.05*pv.p.notna().sum(),1))
t=P.practice_table(L); b=t[t.bleached]; print(b[['task_type','subject','grade_band','n_ai','n_entries','ai_use_share','bleach_share_threshold','uc_mean','uc_shrunk']].round(2).to_string())
# null expectation: number of cells with share>=thr and uc_shrunk<=-.4 across 20 null seeds
from rcl import generate as G
cnt=[]
for s in range(301,321):
    Ln,_,_=G.generate(seed=s,null=True); cnt.append(P.practice_table(Ln).bleached.sum())
print('null bleached flags over 20 null seeds (of 196 cells):',cnt,' mean',np.mean(cnt),' rate',np.mean(cnt)/196)
