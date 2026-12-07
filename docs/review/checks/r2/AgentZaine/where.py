import sys, json
W = "."  # the root of this repository: run from there
sys.path.insert(0, W + "/scripts")
from common import IB6830Geometry, frame_pts, IB_START
import numpy as np
g = IB6830Geometry()
M = {m["frame"]: m for m in json.load(open(W + "/data/geometry/Measurements.json"))}
for f in (1200, 10450, 11000, 14200, 15400, 17350, 17600):
    w, cam, tgt = g.ends(f)
    print(f, w.strftime("%H:%M:%S.%f")[:-3], "cam", tuple(round(x, 3) for x in cam), "tgt", tuple(round(x, 3) for x in tgt),
          "PTS", round(g.pts[f], 3), "nominal f/29.97", round(f / (30000 / 1001), 3), "meas PTS", M[f]["presentation_time_s"] if f in M else None)
t, c = g.tgt
print("radar fixes (UTC, lon, lat, alt):")
import datetime
for ti, ci in zip(t, c):
    tt = datetime.datetime.utcfromtimestamp(ti)
    if datetime.datetime(2014,11,11,16,50) <= tt <= datetime.datetime(2014,11,11,17,4):
        print("  ", tt.strftime("%H:%M:%S"), [round(x, 4) for x in ci])
print("n pts", len(g.pts), "last PTS", g.pts[-1], "frames/s overall", (len(g.pts)-1)/g.pts[-1])
d = np.diff(g.pts); print("frame dt: median", np.median(d), "max", d.max(), "count >0.05 s", int((d > 0.05).sum()))
