"""IB6830 glare as four engines and one shared blur: the glare of one engine, and of all four engines at one place.

The IB6830 glare is the image of the four engines of an A340-600. Its length at half height includes the spread of
the engines (the outer engines are 38.54 m apart, 0.61 of the wingspan); a fighter's two engines are about 1 m apart.
This script fits four unresolved sources at the engine places (common.A340_ENGINES: published lateral stations; the
image places come from the camera and radar tracks and the air velocity, as in the trail model), blurred by one
shared kernel (an elliptical Moffat or Gaussian, free widths along image x and y), with a clipped display, to the
decoded frames (MultiSourceGlareFit.py). The fit gives:
- the glare that ONE engine would make at half height (half of the clip level), and the glare of ALL FOUR engines'
  signal at ONE place (the layout taken out: what a source of the same total signal and no size gives);
- the model's own half-height region against the measured one (a check);
- the free roll of the layout and, as a check of the geometry, a fit with a free scale.

Frames: the reference frames with two lobes (Measurements.json) and three runs of 41 frames around the clean frames
10450, 11000 and 14200 (frame-to-frame spread). Frames 15400, 15800, 17350 and 17600 have a trail in the frame (the
model has no trail): the trail sector right of the right outer engine is left out of their fit, and their rows are
marked. Frame 1408 is oblique and frame 10850 is white-hot with symbology on the glare (Measurements.json).

Limits: a linear display law is assumed; the kernel is the whole chain (optics, detector, video, the 1080p copy). The
single-engine size lies inside the clipped core of the whole glare, so it rests on the kernel's shape: it is given for
both kernel families. Usage: python3 scripts/ib6830_sources.py --video <IB6830 1080p MP4>   (needs OpenCV: no -I)
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import binary_opening, label

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import (A340_ENGINES, DATA, FIGURES, IB6830Geometry, aircraft_axes, engine_image_offsets_mrad,  # noqa: E402
                    run_record, sha256_file, sp, write_json)
import MultiSourceGlareFit as msf  # noqa: E402  (in PROBES, which common puts on sys.path; main guard)

MEASUREMENTS = os.path.join(DATA, "geometry", "Measurements.json")
CROSSHAIR = [(917, 532, 950, 548), (969, 532, 1000, 548), (951, 497, 968, 528), (951, 552, 969, 581)]
MRAD_PER_PX = {675: 0.014787131542779998, 1012: 0.00986295829187401}
WINGSPAN_A340_600 = 63.45
CLIP = 2
MAX_CODE = 245               # hot = dark: a code above this is bright symbology
TRAIL_DEG = (-20.0, 40.0)    # the trail sector, degrees above image-right, left out of the background annulus
SEQ = {10450: range(10430, 10471), 11000: range(10980, 11021), 14200: range(14180, 14221)}
TRAIL_FRAMES = (15400, 15800, 17350, 17600)   # a trail in the frame (Measurements.json): its sector is left out
KINDS = ("moffat", "gaussian")


def prepare(g, white, center):
    """Valid pixels (no crosshair, no bright symbology, no thin clipped lines in a white-hot frame) and the
    background, contrast and clip level around the glare."""
    valid = g <= MAX_CODE
    for x0, y0, x1, y1 in CROSSHAIR:
        valid[y0:y1 + 1, x0:x1 + 1] = False
    if white:                                    # white-hot: symbology is clipped too; its lines are at most 2 px wide
        clip = g <= CLIP
        valid &= ~(clip & ~binary_opening(clip, structure=np.ones((3, 3), bool)))
    yy, xx = np.indices(g.shape)
    ang = np.degrees(np.arctan2(-(yy - center[1]), xx - center[0]))
    trail = (ang > TRAIL_DEG[0]) & (ang < TRAIL_DEG[1]) & (xx > center[0])
    return msf.background_contrast(g, center, "black-hot", CLIP, (55.0, 95.0), valid, 2, exclude=trail), valid


def clipped_center(g, guess, boxes=(40, 150)):
    """Centroid of the clipped glare nearest the guess (parts closer than 3 px joined), and whether one was found.
    The box grows when the first one holds no clipped glare (the camera can move the glare by tens of pixels)."""
    from scipy.ndimage import binary_dilation
    for box in boxes:
        x0, y0 = max(int(guess[0] - box), 0), max(int(guess[1] - box), 0)
        sub = g[y0:int(guess[1] + box) + 1, x0:int(guess[0] + box) + 1] <= CLIP
        lab, n = label(binary_dilation(sub, iterations=2))
        best = None
        for k in range(1, n + 1):
            ys, xs = np.nonzero((lab == k) & sub)
            if xs.size < 5:
                continue
            d = math.hypot(x0 + xs.mean() - guess[0], y0 + ys.mean() - guess[1]) - 0.05 * xs.size
            if best is None or d < best[0]:
                best = (d, (x0 + float(xs.mean()), y0 + float(ys.mean())))
        if best:
            return best[1], True
    return tuple(guess), False


def fit_frame(g, frame, white, guess, focal, ax, starts=None, kinds=KINDS, variants=True):
    mpp = MRAD_PER_PX[focal]
    off = engine_image_offsets_mrad(ax)
    names = list(A340_ENGINES)
    src = np.array([[off[k][0] / mpp, -off[k][1] / mpp] for k in names])      # px, image x right, y down
    src -= src.mean(0)
    c, found = clipped_center(g, guess)
    bc, valid = prepare(g, white, c)
    outer_px = float(src[:, 0].max() - src[:, 0].min())
    r_fit = 0.5 * outer_px + 25.0 * MRAD_PER_PX[675] / mpp
    mask = None
    if frame in TRAIL_FRAMES:          # the trail sector right of the right outer engine is left out of the fit
        H, W = bc["contrast"].shape
        yy, xx = np.indices((H, W))
        X, Y = xx + bc["x0"] - c[0], yy + bc["y0"] - c[1]
        ang = np.degrees(np.arctan2(-Y, X))
        mask = (ang > TRAIL_DEG[0]) & (ang < TRAIL_DEG[1]) & (X > src[:, 0].max() + 2)
    rng_km = float(np.linalg.norm(ax["L"]) / 1e3)
    row = dict(frame=frame, focal_mm=focal, polarity="white-hot" if white else "black-hot", center_xy=list(c),
               range_km=rng_km, mrad_per_px=mpp, sources_px=dict(zip(names, src.tolist())),
               outer_separation_px=outer_px, pair_centroid_separation_px=float(
                   0.5 * (src[2, 0] + src[3, 0]) - 0.5 * (src[0, 0] + src[1, 0])),
               r_fit_px=r_fit, C0=bc["C0"], sky_sigma=bc["sky_sigma"], trail=frame in TRAIL_FRAMES, glare_found=found,
               fits={})
    to_m = mpp * rng_km
    keep_img = None
    for kind in kinds:
        cases = [("pairs", [0, 0, 1, 1], False)]
        if variants:
            cases += [("equal", [0, 0, 0, 0], False), ("pairs_free_scale", [0, 0, 1, 1], True)]
        for vname, groups, fscale in cases:
            st = None if starts is None else starts.get(kind)
            res = msf.fit_glare(bc, c, src, groups, kind, r_fit, 0.5, False, True, fscale, 2, st, mask_extra=mask)
            b = res["best"]
            s = b["sizes"]
            q = b["fit"]
            r = dict(chi2_per_pixel=b["chi2_per_pixel"], n_pixels=res["n_pixels"], n_clipped=res["n_clipped"],
                     ax_px=q["ax"], ay_px=q["ay"], beta=q["beta"], roll_deg=math.degrees(q["phi"]), scale=q["scale"],
                     amplitude_over_C0=[a / bc["C0"] for a in q["A"]],
                     right_over_left=(q["A"][1] / q["A"][0]) if len(q["A"]) == 2 else 1.0,
                     at_bound=b["at_bound"], starts=res["starts"], starts_within_dchi2_4=res["starts_within_dchi2_4"],
                     spread_within_dchi2_4=res["spread_within_dchi2_4"], region_data=res["region_data"],
                     region_model=res["region_model"], best_p=None)
            for who in ("one_source", "all_at_one_place"):
                for dim in ("width", "height", "d_eq"):
                    px = s[f"{who}_{dim}_px"]
                    r[f"{who}_{dim}_px"] = px
                    r[f"{who}_{dim}_m"] = px * to_m
                r[f"{who}_long_m"] = max(r[f"{who}_width_m"], r[f"{who}_height_m"])
                r[f"{who}_long_over_wingspan"] = r[f"{who}_long_m"] / WINGSPAN_A340_600
            for key in ("width_px", "height_px", "d_eq_px", "feret_px"):
                if key in res["region_data"]:
                    r[f"data_{key[:-3]}_m"] = res["region_data"][key] * to_m
                    r[f"model_{key[:-3]}_m"] = res["region_model"].get(key, 0) * to_m
            row["fits"][f"{kind}_{vname}"] = r
            if vname == "pairs":
                row.setdefault("_best", {})[kind] = [dict(ax=q["ax"], ay=q["ay"], A=q["A"][0] / bc["C0"],
                                                          beta=q["beta"] if q["beta"] else 2.0)]
                if kind == "moffat":
                    keep_img = (bc, res["_images"], c, src, q, s)
    return row, keep_img


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", required=True)
    a = ap.parse_args()
    import cv2
    M = {m["frame"]: m for m in json.load(open(MEASUREMENTS)) if len(m.get("lobes", [])) == 2}
    ref = sorted(M)
    seq_of = {f: r for r, fr in SEQ.items() for f in fr if f != r}
    wanted = sorted(set(ref) | set(seq_of))
    geo = IB6830Geometry()
    chile = sp.Era5Atmosphere(os.path.join(DATA, "era5", "ib6830"), ["2014-11-11"])
    cap = cv2.VideoCapture(a.video)
    rows, imgs, best_start = {}, {}, {}
    i = 0
    # reference frames first in each run: decode in order, keep the frames of a run, fit the reference, then the rest
    pending = {}
    while i <= wanted[-1]:
        if i in wanted:
            ok, fr = cap.read()
            if not ok:
                raise SystemExit(f"cannot read frame {i}")
            pending[i] = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
        else:
            cap.grab()
        done = [f for f in pending if (f in M and f not in SEQ) or (f in SEQ and i >= max(SEQ[f])) or
                (f in seq_of and i >= max(SEQ[seq_of[f]]))]
        # the reference frame first, then the frames of its run outward from it, each from its fitted neighbor's center
        for f in sorted(done, key=lambda f: (0 if f in M else 1, abs(f - seq_of.get(f, f)), f)):
            g = pending.pop(f)
            r0 = f if f in M else seq_of[f]
            m = M[r0]
            white = m["polarity"] == "white-hot"
            if white:
                g = 255 - g
            guess = tuple(np.mean([lb["center_xy_px"] for lb in m["lobes"]], axis=0))
            if f not in M:                                    # the neighbor toward the reference is already fitted
                nb = f + (1 if f < r0 else -1)
                if nb in rows and rows[nb]["glare_found"]:
                    guess = tuple(rows[nb]["center_xy"])
            ax = aircraft_axes(geo, chile, f)
            if f in M:
                row, img = fit_frame(g, f, white, guess, m["focal_readout_mm"], ax)
                best_start[f] = row.pop("_best")
                imgs[f] = img
            else:
                row, _ = fit_frame(g, f, white, guess, m["focal_readout_mm"], ax, starts=best_start[r0], variants=False)
                row.pop("_best", None)
            row["run_of"] = r0
            rows[f] = row
            fm = row["fits"]["moffat_pairs"]
            print(f"f{f} ({m['focal_readout_mm']} mm{', trail' if row['trail'] else ''}): chi2/px {fm['chi2_per_pixel']:.2f}, "
                  f"ax {fm['ax_px']:.2f} ay {fm['ay_px']:.2f} px beta {fm['beta']:.2f}, roll {fm['roll_deg']:+.1f} deg, "
                  f"R/L {fm['right_over_left']:.2f}; one engine {fm['one_source_width_m']:.1f} x {fm['one_source_height_m']:.1f} m, "
                  f"all four at one place {fm['all_at_one_place_width_m']:.1f} x {fm['all_at_one_place_height_m']:.1f} m; "
                  f"half-height box data {fm.get('data_width_m', 0):.1f} x {fm.get('data_height_m', 0):.1f} m, "
                  f"model {fm.get('model_width_m', 0):.1f} x {fm.get('model_height_m', 0):.1f} m", flush=True)
        i += 1
    # the runs of 41 frames: mean and standard deviation of each number, by kernel. A frame counts if its glare was
    # found and its fit ends on no bound of the center, the widths or the roll (a Moffat beta at its upper bound is a
    # Gaussian, and counts)
    runs = {}
    SHAPE = {"x0", "y0", "ln_ax", "ln_ay", "phi"}
    for r0, fr in SEQ.items():
        for kind in KINDS:
            use = [f for f in fr if f in rows and rows[f]["glare_found"]
                   and not SHAPE & set(rows[f]["fits"][f"{kind}_pairs"]["at_bound"])]
            vals = [rows[f]["fits"][f"{kind}_pairs"] for f in use]
            keys = [k for k, v in vals[0].items() if isinstance(v, (int, float)) and not isinstance(v, bool)]
            runs[f"{r0}_{kind}"] = {k: dict(mean=float(np.mean([v[k] for v in vals])), sd=float(np.std([v[k] for v in vals], ddof=1)),
                                            n=len(vals)) for k in keys}
            runs[f"{r0}_{kind}"]["left_out"] = sorted(set(fr) - set(use))
            print(f"run {r0} {kind}: {len(use)} of {len(fr)} frames used; left out {sorted(set(fr) - set(use))}")
    out = run_record([MEASUREMENTS, os.path.join(DATA, "geometry", "IB6830 - Incorporating Radar Positions.kml"),
                      os.path.join(DATA, "geometry", "Chile Chopper Track from video GPSTime.kml"),
                      os.path.join(DATA, "geometry", "FramePTS.csv")])
    out.update(video=os.path.basename(a.video), video_sha256=sha256_file(a.video),
               constants=dict(CLIP=CLIP, MAX_CODE=MAX_CODE, CROSSHAIR=CROSSHAIR, TRAIL_DEG=TRAIL_DEG, level=0.5,
                              wingspan_m=WINGSPAN_A340_600, engines=A340_ENGINES),
               reference_frames=ref, runs={str(k): list(v) for k, v in SEQ.items()},
               frames={str(f): rows[f] for f in sorted(rows)}, run_stats=runs)
    write_json("ib6830_sources.json", out)
    figure(imgs, rows)


def figure(imgs, rows):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Ellipse
    show = [f for f in (10450, 11000, 14200) if f in imgs]
    fig, axs = plt.subplots(len(show), 3, figsize=(11.5, 3.5 * len(show)))
    axs = np.atleast_2d(axs)
    for r_, f in enumerate(show):
        bc, im, c, src, q, s = imgs[f]
        row = rows[f]
        x0, y0 = bc["x0"], bc["y0"]
        hw = int(row["r_fit_px"]) + 4
        cx, cy = int(round(c[0])) - x0, int(round(c[1])) - y0
        sl = (slice(cy - hw, cy + hw + 1), slice(cx - hw, cx + hw + 1))
        C0 = bc["C0"]
        data = np.minimum(bc["contrast"], bc["clip"])[sl] / C0
        model = im["model"][sl] / C0
        res = im["residual"][sl] / C0
        ext = (-hw - 0.5, hw + 0.5, hw + 0.5, -hw - 0.5)
        for k, (arr, title, cmap, vmin, vmax) in enumerate((
                (data, "frame (contrast / clip level)", "gray_r", 0, 1),
                (model, "model: four engines, one kernel", "gray_r", 0, 1),
                (res, "frame minus model (fit disk)", "RdBu_r", -0.2, 0.2))):
            a = axs[r_, k]
            hi_ = a.imshow(arr, cmap=cmap, vmin=vmin, vmax=vmax, extent=ext, interpolation="nearest")
            if k == 2:
                cb = fig.colorbar(hi_, ax=a, fraction=0.046, pad=0.03, ticks=[-0.2, -0.1, 0, 0.1, 0.2])
                cb.ax.tick_params(labelsize=7)
                cb.set_label("frame minus model (clip levels)", fontsize=7)
            if k == 0:                                           # a bar of 20 m at the aircraft
                px20 = 20.0 / (row["range_km"] * row["mrad_per_px"])
                a.plot([-hw + 4, -hw + 4 + px20], [hw - 5, hw - 5], color="k", lw=2.5)
                a.text(-hw + 4 + px20 / 2, hw - 8, "20 m", ha="center", va="bottom", fontsize=8)
            if k < 2:
                a.contour(np.linspace(-hw, hw, 2 * hw + 1), np.linspace(-hw, hw, 2 * hw + 1), arr, levels=[0.5],
                          colors="#d95f02", linewidths=1.2)
            pl = np.array(src) + np.array([q["x0"] - c[0], q["y0"] - c[1]])
            if k == 1:
                a.plot(pl[:, 0], pl[:, 1], "+", color="#1f77b4", ms=8, mew=1.6)
                mx, my = pl.mean(0)
                a.add_patch(Ellipse((mx, my), s["one_source_width_px"], s["one_source_height_px"], fill=False,
                                    ec="#1f77b4", lw=1.4, ls="--"))
                a.add_patch(Ellipse((mx, my), s["all_at_one_place_width_px"], s["all_at_one_place_height_px"],
                                    fill=False, ec="#1f77b4", lw=1.4))
            a.set_title(f"{f} ({row['focal_mm']} mm): {title}", fontsize=9, loc="left")
            a.set_xticks([])
            a.set_yticks([])
    fig.text(0.01, 0.005, "Orange: half of the clip level. Blue crosses: the engine places (fitted center and roll). At half "
             "height, dashed ellipse: one engine alone; solid ellipse: all four engines at one place.\nRight: the fit disk; "
             "white: clipped in both, or symbology left out. Bar: 20 m at the aircraft.", fontsize=8, color="#555555")
    fig.tight_layout(rect=(0, 0.035, 1, 1))
    os.makedirs(FIGURES, exist_ok=True)
    fig.savefig(os.path.join(FIGURES, "Fig10_EngineFit.png"), dpi=130)


if __name__ == "__main__":
    main()
