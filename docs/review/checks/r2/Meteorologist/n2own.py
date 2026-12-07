import numpy as np, json
W=''
C2=1.4387769; KB=1.380649e-23; NA=6.02214076e23
NU0,NU1,DF=1990.0,3345.0,0.0025
nuf=np.arange(NU0,NU1+DF/2,DF)
def sets(fn,lo=1800,hi=3100):
    out=[]; L=open(fn).read().splitlines(); i=0
    while i<len(L):
        h=L[i]; n=int(h[40:47]); T=float(h[47:54]); a=float(h[20:30]); b=float(h[30:40])
        d=np.loadtxt(L[i+1:i+1+n])
        if a<hi and b>lo: out.append((T,d[:,0],d[:,1]))
        i+=n+1
    return out
g=np.arange(1850,3000.01,0.1)
def table(fn):
    S=sets(fn); Ts=np.array([s[0] for s in S]); K=np.array([np.interp(g,s[1],s[2],left=0,right=0) for s in S])
    o=np.argsort(Ts); return Ts[o],K[o]
TA,KA=table(W+'data/hitran/cia/N2-air_2018.cia'); TH,KH=table(W+'data/hitran/cia/N2-H2O_2018.cia')
print('N2-air T sets',TA); print('N2-H2O T sets',TH)
def kT(Ts,K,T):
    T=min(max(T,Ts[0]),Ts[-1]); j=np.searchsorted(Ts,T)-1; j=min(max(j,0),len(Ts)-2); f=(T-Ts[j])/(Ts[j+1]-Ts[j]); return (1-f)*K[j]+f*K[j+1]
def band(tau,lo,hi,T=750):
    m=(nuf>=1e4/hi)&(nuf<=1e4/lo); w=nuf[m]**2/np.expm1(C2*nuf[m]/T); return float(np.sum(w*np.exp(-tau[m]))/np.sum(w))
Pf=np.load(W+'results/path_profiles.npz'); J={r['name']:r for r in json.load(open(W+'results/paths.json'))['paths']}
for name in ('IB6830_ref_f11000','G_hyp_E21_J200_b261_far','IB6830_ref_f17350'):
    s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.full(s.size,s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2; dcm=ds*100
    nair=p*100/(KB*T)/1e6; nw=rv/18.01528e-3*NA/1e6; nd=nair-nw
    n2=0.78084*nd; o2=0.20946*nd
    tg=np.zeros(g.size)
    for i in range(s.size):
        tg+=kT(TA,KA,T[i])*n2[i]*(n2[i]+o2[i])*dcm[i]+kT(TH,KH,T[i])*n2[i]*nw[i]*dcm[i]
    tn2=np.interp(nuf,g,tg,left=0,right=0)
    tw,tf,tc=np.load(f'tau_indep_{name}.npy').astype(float)
    tot=tw+tf+tc+tn2
    pr=J[name]['bands']
    print(name, 'mine MX15 %.4f ATF %.4f | N2only MX15 %.4f ATF %.4f | probe MX15 %.4f ATF %.4f | probe N2only MX15 %.4f ATF %.4f'%(
        band(tot,3,5),band(tot,3.7,5),band(tn2,3,5),band(tn2,3.7,5),pr['MX15_3-5um_750K']['total'],pr['ATFLIR_3.7-5um_750K']['total'],
        pr['MX15_3-5um_750K']['n2_cia_only'],pr['ATFLIR_3.7-5um_750K']['n2_cia_only']), 'peak tau_N2 %.3f at %.0f'%(tn2.max(),nuf[tn2.argmax()]))
    print('   my no-water MX15 %.4f  probe %.4f'%(band(tf+tn2,3,5),pr['MX15_3-5um_750K']['no_water']))
