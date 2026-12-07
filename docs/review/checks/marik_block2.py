import numpy as np
from PIL import Image
from scipy import ndimage
im=np.asarray(Image.open('docs/posts/capture_visibility/media/1689394719980437504_0.jpg').convert('L'),float)
for ang in (45,-45,0):
    a=np.radians(ang); acs=[]
    for off in range(-200,201,8):
        # line through a point in the gradient zone (upper-left part of blob), direction ang
        x0,y0=600+off*np.sin(a),350+off*np.cos(a)
        t=np.arange(0,300,0.5)
        xs=x0+t*np.cos(a); ys=y0-t*np.sin(a)
        ok=(xs>0)&(xs<1919)&(ys>0)&(ys<1199)
        if ok.sum()<500: continue
        v=ndimage.map_coordinates(im,[ys[ok],xs[ok]],order=1)
        d=np.diff(v); d-=d.mean()
        if d.std()==0: continue
        ac=np.correlate(d,d,'full')[len(d)-1:]; acs.append(ac[:200]/ac[0])
    ac=np.mean(acs,0)
    pk=[(i*0.5,round(ac[i],3)) for i in range(4,199) if ac[i]>ac[i-1] and ac[i]>=ac[i+1] and ac[i]>0.05]
    print('ang',ang,'AC peaks (fig px)',pk[:5])
