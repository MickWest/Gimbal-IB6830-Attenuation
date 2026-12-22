#!/usr/bin/env python3
"""Cloud and contrail ice along the lines of sight: can condensed water, not vapor, change the comparison?

Run from the case root with SITREC_ROOT set:  python3 work/attenuation/scripts/clouds_contrails.py
Writes results/clouds_contrails.json and results/clouds_contrails.log.

1. ERA5 cloud water. ERA5 gives grid-box mean cloud fraction (cc), specific cloud liquid water (clwc) and ice water
   (ciwc), in kg per kg of moist air. Along each line of sight: the largest cc, the length weighted by cc, the path
   liquid and ice water (g/m2, integral of content x air density along the slant path), the same for the last 20 km
   before the target, and the chance of a clear line (independent 1, 3, 10 or 30 km segments). Extinction from
   Mie theory for spheres (MieSpheres.py), lognormal sizes (sigma_g 1.5): liquid r_eff 10 um (5-15), Hale and Querry
   (1973) index; ice r_eff 30 um (15-60), Warren and Brandt (2008) index; band mean of exp(-beta W) weighted by the
   gas-transmitted photon radiance of the line (750 K source). Light scattered by such particles leaves at angles
   of about lambda / (2 r), far outside the field of view, so the image core loses the full extinction. This is a
   grid-mean value: a real line of sight is either clear or cloudy, and the grid mean says only how much cloud the
   reanalysis put near the line.
2. Contrail formation (Schmidt-Appleman criterion, Schumann 1996). G = EI_H2O cp p / (eps Q (1 - eta)), with
   EI_H2O 1.25, cp 1004 J/(kg K), eps 0.622, Q 43.2 MJ/kg, eta 0.3 (0.2 and 0.4 as a range). Threshold for saturated
   air: T_LM(C) = -46.46 + 9.43 ln(G - 0.053) + 0.720 ln(G - 0.053)^2. Threshold at the ambient relative humidity U
   (over water): T_LC with e_sat_w(T_LM) - G (T_LM - T_LC) = U e_sat_w(T_LC). A contrail forms if T < T_LC; it
   persists only if the air is above ice saturation. The humidity that a contrail needs at the ambient T:
   U_needed = (e_sat_w(T_LM) - G (T_LM - T)) / e_sat_w(T) for T < T_LM; above T_LM no humidity is enough.
3. IB6830 contrail geometry (frames 10450-17850): the line of sight against the trail. Exhaust moves with the air,
   so the trail point of age a is the aircraft position at (t - a) (radar-based KML), moved by the ERA5 wind at the
   aircraft times a, and sunk by the wake-vortex descent (0, 1 or 2 m/s) times a. Wind cases: none (the earlier
   ground-track reading), ERA5 at the aircraft, and ERA5 with 1.5 times its speed (the Santo Domingo sonde at 300 hPa
   had 33 m/s). Aspect is given against the ground velocity and against the air velocity (ground minus wind); the
   velocity is a least-squares line through the radar fixes within 80 s (the fixes are 37-61 s apart). Each of the
   four engines (common.A340_ENGINES: published lateral stations) has its own trail and its own line of sight. The
   ice on a line is the emitted water (10-25 g per meter of flight, a quarter for each engine) spread over a round
   trail of fixed radius R = 2-100 m, or of the radius that the dilution law of Schumann et al. (1998) gives for the
   age (about 1 m at 0.05 s, 3-5 m at 1 s, 16-25 m at 60 s), times the length of line inside it.
4. The ice path that halves the signal, by Mie theory, for r_eff 0.5-60 um (young contrails hold 0.5-5 um crystals),
   against the ice that the trail can put on the line; and the signal of each lobe (the mean of its two engines)
   through that ice.
"""
import datetime
import json
import math
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (CIA, DATA, ICE_NK, MTCKD, TABLE, GIMBAL_AZ_END, GIMBAL_AZ_START, cross_sections, GIMBAL_EL_DEG, GIMBAL_EVENINGS, GIMBAL_HEADING_DEG,  # noqa: E402
                    GIMBAL_PAPER_TIME, GIMBAL_PRESSURE_ALT_FT, GIMBAL_RANGES_NM, GIMBAL_SITES, IB_REF_FRAMES, NM, UTC,
                    A340_ENGINES, A340_PAIRS, IB6830Geometry, aircraft_axes, engine_image_offsets_mrad, engine_points,
                    gimbal_time_sweep, height_of_pressure, isa_pressure_hpa, run_record, sp, wind_ecef, write_json)

import MieSpheres as mie  # noqa: E402  (in PROBES, which common puts on sys.path; main guard)

