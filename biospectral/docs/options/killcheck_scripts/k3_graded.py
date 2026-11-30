"""K3: toy 2-layer Pareto: graded vs uniform. Objectives: maximise wet O2 flux (and dry), minimise log10 S (straight-pore tail model, conservative)."""
import numpy as np, math
rng=np.random.default_rng(3)
R=8.314;T=310.
def sig(cv): return math.sqrt(math.log(1+cv*cv))
def pp(d50,cv,wc): return 0.5*math.erfc(math.log(wc/d50)/sig(cv)/math.sqrt(2))
def Dpore(r,Dm,M): DK=(2/3)*r*math.sqrt(8*R*T/(math.pi*M)); return 1/(1/Dm+1/DK)
cO2a=8.2; Dw=2.6e-9; cw=0.2; tau=3.0
def res(L,eps,d50,wet):  # series resistance s/m ... flux = c/R
    r=d50*1e-6/2
    return L*tau/(eps*Dw)*1.0 if wet else L*tau/(eps*Dpore(r,2e-5,0.032))
def design(d1,L1,e1,d2,L2,e2,cv,wc,rho=1e6,A=10.,stack=False,Z=10):
    S=rho*A*e1*pp(d1,cv,wc)
    if stack: S*=min(1.,e2*pp(d2,cv,wc)*Z)   # layer2 also tight: must find passable pore under/near layer1 pore (toy lateral reach Z)
    wet=cw/(res(L1,e1,d1,1)+res(L2,e2,d2,1)); dry=cO2a/(res(L1,e1,d1,0)+res(L2,e2,d2,0))
    return math.log10(max(S,1e-300)),wet,dry
def pareto(pts):  # minimise x0, maximise x1
    pts=sorted(pts,key=lambda t:(t[0],-t[1])); out=[];best=-1
    for x,y in pts:
        if y>best: out.append((x,y));best=y
    return out
def best_flux_at(front,target):  # max flux with logS<=target
    c=[y for x,y in front if x<=target]; return max(c) if c else 0.
for cv,wc in ((0.2,0.4),(0.3,0.4),(0.3,0.65)):
  for Lmin,label in ((5e-6,"free min thickness 5um"),(100e-6,"mechanical Ltot>=100um")):
    uni=[];grd=[];stk=[];uni_d=[];grd_d=[];stk_d=[]
    for _ in range(40000):
        d=10**rng.uniform(-1.3,-0.2); e=rng.uniform(0.05,0.5); L=10**rng.uniform(math.log10(Lmin),math.log10(300e-6))
        s,w,dr=design(d,L,e,d,0.0,e,cv,wc); uni.append((s,w)); uni_d.append((s,dr))
        d1=10**rng.uniform(-1.3,-0.2); e1=rng.uniform(0.05,0.5); L1=10**rng.uniform(math.log10(5e-6),math.log10(min(300e-6,max(Lmin,5e-6))))
        d2=10**rng.uniform(-0.5,0.5); e2=rng.uniform(0.05,0.5); L2=max(Lmin-L1,1e-6) if Lmin>5e-6 else 10**rng.uniform(-6,-3.5)
        s,w,dr=design(d1,L1,e1,d2,L2,e2,cv,wc); grd.append((s,w)); grd_d.append((s,dr))
        d2b=10**rng.uniform(-1.3,-0.2); e2b=rng.uniform(0.05,0.5)
        s,w,dr=design(d1,L1,e1,d2b,max(Lmin-L1,1e-6) if Lmin>5e-6 else L1,e2b,cv,wc,stack=True); stk.append((s,w)); stk_d.append((s,dr))
    pu,pg,ps=pareto(uni),pareto(grd),pareto(stk)
    print("\nCV=%.1f wc=%.2f um | %s"%(cv,wc,label))
    for tg in (-6,-3,0):
        print("  target log10S<=%3d: best WET O2 flux  uniform %.2e | graded(tight skin+open support) %.2e | stacked tight layers %.2e"%(tg,best_flux_at(pu,tg),best_flux_at(pg,tg),best_flux_at(ps,tg)))
    pud,pgd=pareto(uni_d),pareto(grd_d)
    print("  DRY O2 flux @-6: uniform %.2e graded %.2e"%(best_flux_at(pud,-6),best_flux_at(pgd,-6)))
