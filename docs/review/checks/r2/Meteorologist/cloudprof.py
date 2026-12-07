import os, sys, math
W=''
sys.path.insert(0, W+'scripts')
import numpy as np
import common as C
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry()
def pclear(s,cc,ds,L):
    seg=np.floor(s/(L*1e3)).astype(int)
    return float(np.prod([1-np.average(cc[seg==k],weights=ds[seg==k]) for k in np.unique(seg)]))
def pclear_max(s,cc,ds,L):
    seg=np.floor(s/(L*1e3)).astype(int)
    return float(np.prod([1-cc[seg==k].max() for k in np.unique(seg)]))
for f in (11000,15400,17350):
    when,cam,tgt=geo.ends(f)
    st=sp.path_state(chile,when,cam,tgt)
    cc=np.clip(chile.field_along('cc',when,st['lat'],st['lon'],st['h']),0,1)
    lw=np.clip(chile.field_along('clwc',when,st['lat'],st['lon'],st['h']),0,None)
    iw=np.clip(chile.field_along('ciwc',when,st['lat'],st['lon'],st['h']),0,None)
    dl=lw*st['rho']*st['ds']*1e3; di=iw*st['rho']*st['ds']*1e3
    print(f"f{f}: LWP {dl.sum():.1f} IWP {di.sum():.1f} g/m2, cc max {cc.max():.4f}")
    for lo,hi in ((0,10e3),(10e3,40e3),(40e3,100e3),(100e3,st['s'][-1]-30e3),(st['s'][-1]-30e3,st['s'][-1]+1)):
        m=(st['s']>=lo)&(st['s']<hi)
        if m.sum()==0: continue
        incl=(lw[m].sum()+iw[m].sum())/max(cc[m].sum(),1e-12)
        print(f"   s {lo/1e3:5.0f}-{min(hi,st['s'][-1])/1e3:5.0f} km h {st['h'][m].min():.0f}-{st['h'][m].max():.0f} m T {st['T'][m].min()-273.15:.0f}..{st['T'][m].max()-273.15:.0f} C: LWP {dl[m].sum():5.1f} IWP {di[m].sum():5.1f}  cc max {cc[m].max():.4f}  mean in-cloud (lw+iw)/cc {incl*1e3:.2f} g/kg  RHw max {st['rh_water'][m].max():.2f}")
    s,ds=st['s'],st['ds']
    print("   P(clear): 1-max cc %.3f | segment max, 30/10/5/2/1 km: %s | segment mean (code) 30/10/5/2/1 km: %s"%(1-cc.max(),
        ' '.join('%.3f'%pclear_max(s,cc,ds,L) for L in (30,10,5,2,1)),' '.join('%.3f'%pclear(s,cc,ds,L) for L in (30,10,5,2,1))))
