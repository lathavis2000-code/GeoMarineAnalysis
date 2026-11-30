import sys; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from scipy import stats
from rcl import resilience as R
out=[]
for s in (11,22,33,44,55):
    L=pd.read_csv(f"../data/seed_{s}/ai_class_log.csv"); T=pd.read_csv(f"../data/seed_{s}/truth_classrooms.csv").set_index('classroom_id')
    C=R.components(L); th=T.theta.reindex(C.classroom_id).values
    L['pi']=(L.testing_pressure+L.prep_deficit)/2
    X=pd.get_dummies(L[['grade_band','subject']],drop_first=True).astype(float); X['iep']=L.iep_share
    ok=L.understanding.notna(); Xo=np.c_[np.ones(ok.sum()),X[ok].values]
    b=np.linalg.lstsq(Xo,L.understanding[ok].values,rcond=None)[0]
    res=L.understanding[ok]-Xo@b
    adj=res.groupby(L.classroom_id[ok]).mean().reindex(C.classroom_id).values
    Uadj=(adj-adj.mean())/adj.std()
    z=lambda x:(x-np.nanmean(x))/np.nanstd(x)
    r={'seed':s}
    sc=lambda w:stats.spearmanr(sum(w[k]*z(C[k].values) for k in w),th)[0]
    r['default_z']=sc({'U':.35,'S':.25,'W':.2,'R':.2})
    r['noW']=sc({'U':.35,'S':.25,'R':.2})
    r['U+R']=sc({'U':.35,'R':.2})
    r['Uadj_only']=stats.spearmanr(adj,th)[0]
    r['Uadj+R']=stats.spearmanr(z(adj)*.35+z(C.R.values)*.2,th)[0]
    # SNR for S slope: mean sd of pi within classroom and slope SE
    sd_pi=L.groupby('classroom_id').pi.std().mean()
    r['within_sd_pi']=sd_pi
    r['rho_slope_theta']=stats.spearmanr(C.slope_pressure,th,nan_policy='omit')[0]
    r['frac_slope_nan']=C.slope_pressure.isna().mean()
    # W/S ceiling: corr theta vs time saved mean
    r['rho_Rcorr_recoverFlag']=stats.spearmanr(C.R,T.recover.reindex(C.classroom_id).astype(int))[0]
    out.append(r)
print(pd.DataFrame(out).round(3).to_string())
