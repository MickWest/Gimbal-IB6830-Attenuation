import numpy as np, json, math
W=''
S=np.load(W+'results/spectra.npz'); Pf=np.load(W+'results/path_profiles.npz')
P={r['name']:r for r in json.load(open(W+'results/paths.json'))['paths']}
nu=S['nu'].astype(float)
C2=1.4387769; KB=1.380649e-23; LO=2.6867811e19
def pw(nu,T): return nu**2/np.expm1(C2*nu/T)
def band(tr,lo_um,hi_um,T=750):
    m=(nu>=1e4/hi_um)&(nu<=1e4/lo_um); w=pw(nu[m],T); return float(np.sum(w*tr[m])/np.sum(w))
# HITRAN CIA, Lafferty sets 228-272 K
L=open('data/hitran/cia/N2-N2_2021.cia').read().splitlines()
sets=[];i=0
while i<len(L):
    p=L[i].split(); n=int(p[3]); T=float(p[4]); numin=float(p[1])
    d=np.array([[float(x) for x in L[i+1+j].split()[:2]] for j in range(n)])
    if 1990<numin<2010: sets.append((T,d))
    i+=n+1
Ts=np.array([s[0] for s in sets]); Bs=np.array([np.interp(nu,s[1][:,0],s[1][:,1]*LO**2,left=0,right=0) for s in sets])
def Bnu(T):
    T=np.clip(T,Ts[0],Ts[-1]); j=min(np.searchsorted(Ts,T)-1, len(Ts)-2); j=max(j,0); f=(T-Ts[j])/(Ts[j+1]-Ts[j]); return (1-f)*Bs[j]+f*Bs[j+1]
for name in Pf.files:
    s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.gradient(s)*0+ (s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2
    nair=p*100/(KB*T)/1e6; rho=0.781*nair/LO
    r2=rho**2*ds*100
    gauss=4.5e-7*np.exp(-((nu-2330)/85.)**2)*r2.sum()
    # temperature-weighted HITRAN CIA
    tauH=np.zeros_like(nu)
    for k in range(T.size): tauH+= Bnu(T[k])*r2[k]
    if name not in S.files: continue
    tr=S[name].astype(float)
    tr_noN2=tr*np.exp(gauss)
    out={}
    for bn,(lo,hi) in {'MX15':(3,5),'ATF':(3.7,5)}.items():
        ref=P[name]['bands'][f"{'MX15_3-5um' if bn=='MX15' else 'ATFLIR_3.7-5um'}_750K"]['total']
        out[bn]=(round(ref,4), round(band(tr,lo,hi),4), round(band(tr_noN2,lo,hi),4), round(band(tr_noN2*np.exp(-tauH),lo,hi),4), round(band(tr_noN2*np.exp(-1.24*tauH),lo,hi),4))
    print(f'{name:32s} int_rho2 {r2.sum():.3e} Tmean_rho2 {np.sum(T*r2)/r2.sum():.1f}  [ref, binned, noN2, HITRAN N2-N2, x1.24 air]', out)
