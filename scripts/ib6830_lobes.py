"""IB6830 lobes and trail, frame by frame: does one lobe of the glare dim only when a trail is attached?

For every IR frame at 675 and 1012 mm (every --step frames), this measures on the decoded 8-bit picture:
- the half-height size of the glare: its height (a trail, which goes to the right, does not change it), the width of
  its body (the columns at least 0.6 as tall as the tallest: a trail is thinner) and the largest caliper (Feret) length;
- the number of clipped core pixels, left and right of the middle of the body;
- the background level and the noise of the sky (they move when the camera's gain or level moves);
- the hot contrast of the trail to the right of the glare, near (attached) and far, against the mirror sector on the
  left.

The glare is found by ib6830_core.py, which runs first: its clipped core is the starting place of the search in each
frame, and a frame is left out (and listed in the failures) when that script found no core, or when the glare measured
here is more than GATE_PX (scaled by the focal length) from it. Without that gate (before 2026-12-07; Codex review B1)
this script measured the crosshair when the glare was off the axis (frames 8480-8556), a dark cloud patch (12724-12858)
or the trail (for example 15671-16263). No number of the summary uses this script's results.

It tests the claim that the glare "suddenly shrank - by half - as it passed through a humid patch (brief contrail)"
(Marik von Rennenkampff, X post 1757813331182956851), and review findings M-14r2, W-14r2 and Z-12r2. It is a
display-domain measure, not radiance.

Method, as in the earlier reference measurement of this video (Measurements.json): a fixed crosshair mask, bright
tracker marks masked, a robust quadratic background in a 55-95 px annulus around the glare with the trail sector left
out, and hot contrast = background - code in black-hot (code - background in white-hot). The half-height level is half
of the 99.5th percentile of the smoothed contrast near the glare (the clip level when the core is clipped).

Usage: python3 -I scripts/ib6830_lobes.py --video "<path>/Chilean Navy 13-51-55 from HD 1080p.mp4" [--step 2]
       python3 -I scripts/ib6830_lobes.py --check       (the measure against the five frames of Measurements.json)
Needs OpenCV (run without -I when OpenCV is a user package).
"""
import argparse
import json
import math
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, label

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, RESULTS, feret_corners, run_record, write_json, write_csv, sha256_file  # noqa: E402

INTERVALS = os.path.join(DATA, "geometry", "ObservedHUDIntervals.json")
MEASUREMENTS = os.path.join(DATA, "geometry", "Measurements.json")
CROSSHAIR = [(917, 532, 950, 548), (969, 532, 1000, 548), (951, 497, 968, 528), (951, 552, 969, 581)]
HALF = 210                    # half size of the working crop, px
GATE_PX = 30                  # px at 675 mm: the measured glare must be this near the core of ib6830_core.py
TRAIL_DEG = (-5.0, 25.0)      # the trail sector: degrees above image-right (the measured trail is at 4-14 deg)
NEAR, FAR = (3.0, 40.0), (40.0, 330.0)   # px from the right end of the glare body
EDGE = 6                     # frames left out at each end of an IR interval (the picture is still switching)
HEAD_PX = 45                 # the glare body is looked for only this far (px at 675 mm) from its left edge: clean
                             # bodies are 25-41 px wide, and from frame 15200 a thick trail joins the glare
MRAD_PER_PX = {675: 0.014787131542779998, 1012: 0.00986295829187401}   # Measurements.json optics, per focal length


def frames_wanted(step):
    iv = json.load(open(INTERVALS))
    out = []
    for x in iv:
        if x["mode"] == "IR" and x["focal_mm"] in (675, 1012):
            out += [(f, x["focal_mm"]) for f in range(x["frame_start"] + EDGE, x["frame_end"] + 1 - EDGE, step)]
    return dict(out)


def robust_background(a, valid, cx, cy):
    yy, xx = np.indices(a.shape)
    X, Y = xx - cx, yy - cy
    rr = np.hypot(X, Y)
    ang = np.degrees(np.arctan2(-Y, X))
    trail = (ang > TRAIL_DEG[0] - 15) & (ang < TRAIL_DEG[1] + 15) & (X > 0)
    bgmask = (rr > 55) & (rr < 95) & valid & ~trail
    basis = np.array([np.ones_like(X, float), X / 100, Y / 100, (X / 100) ** 2, X * Y / 1e4, (Y / 100) ** 2])
    m = bgmask.copy()
    for _ in range(4):
        coef = np.linalg.lstsq(basis[:, m].T, a[m], rcond=None)[0]
        bg = np.einsum("i,iyx->yx", coef, basis)
        res = a - bg
        sig = 1.4826 * np.median(np.abs(res[m] - np.median(res[m])))
        m = bgmask & (np.abs(res) < max(3 * sig, 3))
    return bg, float(sig)


