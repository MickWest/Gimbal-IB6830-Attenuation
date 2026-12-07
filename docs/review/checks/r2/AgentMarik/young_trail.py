"""Read-only check (AgentMarik r2): ice on the IB6830 line from the YOUNG trail.
Same geometry as clouds_contrails.contrail_geometry, but the trail starts at age 0.05 s (not 1 s) and is
sampled every 0.05 s (not 0.5 s, about 125-140 m between points). Writes nothing."""
import sys, os, math, datetime
import numpy as np
W = "scripts"
sys.path.insert(0, W)
from common import IB6830Geometry, DATA, sp
import clouds_contrails as cc  # main guard

geo = IB6830Geometry()
chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
for frame in (14200, 15400, 17350, 17600):
    when, cam, tgt = geo.ends(frame)
    C = sp.lla_to_ecef(*np.array(cam)[:, None]).ravel()
    P = sp.lla_to_ecef(*np.array(tgt)[:, None]).ravel()
    L = P - C; Ln = np.linalg.norm(L); Lhat = L / Ln
    _, _, up = cc.enu_basis(*tgt[:2])
    tt = np.linspace(Ln - 3000.0, Ln, 6001)          # last 3 km, 0.5 m steps
    S = C[None, :] + tt[:, None] * Lhat[None, :]
    dS = tt[1] - tt[0]
    for a0, da in ((1.0, 0.5), (0.05, 0.05)):
        ages = np.arange(a0, 20.0, da)
        src = [geo.at(geo.tgt, when - datetime.timedelta(seconds=float(a))) for a in ages]
        X0 = np.array([sp.lla_to_ecef(*np.array(q)[:, None]).ravel() for q in src])
        W0, _ = cc.wind_ecef(chile, when, tgt)
        T = X0 + W0[None, :] * ages[:, None] - np.outer(ages * 1.0, up)
        # distance from each line sample to the trail POLYLINE (segments), not only to its points
        A, B = T[:-1], T[1:]
        AB = B - A
        best = np.full(len(S), np.inf)
        for j in range(len(A)):
            u = np.clip(((S - A[j]) @ AB[j]) / (AB[j] @ AB[j]), 0, 1)
            dj = np.linalg.norm(S - (A[j] + u[:, None] * AB[j]), axis=1)
            best = np.minimum(best, dj)
        # also the point-only distance, as in the note's code
        dpt = np.min(np.linalg.norm(S[:, None, :] - T[None, :, :], axis=2), axis=1)
        off1 = np.linalg.norm(np.cross(T[np.argmin(np.abs(ages-1.0))] - C, Lhat))
        row = []
        for R in (10, 20, 40, 100):
            Lseg = np.sum(best <= R) * dS; Lpt = np.sum(dpt <= R) * dS
            row.append(f"R{R}: L {Lseg:5.0f} m (points {Lpt:5.0f}) IWP(10/25 g/m) {10/(math.pi*R*R)*Lseg:.2f}/{25/(math.pi*R*R)*Lseg:.2f}")
        print(f"f{frame} trail from {a0:.2f} s step {da:.2f} s; offset at age 1 s {off1:.0f} m | " + " | ".join(row))
