"""Post-run reporting only: reads results_v4/eval/*/metrics.json, writes figures and CI table. No tuning."""
import json, numpy as np, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
S=[5101,5102,5103,5104,5105]; R="results_v4/eval/"
M={s:json.load(open(f"{R}seed_{s}/metrics.json")) for s in S}
T=2.776
def ci(x):
    x=np.array(x,float); m=x.mean(); h=T*x.std(ddof=1)/np.sqrt(len(x)); return m,m-h,m+h
def get(sel,met):
    if met=="jac": return [M[s][sel]["jaccard"] for s in S]
    if met=="cap": return [M[s][sel]["captured"] for s in S]
    if met=="stab": return [M[s]["blocked"][sel]["stability"] for s in S]
    if met=="held": return [M[s]["blocked"][sel]["heldout_roi"] for s in S]
out=[]
for met in ["jac","cap","held","stab"]:
    for sel in ["v4","v3","naive"]:
        m,l,h=ci(get(sel,met)); out.append((met,sel,m,l,h))
    if met in("jac","cap"):
        r=[M[s]["random"]["jaccard" if met=="jac" else "captured"]["mean"] for s in S]; m,l,h=ci(r); out.append((met,"random",m,l,h))
    for o in ["v3","naive"]:
        d=np.array(get("v4",met))-np.array(get(o,met)); m,l,h=ci(d); out.append((met,"v4-"+o,m,l,h))
for o in out: print("%-5s %-9s %+.3f  (%+.3f..%+.3f)"%o)
json.dump(out,open(R+"ci_table.json","w"))
col={"v4":"#1b6ca8","v3":"#d98324","naive":"#7a7a7a","random":"#b9b9b9"}
tag="SYNTHETIC DATA (seeds 5101-5105; generator is ours)"
# fig1 paired per seed
fig,ax=plt.subplots(1,4,figsize=(14,3.8))
for a,(met,t) in zip(ax,[("jac","Oracle Jaccard"),("cap","Captured-ROI fraction"),("held","Held-out-classroom ROI (SD)"),("stab","Split-half stability")]):
    for sel in ["v4","v3","naive"]:
        a.plot(range(5),get(sel,met),"o-",color=col[sel],label=sel)
    if met in("jac","cap"):
        a.plot(range(5),[M[s]["random"]["jaccard" if met=="jac" else "captured"]["p95"] for s in S],"--",color=col["random"],label="random p95")
    if met=="jac": a.axhline(.47,color="k",ls=":",lw=1); a.axhline(.5,color="r",ls=":",lw=1)
    a.set_xticks(range(5)); a.set_xticklabels(S,fontsize=7); a.set_title(t,fontsize=9)
ax[0].legend(fontsize=7); fig.suptitle(tag+": per-seed paired results (dotted: noise ceiling 0.47, C4 0.50)",fontsize=10,color="firebrick")
fig.tight_layout(); fig.savefig(R+"figs/fig1_paired_per_seed.png",dpi=130); plt.close()
# fig2 diff CI vs margins
fig,ax=plt.subplots(figsize=(7,3.8))
rows=[("Q1 Jaccard","jac",.05),("Q2 captured","cap",.05),("Q3 held-out ROI","held",.05),("Q4 stability","stab",.03)]
for i,(n,met,thr) in enumerate(rows):
    for j,(o,c) in enumerate([("v3","#d98324"),("naive","#7a7a7a")]):
        d=np.array(get("v4",met))-np.array(get(o,met)); m,l,h=ci(d); y=i+0.15*(j-.5)
        ax.errorbar(m,y,xerr=[[m-l],[h-m]],fmt="o",color=c,label=("v4 minus "+o) if i==0 else None,capsize=3)
    ax.plot([thr,thr],[i-.3,i+.3],"r-",lw=1.5)
ax.axvline(0,color="k",lw=.8); ax.set_yticks(range(4)); ax.set_yticklabels([r[0] for r in rows]); ax.invert_yaxis()
ax.set_title(tag+"\nv4 minus comparator, 95% t-CI (n=5); red tick = registered margin vs v3",fontsize=8,color="firebrick"); ax.legend(fontsize=7)
fig.tight_layout(); fig.savefig(R+"figs/fig2_difference_cis.png",dpi=130); plt.close()
# fig3 ladder
fig,ax=plt.subplots(figsize=(7,3.6))
lad=[("random+constraints",np.mean([M[s]["random"]["jaccard"]["mean"] for s in S])),("naive time-only",np.mean(get("naive","jac"))),("v3",np.mean(get("v3","jac"))),("v4 (as run)",np.mean(get("v4","jac"))),("v4 flex (variant)",np.mean([M[s]["variants"]["flex"]["jaccard"] for s in S]))]
ax.barh([l for l,_ in lad],[v for _,v in lad],color=["#b9b9b9","#7a7a7a","#d98324","#1b6ca8","#8fb8d8"])
ax.axvline(.47,color="k",ls=":"); ax.text(.472,4.35,"noise ceiling 0.47 (est.)",fontsize=7)
ax.axvline(.5,color="r",ls=":"); ax.text(.502,3.6,"C4 0.50",fontsize=7,color="r")
for i,(l,v) in enumerate(lad): ax.text(v+.005,i,"%.3f"%v,va="center",fontsize=8)
ax.invert_yaxis(); ax.set_xlim(0,.62); ax.set_xlabel("mean oracle Jaccard, 5 seeds")
ax.set_title(tag,fontsize=8,color="firebrick"); fig.tight_layout(); fig.savefig(R+"figs/fig3_ceiling_ladder.png",dpi=130)
