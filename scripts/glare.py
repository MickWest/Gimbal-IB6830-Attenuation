#!/usr/bin/env python3
"""What the air does to the glare: irradiance per unit source intensity, and glare size, IB6830 against Gimbal.

Run from the case root with SITREC_ROOT set, after compute_paths.py and gimbal_blob.py:
    python3 work/attenuation/scripts/glare.py
Writes results/glare.json and results/glare.log.

1. Irradiance at the aperture per unit radiant intensity of the source: E/I = tau / R^2 (tau: band transmission of
   the path, R: slant range), in both bands (MX-15 3-5 um, ATFLIR 3.7-5 um), 750 K gray source (500 and 1000 K as a
   range). Every ratio compares the two videos in ONE band. The source intensity, the aperture, the detector and
   the display are not in E/I.
2. Glare size against E. If the display level that marks the glare edge is fixed and the point-spread wing falls as
   theta^-n, the glare diameter grows as E^(1/n). n is NOT measured here: one pair of clean IB6830 frames at one
   focal length gives one value for each size measure, with no degree of freedom left, and the pixel uncertainty
   and the frames beside it allow a wide range. So every size factor is given as a function of n.
3. Size measures. IB6830 (Measurements.json, black-hot): the area-equivalent diameter and the long side of the box of
   the whole half-height region, and the mean half-height width of the two lobes. Gimbal (gimbal_blob.py): the same
   two whole-region measures, plus moments and the largest extent, at 50 % and 10 % of the peak contrast, for each
   display polarity. The Gimbal field of view is not known (0.26-0.40 deg in the case): each Gimbal angle is given
   at 0.26, 0.35 and 0.40 deg.
4. Humidity counterfactuals: the IB6830 lines with the water vapor scaled by 0.5-5, and the Gimbal far line with the
   path water of the IB6830 lines.
5. The range along the Gimbal -2.01 deg line at which Gimbal E/I falls to that of an IB6830 frame (same band).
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

WINGSPAN = {"A340-600": 63.45, "F/A-18E/F": 13.62, "F/A-18C/D": 12.31, "B737-800": 35.79, "A320": 35.80}
BANDS = {"MX15": "MX15_3-5um", "ATFLIR": "ATFLIR_3.7-5um"}
TS = (500, 750, 1000)
N_LIST = (1.0, 1.5, 1.73, 2.0, 2.5, 3.0, 4.0)
FOV_DEG = (0.26, 0.35, 0.40)
IB_TRACKING_FRAMES = (8500, 10450, 10850, 11000, 14200, 15400, 15635, 15800, 17350, 17600)


def scale_water(st, f):
    s = dict(st)
    e = st["e_hpa"] * f
    q = 0.622 * e / (st["p_hpa"] - 0.378 * e)
    rho = st["p_hpa"] * 100 / (sp.RD * st["T"] * (1 + 0.608 * q))
    rho_v = q * rho
    s.update(q=q, e_hpa=e, rho=rho, rho_v=rho_v, n_w=rho_v / sp.M_W * sp.NA / 1e6, water_mm=float(np.sum(rho_v * st["ds"])))
    return s


def eband(r, R_km):
    return {f"{b}_{T}K": dict(tau=r["bands"][f"{key}_{T}K"]["total"], E_per_I=r["bands"][f"{key}_{T}K"]["total"] / R_km ** 2)
            for b, key in BANDS.items() for T in TS}


def main():
    P = {r["name"]: r for r in json.load(open(os.path.join(RESULTS, "paths.json")))["paths"]}
    meas = {r["frame"]: r for r in json.load(open(os.path.join(DATA, "geometry", "Measurements.json")))}
    gb = json.load(open(os.path.join(RESULTS, "gimbal_blob.json")))
    out = {"wingspans_m": WINGSPAN, "n_list": N_LIST, "fov_deg": FOV_DEG}

    # 1. E/I, and the IB6830 glare in every measure
    ib = {}
    for f, m in sorted(meas.items()):
        r = P[f"IB6830_ref_f{f}"]
        R = r["range_km"]
        mpp = m["optics"]["mrad_per_pixel"]
        lobes50 = [l["widths"]["0.5"]["px"] for l in m["lobes"]]
        v = dict(range_km=R, water_mm=r["water_mm"], focal_mm=m["focal_readout_mm"], polarity=m["polarity"],
                 bands=eband(r, R), mrad_per_px=mpp,
                 d_eq_px=m["whole_half_height_equivalent_diameter_px"], long_px=float(max(m["whole_half_height_bbox_px"])),
                 lobe_d50_mean_px=float(np.mean(lobes50)), separation_px=m.get("separation_px"),
                 lobe_clipped=[l["core_clipped_fraction"] for l in m["lobes"]], visual=m["visual_assessment"])
        for k in ("d_eq", "long", "lobe_d50_mean"):
            v[f"{k}_mrad"] = v[f"{k}_px"] * mpp
            v[f"{k}_m"] = v[f"{k}_mrad"] * R
            v[f"{k}_over_wingspan"] = v[f"{k}_m"] / WINGSPAN["A340-600"]
        ib[f] = v
    out["ib6830"] = ib
    gim = {}
    for name, r in P.items():
        if r["group"] == "G_hyp":
            gim[name[len("G_hyp_"):]] = dict(range_km=r["range_km"], water_mm=r["water_mm"], bands=eband(r, r["range_km"]))
    out["gimbal"] = gim
    print("IB6830 (750 K):  frame focal  R km  water mm  tau MX15 ATFLIR  E/I MX15  d_eq mrad m wingspan | long side m wingspan")
    for f, v in ib.items():
        b = v["bands"]
        print(f"  f{f:5d} {v['focal_mm']:4d} {v['range_km']:6.1f} {v['water_mm']:6.1f}  {b['MX15_750K']['tau']:.3f} "
              f"{b['ATFLIR_750K']['tau']:.3f}  {b['MX15_750K']['E_per_I']:.3e}  {v['d_eq_mrad']:.3f} {v['d_eq_m']:5.1f} "
              f"{v['d_eq_over_wingspan']:.2f} | {v['long_m']:5.1f} {v['long_over_wingspan']:.2f}")
    print("Gimbal (750 K), bearing 261:")
    for k, v in gim.items():
        if "_b261_" in k:
            print(f"  {k:24s} R {v['range_km']:6.1f} km  water {v['water_mm']:5.1f} mm  tau MX15 {v['bands']['MX15_750K']['tau']:.3f} "
                  f"ATFLIR {v['bands']['ATFLIR_750K']['tau']:.3f}")

    # 2. the exponent n: what one pair can and cannot say
    ex = {}
    for a, b in ((10450, 14200), (11000, 17600), (10450, 17350), (14200, 17350)):
        row = {}
        for band in BANDS:
            Er = ib[a]["bands"][f"{band}_750K"]["E_per_I"] / ib[b]["bands"][f"{band}_750K"]["E_per_I"]
            row[f"E_ratio_{band}"] = Er
        Er = row["E_ratio_MX15"]
        row["range_part"] = (ib[b]["range_km"] / ib[a]["range_km"]) ** 2
        row["air_part_MX15"] = ib[a]["bands"]["MX15_750K"]["tau"] / ib[b]["bands"]["MX15_750K"]["tau"]
        for meas_k in ("d_eq", "long", "lobe_d50_mean"):
            dr = ib[a][f"{meas_k}_px"] / ib[b][f"{meas_k}_px"]
            row[f"size_ratio_{meas_k}"] = dr
            row[f"n_{meas_k}"] = math.log(Er) / math.log(dr) if dr > 1 else None
        for dpx in (1.0, 3.0):
            ns = []
            for sa in (-dpx, dpx):
                for sb in (-dpx, dpx):
                    dr = (ib[a]["d_eq_px"] + sa) / (ib[b]["d_eq_px"] + sb)
                    ns.append(math.log(Er) / math.log(dr) if dr > 1 else float("inf"))
            row[f"n_d_eq_pm{dpx:g}px"] = [min(ns), max(ns)]
        if ib[a]["separation_px"] and ib[b]["separation_px"]:
            row["separation_ratio"] = ib[a]["separation_px"] / ib[b]["separation_px"]
            row["range_ratio"] = ib[b]["range_km"] / ib[a]["range_km"]
        ex[f"f{a}/f{b} ({ib[a]['focal_mm']}/{ib[b]['focal_mm']} mm)"] = row
    n_ref = ex["f10450/f14200 (675/675 mm)"]["n_d_eq"]
    resid = {}
    for f in (1408, 8500, 15400, 15800, 17350):
        pred = ib[10450]["d_eq_px"] * (ib[f]["bands"]["MX15_750K"]["E_per_I"] / ib[10450]["bands"]["MX15_750K"]["E_per_I"]) ** (1 / n_ref)
        resid[f"f{f}"] = dict(measured_px=ib[f]["d_eq_px"], predicted_px=pred, miss=ib[f]["d_eq_px"] / pred - 1,
                              visual=ib[f]["visual"][:80])
    out["exponent"] = dict(pairs=ex, other_675mm_frames_against_clean_pair_n=resid, n_clean_pair_d_eq=n_ref)
    for k, v in ex.items():
        print(f"  {k:28s} E ratio {v['E_ratio_MX15']:.3f} (range {v['range_part']:.3f} x air {v['air_part_MX15']:.3f}); "
              + "; ".join(f"{m_} ratio {v[f'size_ratio_{m_}']:.3f} n {v[f'n_{m_}']:.2f}" if v[f'n_{m_}'] else f"{m_} ratio {v[f'size_ratio_{m_}']:.3f}"
                          for m_ in ("d_eq", "long", "lobe_d50_mean"))
              + f"; d_eq +-1 px: n {v['n_d_eq_pm1px'][0]:.2f}-{v['n_d_eq_pm1px'][1]:.2f}; +-3 px: "
                f"{v['n_d_eq_pm3px'][0]:.2f}-{v['n_d_eq_pm3px'][1]:.2f}"
              + (f"; lobe separation ratio {v['separation_ratio']:.3f} (range ratio {v['range_ratio']:.3f})" if "separation_ratio" in v else ""))
    for k, v in resid.items():
        print(f"  {k}: d_eq {v['measured_px']:.1f} px, n = {n_ref:.2f} from 10450 predicts {v['predicted_px']:.1f} px ({v['miss']:+.0%})")

    # 3. the Gimbal glare in every measure, as an angle and as a length
    s, jump = gb["summary"], gb["polarity_change"]
    gg = {}
    for pol in ("white-hot", "black-hot"):
        for lev in ("L50", "L10"):
            for mk in ("d_eq", "major", "feret", "bbox_long"):
                mrad35 = s[f"{pol}_{lev}_{mk}_mrad"]["median"]
                row = {}
                for fov in FOV_DEG:
                    mr = mrad35 * fov / 0.35
                    row[f"fov{fov}"] = {h: dict(mrad=mr, length_m=mr * gim[f"E21_J200_b261_{h}"]["range_km"],
                                                over_FA18EF=mr * gim[f"E21_J200_b261_{h}"]["range_km"] / WINGSPAN["F/A-18E/F"],
                                                over_B737=mr * gim[f"E21_J200_b261_{h}"]["range_km"] / WINGSPAN["B737-800"])
                                        for h in GIMBAL_RANGES_NM}
                gg[f"{pol}_{lev}_{mk}"] = row
    out["gimbal_glare"] = gg
    out["gimbal_polarity_change"] = jump
    print("Gimbal glare (medians), far range, field of view 0.26 / 0.35 / 0.40 deg:")
    for k, v in gg.items():
        print(f"  {k:28s} " + " / ".join(f"{v[f'fov{fov}']['far']['mrad']:.3f} mrad {v[f'fov{fov}']['far']['length_m']:.1f} m "
                                         f"({v[f'fov{fov}']['far']['over_FA18EF']:.2f} F/A-18E/F)" for fov in FOV_DEG))

    # 4. humidity counterfactuals
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    xs = cross_sections()
    geo = IB6830Geometry()
    out["humidity_scaled"] = {}
    for f in (11000, 17350):
        when, cam, tgt = geo.ends(f)
        st = sp.path_state(chile, when, cam, tgt)
        row = {}
        for fac in (0.5, 1, 2, 3, 5):
            s2 = scale_water(st, fac)
            tb = sp.band_table(xs.nu, sp.transmission(s2, xs), T_srcs=(750,))
            row[f"x{fac}"] = dict(water_mm=s2["water_mm"], tau_MX15=tb["MX15_3-5um_750K"]["total"],
                                  tau_ATFLIR=tb["ATFLIR_3.7-5um_750K"]["total"])
        for v in row.values():
            v["relative_signal_MX15"] = v["tau_MX15"] / row["x1"]["tau_MX15"]
            v["size_factor"] = {f"n{n}": v["relative_signal_MX15"] ** (1 / n) for n in N_LIST}
        out["humidity_scaled"][f"IB6830_f{f}"] = row
        print(f"IB6830 f{f}, vapor scaled: " + "; ".join(f"{k}: {v['water_mm']:.0f} mm tau {v['tau_MX15']:.3f} "
                                                        f"signal {v['relative_signal_MX15']:.2f}" for k, v in row.items()))
    gim_atm = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), ["2015-01-21", "2015-01-22"])
    t0 = GIMBAL_EVENINGS["E21"]
    lat, lon = GIMBAL_SITES["J200"]
    cam = (lat, lon, height_of_pressure(gim_atm, t0, lat, lon, isa_pressure_hpa(GIMBAL_PRESSURE_ALT_FT)))
    tgt = sp.point_at(cam, GIMBAL_HEADING_DEG + GIMBAL_AZ_START, GIMBAL_EL_DEG, GIMBAL_RANGES_NM["far"] * NM)
    st = sp.path_state(gim_atm, t0, cam, tgt)
    out["gimbal_far_with_ib_water"] = {}
    for target_mm in (P["IB6830_ref_f11000"]["water_mm"], P["IB6830_ref_f17350"]["water_mm"]):
        s2 = scale_water(st, target_mm / st["water_mm"])
        tb = sp.band_table(xs.nu, sp.transmission(s2, xs), T_srcs=(750,))
        out["gimbal_far_with_ib_water"][f"{target_mm:.0f}mm"] = dict(
            water_mm=s2["water_mm"], tau_MX15=tb["MX15_3-5um_750K"]["total"], tau_ATFLIR=tb["ATFLIR_3.7-5um_750K"]["total"])
        print(f"Gimbal far (E21 J200) with {s2['water_mm']:.0f} mm of vapor on its line: tau MX15 "
              f"{tb['MX15_3-5um_750K']['total']:.3f}, ATFLIR {tb['ATFLIR_3.7-5um_750K']['total']:.3f}")

    # 5. E ratios and size factors, Gimbal hypothesis over IB6830 frame, one band at a time
    out["ratios"] = {}
    for gk in ("E20_J200_b261_near", "E20_J200_b261_middle", "E20_J200_b261_far", "E21_J200_b261_near",
               "E21_J200_b261_middle", "E21_J200_b261_far", "E20_J300_b261_far", "E21_C150_b261_far",
               "E20_J300_b322_far", "E21_J100_b261_far"):
        for f in (10450, 11000, 14200, 17350, 17600):
            row = {}
            for band in BANDS:
                Er = gim[gk]["bands"][f"{band}_750K"]["E_per_I"] / ib[f]["bands"][f"{band}_750K"]["E_per_I"]
                rr = [gim[gk]["bands"][f"{band}_{T}K"]["E_per_I"] / ib[f]["bands"][f"{band}_{T}K"]["E_per_I"] for T in (500, 1000)]
                row[band] = dict(E_ratio=Er, E_ratio_500_1000K=[min(rr), max(rr)],
                                 air_part=gim[gk]["bands"][f"{band}_750K"]["tau"] / ib[f]["bands"][f"{band}_750K"]["tau"],
                                 size_factor={f"n{n}": Er ** (1 / n) for n in N_LIST})
            row["range_part"] = (ib[f]["range_km"] / gim[gk]["range_km"]) ** 2
            out["ratios"][f"{gk}/f{f}"] = row
    for k, v in out["ratios"].items():
        if k.split("/")[1] in ("f11000", "f17350") and "J200" in k:
            print(f"  {k:28s} range part {v['range_part']:6.2f}; " + "; ".join(
                f"{b}: E ratio {v[b]['E_ratio']:6.2f} (air {v[b]['air_part']:.2f}), size n=1.5/2/3: "
                f"{v[b]['size_factor']['n1.5']:.2f}/{v[b]['size_factor']['n2.0']:.2f}/{v[b]['size_factor']['n3.0']:.2f}"
                for b in BANDS))

    # 6. range along the Gimbal line at which Gimbal E/I falls to that of an IB6830 frame
    cross = {}
    for ev in GIMBAL_EVENINGS:
        rows = sorted((r for r in P.values() if r["group"] == "G_sweep_el" and r.get("evening") == ev), key=lambda r: r["range_nm"])
        nm = np.array([r["range_nm"] for r in rows], float)
        for band in BANDS:
            lnE = np.log([r["bands"][f"{BANDS[band]}_750K"]["total"] / r["range_km"] ** 2 for r in rows])
            for f in (11000, 17350, 17600):
                target = math.log(ib[f]["bands"][f"{band}_750K"]["E_per_I"])
                k = np.where(lnE <= target)[0]
                if k.size == 0:
                    cross[f"{ev}_{band}_f{f}"] = None
                    continue
                k = k[0]
                x = nm[k - 1] + (target - lnE[k - 1]) / (lnE[k] - lnE[k - 1]) * (nm[k] - nm[k - 1])
                cross[f"{ev}_{band}_f{f}"] = float(x)
    out["crossover_range_nm"] = cross
    print("Range (NM) along the -2.01 deg line at which Gimbal E/I equals IB6830 (same band): " +
          ", ".join(f"{k} {('beyond 80' if v is None else f'{v:.0f}')}" for k, v in cross.items()))

    out["run"] = run_record([os.path.join(RESULTS, n) for n in ("paths.json", "gimbal_blob.json")] +
                            [os.path.join(DATA, "geometry", "Measurements.json")])
    write_json("glare.json", out)


if __name__ == "__main__":
    main()
