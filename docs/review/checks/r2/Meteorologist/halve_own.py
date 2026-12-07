import numpy as np, math, json, re
W=''
exec(open('review/checks/mie.py').read().split("# check:")[0])
rows=[]
for ln in open(W+'data/ice/Warren-2008.yml'):
    p=ln.split()
    if len(p)==3:
        try: rows.append(tuple(float(x) for x in p))
        except ValueError: pass
nk=np.array(rows); print('index rows',len(nk), 'at 3.0/3.5/4.0/4.5 um: ', [(l, round(float(np.interp(l,nk[:,0],nk[:,1])),3), float('%.3g'%np.interp(l,nk[:,0],nk[:,2]))) for l in (3.0,3.1,3.5,4.0,4.5,4.9)])
C2=1.4387769; nuf=np.arange(1990.0,3345.0+0.00125,0.0025)
# gas spectrum: my LBL + my N2 (recomputed quickly from n2own outputs)
import subprocess
lam=np.arange(3.0,5.0001,0.025)
def beta_ice(reff,sg=1.5):
    s=math.log(sg); rm=reff/math.exp(2.5*s*s)
    lr=np.linspace(math.log(rm)-4.5*s,math.log(rm)+4.5*s,240); r=np.exp(lr); w=np.exp(-0.5*((lr-math.log(rm))/s)**2)
    out=[]
    for l in lam:
        m=complex(np.interp(l,nk[:,0],nk[:,1]),np.interp(l,nk[:,0],nk[:,2]))
        Q=np.array([mie_qext(m,2*math.pi*ri/l) for ri in r])
        out.append(np.sum(w*math.pi*(r*1e-6)**2*Q)/np.sum(w*4/3*math.pi*(r*1e-6)**3*917.0))
    return np.array(out)
tau=dict(np.load('gas_tau.npz'))
for name in ('IB6830_ref_f11000',):
    gT=np.exp(-tau[name])
    for bn,(lo,hi) in {'MX15':(3,5),'ATF':(3.7,5)}.items():
        m=(nuf>=1e4/hi)&(nuf<=1e4/lo); w=nuf[m]**2/np.expm1(C2*nuf[m]/750)*gT[m]; lm=1e4/nuf[m]
        res=[]
        for reff in (0.5,1,2,3,5,10,30):
            b=np.interp(lm,lam,beta_ice(reff))
            f=lambda W_: np.sum(w*np.exp(-b*W_))/np.sum(w)-0.5
            lo_,hi_=1e-6,1.0
            for _ in range(60):
                mid=math.sqrt(lo_*hi_)
                if f(mid)>0: lo_=mid
                else: hi_=mid
            res.append(f"{reff:g}um {mid*1e3:.2f}")
        print(name,bn,' | '.join(res))
