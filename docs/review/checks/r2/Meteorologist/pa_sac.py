import os, sys, math, json
os.environ.setdefault('SITREC_ROOT','<SITREC_ROOT>')
W=''
sys.path.insert(0, W+'scripts')
import numpy as np
import common as C
import clouds_contrails as CC   # main guard
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry()
for f in (10450,11000,14200,15400,17350,17600):
    when,cam,tgt=geo.ends(f)
    pa_ft=tgt[2]/C.FT; p_isa=C.isa_pressure_hpa(pa_ft)
    h_true=C.height_of_pressure(chile,when,tgt[0],tgt[1],p_isa)
    a=CC.sac_at(chile,when,tgt); b=CC.sac_at(chile,when,(tgt[0],tgt[1],h_true))
    def s(x,e): return x[f'eta{e}']
    print(f"f{f}: KML {tgt[2]:.0f} m (PA {pa_ft:.0f} ft, ISA {p_isa:.1f} hPa); ERA5 p at KML height {a['p_hpa']:.1f}; true h {h_true:.0f} m (+{h_true-tgt[2]:.0f})")
    for lab,x in (('as used',a),('pressure alt',b)):
        print(f"   {lab:13s} T {x['T_C']:.1f} C RHw {x['rh_water']:.2f} RHi {x['rh_ice']:.2f} | T-T_LM eta.3/.4 {s(x,0.3)['margin_to_T_LM_K']:+.1f}/{s(x,0.4)['margin_to_T_LM_K']:+.1f} | T-T_LC {s(x,0.3)['margin_K']:+.1f}/{s(x,0.4)['margin_K']:+.1f} | RHw need .4 {s(x,0.4)['rh_water_needed']}, .3 {s(x,0.3)['rh_water_needed']}")