RHO_W, RHO_I = 1000.0, 917.0
R_LIQ_UM, R_ICE_UM = 10.0, 30.0
LIQ_NK = os.path.join(DATA, "ice", "Hale.yml")
REFF_HALVE_UM = (0.5, 1.0, 2.0, 3.0, 5.0, 10.0, 30.0, 60.0)
WINDS = {"none": 0.0, "era5": 1.0, "era5x1.5": 1.5}
TRAIL_FRAMES = (14200, 15400, 15800, 17350, 17600)   # the frames of the trail results in the summary
BANDS_UM = {"MX15": (3.0, 5.0), "ATFLIR": (3.7, 5.0)}


class CondensateOptics:
    """Mass extinction (m2/kg) of liquid and ice spheres on a wavelength grid, and band transmission of a water path
    weighted by a gas-transmitted spectrum."""

    def __init__(self, lam_um=np.arange(3.0, 5.001, 0.02)):
        self.lam = lam_um
        self.nk = {"ice": mie.read_nk(ICE_NK), "liq": mie.read_nk(LIQ_NK)}
        self.cache = {}

    def beta(self, phase, r_eff_um):
        key = (phase, r_eff_um)
        if key not in self.cache:
            lam, n, k = self.nk[phase]
            nn, kk = np.interp(self.lam, lam, n), np.interp(self.lam, lam, k)
            self.cache[key] = mie.mass_extinction(self.lam, nn, kk, r_eff_um, 1.5, RHO_I if phase == "ice" else RHO_W)
        return self.cache[key]

    def band(self, weight_nu, gas_T_nu, nu, extra_tau_lam, band_um=(3.0, 5.0)):
        """Band transmission with and without an extra optical depth (given on self.lam)."""
        m = (nu >= 1e4 / band_um[1]) & (nu <= 1e4 / band_um[0])
        w = weight_nu[m] * gas_T_nu[m]
        tau = np.interp(1e4 / nu[m], self.lam, extra_tau_lam)
        return float(np.sum(w * np.exp(-tau)) / np.sum(w))

    def halve(self, weight_nu, gas_T_nu, nu, phase, r_eff_um, band_um=(3.0, 5.0)):
        """The water path (g/m2) that halves the gas-transmitted band signal."""
        b = self.beta(phase, r_eff_um)
        lo, hi = 1e-6, 1.0
        for _ in range(80):
            mid = math.sqrt(lo * hi)
            if self.band(weight_nu, gas_T_nu, nu, b * mid, band_um) > 0.5:
                lo = mid
            else:
                hi = mid
        return math.sqrt(lo * hi) * 1e3


def clear_probabilities(s, cc):
    """Treat each sampled cloud fraction as the chance of cloud at that point.

    A segment shares one uniform draw U. A sample is cloudy if U < cc there.
    The entire segment is clear if U >= max(cc) in it. Use independent draws
    across segments. One draw for the whole path gives the upper bound.
    """
    clear = {"p_clear_max_overlap": float(1 - cc.max())}
    for km in (1, 3, 10, 30):
        length = km * 1000
        # Start at the camera. An endpoint exactly on a boundary belongs to
        # the last segment, so it does not create another independent draw.
        count = max(1, math.ceil(s[-1] / length))
        segment = np.minimum(np.floor(s / length).astype(int), count - 1)
        peaks = np.zeros(count)
        np.maximum.at(peaks, segment, cc)
        clear[f"p_clear_random_{km}km"] = float(np.prod(1 - peaks))
    return clear


def condensate(atm, when, st, xs=None, optics=None):
    lat, lon, h = st["lat"], st["lon"], st["h"]
    cc = np.clip(atm.field_along("cc", when, lat, lon, h), 0, 1)
    lw = np.clip(atm.field_along("clwc", when, lat, lon, h), 0, None)
    iw = np.clip(atm.field_along("ciwc", when, lat, lon, h), 0, None)
    lwp = float(np.sum(lw * st["rho"] * st["ds"]))
    iwp = float(np.sum(iw * st["rho"] * st["ds"]))
    tail = st["s"] >= st["s"][-1] - 20e3
    last20 = dict(cc_max=float(cc[tail].max()), lwp_g_m2=float(np.sum((lw * st["rho"] * st["ds"])[tail])) * 1e3,
                  iwp_g_m2=float(np.sum((iw * st["rho"] * st["ds"])[tail])) * 1e3,
                  rh_ice_min=float(st["rh_ice"][tail].min()), rh_ice_max=float(st["rh_ice"][tail].max()),
                  rh_water_max=float(st["rh_water"][tail].max()))            # path_state gives fractions
    mie_rows = {}
    if xs is not None and lwp + iwp > 0:
        parts = sp.transmission(st, xs)
        gasT = np.exp(-parts["total"])
        w = sp.photon_weight(xs.nu, 750.0)
        clear_band = sp.band_value(xs.nu, parts["total"], (3.0, 5.0), 750.0)
        for tag, rl, ri in (("central", R_LIQ_UM, R_ICE_UM), ("large", 15.0, 60.0), ("small", 5.0, 15.0)):
            tau_lam = optics.beta("liq", rl) * lwp + optics.beta("ice", ri) * iwp
            mie_rows[tag] = dict(r_liq_um=rl, r_ice_um=ri, cloud_band_transmission=optics.band(w, gasT, xs.nu, tau_lam),
                                 tau_at_4um=float(np.interp(4.0, optics.lam, tau_lam)))
        mie_rows["clear_band_MX15_750K"] = clear_band
    clear = clear_probabilities(st["s"], cc)
    return dict(cc_max=float(cc.max()), cc_length_km=float(np.sum(cc * st["ds"]) / 1e3),
                lwp_g_m2=lwp * 1e3, iwp_g_m2=iwp * 1e3, **clear, last20km=last20, grid_mean_mie=mie_rows)


