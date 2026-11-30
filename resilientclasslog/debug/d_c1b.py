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
print("== AUCs on held-out 20 seeds (truth vs observable)")
print("recover: trial_rate AUC",round(roc_auc_score(S.recover,S.trial_rate.fillna(0)),3)," n_episodes AUC",round(roc_auc_score(S.recover,S.n_episodes),3),
 " median_days AUC(neg, where obs)",round(roc_auc_score(S.recover[S.median_days.notna()],-S.median_days.dropna()),3))
print("avoid: A_score AUC",round(roc_auc_score(S.avoid,S.A_score.fillna(0)),3)," contrast AUC",round(roc_auc_score(S.avoid,S.A_contrast.fillna(0)),3))
print("resist: redesign AUC",round(roc_auc_score(S.resist,S.redesign_share.fillna(0)),3))
print("share of classrooms n_assess<4:",(S.n_assessment<4).mean().round(3)," n_found<4:",(S.n_foundational<4).mean().round(3),"no ep:",(S.n_episodes==0).mean().round(3))
def report(name,A,Rr,C,df=S):
    f=[prf(x,t) for x,t in ((A,df.avoid),(Rr,df.resist),(C,df.recover))]
    print(f"{name:55s} F1 A/R/Rec {f[0][0]:.2f}/{f[1][0]:.2f}/{f[2][0]:.2f} macro {np.mean([x[0] for x in f]):.3f}  prec {f[0][1]:.2f}/{f[1][1]:.2f}/{f[2][1]:.2f} rec {f[0][2]:.2f}/{f[1][2]:.2f}/{f[2][2]:.2f}")
report("CURRENT",S.is_A,S.is_R,S.is_Rec)
# avoidance: no ban exclusion
A_nb=(S.n_foundational>=4)&(S.A_score>=.7)&(S.A_contrast>=.3)
report("A: drop ban exclusion",A_nb,S.is_R,S.is_Rec)
# resistance w/o hold
R_nh=(S.n_assessment>=4)&(S.redesign_share>=.6)
report("R: drop hold test",S.is_A,R_nh,S.is_Rec)
R_n2=(S.n_assessment>=2)&(S.redesign_share>=.6)
report("R: drop hold, n_assess>=2",S.is_A,R_n2,S.is_Rec)
R_n3=(S.n_assessment>=3)&(S.redesign_share>=.6)
report("R: drop hold, n_assess>=3",S.is_A,R_n3,S.is_Rec)
# recovery: trial-rate only w/ enough AI entries
for thr in (.15,.2,.25):
    for nmin in (10,15):
        C=(S.n_ai_rep>=nmin)&(S.trial_rate>=thr)
        report(f"Rec: trial_rate>={thr}, n_ai>={nmin} (no episode req)",S.is_A,S.is_R,C)
C_hyb=(S.n_ai_rep>=10)&(S.trial_rate>=.2)&((S.n_episodes==0)|((S.failure_log_rate>=.6)&(S.median_days.isna()|(S.median_days<=10))))
report("Rec: hybrid (trial>=.2,n_ai>=10, episodes optional)",S.is_A,S.is_R,C_hyb)
# FP on non-recoverers in null for hybrid
N=evalset(range(201,211),null=True)
print("\n== NULL (10 seeds 201-210) flag rates: current A/R/Rec",N.is_A.mean().round(3),N.is_R.mean().round(3),N.is_Rec.mean().round(3))
Nh=(N.n_ai_rep>=10)&(N.trial_rate>=.2)&((N.n_episodes==0)|((N.failure_log_rate>=.6)&(N.median_days.isna()|(N.median_days<=10))))
print("null hybrid recovery flag rate",Nh.mean().round(3)," null R n>=2 no hold:",((N.n_assessment>=2)&(N.redesign_share>=.6)).mean().round(3), " null A no ban excl:",((N.n_foundational>=4)&(N.A_score>=.7)&(N.A_contrast>=.3)).mean().round(3))
print("null FP-A n_found dist:",N[N.is_A].n_foundational.value_counts().sort_index().to_dict(), " policies:",N[N.is_A].policy.value_counts().to_dict())
# Fisher test approach for avoidance
def fisher_p(r):
    return np.nan
