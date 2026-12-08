#!/usr/bin/env python3
"""Figures of the attenuation work, from the result files only (no new computation).

Run from the case root after the other scripts:  python3 work/attenuation/scripts/figures.py
Writes figures/Fig1_Paths.png ... Fig7_Trail.png. Colors: Gimbal evening of 21 Jan blue, evening of 20 Jan
aqua, IB6830 orange (one hue per entity in every figure; checked with the dataviz palette validator).
"""
import json
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import FIGURES, RESULTS  # noqa: E402

BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"
plt.rcParams.update({"font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False,
                     "font.family": "DejaVu Sans"})


def load(name):
    return json.load(open(os.path.join(RESULTS, name)))


def save(fig, name):
    os.makedirs(FIGURES, exist_ok=True)
    fig.savefig(os.path.join(FIGURES, name), dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("wrote", name)


def label_end(ax, x, y, text, color=INK, dx=0, dy=0, ha="left"):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords="offset points", color=color, fontsize=8.5, ha=ha, va="center")


def fig_paths(P, prof):
    fig, (a, b) = plt.subplots(1, 2, figsize=(11, 4.2), gridspec_kw=dict(width_ratios=[1.6, 1]))
    sets = [("IB6830_ref_f11000", ORANGE, "IB6830 frame 11000"), ("IB6830_ref_f17350", ORANGE, "IB6830 frame 17350"),
            ("G_hyp_E21_J200_b261_far", BLUE, "Gimbal far (32 NM)"), ("G_hyp_E21_J200_b261_middle", BLUE, "middle (19 NM)"),
            ("G_hyp_E21_J200_b261_near", BLUE, "near (6 NM)")]
    for k, c, lab in sets:
        s, h, rv, cw = prof[k][0], prof[k][1], prof[k][2], prof[k][3]
        ls = "-" if "17350" not in k else "--"
        a.plot(s / 1e3, h / 1e3, color=c, lw=2, ls=ls)
        label_end(a, s[-1] / 1e3, h[-1] / 1e3, f"{lab}\n{P[k]['water_mm']:.0f} mm water", c if False else INK, dx=4)
        b.plot(cw, s / 1e3, color=c, lw=2, ls=ls)
        label_end(b, cw[-1], s[-1] / 1e3, f"{cw[-1]:.0f} mm", INK, dx=4)
    a.set_xlabel("distance from the camera along the line of sight (km)")
    a.set_ylabel("height above sea level (km)")
    a.set_title("Lines of sight (curved Earth, WGS84)", loc="left", fontsize=11, color=INK)
    a.set_xlim(0, 215)
    a.set_ylim(0, 10)
    b.set_xlabel("cumulative water vapor (mm)")
    b.set_ylabel("distance from the camera (km)")
    b.set_title("Water vapor along each line", loc="left", fontsize=11, color=INK)
    b.set_xlim(0, 130)
    from matplotlib.lines import Line2D
    a.legend(handles=[Line2D([], [], color=ORANGE, lw=2, label="IB6830, 11 Nov 2014 (MX-15, camera 1.4 km)"),
                      Line2D([], [], color=BLUE, lw=2, label="Gimbal, evening of 21 Jan 2015 (ATFLIR, camera 7.8 km)")],
             loc="lower right", fontsize=8.5)
    fig.text(0.01, -0.04, "ERA5 3-D fields at the event times; Gimbal site J200 (30.3 N, 78.1 W), bearing 261 deg, "
             "elevation -2.01 deg. Evening of 20 Jan: see Table 2.", color=INK2, fontsize=8)
    save(fig, "Fig1_Paths.png")


