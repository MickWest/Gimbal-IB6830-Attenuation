#!/usr/bin/env python3
"""Water, air and mid-wave infrared (3-5 um) transmission along a slant path on a curved Earth.

    python3 -I private/probes/SlantPathMwir.py tables --hitran DIR --out TABLE.npz      (once; ~10 min)
    python3 -I private/probes/SlantPathMwir.py path --era5 DIR --utc 2015-01-25T02:00 \
            --a=30.3,-78.1,7500 --b=30.2,-78.7,5800 [--table TABLE.npz --mtckd FILE.nc --cia DIR] [--k 0.13]
    python3 -I private/probes/SlantPathMwir.py --selftest

Import it from a case script for many paths (it has a main guard): `chord`, `Era5Atmosphere`,
`ProfileAtmosphere`, `path_state`, `CrossSections`, `transmission`. `Era5Atmosphere.field_along` samples another
ERA5 field (cloud cover cc, cloud liquid clwc, cloud ice ciwc) at the path samples.

GEOMETRY. The path is the straight line between two points in WGS84 Earth-centered coordinates, so the
Earth's curvature is exact: a level line of sight leaves the ground. Heights are above mean sea level
(the geoid height N shifts both ends and every sample alike, so it drops out). With --k > 0 the ray is
the refracted ray between the same two ends: it is raised by k s (L - s) / (2 R) (k = 0.13 is the
standard atmosphere).

ATMOSPHERE. ERA5 pressure levels saved by Era5RdaSubset.py (z, t, q): linear in time between hours,
bilinear in latitude and longitude, then at each sample linear in height (geometric height from the
geopotential) for T, ln p and ln q. A ProfileAtmosphere is one column used everywhere (a sounding, or
an ERA5 column moved to another path for a swap test).

WATER AND AIR. rho = p / (Rd T (1 + 0.608 q)), rho_v = q rho. Path water (mm = kg m-2) is the integral
of rho_v along the path; air mass likewise. Saturation over ice and water: Murphy and Koop (2005).

ABSORPTION. HITRAN lines of H2O, CO2, N2O, CO and CH4 (fetched by the case; .par format). Each line is a
Lorentz profile to 25 cm-1 on a 0.1 cm-1 grid, interpolated linearly onto the 0.005 cm-1 grid; within
1 cm-1 of the center the Voigt profile replaces it on the fine grid. (Before 2026-12-07 the coarse wing was
set to zero inside 1 cm-1, and the interpolation across that edge counted some wing twice and left some
out: at most 1e-4 of a band transmission in the Gimbal attenuation work.) H2O
lines have the 25 cm-1 value subtracted, as the MT_CKD convention needs, and the MT_CKD 4.3 water
continuum (self and foreign) is added from AER's absco-ref_wv-mt-ckd.nc. The N2 fundamental band
(collision-induced, 2000-2700 cm-1, 3.7-5 um) comes from the HITRAN CIA files N2-air_2018.cia and
N2-H2O_2018.cia (hitran.org/cia, main folder; pass their folder as CrossSections(..., cia=DIR) or --cia):
k = k(N2-Air)(nu, T) n_N2 n_Air + k(N2-H2O)(nu, T) n_N2 n_H2O, with n_Air = n_N2 + n_O2 (the HITRAN
definition), linear in T between the tabulated sets and clamped at their ends. Without a CIA folder,
transmission() refuses to run unless n2_cia=False is given. (Before 2026-12-07 the probe used a
Gaussian band 5 times too weak and too narrow.) Cross sections
are tabulated once on a pressure x temperature grid and interpolated bilinearly in (ln p, T). H2O
self-broadening is folded in as an effective pressure p (1 + 4 x_w). Fixed gases: CO2 398 ppm,
N2O 0.328 ppm, CH4 1.83 ppm, CO 0.10 ppm of dry air (2014-2015 values; change VMR for other years), on the
column of dry air (before 2026-12-07 on the total column, which made their optical depth high by x_w). No aerosol,
no cloud, no scattering.

BAND VALUE. tau_band = integral of w(nu) tau(nu) / integral of w(nu), with w the photon radiance of a
gray body at the source temperature inside the band (flat detector response). A sensor's true spectral
response is not flat; give its band edges.

LIMITS. CO2 far wings are Lorentz to 25 cm-1 (real wings are sub-Lorentzian beyond the 4.3 um band
head): `tables --fixed-cut 5` gives a bound. The table grid is 0.005 cm-1, fine enough above 150 hPa.
"""
import argparse
import datetime
import hashlib
import json
import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from Era5RdaSubset import load as era5_load  # noqa: E402  (Era5RdaSubset has a main guard)

A_WGS = 6378137.0
E2_WGS = 6.69437999014e-3
R_MEAN = 6371008.8
G0 = 9.80665
RD = 287.05
KB = 1.380649e-23
NA = 6.02214076e23
C2 = 1.4387769            # cm K
M_W = 18.01528e-3
LOSCHMIDT = 2.6867811e19  # cm-3 at 273.15 K, 1 atm
VMR = {"CO2": 398e-6, "N2O": 0.328e-6, "CH4": 1.83e-6, "CO": 0.10e-6}
MOLNUM = {"H2O": 1, "CO2": 2, "N2O": 4, "CO": 5, "CH4": 6}
MASS = {1: 18.01, 2: 44.0, 4: 44.0, 5: 28.0, 6: 16.04}
GLOBAL_ID_OFFSET = {1: 0, 2: 6, 4: 20, 5: 25, 6: 31}     # HITRAN global isotopologue id = offset + local id
S_MIN = {"H2O": 1e-28, "CO2": 1e-27, "N2O": 1e-24, "CH4": 1e-25, "CO": 1e-23}
P_GRID = np.array([1013.25, 880, 760, 650, 550, 465, 390, 325, 270, 225])     # hPa, descending
T_GRID = np.array([200, 215, 230, 245, 260, 275, 290, 305.0])                   # K
BANDS = {"MX15_3-5um": (3.0, 5.0), "ATFLIR_3.7-5um": (3.7, 5.0)}


