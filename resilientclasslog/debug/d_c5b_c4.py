import sys,time; sys.path.insert(0,'../src')
import numpy as np, pandas as pd
from rcl import prioritize as P, baselines as B, evaluate as E, generate as G
from rcl.schema import STUDENT_AI
pp=P.PrioParams()
def alt_bleach(L,t,thr_r=0.5,uc=-0.4,min_n=5):
    ai=L[L.ai_user!='none']
    g=ai.groupby(P.CELL_KEYS).apply(lambda x:(x.ai_user.isin(STUDENT_AI)).mean(),include_groups=False).rename('r_hat')
    t=t.merge(g.reset_index(),on=P.CELL_KEYS,how='left')
    t['alt_bleached']=t.testable&(t.r_hat>=thr_r)&(t.uc_shrunk<=uc)
    return t
def prf(pred,true):
    tp=(pred&true).sum(); return (tp/pred.sum() if pred.sum() else np.nan, tp/true.sum() if true.sum() else np.nan)
res=[]
def run(seed,src=None):
    L,tc,tp=G.generate(seed=seed)
    t=P.practice_table(L,pp); t=alt_bleach(L,t)
    o=t.merge(tp,on=P.CELL_KEYS); te=o.testable
    pa=prf(o.bleached[te].values,o.true_bleached[te].values); pb=prf(o.alt_bleached[te].values,o.true_bleached[te].values)
    sel=P.select_portfolio(t,'roi',pp.frac,True,pp.min_share)
    masks,draws=B.all_baselines(sel.drop(columns=['selected','reason']),pp,50,seed)
    pe={n:E.portfolio_eval(m,t,tp,pp) for n,m in masks.items()}
    d=dict(seed=seed,prec_cur=pa[0],rec_cur=pa[1],prec_alt=pb[0],rec_alt=pb[1],
      gain_pipe=pe['pipeline']['gain_captured'],gain_naive=pe['naive_time_only']['gain_captured'],
      gain_tc=pe['time_only_constrained']['gain_captured'],gain_unc=pe['pipeline_unconstrained']['gain_captured'],
      corr_time_delta=np.corrcoef(tp.true_time,tp.true_delta)[0,1],
      corr_time_roi=np.corrcoef(tp.true_time,tp.true_roi)[0,1])
    # ceiling: oracle time-only (true_time ranks) gain
    o2=tp.copy(); o2['eligible']=~o2.true_bleached
    ms=P.select_portfolio(o2.assign(tt=o2.true_time),'tt',pp.frac,False,pp.min_share,eligible_col=None)
    d['gain_true_time_only']=o2.true_roi[ms.selected.values].mean()/pe['pipeline']['oracle_mean_true_roi']
    return d
t0=time.time()
for s in [11,22,33,44,55]+list(range(101,121)): res.append(run(s))
R=pd.DataFrame(res); pd.set_option('display.width',250); print(R.round(3).to_string()); print(time.time()-t0)
R['beat']=R.gain_pipe>R.gain_naive; R['beat_tc']=R.gain_pipe>R.gain_tc; R['beat_unc']=R.gain_unc>R.gain_naive
for name,sub in (('original5',R.iloc[:5]),('heldout20',R.iloc[5:])):
    print(name,sub[['prec_cur','rec_cur','prec_alt','rec_alt','gain_pipe','gain_naive','gain_tc','gain_unc','gain_true_time_only','corr_time_delta','corr_time_roi']].mean().round(3).to_dict(),
      'beat naive',sub.beat.sum(),'/',len(sub),'beat tc',sub.beat_tc.sum(),'unc>naive',sub.beat_unc.sum(), 'mean diff pipe-naive',(sub.gain_pipe-sub.gain_naive).mean().round(4),'sd',(sub.gain_pipe-sub.gain_naive).std().round(4))
R.to_csv('c4_c5_multiseed.csv',index=False)
