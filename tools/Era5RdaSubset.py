#!/usr/bin/env python3
"""Cut a small box of ERA5 out of NCAR's copy (RDA ds633.0) with no login, through OPeNDAP ASCII.

    python3 -I private/probes/Era5RdaSubset.py pl  --date 2015-01-25 --hours 0,1,2 --vars q,t,z \
            --lat=27.5,31.5 --lon=-82,-76 --out DIR [--levels 200,1000]
    python3 -I private/probes/Era5RdaSubset.py sfc --month 2015-01 --step 24 --start-hour 2 --vars tcwv,sp \
            --lat=27.5,31.5 --lon=-82,-76 --out DIR
    python3 -I private/probes/Era5RdaSubset.py sfc --month 2014-11 --start-hour 249 --end-hour 249 --vars tcwv \
            --lat=-90,90 --lon=0,359.75 --stride 4 --out DIR    (one global map at 1 degree: hour index 249 = day 11, 09Z)
    python3 -I private/probes/Era5RdaSubset.py --selftest          (offline: index and parser checks)

ERA5 is the ECMWF reanalysis: 0.25 deg, hourly, 37 pressure levels (1 to 1000 hPa). NCAR's THREDDS
server gives any slice of a file as text: one request per variable and file, nothing else to
install. Pressure-level files hold one UTC day; surface files hold one month.

Write a negative latitude or longitude with "=" (--lon=-82,-76): argparse reads "-82" as an option.

Variables (short name: RDA code). Pressure levels: z geopotential (m2 s-2), t temperature (K),
q specific humidity (kg/kg), r relative humidity (%), o3 ozone mass mixing ratio, u, v wind (m/s),
w vertical velocity (Pa/s), clwc and ciwc cloud liquid and ice water (kg/kg), cc cloud cover.
Surface: tcwv total column water vapor (kg m-2 = mm), sp surface pressure (Pa), t2m and d2m
(K), msl, tcc.

Each response is saved as received (`raw/<name>.ascii`) and listed with its URL and SHA-256 in
`manifest.json`. `load(path)` reads a saved file back into numpy arrays (latitude runs north to
south; longitude is 0-360 east; pressure-level `level` is hPa; `time` is hours since 1900-01-01).
Host: thredds.rda.ucar.edu.
"""
import argparse
import calendar
import datetime
import hashlib
import json
import os
import re
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

import numpy as np

BASE = "https://thredds.rda.ucar.edu/thredds/dodsC/files/g/d633000"
PL = {"z": ("128_129_z", "ll025sc"), "t": ("128_130_t", "ll025sc"), "q": ("128_133_q", "ll025sc"),
      "r": ("128_157_r", "ll025sc"), "o3": ("128_203_o3", "ll025sc"), "u": ("128_131_u", "ll025uv"),
      "v": ("128_132_v", "ll025uv"), "w": ("128_135_w", "ll025sc"), "clwc": ("128_246_clwc", "ll025sc"),
      "ciwc": ("128_247_ciwc", "ll025sc"), "cc": ("128_248_cc", "ll025sc")}
SFC = {"tcwv": "128_137_tcwv", "sp": "128_134_sp", "t2m": "128_167_2t", "d2m": "128_168_2d",
       "msl": "128_151_msl", "tcc": "128_164_tcc"}
LEVELS = [1, 2, 3, 5, 7, 10, 20, 30, 50, 70, 100, 125, 150, 175, 200, 225, 250, 300, 350, 400, 450, 500,
          550, 600, 650, 700, 750, 775, 800, 825, 850, 875, 900, 925, 950, 975, 1000]
EPOCH = datetime.datetime(1900, 1, 1, tzinfo=datetime.timezone.utc)


def lat_index(lat):
    return int(round((90.0 - lat) / 0.25))


def lon_index(lon):
    return int(round((lon % 360.0) / 0.25)) % 1440


def box_slices(lat, lon):
    la0, la1 = sorted(lat)
    lo0, lo1 = sorted(lon)
    i0, i1 = lat_index(la1), lat_index(la0)          # north first
    j0, j1 = lon_index(lo0), lon_index(lo1)
    if j1 < j0:
        sys.exit("a box across longitude 0 is not handled: split it")
    return (i0, i1), (j0, j1)


def fetch(url, timeout=180, retries=6):
    """GET with retries. HTTP 429 (too many requests) waits for Retry-After, or 30 s more each time.
    The server limits request rates: run at most two of these at once."""
    last = None
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Era5RdaSubset/1.0 (research probe)"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            last = e
            if e.code == 429:
                wait = e.headers.get("Retry-After")
                time.sleep(float(wait) if wait and wait.isdigit() else 30 * (attempt + 1))
            elif e.code in (400, 403, 404):
                break
            else:
                time.sleep(5 * (attempt + 1))
        except Exception as e:  # incomplete read, timeout: wait and retry
            last = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"{url}: {last}")


