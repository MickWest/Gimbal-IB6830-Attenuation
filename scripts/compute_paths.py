#!/usr/bin/env python3
"""Water, air mass and 3-5 um transmission along every line of sight of the attenuation work.

Run from the case root with SITREC_ROOT set:  python3 work/attenuation/scripts/compute_paths.py
Writes results/paths.json (every path, with the run record), results/paths.csv (one row per path),
results/spectra.npz and results/path_profiles.npz (for the figures).

Path sets:
  IB6830_ref    the 12 reference frames of the IB6830 display study, ERA5 3-D field at the frame time
  IB6830_series every 150th frame inside the infrared intervals, 1200-17850
  G_hyp         Gimbal, evenings of 20 and 21 Jan (01Z): 4 places x 2 bearings (video start, end) x near/middle/far
  G_sweep       Gimbal at J200, bearing 261, each evening: slant range 1-120 NM along el -2.01 deg, and level
  G_time        Gimbal near and far at each of the 4 places, 21Z to 03Z of each evening and of the paper's date
  G_brg         Gimbal far at J200 and J300 on 8 bearings (0-315 deg), 20 Jan 21Z and 01Z, 21 Jan 01Z (heading assumed)
  G_el          Gimbal far at J200 with el -1.5 and -2.5 deg, each evening
  G_paper       Gimbal far, 4 places, the paper's date (2015-01-25 02Z), as a sensitivity
  swap          IB6830 lines of sight through Gimbal-evening columns, and Gimbal lines through Chilean columns
  patch         IB6830 frames 15400 and 17350 with the last 1-30 km of the path at ice or water saturation
"""
import datetime
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CIA, DATA, MTCKD, RESULTS, TABLE, TABLE5, UTC, GIMBAL_AZ_END, GIMBAL_BEARINGS_SWEEP,  # noqa: E402
                    cross_sections, GIMBAL_AZ_START, GIMBAL_EL_DEG, GIMBAL_HEADING_DEG,  # noqa: E402
                    GIMBAL_PRESSURE_ALT_FT, GIMBAL_ERA5_DATES, GIMBAL_EVENINGS, GIMBAL_PAPER_TIME, GIMBAL_RANGES_NM,
                    GIMBAL_SITES, gimbal_time_sweep, IB_IR_INTERVALS, IB_REF_FRAMES, NM, IB6830Geometry,
                    height_of_pressure, isa_pressure_hpa, run_record, sp, write_csv, write_json)

KEY_SPECTRA = ["IB6830_ref_f10450", "IB6830_ref_f11000", "IB6830_ref_f14200", "IB6830_ref_f17350",
               "G_hyp_E20_J200_b261_far", "G_hyp_E20_J200_b261_middle", "G_hyp_E20_J200_b261_near",
               "G_hyp_E21_J200_b261_far", "G_hyp_E21_J200_b261_middle", "G_hyp_E21_J200_b261_near",
               "swap_IBf11000_in_G_E20_J200", "swap_IBf11000_in_G_E21_J200", "swap_GE20far_in_IB_camera",
               "swap_GE20far_in_IB_inland"]


def saturate_tail(st, last_m, over="ice"):
    """A copy of a path state with exactly the last `last_m` meters of path weight at 100 % relative humidity.

    The sample that the boundary crosses is split in two (the same state, its weight divided), so that the
    saturated weight is `last_m` exactly. Every value that depends on the humidity is computed again, the
    reported ones too (rh_ice, rh_water, air_kg_m2). n_air = p / (k T) does not change."""
    n = st["s"].size
    ds = st["ds"]
    back = np.concatenate([np.cumsum(ds[::-1])[::-1], [0.0]])     # back[i]: weight of samples i..n-1
    i0 = int(np.argmax(back <= last_m))                             # the first sample wholly in the tail
    s = dict(st)
    if 0 < i0:
        j = i0 - 1
        f = (last_m - back[i0]) / ds[j]
        if f > 0:
            per = [k for k, v in st.items() if isinstance(v, np.ndarray) and v.shape == (n,)]
            for k in per:
                s[k] = np.insert(st[k], j + 1, st[k][j])
            s["ds"][j], s["ds"][j + 1] = (1 - f) * ds[j], f * ds[j]
            i0 = j + 1
    tail = np.arange(s["s"].size) >= i0
    T, p = s["T"], s["p_hpa"]
    es = (sp.e_sat_ice if over == "ice" else sp.e_sat_water)(T) / 100.0          # hPa
    e = np.where(tail, np.maximum(s["e_hpa"], es), s["e_hpa"])
    q = 0.622 * e / (p - 0.378 * e)
    rho = p * 100 / (sp.RD * T * (1 + 0.608 * q))
    rho_v = q * rho
    s.update(q=q, e_hpa=e, rho=rho, rho_v=rho_v, n_w=rho_v / sp.M_W * sp.NA / 1e6,
             rh_water=e * 100 / sp.e_sat_water(T), rh_ice=e * 100 / sp.e_sat_ice(T),
             water_mm=float(np.sum(rho_v * s["ds"])), air_kg_m2=float(np.sum(rho * s["ds"])),
             cum_water_mm=np.cumsum(rho_v * s["ds"]), saturated_m=float(np.sum(s["ds"][tail])))
    return s