def background_cloud(atm, when, cam, brg, el, max_km=450.0, thresholds=(0.1, 0.3, 0.5)):
    """Along the line of sight extended beyond any target: where it first meets ERA5 cloud (cc above a threshold).
    The Gimbal video shows a cloud background behind the target. From 7.8 km the sea horizon dips 2.8 deg, so a line
    at -2.0 deg never meets the sea: it falls to a lowest height near 220 km and rises again. The line stops where
    it leaves the loaded ERA5 box."""
    far = sp.point_at(cam, brg, el, max_km * 1e3)
    s, lat, lon, h = sp.chord(cam, far, 1801)
    lon360 = lon % 360.0
    inside = ((lat >= atm.lat.min()) & (lat <= atm.lat.max()) & (lon360 >= atm.lon.min()) & (lon360 <= atm.lon.max())
              & (h > 0))
    n = int(np.argmin(inside)) if not inside.all() else s.size
    k_low = int(np.argmin(h[:n]))
    out = dict(sea_km=float(s[np.argmax(h <= 0)] / 1e3) if (h <= 0).any() else None, box_exit_km=float(s[n - 1] / 1e3),
               lowest_h_m=float(h[k_low]), lowest_at_km=float(s[k_low] / 1e3))
    cc = np.clip(atm.field_along("cc", when, lat[:n], lon[:n], h[:n]), 0, 1)
    for th in thresholds:
        k = np.where(cc >= th)[0]
        out[f"first_cc{th}"] = None if k.size == 0 else dict(range_km=float(s[k[0]] / 1e3), range_nm=float(s[k[0]] / NM),
                                                              h_m=float(h[k[0]]))
    out["cc_max"] = float(cc.max())
    return out


def sac(T, p_hpa, rh_w, eta=0.3, ei=1.25, cp=1004.0, eps=0.622, Q=43.2e6):
    G = ei * cp * p_hpa * 100.0 / (eps * Q * (1.0 - eta))          # Pa/K
    x = math.log(G - 0.053)
    t_lm = -46.46 + 9.43 * x + 0.720 * x * x + 273.15
    t_lc = t_lm
    for _ in range(60):                                          # fixed point of the tangent-line condition
        t_lc = t_lm - (sp.e_sat_water(t_lm) - rh_w * sp.e_sat_water(t_lc)) / G
    u_need = None if T >= t_lm else float((sp.e_sat_water(t_lm) - G * (t_lm - T)) / sp.e_sat_water(T))
    return dict(G_Pa_K=G, T_LM_C=t_lm - 273.15, T_LC_C=t_lc - 273.15, T_C=T - 273.15, rh_water=rh_w,
                forms=bool(T < t_lc), margin_K=float(T - t_lc), margin_to_T_LM_K=float(T - t_lm),
                forms_if_saturated=bool(T < t_lm), rh_water_needed=u_need,
                rh_ice_needed=None if u_need is None else float(u_need * sp.e_sat_water(T) / sp.e_sat_ice(T)))


def cooling_for_contrail(T, p_hpa, rh_w, eta):
    """Kelvin of cooling at a fixed vapor pressure (fixed specific humidity and pressure) after which the
    Schmidt-Appleman criterion is met: the ERA5 temperature error that would allow a contrail (review W-16r2). The
    relative humidity rises as the air cools, and is held at water saturation at most."""
    e = rh_w * sp.e_sat_water(T)
    if sac(T, p_hpa, rh_w, eta)["forms"]:
        return 0.0
    lo, hi = 0.0, 30.0
    for _ in range(50):
        mid = 0.5 * (lo + hi)
        Tm = T - mid
        if sac(Tm, p_hpa, min(e / sp.e_sat_water(Tm), 1.0), eta)["forms"]:
            hi = mid
        else:
            lo = mid
    return hi


