#!/usr/bin/env python3
"""Fill the tables of a Markdown text from results/summary.json.

    python3 work/attenuation/scripts/tables.py NOTES.md [README.md ...]

Each table sits between a start marker and an end marker on their own lines:

    <!-- table:ib_frames -->
    (the script writes the table here)
    <!-- /table -->

The script replaces the text between the markers and leaves the rest of the file as it is. It stops on a marker name
that it does not know. Numbers in the prose are typed by hand: check them with the probe ReportNumberAudit.py, which
leaves out the text between these markers.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import RESULTS  # noqa: E402

S = json.load(open(os.path.join(RESULTS, "summary.json")))
EVENING = {"E20": "20 Jan", "E21": "21 Jan"}
SITES = ("J100", "J200", "J300", "C150")


def f(x, d=3):
    return "-" if x is None else f"{x:.{d}f}"


def rng(a, d=3):
    return f"{a[0]:.{d}f}-{a[1]:.{d}f}"


def table(head, rows, align=None):
    align = align or ["---"] + ["---:"] * (len(head) - 1)
    out = ["| " + " | ".join(head) + " |", "|" + "|".join(align) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def t_water_check():
    """Compare the three single profiles with the full frame 11000 path."""
    station = S["soundings"]["CIM00085586_2014-11-11_12Z.csv"]["paths"]
    frame = S["ib6830"]["11000"]
    utc = frame["utc"].split("T")[1][:8]
    rows = [[label, f(station[key + "_f11000"]["water_mm"], 1)] for label, key in (
        ("Santo Domingo sounding, 12 UTC", "sonde"),
        ("ERA5 at Santo Domingo, 12 UTC", "era5_station_12Z"),
        ("ERA5 at Santo Domingo, 15 UTC", "era5_station_15Z"))]
    rows.append([f"ERA5 along the path, {utc} UTC", f(frame["water_mm"], 1)])
    return table(["IB6830 frame 11000, November 11, 2014", "Water vapor (mm)"], rows, ["---", "---:"])


def t_ib_frames():
    rows = []
    for fr in ("1200", "8500", "10450", "11000", "14200", "15400", "17350", "17600"):
        v = S["ib6830"][fr]
        c = S["clouds"][f"IB6830_f{fr}"]
        rows.append([fr, v["local_time"], f(v["range_km"], 1), f"{v['target_h_m']:.0f}", f(v["water_mm"], 1), f(v["tau_mx15"]),
                     f(v["tau_atflir"]), f(c["cc_max"], 3), f(c["p_clear_10km"], 3)])
    return table(["Frame", "Local time", "Range (km)", "Target height (m)", "Water (mm)", "MX-15 3-5 um", "ATFLIR 3.7-5 um",
                  "Largest cloud fraction", "Chance of a clear line"], rows)


def t_gimbal_01z():
    rows = []
    for ev in ("E20", "E21"):
        for site in SITES:
            cells = []
            for h in ("near", "middle", "far"):
                v = S["gimbal"][f"{ev}_{site}_b261_{h}"]
                cells.append(f"{v['water_mm']:.1f} / {v['tau_atflir']:.3f}")
            far = S["gimbal"][f"{ev}_{site}_b261_far"]
            c1, c2 = S["clouds"][f"G_{ev}_{site}_b261_far"], S["clouds"][f"G_{ev}_{site}_b322_far"]
            rows.append([EVENING[ev], site] + cells + [f(far["tau_mx15"]), f"{c1['p_clear_10km']:.2f} / {c2['p_clear_10km']:.2f}"])
    return table(["Evening", "Site", "Near, 6 NM: water mm / ATFLIR", "Middle, 19 NM", "Far, 32 NM", "Far, MX-15",
                  "Far: chance of a clear line, bearing 261 / 322"], rows, ["---", "---"] + ["---:"] * 5)


def t_sweeps():
    rows = [[g, v["lines"], rng(v["water_mm"], 1), rng(v["tau_mx15"]), rng(v["tau_atflir"])] for g, v in S["sweeps"].items()]
    return table(["Lines (clear sky)", "Number", "Water (mm)", "MX-15", "ATFLIR"], rows)


def t_ratios():
    rows = []
    for k, v in S["glare"]["ratios"].items():
        gk, fr = k.split("/")
        if not gk.startswith("E21_J200_b261_far") and not gk.startswith("E20_J200_b261_far"):
            continue
        for band in ("MX15", "ATFLIR"):
            b = v[band]
            sf = b["size_factor"]
            rows.append([f"{EVENING[gk[:3]]} far / IB6830 {fr[1:]}", band, f(b["E_ratio"], 1), f(v["range_part"], 2),
                         f(b["air_part"], 2), f(sf["n1.5"], 1), f(sf["n2.0"], 1), f(sf["n3.0"], 1)])
    return table(["Pair (site J200, bearing 261)", "Band", "E/I ratio", "From range", "From air", "Size factor, n = 1.5",
                  "n = 2", "n = 3"], rows, ["---", "---"] + ["---:"] * 6)


def t_sac():
    rows = []
    for fr in ("10450", "11000", "14200", "15400", "17350", "17600"):
        c = S["clouds"][f"IB6830_f{fr}"]
        need = c["rh_water_needed_eta04"]
        rows.append([fr, S["ib6830"][fr]["local_time"], f(c["T_target_C"], 1), f(c["rh_water_target"], 2), f(c["rh_ice_target"], 2),
                     f"{c['T_target_C'] - c['T_LM_eta03_C']:.1f} / {c['T_target_C'] - c['T_LM_eta04_C']:.1f}",
                     f"{c['margin_T_LC_eta03_K']:.1f} / {c['margin_T_LC_eta04_K']:.1f}",
                     "none: too warm" if need is None else f"{need:.2f} (RHi {c['rh_ice_needed_eta04']:.2f})"])
    return table(["Frame", "Local time", "T (C)", "RHw", "RHi", "Warmer than T_LM, eta 0.3 / 0.4 (K)",
                  "Warmer than T_LC, eta 0.3 / 0.4 (K)", "RHw that a contrail needs, eta 0.4"], rows,
                 ["---", "---"] + ["---:"] * 6)


def t_trail():
    rows = []
    pairs = {"left": ("left_outer", "left_inner"), "right": ("right_inner", "right_outer")}
    for fr, v in S["ib6830_trail"].items():
        def ice(case, lobe, R="Rdil"):                 # the two engines of the lobe, outer first, each over 10-25 g/m
            cells = []
            for e in sorted(pairs[lobe], key=lambda e: 0 if "outer" in e else 1):
                vals = [v["ice"][case][e][R][mw] for mw in ("mw10", "mw25")]
                cells.append("0" if max(vals) == 0 else f"{min(vals):.2f}-{max(vals):.2f}")
            return " / ".join(cells)
        d = v["direction"]["era5"]
        rows.append([fr, f"{v['wind_from_deg']:.0f} deg, {v['wind_m_s']:.1f} m/s", f"{v['aspect_ground_deg']:.1f} / {v['aspect_air_deg']:.1f}",
                     ice("era5_ice0.05s", "left"), ice("era5_ice0.05s", "right"), ice("era5_ice0.5s", "left"),
                     ice("era5_ice0.5s", "right"), ice("era5_ice1s", "right"),
                     "-" if not d else f"{d['measured_deg_above_right']:.1f} / {d['model_deg_above_right']:.1f}"])
    return table(["Frame", "ERA5 wind at the aircraft (from)", "Aspect from tail-on, ground / air (deg)",
                  "Ice on the lines to the left-lobe engines (outer / inner), ice from 0.05 s (g/m2)",
                  "Right-lobe engines (outer / inner), from 0.05 s", "Left-lobe engines, from 0.5 s",
                  "Right-lobe engines, from 0.5 s", "Right-lobe engines, from 1 s",
                  "Trail direction above image-right, measured / model (deg)"],
                 rows, ["---", "---"] + ["---:"] * 7)


def t_lobe_signal():
    ls = S["trail_lobe_signal_fraction"]
    rows = []
    for a0 in ("0.05", "0.5", "1"):
        for lobe in ("left", "right"):
            rows.append([f"{a0} s", lobe] + [f"{ls[f'ice{a0}s_{lobe}_{R}'][0]:.2f}" for R in ("R2", "R5", "R10", "R20", "R40", "Rdil")])
    return table(["Ice from", "Lobe", "R 2 m", "R 5 m", "R 10 m", "R 20 m", "R 40 m", "Dilution law"], rows,
                 ["---", "---"] + ["---:"] * 6)


def t_engines():
    e = S.get("ib6830_engines")
    if not e:
        return "(no results/ib6830_sources.json: run scripts/ib6830_sources.py with the IB6830 video)"
    rows = []
    for f, d in e["frames"].items():
        for kind in ("moffat", "gaussian"):
            g = lambda k, p=1: f"{d[f'{kind}_{k}']:.{p}f} +- {d[f'{kind}_{k}_sd']:.{p}f}"
            rows.append([f if kind == "moffat" else "", str(d["focal_mm"]) if kind == "moffat" else "", kind,
                         f"{d[f'{kind}_data_width_m']:.1f} x {d[f'{kind}_data_height_m']:.1f}",
                         f"{d[f'{kind}_model_width_m']:.1f} x {d[f'{kind}_model_height_m']:.1f}",
                         f"{d[f'{kind}_one_source_width_m']:.1f} x {d[f'{kind}_one_source_height_m']:.1f}",
                         f"{d[f'{kind}_all_at_one_place_width_m']:.1f} x {d[f'{kind}_all_at_one_place_height_m']:.1f}",
                         g("all_at_one_place_long_over_wingspan", 2), g("chi2_per_pixel", 1), g("roll_deg", 1)])
    return table(["Frame", "Focal (mm)", "Kernel", "Glare box at half height (m)", "Model box (m)",
                  "One engine (m)", "Four engines at one place (m)", "Four at one place, long side (wingspans)",
                  "chi2 per pixel", "Roll of the layout (deg)"], rows, ["---", "---", "---"] + ["---:"] * 7)


def t_halve():
    h = S["water_path_to_halve_g_m2"]
    radii = list(h["IB6830_f11000"]["ice_MX15"].keys())
    rows = []
    for k in ("IB6830_f11000", "IB6830_f17350"):
        for b in ("ice_MX15", "ice_ATFLIR"):
            rows.append([k.replace("IB6830_f", "IB6830 frame "), b.replace("ice_", "")] + [f(h[k][b][r], 2) for r in radii])
    return table(["Line", "Band"] + [r.replace("r", "").replace("um", " um") for r in radii], rows,
                 ["---", "---"] + ["---:"] * len(radii))


def t_sizes():
    g = S["glare"]
    rows = []
    for fr in ("1200", "8500", "10450", "11000", "14200", "15400", "17350", "17600"):
        v = g["ib6830_sizes"][fr]
        rows.append([f"IB6830 {fr}", v["focal_mm"], f(v["d_eq_mrad"]), f(v["long_mrad"]), f(v["long_m"], 1),
                     f(v["long_over_wingspan"], 2) + " A340-600"])
    gg = g["gimbal_glare"]
    for pol in ("white-hot", "black-hot"):
        L = gg[f"{pol}_L50_feret"]                 # the Gimbal glare is tilted: the largest caliper length (Z-13r2)
        lo, mid, hi = L["fov0.26"]["far"], L["fov0.35"]["far"], L["fov0.4"]["far"]
        rows.append([f"Gimbal {pol}, far (32 NM)", "-", f(gg[f"{pol}_L50_d_eq"]["fov0.35"]["far"]["mrad"]), f(mid["mrad"]),
                     f"{mid['length_m']:.1f} ({lo['length_m']:.1f}-{hi['length_m']:.1f})",
                     f"{mid['over_FA18EF']:.2f} ({lo['over_FA18EF']:.2f}-{hi['over_FA18EF']:.2f}) F/A-18E/F"])
    return table(["Glare at half height", "Focal length (mm)", "Area-equivalent diameter (mrad)",
                  "Length (mrad): IB6830 box, Gimbal Feret", "Length at the target (m)", "Length / wingspan"], rows,
                 ["---"] + ["---:"] * 5)


def t_climatology():
    lines = S["climatology"]["lines"]
    rows = []
    for k in ("IB6830_f11000", "IB6830_f17350", "Gimbal_far_b261", "Gimbal_far_b322"):
        v = lines[k]
        ev = "; ".join(f"{d[:10]} {d[11:13]} UTC: {e['tau_ATFLIR']:.3f} (percentile {e['tau_ATFLIR_percentile']:.0f})"
                       for d, e in v["events"].items())
        rows.append([k.replace("_", " "), v["n"], f"{v['water_mm']['median']:.1f} ({v['water_mm']['p10']:.1f}-{v['water_mm']['p90']:.1f})",
                     rng([v["tau_MX15"]["min"], v["tau_MX15"]["max"]]), rng([v["tau_ATFLIR"]["min"], v["tau_ATFLIR"]["max"]]), ev])
    return table(["Line", "Days", "Water, median (10th-90th percentile), mm", "MX-15, lowest-highest", "ATFLIR, lowest-highest",
                  "Event days, ATFLIR"], rows, ["---"] + ["---:"] * 4 + ["---"])


def t_swap():
    names = {"swap_IBf11000_in_IB_camera": ("IB6830 frame 11000", "IB6830 camera column"),
             "swap_IBf11000_in_IB_inland": ("IB6830 frame 11000", "IB6830 inland column"),
             "swap_IBf11000_in_G_E20_J200": ("IB6830 frame 11000", "Gimbal J200, 20 Jan evening"),
             "swap_IBf11000_in_G_E21_J200": ("IB6830 frame 11000", "Gimbal J200, 21 Jan evening"),
             "swap_GE21far_in_G_E21_J200": ("Gimbal far, 21 Jan", "its own column (J200)"),
             "swap_GE21far_in_IB_camera": ("Gimbal far, 21 Jan", "IB6830 camera column"),
             "swap_GE21far_in_IB_inland": ("Gimbal far, 21 Jan", "IB6830 inland column")}
    rows = [[a, b, f(S["swap"][k]["water_mm"], 1), f(S["swap"][k]["tau_mx15"]), f(S["swap"][k]["tau_atflir"])]
            for k, (a, b) in names.items()]
    return table(["Line", "One column along the whole line", "Water (mm)", "MX-15", "ATFLIR"], rows, ["---", "---", "---:", "---:", "---:"])


def t_sensitivity():
    a, b = S["sensitivity_gimbal_far_E21"], S["sensitivity_ib6830_f11000"]
    label = {"base": "As computed", "continuum_x0.5": "Water continuum x 0.5", "continuum_x2": "Water continuum x 2",
             "fixed_cut5": "CO2, N2O, CH4, CO wings cut at 5 cm-1", "no_n2_cia": "No N2 band",
             "refraction_k0.13": "Refraction, k = 0.13"}
    rows = [[label[k], f(a[k]), f(b[k])] for k in label if k in a and k in b]
    return table(["Change (MX-15 band, 750 K)", "Gimbal far, 21 Jan, J200", "IB6830 frame 11000"], rows)


def t_absorbers():
    rows = []
    for k, v in S["absorbers"].items():
        name = k.replace("IB6830_ref_f", "IB6830 frame ")
        if k.startswith("G_hyp_"):
            ev, site = k.split("_")[2:4]
            name = f"Gimbal far, {EVENING[ev]}, {site}"
        rows.append([name,
                     f(v["total"]), f(v["water_only"]), f(v["no_water"]), f(v["n2_cia_only"]), f(v["fixed_lines_only"]),
                     f(v["signal_factor_without_water"], 2)])
    return table(["Line (MX-15, 750 K)", "All", "Water only", "All but water", "N2 band only", "Other gases' lines only",
                  "Signal factor if no water"], rows)


TABLES = {n[2:]: fn for n, fn in globals().items() if n.startswith("t_") and callable(fn)}
START = re.compile(r"^<!-- table:(\w+) -->$")


def fill(path):
    lines = open(path, encoding="utf-8").read().splitlines()
    out, i, n = [], 0, 0
    while i < len(lines):
        m = START.match(lines[i].strip())
        out.append(lines[i])
        if m:
            name = m.group(1)
            if name not in TABLES:
                raise SystemExit(f"{path}: unknown table {name}; known: {', '.join(sorted(TABLES))}")
            j = i + 1
            while j < len(lines) and lines[j].strip() != "<!-- /table -->":
                j += 1
            if j == len(lines):
                raise SystemExit(f"{path}: table {name} has no end marker")
            out += TABLES[name]().splitlines()
            out.append(lines[j])
            i = j + 1
            n += 1
            continue
        i += 1
    open(path, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print(f"{path}: {n} tables filled{' (DRAFT: climatology incomplete)' if S.get('draft') else ''}")


if __name__ == "__main__":
    for p in sys.argv[1:]:
        fill(p)