# ---------------------------------------------------------------- geometry
def lla_to_ecef(lat, lon, h):
    lat, lon = np.radians(lat), np.radians(lon)
    n = A_WGS / np.sqrt(1 - E2_WGS * np.sin(lat) ** 2)
    return np.stack([(n + h) * np.cos(lat) * np.cos(lon), (n + h) * np.cos(lat) * np.sin(lon),
                     (n * (1 - E2_WGS) + h) * np.sin(lat)], axis=-1)


def ecef_to_lla(xyz):
    x, y, z = xyz[..., 0], xyz[..., 1], xyz[..., 2]
    lon = np.arctan2(y, x)
    p = np.hypot(x, y)
    lat = np.arctan2(z, p * (1 - E2_WGS))
    for _ in range(6):
        n = A_WGS / np.sqrt(1 - E2_WGS * np.sin(lat) ** 2)
        h = p / np.cos(lat) - n
        lat = np.arctan2(z, p * (1 - E2_WGS * n / (n + h)))
    n = A_WGS / np.sqrt(1 - E2_WGS * np.sin(lat) ** 2)
    h = p / np.cos(lat) - n
    return np.degrees(lat), np.degrees(lon), h


def chord(a, b, n=601, k=0.0):
    """Samples of the path from a=(lat, lon, h) to b. Returns s (m from a), lat, lon, h (m)."""
    pa, pb = lla_to_ecef(*a), lla_to_ecef(*b)
    f = np.linspace(0.0, 1.0, n)
    xyz = pa[None, :] + f[:, None] * (pb - pa)[None, :]
    lat, lon, h = ecef_to_lla(xyz)
    L = float(np.linalg.norm(pb - pa))
    s = f * L
    if k:
        h = h + k * s * (L - s) / (2 * R_MEAN)
    return s, lat, lon, h


def point_at(a, azimuth_deg, elevation_deg, rng_m):
    """The point at slant range rng_m from a=(lat, lon, h) along a straight line of given azimuth and
    elevation (both measured in the local level frame at a). Returns (lat, lon, h)."""
    lat, lon = math.radians(a[0]), math.radians(a[1])
    east = np.array([-math.sin(lon), math.cos(lon), 0.0])
    north = np.array([-math.sin(lat) * math.cos(lon), -math.sin(lat) * math.sin(lon), math.cos(lat)])
    up = np.array([math.cos(lat) * math.cos(lon), math.cos(lat) * math.sin(lon), math.sin(lat)])
    az, el = math.radians(azimuth_deg), math.radians(elevation_deg)
    d = math.cos(el) * (math.sin(az) * east + math.cos(az) * north) + math.sin(el) * up
    p = lla_to_ecef(*a) + rng_m * d
    la, lo, h = ecef_to_lla(p)
    return float(la), float(lo), float(h)


# ---------------------------------------------------------------- thermodynamics
def e_sat_ice(T):
    """Pa, Murphy and Koop (2005) eq. 7."""
    return np.exp(9.550426 - 5723.265 / T + 3.53068 * np.log(T) - 0.00728332 * T)


def e_sat_water(T):
    """Pa, Murphy and Koop (2005) eq. 10 (supercooled water included)."""
    return np.exp(54.842763 - 6763.22 / T - 4.210 * np.log(T) + 0.000367 * T
                  + np.tanh(0.0415 * (T - 218.8)) * (53.878 - 1331.22 / T - 9.44523 * np.log(T) + 0.014025 * T))


def geometric_height(z_geopotential):
    zh = z_geopotential / G0
    return R_MEAN * zh / (R_MEAN - zh)