def fig_transmission_range(P):
    fig, ax = plt.subplots(figsize=(8.5, 4.6))
    band = "ATFLIR_3.7-5um_750K"
    for ev, c, lab in (("E21", BLUE, "Gimbal, 21 Jan"), ("E20", AQUA, "Gimbal, 20 Jan")):
        for grp, ls in (("G_sweep_el", "-"), ("G_sweep_level", ":")):
            rows = sorted((r for r in P.values() if r["group"] == grp and r.get("evening") == ev), key=lambda r: r["range_km"])
            x = [r["range_km"] for r in rows]
            y = [r["bands"][band]["total"] for r in rows]
            ax.plot(x, y, color=c, lw=2, ls=ls)
            if grp == "G_sweep_el":
                label_end(ax, x[-1], y[-1], f"{lab}, el -2.0 deg", INK, dx=4, dy=-6 if ev == "E20" else 6)
            else:
                label_end(ax, x[-1], y[-1], f"{lab}, level", INK2, dx=4, dy=7 if ev == "E20" else -6)
    ib = sorted((r for r in P.values() if r["group"] in ("IB6830_series",)), key=lambda r: r["range_km"])
    ax.plot([r["range_km"] for r in ib], [r["bands"][band]["total"] for r in ib], "o", color=ORANGE, ms=4,
            mec="white", mew=0.6)
    label_end(ax, ib[0]["range_km"], ib[0]["bands"][band]["total"], "IB6830, every 150th frame", INK, dy=-12)
    for hyp, nm in (("near", 6), ("middle", 19), ("far", 32)):
        r = P[f"G_hyp_E21_J200_b261_{hyp}"]
        ax.axvline(r["range_km"], color=INK2, lw=0.8, ls="--")
        ax.text(r["range_km"], 0.93, f" {hyp}\n {nm} NM", color=INK2, fontsize=8, va="top")
    ax.set_xlim(0, 260)
    ax.set_ylim(0, 1)
    ax.set_xlabel("slant range (km)")
    ax.set_ylabel("band transmission, 3.7-5 um, 750 K gray source")
    ax.set_title("Clear-sky transmission against range, in one band (ATFLIR 3.7-5 um)", loc="left", fontsize=11, color=INK)
    fig.text(0.01, -0.03, "Gimbal: site J200, bearing 261 deg, 01 UTC. IB6830: the real lines of the video. HITRAN 2020 lines, "
             "MT_CKD 4.3 water continuum, HITRAN N2 CIA, ERA5. No cloud, no aerosol. The MX-15 band (3-5 um) gives 0.03-0.08 more.",
             color=INK2, fontsize=8)
    save(fig, "Fig2_TransmissionRange.png")


def fig_spectra(S):
    nu = S["nu"]
    um = 1e4 / nu
    fig, axs = plt.subplots(2, 1, figsize=(9, 5.4), sharex=True)
    for ax, k, c, lab in ((axs[0], "IB6830_ref_f11000", ORANGE, "IB6830 frame 11000 (125 km, 77 mm)"),
                          (axs[1], "G_hyp_E21_J200_b261_far", BLUE, "Gimbal far, 21 Jan (59 km, 12 mm)")):
        ax.plot(um, S[k], color=c, lw=0.9)
        ax.plot(um, S[k + "__h2o_lines"] * S[k + "__h2o_continuum"], color=INK2, lw=0.7, alpha=0.8)
        ax.set_ylim(0, 1)
        ax.set_ylabel("transmission")
        ax.set_title(f"{lab}; gray: water vapor alone", loc="left", fontsize=9.5, color=INK)
        ax.axvspan(4.17, 4.45, color=GRID, zorder=0)
        ax.axvspan(3.9, 4.17, color="#f2f2f2", zorder=0)
    axs[0].text(4.31, 0.5, "CO2", ha="center", color=INK2, fontsize=8)
    axs[0].text(4.03, 0.93, "N2 band", ha="center", color=INK2, fontsize=8)
    axs[1].set_xlabel("wavelength (um), 1 cm-1 means")
    axs[1].set_xlim(3.0, 5.0)
    fig.suptitle("Spectra: water vapor shapes 3-3.9 um and 4.5-5 um; N2 and CO2 close 3.9-4.45 um in both", x=0.06, ha="left",
                 fontsize=11, color=INK)
    save(fig, "Fig3_Spectra.png")


