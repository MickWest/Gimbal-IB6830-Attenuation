import os,sys,datetime,numpy as np
os.environ['SITREC_ROOT']='<SITREC_ROOT>'
sys.path.insert(0,'scripts')
from common import sp, DATA, IB6830Geometry
chile=sp.Era5Atmosphere(os.path.join(DATA,'era5','ib6830'),['2014-11-11'])
geo=IB6830Geometry()
for f in (11000,15400,17350):
    w,cam,tgt=geo.ends(f); st=sp.path_state(chile,w,cam,tgt)
    cc=np.clip(chile.field_along('cc',w,st['lat'],st['lon'],st['h']),0,1)
    lw=chile.field_along('clwc',w,st['lat'],st['lon'],st['h']); iw=chile.field_along('ciwc',w,st['lat'],st['lon'],st['h'])
    k=np.where(cc>0.01)[0]
    print(f, w.isoformat(), 'cc>0.01 at s(km)', (st['s'][k[0]]/1e3, st['s'][k[-1]]/1e3) if k.size else None, 'h(m)', (st['h'][k[0]], st['h'][k[-1]]) if k.size else None,
          'T(C) there', (st['T'][k[0]]-273.15, st['T'][k[-1]]-273.15) if k.size else None, 'max cc %.3f at s %.0f km h %.0f'%(cc.max(), st['s'][cc.argmax()]/1e3, st['h'][cc.argmax()]),
          'LW max %.2e IW max %.2e'%(lw.max(), iw.max()), 'range %.0f km'%(st['s'][-1]/1e3))
    # RH_ice along last 20 km
    m=st['s']>st['s'][-1]-20000
    print('   last 20 km RHi min/max %.2f/%.2f  T %.1f..%.1f'%(st['rh_ice'][m].min(),st['rh_ice'][m].max(),st['T'][m].min()-273.15,st['T'][m].max()-273.15))
