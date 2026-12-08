#!/usr/bin/env python3
"""Size of the Gimbal glare, with the half-height estimator of the IB6830 measurements.

Run from the case root:  python3 work/attenuation/scripts/gimbal_blob.py [--frames DIR] [--name gimbal_blob]
Frames: 428 x 428 PNG crops of the sensor image, f0000.png-f1030.png; frames 2-1030 are measured (1,029 frames:
frames 0 and 1 are the same picture as frame 2). Default: data/frames_navair428, made from the
Navy release by frames_from_navair.py. The older case frames (~/sitrec-data/gimbal/frames/gimbal, through an H.264
copy) give a comparison run with --name gimbal_blob_caseframes. Writes results/<name>.csv and results/<name>.json.

Levels: each size is measured at 50 % (half height) and at 10 % of the peak contrast. For each level: the
area-equivalent diameter, the major and minor axes from the second moments (of the region's own pixels, divided by
n), the largest extent (Feret length: the distance between the two farthest pixel corners, as for IB6830; before
2026-12-07 the two farthest pixel centers plus one pixel, Codex review B4) and the long side of the axis-aligned box
(the measure of the IB6830 "whole_half_height_bbox_px"). The display level history is kept for each frame, because a
half-height size moves with the display level: the polarity change near frame 375 changes the display, not the source.
"background" and "peak_contrast" are in target-positive units c (c = g in white-hot, 255 - g in black-hot);
"background_raw" and "core_extreme_raw" are the raw display codes (the hottest pixel is the maximum code in
white-hot and the minimum in black-hot; before 2026-12-07 the black-hot values were given in c, Codex review B5).

For each frame: the target is the most extreme connected region near the image center (the pod tracks it). The
background level is the median of an annulus 40-60 px from the target; the signed contrast is |frame - background|
in the polarity of the display (white-hot before frame 375, black-hot after: the target is the extreme value). The
peak contrast is the 90th percentile of the contrast within 4 px of the target (a robust peak: one noisy pixel does
not set the level; Codex review B6). The half-height region is the connected set of pixels above half of the peak
contrast that contains the peak; its
equivalent diameter is 2 sqrt(area / pi) (the IB6830 "whole_half_height_equivalent_diameter_px"). Major and minor
axes come from the second moments of that region. A clipped core (contrast at the display limit) means the half-height
level is a lower limit of the true half-height level, so the size is an upper limit of the size of the unclipped
image at half height, and a lower limit of the size at the clip level.

A frame fails when its region at either level reaches the background annulus (40 px from the target): the level
then does not separate the target from its background. Failed frames stay in the CSV, marked, and are left out of
every statistic. In the Navy frames these are frames 371-374, the display switch (the background moves from 26 to
72 DN in four frames); the rule was written after Codex review B2 pointed at those frames.

Pixel scale: 0.35 deg across 428 source pixels (case default; GIMBAL_FOV_DEG overrides), 0.01427 mrad per pixel.
The video is a WMV copy of a display: the display chain blurs, so these are display sizes, not optical sizes.
"""
import argparse
import csv
import json
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, RESULTS, WORK, feret_corners, run_record  # noqa: E402

FOV_DEG = float(os.environ.get("GIMBAL_FOV_DEG", "0.35"))
MRAD_PER_PX = math.radians(FOV_DEG) * 1e3 / 428.0
POLARITY_CHANGE = 375
LEVELS = (0.5, 0.1)
ANNULUS = (40, 60)                 # px from the target: the background annulus


def region_sizes(reg):
    area = float(reg.sum())
    ys, xs = np.nonzero(reg)
    cov = np.cov(np.vstack([xs, ys]), bias=True) if area > 2 else np.eye(2)
    ev = np.sort(np.linalg.eigvalsh(cov))[::-1]
    feret = feret_corners(xs, ys)[0]
    return dict(area_px=area, d_eq_px=2 * math.sqrt(area / math.pi), major_px=4 * math.sqrt(max(ev[0], 0)),
                minor_px=4 * math.sqrt(max(ev[1], 0)), feret_px=feret,
                bbox_long_px=float(max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)))


