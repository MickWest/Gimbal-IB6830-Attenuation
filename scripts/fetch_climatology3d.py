#!/usr/bin/env python3
"""Fetch the ERA5 sample of the climatology: small 3-D boxes that hold the whole lines of sight.

Run from the case root:  python3 -I work/attenuation/scripts/fetch_climatology3d.py [--years 2000,2024]

Each day's transmission is then computed along the line exactly as for the event (climatology.py), with no
single-column stand-in.
  Gimbal: box 30.0-31.0 N, 79.0-77.75 W (site J200, bearings 261 and 322 degrees), 01 UTC, January.
  IB6830: box 34.25-32.25 S, 72.25-70.5 W (frames 11000 and 17350), 17 UTC, November.
Days 1, 4, ..., 28 of each month, 2000-2024 (250 days per place); levels 1000-250 hPa; z, t, q.

The NCAR server limits the request rate. Two threads run, one per place, each one request at a time, with the
probe's own retry (HTTP 429 waits for Retry-After, or 30 s more each time). Files already present are skipped, so a
second run fills any gap. Each place and year has its own folder and manifest (data/era5/clim3d_<place>/<year>/).
"""
import argparse
import os
import sys
import threading
import traceback

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import common  # noqa: E402,F401  (puts the probes on sys.path)
import Era5RdaSubset as era  # noqa: E402  (main guard: an import runs nothing)

DAYS = (1, 4, 7, 10, 13, 16, 19, 22, 25, 28)
PLACES = {"gimbal": dict(month=1, hour=1, lat=(30.0, 31.0), lon=(-79.0, -77.75)),
          "ib6830": dict(month=11, hour=17, lat=(-34.25, -32.25), lon=(-72.25, -70.5))}


def worker(place, years, failed):
    c = PLACES[place]
    for y in years:
        for d in DAYS:
            args = argparse.Namespace(kind="pl", date=f"{y:04d}-{c['month']:02d}-{d:02d}", hours=str(c["hour"]),
                                      hour_step=None, vars="z,t,q", levels="250,1000", lat=list(c["lat"]),
                                      lon=list(c["lon"]), stride=1, delay=0.5,
                                      out=os.path.join(WORK, "data", "era5", f"clim3d_{place}", f"{y:04d}"))
            try:
                era.run(args)
            except Exception:
                failed.append((place, args.date))
                traceback.print_exc()


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--years", default="2000,2024")
    a = ap.parse_args()
    y0, y1 = (int(v) for v in a.years.split(","))
    failed = []
    th = [threading.Thread(target=worker, args=(p, range(y0, y1 + 1), failed)) for p in PLACES]
    for t in th:
        t.start()
    for t in th:
        t.join()
    for p in PLACES:
        n = sum(1 for y in range(y0, y1 + 1) for d in DAYS
                if all(os.path.exists(os.path.join(WORK, "data", "era5", f"clim3d_{p}", f"{y:04d}", "raw",
                                                   f"{v}_{y:04d}{PLACES[p]['month']:02d}{d:02d}_{PLACES[p]['hour']:02d}.ascii"))
                       for v in "ztq"))
        print(f"{p}: {n} of {len(DAYS) * (y1 - y0 + 1)} days complete")
    if failed:
        print("failed (run again to fill):", failed)
        sys.exit(1)


if __name__ == "__main__":
    main()