DDS_CACHE = {}   # the array name of each variable's files (the same for every date): one .dds request per variable
DDS_LOCK = threading.Lock()   # callers can run threads (fetch_climatology3d.py runs two): one request, not one each


def dds_var(file_url, delay=0.0):
    key = re.sub(r"\d{6,10}", "", file_url)
    with DDS_LOCK:
        if key not in DDS_CACHE:
            text = fetch(file_url + ".dds").decode()
            time.sleep(delay)
            m = re.search(r"ARRAY:\s*\n\s*Float32 (\w+)\[", text)
            if not m:
                raise RuntimeError("no array in " + file_url)
            DDS_CACHE[key] = m.group(1)
        return DDS_CACHE[key]


def load(path):
    """Parse an OPeNDAP ASCII response into {name: numpy array}."""
    text = open(path, encoding="utf-8").read()
    body = text.split("---------------------------------------------", 1)[1]
    out = {}
    blocks = re.split(r"\n\s*\n", body.strip())
    for blk in blocks:
        lines = blk.strip().splitlines()
        if not lines:
            continue
        head = re.match(r"([\w.]+)\[(.+)\]$", lines[0].strip())
        if not head:
            continue
        name = head.group(1).split(".")[-1]
        shape = [int(x) for x in re.findall(r"\d+", head.group(2))]
        vals = []
        if len(shape) == 1:
            vals = [float(x) for x in ",".join(lines[1:]).split(",") if x.strip()]
        else:
            for ln in lines[1:]:
                parts = ln.split(",")
                vals += [float(x) for x in parts[1:]]
        arr = np.array(vals, dtype=float)
        if arr.size == int(np.prod(shape)):
            if name not in out or out[name].size < arr.size:
                out[name] = arr.reshape(shape)
    return out


def time_of(hours):
    return EPOCH + datetime.timedelta(hours=float(hours))


def run(args):
    os.makedirs(os.path.join(args.out, "raw"), exist_ok=True)
    mpath = os.path.join(args.out, "manifest.json")
    manifest = json.load(open(mpath)) if os.path.exists(mpath) else []
    (i0, i1), (j0, j1) = box_slices(args.lat, args.lon)
    st = args.stride
    jobs = []
    if args.kind == "pl":
        d = datetime.date.fromisoformat(args.date)
        ym, ymd = d.strftime("%Y%m"), d.strftime("%Y%m%d")
        hours = [int(h) for h in args.hours.split(",")]
        lv = [int(x) for x in args.levels.split(",")] if args.levels else [1, 1000]
        k0, k1 = LEVELS.index(min(lv)), LEVELS.index(max(lv))
        for v in args.vars.split(","):
            code, grid = PL[v]
            url = f"{BASE}/e5.oper.an.pl/{ym}/e5.oper.an.pl.{code}.{grid}.{ymd}00_{ymd}23.nc"
            tsl = f"[{min(hours)}:{args.hour_step}:{max(hours)}]" if args.hour_step else None
            stem = f"{v}_{ymd}_h{min(hours):02d}-{max(hours):02d}" if tsl else f"{v}_{ymd}"
            jobs.append((v, url, tsl or hours, f"[{k0}:1:{k1}]", stem))
    else:
        y, m = [int(x) for x in args.month.split("-")]
        last = calendar.monthrange(y, m)[1]
        ym = f"{y:04d}{m:02d}"
        for v in args.vars.split(","):
            url = f"{BASE}/e5.oper.an.sfc/{ym}/e5.oper.an.sfc.{SFC[v]}.ll025sc.{ym}0100_{ym}{last:02d}23.nc"
            end = last * 24 - 1 if args.end_hour < 0 else args.end_hour
            jobs.append((v, url, f"[{args.start_hour}:{args.step}:{end}]", None,
                         f"{v}_{ym}_from{args.start_hour:02d}z_every{args.step}h"))
    for v, url, tsel, lsel, stem in jobs:
        tlist = tsel if isinstance(tsel, list) else [tsel]
        name = None
        for t in tlist:
            ts = t if isinstance(t, str) else f"[{t}:1:{t}]"
            suffix = "" if isinstance(t, str) else f"_{t:02d}"
            rel = f"raw/{stem}{suffix}{'' if st == 1 else f'_stride{st}'}.ascii"
            path = os.path.join(args.out, rel)
            if os.path.exists(path):          # a file that is here costs no request, not even for its metadata
                print("have", rel)
                continue
            if name is None:
                name = dds_var(url, args.delay)
            sel = ts + (lsel or "") + f"[{i0}:{st}:{i1}][{j0}:{st}:{j1}]"
            maps = f"time{ts},latitude[{i0}:{st}:{i1}],longitude[{j0}:{st}:{j1}]" + (f",level{lsel}" if lsel else "")
            q = urllib.parse.quote(f"{name}{sel},{maps}", safe=":,[]")
            full = f"{url}.ascii?{q}"
            body = fetch(full)
            with open(path, "wb") as f:
                f.write(body)
            manifest.append({"file": rel, "variable": v, "url": full, "bytes": len(body),
                             "sha256": hashlib.sha256(body).hexdigest(),
                             "fetched_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")})
            print(f"{rel}: {len(body) / 1e3:.0f} kB", flush=True)
            with open(mpath, "w") as f:
                json.dump(manifest, f, indent=1)
            time.sleep(args.delay)


