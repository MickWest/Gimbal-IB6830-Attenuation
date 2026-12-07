import numpy as np
from PIL import Image
im=np.asarray(Image.open("docs/posts/capture_visibility/media/1689394719980437504_0.jpg").convert("L"),dtype=float)
h,w=im.shape; print("size",w,h)
# icon box: find the rectangle approx x 786-1157, y 531-668 (from view)
row=im[640, :]
# print transitions near icon edges
for x in range(760,800): pass
cx,cy=971,600
# profile along 4 directions from centre, skipping the icon region
for ang in (0,30,45,60,90,135,150):
    t=np.radians(ang); vals=[]
    for r in range(0,1100,20):
        x=int(round(cx+r*np.cos(t))); y=int(round(cy-r*np.sin(t)))
        if 0<=x<w and 0<=y<h: vals.append((r,int(im[y,x])))
    print(ang, " ".join(f"{r}:{v}" for r,v in vals))
# block size estimate: autocorrelation of a row in glow region off icon
seg=im[800, 300:900]-im[800,300:900].mean()
ac=np.correlate(seg,seg,'full')[len(seg)-1:]
print("row800 autocorr peaks", [i for i in range(5,80) if ac[i]>ac[i-1] and ac[i]>ac[i+1]][:6])
