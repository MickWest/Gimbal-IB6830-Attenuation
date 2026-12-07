import os,sys,math,numpy as np
os.environ['SITREC_ROOT']='<SITREC_ROOT>'
sys.path.insert(0,'<SITREC_ROOT>/private/probes')
import SlantPathMwir as sp
from scipy.optimize import brentq
def G(p,eta): return 1.25*1004*p*100/(0.622*43.2e6*(1-eta))
def TLM(g): x=math.log(g-0.053); return -46.46+9.43*x+0.72*x*x+273.15
for name,T,p,rhw in (('f15400',-34.453,352.2,0.553),('f17350',-38.561,326.3,0.507),('f17600',-39.034,323.6,0.494)):
    Tk=T+273.15
    for eta in (0.3,0.35,0.4):
        g=G(p,eta); tlm=TLM(g)
        # T_LC at ambient U: solve e_w(TLM)-g(TLM-TLC)=U e_w(TLC)
        f=lambda t: sp.e_sat_water(tlm)-g*(tlm-t)-rhw*sp.e_sat_water(t)
        tlc=brentq(f,tlm-40,tlm)
        Ureq=(sp.e_sat_water(tlm)-g*(tlm-Tk))/sp.e_sat_water(Tk) if Tk<tlm else float('nan')
        print(f'{name} T {T:.2f} p {p} RHw {rhw:.2f} eta {eta}: T_LM {tlm-273.15:.2f} C, T_LC(at RHw) {tlc-273.15:.2f} C, margin {Tk-tlc:+.2f} K; RHw needed {Ureq:.2f} -> RHi needed {Ureq*sp.e_sat_water(Tk)/sp.e_sat_ice(Tk):.2f}')
