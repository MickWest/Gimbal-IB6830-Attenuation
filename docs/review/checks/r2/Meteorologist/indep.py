"""Independent single-layer line-by-line check of 3-5 um band transmission (reviewer's own code).
Different choices from the probe: real HITRAN self-broadening widths, Voigt core +-0.5 cm-1 on 0.0025 grid,
Lorentz 0.5-25 cm-1 on 0.02 grid, lines kept by path optical depth (S*u > 1e-7 cm-1), Curtis-Godson single layer."""
import numpy as np, math, json, sys, time
from scipy.special import wofz
W=''
HIT=W+'data/hitran/'
C2=1.4387769; KB=1.380649e-23; NA=6.02214076e23
VMR={'CO2':398e-6,'N2O':0.328e-6,'CH4':1.83e-6,'CO':0.10e-6}
MASS={1:18.01,2:44.0,4:44.0,5:28.0,6:16.04}
OFF={1:0,2:6,4:20,5:25,6:31}
NU0,NU1,DF,DC=1990.0,3345.0,0.0025,0.02
nuf=np.arange(NU0,NU1+DF/2,DF); nuc=np.arange(NU0,NU1+DC/2,DC)

def readpar(mol):
    a=[]
    for ln in open(HIT+mol+'.par'):
        m=int(ln[0:2]); c=ln[2]; iso={'0':10,'A':11,'B':12}.get(c); iso=int(c) if iso is None else iso
        a.append((m,OFF[m]+iso,float(ln[3:15]),float(ln[15:25]),float(ln[35:40]),float(ln[40:45]),float(ln[45:55]),float(ln[55:59]),float(ln[59:67])))
    a=np.array(a); return dict(M=a[:,0].astype(int),g=a[:,1].astype(int),nu=a[:,2],S=a[:,3],ga=a[:,4],gs=a[:,5],E=a[:,6],n=a[:,7],d=a[:,8])
QT={}
def Q(g,T):
    if g not in QT: QT[g]=np.loadtxt(HIT+f'q{g}.txt')
    t=QT[g]; return np.interp(T,t[:,0],t[:,1])

def spectrum(L,u,p_atm,T,pw_atm=0.0,is_h2o=False,thr=1e-7):
    """optical depth on nuf for column u (molec/cm2) of this gas; S raw HITRAN (abundance-weighted)."""
    Sf=np.empty(L['nu'].size)
    for g in np.unique(L['g']):
        k=L['g']==g; Sf[k]=Q(g,296.0)/Q(g,T)
    S=L['S']*Sf*np.exp(-C2*L['E']*(1/T-1/296.))*(1-np.exp(-C2*L['nu']/T))/(1-np.exp(-C2*L['nu']/296.))
    keep=S*u>thr
    S=S[keep]; nu=L['nu'][keep]+L['d'][keep]*p_atm
    if is_h2o: gL=(296/T)**L['n'][keep]*(L['ga'][keep]*(p_atm-pw_atm)+L['gs'][keep]*pw_atm)
    else: gL=(296/T)**L['n'][keep]*L['ga'][keep]*p_atm
    M=np.array([MASS[m] for m in L['M'][keep]])
    gD=nu*3.581e-7*np.sqrt(T/M); sig=gD/math.sqrt(2*math.log(2))
    ped=gL/(math.pi*(25.0**2+gL**2)) if is_h2o else np.zeros_like(gL)
    tf=np.zeros(nuf.size); tc=np.zeros(nuc.size)
    of=np.arange(-200,201); oc=np.arange(-1251,1252)
    for c0 in range(0,nu.size,1500):
        sl=slice(c0,c0+1500)
        j=np.rint((nu[sl]-NU0)/DF).astype(int); G=j[:,None]+of[None,:]
        x=NU0+G*DF-nu[sl][:,None]
        z=(x+1j*gL[sl][:,None])/(sig[sl][:,None]*math.sqrt(2))
        prof=wofz(z).real/(sig[sl][:,None]*math.sqrt(2*math.pi))-ped[sl][:,None]
        ok=(G>=0)&(G<nuf.size)&(np.abs(x)<=0.5)
        tf+=np.bincount(G[ok],weights=(S[sl][:,None]*prof*u)[ok],minlength=nuf.size)
        jc=np.rint((nu[sl]-NU0)/DC).astype(int); Gc=jc[:,None]+oc[None,:]
        xc=NU0+Gc*DC-nu[sl][:,None]
        ok=(Gc>=0)&(Gc<nuc.size)&(np.abs(xc)>0.5)&(np.abs(xc)<=25)
        lor=gL[sl][:,None]/(math.pi*(xc**2+gL[sl][:,None]**2))-ped[sl][:,None]
        tc+=np.bincount(Gc[ok],weights=(S[sl][:,None]*lor*u)[ok],minlength=nuc.size)
    return tf+np.interp(nuf,nuc,tc), int(keep.sum())

