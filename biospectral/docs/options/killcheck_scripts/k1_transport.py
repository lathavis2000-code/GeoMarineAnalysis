"""K1: O2 and water-vapour transport through a thin porous skin (dry gas pores vs wet pores). numpy only."""
import numpy as np, itertools
R=8.314; T=310.0
def knudsen(r,M): return (2/3)*r*np.sqrt(8*R*T/(np.pi*M))
def bosanquet(Dm,r,M): return 1/(1/Dm+1/knudsen(r,M))
def renkin(lam): # Renkin 1954 form; coefficients from memory, NOT verified (search did not show them)
    lam=np.clip(lam,0,0.99); return (1-lam)**2*(1-2.104*lam+2.09*lam**3-0.95*lam**5)
DO2_air=2.0e-5; DH2O_air=2.5e-5   # textbook values, not searched
DO2_w=2.6e-9; cO2_w=0.2           # m2/s ; mol/m3 at 37C air-sat (textbook, not searched)
cO2_air=0.21*101325/(R*T)         # 8.2 mol/m3
cH2O_sat=44.0                      # g/m3 at 37C
rows=[]
L_s=[10e-6,30e-6,100e-6]; eps_s=[0.05,0.2,0.5]; r_s=[0.05e-6,0.1e-6,0.2e-6,0.4e-6]; tau_s=[1.5,3,5]
JO2_dry=[];JO2_wet=[];MV=[];hind=[]
for L,eps,r,tau in itertools.product(L_s,eps_s,r_s,tau_s):
    Dg=bosanquet(DO2_air,r,0.032); Dv=bosanquet(DH2O_air,r,0.018)
    jd=eps/tau*Dg*cO2_air/L
    hw=renkin(0.17e-9/r)  # O2 radius ~0.17 nm
    jw=eps/tau*hw*DO2_w*cO2_w/L
    # MVTR with external boundary layer delta=2 mm in series (EN13726-like cell, sweep below)
    dc=35.0; Rm=L*tau/(eps*Dv); out={}
    for dl in (1e-3,2e-3,5e-3):
        Rb=dl/DH2O_air; out[dl]=dc/(Rm+Rb)*86400
    rows.append((L,eps,r,tau,jd,jw,out[2e-3],out[5e-3],out[1e-3],hw))
a=np.array(rows)
names=['L','eps','r','tau','JO2dry','JO2wet','MVTR_2mm','MVTR_5mm','MVTR_1mm','renkin']
def q(x): return f"min {x.min():.3g}  median {np.median(x):.3g}  max {x.max():.3g}"
print("O2 flux dry pores [mol/m2/s]:",q(a[:,4]))
print("O2 flux wet pores [mol/m2/s]:",q(a[:,5]))
print("MVTR dry [g/m2/day], 2mm ext BL:",q(a[:,6])," 5mm BL:",q(a[:,7]))
print("Renkin hindrance for O2/H2O (lambda~1e-3):",q(a[:,9]))
# worst case: L=100um eps=.05 r=.05um tau=5
w=a[(a[:,0]==100e-6)&(a[:,1]==0.05)&(a[:,2]==0.05e-6)&(a[:,3]==5)][0]
print("worst corner (100um,eps .05,r .05um,tau 5): O2dry %.3g O2wet %.3g MVTR(5mm BL) %.3g"%(w[4],w[5],w[7]))
# demand sweep: Q [mol/m3/s] * h [m] (UNVERIFIED: whole-body avg 3.5 mL O2/kg/min ~ 2.6e-3 mol/m3/s; h 0.2-2 mm)
D=[Q*h for Q in (1e-4,2.6e-3,1e-2) for h in (2e-4,1e-3,2e-3)]
print("O2 demand if ALL from topical [mol/m2/s]:",["%.1e"%d for d in sorted(D)])
# reference: uncovered wound with exudate film delta
for dl in (1e-4,5e-4,1e-3):
    print("uncovered wound O2 flux through water film %g um: %.2e"%(dl*1e6,DO2_w*cO2_w/dl))
# margin tables
dem=2.6e-3*1e-3
print("fraction of (L,eps,r,tau) combos with dry O2 flux >=10x demand(2.6e-6):",np.mean(a[:,4]>=10*dem))
print("fraction with wet O2 flux >=1x / >=10x demand:",np.mean(a[:,5]>=dem),np.mean(a[:,5]>=10*dem))
print("fraction MVTR(5mm BL)>=2000 / >=5000 g/m2/d:",np.mean(a[:,7]>=2000),np.mean(a[:,7]>=5000))
for r in r_s:
    s=a[a[:,2]==r]; print("r=%.2f um: dry O2 median %.2e, wet O2 median %.2e, MVTR5mm median %.0f"%(r*1e6,np.median(s[:,4]),np.median(s[:,5]),np.median(s[:,7])))
# Laplace entry pressure for hydrophobic dry pores
for r in r_s: print("entry pressure r=%.2f um, gamma .05-.07, theta 110: %.1f-%.1f bar"%(r*1e6,2*0.05*0.34/r/1e5,2*0.07*0.34/r/1e5))