def point_state(atm, when, lla):
    st = sp.path_state(atm, when, lla, (lla[0] + 1e-5, lla[1], lla[2]), n=3)
    return float(st["T"][0]), float(st["p_hpa"][0]), float(st["rh_water"][0]), float(st["rh_ice"][0])


def sac_at(atm, when, lla):
    T, p, rhw, rhi = point_state(atm, when, lla)
    out = {f"eta{e}": sac(T, p, rhw, eta=e) for e in (0.2, 0.3, 0.4)}
    for e in (0.3, 0.4):
        out[f"eta{e}"]["cooling_needed_K"] = cooling_for_contrail(T, p, rhw, e)
    out.update(h_m=lla[2], p_hpa=p, T_C=T - 273.15, rh_water=rhw, rh_ice=rhi)
    return out


def camera_state(atm, when, lla):
    """Temperature, relative humidity and water vapor density (g/m3) at a point (the IB6830 camera)."""
    T, p, rhw, rhi = point_state(atm, when, lla)
    rho_v = rhw * sp.e_sat_water(T) / (461.5 * T) * 1e3
    return dict(h_m=lla[2], p_hpa=p, T_C=T - 273.15, rh_water=rhw, rh_ice=rhi, vapor_g_m3=rho_v)


MEASUREMENTS = os.path.join(DATA, "geometry", "Measurements.json")
EI_H2O = 1.25                    # kg of water per kg of fuel
DILUTION_N1, DILUTION_P = 7000.0, 0.8   # Schumann et al. (1998): N = 7000 (t / 1 s)^0.8 kg of air per kg of fuel


def dilution(ages, mw_g_m, rho_air):
    """The plume of ONE engine by the dilution law of Schumann et al. (1998), Atmos. Environ. 32, 3097-3103: radius (m)
    of a round plume that holds the air mixed with the engine's fuel, and its water content (g/m3) if the aircraft
    emits mw_g_m grams of water per meter of flight (a quarter for each engine). The content does not depend on
    mw_g_m: it is EI_H2O rho_air / N."""
    N = DILUTION_N1 * np.asarray(ages, float) ** DILUTION_P
    fuel_kg_m = mw_g_m / 4.0 / EI_H2O / 1e3
    radius = np.sqrt(N * fuel_kg_m / rho_air / math.pi)
    return radius, EI_H2O * rho_air / N * 1e3