def mtckd(uw,p_hpa,T,xw):
    from scipy.io import netcdf_file
    f=netcdf_file(W+'data/mtckd/absco-ref_wv-mt-ckd.nc','r',mmap=False)
    nu=f.variables['wavenumbers'][:].astype(float); cs=f.variables['self_absco_ref'][:].astype(float); cf=f.variables['for_absco_ref'][:].astype(float)
    te=f.variables['self_texp'][:].astype(float); pr=float(f.variables['ref_press'].getValue()); tr=float(f.variables['ref_temp'].getValue())
    rad=nu*np.tanh(C2*nu/(2*T)); rr=(p_hpa/pr)*(tr/T)
    k=rr*rad*(cs*(tr/T)**te*xw+cf*(1-xw))
    return np.interp(nuf,nu,k*uw), pr, tr

def band(tr,lo,hi,T=750):
    m=(nuf>=1e4/hi)&(nuf<=1e4/lo); w=nuf[m]**2/np.expm1(C2*nuf[m]/T); return float(np.sum(w*tr[m])/np.sum(w))

LINES={m:readpar(m) for m in ('H2O','CO2','N2O','CO','CH4')}
Pf=np.load(W+'results/path_profiles.npz')
res={}
for name in sys.argv[1:]:
    t0=time.time()
    s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.full(s.size,s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2; dcm=ds*100
    nair=p*100/(KB*T)/1e6; nw=rv/18.01528e-3*NA/1e6
    uw=np.sum(nw*dcm); ua=np.sum(nair*dcm)
    # Curtis-Godson for each absorber
    pw_cg=np.sum(p*nw*dcm)/uw; Tw_cg=np.sum(T*nw*dcm)/uw; ppw=np.sum((nw/nair*p)*nw*dcm)/uw
    pa_cg=np.sum(p*nair*dcm)/ua; Ta_cg=np.sum(T*nair*dcm)/ua
    tau=np.zeros(nuf.size); counts={}
    tw,counts['H2O']=spectrum(LINES['H2O'],uw,pw_cg/1013.25,Tw_cg,pw_atm=ppw/1013.25,is_h2o=True)
    tf=np.zeros(nuf.size)
    for m in ('CO2','N2O','CO','CH4'):
        tt,counts[m]=spectrum(LINES[m],ua*VMR[m],pa_cg/1013.25,Ta_cg); tf+=tt
    tcont,pr,trf=mtckd(uw,pw_cg,Tw_cg,uw/ua)
    tot=tw+tf+tcont
    out=dict(uw_mm=float(np.sum(rv*ds)),p_w=pw_cg,T_w=Tw_cg,p_a=pa_cg,T_a=Ta_cg,lines=counts,
             MX15=band(np.exp(-tot),3,5),ATF=band(np.exp(-tot),3.7,5),MX15_nowater=band(np.exp(-tf),3,5),MX15_wateronly=band(np.exp(-tw-tcont),3,5),secs=time.time()-t0)
    res[name]=out; print(name,json.dumps(out,default=lambda v:round(v,4)),flush=True)
    np.save(f'tau_indep_{name}.npy',np.stack([tw,tf,tcont]).astype(np.float32))
