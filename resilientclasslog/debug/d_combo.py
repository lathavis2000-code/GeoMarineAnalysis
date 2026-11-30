import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from dataclasses import replace
from scipy import stats
from sklearn.metrics import roc_auc_score
from rcl.arr import classify_arr, ARRParams, classroom_features
from rcl import generate as G
p0=ARRParams()
def prf(pred,true):
    pred=np.asarray(pred,bool);true=np.asarray(true,bool);tp=(pred&true).sum()
    pr=tp/pred.sum() if pred.sum() else 0; rc=tp/true.sum() if true.sum() else 0
    return 2*pr*rc/(pr+rc) if pr+rc else 0, pr, rc
def evalset(seeds, null=False):
    out=[]
    for s in seeds:
        L,tc,_=G.generate(seed=s,null=null)
        f=classify_arr(L,p0).merge(tc,on='classroom_id',suffixes=('','_t'))
        f['seed']=s; f['n_ai_rep']=L[L.ai_user!='none'].groupby('classroom_id').size().reindex(f.classroom_id).values
        out.append(f)
    return pd.concat(out)
S=evalset(range(101,121))
def report(name,A,Rr,C,df=S):
    f=[prf(x,t) for x,t in ((A,df.avoid),(Rr,df.resist),(C,df.recover))]
    print(f"{name:55s} F1 A/R/Rec {f[0][0]:.2f}/{f[1][0]:.2f}/{f[2][0]:.2f} macro {np.mean([x[0] for x in f]):.3f}  prec {f[0][1]:.2f}/{f[1][1]:.2f}/{f[2][1]:.2f} rec {f[0][2]:.2f}/{f[1][2]:.2f}/{f[2][2]:.2f}")

S=evalset(range(101,121))
R_=(S.n_assessment>=3)&(S.redesign_share>=.6)
C_=(S.n_ai_rep>=10)&(S.trial_rate>=.2)&((S.n_episodes==0)|((S.failure_log_rate>=.6)&(S.median_days.isna()|(S.median_days<=10))))
C2=(S.n_ai_rep>=10)&(S.trial_rate>=.2)
report("COMBO: R no-hold n>=3 + Rec trial>=.2 n_ai>=10",S.is_A,R_,C2,S)
report("COMBO hybrid rec",S.is_A,R_,C_,S)
N=evalset(range(201,211),null=True)
R_n=(N.n_assessment>=3)&(N.redesign_share>=.6); C_n=(N.n_ai_rep>=10)&(N.trial_rate>=.2)
print("null flag rates combo R,Rec:",R_n.mean().round(3),C_n.mean().round(3))
