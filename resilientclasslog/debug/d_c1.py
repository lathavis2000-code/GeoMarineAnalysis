import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from rcl.arr import classify_arr, ARRParams
pd.set_option('display.width',250)
p=ARRParams()
allr=[]
for s in (11,22,33,44,55):
    L=pd.read_csv(f"../data/seed_{s}/ai_class_log.csv"); T=pd.read_csv(f"../data/seed_{s}/truth_classrooms.csv")
    f=classify_arr(L,p).merge(T,on='classroom_id',suffixes=('','_t'))
    f['seed']=s; allr.append(f)
F=pd.concat(allr)
print("== AVOID truth positives (n=%d): failure reasons"%F.avoid.sum())
A=F[F.avoid]
def why_A(r):
    if r.policy=='ban': return 'ban_excluded'
    if r.n_foundational<p.min_foundational: return 'n_found<4'
    if not r.A_score>=p.avoid_min_aifree: return 'A_score<.7'
    if not r.A_contrast>=p.avoid_min_contrast: return 'contrast<.3'
    return 'detected'
print(A.apply(why_A,axis=1).value_counts())
print("avoid truth in ban:",(A.policy=='ban').mean(), " n_found median avoid/non:",A.n_foundational.median(),F[~F.avoid].n_foundational.median())
print("A_score among avoid non-ban:",A[A.policy!='ban'].A_score.describe().round(2).to_dict())
# A_score in ban avoiders
print("ban avoid A_score:",A[A.policy=='ban'].A_score.describe().round(2).to_dict())
# false positive A
print("A false positives:",F[F.is_A&~F.avoid][['seed','policy','n_foundational','A_score','A_contrast']].to_string())
print("\n== RESIST truth positives (n=%d)"%F.resist.sum())
Rr=F[F.resist]
def why_R(r):
    if r.n_assessment<p.min_assess: return 'n_assess<4'
    if not r.redesign_share>=p.resist_min_redesign: return 'redesign<.6'
    if not (np.isnan(r.hold_gap) or r.hold_gap>=-p.resist_hold_tol): return 'hold_fail'
    return 'detected'
print(Rr.apply(why_R,axis=1).value_counts())
print("n_assess median resist/non:",Rr.n_assessment.median(),F[~F.resist].n_assessment.median(), " n_assess dist resist:",Rr.n_assessment.describe().round(1).to_dict())
print("R false pos:",(F.is_R&~F.resist).sum())
print("\n== RECOVER truth positives (n=%d)"%F.recover.sum())
Q=F[F.recover]
def why_C(r):
    if r.n_episodes<1: return 'no_episode'
    if not r.failure_log_rate>=p.rec_min_log_rate: return 'lograte<.6'
    if not r.trial_rate>=p.rec_min_trial_rate: return 'trial<.2'
    if not (np.isnan(r.median_days) or r.median_days<=p.rec_max_median_days): return 'days>10'
    return 'detected'
print(Q.apply(why_C,axis=1).value_counts())
print("episodes dist recover:",Q.n_episodes.value_counts().sort_index().to_dict())
print("trial_rate recover:",Q.trial_rate.describe().round(2).to_dict())
print("median_days recover:",Q.median_days.describe().round(1).to_dict(), " non:",F[~F.recover].median_days.describe().round(1).to_dict())
print("ban share among recover:",(Q.policy=='ban').mean())
# among those with >=1 episode: recall
Q1=Q[Q.n_episodes>=1]; print("recall among >=1 episode:",Q1.is_Rec.mean(), len(Q1),len(Q))
print("Rec false pos:",(F.is_Rec&~F.recover).sum())
# upper bound macro-F1 if only 'no evidence' ones missed
