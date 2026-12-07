import math, numpy as np
from PIL import Image
from scipy import ndimage
D='<frames>'
MR=math.radians(0.35)*1e3/428
def meas(f, levels=(0.5,0.25,0.1)):
    g=np.asarray(Image.open(f'{D}/f{f:04d}.png').convert('L'),float)
    wh=f<375
    c=g if wh else 255-g
    h,w=c.shape; cy,cx=h//2,w//2
    win=c[cy-60:cy+60,cx-60:cx+60]; sm=ndimage.uniform_filter(win,5)
    py,px=np.unravel_index(np.argmax(sm),sm.shape); py+=cy-60; px+=cx-60
    yy,xx=np.mgrid[0:h,0:w]; rr=np.hypot(yy-py,xx-px)
    ann=(rr>=40)&(rr<=60); bg=float(np.median(c[ann])); noise=1.4826*np.median(np.abs(c[ann]-bg))
    con=c-bg; peak=float(np.percentile(con[rr<=4],90))
    out={'f':f,'pol':'W' if wh else 'B','bg':bg,'peak':peak,'rawpeak':float(c[rr<=4].max()),'noise':noise}
    for L in levels:
        lab,_=ndimage.label(con>=L*peak); k=lab[py,px]
        reg=lab==k; ys,xs=np.nonzero(reg)
        cov=np.cov(np.vstack([xs,ys])); ev=np.sort(np.linalg.eigvalsh(cov))[::-1]
        out[f'maj{L}']=4*math.sqrt(ev[0]); out[f'deq{L}']=2*math.sqrt(reg.sum()/math.pi)
        out[f'ext{L}']=float(max(xs.max()-xs.min(), ys.max()-ys.min())+1)
    # radial profile min (surround)
    prof=[float(np.mean(con[(rr>=r)&(rr<r+2)])) for r in range(0,40,2)]
    out['prof']=prof
    return out
for f in (2,100,200,300,370,400,500,700,900,1020):
    o=meas(f)
    print(o['f'],o['pol'],'bg',round(o['bg']),'peak',round(o['peak']),'raw',round(o['rawpeak']),'noise',round(o['noise'],1),
      ' maj50 %.1f maj25 %.1f maj10 %.1f | ext50 %.0f ext25 %.0f ext10 %.0f'%(o['maj0.5'],o['maj0.25'],o['maj0.1'],o['ext0.5'],o['ext0.25'],o['ext0.1']))
    print('   prof', [round(x) for x in o['prof']])
print('mrad/px',MR, ' 30NM m/px', MR*55.56)