# ---------------------------------------------------------------- atmospheres
class Era5Atmosphere:
    """ERA5 pressure levels saved by Era5RdaSubset.py (files z_YYYYMMDD[_HH].ascii, t_..., q_...)."""

    def __init__(self, folder, dates):
        self.folder, self.dates = folder, list(dates)
        parts = {v: [] for v in ("z", "t", "q")}
        raw = os.path.join(folder, "raw")
        for d in dates:
            ymd = d.replace("-", "")
            for v in parts:
                names = sorted(fn for fn in os.listdir(raw) if fn.startswith(f"{v}_{ymd}") and fn.endswith(".ascii"))
                if not names:
                    raise FileNotFoundError(f"no {v}_{ymd}* in {raw}")
                for fn in names:
                    parts[v].append(era5_load(os.path.join(raw, fn)))
        def stack(v, key):
            blocks = parts[v]
            times = np.concatenate([b["time"] for b in blocks])
            arr = np.concatenate([b[key] for b in blocks], axis=0)
            o = np.argsort(times)
            return times[o], arr[o], blocks[0]
        self.time, Z, b0 = stack("z", "Z")
        _, T, _ = stack("t", "T")
        _, Q, _ = stack("q", "Q")
        self.level = b0["level"].astype(float)
        self.lat = b0["latitude"].astype(float)
        self.lon = b0["longitude"].astype(float)
        order = np.argsort(-self.level)                      # 1000 hPa first: height increases with index
        self.level = self.level[order]
        self.H = geometric_height(Z[:, order])
        self.T = T[:, order]
        self.lnQ = np.log(np.maximum(Q[:, order], 1e-9))
        self.lnP = np.log(self.level)

    def hours(self, when):
        epoch = datetime.datetime(1900, 1, 1, tzinfo=datetime.timezone.utc)
        return (when - epoch).total_seconds() / 3600.0

    def column(self, when, lat, lon):
        """Per point (arrays lat, lon): heights, T and ln q at every level; and ln p of the levels."""
        th = self.hours(when)
        if len(self.time) == 1:                            # one hour loaded: only that hour can be asked for
            if abs(th - self.time[0]) > 1e-6:
                raise ValueError(f"time {when} is not the one loaded hour")
            i1, ft = 1, 1.0
            times = [0, 0]
        else:
            i1 = int(np.clip(np.searchsorted(self.time, th), 1, len(self.time) - 1))
            ft = (th - self.time[i1 - 1]) / (self.time[i1] - self.time[i1 - 1])
            times = [i1 - 1, i1]
        if ft < -1e-6 or ft > 1 + 1e-6:
            raise ValueError(f"time {when} outside the loaded hours")
        lat = np.atleast_1d(lat)
        lon = np.atleast_1d(lon) % 360.0
        y = (self.lat[0] - lat) / (self.lat[0] - self.lat[1])
        x = (lon - self.lon[0]) / (self.lon[1] - self.lon[0])
        if np.any(y < -1e-6) or np.any(y > len(self.lat) - 1 + 1e-6) or np.any(x < -1e-6) or np.any(x > len(self.lon) - 1 + 1e-6):
            raise ValueError("point outside the loaded box")
        j0 = np.clip(np.floor(y).astype(int), 0, len(self.lat) - 2)
        k0 = np.clip(np.floor(x).astype(int), 0, len(self.lon) - 2)
        fy, fx = (y - j0)[:, None], (x - k0)[:, None]

        def interp(F):
            out = 0
            for it, wt in ((times[0], 1 - ft), (times[1], ft)):
                G = F[it]                                  # (lev, lat, lon)
                v = (G[:, j0, k0].T * (1 - fy) * (1 - fx) + G[:, j0 + 1, k0].T * fy * (1 - fx)
                     + G[:, j0, k0 + 1].T * (1 - fy) * fx + G[:, j0 + 1, k0 + 1].T * fy * fx)
                out = out + wt * v
            return out                                     # (npts, lev)
        return interp(self.H), self.lnP, interp(self.T), interp(self.lnQ)

    def field_along(self, var, when, lat, lon, h):
        """Another ERA5 pressure-level field (cc, clwc, ciwc, ...) at path samples: same time and horizontal
        interpolation, then linear in height. Its files must sit beside the z/t/q files."""
        if not hasattr(self, "_extra"):
            self._extra = {}
        if var not in self._extra:
            raw = os.path.join(self.folder, "raw")
            blocks = []
            for d in self.dates:
                ymd = d.replace("-", "")
                for fn in sorted(f for f in os.listdir(raw) if f.startswith(f"{var}_{ymd}") and f.endswith(".ascii")):
                    blocks.append(era5_load(os.path.join(raw, fn)))
            if not blocks:
                raise FileNotFoundError(f"no {var} files for {self.dates}")
            key = [k for k in blocks[0] if k not in ("time", "level", "latitude", "longitude")][0]
            t = np.concatenate([b["time"] for b in blocks])
            a = np.concatenate([b[key] for b in blocks], axis=0)
            o = np.argsort(t)
            if not np.array_equal(t[o], self.time):
                raise ValueError(f"{var}: hours differ from z/t/q")
            order = np.argsort(-blocks[0]["level"].astype(float))
            self._extra[var] = a[o][:, order]
        saved = self.T
        self.T = self._extra[var]
        try:
            H, _, F, _ = self.column(when, lat, lon)
        finally:
            self.T = saved
        h = np.atleast_1d(h)
        n, m = H.shape
        i = np.clip((H <= h[:, None]).sum(axis=1), 1, m - 1)
        rows = np.arange(n)
        w = np.clip((h - H[rows, i - 1]) / (H[rows, i] - H[rows, i - 1]), 0, 1)
        return F[rows, i - 1] + w * (F[rows, i] - F[rows, i - 1])

    def profile_at(self, when, lat, lon):
        H, lnP, T, lnQ = self.column(when, [lat], [lon])
        return ProfileAtmosphere(H[0], np.exp(lnP), T[0], np.exp(lnQ[0]))


class ProfileAtmosphere:
    """One column (heights m MSL, p hPa, T K, q kg/kg) used at every point."""

    def __init__(self, h, p, T, q):
        o = np.argsort(h)
        self.h, self.lnP, self.T, self.lnQ = (np.asarray(h, float)[o], np.log(np.asarray(p, float)[o]),
                                              np.asarray(T, float)[o], np.log(np.maximum(np.asarray(q, float)[o], 1e-9)))

    def column(self, when, lat, lon):
        n = np.atleast_1d(lat).size
        return (np.broadcast_to(self.h, (n, self.h.size)), self.lnP, np.broadcast_to(self.T, (n, self.h.size)),
                np.broadcast_to(self.lnQ, (n, self.h.size)))


