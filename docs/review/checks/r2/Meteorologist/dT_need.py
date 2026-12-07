import os, sys, math
W=''
sys.path.insert(0, W+'scripts')
import common as C, clouds_contrails as CC
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry()
for f in (14200,15400,17350):
    when,cam,tgt=geo.ends(f)
    p_isa=C.isa_pressure_hpa(tgt[2]/C.FT); h_true=C.height_of_pressure(chile,when,tgt[0],tgt[1],p_isa)
    for lab,h in (('KML h',tgt[2]),('PA h',h_true)):
        T,p,rhw,rhi=CC.point_state(chile,when,(tgt[0],tgt[1],h))
        e=rhw*sp.e_sat_water(T)
        out=[]
        for eta in (0.3,0.35,0.4):
            dT=None
            for k in range(0,1201):
                d=k*0.01; Tn=T-d; U=e/sp.e_sat_water(Tn)      # constant vapour pressure (q, p fixed)
                if CC.sac(Tn,p,min(U,1.0),eta=eta)['forms']: dT=d; break
            out.append(f"eta {eta}: {dT if dT is None else round(dT,2)} K (RHw then {e/sp.e_sat_water(T-dT) if dT is not None else float('nan'):.2f})")
        print(f"f{f} {lab}: T {T-273.15:.1f} C RHw {rhw:.2f}; cooling at constant q for a contrail: "+'; '.join(out))