def fig_irradiance(G):
    fig, ax = plt.subplots(figsize=(8.5, 4.8))
    band = "ATFLIR_750K"
    R = np.linspace(5, 200, 300)
    for tau in (1.0, 0.5, 0.25):
        ax.plot(R, tau / R ** 2, color=GRID if tau != 1 else "#cccccc", lw=1.2, zorder=0)
        label_end(ax, R[-1], tau / R[-1] ** 2, f"tau = {tau}", INK2, dx=3)
    ib = {f: v for f, v in G["ib6830"].items() if int(f) >= 8500}
    x = [v["range_km"] for v in ib.values()]
    y = [v["bands"][band]["E_per_I"] for v in ib.values()]
    ax.plot(x, y, "o", color=ORANGE, ms=6, mec="white", mew=0.8)
    label_end(ax, x[0], y[0], "IB6830 frames 8500-17600", INK, dx=-8, ha="right")
    for ev, c, ms in (("E20", AQUA, 10), ("E21", BLUE, 6)):
        for h in ("near", "middle", "far"):
            v = G["gimbal"][f"{ev}_J200_b261_{h}"]
            ax.plot(v["range_km"], v["bands"][band]["E_per_I"], "s", color=c, ms=ms, mec="white", mew=0.8)
            if ev == "E21":
                label_end(ax, v["range_km"], v["bands"][band]["E_per_I"], f"Gimbal {h}", INK, dx=7)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(8, 260)
    ax.set_xlabel("slant range (km)")
    ax.set_ylabel("irradiance per unit intensity, tau / R^2 (km^-2)")
    ax.set_title("Range sets most of the received signal; the air adds a factor of 2.5 to 3.3", loc="left", fontsize=11, color=INK)
    r = G["ratios"]
    fig.text(0.01, -0.05, f"One band (ATFLIR 3.7-5 um, 750 K) for both videos. Gimbal far (21 Jan) against IB6830: "
             f"{r['E21_J200_b261_far/f11000']['ATFLIR']['E_ratio']:.1f} x frame 11000, "
             f"{r['E21_J200_b261_far/f17350']['ATFLIR']['E_ratio']:.1f} x frame 17350. Squares: Gimbal (blue 21 Jan, larger aqua "
             "20 Jan). Clear sky; source intensity, aperture and display not included.", color=INK2, fontsize=8)
    save(fig, "Fig4_Irradiance.png")


def fig_glare(G):
    fig, (a, b) = plt.subplots(1, 2, figsize=(12.5, 4.6), gridspec_kw=dict(wspace=0.32))
    ib = G["ib6830"]
    band = "MX15_750K"
    for focal, mk in ((675, "o"), (1012, "D")):
        fr = [f for f, v in ib.items() if v["focal_mm"] == focal]
        x = [ib[f]["bands"][band]["E_per_I"] for f in fr]
        y = [ib[f]["d_eq_mrad"] for f in fr]
        a.plot(x, y, mk, color=ORANGE, ms=6, mec="white", mew=0.8, label=f"IB6830, {focal} mm")
        for f, xx, yy in zip(fr, x, y):
            note = " (trail)" if "trail" in ib[f]["visual"].lower() else (" (oblique)" if f == "1408" else
                                                                         (" (off-axis)" if f == "8500" else ""))
            label_end(a, xx, yy, f"{f}{note}", INK2, dx=5, dy=-7 if f == "11000" else (5 if f == "10850" else 0))
    x0, y0 = ib["14200"]["bands"][band]["E_per_I"], ib["14200"]["d_eq_mrad"]
    xx = np.array([4.5e-6, 5e-5])
    n_ref = G["exponent"]["n_clean_pair_d_eq"]
    for n, ls in ((n_ref, "--"), (1.0, ":"), (3.0, ":")):
        a.plot(xx, y0 * (xx / x0) ** (1 / n), color=INK2, lw=1, ls=ls)
    a.set_xscale("log")
    a.set_yscale("log")
    a.set_xlabel("tau / R^2 (km^-2), MX-15 band")
    a.set_ylabel("glare: area-equivalent diameter at half height (mrad)")
    a.set_title("IB6830: size ~ E^(1/n); one clean pair sets n = %.2f" % n_ref, loc="left", fontsize=11, color=INK)
    a.legend(loc="upper left", fontsize=8.5)
    # b: the same measure for both videos: the long side of the half-height box, as a length at the target
    spans = G["wingspans_m"]
    for f, v in ib.items():
        if v["focal_mm"] == 135:
            continue
        b.plot(v["range_km"], v["long_m"], "o", color=ORANGE, ms=5, mec="white", mew=0.6)
    label_end(b, ib["17600"]["range_km"], ib["17600"]["long_m"], "IB6830, 675 and 1012 mm", INK, dx=6)
    gg = G["gimbal_glare"]
    rr = [G["gimbal"][f"E21_J200_b261_{h}"]["range_km"] for h in ("near", "middle", "far")]
    for key, fc, dx in (("black-hot_L50_bbox_long", BLUE, 2.0), ("white-hot_L50_bbox_long", "white", -2.0)):
        mid = [gg[key]["fov0.35"][h]["length_m"] for h in ("near", "middle", "far")]
        lo = [gg[key]["fov0.26"][h]["length_m"] for h in ("near", "middle", "far")]
        hi = [gg[key]["fov0.4"][h]["length_m"] for h in ("near", "middle", "far")]
        b.errorbar(np.array(rr) + dx, mid, yerr=[np.subtract(mid, lo), np.subtract(hi, mid)], fmt="s", color=BLUE, mfc=fc,
                   ms=6, mew=1.2, capsize=2, lw=1)
    label_end(b, rr[-1], gg["black-hot_L50_bbox_long"]["fov0.35"]["far"]["length_m"],
              "Gimbal glare at the near, middle\nand far range (filled black-hot,\nopen white-hot; bars: field of\nview 0.26-0.40 deg)",
              INK, dx=10, dy=16)
    for name, c in (("A340-600", ORANGE), ("B737-800", INK2), ("F/A-18E/F", BLUE)):
        b.axhline(spans[name], color=c, lw=0.9, ls=":")
        right = name == "F/A-18E/F"
        b.text(198 if right else 2, spans[name], f"{name} wingspan {spans[name]:.0f} m ", color=INK2, fontsize=8, va="bottom",
               ha="right" if right else "left")
    b.set_xlim(0, 200)
    b.set_ylim(0, 110)
    b.set_xlabel("slant range (km)")
    b.set_ylabel("long side of the half-height box, at the target (m)")
    b.set_title("One measure for both: angle x range", loc="left", fontsize=11, color=INK)
    pm1 = G["exponent"]["pairs"]["f10450/f14200 (675/675 mm)"]["n_d_eq_pm1px"]
    fig.text(0.01, -0.08, f"a: dashed n = {n_ref:.2f} through the clean pair 10450 and 14200; dotted n = 1 (steeper) and n = 3. "
             f"n is an assumption, not a measurement: +-1 px on the clean pair gives n = {pm1[0]:.1f}-{pm1[1]:.1f}, and the other "
             "675 mm frames miss the dashed line by -29 % to +35 %.\n"
             "b: display sizes through each camera's own chain and display level; the two cameras differ, so panel b compares "
             "geometry, not optics. Gimbal frames: Navy release, 428 x 428 px.", color=INK2, fontsize=8)
    save(fig, "Fig5_Glare.png")


