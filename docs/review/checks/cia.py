import numpy as np, math
fn='data/hitran/cia/N2-N2_2021.cia'
L=open(fn).read().splitlines()
sets=[];i=0
while i<len(L):
    h=L[i]; parts=h.split()
    numin,numax,n,T=float(parts[1]),float(parts[2]),int(parts[3]),float(parts[4])
    d=np.array([[float(x) for x in L[i+1+j].split()[:2]] for j in range(n)])
    sets.append((numin,numax,T,d,h[75:].strip()));i+=n+1
LO=2.6867811e19
for numin,numax,T,d,ref in sets:
    if 1800<numin<2100:
        B=d[:,1]*LO**2
        k=np.argmax(B)
        vals={nu:np.interp(nu,d[:,0],B) for nu in (2200,2250,2330,2400,2450,2500,2550,2600)}
        integ=np.trapezoid(B,d[:,0])
        print(f'T {T:6.1f} ref {ref:>10} peak {B[k]:.3e} at {d[k,0]:.0f}  integral {integ:.3e} cm-2 am-2  ',' '.join(f'{nu}:{v:.2e}' for nu,v in vals.items()))
g=lambda nu:4.5e-7*np.exp(-((nu-2330)/85.)**2)
print('probe gaussian', ' '.join(f'{nu}:{g(nu):.2e}' for nu in (2200,2250,2330,2400,2450,2500,2550,2600)), 'integral', 4.5e-7*85*math.sqrt(math.pi))
