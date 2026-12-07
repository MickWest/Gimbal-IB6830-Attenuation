#!/usr/bin/env python3
"""Radiosonde soundings of the event days (NOAA IGRA v2), as a consistency check of the ERA5 air.

ERA5 assimilates these sondes, so agreement at the station and at the launch hour is expected: it checks this
work's reading of ERA5 (interpolation, heights, humidity), not ERA5 160-480 km away from the station.

Run from the case root:  python3 work/attenuation/scripts/soundings.py
Reads data/igra/raw/<station>-data.txt.zip (IGRA v2 period-of-record files from NOAA NCEI), writes one CSV per
sounding to data/igra/ (columns as in the 2026-10-03 note's CSVs, which it checks), and results/soundings.json:
for each sounding, the water above set heights and along the main lines of sight, against the ERA5 column at the
station at the same time (Jacksonville; Santo Domingo at 12Z, data/era5/ib6830_12z), and for Santo Domingo also
ERA5 at 15Z (the first hour of the event box; the event is at 17Z).

IGRA v2 data lines (1-based columns): LVLTYP1 1, LVLTYP2 2, ETIME 4-8, PRESS 10-15 (Pa), GPH 17-21 (m), TEMP 23-27
(0.1 C), RH 29-33 (0.1 %), DPDP 35-39 (0.1 C), WDIR 41-45, WSPD 47-51 (0.1 m/s); -9999 and -8888 are missing.
Humidity: dew point = T - DPDP, vapor pressure = saturation over water at the dew point. Above the highest
humidity report, q falls with a 1 km scale height (as in the 2026-10-03 note). Heights where GPH is missing come
from the hypsometric equation between reported heights.
"""
import csv
import datetime
import io
import math
import os
import sys
import zipfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (DATA, GIMBAL_EL_DEG, GIMBAL_SITES, NM, UTC, IB6830Geometry, cross_sections,  # noqa: E402
                    isa_pressure_hpa, run_record, sp, write_json)

SOUNDINGS = [("USM00072206", 2015, 1, 21, 0), ("USM00072206", 2015, 1, 22, 0), ("USM00072206", 2015, 1, 25, 0),
             ("CIM00085586", 2014, 11, 11, 12)]
EARLIER_CSV = {("USM00072206", 2015, 1, 25, 0): "USM00072206_2015-01-25_00Z.csv",
               ("CIM00085586", 2014, 11, 11, 12): "CIM00085586_2014-11-11_12Z.csv"}


def extract(station, y, m, d, h):
    zpath = os.path.join(DATA, "igra", "raw", f"{station}-data.txt.zip")
    head = f"#{station} {y:04d} {m:02d} {d:02d} {h:02d}"
    rows, meta = [], None
    with zipfile.ZipFile(zpath) as z, z.open(z.namelist()[0]) as f:
        on = False
        for raw in io.TextIOWrapper(f, encoding="ascii"):
            if raw.startswith("#"):
                if on:
                    break
                on = raw.startswith(head)
                if on:
                    meta = dict(header=raw.rstrip(), lat=int(raw[55:62]) / 1e4, lon=int(raw[63:71]) / 1e4,
                                reltime=raw[27:31])
                continue
            if on:
                def val(a, b, scale=1.0):
                    v = int(raw[a - 1:b])
                    return "" if v in (-9999, -8888) else v * scale
                rows.append(dict(level_type=raw[0:2], pressure_Pa=val(10, 15), geopotential_height_m=val(17, 21),
                                 temperature_C=val(23, 27, 0.1), relative_humidity_pct=val(29, 33, 0.1),
                                 dewpoint_depression_C=val(35, 39, 0.1), wind_dir_deg=val(41, 45),
                                 wind_speed_m_s=val(47, 51, 0.1)))
    return meta, rows


def to_profile(rows, station_elev):
    r = [x for x in rows if x["pressure_Pa"] != "" and x["temperature_C"] != ""]
    p = np.array([x["pressure_Pa"] / 100.0 for x in r])
    T = np.array([x["temperature_C"] + 273.15 for x in r])
    dpd = np.array([np.nan if x["dewpoint_depression_C"] == "" else x["dewpoint_depression_C"] for x in r])
    z = np.array([np.nan if x["geopotential_height_m"] == "" else float(x["geopotential_height_m"]) for x in r])
    o = np.argsort(-p)
    p, T, dpd, z = p[o], T[o], dpd[o], z[o]
    if np.isnan(z[0]):
        z[0] = station_elev
    e = np.where(np.isnan(dpd), np.nan, sp.e_sat_water(T - dpd) / 100.0)
    q = 0.622 * e / (p - 0.378 * e)
    good = np.where(~np.isnan(q))[0]
    top = good.max()
    qtop = q[top]
    # heights: hypsometric from the last known height, with virtual temperature
    for i in range(1, p.size):
        if np.isnan(z[i]):
            qi = np.nan_to_num(q[i], nan=qtop)
            qm = np.nan_to_num(q[i - 1], nan=qtop)
            Tv = 0.5 * (T[i] * (1 + 0.608 * qi) + T[i - 1] * (1 + 0.608 * qm))
            z[i] = z[i - 1] + sp.RD * Tv / sp.G0 * math.log(p[i - 1] / p[i])
    h = sp.geometric_height(z * sp.G0)
    qf = np.interp(h, h[good], q[good])                 # fill gaps inside the humid part
    above = h > h[top]
    qf[above] = qtop * np.exp(-(h[above] - h[top]) / 1000.0)
    keep = np.r_[True, np.diff(h) > 0.5]
    return sp.ProfileAtmosphere(h[keep], p[keep], T[keep], qf[keep]), dict(top_humidity_hpa=float(p[top]),
                                                                          top_humidity_m=float(h[top]))


