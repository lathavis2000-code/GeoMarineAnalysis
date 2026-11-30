import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from scipy import stats
from rcl import resilience as R
rows=[]
for s in (11,22,33,44,55,'null_99'):
    d=f"../data/seed_{s}" if s!='null_99' else "../data/null_seed_99"
    L=pd.read_csv(d+"/ai_class_log.csv"); T=pd.read_csv(d+"/truth_classrooms.csv").set_index('classroom_id')
    C=R.components(L); sc=R.score(C)
    th=T.theta.reindex(C.classroom_id).values
    r={'seed':s,'score':stats.spearmanr(sc,th)[0]}
    for k in R.COMPS: r[k]=stats.spearmanr(C[k],th)[0]
    # adjusted U: residualize raw per-entry understanding for grade, subject, iep, pressure, then classroom mean
    L=L.copy(); L['pi']=(L.testing_pressure+L.prep_deficit)/2
    X=pd.get_dummies(L[['grade_band','subject']],drop_first=True).astype(float); X['iep']=L.iep_share; X['pi']=L.pi
    ok=L.understanding.notna()
    Xo=np.c_[np.ones(ok.sum()),X[ok].values]; b=np.linalg.lstsq(Xo,L.understanding[ok].values,rcond=None)[0]
    res=L.understanding[ok]-Xo@b
    adj=res.groupby(L.classroom_id[ok]).mean().reindex(C.classroom_id).values
    r['U_adj']=stats.spearmanr(adj,th)[0]
    # adjust also for district pressure*(1.2-theta) is theta-dependent so skip
    # raw U only on non-AI entries (remove delta/AI effect)
    na=L[(L.ai_user=='none')&ok]; m=na.groupby('classroom_id').understanding.mean().reindex(C.classroom_id)
    r['U_noAI']=stats.spearmanr(m,th,nan_policy='omit')[0]
    # variance share: sd of theta
    r['sd_theta']=T.theta.std(); r['n_entries_med']=C.n_entries.median()
    # W driven by district pressure
    dist=L.groupby('classroom_id').prep_deficit.mean().reindex(C.classroom_id)
    r['rho_prep_theta']=stats.spearmanr(dist,th)[0]; r['rho_W_prep']=stats.spearmanr(C.W,dist)[0]
    r['frac_ep0']=(C.n_episodes_observed==0).mean()
    rows.append(r)
pd.set_option('display.width',250); print(pd.DataFrame(rows).round(3).to_string())
