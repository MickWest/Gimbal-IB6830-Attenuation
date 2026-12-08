#!/usr/bin/env python3
"""The headline numbers of the attenuation work, in one file, from the result files only.

Run from the case root after the other scripts:  python3 work/attenuation/scripts/summary.py
Writes results/summary.json and prints its main groups. With --draft, a climatology of fewer than 250 days per place
is recorded with "draft": true in place of a stop (for work in progress only). Every number in the notes and the README comes from this
file. The asserts at the end check each claim of order that the text makes; a failed assert means the text must
change.
"""
import json
import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS, write_json  # noqa: E402

BANDS = {"MX15": "MX15_3-5um_750K", "ATFLIR": "ATFLIR_3.7-5um_750K"}
IB_LATE = (10450, 11000, 14200, 15400, 17350, 17600)


def load(n):
    return json.load(open(os.path.join(RESULTS, n)))


def span(vals):
    vals = list(vals)
    return [min(vals), max(vals)]


DRAFT = "--draft" in sys.argv          # a short climatology is recorded, not refused; summary.json then says "draft"


def main():
    P = {r["name"]: r for r in load("paths.json")["paths"]}
    G = load("glare.json")
    C = load("climatology.json")
    K = load("clouds_contrails.json")
    S = load("soundings.json")
    B = load("gimbal_blob.json")
    L = load("plume.json")
    M = load("marik_figure.json")
    t = lambda k, band="MX15": P[k]["bands"][BANDS[band]]["total"]
    out = {}

    # --- transmission
    out["ib6830"] = {f: dict(range_km=P[f"IB6830_ref_f{f}"]["range_km"], water_mm=P[f"IB6830_ref_f{f}"]["water_mm"],
                             tau_mx15=t(f"IB6830_ref_f{f}"), tau_atflir=t(f"IB6830_ref_f{f}", "ATFLIR"),
                             target_h_m=P[f"IB6830_ref_f{f}"]["b_h_m"])
                     for f in (1200, 8500, 10450, 11000, 14200, 15400, 17350, 17600)}
    hyp = {k: v for k, v in P.items() if v["group"] == "G_hyp"}
    out["gimbal"] = {k[6:]: dict(range_km=v["range_km"], water_mm=v["water_mm"], tau_mx15=t(k), tau_atflir=t(k, "ATFLIR"),
                                 camera_h_m=v["a_h_m"], target_h_m=v["b_h_m"]) for k, v in hyp.items()}
    far = [k for k in hyp if k.endswith("_far")]
    near = [k for k in hyp if k.endswith("_near")]
    tfar = [k for k, v in P.items() if v["group"] == "G_time" and v["hypothesis"] == "far" and not v["evening"].startswith("P24")]
    brg = [k for k, v in P.items() if v["group"] == "G_brg"]
    ibk = [f"IB6830_ref_f{f}" for f in IB_LATE]
    iball = [k for k, v in P.items() if v["group"] == "IB6830_ref"]          # the twelve reference frames, 1200-17600
    out["ranges"] = dict(
        gimbal_far_01Z_water_mm=span(P[k]["water_mm"] for k in far),
        gimbal_far_01Z_tau_mx15=span(t(k) for k in far), gimbal_far_01Z_tau_atflir=span(t(k, "ATFLIR") for k in far),
        gimbal_far_hours_water_mm=span(P[k]["water_mm"] for k in tfar),
        gimbal_far_hours_tau_mx15=span(t(k) for k in tfar), gimbal_far_hours_tau_atflir=span(t(k, "ATFLIR") for k in tfar),
        gimbal_far_bearings_tau_mx15=span(t(k) for k in brg), gimbal_far_bearings_tau_atflir=span(t(k, "ATFLIR") for k in brg),
        gimbal_far_bearings_water_mm=span(P[k]["water_mm"] for k in brg),
        gimbal_near_tau_mx15=span(t(k) for k in near), gimbal_near_tau_atflir=span(t(k, "ATFLIR") for k in near),
        ib6830_water_mm=span(P[k]["water_mm"] for k in ibk), ib6830_tau_mx15=span(t(k) for k in ibk),
        ib6830_tau_atflir=span(t(k, "ATFLIR") for k in ibk), ib6830_range_km=span(P[k]["range_km"] for k in ibk),
        ib6830_all_tau_mx15=span(t(k) for k in iball), ib6830_all_tau_atflir=span(t(k, "ATFLIR") for k in iball),
        ib6830_all_water_mm=span(P[k]["water_mm"] for k in iball), ib6830_all_range_km=span(P[k]["range_km"] for k in iball))
    out["n_lines"] = dict(gimbal_far_hours=len(tfar), gimbal_far_bearings=len(brg), ib6830_late=len(ibk), ib6830_all=len(iball))
    out["ib6830_camera_h_m"] = P["IB6830_ref_f11000"]["a_h_m"]
    out["wettest_hour_line"] = min(tfar + brg, key=lambda k: t(k, "ATFLIR"))
    groups = {"far, 01 UTC, 4 sites, 2 bearings, 2 evenings": far,
              "far, 21-03 UTC, 4 sites, 2 evenings": tfar,
              "far, 8 bearings, J200 and J300": brg,
              "far, elevation -1.5 and -2.5 deg": [k for k, v in P.items() if v["group"] == "G_el"],
              "far, paper's date (24 Jan evening), 21-03 UTC": [k for k, v in P.items() if v["group"] == "G_time"
                                                                and v["hypothesis"] == "far" and v["evening"].startswith("P24")],
              "middle, 01 UTC": [k for k in hyp if k.endswith("_middle")], "near, 01 UTC": near,
              "IB6830 frames 10450-17600": ibk}
    out["sweeps"] = {g: dict(lines=len(ks), water_mm=span(P[k]["water_mm"] for k in ks), tau_mx15=span(t(k) for k in ks),
                             tau_atflir=span(t(k, "ATFLIR") for k in ks)) for g, ks in groups.items()}
    out["elevation_test"] = {k: dict(tau_mx15=t(k), tau_atflir=t(k, "ATFLIR"), target_h_m=v["b_h_m"])
                             for k, v in P.items() if v["group"] == "G_el"}
    out["swap"] = {k: dict(water_mm=P[k]["water_mm"], tau_mx15=t(k), tau_atflir=t(k, "ATFLIR"))
                   for k in P if P[k]["group"] == "swap" and ("f11000" in k or "far" in k)}
    own = {"IBf11000": "IB6830_ref_f11000", "GE21far": "G_hyp_E21_J200_b261_far", "GE20far": "G_hyp_E20_J200_b261_far"}
    for k, v in out["swap"].items():
        base = next(own[b] for b in own if f"_{b}_" in k)
        v.update(relative_to=base, relative_signal_mx15=v["tau_mx15"] / t(base),
                 relative_signal_atflir=v["tau_atflir"] / t(base, "ATFLIR"))
    out["patch"] = {k: dict(water_mm=P[k]["water_mm"], tau_mx15=t(k)) for k in P if P[k]["group"] == "patch"}
    for k, v in out["patch"].items():
        v["relative_change_mx15"] = v["tau_mx15"] / out["patch"][k.split("_")[0] + "_" + k.split("_")[1] + "_none"]["tau_mx15"] - 1
    pairs = [(k, k.replace("_b261_", "_b322_")) for k in hyp if "_b261_" in k and k.replace("_b261_", "_b322_") in P]
    out["bearing_322_against_261_max_abs_difference"] = dict(
        lines=len(pairs), tau_mx15=max(abs(t(a) - t(b)) for a, b in pairs),
        tau_atflir=max(abs(t(a, "ATFLIR") - t(b, "ATFLIR")) for a, b in pairs),
        water_mm=max(abs(P[a]["water_mm"] - P[b]["water_mm"]) for a, b in pairs))
    for name, key in (("sensitivity_gimbal_far_E21", "G_hyp_E21_J200_b261_far"), ("sensitivity_ib6830_f11000", "IB6830_ref_f11000")):
        out[name] = {k: v["MX15_3-5um_750K"]["total"] for k, v in P[key]["sens"].items() if isinstance(v, dict)}
        out[name]["base"] = t(key)
    out["absorbers"] = {}
    import math
    for k in ("IB6830_ref_f11000", "IB6830_ref_f17350", "G_hyp_E21_J200_b261_far", "G_hyp_E20_J200_b261_far"):
        b = P[k]["bands"]["MX15_3-5um_750K"]
        out["absorbers"][k] = dict(**{p: b[p] for p in ("water_only", "no_water", "total", "n2_cia_only", "fixed_lines_only")},
                                   water_share_of_band_optical_depth=math.log(b["water_only"]) / math.log(b["total"]),
                                   signal_factor_without_water=b["no_water"] / b["total"])

    # --- glare
    out["glare"] = dict(exponent=G["exponent"], crossover_range_nm=G["crossover_range_nm"],
                        ratios={k: v for k, v in G["ratios"].items() if k.split("/")[1] in ("f11000", "f17350")},
                        gimbal_glare=G["gimbal_glare"], polarity_change=G["gimbal_polarity_change"],
                        humidity_scaled=G["humidity_scaled"], gimbal_far_with_ib_water=G["gimbal_far_with_ib_water"],
                        ib6830_sizes={f: {k: v[k] for k in ("focal_mm", "d_eq_mrad", "d_eq_m", "d_eq_over_wingspan", "long_mrad",
                                                            "long_m", "long_over_wingspan", "lobe_d50_mean_mrad", "lobe_clipped")}
                                      | dict(separation_mrad=v["separation_px"] * v["mrad_per_px"] if v.get("separation_px") else None)
                                      for f, v in G["ib6830"].items()},
                        gimbal_blob_trend=B["trend"], mrad_per_px=B["mrad_per_px"], gimbal_frames=B["n_frames"])
    tr = out["glare"]["ratios"]
    out["glare"]["E_ratio_far_span"] = {band: span(v[band]["E_ratio"] for k, v in tr.items() if "J200_b261_far" in k)
                                        for band in BANDS}
    # the ratio of the received signal per unit source intensity (transmission / range^2), every far line of the hour
    # sweep (two evenings, four sites, 21-03 UTC; clear sky) against an IB6830 frame, one band at a time (Z-14r2)
    def e_per_i(k, band):
        return t(k, band) / P[k]["range_km"] ** 2
    out["glare"]["E_ratio_all_far"] = dict(n_lines=len(tfar), lines=sorted(tfar), **{
        fr: dict(range_part=span((P[f"IB6830_ref_{fr}"]["range_km"] / P[k]["range_km"]) ** 2 for k in tfar),
                 **{band: dict(E_ratio=span(e_per_i(k, band) / e_per_i(f"IB6830_ref_{fr}", band) for k in tfar),
                               air_part=span(t(k, band) / t(f"IB6830_ref_{fr}", band) for k in tfar),
                               size_factor={f"n{n:.1f}": span((e_per_i(k, band) / e_per_i(f"IB6830_ref_{fr}", band)) ** (1 / n)
                                                              for k in tfar) for n in (1.5, 2.0, 3.0)})
                    for band in ("MX15", "ATFLIR")})
        for fr in ("f11000", "f17350")})
    ea = out["glare"]["E_ratio_all_far"]
    for fr in ("f11000", "f17350"):                         # which lines give the ends (M-18r2)
        er = {k: e_per_i(k, "MX15") / e_per_i(f"IB6830_ref_{fr}", "MX15") for k in tfar}
        ea[fr]["MX15_lowest_line"], ea[fr]["MX15_highest_line"] = min(er, key=er.get), max(er, key=er.get)
        for end in ("lowest", "highest"):
            v_ = P[ea[fr][f"MX15_{end}_line"]]
            ea[fr][f"MX15_{end}_text"] = (f"site {v_['site']} at {v_['utc'][11:13]} UTC on {int(v_['utc'][8:10])} January "
                                          f"({v_['water_mm']:.1f} mm of water on the line)")
    ea["all_frames"] = {band: dict(E_ratio=span(ea[fr][band]["E_ratio"][q] for fr in ("f11000", "f17350") for q in (0, 1)),
                                   air_part=span(ea[fr][band]["air_part"][q] for fr in ("f11000", "f17350") for q in (0, 1)),
                                   size_factor={n: span(ea[fr][band]["size_factor"][n][q] for fr in ("f11000", "f17350")
                                                        for q in (0, 1)) for n in ("n1.5", "n2.0", "n3.0")})
                        for band in ("MX15", "ATFLIR")}
    # the IB6830 glare core, frame by frame (ib6830_core.py): medians over stretches between the mode changes (M5)
    core_path = os.path.join(RESULTS, "ib6830_core.csv")
    if os.path.exists(core_path):
        import csv
        crow = [r for r in csv.DictReader(open(core_path)) if r["found"] == "True" and r["focal_mm"] in ("675", "1012")]
        STRETCH = {"before_14000_14739": (14000, 14740), "trail_on_14740_15061": (14740, 15062),
                   "after_EO_15200_15399": (15200, 15400), "after_EO_15400_15616": (15400, 15617),
                   "after_135_15661_15899": (15661, 15900), "no_trail_15900_16270": (15900, 16271),
                   "late_675_17286_17477": (17286, 17478), "late_1012_17478_17858": (17478, 17859)}

        def med(rs, k):
            v = [float(r[k]) for r in rs if r[k] not in ("", "nan")]
            return float(statistics.median(v)) if v else None
        cs = {}
        for name, (lo, hi) in STRETCH.items():
            rs = [r for r in crow if lo <= int(r["frame"]) < hi]
            clear = [r for r in rs if r["under_crosshair"] == "False"]
            cs[name] = dict(frames=[lo, hi - 1], n=len(rs), n_clear=len(clear),
                            core_rows_mrad=med(rs, "core_rows_mrad"), core_rows_mrad_clear=med(clear, "core_rows_mrad"),
                            core_rows_m=med(rs, "core_rows_m"), core_area_mrad2=med(rs, "core_area_mrad2"),
                            trail_contact_DN=med(rs, "trail_contact_DN"), sky_noise_DN=med(rs, "sky_noise_DN"),
                            sky_level_DN=med(rs, "sky_level_DN"), range_km=med(rs, "range_km"))
        b0, nt = cs["before_14000_14739"], cs["no_trail_15900_16270"]
        out["ib6830_core"] = dict(stretches=cs, n_frames=len(crow),
                                  height_ratio_no_trail_over_before=nt["core_rows_mrad"] / b0["core_rows_mrad"],
                                  height_m_ratio_no_trail_over_before=nt["core_rows_m"] / b0["core_rows_m"],
                                  area_ratio_no_trail_over_before=nt["core_area_mrad2"] / b0["core_area_mrad2"],
                                  range_ratio_no_trail_over_before=nt["range_km"] / b0["range_km"])
    lm_path = os.path.join(RESULTS, "ib6830_lobe_marks.json")
    if os.path.exists(lm_path):                                  # the hand lobe marks against the clipped lobes (M-14r2)
        lm = {r["frame"]: r for r in json.load(open(lm_path))["frames"]}
        out["lobe_marks"] = {str(f): dict(right_mark_code=r["marks"]["right"]["code"], left_mark_code=r["marks"]["left"]["code"],
                                          right_mark_beyond_clipped_px=r["right_mark_beyond_clipped_edge_px"],
                                          right_mark_from_clipped_px=r["marks"]["right"]["distance_to_clipped_px"],
                                          clipped_left_px=r["clipped_lobes"]["left"]["clipped_px"],
                                          clipped_right_px=r["clipped_lobes"]["right"]["clipped_px"],
                                          hand_right_clipped_fraction=r["marks"]["right"]["hand_core_clipped_fraction"])
                             for f, r in lm.items()}
    sz = out["glare"]["ib6830_sizes"]
    out["glare"]["ib6830_angle_fall_1408_14200"] = 1 - sz["14200"]["d_eq_mrad"] / sz["1408"]["d_eq_mrad"]   # M-18r2
    out["glare"]["ib6830_long_over_wingspan_675_1012"] = dict(
        all=span(v["long_over_wingspan"] for v in sz.values() if v["focal_mm"] in (675, 1012)),
        clean=span(v["long_over_wingspan"] for f, v in sz.items() if f in ("10450", "11000", "14200")),
        clean_frames=["10450", "11000", "14200"])                     # 17600 has a trail (Z-15r2)
    out["glare"]["ib6830_brighter_lobe_clipped_675_1012"] = span(max(v["lobe_clipped"]) for v in sz.values()
                                                                if v["focal_mm"] in (675, 1012))
    out["plume"] = L["ratios_far_over_IB"]
    out["marik_figure"] = {k: M[k] for k in ("figure_levels", "frames_white_hot", "figure_over_frames", "icon_span_px",
                                             "jet_px_in_frames", "assumptions", "image_sha256")}
    out["plume_rows"] = {k: v for k, v in L["rows"].items() if "J200_far" in k or "f11000" in k or "f17350" in k}

    # --- climatology
    lc = C["los_climatology"]
    out["climatology"] = dict(tcwv_place=C["tcwv_place"], tcwv_world=C["tcwv_world"], n_days=lc["n_days"],
                              lines={k: {kk: vv for kk, vv in v.items() if kk != "days"} for k, v in lc.items() if k != "n_days"})

    # --- clouds, contrails, trail
    paths = {r["name"]: r for r in K["paths"]}
    import datetime as _dt
    for f, v in out["ib6830"].items():
        u = _dt.datetime.fromisoformat(paths[f"IB6830_f{f}"]["utc"])
        v["utc"] = u.isoformat()
        v["local_time"] = (u - _dt.timedelta(hours=3)).strftime("%H:%M:%S")
    out["clouds"] = {}
    for k, v in paths.items():
        if k.startswith("IB6830") or k.startswith("G_E2") or k.startswith("G_paper") or k.startswith("G_time"):
            s3, s4 = v["sac_target"]["eta0.3"], v["sac_target"]["eta0.4"]
            out["clouds"][k] = dict(cc_max=v["cc_max"], p_clear_1km=v["p_clear_random_1km"], p_clear_3km=v["p_clear_random_3km"],
                                    p_clear_10km=v["p_clear_random_10km"], p_clear_30km=v["p_clear_random_30km"],
                                    p_clear_max_overlap=v["p_clear_max_overlap"],
                                    cooling_needed_eta03_K=s3["cooling_needed_K"], cooling_needed_eta04_K=s4["cooling_needed_K"],
                                    lwp=v["lwp_g_m2"], iwp=v["iwp_g_m2"], last20km=v["last20km"],
                                    T_target_C=v["sac_target"]["T_C"], rh_water_target=v["sac_target"]["rh_water"],
                                    rh_ice_target=v["sac_target"]["rh_ice"],
                                    T_LC_eta03_C=s3["T_LC_C"], margin_T_LC_eta03_K=s3["margin_K"], T_LM_eta03_C=s3["T_LM_C"],
                                    T_LM_eta04_C=s4["T_LM_C"], margin_T_LC_eta04_K=s4["margin_K"],
                                    rh_water_needed_eta03=s3["rh_water_needed"], rh_water_needed_eta04=s4["rh_water_needed"],
                                    rh_ice_needed_eta04=s4["rh_ice_needed"],
                                    grid_mean_cloud_transmission=v["grid_mean_mie"].get("central", {}).get("cloud_band_transmission", 1.0))
            if "camera" in v:
                out["clouds"][k].update(camera=v["camera"], rh_water_line_max=v["rh_water_line_max"],
                                        rh_ice_line_max=v["rh_ice_line_max"])
    geo = {g_["frame"]: g_ for g_ in K["ib6830_contrail_geometry"]}
    TRAIL_FRAMES = (14200, 15400, 15800, 17350, 17600)
    out["ib6830_trail"] = {f: dict(wind_from_deg=geo[f]["wind_from_deg"], wind_m_s=geo[f]["wind_m_s"],
                                   speed_ground_fit=geo[f]["speed_ground_fit_m_s"], speed_ground_4s=geo[f]["speed_ground_4s_m_s"],
                                   aspect_ground_deg=geo[f]["aspect_ground_deg"], aspect_air_deg=geo[f]["aspect_air_deg"],
                                   range_km=geo[f]["range_km"], target_h_m=geo[f]["target_h_m"],
                                   ice={f"{w}_ice{a0}s": {ln: geo[f]["cases"][f"{w}_sink1_ice{a0}s"][f"line_{ln}"]["ice_g_m2"]
                                                          for ln in ("left", "right")}
                                        for w in ("none", "era5", "era5x1.5") for a0 in ("0.05", "0.5", "1")},
                                   direction={w: geo[f]["cases"].get(f"{w}_sink1_direction") for w in ("none", "era5", "era5x1.5")})
                           for f in TRAIL_FRAMES}
    # the ice on each lobe's line, over the trail frames, the ERA5 wind (x1 and x1.5), sink 1 m/s, 10-25 g/m
    tr = {}
    for a0 in ("0.05", "0.5", "1"):
        for ln in ("left", "right"):
            for R in ("R10", "R20", "R40"):
                vals = [out["ib6830_trail"][f]["ice"][f"{w}_ice{a0}s"][ln][R][mw] for f in TRAIL_FRAMES
                        for w in ("era5", "era5x1.5") for mw in ("mw10", "mw25")]
                tr[f"ice{a0}s_{ln}_{R}"] = span(vals)
    out["trail_ice_on_lobe_lines_g_m2"] = tr
    dirs = [out["ib6830_trail"][f]["direction"][w] for f in TRAIL_FRAMES for w in ("era5", "era5x1.5")
            if out["ib6830_trail"][f]["direction"][w]]
    out["trail_direction_deg"] = dict(measured=span([d["measured_deg_above_right"] for d in dirs]),
                                      model_era5=span([d["model_deg_above_right"] for f in TRAIL_FRAMES for w, d in
                                                       out["ib6830_trail"][f]["direction"].items() if w == "era5" and d]),
                                      model_era5x1_5=span([d["model_deg_above_right"] for f in TRAIL_FRAMES for w, d in
                                                           out["ib6830_trail"][f]["direction"].items() if w == "era5x1.5" and d]),
                                      model_no_wind=span([d["model_deg_above_right"] for f in TRAIL_FRAMES for w, d in
                                                          out["ib6830_trail"][f]["direction"].items() if w == "none" and d]))
    out["water_path_to_halve_g_m2"] = K["water_path_to_halve_g_m2"]
    bg = K["gimbal_background_cloud"]
    out["gimbal_background"] = {ev: dict(lines=sum(1 for r in bg if r["time"].startswith(ev)),
                                         with_cloud_cc03=sum(1 for r in bg if r["time"].startswith(ev) and r["first_cc0.3"]))
                                for ev in ("E20", "E21", "P24")}
    # The video shows cloud behind the target (W-18r2). Where does the extended line (bearing 261) first meet ERA5 cloud
    # (cc >= 0.3): at the camera, before the far target, behind it, or nowhere? And what do the far lines of the
    # site-hours with cloud behind the target pass?
    far_km = P["G_hyp_E21_J200_b261_far"]["range_km"]
    cls = {}
    for r_ in bg:
        if r_["bearing"] != "b261":
            continue
        f3 = r_["first_cc0.3"]
        c_ = ("none" if f3 is None else "at_camera" if f3["range_km"] < 1 else
              "before_far_target" if f3["range_km"] < far_km else "behind_far_target")
        cls.setdefault(r_["time"][:3], {}).setdefault(c_, []).append(f"{r_['site']}_{r_['time']}")
    out["gimbal_background_class_b261"] = {ev: {c_: len(v) for c_, v in d.items()} for ev, d in cls.items()}
    behind = [f"G_time_{n.split('_', 1)[0]}_{n.split('_', 1)[1]}_far" for ev in ("E20", "E21") for n in cls.get(ev, {}).get("behind_far_target", [])]
    behind = [k for k in behind if k in P]
    out["gimbal_background_behind_far_lines"] = dict(n=len(behind), names=behind,
                                                     tau_atflir=span(t(k, "ATFLIR") for k in behind) if behind else None,
                                                     tau_mx15=span(t(k) for k in behind) if behind else None)
    out["soundings"] = {s["sounding"]: dict(paths=s["paths"], sonde=s["sonde"], era5=s.get("era5_same_place_time"),
                                            check=s["check_against_earlier_csv"]) for s in S["soundings"]}

    # --- claims of order that the text makes
    r = out["ranges"]
    for band, key in (("MX15", "mx15"), ("ATFLIR", "atflir")):
        assert r[f"gimbal_far_01Z_tau_{key}"][0] > r[f"ib6830_tau_{key}"][1], f"{band}: every Gimbal far line (01Z) passes more"
        assert r[f"gimbal_far_hours_tau_{key}"][0] > r[f"ib6830_tau_{key}"][1], f"{band}: also over the hour sweep"
        assert r[f"gimbal_far_hours_tau_{key}"][0] > r[f"ib6830_all_tau_{key}"][1], f"{band}: every reference frame too"
        assert r[f"gimbal_far_bearings_tau_{key}"][0] > r[f"ib6830_all_tau_{key}"][1], f"{band}: and every bearing"
        assert r[f"gimbal_far_bearings_tau_{key}"][0] > r[f"ib6830_tau_{key}"][1], f"{band}: also over the bearing sweep"
        assert out["glare"]["E_ratio_far_span"][band][0] > 5, f"{band}: E ratio far/IB above 5"
    gb_ = out["gimbal_background_behind_far_lines"]
    if gb_["n"]:                                                 # W-18r2: the lines with cloud behind still pass more
        assert gb_["tau_atflir"][0] > max(out["ib6830"][f]["tau_atflir"] for f in (10450, 11000, 14200, 15400, 17350, 17600)), \
            "the Gimbal far lines with cloud behind the target pass more than every IB6830 frame (ATFLIR band)"
        for key in ("atflir", "mx15"):                            # C4: against all twelve reference frames
            assert gb_["tau_" + key][0] > r["ib6830_all_tau_" + key][1], f"{key}: cloud-behind lines pass more than frame 1200"
    assert out["ib6830"][10450]["tau_atflir"] == max(out["ib6830"][f]["tau_atflir"] for f in (10450, 11000, 14200, 15400,
                                                                                             17350, 17600)), "10450 is the most"
    if "lobe_marks" in out:                                      # the "dim right lobe" is a hand-mark artifact
        for f in ("15400", "17350"):
            m_ = out["lobe_marks"][f]
            assert m_["right_mark_beyond_clipped_px"] > 0 and m_["right_mark_code"] > 30, f"{f}: right mark off the glare"
            assert min(m_["clipped_left_px"], m_["clipped_right_px"]) >= 30, f"{f}: both lobes clipped"
        for f, m_ in out["lobe_marks"].items():
            if f not in ("15400", "17350"):
                assert m_["right_mark_beyond_clipped_px"] <= 0, f"{f}: right mark inside the clipped glare"
    if "ib6830_core" in out:                                     # M5: claims of order in the text
        c = out["ib6830_core"]["stretches"]
        assert out["ib6830_core"]["height_ratio_no_trail_over_before"] < 0.6, "the clipped core about halves"
        assert c["trail_on_14740_15061"]["core_rows_mrad"] > 0.85 * c["before_14000_14739"]["core_rows_mrad"], \
            "the core is still large while the trail first attaches"
        assert c["trail_on_14740_15061"]["trail_contact_DN"] > 30 and c["after_EO_15200_15399"]["trail_contact_DN"] > 30, \
            "trail attached before and after the EO interval"
        assert abs(c["no_trail_15900_16270"]["trail_contact_DN"]) < 15, "no trail touches the glare at 15900-16270"
        assert c["no_trail_15900_16270"]["core_rows_mrad"] < c["after_EO_15200_15399"]["core_rows_mrad"], \
            "the core is smaller with no trail attached than with the heavy trail"
        assert c["late_675_17286_17477"]["trail_contact_DN"] > 30, "a second trail is attached at 17286-17477"
        assert c["late_675_17286_17477"]["core_rows_mrad"] >= c["no_trail_15900_16270"]["core_rows_mrad"], \
            "the second trail does not make the core smaller than with no trail"
    assert max(r["gimbal_far_01Z_water_mm"][1], r["gimbal_far_hours_water_mm"][1], r["gimbal_far_bearings_water_mm"][1]) \
        < r["ib6830_water_mm"][0], "every Gimbal far line holds less water than every IB6830 line"
    for site, n in out["climatology"]["n_days"].items():
        if DRAFT and n != 250:
            print(f"DRAFT: climatology {site} has {n} of 250 days", file=sys.stderr)
            out["draft"] = True
            continue
        assert n == 250, f"climatology {site}: {n} of 250 days"
    cl = out["climatology"]["lines"]
    for key in ("tau_MX15", "tau_ATFLIR"):
        g_min = min(cl[k][key]["min"] for k in cl if k.startswith("Gimbal"))
        i_max = max(cl[k][key]["max"] for k in cl if k.startswith("IB6830"))
        assert g_min > i_max, f"climatology {key}: no overlap"
    margins = {}
    for k, v in out["clouds"].items():
        if k.startswith("G_E2") or k.startswith("G_paper") or k.startswith("G_time"):
            margins.setdefault(k.split("_")[-1], []).append(v["T_target_C"] - v["T_LM_eta04_C"])
    out["contrail_margin_to_T_LM_eta04_K"] = {h: span(m) for h, m in margins.items()}
    for h, m in margins.items():
        assert min(m) > 5, f"{h}: the Gimbal target air is more than 5 K too warm for a contrail, even saturated (eta 0.4)"
    halve = [v["ice_MX15"][r] for k, v in out["water_path_to_halve_g_m2"].items() if k.startswith("IB")
             for r in ("r0.5um", "r1um", "r2um", "r3um", "r5um")]
    out["ice_to_halve_IB6830_MX15_r0.5_5um_g_m2"] = span(halve)
    for f, t_ in out["ib6830_trail"].items():          # the left trail crosses the line to the right lobe, not the reverse
        for case, v in t_["ice"].items():
            if not case.startswith("none"):
                for R in ("R10", "R20", "R40"):
                    assert v["right"][R]["mw25"] >= v["left"][R]["mw25"] - 1e-9, f"{f} {case} {R}: right line gets more ice"
    assert tr["ice0.05s_right_R20"][1] > out["ice_to_halve_IB6830_MX15_r0.5_5um_g_m2"][0], \
        "a young trail can put enough ice on a lobe's line to halve its signal (the 0.49 g/m2 bound is withdrawn)"
    for k, v in out["plume"].items():
        assert v["plume"] > v["gray"], k
    write_json("summary.json", out)
    print(json.dumps({k: out[k] for k in ("ranges", "wettest_hour_line", "elevation_test", "sensitivity_gimbal_far_E21",
                                         "sensitivity_ib6830_f11000", "absorbers", "contrail_margin_to_T_LM_eta04_K",
                                         "trail_ice_on_lobe_lines_g_m2", "trail_direction_deg")}, indent=1, default=lambda v: round(v, 4)))


if __name__ == "__main__":
    main()