def selftest():
    ok = lat_index(90) == 0 and lat_index(-90) == 720 and lat_index(30.25) == 239
    ok &= lon_index(-76.5) == 1134 and lon_index(283.5) == 1134 and lon_index(0) == 0
    sample = ("Dataset {\n} x;\n---------------------------------------------\nQ.Q[1][2][2][2]\n"
              "[0][0][0], 1.0, 2.0\n[0][0][1], 3.0, 4.0\n[0][1][0], 5.0, 6.0\n[0][1][1], 7.0, 8.0\n\n"
              "Q.time[1]\n1008650\n\nQ.level[2]\n850.0, 875.0\n\nlatitude[2]\n30.5, 30.25\n")
    import tempfile
    with tempfile.NamedTemporaryFile("w", suffix=".ascii", delete=False) as f:
        f.write(sample)
    d = load(f.name)
    os.unlink(f.name)
    ok &= d["Q"].shape == (1, 2, 2, 2) and d["Q"][0, 1, 0, 1] == 6.0 and d["level"].tolist() == [850, 875]
    ok &= time_of(1008650) == datetime.datetime(2015, 1, 25, 2, tzinfo=datetime.timezone.utc)
    # The metadata cache: two threads and two dates of one variable send one .dds request (a stand-in, no network).
    global fetch
    real, calls = fetch, []

    def stand_in(url, **kw):
        calls.append(url)
        time.sleep(0.2)
        return b"Dataset {\n    Grid {\n     ARRAY:\n        Float32 T[time = 24];\n"
    fetch = stand_in
    DDS_CACHE.clear()
    try:
        urls = [f"{BASE}/e5.oper.an.pl/2015{m}/e5.oper.an.pl.128_130_t.ll025sc.2015{m}0100_2015{m}0123.nc"
                for m in ("01", "02")]
        names = []
        th = [threading.Thread(target=lambda u=u: names.append(dds_var(u))) for u in urls]
        for t in th:
            t.start()
        for t in th:
            t.join()
    finally:
        fetch = real
        DDS_CACHE.clear()
    ok &= len(calls) == 1 and names == ["T", "T"]
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="kind")
    for kind in ("pl", "sfc"):
        p = sub.add_parser(kind)
        p.add_argument("--vars", required=True)
        p.add_argument("--lat", required=True, type=lambda s: [float(x) for x in s.split(",")])
        p.add_argument("--lon", required=True, type=lambda s: [float(x) for x in s.split(",")])
        p.add_argument("--out", required=True)
        p.add_argument("--delay", type=float, default=0.5)
        p.add_argument("--stride", type=int, default=1, help="keep every n-th grid point (4 = 1 degree)")
        if kind == "pl":
            p.add_argument("--date", required=True)
            p.add_argument("--hours", required=True, help="UTC hours, e.g. 0,1,2")
            p.add_argument("--hour-step", type=int, default=0,
                           help="fetch min..max hours with this stride in ONE request per variable")
            p.add_argument("--levels", help="lowest,highest hPa to keep (default all 37)")
        else:
            p.add_argument("--month", required=True, help="YYYY-MM")
            p.add_argument("--end-hour", type=int, default=-1, help="last hour index of the month (default: the end)")
            p.add_argument("--step", type=int, default=6, help="hours between samples")
            p.add_argument("--start-hour", type=int, default=0, help="first UTC hour of the month (0-23)")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if not args.kind:
        ap.print_help()
        return
    run(args)


if __name__ == "__main__":
    main()
