"""IB6830 glare core, frame by frame: when does the glare shrink, and what changes at the same time?

Tests the claim that the IB6830 signature "suddenly shrank - by half - as it passed through a humid patch (brief
contrail)" (Marik von Rennenkampff, X post 1757813331182956851), and review findings M-14r2, W-14r2 and Z-12r2.

The measure uses no mask and no half-height level, so the crosshair and a trail cannot become the glare:
- the clipped core: the pixels at the clip level (code <= 2 in black-hot; a white-hot frame is inverted first),
  joined across gaps of up to 2 px, so that two lobes count as one glare;
- the glare is tracked from frame to frame (the joined clipped part nearest the last place). At the start of an
  interval it is the leftmost clipped part near the middle of the picture (a trail always goes to the right);
- a glare more than 100 px from the middle at the start of an interval is not found until it comes nearer: an
  off-axis glare is vignetted, and the reference study leaves frame 8500 out of on-axis scoring for that reason;
- only the columns within HEAD_PX of the left edge of that part count (a clipped trail joins it from the right);
- in that head window: the clipped pixel count, the rows spanned (the height at the clip level) and the tallest column;
- the trail contact: the median code 12-25 px right of the core against the mirror box left of it, on the core's
  middle rows: a trail attached to the glare is dark on the right only;
- the sky level and the sky noise (median, and standard deviation of the 7 x 7 high-pass below 20 DN, 50-110 px from
  the core): the display gain and level move both;
- the frames where the core touches the crosshair boxes (a light bar can hide part of the core) are marked.

Output: results/ib6830_core.csv, results/ib6830_core.json.
Usage: python3 scripts/ib6830_core.py --video <IB6830 1080p MP4> [--step 2]    (needs OpenCV: run without -I)
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.ndimage import label, binary_dilation, binary_opening, median_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, run_record, write_json, write_csv, sha256_file  # noqa: E402

INTERVALS = os.path.join(DATA, "geometry", "ObservedHUDIntervals.json")
CROSSHAIR = [(917, 532, 950, 548), (969, 532, 1000, 548), (951, 497, 968, 528), (951, 552, 969, 581)]
CLIP = 2
JOIN = 2                     # px: clipped parts closer than this are one glare
SEARCH = 120                 # px: half size of the search box around the last place
HEAD_PX = 45                 # px at 675 mm: the head window (clean glare bodies are 25-41 px wide)
EDGE = 6                     # frames left out at each end of an interval (the picture is still switching)
FOCALS = (135, 675, 1012)
MRAD_PER_PX = {675: 0.014787131542779998, 1012: 0.00986295829187401, 135: 0.014787131542779998 * 5}


def frames_wanted(step):
    out = {}
    for x in json.load(open(INTERVALS)):
        if x["mode"] == "IR" and x["focal_mm"] in FOCALS:
            for f in range(x["frame_start"] + EDGE, x["frame_end"] + 1 - EDGE, step):
                out[f] = (x["focal_mm"], x["frame_start"])
    return out


def measure(g, focal, last, white=False):
    """g: frame, hot = dark. last: (x, y) of the core in the last frame, or None at the start of an interval.
    white: the frame was white-hot (inverted here). Then the symbology is clipped too: its lines are at most 2 px wide,
    so only the clipped pixels that a 3 x 3 opening keeps count (Codex review B1 follow-up: before 2026-12-07 the core
    of frames 10847-10917 was a corner of the track box)."""
    cx, cy = last if last else (959, 540)
    x0, y0 = int(max(cx - SEARCH, 0)), int(max(cy - SEARCH, 0))
    sub = g[y0:int(cy + SEARCH), x0:int(cx + SEARCH)]
    clip = sub <= CLIP
    if white:
        clip = binary_opening(clip, structure=np.ones((3, 3), bool))
    lab, n = label(binary_dilation(clip, iterations=JOIN))
    if n == 0:
        return None
    best, bestkey = None, None
    for k in range(1, n + 1):
        part = (lab == k) & clip
        npx = int(part.sum())
        if npx < 5:
            continue
        ys, xs = np.nonzero(part)
        if last:
            key = np.hypot(x0 + xs.mean() - cx, y0 + ys.mean() - cy)      # nearest to the last place
        else:
            if abs(x0 + xs.mean() - 959) > 100 or abs(y0 + ys.mean() - 540) > 100:
                continue
            key = xs.min()                                                 # leftmost near the middle
        if bestkey is None or key < bestkey:
            best, bestkey = part, key
    if best is None:
        return None
    ys, xs = np.nonzero(best)
    left = xs.min()
    headw = int(round(HEAD_PX * focal / 675)) if focal != 135 else 15
    head = best & (np.arange(sub.shape[1])[None, :] < left + headw)
    hy, hx = np.nonzero(head)
    colh = head.sum(0)
    xr, ym = hx.max(), int(round(hy.mean()))
    # sky: an annulus 50-110 px from the core centre, without the trail sector (to the right, within 30 deg)
    yy, xx = np.indices(sub.shape)
    r = np.hypot(xx - hx.mean(), yy - hy.mean())
    ang = np.degrees(np.arctan2(-(yy - hy.mean()), xx - hx.mean()))
    sky = (r >= 50) & (r <= 110) & ~((ang > -10) & (ang < 30)) & (sub > CLIP)
    for bx0, by0, bx1, by1 in CROSSHAIR:
        sky[max(by0 - y0 - 3, 0):max(by1 - y0 + 3, 0), max(bx0 - x0 - 3, 0):max(bx1 - x0 + 3, 0)] = False
    s = sub.astype(float)
    hp = s - median_filter(s, size=7)
    level = float(np.median(s[sky])) if sky.sum() > 200 else float("nan")
    h = hp[sky]
    h = h[np.abs(h) < 20]                                                # leave out edges of cloud and symbols
    noise = float(np.std(h)) if h.size > 200 else float("nan")
    # trail contact: the code 12-25 px right of the core against the mirror box left of it (the glare's own wing
    # is on both sides and cancels; a trail is only on the right)
    xl = hx.min()
    rbox = s[max(ym - 3, 0):ym + 4, xr + 12:xr + 26]
    lbox = s[max(ym - 3, 0):ym + 4, max(xl - 25, 0):max(xl - 11, 0)]
    trail_contact = float(np.median(lbox) - np.median(rbox)) if rbox.size and lbox.size else float("nan")
    gx, gy = x0 + hx, y0 + hy
    under = any(((gx >= bx0 - 1) & (gx <= bx1) & (gy >= by0 - 1) & (gy <= by1)).any() for bx0, by0, bx1, by1 in CROSSHAIR)
    return dict(x_px=float(x0 + hx.mean()), y_px=float(y0 + hy.mean()), core_px=int(head.sum()),
                core_rows_px=int(hy.max() - hy.min() + 1), core_colmax_px=int(colh.max()),
                core_cols_px=int(hx.max() - hx.min() + 1), part_px=int(best.sum()),
                part_beyond_head=bool(best.sum() > head.sum()), sky_level_DN=level, sky_noise_DN=noise,
                trail_contact_DN=trail_contact, under_crosshair=bool(under))


def decode(video, wanted, geo):
    import cv2
    from ib6830_lobes import frame_range_m
    cap = cv2.VideoCapture(video)
    rows, i, last, start_prev = [], 0, None, None
    top = max(wanted)
    while i <= top:
        if i in wanted:
            ok, fr = cap.read()
            if not ok:
                break
            focal, start = wanted[i]
            if start != start_prev:
                last = None
            g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)
            med = float(np.median(g[300:800, 600:1300]))
            lo, hi = np.percentile(g[300:800, 600:1300], [0.05, 99.95])
            white = (hi - med) > (med - lo)
            if white:
                g = 255 - g
            r = measure(g, focal, last, white)
            row = dict(frame=i, focal_mm=focal, polarity="white-hot" if white else "black-hot")
            if r is None:
                row.update(found=False)
                last = None
            else:
                last = (r["x_px"], r["y_px"])
                rng = frame_range_m(i, geo) / 1e3
                mr = MRAD_PER_PX[focal]
                row.update(found=True, range_km=rng, core_rows_mrad=r["core_rows_px"] * mr,
                           core_rows_m=r["core_rows_px"] * mr * rng, core_area_mrad2=r["core_px"] * mr * mr, **r)
            rows.append(row)
            start_prev = start
        else:
            if not cap.grab():
                break
        i += 1
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", required=True)
    ap.add_argument("--step", type=int, default=2)
    a = ap.parse_args()
    from common import IB6830Geometry
    geo = IB6830Geometry()
    wanted = frames_wanted(a.step)
    rows = decode(a.video, wanted, geo)
    keys = sorted({k for r in rows for k in r}, key=lambda k: (k != "frame", k))
    write_csv("ib6830_core.csv", [{k: r.get(k, "") for k in keys} for r in rows])
    rec = run_record([INTERVALS])
    rec.update(video=os.path.basename(a.video), video_sha256=sha256_file(a.video), step=a.step, n_wanted=len(wanted),
               n_found=sum(r["found"] for r in rows),
               constants=dict(CLIP=CLIP, JOIN=JOIN, SEARCH=SEARCH, HEAD_PX=HEAD_PX, EDGE=EDGE, CROSSHAIR=CROSSHAIR,
                              MRAD_PER_PX=MRAD_PER_PX))
    write_json("ib6830_core.json", rec)
    print(f"{rec['n_found']} of {len(rows)} frames with a clipped core")


if __name__ == "__main__":
    main()
