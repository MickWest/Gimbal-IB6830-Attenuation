"""Shared inputs of the attenuation work: folders, the probe, and the geometry of both videos.

Every input is under work/attenuation/data/ (see PROVENANCE.md). The probes come from
$SITREC_ROOT/private/probes (SlantPathMwir.py, Era5RdaSubset.py, MieSpheres.py), or from tools/ beside scripts/ in a
public copy; their SHA-256 values are written into each result file.
"""
import csv
import datetime
import hashlib
import json
import math
import os
import platform
import sys
import xml.etree.ElementTree as ET

import numpy as np

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, "data")
RESULTS = os.path.join(WORK, "results")
FIGURES = os.path.join(WORK, "figures")
if os.path.isfile(os.path.join(WORK, "tools", "SlantPathMwir.py")):
    PROBES = os.path.join(WORK, "tools")                    # a public copy: the tools sit beside scripts/
elif os.environ.get("SITREC_ROOT"):
    PROBES = os.path.join(os.environ["SITREC_ROOT"], "private", "probes")
else:
    raise SystemExit("set SITREC_ROOT (the probes are in $SITREC_ROOT/private/probes), or put the tools in "
                     + os.path.join(WORK, "tools"))
sys.path.insert(0, PROBES)
import SlantPathMwir as sp  # noqa: E402  (main guard: an import runs nothing)

TABLE = os.path.join(DATA, "xs_table_cut25.npz")          # HITRAN line cross sections (SlantPathMwir.py tables)
TABLE5 = os.path.join(DATA, "xs_table_fixedcut5.npz")     # the same with a 5 cm-1 cut of the CO2 wings (bound)
MTCKD = os.path.join(DATA, "mtckd", "absco-ref_wv-mt-ckd.nc")
CIA = os.path.join(DATA, "hitran", "cia")                 # HITRAN CIA N2-air_2018.cia and N2-H2O_2018.cia
ICE_NK = os.path.join(DATA, "ice", "Warren-2008.yml")     # ice refractive index (Warren and Brandt 2008)


def cross_sections(table=TABLE):
    """The absorption model of every result: HITRAN lines, MT_CKD 4.3 water continuum, HITRAN N2 CIA."""
    return sp.CrossSections(table, MTCKD, cia=CIA)

UTC = datetime.timezone.utc
NM = 1852.0
FT = 0.3048

# ---------------------------------------------------------------- IB6830 (Chilean Navy video, 2014-11-11)
IB_START = datetime.datetime(2014, 11, 11, 16, 51, 55, tzinfo=UTC)     # on-screen 13:51:55 local (UTC-3)
IB_REF_FRAMES = [1200, 1408, 8500, 10450, 10850, 11000, 14200, 15400, 15635, 15800, 17350, 17600]
IB_IR_INTERVALS = [(0, 2168), (6759, 7175), (8480, 11749), (12044, 13024), (13082, 15061), (15200, 16352),
                   (16579, 16609), (17224, 17858)]
KML_NS = {"k": "http://www.opengis.net/kml/2.2", "g": "http://www.google.com/kml/ext/2.2"}


def kml_track(name):
    root = ET.parse(os.path.join(DATA, "geometry", name)).getroot()
    tr = root.find(".//g:Track", KML_NS)
    t = np.array([datetime.datetime.fromisoformat(w.text.replace("Z", "+00:00")).timestamp()
                  for w in tr.findall("k:when", KML_NS)])
    c = np.array([[float(x) for x in g.text.split()] for g in tr.findall("g:coord", KML_NS)])
    return t, c                                            # c: lon, lat, alt (m MSL)


def frame_pts():
    vals = []
    with open(os.path.join(DATA, "geometry", "FramePTS.csv")) as f:
        for ln in f:
            ln = ln.strip().strip(",")
            if ln:
                vals.append(float(ln))
    return np.array(vals)


class IB6830Geometry:
    """Camera (helicopter, held at 1382 m in its track) and target (IB6830, geometric height) by video frame, linear in time,
    as in the earlier IB6830 reference study (its Geometry.py), which also measured the glare sizes."""

    def __init__(self, geometric=True):
        self.cam = kml_track("Chile Chopper Track from video GPSTime.kml")
        t, c = kml_track("IB6830 - Incorporating Radar Positions.kml")
        self.tgt_pressure_alt = (t, c.copy())
        if geometric:
            # The radar altitudes are Mode C pressure altitudes (every fix is on a 100-ft step; standard setting
            # 1013.25 hPa). Each becomes the geometric height (m MSL) of its ISA pressure in the ERA5 column at the
            # fix's place and time (review finding W-15r2).
            atm = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
            c = c.copy()
            for i, ti in enumerate(t):
                when = datetime.datetime.fromtimestamp(float(ti), UTC)
                c[i, 2] = height_of_pressure(atm, when, c[i, 1], c[i, 0], isa_pressure_hpa(c[i, 2] / FT))
        self.tgt = (t, c)
        self.height_correction_m = c[:, 2] - self.tgt_pressure_alt[1][:, 2]
        self.pts = frame_pts()

    def utc(self, frame):
        return IB_START + datetime.timedelta(seconds=float(self.pts[frame]))

    def at(self, track, when):
        t, c = track
        ts = when.timestamp()
        lon, lat, alt = (np.interp(ts, t, c[:, i]) for i in range(3))
        return (float(lat), float(lon), float(alt))

    def ends(self, frame):
        w = self.utc(frame)
        return w, self.at(self.cam, w), self.at(self.tgt, w)