def fig_climatology(C):
    fig, ax = plt.subplots(figsize=(8.5, 4.4))
    lc = C["los_climatology"]
    key = "tau_ATFLIR"
    rows = [("IB6830_f11000", ORANGE, "IB6830 frame 11000\n(Nov, 17 UTC)"), ("IB6830_f17350", ORANGE, "IB6830 frame 17350\n(Nov, 17 UTC)"),
            ("Gimbal_far_b261", BLUE, "Gimbal far, bearing 261\n(Jan, 01 UTC)"), ("Gimbal_far_b322", BLUE, "Gimbal far, bearing 322\n(Jan, 01 UTC)")]
    rng = np.random.default_rng(1)
    for i, (k, c, lab) in enumerate(rows):
        t = np.array([d[key] for d in lc[k]["days"]])
        ax.plot(t, i + rng.uniform(-0.18, 0.18, t.size), "o", color=c, ms=3.5, alpha=0.55, mec="none")
        for ev, e in lc[k]["events"].items():
            ax.plot(e[key], i, "D", color=INK, ms=7, mec="white", mew=1)
            off = {"21": (-14, 16), "22": (12, 16), "25": (14, -16)}.get(ev[8:10], (0, 16))
            ax.annotate(f"{ev[:10]}" if ev[5:7] == "11" else f"{int(ev[8:10]) - 1} Jan eve." if ev[8:10] != "25" else "24 Jan eve.",
                        (e[key], i), xytext=off, textcoords="offset points", ha="center", fontsize=7.5, color=INK)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[2] for r in rows])
    ax.set_xlim(0, 0.6)
    ax.set_xlabel("band transmission, ATFLIR 3.7-5 um, 750 K, clear sky, with that day's 3-D air along the line")
    n = C["los_climatology"]["n_days"]
    ax.set_title(f"Days 1, 4, ..., 28 of 2000-2024 (n = {n['gimbal']} January, {n['ib6830']} November)", loc="left",
                 fontsize=11, color=INK)
    fig.text(0.01, -0.05, "ERA5 in small 3-D boxes around the lines; the same code as the event lines. Black diamonds: event "
             "days (24 Jan evening: the paper's date, a sensitivity case).", color=INK2, fontsize=8)
    save(fig, "Fig6_Climatology.png")


