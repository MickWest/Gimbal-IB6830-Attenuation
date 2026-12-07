import numpy as np
from PIL import Image
im=np.asarray(Image.open("docs/posts/capture_visibility/media/1689394719980437504_0.jpg").convert("L"),dtype=float)
# icon edges: scan row 640 for the icon box (dark grey box with bright wing lines) between x 700 and 1250
for y in (535,600,640,665):
    r=im[y,700:1250]
    d=np.abs(np.diff(r))
    idx=np.where(d>25)[0]+700
    print("row",y,"big steps at",idx[:6],idx[-6:])
# block size: horizontal gradient along several rows in glow, find spacing of step locations
sp=[]
for y in range(250,1000,37):
    r=im[y,:]
    g=np.abs(np.diff(r))
    steps=np.where(g>6)[0]
    if len(steps)>3:
        dd=np.diff(steps); dd=dd[dd>3]
        sp+=list(dd)
sp=np.array(sp)
h=np.bincount(sp.astype(int))
print("step spacing histogram (top):", sorted([(int(c),i) for i,c in enumerate(h)],reverse=True)[:10])
# column profile through centre (x=971) vertical and row through centre horizontally, full
row=im[600,:]; col=im[:,971]
def halfext(p,c,lev):
    i=c
    while i<len(p)-1 and p[i]>=lev: i+=1
    j=c
    while j>0 and p[j]>=lev: j-=1
    return j,i
# use plateau ~160
for lev in (80,40,16):
    print("level",lev,"row600 extent",halfext(row,1200,lev),"col971 extent",halfext(col,300,lev))