def contrail_geometry(geo, atm, frame, sinks=(0.0, 1.0, 2.0), radii=(2, 5, 10, 20, 40, 100), mw_g_m=(10, 25),
                      ice_from_s=(0.05, 0.5, 1.0), detail=True):
    """The trail of each of the four engines, carried by the ERA5 wind, and the ice it puts on the line of sight to
    each engine. Review round 2 (M-12r2, W-13r2, Z-12r2) asked for a trail for each lobe; from 2026-12-08 each lobe is
    an engine pair, and each engine has its own trail and its own line of sight (common.A340_ENGINES: published lateral
    stations). Each engine emits a quarter of 10-25 g of water per meter as ice, from an age of 0.05, 0.5 or 1 s,
    in a uniform round trail: of a fixed radius R, or (case "Rdil") of the radius and content that the dilution law
    gives for the age of the nearest trail point. Sampled every 0.002 s (0.5 m of trail) to 5 s and every 0.05 s to
    60 s; the line every 1 m over its last 15 km. The wing is level and perpendicular to the air velocity."""
    from scipy.spatial import cKDTree
    ax = aircraft_axes(geo, atm, frame)
    when, tgt, C, P, L, Lhat, up = ax["when"], ax["tgt"], ax["C"], ax["P"], ax["L"], ax["Lhat"], ax["up"]
    V, W0, right, upc = ax["V"], ax["W0"], ax["right"], ax["upc"]
    tgt4 = geo.at(geo.tgt, when - datetime.timedelta(seconds=4))
    V4 = (P - sp.lla_to_ecef(*np.array(tgt4)[:, None]).ravel()) / 4.0
    T_air, p_air, _, _ = point_state(atm, when, tgt)
    rho_air = p_air * 100.0 / (sp.RD * T_air)

    def aspect(vec):
        return math.degrees(math.acos(np.clip(np.dot(vec, Lhat) / np.linalg.norm(vec), -1, 1)))

    eng = engine_points(ax)
    pair_c = {lobe: 0.5 * (eng[a] + eng[b]) for lobe, (a, b) in A340_PAIRS.items()}
    res = dict(frame=frame, utc=when.isoformat(), range_km=float(np.linalg.norm(L) / 1e3), target_h_m=tgt[2],
               speed_ground_fit_m_s=float(np.linalg.norm(V)), speed_ground_4s_m_s=float(np.linalg.norm(V4)),
               radar_fixes_in_fit=ax["nfix"], wind_from_deg=ax["wind_from_deg"], wind_m_s=ax["wind_m_s"],
               speed_air_m_s=float(np.linalg.norm(V - W0)), aspect_ground_deg=aspect(V),
               aspect_ground_4s_deg=aspect(V4), aspect_air_deg=aspect(V - W0), air_density_kg_m3=rho_air,
               engines=A340_ENGINES, engine_image_offsets_mrad=engine_image_offsets_mrad(ax),
               pair_separation_mrad=float(np.linalg.norm(
                   (pair_c["right"] - C) / np.linalg.norm(pair_c["right"] - C)
                   - (pair_c["left"] - C) / np.linalg.norm(pair_c["left"] - C)) * 1e3),
               dilution={f"mw{mw}": dict(zip(("radius_m", "water_g_m3"), [dict(zip(
                   (f"{a:g}s" for a in (0.05, 0.5, 1.0, 5.0, 60.0)), map(float, v)))
                   for v in dilution(np.array([0.05, 0.5, 1.0, 5.0, 60.0]), mw, rho_air)])) for mw in mw_g_m},
               cases={})
    ages = np.concatenate([np.arange(min(ice_from_s), 5.0, 0.002), np.arange(5.0, 60.0001, 0.05)])
    src = [geo.at(geo.tgt, when - datetime.timedelta(seconds=float(a))) for a in ages]
    X0 = np.atleast_2d(sp.lla_to_ecef(*np.array(src).T))
    k8 = np.arange(0, len(ages), 400)
    Ws = np.array([wind_ecef(atm, when, src[i])[0] for i in k8])
    Wsrc = np.array([np.interp(ages, ages[k8], Ws[:, k]) for k in range(3)]).T
    lines = {}
    for name, E in eng.items():
        n = np.linalg.norm(E - C)
        tt = np.linspace(max(n - 15000.0, 0), n, 15001)
        lines[name] = (C[None, :] + tt[:, None] * ((E - C) / n)[None, :], tt[1] - tt[0])
    rkeys = [f"R{R}" for R in radii] + ["Rdil"]
    for wname, wscale in WINDS.items():
        for sink in sinks:
            drift = wscale * Wsrc * ages[:, None] - np.outer(ages * sink, up)
            trails = {name: X0 + (E - P) + drift for name, E in eng.items()}
            for a0 in ice_from_s:
                use = ages >= a0 - 1e-9
                ages_u = ages[use]
                trees = {name: cKDTree(T[use]) for name, T in trails.items()}
                row = {}
                for lname, (S, dS) in lines.items():
                    cell, per_trail = {}, {}
                    for tname, tree in trees.items():
                        d, idx = tree.query(S)
                        a_near = ages_u[idx]
                        sub = {}
                        for R in radii:
                            inside = d <= R
                            Lw = float(inside.sum() * dS)
                            sub[f"R{R}"] = dict(length_m=Lw, ice_g_m2={f"mw{mw}": mw / 4 / (math.pi * R * R) * Lw
                                                                       for mw in mw_g_m},
                                                ages_s=[float(a_near[inside].min()), float(a_near[inside].max())]
                                                if inside.any() else None)
                        dil = {}
                        for mw in mw_g_m:
                            rad, w = dilution(a_near, mw, rho_air)
                            inside = d <= rad
                            dil[f"mw{mw}"] = dict(length_m=float(inside.sum() * dS),
                                                  ice_g_m2=float(np.sum(w[inside]) * dS),
                                                  ages_s=[float(a_near[inside].min()), float(a_near[inside].max())]
                                                  if inside.any() else None)
                        sub["Rdil"] = dict(length_m={k: v["length_m"] for k, v in dil.items()},
                                           ice_g_m2={k: v["ice_g_m2"] for k, v in dil.items()},
                                           ages_s={k: v["ages_s"] for k, v in dil.items()})
                        per_trail[tname] = sub
                        if detail:                  # each trail's part: kept for the frames that the text uses
                            cell[f"trail_{tname}"] = sub
                    cell["ice_g_m2"] = {rk: {f"mw{mw}": sum(per_trail[t][rk]["ice_g_m2"][f"mw{mw}"] for t in trees)
                                             for mw in mw_g_m} for rk in rkeys}
                    row[f"line_{lname}"] = cell
                res["cases"][f"{wname}_sink{sink:.0f}_ice{a0:g}s"] = row
            # the image direction of the trail, where it is as far from the glare as the end of the measured trail:
            # the mean of the two right-pair trails, from the right pair's centroid
            m = {q["frame"]: q for q in json.load(open(MEASUREMENTS))}.get(frame)
            if m and m.get("trail_endpoint_seed"):
                lob = np.mean([lb["center_xy_px"] for lb in m["lobes"]], axis=0)
                dx, dy = m["trail_endpoint_seed"][0] - lob[0], m["trail_endpoint_seed"][1] - lob[1]
                meas_len = math.hypot(dx, dy) * m["optics"]["mrad_per_pixel"]
                T = 0.5 * (trails["right_inner"] + trails["right_outer"])
                dP = (pair_c["right"] - C) / np.linalg.norm(pair_c["right"] - C)
                D = (T - C) / np.linalg.norm(T - C, axis=1)[:, None]
                xr, yu = (D - dP) @ right * 1e3, (D - dP) @ upc * 1e3
                i = int(np.argmin(np.abs(np.hypot(xr, yu) - meas_len)))
                res["cases"][f"{wname}_sink{sink:.0f}_direction"] = dict(
                    measured_deg_above_right=math.degrees(math.atan2(-dy, dx)), measured_length_mrad=meas_len,
                    model_deg_above_right=float(math.degrees(math.atan2(yu[i], xr[i]))), model_age_s=float(ages[i]))
    return res


