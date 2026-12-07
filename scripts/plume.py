#!/usr/bin/env python3
"""A hot exhaust gas as the source: how well does its emission pass each line of sight, against a gray body?

Run from the case root with SITREC_ROOT set, after compute_paths.py:  python3 work/attenuation/scripts/plume.py
Writes results/plume.json.

A gray body (metal: tail pipe, nozzle, airframe) emits a smooth spectrum. A hot exhaust gas emits in the lines of
CO2 and H2O, most of all at the 4.3 um CO2 band, which the cold air on the line absorbs again. So the same line of
sight passes a smaller share of a plume's emission than of a gray body's, and the share depends on how much CO2 and
H2O is on the line, and how cold it is.

Plume model (an estimate, not a measured exhaust): one uniform layer of 4 % CO2 and 4 % H2O by volume at 650 K and
334 hPa, 2, 5 or 20 m thick. Emission B(nu, 650 K) (1 - exp(-tau_plume)), in photon radiance. Line cross sections
from the same HITRAN files and line profile code as the air (SlantPathMwir.cross_section), with H2O self-broadening
as p (1 + 4 x_w). HITRAN holds the hot bands only in part: at 650 K it misses some emission in the band wings, where
the air passes more light, so the plume share here is a lower limit for a real plume. No continuum in the plume.

For each line: the band share of the plume emission that arrives, tau_plume_band = sum(w_p T_air) / sum(w_p), with
w_p the plume's photon radiance in the band; the same for the 750 K gray body; and a mixed source (half of the band
photon radiance from each).
"""
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DATA, RESULTS, GIMBAL_AZ_START, GIMBAL_EL_DEG, GIMBAL_EVENINGS, GIMBAL_HEADING_DEG,  # noqa: E402
                    GIMBAL_PRESSURE_ALT_FT, GIMBAL_RANGES_NM, GIMBAL_SITES, NM, IB6830Geometry, cross_sections,
                    height_of_pressure, isa_pressure_hpa, run_record, sp, write_json)

T_PLUME, P_PLUME, X_CO2, X_H2O = 650.0, 334.0, 0.04, 0.04
THICK_M = (2.0, 5.0, 20.0)
SMIN = {"H2O": 1e-30, "CO2": 1e-30}
BANDS = {"MX15": (3.0, 5.0), "ATFLIR": (3.7, 5.0)}


def plume_tau(xs_nu, thick_m):
    hit = os.path.join(DATA, "hitran")
    n_tot = P_PLUME * 100 / (sp.KB * T_PLUME) / 1e6                  # cm-3
    taus = []
    for mol, x, p_eff in (("H2O", X_H2O, P_PLUME * (1 + 4 * X_H2O)), ("CO2", X_CO2, P_PLUME)):
        L = sp.read_par(os.path.join(hit, f"{mol}.par"), mol, SMIN[mol])
        if mol != "H2O":
            L["S"] = L["S"] / sp.VMR[mol]                             # read_par scales fixed gases by their air VMR
        qtab = {int(g): sp.load_q(hit, int(g)) for g in np.unique(L["gid"])}
        sig = sp.cross_section(L, p_eff, T_PLUME, qtab, float(xs_nu[0]), xs_nu.size, float(xs_nu[1] - xs_nu[0]),
                               pedestal=False)
        taus.append(sig * x * n_tot * thick_m * 100.0)
        print(f"plume {mol}: {L['nu'].size} lines, peak tau {np.max(taus[-1]):.3g} at {thick_m:g} m", flush=True)
    return taus[0] + taus[1]


def lines(xs):
    geo = IB6830Geometry()
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    gim = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), ["2015-01-20", "2015-01-21", "2015-01-22"])
    out = {}
    for f in (10450, 11000, 14200, 17350):
        when, cam, tgt = geo.ends(f)
        out[f"IB6830_f{f}"] = sp.transmission(sp.path_state(chile, when, cam, tgt), xs)["total"]
    p_cam = isa_pressure_hpa(GIMBAL_PRESSURE_ALT_FT)
    for ev, t0 in GIMBAL_EVENINGS.items():
        lat, lon = GIMBAL_SITES["J200"]
        cam = (lat, lon, height_of_pressure(gim, t0, lat, lon, p_cam))
        for hyp in ("near", "far"):
            tgt = sp.point_at(cam, GIMBAL_HEADING_DEG + GIMBAL_AZ_START, GIMBAL_EL_DEG, GIMBAL_RANGES_NM[hyp] * NM)
            out[f"G_{ev}_J200_{hyp}"] = sp.transmission(sp.path_state(gim, t0, cam, tgt), xs)["total"]
    return out


def main():
    xs = cross_sections()
    nu = xs.nu
    taus_air = lines(xs)
    planck = sp.photon_weight(nu, T_PLUME)
    gray = sp.photon_weight(nu, 750.0)
    res = {"model": dict(T_K=T_PLUME, p_hpa=P_PLUME, x_co2=X_CO2, x_h2o=X_H2O, thick_m=THICK_M, s_min=SMIN), "rows": {}}
    for th in THICK_M:
        tp = plume_tau(nu, th)
        emis = planck * (1 - np.exp(-tp))
        for bname, (lo, hi) in BANDS.items():
            m = (nu >= 1e4 / hi) & (nu <= 1e4 / lo)
            for lname, ta in taus_air.items():
                Ta = np.exp(-ta[m])
                share_p = float(np.sum(emis[m] * Ta) / np.sum(emis[m]))
                share_g = float(np.sum(gray[m] * Ta) / np.sum(gray[m]))
                # half the band photon radiance from each source
                share_mix = float(0.5 * share_g + 0.5 * share_p)
                res["rows"][f"{bname}_{th:g}m_{lname}"] = dict(band=bname, thick_m=th, line=lname, plume=share_p,
                                                               gray750=share_g, mixed=share_mix,
                                                               plume_band_emissivity=float(np.sum(emis[m]) / np.sum(planck[m])))
    print(f"{'row':40s} {'plume':>8s} {'gray':>8s} {'mixed':>8s}")
    for k, v in res["rows"].items():
        print(f"{k:40s} {v['plume']:8.4f} {v['gray750']:8.4f} {v['mixed']:8.4f}  band emissivity {v['plume_band_emissivity']:.3f}")
    ratios = {}
    for bname in BANDS:
        for th in THICK_M:
            for ev in GIMBAL_EVENINGS:
                for f in (11000, 17350):
                    g = res["rows"][f"{bname}_{th:g}m_G_{ev}_J200_far"]
                    i = res["rows"][f"{bname}_{th:g}m_IB6830_f{f}"]
                    ratios[f"{bname}_{th:g}m_G{ev}far/f{f}"] = dict(plume=g["plume"] / i["plume"],
                                                                     gray=g["gray750"] / i["gray750"],
                                                                     mixed=g["mixed"] / i["mixed"])
    res["ratios_far_over_IB"] = ratios
    for k, v in ratios.items():
        print(f"{k:34s} transmission ratio plume {v['plume']:.2f}, gray {v['gray']:.2f}, mixed {v['mixed']:.2f}")
    hit = os.path.join(DATA, "hitran")
    res["run"] = run_record([os.path.join(hit, "H2O.par"), os.path.join(hit, "CO2.par")])
    write_json("plume.json", res)


if __name__ == "__main__":
    main()