def fig_trail(K):
    """Left: the ice path that halves the signal, by effective radius. Right: the ice that the four engine trails can put
    on the lines of each lobe's two engines, by the age from which the trail holds ice (its own axis: the bars do not
    belong to the radius axis)."""
    fig, (ax, bx) = plt.subplots(1, 2, figsize=(10, 4.6), sharey=True, gridspec_kw=dict(width_ratios=[1.5, 1], wspace=0.06))
    h = K["water_path_to_halve_g_m2"]["IB6830_f17350"]["ice_MX15"]
    r = np.array([float(k[1:-2]) for k in h])
    v = np.array(list(h.values()))
    ax.plot(r, v, "-o", color=INK, lw=1.8, ms=4)
    ax.annotate("ice path on the line that\nhalves the signal (Mie)", (r[-3], v[-3]), xytext=(-10, 26),
                textcoords="offset points", color=INK, fontsize=8.5, ha="right", va="bottom")
    ax.axvspan(0.5, 5, color=GRID, zorder=0)
    ax.text(1.6, 45, "crystals of a trail\nseconds old", color=INK2, fontsize=8, ha="center", va="top")
    floor = 0.03
    ax.set_ylim(floor * 0.6, 60)
    ax.set_xlim(0.4, 80)
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlabel("effective radius of the ice crystals (um)")
    ax.set_ylabel("ice water path along the line (g/m2)")
    geo = {g["frame"]: g for g in K["ib6830_contrail_geometry"]}
    frames = (14200, 15400, 15800, 17350, 17600)
    pairs = {"left": ("left_outer", "left_inner"), "right": ("right_inner", "right_outer")}
    radii = ("R2", "R5", "R10", "R20", "R40")
    for j, a0 in enumerate(("0.05", "0.5", "1")):
        for k, (lobe, c) in enumerate((("left", INK2), ("right", ORANGE))):
            cases = [geo[f]["cases"][f"{w}_sink1_ice{a0}s"] for f in frames for w in ("era5", "era5x1.5")]
            fixed = [cs[f"line_{e}"]["ice_g_m2"][R][mw] for cs in cases for e in pairs[lobe] for R in radii
                     for mw in ("mw10", "mw25")]
            dil = [cs[f"line_{e}"]["ice_g_m2"]["Rdil"][mw] for cs in cases for e in pairs[lobe] for mw in ("mw10", "mw25")]
            x = j + (k - 0.5) * 0.28
            lo, hi = max(min(fixed), floor), max(max(fixed), floor)
            bx.plot([x, x], [lo, hi], color=c, lw=7, solid_capstyle="butt")
            d_lo, d_hi = max(min(dil), floor), max(max(dil), floor)
            bx.plot([x, x], [d_lo, d_hi], color=INK, lw=1.6)
            bx.plot([x], [d_hi], "_", color=INK, ms=10, mew=1.6)
    bx.set_xticks([0, 1, 2], ["0.05 s", "0.5 s", "1 s"])
    bx.set_xlim(-0.6, 2.6)
    bx.set_xlabel("age from which the trail holds ice")
    bx.text(1.22, 40, "left-lobe engines", color=INK2, fontsize=9)
    bx.text(1.22, 25, "right-lobe engines", color=ORANGE, fontsize=9)
    bx.text(1.22, 16, "black: plume size by\nthe dilution law", color=INK, fontsize=8, va="top")
    ax.set_title("IB6830: the ice that halves the signal, and the ice that the four engine trails can put on the lines",
                 loc="left", fontsize=11, color=INK)
    fig.text(0.01, -0.07, "Right: frames 14200-17600, ERA5 wind x1 and x1.5, sink 1 m/s, a quarter of 10-25 g of water per "
             "meter for each engine. Wide bars: round trails of radius 2-40 m; black lines: the radius and content that the "
             "dilution law of Schumann et al. (1998) gives for the age. A bar that reaches the bottom includes zero.",
             color=INK2, fontsize=8, wrap=True)
    save(fig, "Fig7_Trail.png")


