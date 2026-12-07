import os, sys, math, datetime
W=''
sys.path.insert(0, W+'scripts')
import numpy as np
import common as C, clouds_contrails as CC
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry()
for f in (14200,15400,17350,17600):
    when,cam,tgt=geo.ends(f)
    Cc=sp.lla_to_ecef(*np.array(cam)[:,None]).ravel(); P=sp.lla_to_ecef(*np.array(tgt)[:,None]).ravel()
    L=P-Cc; Ln=np.linalg.norm(L); Lh=L/Ln
    _,_,up=CC.enu_basis(*tgt[:2])
    W0,_=CC.wind_ecef(chile,when,tgt)
    ages=np.arange(0.0,30.0001,0.01)
    src=np.array([sp.lla_to_ecef(*np.array(geo.at(geo.tgt,when-datetime.timedelta(seconds=float(a))))[:,None]).ravel() for a in ages[::50]])
    X0=np.array([np.interp(ages,ages[::50],src[:,k]) for k in range(3)]).T
    T=X0+W0[None,:]*ages[:,None]-np.outer(ages*1.0,up)
    tt=np.linspace(Ln-8000,Ln,16001); S=Cc[None,:]+tt[:,None]*Lh[None,:]; dS=tt[1]-tt[0]
    # distance from each LOS sample to the trail polyline (segments)
    A=T[:-1]; B=T[1:]; AB=B-A; ab2=(AB**2).sum(1)
    dmin=np.full(tt.size,np.inf); amin=np.zeros(tt.size)
    for i0 in range(0,tt.size,2000):
        Ss=S[i0:i0+2000]
        t=np.clip(((Ss[:,None,:]-A[None])*AB[None]).sum(2)/ab2[None],0,1)
        Q=A[None]+t[...,None]*AB[None]; d=np.linalg.norm(Ss[:,None,:]-Q,axis=2)
        k=d.argmin(1); dmin[i0:i0+2000]=d[np.arange(d.shape[0]),k]; amin[i0:i0+2000]=ages[k]+t[np.arange(d.shape[0]),k]*0.01
    out=[]
    for a0 in (0.0,0.3,0.5,1.0):
        row=[]
        for R in (10,20,40,100,200):
            inside=(dmin<=R)&(amin>=a0); Lw=inside.sum()*dS
            row.append(f"R{R} {Lw:5.0f} m {10/(math.pi*R*R)*Lw:.2f}-{25/(math.pi*R*R)*Lw:.2f}")
        out.append(f"  ice from age {a0} s: "+" | ".join(row))
    print(f"f{f} (ERA5 wind, sink 1 m/s): LOS length within R and IWP (10-25 g/m), g/m2"); print("\n".join(out))
