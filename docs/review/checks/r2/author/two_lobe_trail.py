"""Independent check of review findings Z-12r2 and M-12r2: one trail for each engine pair (lobe), from a young age, and
the ice that each trail puts on the line of sight to each lobe. Also the image direction of the model trail against
the measured trail direction (trail_endpoint_seed). Reuses the case geometry (common.py) and the ERA5 wind
(clouds_contrails.wind_ecef). Assumptions: the image rows are level; each lobe is one engine pair; each pair emits
half of 10-25 g of ice per metre; the trail is a uniform cylinder of radius R; it moves with the ERA5 wind times a
scale and sinks at a fixed rate."""
import json
import math
import os
import sys
import datetime
import numpy as np
from scipy.spatial import cKDTree

W = "."  # the root of this repository: run from there
sys.path.insert(0, W + "/scripts")
os.environ.setdefault("SITREC_ROOT", "<SITREC_ROOT>")
import common as cm  # noqa: E402
import clouds_contrails as cc  # noqa: E402  (main guard)

sp = cm.sp
geo = cm.IB6830Geometry()
chile = sp.Era5Atmosphere(os.path.join(cm.DATA, "era5", "ib6830"), ["2014-11-11"])
M = {m["frame"]: m for m in json.load(open(W + "/data/geometry/Measurements.json"))}
HALVE = json.load(open(W + "/results/clouds_contrails.json"))["water_path_to_halve_g_m2"]["IB6830_f11000"]["ice_MX15"]


def ecef(lla_rows):
    a = np.array(lla_rows)
    return np.atleast_2d(sp.lla_to_ecef(a[:, 0], a[:, 1], a[:, 2]))


def frame_model(frame, a0=0.05, wscale=1.0, sink=1.0, radii=(10, 20, 40), mw=(10.0, 25.0), sep_m=None):
    m = M[frame]
    sep = m["separation_m"] if sep_m is None else sep_m
    when, cam, tgt = geo.ends(frame)
    C = ecef([cam])[0]
    P = ecef([tgt])[0]
    L = P - C
    Lhat = L / np.linalg.norm(L)
    _, _, up = cc.enu_basis(*tgt[:2])
    V, _ = cc.track_velocity(geo, when)
    W0, _ = cc.wind_ecef(chile, when, tgt)
    fwd = (V - W0) / np.linalg.norm(V - W0)
    wing = np.cross(fwd, up)
    wing /= np.linalg.norm(wing)
    right = np.cross(Lhat, up)
    right /= np.linalg.norm(right)
    if wing @ right < 0:
        wing = -wing                      # +wing is the image-right lobe
    upc = np.cross(right, Lhat)           # image up, perpendicular to the line of sight
    half = sep / 2 / (wing @ right)
    ages = np.concatenate([np.arange(a0, 5.0, 0.01), np.arange(5.0, 60.0, 0.05)])
    src = [geo.at(geo.tgt, when - datetime.timedelta(seconds=float(a))) for a in ages]
    X0 = ecef(src)
    wa = ages[::200]
    Ws = np.array([cc.wind_ecef(chile, when, src[i])[0] for i in range(0, len(ages), 200)])
    Wsrc = np.array([np.interp(ages, wa, Ws[:, k]) for k in range(3)]).T
    out = dict(frame=frame, sep_m=sep, a0=a0, wscale=wscale, sink=sink, wing_dot_right=float(wing @ right), cells={})
    trails = {}
    for k, name in ((-1, "left"), (1, "right")):
        trails[name] = X0 + k * half * wing + wscale * Wsrc * ages[:, None] - np.outer(ages * sink, up)
    for j, lname in ((-1, "left"), (1, "right")):
        Pj = P + j * half * wing
        Lj = Pj - C
        n = np.linalg.norm(Lj)
        tt = np.linspace(n - 15000.0, n, 6001)
        S = C[None, :] + tt[:, None] * (Lj / n)[None, :]
        dS = tt[1] - tt[0]
        for tname, T in trails.items():
            d, idx = cKDTree(T).query(S)
            for R in radii:
                inside = d <= R
                Lw = float(inside.sum() * dS)
                ice = [mwi / 2 / (math.pi * R * R) * Lw for mwi in mw]
                age = [float(ages[idx[inside]].min()), float(ages[idx[inside]].max())] if inside.any() else None
                out["cells"][f"line_{lname}|trail_{tname}|R{R}"] = dict(length_m=Lw, ice_g_m2=ice, ages_s=age)
    # image direction of the right-lobe trail, at the age where its distance from the lobe matches the measured seed
    seed = m.get("trail_endpoint_seed")
    if seed:
        mr = m["optics"]["mrad_per_pixel"]
        lob = np.mean([lb["center_xy_px"] for lb in m["lobes"]], axis=0)
        dx, dy = seed[0] - lob[0], seed[1] - lob[1]
        meas_ang = math.degrees(math.atan2(-dy, dx))
        meas_len_mrad = math.hypot(dx, dy) * mr
        T = trails["right"]
        Pr = P + half * wing
        dP = (Pr - C) / np.linalg.norm(Pr - C)
        D = (T - C) / np.linalg.norm(T - C, axis=1)[:, None]
        xr = (D - dP) @ right * 1e3
        yu = (D - dP) @ upc * 1e3
        r = np.hypot(xr, yu)
        i = int(np.argmin(np.abs(r - meas_len_mrad)))
        out["trail_direction"] = dict(measured_deg=meas_ang, measured_len_mrad=meas_len_mrad, model_deg=float(
            math.degrees(math.atan2(yu[i], xr[i]))), model_age_s=float(ages[i]))
    return out


if __name__ == "__main__":
    rows = []
    for f in (14200, 15400, 15800, 17350, 17600):
        for a0 in (0.05, 0.5, 1.0):
            for ws in (1.0, 1.5):
                r = frame_model(f, a0=a0, wscale=ws)
                rows.append(r)
                c = r["cells"]

                def tot(line, R):
                    return [c[f"line_{line}|trail_left|R{R}"]["ice_g_m2"][q] + c[f"line_{line}|trail_right|R{R}"]["ice_g_m2"][q]
                            for q in (0, 1)]
                s = f"f{f} a0={a0:4.2f} wind x{ws}: "
                for R in (10, 20, 40):
                    lft, rgt = tot("left", R), tot("right", R)
                    s += f"R{R}: L {lft[0]:.2f}-{lft[1]:.2f} R {rgt[0]:.2f}-{rgt[1]:.2f} | "
                cr = c["line_right|trail_left|R20"]
                s += f"left-trail on right line R20 ages {cr['ages_s']}"
                if "trail_direction" in r:
                    td = r["trail_direction"]
                    s += f" | dir meas {td['measured_deg']:.1f} model {td['model_deg']:.1f} (age {td['model_age_s']:.1f} s)"
                print(s, flush=True)
    print("ice that halves the MX-15 signal, by crystal radius:", {k: round(v, 2) for k, v in HALVE.items()})
    json.dump(rows, open(os.path.join(os.path.dirname(__file__), "two_lobe_trail.json"), "w"), indent=1)