def lobe_signal(K_geo, optics, gasT, w, nu, r_list=(0.5, 1.0, 2.0, 3.0, 5.0), band=(3.0, 5.0)):
    """The signal of each lobe (an engine pair) through the trails' ice, as a fraction of the clear-sky signal: the
    mean of the two engines' band transmissions (equal engines), Mie ice spheres of effective radius r. For every case
    of contrail_geometry(), every trail radius and both water amounts. The band transmission of an ice path is
    interpolated on a log grid of paths (0.001-300 g/m2, 81 values)."""
    grid = np.logspace(-3, np.log10(300.0), 81)
    tab = {r: np.array([optics.band(w, gasT, nu, optics.beta("ice", r) * g * 1e-3, band) for g in grid]) for r in r_list}

    def trans(W, r):
        return 1.0 if W <= grid[0] else float(np.interp(math.log(W), np.log(grid), tab[r]))

    out = {}
    for cname, row in K_geo["cases"].items():
        if cname.endswith("_direction"):
            continue
        o = {}
        for rk, by_mw in row["line_left_outer"]["ice_g_m2"].items():
            for mwk in by_mw:
                for r in r_list:
                    o.setdefault(rk, {}).setdefault(mwk, {})[f"r{r:g}um"] = {
                        lobe: 0.5 * sum(trans(row[f"line_{e}"]["ice_g_m2"][rk][mwk], r) for e in A340_PAIRS[lobe])
                        for lobe in A340_PAIRS}
        out[cname] = o
    return out