def sample(atm, when, lat, lon, h):
    H, lnP, T, lnQ = atm.column(when, lat, lon)
    h = np.atleast_1d(h)
    n, m = H.shape
    i = np.clip((H <= h[:, None]).sum(axis=1), 1, m - 1)
    rows = np.arange(n)
    h0, h1 = H[rows, i - 1], H[rows, i]
    w = (h - h0) / (h1 - h0)
    lnp_lev = np.broadcast_to(lnP, (n, m))
    out = {"p_hpa": np.exp(lnp_lev[rows, i - 1] + w * (lnp_lev[rows, i] - lnp_lev[rows, i - 1])),
           "T": T[rows, i - 1] + w * (T[rows, i] - T[rows, i - 1]),
           "q": np.exp(lnQ[rows, i - 1] + w * (lnQ[rows, i] - lnQ[rows, i - 1])),
           "extrapolated": (w < 0) | (w > 1)}
    return out


def path_state(atm, when, a, b, n=601, k=0.0):
    s, lat, lon, h = chord(a, b, n, k)
    st = sample(atm, when, lat, lon, h)
    p, T, q = st["p_hpa"], st["T"], st["q"]
    rho = p * 100 / (RD * T * (1 + 0.608 * q))
    rho_v = q * rho
    e = q * p / (0.622 + 0.378 * q)                      # hPa
    ds = np.full_like(s, s[-1] / (n - 1))                # trapezoid weights
    ds[0] = ds[-1] = 0.5 * s[-1] / (n - 1)
    out = dict(s=s, lat=lat, lon=lon, h=h, p_hpa=p, T=T, q=q, e_hpa=e, rho=rho, rho_v=rho_v, ds=ds,
               rh_water=e * 100 / e_sat_water(T), rh_ice=e * 100 / e_sat_ice(T),
               n_w=rho_v / M_W * NA / 1e6, n_air=p * 100 / (KB * T) / 1e6,
               water_mm=float(np.sum(rho_v * ds)), air_kg_m2=float(np.sum(rho * ds)),
               range_m=float(s[-1]), extrapolated=int(np.sum(st["extrapolated"])))
    out["cum_water_mm"] = np.cumsum(rho_v * ds)
    return out


# ---------------------------------------------------------------- line data and cross-section tables
def read_par(path, mol, smin):
    rows = []
    with open(path) as f:
        for ln in f:
            S = float(ln[15:25])
            if S < smin:
                continue
            m = int(ln[0:2])
            c = ln[2]
            iso = {"0": 10, "A": 11, "B": 12}.get(c)
            iso = int(c) if iso is None else iso
            rows.append((m, GLOBAL_ID_OFFSET[m] + iso, float(ln[3:15]), S, float(ln[35:40]), float(ln[40:45]),
                         float(ln[45:55]), float(ln[55:59]), float(ln[59:67])))
    a = np.array(rows)
    scale = 1.0 if mol == "H2O" else VMR[mol]
    return dict(M=a[:, 0].astype(int), gid=a[:, 1].astype(int), nu=a[:, 2], S=a[:, 3] * scale, ga=a[:, 4],
                gs=a[:, 5], E=a[:, 6], n=a[:, 7], d=a[:, 8])


def load_q(folder, gid):
    a = np.loadtxt(os.path.join(folder, f"q{gid}.txt"))
    return a[:, 0], a[:, 1]


def concat(parts):
    return {k: np.concatenate([p[k] for p in parts]) for k in parts[0]}


def line_strength_at(L, T, qtab):
    Sf = np.empty(L["nu"].size)
    for g in np.unique(L["gid"]):
        Tq, Qq = qtab[g]
        Sf[L["gid"] == g] = np.interp(296.0, Tq, Qq) / np.interp(T, Tq, Qq)
    v, E = L["nu"], L["E"]
    return L["S"] * Sf * np.exp(-C2 * E * (1 / T - 1 / 296.0)) * (1 - np.exp(-C2 * v / T)) / (1 - np.exp(-C2 * v / 296.0))