def fig_glare_timeline():
    """IB6830 glare core against time, with the trail contact, the sky noise (a gain proxy) and the range."""
    import csv
    path = os.path.join(RESULTS, "ib6830_core.csv")
    if not os.path.exists(path):
        print("no ib6830_core.csv: Fig8 skipped")
        return
    from common import frame_pts, DATA
    pts = frame_pts()
    rows = [r for r in csv.DictReader(open(path)) if r["found"] == "True" and r["focal_mm"] in ("675", "1012")]
    t = np.array([pts[int(r["frame"])] for r in rows])
    gv = lambda k: np.array([float(r[k]) if r[k] not in ("", "nan") else np.nan for r in rows])
    hgt, contact, noise, rng = gv("core_rows_mrad"), gv("trail_contact_DN"), gv("sky_noise_DN"), gv("range_km")
    under = np.array([r["under_crosshair"] == "True" for r in rows])
    fig, axs = plt.subplots(4, 1, figsize=(10, 8.2), sharex=True, gridspec_kw=dict(height_ratios=[3, 1.4, 1.2, 1.1]))
    iv = json.load(open(os.path.join(DATA, "geometry", "ObservedHUDIntervals.json")))
    t0 = pts[10000]
    for x in iv:
        if x["frame_end"] < 10000 or (x["mode"] == "IR" and x["focal_mm"] in (675, 1012)):
            continue
        a, b = pts[max(x["frame_start"], 10000)], pts[min(x["frame_end"], len(pts) - 1)]
        for ax in axs:
            ax.axvspan(a, b, color="#f0f0f0", lw=0, zorder=0)
        lab = "EO" if x["mode"].startswith("EO") else f"{x['focal_mm']} mm"
        if b - a > 4:
            axs[0].text(0.5 * (a + b), 0.52, lab, ha="center", va="top", fontsize=7.5, color=INK2)
    ax = axs[0]
    ax.plot(t[~under], hgt[~under], "o", ms=2.6, color=ORANGE, mew=0)
    ax.plot(t[under], hgt[under], "o", ms=2.6, mfc="none", mec=ORANGE, mew=0.6)
    ax.set_ylim(0, 0.55)
    ax.set_ylabel("height of the clipped\ncore (mrad)")
    for f in (14200, 15400, 15800, 17350, 17600):
        ax.axvline(pts[f], color=INK2, lw=0.6, ls=":")
        ax.text(pts[f] - 0.8, 0.015, str(f), fontsize=7, color=INK2, ha="right", va="bottom", rotation=90)
    axs[1].plot(t, contact, "o", ms=2.2, color=INK, mew=0)
    axs[1].axhline(0, color=INK2, lw=0.8)
    axs[1].set_ylabel("trail contact\n(DN, code left - right)")
    axs[2].plot(t, noise, "o", ms=2.2, color=INK, mew=0)
    axs[2].set_ylabel("sky noise\n(DN, high-pass)")
    axs[3].plot(t, rng, "-", color=ORANGE, lw=1.6)
    axs[3].set_ylabel("range (km)")
    lo = pts[10000]
    ticks = np.arange(np.ceil((lo + 55) / 60) * 60 - 55, pts[len(pts) - 1], 60)
    axs[3].set_xticks(ticks)
    axs[3].set_xticklabels([f"13:{51 + int((x + 55) // 60):02d}" if 51 + int((x + 55) // 60) < 60
                            else f"14:{51 + int((x + 55) // 60) - 60:02d}" for x in ticks])
    axs[3].set_xlabel("on-screen clock (local time, from the frame times of the video)")
    axs[3].set_xlim(t0, pts[17858] + 5)
    axs[0].set_title("IB6830 glare, frame by frame: the clipped core halves after the EO interval at 14:00:20, and stays\n"
                     "small from 14:00:40, when no trail touches the glare", loc="left", fontsize=10.5, color=INK)
    fig.text(0.01, -0.02, "IR frames at 675 and 1012 mm, every second frame, 6 frames left out at each end of an interval. "
             "Core: code <= 2, parts within 2 px joined, the columns within 45 px (675 mm) of its left edge. Trail contact: "
             "the median code 12-25 px left of the core minus that 12-25 px right of it (a trail attached on the right is "
             "positive). Sky noise: standard deviation of the 7 x 7 high-pass of the sky 50-110 px from the core. Shaded: "
             "EO and 135 mm intervals. Dotted: the frames of the hand measurements. Filled: the core is clear of the crosshair "
             "boxes; open: it touches them (a bar of the crosshair can hide part of the core).", color=INK2, fontsize=8, wrap=True)
    fig.align_ylabels(axs)
    save(fig, "Fig8_GlareTimeline.png")


def main():
    P = {r["name"]: r for r in load("paths.json")["paths"]}
    prof = np.load(os.path.join(RESULTS, "path_profiles.npz"))
    S = np.load(os.path.join(RESULTS, "spectra.npz"))
    G = load("glare.json")
    C = load("climatology.json")
    K = load("clouds_contrails.json")
    fig_paths(P, prof)
    fig_transmission_range(P)
    fig_spectra(S)
    fig_irradiance(G)
    fig_glare(G)
    fig_climatology(C)
    fig_trail(K)
    fig_glare_timeline()


if __name__ == "__main__":
    main()
