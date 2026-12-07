import os, sys
W=''
sys.path.insert(0, W+'scripts')
import common as C, clouds_contrails as CC
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry(); xs=C.cross_sections()
for f in (11000,17350):
    when,cam,tgt=geo.ends(f)
    h2=C.height_of_pressure(chile,when,tgt[0],tgt[1],C.isa_pressure_hpa(tgt[2]/C.FT))
    r=[]
    for h in (tgt[2],h2):
        st=sp.path_state(chile,when,cam,(tgt[0],tgt[1],h)); b=sp.band_table(xs.nu,sp.transmission(st,xs),T_srcs=(750,))
        r.append((h,b['MX15_3-5um_750K']['total'],b['ATFLIR_3.7-5um_750K']['total']))
    print(f"f{f}: "+" -> ".join(f"h {h:.0f} m MX15 {a:.4f} ATF {c:.4f}" for h,a,c in r))
    for e in (0.3,0.35,0.4):
        x=CC.sac_at(chile,when,(tgt[0],tgt[1],h2))
        s=CC.sac(x['T_C']+273.15,x['p_hpa'],x['rh_water'],eta=e)
        print(f"   PA height eta {e}: T-T_LM {s['margin_to_T_LM_K']:+.1f} K, RHw needed {s['rh_water_needed']}, RHi needed {s['rh_ice_needed']}")
