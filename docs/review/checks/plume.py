import numpy as np, math, json, sys
sys.argv=['x']; exec(open('indep.py').read().split("LINES={m:readpar")[0])   # reuse functions only
LINES={m:readpar(m) for m in ('H2O','CO2')}
KB=1.380649e-23
# hot exhaust: 650 K, 0.33 atm, CO2 and H2O mole fraction 0.04 each, effective path 20 m (near tail-on) and 2 m
def plume_tau(Tp,patm,x,Lm):
    n=patm*101325/(KB*Tp)/1e6*Lm*100*x
    tc,_=spectrum(LINES['CO2'],n,patm,Tp); th,_=spectrum(LINES['H2O'],n,patm,Tp,pw_atm=patm*x,is_h2o=True)
    return tc+th
def planck_photon(nu,T): return nu**2/np.expm1(C2*nu/T)
# CIA (HITRAN N2-N2, Lafferty sets) x1.24 for O2 partner
LO=2.6867811e19
L=open('data/hitran/cia/N2-N2_2021.cia').read().splitlines(); sets=[];i=0
while i<len(L):
    p=L[i].split(); n=int(p[3]); T=float(p[4]); numin=float(p[1]); d=np.array([[float(v) for v in L[i+1+j].split()[:2]] for j in range(n)])
    if 1990<numin<2010: sets.append((T,d))
    i+=n+1
def cia_tau(name):
    Pf=np.load(W+'results/path_profiles.npz'); s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.full(s.size,s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2
    rho=0.781*p*100/(KB*T)/1e6/LO; r2=rho**2*ds*100; Tm=np.sum(T*r2)/r2.sum()
    Ts=np.array([q[0] for q in sets]); j=int(np.clip(np.searchsorted(Ts,Tm)-1,0,len(Ts)-2)); f=np.clip((Tm-Ts[j])/(Ts[j+1]-Ts[j]),0,1)
    B=(1-f)*np.interp(nuf,sets[j][1][:,0],sets[j][1][:,1])+f*np.interp(nuf,sets[j+1][1][:,0],sets[j+1][1][:,1])
    return 1.24*B*LO**2*r2.sum()
paths={n:np.load(f'tau_indep_{n}.npy').astype(float).sum(0) for n in ('G_hyp_E21_J200_b261_far','IB6830_ref_f11000')}
cia={n:cia_tau(n) for n in paths}
srcs={}
gray=planck_photon(nuf,750.)
for Lm in (2.0,20.0):
    tp=plume_tau(650.,0.33,0.04,Lm)
    srcs[f'plume650K_{Lm:.0f}m']=(1-np.exp(-tp))*planck_photon(nuf,650.)
def bandw(w,tr,lo,hi):
    m=(nuf>=1e4/hi)&(nuf<=1e4/lo); return float(np.sum(w[m]*tr[m])/np.sum(w[m]))
for lo,hi,bn in ((3,5,'MX15 3-5'),(3.7,5,'ATFLIR 3.7-5')):
    m=(nuf>=1e4/hi)&(nuf<=1e4/lo)
    for sname,w in [('gray750',gray)]+list(srcs.items())+[('mix50_'+k, gray/np.sum(gray[m])+v/np.sum(v[m])) for k,v in srcs.items()]:
        row=[]
        for cname,cfac in (('noN2',0),('HITRAN_N2',1)):
            tG=bandw(w,np.exp(-paths['G_hyp_E21_J200_b261_far']-cfac*cia['G_hyp_E21_J200_b261_far']),lo,hi)
            tI=bandw(w,np.exp(-paths['IB6830_ref_f11000']-cfac*cia['IB6830_ref_f11000']),lo,hi)
            row.append(f'{cname}: G {tG:.3f} IB {tI:.3f} ratio {tG/tI:.2f}')
        print(f'{bn:13s} {sname:20s}', ' | '.join(row))
# where does plume emission sit
for k,v in srcs.items():
    m=(nuf>=2000)&(nuf<=3333); fr=lambda a,b: np.sum(v[m&(nuf>=a)&(nuf<b)])/np.sum(v[m])
    print(k,'share 2000-2200 %.2f 2200-2300 %.2f 2300-2380 %.2f 2380-2420 %.2f >2420 %.2f'%(fr(2000,2200),fr(2200,2300),fr(2300,2380),fr(2380,2420),fr(2420,3400)))
