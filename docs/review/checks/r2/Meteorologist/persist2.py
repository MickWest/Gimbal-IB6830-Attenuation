import os, sys, math, json
W=''
sys.path.insert(0, W+'scripts')
import numpy as np
import common as C, clouds_contrails as CC
sp=C.sp
chile=sp.Era5Atmosphere(os.path.join(C.DATA,'era5','ib6830'),['2014-11-11'])
geo=C.IB6830Geometry()
M={m['frame']:m for m in json.load(open(W+'data/geometry/Measurements.json'))}
G={g['frame']:g for g in json.load(open(W+'results/clouds_contrails.json'))['ib6830_contrail_geometry']}
EI,Q,cp=1.25,43.2e6,1004.0
def life(T,p,rhi,eta=0.35):
    q_si=lambda TT: 0.622*sp.e_sat_ice(TT)/(p*100)
    qa=rhi*q_si(T)
    last=0.0
    for t in np.arange(0.05,600,0.05):
        N=7000*t**0.8; Tp=T+Q*(1-eta)/(cp*N)
        if qa+EI/N >= q_si(Tp): last=t
    return last
def rhi_needed(T,p,t,eta=0.35):
    q_si=lambda TT: 0.622*sp.e_sat_ice(TT)/(p*100)
    N=7000*t**0.8; Tp=T+Q*(1-eta)/(cp*N); return (q_si(Tp)-EI/N)/q_si(T)
for f in (15400,15800,17350,17600):
    m=M[f]; heads=np.mean([L['center_xy_px'] for L in m['lobes']],axis=0); seed=np.array(m['trail_endpoint_seed'],float)
    dpx=np.hypot(*(seed-heads)); perp=dpx*m['optics']['mrad_per_pixel']*1e-3*m['geometry']['range_m']
    g=G.get(f) or G[min(G,key=lambda k:abs(k-f))]
    th=math.radians(g['aspect_air_deg']); L=perp/math.sin(th); age=L/g['speed_air_m_s']
    when,cam,tgt=geo.ends(f)
    hpa=C.height_of_pressure(chile,when,tgt[0],tgt[1],C.isa_pressure_hpa(tgt[2]/C.FT))
    rows=[]
    for lab,h in (('KML',tgt[2]),('PA',hpa)):
        T,p,rhw,rhi=CC.point_state(chile,when,(tgt[0],tgt[1],h))
        rows.append(f"{lab}: RHi {rhi:.2f}, contrail life {life(T,p,rhi):.1f} s, RHi for {age:.0f} s {rhi_needed(T,p,age):.2f}")
    print(f"f{f}: trail {dpx:.0f} px -> {perp:.0f} m across the LOS, aspect(air, frame {g['frame']}) {g['aspect_air_deg']:.1f} deg -> length {L/1e3:.1f} km, age {age:.0f} s | "+' | '.join(rows))