def feret(mask):
    ys, xs = np.nonzero(mask)
    return feret_corners(xs, ys)[0] if len(xs) >= 2 else 0.0


def frame_range_m(frame, geo):
    from common import sp
    _, cam, tgt = geo.ends(frame)
    e = [np.atleast_2d(sp.lla_to_ecef(np.array([q[0]]), np.array([q[1]]), np.array([q[2]])))[0] for q in (cam, tgt)]
    return float(np.linalg.norm(e[1] - e[0]))


def measure(gray, focal, guess=None):
    """One frame. gray: the decoded frame (uint8). guess: (x, y) of the glare in the last frame, or None (then the
    search starts at the crosshair). Returns None when no glare stands out of the noise."""
    H, W = gray.shape
    a_full = gray.astype(float)
    valid_full = np.ones(gray.shape, bool)
    for x0, y0, x1, y1 in CROSSHAIR:
        valid_full[y0:y1, x0:x1] = False
    valid_full &= ~((a_full > 248) & (gaussian_filter(a_full, 2) < 235))      # thin bright tracker marks
    gx, gy = guess if guess is not None else (959, 540)
    x0, y0 = int(max(0, gx - HALF)), int(max(0, gy - HALF))
    x1, y1 = int(min(W, gx + HALF)), int(min(H, gy + HALF))
    a = a_full[y0:y1, x0:x1]
    valid = valid_full[y0:y1, x0:x1]
    med = float(np.median(a[valid]))
    s = gaussian_filter(np.where(valid, a, med), 2.0)
    lo, hi = np.percentile(s[valid], [0.05, 99.95])
    black = (med - lo) > (hi - med)                                          # the glare is the most extreme blob
    sign = 1.0 if black else -1.0
    rough = sign * (med - s) * valid
    # the hot structure that holds the maximum; the glare is its left end (a trail always goes to the right)
    lab, _ = label(rough > 0.5 * rough.max())
    ky, kx = np.unravel_index(np.argmax(rough), rough.shape)
    hot = lab == lab[ky, kx]
    cols3 = np.nonzero(hot.sum(0) >= 3)[0]
    if cols3.size == 0:
        return None
    xedge = int(cols3.min())
    if not (35 <= ky < a.shape[0] - 35 and 10 <= xedge < a.shape[1] - 70):
        return None                                                          # at the crop edge: search again
    win = slice(xedge, xedge + 25)
    cy = int(np.argmax(np.where(hot[:, win], rough[:, win], -1e9).max(1)))
    bg, sig = robust_background(a, valid, xedge + 12, cy)
    c = sign * (bg - a)
    sm = gaussian_filter(np.where(valid, c, 0.0), 0.8)
    yy, xx = np.indices(a.shape)
    near = (np.abs(yy - cy) < 30) & (xx >= xedge - 5) & (xx < xedge + 60)
    peak = float(np.percentile(sm[near & valid], 99.5))
    if peak < 10 * sig or peak < 15:
        return None
    lab2, _ = label(sm > 0.5 * peak)
    ly = cy + int(np.argmax(sm[cy - 3:cy + 4, xedge:xedge + 25].max(1))) - 3
    lx = xedge + int(np.argmax(sm[ly, xedge:xedge + 25]))
    region = lab2 == lab2[ly, lx] if lab2[ly, lx] else (sm > 0.5 * peak) & near
    # the glare body: the columns whose half-height extent is at least 0.6 of the tallest (a trail is thinner),
    # looked for only near the left edge, so that a thick trail far from the glare cannot become the body
    headw = int(round(HEAD_PX * focal / 675))
    colh = (region & (xx < xedge + headw)).sum(0)
    body_cols = np.nonzero(colh >= 0.6 * colh.max())[0]
    body_cols = body_cols[body_cols >= xedge - 5]
    run_end = body_cols[0]
    for x in body_cols[1:]:                                                  # the first run of body columns
        if x != run_end + 1:
            break
        run_end = x
    b0, b1 = int(body_cols[0]), int(run_end)
    body = region & (xx >= b0) & (xx <= b1)
    rows = np.nonzero(body.any(1))[0]
    clip = (a <= 2) if black else (a >= 253)
    clipped = clip & valid & (np.abs(yy - cy) < 30) & (xx >= b0 - 3) & (xx <= b1 + 3)
    lc, _ = label(clipped)
    core = np.isin(lc, np.unique(lc[body & clipped]))
    core = core & (lc > 0)
    mid = 0.5 * (b0 + b1)
    # Checks that the measure is on the glare. The crosshair boxes are masked, and when the glare passes under the
    # crosshair the structure found can be the trail. The largest clipped blob of the crop (no mask) must lie in the
    # measured region, and no clipped pixel may sit under the mask near it. A second size measure, which uses no mask
    # and no half-height level: the clipped core of that blob within the head window from its left edge.
    clip_all = (a <= 2) if black else (a >= 253)
    lca, nca = label(clip_all)
    sizes = np.bincount(lca.ravel())[1:] if nca else np.zeros(0, int)
    biggest = int(sizes.max()) if sizes.size else 0
    big = (lca == 1 + int(np.argmax(sizes))) if biggest else np.zeros_like(clip_all)
    if biggest >= 5:
        bx = np.nonzero(big.any(0))[0].min()
        hw = big & (xx < bx + headw)
        hcol = hw.sum(0)
        hrows = np.nonzero(hw.any(1))[0]
        clip_head = dict(clip_head_px=int(hw.sum()), clip_head_colmax_px=int(hcol.max()),
                         clip_head_rows_px=int(hrows.max() - hrows.min() + 1))
    else:
        clip_head = dict(clip_head_px=0, clip_head_colmax_px=0, clip_head_rows_px=0)
    near_glare = (np.abs(yy - cy) < 40) & (xx >= xedge - 20) & (xx < xedge + headw + 20)
    # with a clipped blob in the crop, the measured peak must be at the clip level too (else the structure is the trail)
    clip_contrast = float(bg[ly, lx] - 2.0) if black else float(253.0 - bg[ly, lx])
    checks = dict(biggest_clipped_px=biggest,
                  on_glare=bool(biggest < 5 or ((big & region).any() and peak >= 0.9 * clip_contrast)),
                  clipped_under_mask_px=int((clip_all & ~valid & near_glare).sum()), **clip_head)
    out = dict(polarity="black-hot" if black else "white-hot", focal_mm=focal, background_DN=float(bg[ly, lx]),
               noise_DN=sig, peak_contrast_DN=peak, x_px=float(x0 + mid), y_px=float(y0 + 0.5 * (rows.min() + rows.max())),
               height_px=int(rows.max() - rows.min() + 1), body_width_px=int(b1 - b0 + 1),
               glare_beyond_body=bool((region & (xx > b1)).any()), clipped_px=int(core.sum()),
               clipped_left_px=float((core & (xx < mid)).sum() + 0.5 * (core & (xx == mid)).sum()),
               clipped_right_px=float((core & (xx > mid)).sum() + 0.5 * (core & (xx == mid)).sum()),
               feret_px=feret(body), head_colmax_px=int(colh.max()),
               region_beyond_head=bool((region & (xx >= xedge + headw)).any()), **checks)
    # trail sectors from the right end of the body, against the mirror sectors from its left end
    ym = 0.5 * (rows.min() + rows.max())
    for zone, (r0, r1) in (("near", NEAR), ("far", FAR)):
        vals = {}
        for side, (ex, flip) in (("right", (b1, 1.0)), ("left", (b0, -1.0))):
            X, Y = flip * (xx - ex), yy - ym
            r = np.hypot(X, Y)
            ang = np.degrees(np.arctan2(-Y, X))
            sec = (r >= r0) & (r < r1) & (ang >= TRAIL_DEG[0]) & (ang <= TRAIL_DEG[1]) & valid & ~region
            vals[side] = float(np.median(c[sec])) if sec.sum() > 20 else float("nan")
        out[f"trail_{zone}_DN"] = vals["right"] - vals["left"]
    return out


