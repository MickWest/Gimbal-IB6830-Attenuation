"""Do the hand lobe marks of Measurements.json sit on the lobes of the IB6830 glare?

Review findings M-14r2, W-14r2 and Z-12r2 read the per-lobe values of `Measurements.json` (peak contrast, clipped
fraction) and found that the right lobe is "dim" only in the two frames where a trail is attached (15400, 17350). This
script tests the premise of that reading on the decoded pixels. For each reference frame with two lobes it gives:
- the display code (median of 3 x 3; hot = 0, so a white-hot frame is inverted first) at each hand mark, and the distance from the mark to the nearest clipped pixel;
- the clipped core of the glare (code <= 2 in black-hot), split into two lobes: the two largest clipped parts when
  there are two, else a split at the lowest column of the clipped profile between the two marks;
- the clipped pixel count and the centroid of each lobe, and the right edge of the clipped glare against the right mark.

Output: results/ib6830_lobe_marks.json and figures/Fig9_LobeMarks.png (each crop with pixel repeat, the hand marks as
red rings, the centroids of the clipped lobes as blue crosses).

Usage: python3 scripts/ib6830_lobe_marks.py --video <IB6830 1080p MP4>    (needs OpenCV: run without -I)
"""
import argparse
import json
import os
import sys

import numpy as np
from scipy.ndimage import label

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, FIGURES, run_record, write_json, sha256_file  # noqa: E402

MEASUREMENTS = os.path.join(DATA, "geometry", "Measurements.json")
CLIP = 2                     # black-hot: a code at or below this is clipped
BOX = (14, 22)               # half height, extra width (px) of the search box around the two marks


def lobes_from_clip(gray, marks):
    """gray: the frame with hot = dark (a white-hot frame is inverted first)."""
    """The clipped core near the two marks, split into a left and a right lobe."""
    (xl, yl), (xr, yr) = sorted(marks)
    yc = int(round(0.5 * (yl + yr)))
    y0, y1 = yc - BOX[0], yc + BOX[0] + 1
    x0, x1 = int(xl) - BOX[1], int(xr) + BOX[1] + 1
    sub = gray[y0:y1, x0:x1]
    clip = sub <= CLIP
    lab, n = label(clip)
    sizes = np.bincount(lab.ravel())[1:] if n else np.array([])
    big = [1 + int(i) for i in np.argsort(sizes)[::-1] if sizes[i] >= 5][:2]
    if len(big) == 2 and sizes[big[1] - 1] >= 0.25 * sizes[big[0] - 1]:      # two lobes, not one lobe and an island
        parts = [lab == k for k in big]
        how = "two clipped parts"
    else:
        # no use of the marks: the lowest column in the middle half of the clipped span (the one nearest the middle
        # of the span when several are as low)
        prof = clip.sum(0).astype(float)
        cx = np.nonzero(prof)[0]
        xx = np.arange(sub.shape[1])[None, :]
        if cx.size == 0:
            return [dict(clipped_px=0, centroid_xy=None)] * 2, "no clipped pixel", None, clip, (x0, y0)
        lo, hi = cx.min(), cx.max()
        a, b = int(lo + 0.25 * (hi - lo)), int(lo + 0.75 * (hi - lo)) + 1
        w = prof[a:b]
        cand = a + np.nonzero(w == w.min())[0]
        cut = int(cand[np.argmin(np.abs(cand - 0.5 * (lo + hi)))])
        parts = [clip & (xx < cut), clip & (xx >= cut)]
        how = f"one clipped part, split at the lowest column of its middle half (x {x0 + cut})"
    out = []
    for p in parts:
        ys, xs = np.nonzero(p)
        out.append(dict(clipped_px=int(p.sum()), centroid_xy=[float(x0 + xs.mean()), float(y0 + ys.mean())]
                        if p.any() else None))
    out.sort(key=lambda d: d["centroid_xy"][0] if d["centroid_xy"] else 1e9)
    ys, xs = np.nonzero(clip)
    edge = int(x0 + xs.max()) if xs.size else None
    return out, how, edge, clip, (x0, y0)


