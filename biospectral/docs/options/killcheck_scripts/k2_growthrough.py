"""K2: grow-through. (a) straight-pore tail statistics, (b) 3D layered pore-network percolation MC, (c) front timing. numpy only."""
import numpy as np, math, itertools
rng=np.random.default_rng(1)
def sig(cv): return math.sqrt(math.log(1+cv*cv))
def ppass(d50,cv,wc): s=sig(cv); return 0.5*math.erfc(math.log(wc/d50)/s/math.sqrt(2))
RHO=[1e4,1e6,1e8]   # cells/cm2 of challenge (UNVERIFIED sweep), dressing area 10 cm2
A=10.0
print("== (a) straight pores (track-etched-like): expected breakthrough seeds per dressing S = rho*A*eps*p_pass(count-weighted)")
print("eps=0.2; S<1e-3 ~ 'blocked'; columns: wc(um) | d50 | CV: log10 S at rho=1e6")
for wc in (0.3,0.4,0.52,0.65,0.75):
    print(" wc=%.2f"%wc)
    for d50 in (0.08,0.1,0.15,0.2,0.3):
        line=[]
        for cv in (0.1,0.2,0.3,0.5):
            p=ppass(d50,cv,wc); S=1e6*A*0.2*p
            line.append("%6.1f"%(math.log10(S) if S>0 else -99))
        print("   d50=%.2f  CV.1 .2 .3 .5 : %s"%(d50," ".join(line)))
# (b) network MC: directed bond-less site percolation, layers n, 3D lattice W x W, neighbours = self+4 lateral (5)
def f_reach(p,n,W=200,nbr=5):
    ok=rng.random((n,W,W))<p
    act=ok[-1].copy()   # backward from bottom
    for k in range(n-2,-1,-1):
        a=act.copy()
        if nbr>=5:
            a|=np.roll(act,1,0)|np.roll(act,-1,0)|np.roll(act,1,1)|np.roll(act,-1,1)
        act=a&ok[k]
        if not act.any(): return 0.0
    return act.mean()
print("\n== (b) 3D network: fraction of top sites connected to bottom through n layers of independent segments, p=P(seg width>=wc)")
print("n \\ p :",[0.1,0.2,0.3,0.4,0.5])
for n in (5,10,25,50,100):
    print("n=%3d"%n,["%.1e"%f_reach(p,n,W=150) for p in (0.1,0.2,0.3,0.4,0.5)])
print("(detection limit ~ 4e-5 for W=150; zero = below)")
# critical p for 5-neighbour directed 3D site perc ~ find where f(n=100) ~ 0.01
for p in (0.30,0.35,0.40,0.45): print(" p=%.2f f(n=100)=%.1e"%(p,f_reach(p,100,W=150)))
# union bound for small p: f <= p*(5p)^(n-1)
print("\nunion bound f<=p(5p)^(n-1) at p=0.1,n=25:",0.1*(0.5)**24)
# (b2) full network example with exponential-decay extrapolation below percolation threshold
def f_n(p,n):
    if p<1e-3: return p*(5*p)**(n-1)
    f1=f_reach(p,8,W=200); f2=f_reach(p,20,W=200)
    if f2>1e-4 and p>0.2: return f_reach(p,n,W=200)
    if f1>0 and f2>0:  # log-linear extrapolation in n
        return f2*(f2/f1)**((n-20)/12.0)
    return p*(5*p)**(n-1) if 5*p<1 else f1*0.0+1e-12
print("\n== (b2) network membrane: log10 S per 10 cm2 dressing, rho=1e6, eps_top=0.2 ; l=1um segments, L=50um (n=50); decay extrapolated (rough)")
for wc in (0.4,0.65):
  for d50 in (0.15,0.2,0.3,0.4):
    out=[]
    for cv in (0.1,0.2,0.3,0.5):
        p=ppass(d50,cv,wc); f=f_n(p,50); S=1e6*A*0.2*f
        out.append("%7.1f(p=%.0e)"%(math.log10(max(S,1e-99)),p))
    print(" wc=%.2f d50=%.2f CV .1 .2 .3 .5: %s"%(wc,d50," ".join(out)))
# (c) timing
print("\n== (c) front timing (cell length l0=2 um, path tortuosity 1.5, lag 2-8 h)")
print("A exponential column t=lag+td*log2(Lp/l0); B single-file linear t=lag+td*Lp/l0 (pessimistic for the bacteria)")
print(" L(um) td(h)  nutrient-slow x  | A (days)  B (days)")
for L in (10,50,100,200):
    for td in (0.5,2.0):
        for slow in (1,5):
            Lp=1.5*L; lag=2 if slow==1 else 8
            tA=(lag+td*slow*math.log2(Lp/2))/24; tB=(lag+td*slow*Lp/2)/24
            print(" %4d  %.1f   %d               | %.2f   %.2f"%(L,td,slow,tA,tB))