def summarise(name, group, when, a, b, st, xs, xs5, extra=None, sens=False, keep=None):
    parts = sp.transmission(st, xs)
    bands = sp.band_table(xs.nu, parts)
    row = dict(name=name, group=group, utc=when.isoformat() if when else "", a_lat=a[0], a_lon=a[1], a_h_m=a[2],
               b_lat=b[0], b_lon=b[1], b_h_m=b[2], range_km=st["range_m"] / 1e3, water_mm=st["water_mm"],
               air_kg_m2=st["air_kg_m2"], h_min_m=float(st["h"].min()), h_max_m=float(st["h"].max()),
               rh_ice_max=float(st["rh_ice"].max()), extrapolated=st["extrapolated"], clamped=parts["clamped"],
               bands=bands)
    if extra:
        row.update(extra)
    if sens:
        row["sens"] = {
            "fixed_cut5": sp.band_table(xs5.nu, sp.transmission(st, xs5), T_srcs=(750,)),
            "continuum_x0.5": sp.band_table(xs.nu, sp.transmission(st, xs, continuum_scale=0.5), T_srcs=(750,)),
            "continuum_x2": sp.band_table(xs.nu, sp.transmission(st, xs, continuum_scale=2.0), T_srcs=(750,)),
            "no_n2_cia": sp.band_table(xs.nu, sp.transmission(st, xs, n2_cia=False), T_srcs=(750,)),
        }
    if keep is not None and name in KEY_SPECTRA:
        tr = np.exp(-parts["total"])
        nb = 200                                                   # 1 cm-1 bins
        m = (tr.size // nb) * nb
        keep["spectra"][name] = tr[:m].reshape(-1, nb).mean(1).astype(np.float32)
        keep["spectra"]["nu"] = xs.nu[:m].reshape(-1, nb).mean(1)
        for part in ("h2o_lines", "fixed_lines", "h2o_continuum", "n2_cia"):
            keep["spectra"][f"{name}__{part}"] = np.exp(-parts[part])[:m].reshape(-1, nb).mean(1).astype(np.float32)
        keep["profiles"][name] = np.stack([st["s"], st["h"], st["rho_v"], st["cum_water_mm"], st["T"],
                                           st["rh_ice"], st["p_hpa"]]).astype(np.float32)
    return row


def main():
    xs = cross_sections()
    xs5 = cross_sections(TABLE5)
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    gim = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), GIMBAL_ERA5_DATES)
    geo = IB6830Geometry()
    geo_ref = IB6830Geometry(geometric=False)          # the reference study's heights (Mode C taken as geometric)
    keep = {"spectra": {}, "profiles": {}}
    rows = []

    # --- IB6830: check the geometry against the reference study, then the paths
    ref = {r["frame"]: r for r in json.load(open(os.path.join(DATA, "geometry", "Measurements.json")))}
    for f in IB_REF_FRAMES:
        when, cam, tgt0 = geo_ref.ends(f)
        d0 = sp.path_state(chile, when, cam, tgt0)["range_m"] - ref[f]["geometry"]["range_m"]
        assert abs(d0) < 1.0, (f, d0)                   # same tracks, same heights, same interpolation: same range
        when, cam, tgt = geo.ends(f)
        st = sp.path_state(chile, when, cam, tgt)
        d = st["range_m"] - ref[f]["geometry"]["range_m"]   # the change of range from the Mode C conversion (W-15r2)
        stk = sp.path_state(chile, when, cam, tgt, k=0.13)
        r = summarise(f"IB6830_ref_f{f}", "IB6830_ref", when, cam, tgt, st, xs, xs5,
                      extra=dict(frame=f, focal_mm=ref[f]["focal_readout_mm"], range_check_m=d), sens=True, keep=keep)
        r["sens"]["refraction_k0.13"] = sp.band_table(xs.nu, sp.transmission(stk, xs), T_srcs=(750,))
        r["sens"]["refraction_k0.13_water_mm"] = stk["water_mm"]
        rows.append(r)
        print(f"{r['name']}: R {r['range_km']:.1f} km, water {r['water_mm']:.2f} mm, "
              f"tau(MX15, 750 K) {r['bands']['MX15_3-5um_750K']['total']:.3f}", flush=True)
    for lo, hi in IB_IR_INTERVALS:
        for f in range(max(lo, 1200), hi + 1, 150):
            when, cam, tgt = geo.ends(f)
            st = sp.path_state(chile, when, cam, tgt)
            rows.append(summarise(f"IB6830_series_f{f}", "IB6830_series", when, cam, tgt, st, xs, xs5, extra=dict(frame=f)))

    # --- Gimbal
    p_cam = isa_pressure_hpa(GIMBAL_PRESSURE_ALT_FT)
    bearings = {"b261": GIMBAL_HEADING_DEG + GIMBAL_AZ_START, "b322": GIMBAL_HEADING_DEG + GIMBAL_AZ_END}

    def gimbal_path(site, when, brg, el, rng_nm):
        lat, lon = GIMBAL_SITES[site]
        h = height_of_pressure(gim, when, lat, lon, p_cam)
        cam = (lat, lon, h)
        tgt = sp.point_at(cam, brg, el, rng_nm * NM)
        return cam, tgt

    for ev, t0 in GIMBAL_EVENINGS.items():
        for site in GIMBAL_SITES:
            for bname, brg in bearings.items():
                for hyp, rng in GIMBAL_RANGES_NM.items():
                    cam, tgt = gimbal_path(site, t0, brg, GIMBAL_EL_DEG, rng)
                    st = sp.path_state(gim, t0, cam, tgt)
                    sens = site == "J200" and bname == "b261"
                    r = summarise(f"G_hyp_{ev}_{site}_{bname}_{hyp}", "G_hyp", t0, cam, tgt, st, xs, xs5,
                                  extra=dict(evening=ev, site=site, bearing_deg=brg, el_deg=GIMBAL_EL_DEG, range_nm=rng,
                                             hypothesis=hyp, camera_pressure_hpa=p_cam), sens=sens, keep=keep)
                    if sens:
                        stk = sp.path_state(gim, t0, cam, tgt, k=0.13)
                        r["sens"]["refraction_k0.13"] = sp.band_table(xs.nu, sp.transmission(stk, xs), T_srcs=(750,))
                    rows.append(r)
                    print(f"{r['name']}: cam {cam[2]:.0f} m, tgt {tgt[2]:.0f} m, water {r['water_mm']:.3f} mm, "
                          f"tau {r['bands']['MX15_3-5um_750K']['total']:.3f}", flush=True)
        for rng in range(1, 121):
            cam, tgt = gimbal_path("J200", t0, bearings["b261"], GIMBAL_EL_DEG, rng)
            st = sp.path_state(gim, t0, cam, tgt)
            rows.append(summarise(f"G_sweep_el_{ev}_{rng}nm", "G_sweep_el", t0, cam, tgt, st, xs, xs5,
                                  extra=dict(evening=ev, range_nm=rng)))
            tgt_l = sp.point_at(cam, bearings["b261"], 0.0, rng * NM)
            st = sp.path_state(gim, t0, cam, tgt_l)
            rows.append(summarise(f"G_sweep_level_{ev}_{rng}nm", "G_sweep_level", t0, cam, tgt_l, st, xs, xs5,
                                  extra=dict(evening=ev, range_nm=rng)))
        for el in (-1.5, -2.5):
            cam, tgt = gimbal_path("J200", t0, bearings["b261"], el, GIMBAL_RANGES_NM["far"])
            st = sp.path_state(gim, t0, cam, tgt)
            rows.append(summarise(f"G_el_{ev}_{el}", "G_el", t0, cam, tgt, st, xs, xs5, extra=dict(evening=ev, el_deg=el)))
    for tname, when in gimbal_time_sweep().items():
        for site in GIMBAL_SITES:
            for hyp in ("near", "far"):
                cam, tgt = gimbal_path(site, when, bearings["b261"], GIMBAL_EL_DEG, GIMBAL_RANGES_NM[hyp])
                st = sp.path_state(gim, when, cam, tgt)
                rows.append(summarise(f"G_time_{site}_{tname}_{hyp}", "G_time", when, cam, tgt, st, xs, xs5,
                                      extra=dict(time=tname, evening=tname[:3], site=site, hypothesis=hyp)))
    brg_times = {"E20_21Z": datetime.datetime(2015, 1, 20, 21, tzinfo=UTC), "E20_01Z": GIMBAL_EVENINGS["E20"],
                 "E21_01Z": GIMBAL_EVENINGS["E21"]}
    for tname, when in brg_times.items():
        for site in ("J200", "J300"):
            for brg in GIMBAL_BEARINGS_SWEEP:
                cam, tgt = gimbal_path(site, when, brg, GIMBAL_EL_DEG, GIMBAL_RANGES_NM["far"])
                st = sp.path_state(gim, when, cam, tgt)
                rows.append(summarise(f"G_brg_{tname}_{site}_{brg:03d}", "G_brg", when, cam, tgt, st, xs, xs5,
                                      extra=dict(time=tname, site=site, bearing_deg=brg, hypothesis="far")))
    for site in GIMBAL_SITES:                                    # the paper's date, as a sensitivity
        cam, tgt = gimbal_path(site, GIMBAL_PAPER_TIME, bearings["b261"], GIMBAL_EL_DEG, GIMBAL_RANGES_NM["far"])
        st = sp.path_state(gim, GIMBAL_PAPER_TIME, cam, tgt)
        rows.append(summarise(f"G_paper_{site}_far", "G_paper", GIMBAL_PAPER_TIME, cam, tgt, st, xs, xs5,
                              extra=dict(site=site, hypothesis="far")))

    # --- swap tests: each geometry through the other day's air (one column used everywhere)
    ib_mid = datetime.datetime(2014, 11, 11, 16, 57, tzinfo=UTC)
    cols = {"IB_camera": chile.profile_at(ib_mid, -33.9, -71.85),
            "IB_inland": chile.profile_at(ib_mid, -32.9, -70.6)}
    for ev, t0 in GIMBAL_EVENINGS.items():
        for site in ("J200", "J300"):
            cols[f"G_{ev}_{site}"] = gim.profile_at(t0, *GIMBAL_SITES[site])
    for f in (10450, 11000, 14200, 17350):
        when, cam, tgt = geo.ends(f)
        for cname in cols:
            st = sp.path_state(cols[cname], when, cam, tgt)
            rows.append(summarise(f"swap_IBf{f}_in_{cname}", "swap", when, cam, tgt, st, xs, xs5,
                                  extra=dict(frame=f, column=cname), keep=keep))
    for ev, t0 in GIMBAL_EVENINGS.items():
        for hyp in ("near", "middle", "far"):
            cam, tgt = gimbal_path("J200", t0, bearings["b261"], GIMBAL_EL_DEG, GIMBAL_RANGES_NM[hyp])
            for cname in ("IB_camera", "IB_inland", f"G_{ev}_J200"):
                st = sp.path_state(cols[cname], t0, cam, tgt)
                rows.append(summarise(f"swap_G{ev}{hyp}_in_{cname}", "swap", t0, cam, tgt, st, xs, xs5,
                                      extra=dict(evening=ev, hypothesis=hyp, column=cname), keep=keep))

    # --- a humid patch at the aircraft: the last X km of the path saturated
    for f in (15400, 17350):
        when, cam, tgt = geo.ends(f)
        st = sp.path_state(chile, when, cam, tgt, n=3001)
        base = summarise(f"patch_f{f}_none", "patch", when, cam, tgt, st, xs, xs5, extra=dict(frame=f, last_km=0, over=""))
        rows.append(base)
        for over in ("ice", "water"):
            for km in (1, 3, 10, 30):
                s2 = saturate_tail(st, km * 1000.0, over)
                assert abs(s2["saturated_m"] - km * 1000.0) < 1e-6, (f, over, km, s2["saturated_m"])
                rows.append(summarise(f"patch_f{f}_{over}_{km}km", "patch", when, cam, tgt, s2, xs, xs5,
                                      extra=dict(frame=f, last_km=km, over=over, saturated_m=s2["saturated_m"])))

    rec = run_record([TABLE, TABLE5, MTCKD, os.path.join(CIA, "N2-air_2018.cia"), os.path.join(CIA, "N2-H2O_2018.cia")] + [os.path.join(DATA, "geometry", n) for n in sorted(os.listdir(os.path.join(DATA, "geometry")))
                           if not n.startswith(".")])
    rec["cross_section_table"] = xs.meta
    rec["mtckd"] = xs.mtckd_title
    write_json("paths.json", {"run": rec, "paths": rows})
    flat = []
    for r in rows:
        b = r["bands"]
        flat.append({k: v for k, v in r.items() if k not in ("bands", "sens")} | {
            "tau_MX15_750K": b["MX15_3-5um_750K"]["total"], "tau_MX15_500K": b["MX15_3-5um_500K"]["total"],
            "tau_MX15_1000K": b["MX15_3-5um_1000K"]["total"], "tau_ATFLIR_750K": b["ATFLIR_3.7-5um_750K"]["total"],
            "tau_MX15_750K_water_only": b["MX15_3-5um_750K"]["water_only"],
            "tau_MX15_750K_no_water": b["MX15_3-5um_750K"]["no_water"]})
    keys = sorted({k for r in flat for k in r})
    write_csv("paths.csv", [{k: r.get(k, "") for k in keys} for r in flat])
    np.savez_compressed(os.path.join(RESULTS, "spectra.npz"), **keep["spectra"])
    np.savez_compressed(os.path.join(RESULTS, "path_profiles.npz"), **keep["profiles"])
    print(len(rows), "paths")


if __name__ == "__main__":
    main()
