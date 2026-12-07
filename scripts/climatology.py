#!/usr/bin/env python3
"""How unusual was the air? ERA5 climatology of the two places, and the world on the event hours.

Run from the case root with SITREC_ROOT set:  python3 work/attenuation/scripts/climatology.py
Writes results/climatology.json and results/climatology.log.

1. Total column water vapor (TCWV) at the IB6830 camera (33.9 S, 71.8 W) every November day at 17 UTC, and at the
   Gimbal site J200 (30.3 N, 78.1 W) every January day at 02 UTC, 1995-2024 (ERA5 single levels, 0.25 deg,
   bilinear). The percentile of each event day in its own month and place.
2. The world on the event hours: the share of the Earth's area (cos-latitude weights, 1 deg grid) with less TCWV
   than the IB6830 camera point at 2014-11-11 17 UTC, and than J200 at 2015-01-21 01, 2015-01-22 01 and
   2015-01-25 02 UTC. "The driest air on earth" would put a place near 0 %.
3. Line-of-sight climatology (ERA5 pressure levels 1000-250 hPa in small 3-D boxes that hold the lines, days 1, 4,
   ..., 28, 2000-2024: fetch_climatology3d.py). Each day, the same lines as the event, computed along the line with
   the full 3-D field exactly as compute_paths.py does: IB6830 frames 11000 and 17350 at 17 UTC of a November day,
   Gimbal far (J200, bearings 261 and 322 deg) at 01 UTC of a January day. Band transmission in both bands (MX-15 and
   ATFLIR) for every line, so that each comparison uses one band. The event days by the same code (IB6830 2014-11-11
   17Z; Gimbal 2015-01-21 01Z and 2015-01-22 01Z; the paper's date 2015-01-25 02Z as a sensitivity) and their
   percentiles. Clear sky: cloud is not in these values.
"""
import datetime
import glob
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DATA, GIMBAL_AZ_END, GIMBAL_AZ_START, GIMBAL_EL_DEG, GIMBAL_HEADING_DEG,  # noqa: E402
                    GIMBAL_PRESSURE_ALT_FT, GIMBAL_RANGES_NM, NM, UTC, IB6830Geometry, cross_sections, height_of_pressure,
                    isa_pressure_hpa, run_record, sp, write_json)
from SlantPathMwir import era5_load  # noqa: E402

ERA = os.path.join(DATA, "era5")
EPOCH = datetime.datetime(1900, 1, 1, tzinfo=UTC)
IB_CAM = (-33.883, -71.830)
G_J200 = (30.3, -78.10)


def hours_to_dt(h):
    return EPOCH + datetime.timedelta(hours=float(h))


def bilinear(field, lats, lons, lat, lon):
    lon = lon % 360.0
    y = np.interp(lat, lats[::-1], np.arange(lats.size)[::-1]) if lats[0] > lats[-1] else np.interp(lat, lats, np.arange(lats.size))
    x = np.interp(lon, lons, np.arange(lons.size))
    j0, k0 = int(min(math.floor(y), lats.size - 2)), int(min(math.floor(x), lons.size - 2))
    fy, fx = y - j0, x - k0
    return ((1 - fy) * (1 - fx) * field[..., j0, k0] + fy * (1 - fx) * field[..., j0 + 1, k0]
            + (1 - fy) * fx * field[..., j0, k0 + 1] + fy * fx * field[..., j0 + 1, k0 + 1])


def tcwv_series(folder, lat, lon):
    t, v = [], []
    for fn in sorted(glob.glob(os.path.join(ERA, folder, "raw", "tcwv_*.ascii"))):
        d = era5_load(fn)
        t.extend(hours_to_dt(h) for h in d["time"])
        v.extend(bilinear(d["TCWV"], d["latitude"], d["longitude"], lat, lon).tolist())
    return t, np.array(v)


def global_map(folder):
    lat, rows = [], []
    for b in (1, 2, 3, 4):
        fn = glob.glob(os.path.join(ERA, folder, f"band{b}", "raw", "tcwv_*.ascii"))[0]
        d = era5_load(fn)
        for j, la in enumerate(d["latitude"]):
            if la in lat:
                continue                                         # the bands share their edge rows
            lat.append(float(la))
            rows.append(d["TCWV"][0, j])
        lon = d["longitude"]
        when = hours_to_dt(d["time"][0])
    return when, np.array(lat), lon, np.array(rows)