def at_mark(gray, clip, origin, xy):
    x, y = int(round(xy[0])), int(round(xy[1]))
    code = float(np.median(gray[y - 1:y + 2, x - 1:x + 2]))
    ys, xs = np.nonzero(clip)
    d = float(np.min(np.hypot(xs + origin[0] - x, ys + origin[1] - y))) if xs.size else None
    return dict(xy=[x, y], code=code, clipped_at_mark=bool(code <= CLIP), distance_to_clipped_px=d)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--video", required=True)
    a = ap.parse_args()
    import cv2
    M = {m["frame"]: m for m in json.load(open(MEASUREMENTS)) if len(m.get("lobes", [])) == 2}
    frames = sorted(M)
    cap = cv2.VideoCapture(a.video)
    rows, crops, i = [], {}, 0
    while i <= frames[-1]:
        if i in M:
            ok, f = cap.read()
            if not ok:
                raise SystemExit(f"cannot read frame {i}")
            g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
            m = M[i]
            if m["polarity"] == "white-hot":
                g = 255 - g                      # hot = dark in every frame below; a code is then 255 - the display code
            marks = [tuple(lb["center_xy_px"]) for lb in m["lobes"]]
            lobes, how, edge, clip, origin = lobes_from_clip(g, marks)
            (xl, yl), (xr, yr) = sorted(marks)
            hand = sorted(m["lobes"], key=lambda lb: lb["center_xy_px"][0])
            rows.append(dict(
                frame=i, polarity=m["polarity"], focal_mm=m["focal_readout_mm"], visual_assessment=m["visual_assessment"],
                trail_seed=m.get("trail_endpoint_seed"), split=how, clipped_right_edge_x=edge,
                right_mark_beyond_clipped_edge_px=(xr - edge) if edge is not None else None,
                marks={side: dict(**at_mark(g, clip, origin, (lb["center_xy_px"])),
                                  hand_peak_contrast_DN=lb["peak_contrast_DN"],
                                  hand_core_clipped_fraction=lb["core_clipped_fraction"])
                       for side, lb in zip(("left", "right"), hand)},
                clipped_lobes=dict(zip(("left", "right"), lobes))))
            yc = int(round(0.5 * (yl + yr)))
            crops[i] = (g[yc - 30:yc + 31, int(xl) - 45:int(xr) + 90].copy(), (int(xl) - 45, yc - 30))
        else:
            cap.grab()
        i += 1
    for r in rows:
        mk, cl = r["marks"], r["clipped_lobes"]
        print(f"{r['frame']}: marks L code {mk['left']['code']:.0f} R code {mk['right']['code']:.0f} "
              f"(R mark {mk['right']['distance_to_clipped_px']} px from clipped); clipped lobes "
              f"L {cl['left']['clipped_px']} R {cl['right']['clipped_px']} px; {r['split']}; "
              f"R mark {r['right_mark_beyond_clipped_edge_px']} px beyond the clipped edge")
    rec = run_record([MEASUREMENTS])
    rec.update(video=os.path.basename(a.video), video_sha256=sha256_file(a.video), clip_code=CLIP, box=BOX, frames=rows)
    write_json("ib6830_lobe_marks.json", rec)
    figure(rows, crops)


def figure(rows, crops):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    n = len(rows)
    cols = 4
    nr = -(-n // cols)
    fig, axs = plt.subplots(nr, cols, figsize=(15, 3.0 * nr))
    for ax in np.ravel(axs):
        ax.axis("off")
    for ax, r in zip(np.ravel(axs), rows):
        img, (ox, oy) = crops[r["frame"]]
        ax.imshow(img, cmap="gray", vmin=0, vmax=255, interpolation="nearest")
        for side in ("left", "right"):
            x, y = r["marks"][side]["xy"]
            ax.plot(x - ox, y - oy, "o", mfc="none", mec="#d62728", mew=1.6, ms=9)
            c = r["clipped_lobes"][side]["centroid_xy"]
            if c:
                ax.plot(c[0] - ox, c[1] - oy, "+", color="#1f77b4", mew=2, ms=11)
        mk = r["marks"]["right"]
        ax.set_title(f"frame {r['frame']}: right mark code {mk['code']:.0f}, "
                     f"{mk['distance_to_clipped_px']:.0f} px from clipped\n"
                     f"clipped lobes L {r['clipped_lobes']['left']['clipped_px']} / "
                     f"R {r['clipped_lobes']['right']['clipped_px']} px", fontsize=8)
    fig.suptitle("IB6830 glare: hand lobe marks of Measurements.json (red rings) against the clipped lobes "
                 "(code <= 2, blue crosses at their centroids)", fontsize=10)
    fig.tight_layout()
    os.makedirs(FIGURES, exist_ok=True)
    fig.savefig(os.path.join(FIGURES, "Fig9_LobeMarks.png"), dpi=130)


if __name__ == "__main__":
    main()
