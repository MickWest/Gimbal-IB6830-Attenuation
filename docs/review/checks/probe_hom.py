import os,sys,numpy as np, json
sys.path.insert(0,'<SITREC_ROOT>/private/probes')
import SlantPathMwir as sp
W=''
xs=sp.CrossSections(W+'data/xs_table_cut25.npz',W+'data/mtckd/absco-ref_wv-mt-ckd.nc')
print('mtckd ref', xs.ck_pref, xs.ck_tref, xs.mtckd_title)
KB=1.380649e-23; NA=6.02214076e23
Pf=np.load(W+'results/path_profiles.npz')
exec(open('indep.py').read().split("LINES={m:readpar")[0].split("NU0,NU1")[0])  # nothing heavy
for name in ('G_hyp_E21_J200_b261_far','IB6830_ref_f11000'):
    s,h,rv,cw,T,rhi,p=Pf[name].astype(float)
    ds=np.full(s.size,s[-1]/(s.size-1)); ds[0]=ds[-1]=ds[1]/2
    nair=p*100/(KB*T)/1e6; nw=rv/18.01528e-3*NA/1e6
    uw=np.sum(nw*ds); ua=np.sum(nair*ds)
    pa=np.sum(p*nair*ds)/ua; Ta=np.sum(T*nair*ds)/ua
    L=s[-1]
    st=dict(ds=np.array([L]),n_w=np.array([uw/L]),n_air=np.array([ua/L]),p_hpa=np.array([pa]),T=np.array([Ta]))
    parts=sp.transmission(st,xs,n2_cia=False)
    b=sp.band_table(xs.nu,parts,T_srcs=(750,))
    print(name,'probe homogeneous layer at air CG p %.1f T %.1f:'%(pa,Ta),'MX15 %.4f ATF %.4f fixed_only %.4f water_only %.4f'%(b['MX15_3-5um_750K']['total'],b['ATFLIR_3.7-5um_750K']['total'],b['MX15_3-5um_750K']['fixed_lines_only'],b['MX15_3-5um_750K']['water_only']))
