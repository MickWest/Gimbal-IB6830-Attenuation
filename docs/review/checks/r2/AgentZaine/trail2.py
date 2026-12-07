"""Round-2 check (AgentZaine): the IB6830 trail with two lobes, and with ages below 1 s.
Reuses clouds_contrails.py functions (main guard) and common.py."""
import sys, math, datetime, json
import numpy as np
W = "."  # the root of this repository: run from there
sys.path.insert(0, W + "/scripts")
import clouds_contrails as cc
from common import IB6830Geometry, sp, DATA
import os
geo = IB6830Geometry()
chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
M = {m["frame"]: m for m in json.load(open(W + "/data/geometry/Measurements.json"))}

def ecef(q): return sp.lla_to_ecef(*np.array(q)[:, None]).ravel()

def run(frame, wscale=1.0, sink=1.0, a0=0.2, radii=(10, 20, 40, 100), mw=(10.0, 25.0)):
    when, cam, tgt = geo.ends(frame)
    C, P = ecef(cam), ecef(tgt)
    L = P - C; Rng = np.linalg.norm(L); Lh = L / Rng
    e, n, up = cc.enu_basis(*tgt[:2])
    right = np.cross(Lh, up); right /= np.linalg.norm(right)
    imup = np.cross(right, Lh)
    V, _ = cc.track_velocity(geo, when)
    W0, (wd, ws) = cc.wind_ecef(chile, when, tgt)
    Va = V - wscale * W0
    sep_m = M[frame]["separation_mrad"] * Rng / 1e3 if M[frame].get("separation_mrad") else 36.0
    lobes = {"left": P - 0.5 * sep_m * right, "right": P + 0.5 * sep_m * right}
    ages = np.arange(a0, 20.0001, 0.02)
    out = dict(frame=frame, wind=(round(wd), round(ws, 1)), sep_m=round(sep_m, 1))
    # image-plane direction of the trail (angle from image-right, deg; + = up)
    T1 = P - Va * 2.0 - sink * 2.0 * up
    d = T1 - P
    out["trail_dir_img_deg"] = round(math.degrees(math.atan2(np.dot(d, imup), np.dot(d, right))), 1)
    out["air_aspect_horiz_deg"] = round(math.degrees(math.atan2(np.dot(-Va, right), np.dot(-Va, -Lh))), 2)
    out["air_aspect_vert_deg"] = round(math.degrees(math.atan2(np.dot(-Va, imup), np.dot(-Va, -Lh))), 2)
    res = {}
    for ln, Pk in lobes.items():                      # line to lobe ln
        Lk = Pk - C; Rk = np.linalg.norm(Lk); Lkh = Lk / Rk
        tt = np.linspace(Rk - 3000.0, Rk, 6001); S = C + tt[:, None] * Lkh; dS = tt[1] - tt[0]
        for tn, Pj in lobes.items():                  # trail from lobe tn
            T = Pj[None, :] - np.outer(ages, Va) - np.outer(ages * sink, up)
            dist = np.linalg.norm(S[:, None, :] - T[None, :, :], axis=2)
            dmin = dist.min(1); amin = ages[dist.argmin(1)]
            for R in radii:
                inside = dmin <= R
                Lw = float(inside.sum() * dS)
                ice = [m / 2.0 / (math.pi * R * R) * Lw for m in mw]   # one engine pair: half the water
                ag = (float(amin[inside].min()), float(amin[inside].max())) if inside.any() else None
                res[f"line_{ln}<-trail_{tn}_R{R}"] = dict(Lw=round(Lw), ice=[round(x, 2) for x in ice], ages=ag)
    out["res"] = res
    return out

for f in (15400, 17350, 17600, 14200):
    for a0 in (1.0, 0.5, 0.2):
        for wsc in (0.0, 1.0):
            o = run(f, wscale=wsc, a0=a0)
            print(f"f{f} a0={a0} wind x{wsc}: wind {o['wind']} sep {o['sep_m']} m, trail dir in image {o['trail_dir_img_deg']} deg, air aspect horiz {o['air_aspect_horiz_deg']} vert {o['air_aspect_vert_deg']}")
            for k, v in o["res"].items():
                if v["Lw"] > 0 and ("R20" in k or "R40" in k or "R100" in k):
                    print(f"    {k:32s} L {v['Lw']:5d} m  ice {v['ice'][0]:.2f}-{v['ice'][1]:.2f} g/m2  ages {v['ages']}")