def share_drier(lat, field, value):
    w = np.cos(np.radians(lat))[:, None] * np.ones_like(field)
    return float(np.sum(w * (field < value)) / np.sum(w))


def main():
    out = {}
    # 1. TCWV percentiles at the places
    ib_t, ib_v = tcwv_series("clim_ib6830_tcwv", *IB_CAM)
    g_t, g_v = tcwv_series("clim_gimbal_tcwv", *G_J200)
    out["tcwv_place"] = {}
    for name, t, v, days in (("IB6830 camera, November 17Z", ib_t, ib_v, [datetime.datetime(2014, 11, 11, 17, tzinfo=UTC)]),
                             ("Gimbal J200, January 02Z", g_t, g_v, [datetime.datetime(2015, 1, d, 2, tzinfo=UTC) for d in (21, 22, 25)])):
        row = dict(n=int(v.size), years=[t[0].year, t[-1].year], median=float(np.median(v)),
                   p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)), min=float(v.min()), max=float(v.max()), events={})
        for d in days:
            k = t.index(d)
            row["events"][d.isoformat()] = dict(tcwv_mm=float(v[k]), percentile=float(100 * np.mean(v < v[k])))
        out["tcwv_place"][name] = row
        print(f"{name}: {row['n']} days {row['years']}, median {row['median']:.1f} mm (p10 {row['p10']:.1f}, p90 {row['p90']:.1f}); "
              + "; ".join(f"{k[:13]} {e['tcwv_mm']:.1f} mm = percentile {e['percentile']:.0f}" for k, e in row["events"].items()))

    # 2. the world on the event hours
    out["tcwv_world"] = {}
    for folder, pt, label in (("global_tcwv_2014-11", IB_CAM, "IB6830 camera"), ("global_tcwv_2015-01_h481", G_J200, "Gimbal J200"),
                              ("global_tcwv_2015-01_h505", G_J200, "Gimbal J200"), ("global_tcwv_2015-01", G_J200, "Gimbal J200")):
        when, lat, lon, F = global_map(folder)
        v = float(bilinear(F, lat, lon, *pt))
        s = share_drier(lat, F, v)
        out["tcwv_world"][f"{label} {when:%Y-%m-%dT%HZ}"] = dict(tcwv_mm=v, share_of_earth_drier=s,
                                                                   world_min=float(F.min()), world_median=float(np.median(F)))
        print(f"{label} {when:%Y-%m-%d %HZ}: TCWV {v:.1f} mm; share of the Earth's area drier: {100 * s:.0f} %; world median {np.median(F):.1f} mm")
        # also the observatory site (Chajnantor, 23.0 S, 67.8 W) for scale
        if folder == "global_tcwv_2014-11":
            vo = float(bilinear(F, lat, lon, -23.0, -67.75))
            la1, lo1, la2, lo2 = map(np.radians, (*IB_CAM, -23.0, -67.75))
            dist = 6371.0 * np.arccos(np.sin(la1) * np.sin(la2) + np.cos(la1) * np.cos(la2) * np.cos(lo2 - lo1))
            out["tcwv_world"]["Atacama (Chajnantor) 2014-11-11T17Z"] = dict(
                tcwv_mm=vo, share_of_earth_drier=share_drier(lat, F, vo), point=(-23.0, -67.75),
                distance_from_IB6830_camera_km=float(dist), plateau_height_m=5000,
                plateau_height_source="nominal height of the Chajnantor plateau (ALMA site), not computed")
            print(f"  for scale, Chajnantor (Atacama, 5 km): {vo:.1f} mm, share drier {100 * share_drier(lat, F, vo):.0f} %")

    # 3. line-of-sight climatology, 3-D boxes
    xs = cross_sections()
    geo = IB6830Geometry()
    p_cam = isa_pressure_hpa(GIMBAL_PRESSURE_ALT_FT)
    ib_lines = {f: geo.ends(f)[1:] for f in (11000, 17350)}

    def lines_for(site, atm, when):
        res = {}
        if site == "ib6830":
            for f, (cam, tgt) in ib_lines.items():
                res[f"IB6830_f{f}"] = (cam, tgt)
        else:
            lat, lon = G_J200
            cam = (lat, lon, height_of_pressure(atm, when, lat, lon, p_cam))
            for bname, brg in (("b261", GIMBAL_HEADING_DEG + GIMBAL_AZ_START), ("b322", GIMBAL_HEADING_DEG + GIMBAL_AZ_END)):
                res[f"Gimbal_far_{bname}"] = (cam, sp.point_at(cam, brg, GIMBAL_EL_DEG, GIMBAL_RANGES_NM["far"] * NM))
        return res

    def run_lines(site, atm, when):
        res = {}
        for name, (cam, tgt) in lines_for(site, atm, when).items():
            st = sp.path_state(atm, when, cam, tgt)
            tb = sp.band_table(xs.nu, sp.transmission(st, xs), T_srcs=(750,))
            res[name] = dict(water_mm=st["water_mm"], tau_MX15=tb["MX15_3-5um_750K"]["total"],
                             tau_ATFLIR=tb["ATFLIR_3.7-5um_750K"]["total"], extrapolated=st["extrapolated"])
        return res

    clim, ndays = {}, {}
    for site, hh in (("ib6830", 17), ("gimbal", 1)):
        ndays[site] = 0
        for yfold in sorted(glob.glob(os.path.join(ERA, f"clim3d_{site}", "[12][0-9][0-9][0-9]"))):
            for zf in sorted(glob.glob(os.path.join(yfold, "raw", f"z_*_{hh:02d}.ascii"))):
                ymd = os.path.basename(zf).split("_")[1]
                if not all(os.path.exists(os.path.join(yfold, "raw", f"{v}_{ymd}_{hh:02d}.ascii")) for v in ("t", "q")):
                    continue
                date = f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}"
                atm = sp.Era5Atmosphere(yfold, [date])
                when = datetime.datetime.strptime(ymd + f"{hh:02d}", "%Y%m%d%H").replace(tzinfo=UTC)
                for n, v in run_lines(site, atm, when).items():
                    clim.setdefault(n, []).append(dict(date=date, **v))
                ndays[site] += 1
        print(f"{site}: {ndays[site]} days in the line-of-sight climatology", flush=True)
    chile = sp.Era5Atmosphere(os.path.join(ERA, "ib6830"), ["2014-11-11"])
    gim = sp.Era5Atmosphere(os.path.join(ERA, "gimbal"), ["2015-01-20", "2015-01-21", "2015-01-22", "2015-01-24", "2015-01-25"])
    events = {}
    for k, v in run_lines("ib6830", chile, datetime.datetime(2014, 11, 11, 17, tzinfo=UTC)).items():
        events.setdefault(k, {})["2014-11-11T17Z"] = v
    for w in (datetime.datetime(2015, 1, 21, 1, tzinfo=UTC), datetime.datetime(2015, 1, 22, 1, tzinfo=UTC),
              datetime.datetime(2015, 1, 25, 2, tzinfo=UTC)):
        for k, v in run_lines("gimbal", gim, w).items():
            events.setdefault(k, {})[f"{w:%Y-%m-%dT%HZ}"] = v
    out["los_climatology"] = {"n_days": ndays}
    for n, rows in clim.items():
        summ = dict(n=len(rows), days=rows, events={})
        for key in ("water_mm", "tau_MX15", "tau_ATFLIR"):
            v = np.array([r[key] for r in rows])
            summ[key] = dict(median=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)),
                             min=float(v.min()), max=float(v.max()))
        for k, e in events[n].items():
            summ["events"][k] = dict(**e, **{f"{key}_percentile": float(100 * np.mean(np.array([r[key] for r in rows]) < e[key]))
                                             for key in ("water_mm", "tau_MX15", "tau_ATFLIR")})
        out["los_climatology"][n] = summ
        print(f"{n}: {len(rows)} days; path water median {summ['water_mm']['median']:.1f} mm (p10 {summ['water_mm']['p10']:.1f}, "
              f"p90 {summ['water_mm']['p90']:.1f}); tau MX15 median {summ['tau_MX15']['median']:.3f} (min {summ['tau_MX15']['min']:.3f}, "
              f"max {summ['tau_MX15']['max']:.3f}); ATFLIR median {summ['tau_ATFLIR']['median']:.3f} (min {summ['tau_ATFLIR']['min']:.3f}, "
              f"max {summ['tau_ATFLIR']['max']:.3f}); events: " + "; ".join(
                  f"{k} {e['water_mm']:.1f} mm (pct {summ['events'][k]['water_mm_percentile']:.0f}), tau MX15 {e['tau_MX15']:.3f} "
                  f"(pct {summ['events'][k]['tau_MX15_percentile']:.0f})" for k, e in events[n].items()), flush=True)
    out["run"] = run_record([os.path.join(DATA, "xs_table_cut25.npz")])
    write_json("climatology.json", out)


if __name__ == "__main__":
    main()