def main():
    out = {"constants": dict(R_LIQ_um=R_LIQ_UM, R_ICE_um=R_ICE_UM, sigma_g=1.5, ice_index=os.path.basename(ICE_NK),
                             liquid_index=os.path.basename(LIQ_NK), EI_H2O=EI_H2O, dilution_N_at_1s=DILUTION_N1,
                             dilution_exponent=DILUTION_P, engines=A340_ENGINES)}
    xs = cross_sections()
    optics = CondensateOptics()
    gim_ev = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), ["2015-01-20", "2015-01-21", "2015-01-22"])
    gim_p = sp.Era5Atmosphere(os.path.join(DATA, "era5", "gimbal"), ["2015-01-25"])
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    geo = IB6830Geometry()
    p_cam = isa_pressure_hpa(GIMBAL_PRESSURE_ALT_FT)
    bearings = {"b261": GIMBAL_HEADING_DEG + GIMBAL_AZ_START, "b322": GIMBAL_HEADING_DEG + GIMBAL_AZ_END}

    # 1. condensate along the lines of sight, and 2. contrail formation at the target
    rows = []
    for f in IB_REF_FRAMES:
        when, cam, tgt = geo.ends(f)
        st = sp.path_state(chile, when, cam, tgt)
        r = dict(name=f"IB6830_f{f}", utc=when.isoformat(), frame=f, **condensate(chile, when, st, xs, optics),
                 sac_target=sac_at(chile, when, tgt), camera=camera_state(chile, when, cam),
                 rh_water_line_max=float(st["rh_water"].max()), rh_ice_line_max=float(st["rh_ice"].max()))
        rows.append(r)
        sa = r["sac_target"]["eta0.3"]
        print(f"{r['name']}: cc_max {r['cc_max']:.2f}, LWP {r['lwp_g_m2']:.1f}, IWP {r['iwp_g_m2']:.1f} g/m2, "
              f"P_clear10 {r['p_clear_random_10km']:.2f}; last 20 km cc_max {r['last20km']['cc_max']:.2f} "
              f"RHi {r['last20km']['rh_ice_min']:.2f}-{r['last20km']['rh_ice_max']:.2f}; target {tgt[2]:.0f} m "
              f"T {sa['T_C']:.1f} C RHw {sa['rh_water']:.2f} T_LC {sa['T_LC_C']:.1f} C (margin {sa['margin_K']:+.1f} K) "
              f"T_LM {sa['T_LM_C']:.1f} C, RHw needed {sa['rh_water_needed']}", flush=True)
    cases = [(f"G_{ev}_{site}_{bname}_{hyp}", gim_ev, t0, site, brg, hyp) for ev, t0 in GIMBAL_EVENINGS.items()
             for site in GIMBAL_SITES for bname, brg in bearings.items() for hyp in GIMBAL_RANGES_NM]
    cases += [(f"G_time_{site}_{n}_{hyp}", gim_ev, w, site, bearings["b261"], hyp)
              for n, w in gimbal_time_sweep().items() if not n.startswith("P24")
              for site in GIMBAL_SITES for hyp in ("near", "far")]
    cases += [(f"G_paper_{site}_far", gim_p, GIMBAL_PAPER_TIME, site, bearings["b261"], "far") for site in GIMBAL_SITES]
    for name, atm, when, site, brg, hyp in cases:
        lat, lon = GIMBAL_SITES[site]
        cam = (lat, lon, height_of_pressure(atm, when, lat, lon, p_cam))
        tgt = sp.point_at(cam, brg, GIMBAL_EL_DEG, GIMBAL_RANGES_NM[hyp] * NM)
        st = sp.path_state(atm, when, cam, tgt)
        r = dict(name=name, utc=when.isoformat(), site=site, hypothesis=hyp, bearing_deg=brg,
                 **condensate(atm, when, st, xs, optics), sac_target=sac_at(atm, when, tgt), sac_camera=sac_at(atm, when, cam))
        rows.append(r)
        mc = r["grid_mean_mie"].get("central", {}).get("cloud_band_transmission", 1.0)
        print(f"{name}: cc_max {r['cc_max']:.2f}, LWP {r['lwp_g_m2']:.2f}, IWP {r['iwp_g_m2']:.2f} g/m2, "
              f"P_clear10/30 {r['p_clear_random_10km']:.2f}/{r['p_clear_random_30km']:.2f}, grid-mean cloud T {mc:.3f}; "
              f"target T {r['sac_target']['T_C']:.1f} C margin to T_LM {r['sac_target']['eta0.4']['margin_to_T_LM_K']:+.1f} K",
              flush=True)
    out["paths"] = rows

    # 5. the cloud background: where the extended Gimbal line of sight meets ERA5 cloud, per evening and hour
    bg = []
    for tname, when in gimbal_time_sweep().items():
        atm = gim_p if tname.startswith("P24") else gim_ev
        if tname.startswith("P24") and when < GIMBAL_PAPER_TIME - datetime.timedelta(hours=2):
            continue                                              # 24 Jan 21-23Z: no cloud fields fetched
        for site in GIMBAL_SITES:
            lat, lon = GIMBAL_SITES[site]
            cam = (lat, lon, height_of_pressure(atm, when, lat, lon, p_cam))
            for bname, b in bearings.items():
                r = dict(time=tname, site=site, bearing=bname, **background_cloud(atm, when, cam, b, GIMBAL_EL_DEG))
                bg.append(r)
                f3 = r["first_cc0.3"]
                where = "none" if f3 is None else "%.0f NM at %.0f m" % (f3["range_nm"], f3["h_m"])
                print(f"background {tname} {site} {bname}: lowest {r['lowest_h_m']:.0f} m at {r['lowest_at_km']:.0f} km, "
                      f"box exit {r['box_exit_km']:.0f} km, first cc>=0.3 {where}, cc_max {r['cc_max']:.2f}", flush=True)
    out["gimbal_background_cloud"] = bg

    # 3. IB6830 contrail geometry, with the wind
    geo_rows = [contrail_geometry(geo, chile, f, detail=f in TRAIL_FRAMES)
                for f in sorted(set(list(range(10450, 17851, 300)) + list(TRAIL_FRAMES)))]
    for g in geo_rows:
        c = g["cases"]["era5_sink1_ice0.05s"]
        ice = " ".join(f"{e} {c['line_' + e]['ice_g_m2']['Rdil']['mw10']:.2f}-{c['line_' + e]['ice_g_m2']['Rdil']['mw25']:.2f}"
                       for e in A340_ENGINES)
        print(f"IB6830 f{g['frame']}: range {g['range_km']:.1f} km, wind from {g['wind_from_deg']:.0f} at {g['wind_m_s']:.1f} m/s, "
              f"speed ground {g['speed_ground_fit_m_s']:.0f} (4 s: {g['speed_ground_4s_m_s']:.0f}) air {g['speed_air_m_s']:.0f} m/s, "
              f"aspect ground {g['aspect_ground_deg']:.1f} air {g['aspect_air_deg']:.1f} deg, pair separation "
              f"{g['pair_separation_mrad']:.4f} mrad; ice from 0.05 s, dilution-law plume, ERA5 wind, sink 1 m/s (g/m2): {ice}",
              flush=True)
    out["ib6830_contrail_geometry"] = geo_rows

    # 4. water path that halves the signal (Mie), on the gas-transmitted spectrum of each line
    halve = {}
    w = sp.photon_weight(xs.nu, 750.0)
    for f in (11000, 14200, 15400, 17350, 17600):
        when, cam, tgt = geo.ends(f)
        gasT = np.exp(-sp.transmission(sp.path_state(chile, when, cam, tgt), xs)["total"])
        halve[f"IB6830_f{f}"] = {f"{ph}_{bn}": {f"r{r:g}um": optics.halve(w, gasT, xs.nu, ph, r, b) for r in REFF_HALVE_UM}
                                 for ph in ("ice", "liq") for bn, b in BANDS_UM.items()}
    for ev, t0 in GIMBAL_EVENINGS.items():
        lat, lon = GIMBAL_SITES["J200"]
        cam = (lat, lon, height_of_pressure(gim_ev, t0, lat, lon, p_cam))
        tgt = sp.point_at(cam, bearings["b261"], GIMBAL_EL_DEG, GIMBAL_RANGES_NM["far"] * NM)
        gasT = np.exp(-sp.transmission(sp.path_state(gim_ev, t0, cam, tgt), xs)["total"])
        halve[f"G_{ev}_J200_far"] = {f"{ph}_{bn}": {f"r{r:g}um": optics.halve(w, gasT, xs.nu, ph, r, b) for r in REFF_HALVE_UM}
                                     for ph in ("ice", "liq") for bn, b in BANDS_UM.items()}
    out["water_path_to_halve_g_m2"] = halve
    # the signal of each lobe through the trails (the mean of its two engines), on the gas-transmitted spectrum of the line
    by_frame = {g["frame"]: g for g in geo_rows}
    for f in TRAIL_FRAMES:
        when, cam, tgt = geo.ends(f)
        gasT = np.exp(-sp.transmission(sp.path_state(chile, when, cam, tgt), xs)["total"])
        by_frame[f]["lobe_signal"] = lobe_signal(by_frame[f], optics, gasT, w, xs.nu)
        ls = by_frame[f]["lobe_signal"]
        lo = {a0: min(min(v.values()) for wn in ("era5", "era5x1.5") for rk in ("R2", "R5", "R10", "Rdil")
                      for rr in ls[f"{wn}_sink1_ice{a0}s"][rk].values() for v in rr.values())
              for a0 in ("0.05", "0.5", "1")}
        print(f"IB6830 f{f}: smallest lobe signal through the trails (ERA5 wind x1 and x1.5, sink 1 m/s, R 2-10 m and the "
              f"dilution law, r_eff 0.5-5 um), ice from 0.05 / 0.5 / 1 s: "
              + " / ".join(f"{lo[a]:.3f}" for a in ("0.05", "0.5", "1")), flush=True)
    out["mass_extinction_m2_kg_at_4um"] = {ph: {f"r{r:g}um": float(np.interp(4.0, optics.lam, optics.beta(ph, r)))
                                                for r in REFF_HALVE_UM} for ph in ("ice", "liq")}
    for k, v in halve.items():
        for bn in BANDS_UM:
            print(f"ice path to halve, {k}, {bn}: " + ", ".join(f"{kk} {vv:.2f}" for kk, vv in v[f"ice_{bn}"].items()) +
                  " g/m2", flush=True)
    out["run"] = run_record([os.path.join(DATA, "geometry", n) for n in
                             ("Chile Chopper Track from video GPSTime.kml", "IB6830 - Incorporating Radar Positions.kml",
                              "FramePTS.csv", "Measurements.json")] + [ICE_NK, LIQ_NK, TABLE, MTCKD, os.path.join(CIA, "N2-air_2018.cia"),
                                                  os.path.join(CIA, "N2-H2O_2018.cia")])
    write_json("clouds_contrails.json", out)


if __name__ == "__main__":
    main()
