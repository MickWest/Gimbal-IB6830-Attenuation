import numpy as np
from PIL import Image
im=np.asarray(Image.open('docs/posts/capture_visibility/media/1689394719980437504_0.jpg').convert('L'),float)
# horizontal derivative autocorrelation in the gradient zone left of centre
acs=[]
for y in range(300,900,10):
    seg=im[y,300:760]
    d=np.diff(seg); d-=d.mean()
    ac=np.correlate(d,d,'full')[len(d)-1:]
    acs.append(ac/ac[0])
ac=np.mean(acs,0)
pk=[(i,round(ac[i],3)) for i in range(5,120) if ac[i]>ac[i-1] and ac[i]>=ac[i+1]]
print('horizontal AC peaks',pk[:6])
acs=[]
for x in range(300,760,10):
    seg=im[100:500,x]
    d=np.diff(seg); d-=d.mean()
    ac=np.correlate(d,d,'full')[len(d)-1:]
    acs.append(ac/ac[0])
ac=np.mean(acs,0)
pk=[(i,round(ac[i],3)) for i in range(5,120) if ac[i]>ac[i-1] and ac[i]>=ac[i+1]]
print('vertical AC peaks',pk[:6])