def measure(path, frame):
    g = np.asarray(Image.open(path).convert("L"), dtype=float)
    white_hot = frame < POLARITY_CHANGE
    c = g if white_hot else 255.0 - g                       # target bright in c
    h, w = c.shape
    cy, cx = h // 2, w // 2
    win = c[cy - 60:cy + 60, cx - 60:cx + 60]
    sm = ndimage.uniform_filter(win, 5)
    py, px = np.unravel_index(np.argmax(sm), sm.shape)
    py, px = py + cy - 60, px + cx - 60
    yy, xx = np.mgrid[0:h, 0:w]
    rr = np.hypot(yy - py, xx - px)
    ann = (rr >= ANNULUS[0]) & (rr <= ANNULUS[1])
    bg = float(np.median(c[ann]))
    noise = float(1.4826 * np.median(np.abs(c[ann] - bg)))
    con = c - bg
    peak = float(np.percentile(con[rr <= 4], 90))
    out = dict(frame=frame, polarity="white-hot" if white_hot else "black-hot", x=int(px), y=int(py), background=bg,
               background_raw=bg if white_hot else 255.0 - bg, noise=noise, peak_contrast=peak, clip_contrast=255.0 - bg,
               failed=False)
    for lev in LEVELS:
        lab, _ = ndimage.label(con >= lev * peak)
        k = lab[py, px]
        if k == 0:
            k = lab[rr <= 4][np.argmax(con[rr <= 4])]
        reg = lab == k
        tag = f"L{int(round(lev * 100)):02d}"
        out["failed"] = out["failed"] or bool(rr[reg].max() >= ANNULUS[0])
        for key, v in region_sizes(reg).items():
            out[f"{tag}_{key}"] = v
            if key.endswith("_px") and key != "area_px":
                out[f"{tag}_{key[:-3]}_mrad"] = v * MRAD_PER_PX
        if lev == 0.5:
            clip_level = 255.0 - bg
            out["clipped_fraction"] = float(np.mean(con[reg] >= 0.98 * clip_level)) if clip_level > 0 else 0.0
            out["core_extreme_raw"] = float(g[reg].max() if white_hot else g[reg].min())   # the hottest raw code
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", default=os.environ.get("GIMBAL_FRAMES", os.path.join(DATA, "frames_navair428")))
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--name", default="gimbal_blob")
    a = ap.parse_args()
    rows = [measure(os.path.join(a.frames, f"f{f:04d}.png"), f) for f in range(2, 1031, a.step)]
    os.makedirs(RESULTS, exist_ok=True)
    with open(os.path.join(RESULTS, f"{a.name}.csv"), "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        for r in rows:
            wr.writerow({k: (f"{v:.5g}" if isinstance(v, float) else v) for k, v in r.items()})
    failed = [r["frame"] for r in rows if r["failed"]]
    good = [r for r in rows if not r["failed"]]
    print(f"{len(failed)} failed frames (the region reaches the background annulus): {failed}")
    summ, trend = {}, {}
    keys = [k for k in rows[0] if k.startswith("L") and not k.endswith("area_px")] + \
           ["clipped_fraction", "background", "background_raw", "peak_contrast", "core_extreme_raw"]
    for pol, sel in (("white-hot", lambda r: r["frame"] < POLARITY_CHANGE), ("black-hot", lambda r: r["frame"] >= POLARITY_CHANGE)):
        rr = [r for r in good if sel(r)]
        for k in keys:
            v = np.array([r[k] for r in rr])
            summ[f"{pol}_{k}"] = dict(median=float(np.median(v)), p10=float(np.percentile(v, 10)), p90=float(np.percentile(v, 90)))
            first, last = np.median(v[:50]), np.median(v[-50:])          # first and last 50 frames of the polarity
            trend[f"{pol}_{k}"] = dict(first50=float(first), last50=float(last), change=float(last / first - 1) if first else None)
    # the polarity change: 20 frames on each side (frames 355-374 and 376-395, less the failed frames); the source
    # does not change in 0.7 s
    jump = {}
    for k in keys:
        b = np.median([r[k] for r in good if 355 <= r["frame"] < POLARITY_CHANGE])
        c = np.median([r[k] for r in good if POLARITY_CHANGE < r["frame"] <= 395])
        jump[k] = dict(before=float(b), after=float(c), change=float(c / b - 1) if b else None)
    for k, v in summ.items():
        if "mrad" in k or "clipped" in k or "raw" in k or "contrast" in k:
            t = trend[k]
            print(f"{k:34s} median {v['median']:.4g}  p10 {v['p10']:.4g}  p90 {v['p90']:.4g}  "
                  f"first50 {t['first50']:.4g} last50 {t['last50']:.4g}")
    for k, v in jump.items():
        if "_px" in k and "mrad" not in k:
            print(f"polarity change {k:20s} {v['before']:.2f} -> {v['after']:.2f} ({v['change']:+.1%})")
    rec = run_record()
    fr = os.path.abspath(a.frames)
    rec["frames_folder"] = os.path.relpath(fr, WORK) if fr.startswith(WORK + os.sep) else os.path.basename(fr)
    rec["frame_hashes_sample"] = {f"f{f:04d}.png": __import__("hashlib").sha256(open(os.path.join(a.frames, f"f{f:04d}.png"), "rb").read()).hexdigest()
                                  for f in (2, 372, 1030)}
    with open(os.path.join(RESULTS, f"{a.name}.json"), "w") as fh:
        json.dump(dict(run=rec, mrad_per_px=MRAD_PER_PX, fov_deg=FOV_DEG, levels=LEVELS, n_frames=len(good),
                       n_measured=len(rows), failed_frames=failed, jump_window=dict(
                           before=[f for f in range(355, POLARITY_CHANGE) if f not in failed],
                           after=[f for f in range(POLARITY_CHANGE + 1, 396) if f not in failed]),
                       summary=summ, trend=trend, polarity_change=jump), fh, indent=1)


if __name__ == "__main__":
    main()