def core_positions():
    """The glare core of ib6830_core.py (run it first), frame by frame: {frame: (x, y)} where it found one."""
    import csv
    out = {}
    with open(os.path.join(RESULTS, "ib6830_core.csv")) as fh:
        for r in csv.DictReader(fh):
            if r["found"] == "True":
                out[int(r["frame"])] = (float(r["x_px"]), float(r["y_px"]))
    return out


def decode(video, wanted, geo):
    import cv2
    core = core_positions()
    cap = cv2.VideoCapture(video)
    i, last = 0, None
    last_focal = None
    rows, failures = [], []
    top = max(wanted)
    while i <= top:
        if i in wanted:
            ok, fr = cap.read()
            if not ok:
                break
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            focal = wanted[i]
            if focal != last_focal:
                last = None
            c = core.get(i)
            if c is None:
                failures.append(dict(frame=i, error="no core: ib6830_core.py found no clipped glare core in this frame"))
                last_focal = focal
                last = None
                i += 1
                continue
            try:
                r = measure(g, focal, (c[0], c[1]))
            except (ValueError, IndexError) as ex:                         # recorded, then a fresh search
                failures.append(dict(frame=i, error=f"{type(ex).__name__}: {ex}"))
                r = None
            if r is not None:
                d = math.hypot(r["x_px"] - c[0], r["y_px"] - c[1])
                if d > GATE_PX * focal / 675:
                    failures.append(dict(frame=i, error=f"off the core: {d:.0f} px from the core of ib6830_core.py"))
                    r = None
            if r is None:
                last = None
            else:
                last = (r["x_px"], r["y_px"])
                rng = frame_range_m(i, geo)
                mr = MRAD_PER_PX[focal]
                rows.append(dict(frame=i, range_km=rng / 1e3, height_mrad=r["height_px"] * mr,
                                 height_m=r["height_px"] * mr * rng / 1e3, **r))
            last_focal = focal
        else:
            if not cap.grab():
                break
        i += 1
    return rows, failures


