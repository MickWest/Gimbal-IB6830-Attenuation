import numpy as np
exec(open('n2own.py').read().split("Pf=np.load")[0])
W=''
Pf=np.load(W+'results/path_profiles.npz'); out={}
for name in ('IB6830_ref_f11000',):
    s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.full(s.size,s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2; dcm=ds*100
    nair=p*100/(KB*T)/1e6; nw=rv/18.01528e-3*NA/1e6; nd=nair-nw; n2=0.78084*nd; o2=0.20946*nd
    tg=np.zeros(g.size)
    for i in range(s.size): tg+=kT(TA,KA,T[i])*n2[i]*(n2[i]+o2[i])*dcm[i]+kT(TH,KH,T[i])*n2[i]*nw[i]*dcm[i]
    tw,tf,tc=np.load(f'tau_indep_{name}.npy').astype(float)
    out[name]=tw+tf+tc+np.interp(nuf,g,tg,left=0,right=0)
np.savez('gas_tau.npz',**out)
