import numpy as np, math
def mie_qext(m,x):
    # Bohren & Huffman BHMIE, extinction efficiency only
    nstop=int(x+4*x**(1/3)+2); y=m*x; nmx=int(max(nstop,abs(y))+15)
    D=np.zeros(nmx+1,complex)
    for n in range(nmx,0,-1): D[n-1]=n/y-1/(D[n]+n/y)
    psi0,psi1=math.cos(x),math.sin(x); chi0,chi1=-math.sin(x),math.cos(x)
    xi1=complex(psi1,-chi1); q=0.0
    for n in range(1,nstop+1):
        psi=(2*n-1)*psi1/x-psi0; chi=(2*n-1)*chi1/x-chi0; xi=complex(psi,-chi)
        an=((D[n]/m+n/x)*psi-psi1)/((D[n]/m+n/x)*xi-xi1)
        bn=((m*D[n]+n/x)*psi-psi1)/((m*D[n]+n/x)*xi-xi1)
        q+=(2*n+1)*(an+bn).real
        psi0,psi1=psi1,psi; chi0,chi1=chi1,chi; xi1=complex(psi1,-chi1)
    return 2*q/x**2
# check: water drop m=1.33, x=10 -> Qext ~2.08 ; large x -> 2
print('check', round(mie_qext(1.33+0j,10.0),3), round(mie_qext(1.5+0.0j,100.0),3))
rho=917.0
# ice refractive index, approximate (Warren & Brandt 2008), 3.7-5 um window part
cases={3.8:1.36+0.0068j, 4.0:1.35+0.006j, 4.6:1.32+0.03j, 4.9:1.31+0.015j}
r=np.exp(np.linspace(np.log(0.05),np.log(60),600))   # um
for reff in (0.5,1.0,1.5,2.0,3.0,5.0,10.0):
    sg=1.5; s=math.log(sg); rm=reff/math.exp(2.5*s*s)   # lognormal: r_eff = r_med exp(2.5 ln^2 sg)
    n=np.exp(-0.5*(np.log(r/rm)/s)**2)/r
    out=[]
    for lam,m in cases.items():
        Q=np.array([mie_qext(m,2*math.pi*ri/lam) for ri in r])
        Qeff=np.trapezoid(n*Q*r**2,r)/np.trapezoid(n*r**2,r)
        beta=3*Qeff/(4*rho*reff*1e-6)     # m2/kg
        out.append(f'{lam}um Q {Qeff:.2f} IWP_half {math.log(2)/beta*1e3:.2f}')
    geo=math.log(2)*2*rho*reff*1e-6/3*1e3
    print(f'reff {reff:4.1f} um: geometric(Q=2) IWP_half {geo:.2f} g/m2 | '+' | '.join(out))