def water_above(atm, heights):
    hh = np.linspace(0, 20000, 4001)
    st = sp.sample(atm, None, np.zeros_like(hh), np.zeros_like(hh), hh)
    rho_v = st["q"] * st["p_hpa"] * 100 / (sp.RD * st["T"] * (1 + 0.608 * st["q"]))
    return {f"above_{h0}m": float(np.trapezoid(rho_v[hh >= h0], hh[hh >= h0])) for h0 in heights}


def main():
    gim = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), ["2015-01-20", "2015-01-21", "2015-01-22", "2015-01-24",
                                                                 "2015-01-25"])
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    chile12 = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830_12z"), ["2014-11-11"])
    xs = cross_sections()
    geo = IB6830Geometry()
    out, inputs = [], []
    for key in SOUNDINGS:
        st_id, y, m, d, h = key
        meta, rows = extract(*key)
        name = f"{st_id}_{y:04d}-{m:02d}-{d:02d}_{h:02d}Z.csv"
        path = os.path.join(DATA, "igra", "extracted_" + name)
        with open(path, "w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        inputs.append(path)
        check = None
        if key in EARLIER_CSV:                         # same numbers as the 2026-10-03 note's CSV?
            old = list(csv.DictReader(open(os.path.join(DATA, "igra", EARLIER_CSV[key]))))
            with_p = [r for r in rows if r["pressure_Pa"] != ""]        # the earlier CSV left out wind-only levels (type 30)
            keys = ("pressure_Pa", "geopotential_height_m", "temperature_C", "relative_humidity_pct", "dewpoint_depression_C")
            num = lambda v: None if str(v) == "" else round(float(v), 4)
            same = len(old) == len(with_p) and all(num(a[k]) == num(b[k]) for a, b in zip(old, with_p) for k in keys)
            check = dict(file=EARLIER_CSV[key], rows=len(old), rows_with_pressure=len(with_p),
                         wind_only_rows_left_out=len(rows) - len(with_p), equal=bool(same))
        elev = 10.0 if st_id == "USM00072206" else 75.0
        prof, pinfo = to_profile(rows, elev)
        when = datetime.datetime(y, m, d, h, tzinfo=UTC)
        res = dict(sounding=name, header=meta["header"], lat=meta["lat"], lon=meta["lon"], release_hhmm=meta["reltime"],
                   levels=len(rows), check_against_earlier_csv=check, **pinfo,
                   sonde=water_above(prof, (0, 1382, 5800, 7600)))
        if st_id == "USM00072206":
            era = gim.profile_at(when, meta["lat"], meta["lon"])
            res["era5_same_place_time"] = water_above(era, (0, 1382, 5800, 7600))
            # the Gimbal lines of sight (J200, bearing 261) in each column used everywhere
            p_cam = isa_pressure_hpa(25010.0)
            res["paths"] = {}
            for label, atm in (("sonde", prof), ("era5_station", era), ("era5_J200", gim.profile_at(when, *GIMBAL_SITES["J200"]))):
                hc = float(np.interp(math.log(p_cam), atm.lnP[::-1], atm.h[::-1]))
                cam = (GIMBAL_SITES["J200"][0], GIMBAL_SITES["J200"][1], hc)
                for hyp, rng in (("near", 6.0), ("far", 32.0)):
                    tgt = sp.point_at(cam, 261.0, GIMBAL_EL_DEG, rng * NM)
                    stt = sp.path_state(atm, when, cam, tgt)
                    tb = sp.band_table(xs.nu, sp.transmission(stt, xs), T_srcs=(750,))
                    res["paths"][f"{label}_{hyp}"] = dict(camera_m=hc, water_mm=stt["water_mm"],
                                                          tau_MX15_750K=tb["MX15_3-5um_750K"]["total"])
        else:
            era = chile.profile_at(datetime.datetime(2014, 11, 11, 15, tzinfo=UTC), meta["lat"], meta["lon"])
            era12 = chile12.profile_at(datetime.datetime(2014, 11, 11, 12, tzinfo=UTC), meta["lat"], meta["lon"])
            res["era5_station_15Z"] = water_above(era, (0, 1382, 5800, 7600))
            res["era5_same_place_time"] = water_above(era12, (0, 1382, 5800, 7600))
            res["paths"] = {}
            for f in (11000, 14200):
                w, cam, tgt = geo.ends(f)
                for label, atm in (("sonde", prof), ("era5_station_12Z", era12), ("era5_station_15Z", era)):
                    stt = sp.path_state(atm, w, cam, tgt)
                    tb = sp.band_table(xs.nu, sp.transmission(stt, xs), T_srcs=(750,))
                    res["paths"][f"{label}_f{f}"] = dict(water_mm=stt["water_mm"], tau_MX15_750K=tb["MX15_3-5um_750K"]["total"])
        out.append(res)
        print(name, json_line(res))
    rec = run_record(inputs + [os.path.join(DATA, "igra", "raw", f"{s}-data.txt.zip") for s in ("USM00072206", "CIM00085586")])
    write_json("soundings.json", {"run": rec, "soundings": out})


def json_line(res):
    import json
    return json.dumps({k: res[k] for k in ("check_against_earlier_csv", "sonde", "paths")}, default=lambda v: round(v, 3))


if __name__ == "__main__":
    main()
