import sys, math, datetime
import numpy as np
sys.path.insert(0,'scripts')
from common import IB6830Geometry, sp
g=IB6830Geometry()
def enu(lat,lon):
    la,lo=math.radians(lat),math.radians(lon)
    e=np.array([-math.sin(lo),math.cos(lo),0.0]); n=np.array([-math.sin(la)*math.cos(lo),-math.sin(la)*math.sin(lo),math.cos(la)])
    u=np.array([math.cos(la)*math.cos(lo),math.cos(la)*math.sin(lo),math.sin(la)]); return e,n,u
def ecef(lla): return sp.lla_to_ecef(*np.array(lla)[:,None]).ravel()
def run(frame, wdir_from, wspd, sink=1.0, R=100.0):
    when,cam,tgt=g.ends(frame)
    C=ecef(cam); P=ecef(tgt); L=P-C; Lh=L/np.linalg.norm(L)
    e,n,u=enu(*tgt[:2])
    to=math.radians((wdir_from+180)%360)
    W=wspd*(math.sin(to)*e+math.cos(to)*n)
    V=(P-ecef(g.at(g.tgt, when-datetime.timedelta(seconds=4))))/4.0
    Va=V-W
    asp_g=math.degrees(math.acos(np.dot(V,Lh)/np.linalg.norm(V)))
    asp_a=math.degrees(math.acos(np.dot(Va,Lh)/np.linalg.norm(Va)))
    tt=np.linspace(np.linalg.norm(L)-15000,np.linalg.norm(L),3001); S=C+tt[:,None]*Lh; dS=tt[1]-tt[0]
    ages=np.arange(1.0,120.01,0.5)
    T=np.array([ecef(g.at(g.tgt, when-datetime.timedelta(seconds=float(a)))) for a in ages]) + np.outer(ages,W) - np.outer(ages*sink,u)
    d=np.min(np.linalg.norm(S[:,None,:]-T[None,:,:],axis=2),axis=1)
    Lw=float(np.sum(d<=R)*dS)
    return asp_g, asp_a, np.linalg.norm(V), Lw
for f in (14200,15400,17350,17600):
    out=[]
    for wd,ws in ((0,0.0),(274,15.0),(274,29.0),(274,45.0)):
        ag,aa,spd,Lw=run(f,wd,ws)
        out.append(f'W{ws:.0f}: aspect_air {aa:.1f} deg, within100m {Lw/1e3:.2f} km')
    print(f, f'GS {spd:.0f} m/s, aspect_ground {ag:.1f};', ' | '.join(out))
