import math, numpy as np
from PIL import Image
from scipy import ndimage
D='<frames>'
def frame_axis(f):
    g=np.asarray(Image.open(f'{D}/f{f:04d}.png').convert('L'),float)
    c=g if f<375 else 255-g
    h,w=c.shape; cy,cx=h//2,w//2
    win=c[cy-60:cy+60,cx-60:cx+60]; sm=ndimage.uniform_filter(win,5)
    py,px=np.unravel_index(np.argmax(sm),sm.shape); py+=cy-60; px+=cx-60
    yy,xx=np.mgrid[0:h,0:w]; rr=np.hypot(yy-py,xx-px)
    bg=float(np.median(c[(rr>=40)&(rr<=60)])); con=c-bg
    peak=float(np.percentile(con[rr<=4],90))
    lab,_=ndimage.label(con>=0.5*peak); reg=lab==lab[py,px]
    ys,xs=np.nonzero(reg); my,mx=ys.mean(),xs.mean()
    cov=np.cov(np.vstack([xs,ys])); ev,evec=np.linalg.eigh(cov); v=evec[:,1]
    t=np.arange(-30,30.01,0.1)
    prof=ndimage.map_coordinates(con,[my+t*v[1],mx+t*v[0]],order=1)/peak
    res={}
    for L in (0.9,0.5,0.25,0.1):
        above=t[prof>=L]
        # contiguous around 0
        i0=np.argmin(np.abs(t)); j=i0
        while j<len(t)-1 and prof[j+1]>=L: j+=1
        k=i0
        while k>0 and prof[k-1]>=L: k-=1
        res[L]=t[j]-t[k]
    return res, math.degrees(math.atan2(v[1],v[0]))
for f in (2,100,300):
    r,a=frame_axis(f); print('frame',f,'axis angle',round(a,1),{k:round(x,1) for k,x in r.items()})
im=np.asarray(Image.open('docs/posts/capture_visibility/media/1689394719980437504_0.jpg').convert('L'),float)
for y in (500,515,690,710):
    row=ndimage.uniform_filter1d(im[y],15)
    mx=row[300:1700].max()
    out={}
    for L in (0.9,0.5,0.25,0.1):
        idx=np.where(row[0:1500]>=L*mx)[0]
        # contiguous run containing x=900
        x=900; a=x
        while a>0 and row[a-1]>=L*mx: a-=1
        b=x
        while b<1919 and row[b+1]>=L*mx: b+=1
        out[L]=b-a
    print('fig row',y,'max',round(mx),{k:(v, round(v/370,2)) for k,v in out.items()})