def cross_section(L, p_hpa, T, qtab, nu0, nfine, df=0.005, dc=0.1, near=1.0, cut=25.0, pedestal=False, chunk=2000):
    """Sum of line profiles (cm2 per molecule; S already scaled by VMR for fixed gases) on the fine grid."""
    from scipy.special import wofz
    p_atm = p_hpa / 1013.25
    S = line_strength_at(L, T, qtab)
    gL = (296.0 / T) ** L["n"] * L["ga"] * p_atm
    mass = np.array([MASS[m] for m in L["M"]]) if np.unique(L["M"]).size > 1 else np.full(L["nu"].size, MASS[int(L["M"][0])])
    gD = L["nu"] * 3.581e-7 * np.sqrt(T / mass)
    v0 = L["nu"] + L["d"] * p_atm
    ped = gL / (math.pi * (cut ** 2 + gL ** 2)) if pedestal else np.zeros_like(gL)
    fine = np.zeros(nfine)
    ncoarse = int(math.ceil((nfine - 1) * df / dc)) + 1
    coarse = np.zeros(ncoarse)
    wn = int(round(near / df))
    wc = int(math.ceil(cut / dc)) + 1
    offs_f = np.arange(-wn, wn + 1)
    offs_c = np.arange(-wc, wc + 1)
    for c0 in range(0, v0.size, chunk):
        sl = slice(c0, c0 + chunk)
        Sl, gLl, pedl, v0l = S[sl][:, None], gL[sl][:, None], ped[sl][:, None], v0[sl][:, None]
        # the wing: the Lorentz profile at every coarse node within the cut, the center too
        mc = np.rint((v0[sl] - nu0) / dc).astype(int)
        gc = mc[:, None] + offs_c[None, :]
        dc_nu = nu0 + gc * dc - v0l
        use = (np.abs(dc_nu) <= cut) & (gc >= 0) & (gc < ncoarse)
        lor = gLl / (math.pi * (dc_nu ** 2 + gLl ** 2)) - pedl
        coarse += np.bincount(gc[use], weights=(Sl * lor)[use], minlength=ncoarse)
        # the core: within +-near, on the fine grid, the Voigt profile less the line's own interpolated wing, so
        # that the sum there is the Voigt profile and the wing outside is not cut
        jc = np.rint((v0[sl] - nu0) / df).astype(int)
        g = jc[:, None] + offs_f[None, :]
        nu_g = nu0 + g * df
        dnu = nu_g - v0l
        sig = (gD[sl] / math.sqrt(2 * math.log(2)))[:, None]
        z = (dnu + 1j * gLl) / (sig * math.sqrt(2))
        prof = wofz(z).real / (sig * math.sqrt(2 * math.pi)) - pedl
        k = np.clip(np.floor((nu_g - nu0) / dc).astype(int), 0, ncoarse - 2)
        w = (nu_g - (nu0 + k * dc)) / dc
        d0, d1 = nu0 + k * dc - v0l, nu0 + (k + 1) * dc - v0l
        wing = ((1 - w) * (gLl / (math.pi * (d0 ** 2 + gLl ** 2)) - pedl)
                + w * (gLl / (math.pi * (d1 ** 2 + gLl ** 2)) - pedl))
        vals = Sl * (prof - wing)
        ok = (g >= 0) & (g < nfine)
        fine += np.bincount(g[ok], weights=vals[ok], minlength=nfine)
    nu_f = nu0 + np.arange(nfine) * df
    nu_c = nu0 + np.arange(ncoarse) * dc
    return fine + np.interp(nu_f, nu_c, coarse)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for blk in iter(lambda: f.read(1 << 20), b""):
            h.update(blk)
    return h.hexdigest()


