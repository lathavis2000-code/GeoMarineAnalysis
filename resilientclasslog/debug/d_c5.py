import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from rcl import prioritize as P
pd.set_option('display.width',250)
pp=P.PrioParams(); allm=[]
for s in (11,22,33,44,55):
    L=pd.read_csv(f"../data/seed_{s}/ai_class_log.csv"); tp=pd.read_csv(f"../data/seed_{s}/truth_practices.csv")
    t=P.practice_table(L,pp).merge(tp,on=P.CELL_KEYS)
    t['seed']=s; t['forced']=t.true_delta.eq(-0.6)
    allm.append(t)
T=pd.concat(allm); B=T[T.true_bleached]
B=B.assign(missed=~B.bleached, cat=np.where(B.forced,'planted(-0.6,r.9)','natural'))
print(B.groupby(['cat']).agg(n=('missed','size'),missed=('missed','sum'),untestable=('testable',lambda x:(~x).sum())).to_string())
M=B[B.testable & B.missed]
print("missed among testable by cat:",M.cat.value_counts().to_dict())
print("missed reasons: share<thr:",(M.ai_use_share<M.bleach_share_threshold).sum()," uc_shrunk>-0.4:",(M.uc_shrunk>-0.4).sum()," both:",((M.ai_use_share<M.bleach_share_threshold)&(M.uc_shrunk>-0.4)).sum(), "of",len(M))
print(M[['seed','task_type','subject','grade_band','cat','true_delta','true_student_rate','n_ai','ai_use_share','bleach_share_threshold','uc_mean','uc_shrunk']].round(2).head(30).to_string())
print("thr per seed:",T.groupby('seed').bleach_share_threshold.first().round(3).to_dict())
# expected uc for planted cells:
print("planted cells observed uc_mean (testable):",T[T.forced&T.testable].uc_mean.describe().round(2).to_dict(), "share:",T[T.forced&T.testable].ai_use_share.describe().round(2).to_dict())
print("true natural bleached delta range:",B[~B.forced].true_delta.describe().round(2).to_dict())
# false positives
FP=T[T.bleached&~T.true_bleached]; print("FP:\n",FP[['seed','task_type','subject','grade_band','true_delta','true_student_rate','uc_shrunk','ai_use_share']].round(2).to_string())
# detection by planted: planted-only recall
pl=T[T.forced&T.testable]; print("planted recall:",pl.bleached.mean(),len(pl))
nat=T[T.true_bleached&~T.forced&T.testable]; print("natural recall:",nat.bleached.mean(),len(nat))
# per-seed ai_use_share on planted and the confound 'ai_use_share' mixes p_any (policy) 