# ---------------------------------------------------------------- Gimbal (ATFLIR video, January 2015)
# Place: "approximately 300 miles off the coast of Jacksonville" (Peings and von Rennenkampff, arXiv 2306.08773);
# Mick West: 100-200 miles off the east coast of Florida. Three points on 30.3 N, 100, 200 and 300 statute miles
# east of Jacksonville Beach (30.29 N, 81.39 W), and one 150 miles off Cape Canaveral.
GIMBAL_SITES = {"J100": (30.3, -79.75), "J200": (30.3, -78.10), "J300": (30.3, -76.45), "C150": (28.5, -78.0)}
# Date: the evening of 20 or 21 January 2015 (Mick West, 2026-12-06; DoD statements give 21 January). The hour is
# not known: "after sunset" (LT Graves, as quoted by Peings and von Rennenkampff). Sunset off Jacksonville is near
# 22:30 UTC, so each evening is covered from 21 to 03 UTC, with 01 UTC as the central time.
# The paper's date (evening of 24 January; file encoded 25 Jan 02:29 UTC) is kept as a sensitivity row.
GIMBAL_EVENINGS = {"E20": datetime.datetime(2015, 1, 21, 1, 0, tzinfo=UTC),      # evening of 20 Jan (EST)
                   "E21": datetime.datetime(2015, 1, 22, 1, 0, tzinfo=UTC)}      # evening of 21 Jan (EST)
GIMBAL_PAPER_TIME = datetime.datetime(2015, 1, 25, 2, 0, tzinfo=UTC)
GIMBAL_ERA5_DATES = ["2015-01-20", "2015-01-21", "2015-01-22", "2015-01-24", "2015-01-25"]


def gimbal_time_sweep():
    out = {}
    for tag, day in (("E20", datetime.datetime(2015, 1, 20, tzinfo=UTC)), ("E21", datetime.datetime(2015, 1, 21, tzinfo=UTC)),
                     ("P24", datetime.datetime(2015, 1, 24, tzinfo=UTC))):
        for h in (21, 22, 23, 24, 25, 26, 27):
            w = day + datetime.timedelta(hours=h)
            out[f"{tag}_{w:%Y-%m-%dT%HZ}"] = w
    return out


GIMBAL_PRESSURE_ALT_FT = 25010.0       # HUD altitude: pressure altitude, standard setting above FL180
GIMBAL_EL_DEG = -2.01                  # Sitrec SitGimbal elStart
GIMBAL_HEADING_DEG = 315.0             # assumed initial heading (archived Sitrec settings, not measured)
GIMBAL_AZ_START, GIMBAL_AZ_END = -54.0, 7.0   # displayed azimuth 54L at frame 0, 7R at the end (GimbalData.csv)
GIMBAL_RANGES_NM = {"near": 6.0, "middle": 19.0, "far": 32.0}   # SitGimbal hypotheses
GIMBAL_BEARINGS_SWEEP = [0, 45, 90, 135, 180, 225, 270, 315]    # the 315 deg heading is assumed: sweep the bearing


def isa_pressure_hpa(pressure_alt_ft):
    h = pressure_alt_ft * FT
    return 1013.25 * (1 - 2.25577e-5 * h) ** 5.25588


def height_of_pressure(atm, when, lat, lon, p_hpa):
    """Geometric height (m MSL) of a pressure surface at a place and time, from the ERA5 column."""
    H, lnP, T, lnQ = atm.column(when, [lat], [lon])
    return float(np.interp(math.log(p_hpa), lnP[::-1], H[0][::-1]))


# ---------------------------------------------------------------- run record
def feret_corners(xs, ys):
    """The largest caliper (Feret) length of a set of pixels taken as unit squares: the distance between the two
    farthest pixel corners. Returns (length in px, its direction in degrees, 0-180, image x right and y down).
    Every glare measure of this work uses it (Codex review B4: before 2026-12-07 the Gimbal measures used the
    farthest pixel centres plus one pixel, which is shorter along a diagonal)."""
    from scipy.spatial import ConvexHull
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    pts = np.concatenate([np.stack([xs + dx, ys + dy], 1) for dx in (-.5, .5) for dy in (-.5, .5)])
    try:
        pts = pts[ConvexHull(pts).vertices]
    except Exception:                                   # degenerate set: use every corner
        pass
    d = pts[:, None, :] - pts[None, :, :]
    dist = np.sqrt((d ** 2).sum(-1))
    i, j = np.unravel_index(np.argmax(dist), dist.shape)
    return float(dist[i, j]), float(math.degrees(math.atan2(d[i, j, 1], d[i, j, 0])) % 180.0)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def run_record(inputs=()):
    import scipy
    rec = {"utc": datetime.datetime.now(UTC).isoformat(timespec="seconds"),
           "python": sys.version.split()[0], "numpy": np.__version__, "scipy": scipy.__version__,
           "platform": platform.platform(),
           "probes": {n: sha256_file(os.path.join(PROBES, n))
                      for n in ("SlantPathMwir.py", "Era5RdaSubset.py", "MieSpheres.py")},
           "scripts": {n: sha256_file(os.path.join(WORK, "scripts", n))
                       for n in sorted(os.listdir(os.path.join(WORK, "scripts"))) if n.endswith(".py")},
           "inputs": {os.path.relpath(p, WORK): sha256_file(p) for p in inputs if not os.path.isdir(p)}}
    return rec


def write_json(name, obj):
    os.makedirs(RESULTS, exist_ok=True)
    path = os.path.join(RESULTS, name)
    with open(path, "w") as f:
        json.dump(obj, f, indent=1, default=float)
    return path


def write_csv(name, rows):
    path = os.path.join(RESULTS, name)
    keys = list(rows[0])
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        for r in rows:
            w.writerow({k: (f"{v:.6g}" if isinstance(v, float) else v) for k, v in r.items()})
    return path