def check(video, geo):
    """The measure against the hand-set lobes of Measurements.json, on the same decoded frames."""
    import cv2
    M = {m["frame"]: m for m in json.load(open(MEASUREMENTS))}
    frames = [f for f in (10450, 11000, 14200, 15400, 15800, 17350, 17600) if f in M]
    cap = cv2.VideoCapture(video)
    out, i = [], 0
    while i <= max(frames):
        if i in frames:
            ok, fr = cap.read()
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            m = M[i]
            guess = np.mean([lb["center_xy_px"] for lb in m["lobes"]], axis=0)
            r = measure(g, m["focal_readout_mm"], tuple(guess))
            w, h = m["whole_half_height_bbox_px"]                                  # [width, height] in px
            out.append(dict(frame=i, height=r["height_px"], ref_height=h, body_width=r["body_width_px"], ref_width=w,
                            beyond=r["glare_beyond_body"], clipped=r["clipped_px"], clip_l=r["clipped_left_px"],
                            clip_r=r["clipped_right_px"], feret=r["feret_px"], background=r["background_DN"],
                            noise=r["noise_DN"], trail_near=r["trail_near_DN"], trail_far=r["trail_far_DN"],
                            note=m.get("visual_assessment")))
        else:
            cap.grab()
        i += 1
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", required=True)
    ap.add_argument("--step", type=int, default=2)
    ap.add_argument("--check", action="store_true")
    a = ap.parse_args()
    from common import IB6830Geometry
    geo = IB6830Geometry()
    if a.check:
        for r in check(a.video, geo):
            print(json.dumps({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}))
        return
    rows, failures = decode(a.video, frames_wanted(a.step), geo)
    write_csv("ib6830_lobes.csv", rows)
    rec = run_record([INTERVALS, MEASUREMENTS])
    rec.update(video=os.path.basename(a.video), video_sha256=sha256_file(a.video), step=a.step, n_frames=len(rows),
               n_wanted=len(frames_wanted(a.step)), failures=failures,
               check=check(a.video, geo), constants=dict(TRAIL_DEG=TRAIL_DEG, NEAR=NEAR, FAR=FAR, HALF=HALF, HEAD_PX=HEAD_PX, EDGE=EDGE,
                                                         MRAD_PER_PX=MRAD_PER_PX))
    write_json("ib6830_lobes.json", rec)
    print(f"{len(rows)} frames measured")


if __name__ == "__main__":
    main()
