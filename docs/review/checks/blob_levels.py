import math, sys, numpy as np
from PIL import Image
from scipy import ndimage
FR="<frames>"
MRAD=math.radians(0.35)*1e3/428.0
def meas(frame, level):
    g=np.asarray(Image.open(f"{FR}/f{frame:04d}.png").convert("L"),dtype=float)
    wh=frame<375
    c=g if wh else 255.0-g
    h,w=c.shape; cy,cx=h//2,w//2
    win=c[cy-60:cy+60,cx-60:cx+60]; sm=ndimage.uniform_filter(win,5)
    py,px=np.unravel_index(np.argmax(sm),sm.shape); py+=cy-60; px+=cx-60
    yy,xx=np.mgrid[0:h,0:w]; rr=np.hypot(yy-py,xx-px)
    ann=(rr>=40)&(rr<=60); bg=float(np.median(c[ann]))
    noise=float(1.4826*np.median(np.abs(c[ann]-bg)))
    con=c-bg; peak=float(np.percentile(con[rr<=4],90))
    lab,_=ndimage.label(con>=level*peak); k=lab[py,px]
    reg=lab==k; area=float(reg.sum()); ys,xs=np.nonzero(reg)
    cov=np.cov(np.vstack([xs,ys])); ev=np.sort(np.linalg.eigvalsh(cov))[::-1]
    major=4*math.sqrt(ev[0])
    # also extreme extent along major axis direction
    evals,evecs=np.linalg.eigh(cov); v=evecs[:,np.argmax(evals)]
    proj=(xs-xs.mean())*v[0]+(ys-ys.mean())*v[1]
    span=proj.max()-proj.min()+1
    touches=bool(rr[reg].max()>=38)
    return peak,noise,level*peak,major,span,touches
for f in (2,100,200,300,372,402,500,600,700,800,900,1000,1022):
    out=[]
    for L in (0.5,0.25,0.1):
        pk,nz,thr,M,S,t=meas(f,L)
        out.append(f"L{L}: thr {thr:.1f} major {M:.1f}px span {S:.0f}px{' EDGE' if t else ''}")
    print(f, f"peak {pk:.1f} noise {nz:.1f} |", " | ".join(out))