def build_tables(args):
    nu0, nu1, df = args.nu0, args.nu1, args.dnu
    nfine = int(round((nu1 - nu0) / df)) + 1
    lines, qtab, meta = {}, {}, {"files": {}}
    for mol in MOLNUM:
        path = os.path.join(args.hitran, f"{mol}.par")
        lines[mol] = read_par(path, mol, S_MIN[mol])
        meta["files"][f"{mol}.par"] = sha256_file(path)
        for g in np.unique(lines[mol]["gid"]):
            qtab[int(g)] = load_q(args.hitran, int(g))
            meta["files"][f"q{int(g)}.txt"] = sha256_file(os.path.join(args.hitran, f"q{int(g)}.txt"))
        print(f"{mol}: {lines[mol]['nu'].size} lines kept (S >= {S_MIN[mol]:g})", flush=True)
    h2o = lines["H2O"]
    fixed = concat([lines[m] for m in ("CO2", "N2O", "CO", "CH4")])
    sw = np.zeros((P_GRID.size, T_GRID.size, nfine), np.float32)
    sf = np.zeros_like(sw)
    for i, p in enumerate(P_GRID):
        for j, T in enumerate(T_GRID):
            sw[i, j] = cross_section(h2o, p, T, qtab, nu0, nfine, df, pedestal=True)
            sf[i, j] = cross_section(fixed, p, T, qtab, nu0, nfine, df, cut=args.fixed_cut)
            print(f"p {p:7.1f} hPa  T {T:5.1f} K  done  {datetime.datetime.now():%H:%M:%S}", flush=True)
    meta.update(nu0=nu0, dnu=df, nfine=nfine, vmr=VMR, s_min=S_MIN, fixed_cut=args.fixed_cut,
                built=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    np.savez_compressed(args.out, p_grid=P_GRID, T_grid=T_GRID, sigma_w=sw, sigma_f=sf, meta=json.dumps(meta))
    print("wrote", args.out)


class CrossSections:
    def __init__(self, table, mtckd, cia=None):
        self.cia = load_cia(cia) if cia else None
        d = np.load(table)
        self.meta = json.loads(str(d["meta"]))
        self.p_grid, self.T_grid = d["p_grid"], d["T_grid"]
        self.sw = d["sigma_w"].reshape(-1, d["sigma_w"].shape[-1])
        self.sf = d["sigma_f"].reshape(-1, d["sigma_f"].shape[-1])
        self.nu = self.meta["nu0"] + np.arange(self.meta["nfine"]) * self.meta["dnu"]
        from scipy.io import netcdf_file
        f = netcdf_file(mtckd, "r", mmap=False)
        self.ck_nu = f.variables["wavenumbers"][:].astype(float)
        self.ck_self = f.variables["self_absco_ref"][:].astype(float)
        self.ck_for = f.variables["for_absco_ref"][:].astype(float)
        self.ck_texp = f.variables["self_texp"][:].astype(float)
        self.ck_pref = float(f.variables["ref_press"].getValue())
        self.ck_tref = float(f.variables["ref_temp"].getValue())
        self.mtckd_title = f._attributes.get("Title", b"").decode().strip()

    def node_weights(self, p, T):
        lnp, lng = np.log(p), np.log(self.p_grid)
        i = np.clip(np.searchsorted(-lng, -lnp) - 1, 0, lng.size - 2)
        fp = np.clip((lng[i] - lnp) / (lng[i] - lng[i + 1]), 0, 1)
        j = np.clip(np.searchsorted(self.T_grid, T) - 1, 0, self.T_grid.size - 2)
        ft = np.clip((T - self.T_grid[j]) / (self.T_grid[j + 1] - self.T_grid[j]), 0, 1)
        clamped = int(np.sum((p > self.p_grid[0] * 1.0001) | (p < self.p_grid[-1] * 0.9999)
                             | (T < self.T_grid[0]) | (T > self.T_grid[-1])))
        nT = self.T_grid.size
        idx = np.stack([i * nT + j, (i + 1) * nT + j, i * nT + j + 1, (i + 1) * nT + j + 1], 1)
        w = np.stack([(1 - fp) * (1 - ft), fp * (1 - ft), (1 - fp) * ft, fp * ft], 1)
        return idx, w, clamped

    def accumulate(self, p, T, u):
        idx, w, clamped = self.node_weights(p, T)
        U = np.bincount(idx.ravel(), weights=(w * u[:, None]).ravel(), minlength=self.p_grid.size * self.T_grid.size)
        return U, clamped


def read_cia(path):
    """Sets of a HITRAN .cia file: list of (T, nu array, k array in cm5 molecule-2)."""
    sets = []
    with open(path) as fh:
        lines = fh.read().splitlines()
    i = 0
    while i < len(lines):
        f = lines[i].split()
        if len(f) >= 5 and "-" in f[0] and not f[0][0].isdigit():
            n, T = int(f[3]), float(f[4])
            a = np.array([[float(x) for x in ln.split()[:2]] for ln in lines[i + 1:i + 1 + n]])
            sets.append((T, a[:, 0], a[:, 1]))
            i += n + 1
        else:
            i += 1
    return sets


class CiaTable:
    """One collision pair: the HITRAN sets that overlap [nu_lo, nu_hi], on one grid, linear in T between sets."""

    def __init__(self, path, nu_lo=1850.0, nu_hi=3000.0, dnu=0.25):
        self.path, self.sha256 = path, sha256_file(path)
        self.nu = np.arange(nu_lo, nu_hi + dnu / 2, dnu)
        by_T = {}
        for T, nu, k in read_cia(path):
            if nu[0] < nu_hi and nu[-1] > nu_lo:
                by_T.setdefault(T, []).append(np.interp(self.nu, nu, k, left=0.0, right=0.0))
        self.T = np.array(sorted(by_T))
        self.k = np.array([np.sum(by_T[T], axis=0) for T in self.T])

    def weights(self, T, u):
        """Sum of u over samples, split onto the tabulated temperatures (linear in T, clamped)."""
        Tc = np.clip(T, self.T[0], self.T[-1])
        if self.T.size == 1:
            return np.array([np.sum(u)])
        j = np.clip(np.searchsorted(self.T, Tc) - 1, 0, self.T.size - 2)
        f = (Tc - self.T[j]) / (self.T[j + 1] - self.T[j])
        return (np.bincount(j, weights=(1 - f) * u, minlength=self.T.size)
                + np.bincount(j + 1, weights=f * u, minlength=self.T.size))

    def tau(self, T, u, nu_out):
        return np.interp(nu_out, self.nu, self.weights(T, u) @ self.k, left=0.0, right=0.0)


def load_cia(folder):
    return dict(air=CiaTable(os.path.join(folder, "N2-air_2018.cia")),
                h2o=CiaTable(os.path.join(folder, "N2-H2O_2018.cia")))


def n2_cia_tau(st, cia, nu_out):
    """N2 fundamental optical depth of a path state: N2-air plus N2-H2O (HITRAN CIA)."""
    ds_cm = st["ds"] * 100.0
    n_dry = st["n_air"] - st["n_w"]
    n_n2, n_o2 = 0.78084 * n_dry, 0.20946 * n_dry
    return (cia["air"].tau(st["T"], n_n2 * (n_n2 + n_o2) * ds_cm, nu_out)
            + cia["h2o"].tau(st["T"], n_n2 * st["n_w"] * ds_cm, nu_out))


def transmission(st, xs, n2_cia=True, continuum_scale=1.0):
    """Optical depth spectra (on xs.nu) of a path state, by part."""
    ds_cm = st["ds"] * 100.0
    x_w = st["n_w"] / st["n_air"]
    u_w = st["n_w"] * ds_cm
    u_a = (st["n_air"] - st["n_w"]) * ds_cm                # fixed-gas mole fractions are of dry air
    Uw, cw = xs.accumulate(st["p_hpa"] * (1 + 4 * x_w), st["T"], u_w)
    Ua, ca = xs.accumulate(st["p_hpa"], st["T"], u_a)
    tau_h2o = (Uw @ xs.sw).astype(float)
    tau_fix = (Ua @ xs.sf).astype(float)
    # MT_CKD 4.3 water continuum on its own grid, then onto the fine grid
    T = st["T"][:, None]
    nu = xs.ck_nu[None, :]
    rad = nu * np.tanh(C2 * nu / (2 * T))
    rho_rat = (st["p_hpa"][:, None] / xs.ck_pref) * (xs.ck_tref / T)
    k = rho_rat * rad * (xs.ck_self[None, :] * (xs.ck_tref / T) ** xs.ck_texp[None, :] * x_w[:, None]
                         + xs.ck_for[None, :] * (1 - x_w[:, None]))
    tau_cont_c = continuum_scale * np.sum(k * u_w[:, None], axis=0)
    tau_cont = np.interp(xs.nu, xs.ck_nu, tau_cont_c)
    tau_n2 = np.zeros_like(xs.nu)
    if n2_cia:
        if xs.cia is None:
            raise ValueError("no N2 CIA tables: CrossSections(..., cia=DIR) with N2-air_2018.cia and N2-H2O_2018.cia, "
                             "or transmission(..., n2_cia=False)")
        tau_n2 = n2_cia_tau(st, xs.cia, xs.nu)
    return dict(h2o_lines=tau_h2o, fixed_lines=tau_fix, h2o_continuum=tau_cont, n2_cia=tau_n2,
                total=tau_h2o + tau_fix + tau_cont + tau_n2, clamped=cw + ca)


def photon_weight(nu, T_src):
    x = np.minimum(C2 * nu / T_src, 700)
    return nu ** 2 / np.expm1(x)


def band_value(nu, tau, band_um, T_src):
    lo, hi = 1e4 / band_um[1], 1e4 / band_um[0]
    m = (nu >= lo) & (nu <= hi)
    w = photon_weight(nu[m], T_src)
    return float(np.sum(w * np.exp(-tau[m])) / np.sum(w))


def band_table(nu, parts, T_srcs=(500, 750, 1000), bands=BANDS):
    out = {}
    for bname, b in bands.items():
        for Ts in T_srcs:
            key = f"{bname}_{Ts}K"
            out[key] = {"total": band_value(nu, parts["total"], b, Ts)}
            for p in ("h2o_lines", "fixed_lines", "h2o_continuum", "n2_cia"):
                out[key][p + "_only"] = band_value(nu, parts[p], b, Ts)
            out[key]["water_only"] = band_value(nu, parts["h2o_lines"] + parts["h2o_continuum"], b, Ts)
            out[key]["no_water"] = band_value(nu, parts["fixed_lines"] + parts["n2_cia"], b, Ts)
    return out


# ---------------------------------------------------------------- self-test
def selftest():
    ok = True
    a, b = (30.0, -78.0, 7000.0), (30.3, -78.6, 5000.0)
    s, la, lo, h = chord(a, b, 11)
    ok &= abs(la[0] - a[0]) < 1e-9 and abs(h[-1] - b[2]) < 1e-3
    # a chord between two sea-level points 100 km apart dips L^2/(8R) below the sea at the middle
    lon2 = math.degrees(100e3 / A_WGS)
    s, la, lo, h = chord((0.0, 0.0, 0.0), (0.0, lon2, 0.0), 101)
    ok &= abs(h[50] + 100e3 ** 2 / (8 * A_WGS)) < 2.0
    # point_at then chord ends where asked
    q = point_at((30.0, -78.0, 7600.0), 260.0, -2.0, 59264.0)
    s, la, lo, h = chord((30.0, -78.0, 7600.0), q, 3)
    ok &= abs(s[-1] - 59264.0) < 0.5
    ok &= abs(geometric_height(10000 * G0) - 10015.7) < 1.0
    ok &= abs(e_sat_ice(273.16) - 611.65) < 0.5 and abs(e_sat_water(273.16) - 611.65) < 2
    # line profile on the two grids: integral of one Lorentz line within +-25 cm-1
    L = dict(M=np.array([2]), gid=np.array([7]), nu=np.array([2500.0]), S=np.array([1e-20]), ga=np.array([0.07]),
             gs=np.array([0.1]), E=np.array([0.0]), n=np.array([0.75]), d=np.array([0.0]))
    qtab = {7: (np.array([100.0, 400.0]), np.array([1.0, 1.0]))}
    nfine = int(round(100 / 0.005)) + 1
    sig = cross_section(L, 1013.25, 296.0, qtab, 2450.0, nfine)
    integ = float(np.sum(sig) * 0.005)
    expect = 1e-20 * (2 / math.pi) * math.atan(25 / 0.07)
    print(f"one-line integral {integ:.5e}, expected {expect:.5e}, ratio {integ / expect:.5f}")
    ok &= abs(integ / expect - 1) < 0.005
    # the edge of the core: one line at three places against the coarse grid, against the Voigt profile on the
    # fine grid to the cut (near = cut); 0.5-3 cm-1 from the center within the coarse interpolation error
    worst = 0.0
    for c in (2500.0, 2500.05, 2500.023):
        Lc = dict(L, nu=np.array([c]))
        a = cross_section(Lc, 1013.25, 296.0, qtab, 2450.0, nfine)
        r = cross_section(Lc, 1013.25, 296.0, qtab, 2450.0, nfine, near=25.0)
        d = np.abs(2450.0 + np.arange(nfine) * 0.005 - c)
        m = (d >= 0.5) & (d <= 3.0)
        worst = max(worst, float(np.max(np.abs(a[m] / r[m] - 1))))
    print(f"edge of the core (0.5-3 cm-1): worst relative difference {worst:.2e}")
    ok &= worst < 0.01
    # band value of a flat optical depth
    nu = np.linspace(1990, 3345, 5000)
    ok &= abs(band_value(nu, np.full_like(nu, 0.3), (3, 5), 750) - math.exp(-0.3)) < 1e-12
    # N2 CIA: a set read back at its own temperature, linear in T between sets, and the optical depth of a
    # uniform dry path by hand (k n_N2 (n_N2 + n_O2) L)
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        for name, k0 in (("N2-air_2018.cia", 2e-45), ("N2-H2O_2018.cia", 2e-44)):
            with open(os.path.join(td, name), "w") as fh:
                for T, kk in ((250.0, k0), (300.0, 2 * k0)):
                    fh.write(f"{'N2-X':>20s}{2000.0:10.3f}{2700.0:10.3f}{3:7d}{T:7.1f}{kk:10.3E}{0.25:6.3f}\n")
                    for nn in (2000.0, 2350.0, 2700.0):
                        fh.write(f"{nn:10.4f} {kk * (1.0 if nn == 2350.0 else 0.5):10.3E}\n")
        cia = load_cia(td)
        ok &= abs(cia["air"].k[0][np.argmin(abs(cia["air"].nu - 2350))] - 2e-45) < 1e-50
        ok &= abs(cia["air"].weights(np.array([275.0]), np.array([1.0]))[1] - 0.5) < 1e-12
        n = 2.5e19
        stc = dict(ds=np.full(11, 100.0), n_air=np.full(11, n), n_w=np.zeros(11), T=np.full(11, 275.0))
        t = n2_cia_tau(stc, cia, np.array([2350.0]))[0]
        expect = 3e-45 * (0.78084 * n) * ((0.78084 + 0.20946) * n) * 11 * 100 * 100
        print(f"N2 CIA uniform path {t:.6e}, expected {expect:.6e}")
        ok &= abs(t / expect - 1) < 1e-9
    # an ERA5 box with one loaded hour: the column is that hour's values, and another hour is refused
    e5 = Era5Atmosphere.__new__(Era5Atmosphere)
    e5.time = np.array([1000.0])
    e5.lat, e5.lon = np.array([31.0, 30.75]), np.array([282.0, 282.25])
    e5.lnP = np.log(np.array([1000.0, 500.0]))
    e5.H = np.zeros((1, 2, 2, 2)) + np.array([100.0, 5600.0])[None, :, None, None]
    e5.T = np.zeros((1, 2, 2, 2)) + np.array([290.0, 250.0])[None, :, None, None]
    e5.lnQ = np.log(np.zeros((1, 2, 2, 2)) + np.array([0.01, 0.001])[None, :, None, None])
    t1000 = datetime.datetime(1900, 1, 1, tzinfo=datetime.timezone.utc) + datetime.timedelta(hours=1000)
    H1, _, T1, _ = e5.column(t1000, [30.9], [-77.9])
    ok &= bool(np.allclose(H1[0], [100.0, 5600.0]) and np.allclose(T1[0], [290.0, 250.0]))
    try:
        e5.column(t1000 + datetime.timedelta(hours=1), [30.9], [-77.9])
        ok = False
    except ValueError:
        pass
    # a uniform column: water integral equals rho_v x L
    atm = ProfileAtmosphere([0, 20000], [1013.25, 54.7], [288.0, 216.0], [0.005, 0.005])
    st = path_state(atm, None, (0.0, 0.0, 5000.0), point_at((0.0, 0.0, 5000.0), 0.0, 0.0, 10000.0), 201)
    ok &= abs(st["water_mm"] - np.mean(st["rho_v"]) * st["range_m"]) / st["water_mm"] < 0.02
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("tables")
    t.add_argument("--hitran", required=True, help="folder with H2O.par ... CH4.par and q<id>.txt")
    t.add_argument("--out", required=True)
    t.add_argument("--nu0", type=float, default=1990.0)
    t.add_argument("--nu1", type=float, default=3345.0)
    t.add_argument("--dnu", type=float, default=0.005)
    t.add_argument("--fixed-cut", type=float, default=25.0, help="line cut-off of CO2, N2O, CO, CH4 (cm-1)")
    p = sub.add_parser("path")
    p.add_argument("--era5", required=True)
    p.add_argument("--utc", required=True)
    p.add_argument("--a", required=True, type=lambda s: [float(x) for x in s.split(",")])
    p.add_argument("--b", required=True, type=lambda s: [float(x) for x in s.split(",")])
    p.add_argument("--k", type=float, default=0.0)
    p.add_argument("--table")
    p.add_argument("--mtckd")
    p.add_argument("--cia", help="folder with N2-air_2018.cia and N2-H2O_2018.cia (HITRAN CIA)")
    args = ap.parse_args()
    if args.selftest:
        sys.exit(selftest())
    if args.cmd == "tables":
        build_tables(args)
    elif args.cmd == "path":
        when = datetime.datetime.fromisoformat(args.utc).replace(tzinfo=datetime.timezone.utc)
        dates = sorted({(when + datetime.timedelta(hours=dh)).strftime("%Y-%m-%d") for dh in (-1, 0, 1)})
        dates = [d for d in dates if any(fn.startswith(f"z_{d.replace('-', '')}")
                                         for fn in os.listdir(os.path.join(args.era5, "raw")))]
        atm = Era5Atmosphere(args.era5, dates)
        st = path_state(atm, when, tuple(args.a), tuple(args.b), k=args.k)
        print(f"range {st['range_m'] / 1e3:.2f} km, water {st['water_mm']:.3f} mm, air {st['air_kg_m2']:.0f} kg/m2, "
              f"min/max height {st['h'].min():.0f}/{st['h'].max():.0f} m, extrapolated samples {st['extrapolated']}")
        if args.table and args.mtckd:
            xs = CrossSections(args.table, args.mtckd, cia=args.cia)
            parts = transmission(st, xs)
            for k_, v in band_table(xs.nu, parts).items():
                print(k_, {kk: round(vv, 4) for kk, vv in v.items()})
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
