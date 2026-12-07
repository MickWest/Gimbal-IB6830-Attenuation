#!/usr/bin/env python3
"""Measure Marik von Rennenkampff's Gimbal-glare figure (X post 1689394719980437504) with the same measure as the frames.

The figure shows the Gimbal glare enlarged and an F/A-18 icon. The post says that the glare is "three-plus times longer
than the wingspan of an F/A-18" at 30 NM. This script measures, in the figure, the longest extent (Feret length) of
the glare region at 50 %, 25 % and 10 % of the glare's own plateau above the black background, in icon wingspans.
It then gives the same ratio for the Navy-release frames (results/gimbal_blob.json, white-hot, the same Feret length)
for an F/A-18E/F (13.62 m) at 30 NM and a field of view of 0.35 deg over 428 px. If the two ratios differ by the same
factor at each level, the difference is a scale, not a threshold.

Run from the case root after gimbal_blob.py:
    python3 work/attenuation/scripts/marik_figure.py --image <path to 1689394719980437504_0.jpg>
The image is in the case's archive of the posts (source/attenuation/x-mvonren-20261206/capture_visibility/media/).
Writes results/marik_figure.json.

Fixed choices, read from the picture once: the icon box (x 786-1158, y 531-669; the blob centre under it is filled
with the median of the rows just above and below the box), and the inset at the lower right (x >= 1445, y >= 655),
which is set to zero. The script stops if the image size or the icon's wing row differs from these.
"""
import argparse
import hashlib
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import NM, RESULTS, write_json  # noqa: E402

ICON = (531, 669, 786, 1158)                    # y0, y1, x0, x1
INSET = (655, 1445)                             # y, x: lower-right inset starts here
FA18_SPAN_M = 13.62
RANGE_NM = 30.0
FOV_DEG, FRAME_PX = 0.35, 428


def feret(mask, seed):
    lab, _ = ndimage.label(mask)
    k = lab[seed]
    ys, xs = np.nonzero(lab == k)
    pts = np.c_[xs, ys].astype(float)
    pts -= pts.mean(0)
    best = (0.0, 0.0)
    for ang in np.arange(0.0, 180.0, 0.25):
        u = np.array([math.cos(math.radians(ang)), math.sin(math.radians(ang))])
        p = pts @ u
        if p.max() - p.min() + 1 > best[0]:
            best = (float(p.max() - p.min() + 1), float(ang))
    h, w = mask.shape
    touches = bool(xs.min() == 0 or ys.min() == 0 or xs.max() == w - 1 or ys.max() == h - 1)
    return dict(area_px=int(len(xs)), feret_px=best[0], feret_angle_deg=best[1], touches_edge=touches)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--image", required=True)
    a = ap.parse_args()
    raw = open(a.image, "rb").read()
    im = np.asarray(Image.open(a.image).convert("L"), float)
    if im.shape != (1200, 1920):
        raise SystemExit(f"image is {im.shape}, not 1200 x 1920: the fixed boxes do not apply")
    y0, y1, x0, x1 = ICON
    box = im[y0:y1, x0:x1]
    row = int(np.argmax([np.sum(box[r] > 200) for r in range(box.shape[0])]))
    cols = np.where(box[row] > 150)[0]
    span_px = int(cols.max() - cols.min() + 1)
    if not (95 <= row <= 105 and span_px >= 360):
        raise SystemExit(f"icon wing row {row}, span {span_px}: not the expected figure")
    ring = np.concatenate([im[y0 - 6:y0 - 2, x0:x1].ravel(), im[y1 + 2:y1 + 6, x0:x1].ravel()])
    plateau = float(np.median(ring))
    bg = float(np.median(im[20:50, 20:300]))
    work = im.copy()
    work[y0:y1, x0:x1] = plateau
    work[INSET[0]:, INSET[1]:] = 0
    seed = ((y0 + y1) // 2, (x0 + x1) // 2)
    levels = {}
    for frac in (0.5, 0.25, 0.1):
        r = feret(work >= bg + frac * (plateau - bg), seed)
        r["icon_wingspans"] = r["feret_px"] / span_px
        levels[f"L{int(frac * 100):02d}"] = r
    # the frames, with the same measure
    import json
    B = json.load(open(os.path.join(RESULTS, "gimbal_blob.json")))
    mrad_px = B["mrad_per_px"]
    jet_px = FA18_SPAN_M / (RANGE_NM * NM) * 1e3 / mrad_px
    frames = {}
    for lev in ("L50", "L10"):
        s = B["summary"][f"white-hot_{lev}_feret_px"]
        frames[lev] = dict(feret_px_median=s["median"], feret_px_p10=s["p10"], feret_px_p90=s["p90"],
                           jet_wingspans_median=s["median"] / jet_px)
    ratio = {lev: levels[lev]["icon_wingspans"] / frames[lev]["jet_wingspans_median"] for lev in ("L50", "L10")}
    out = dict(image=os.path.basename(a.image), image_sha256=hashlib.sha256(raw).hexdigest(), icon_box_y0_y1_x0_x1=ICON,
               icon_wing_row=y0 + row, icon_span_px=span_px, plateau=plateau, background=bg, figure_levels=levels,
               frames_white_hot=frames, jet_px_in_frames=jet_px, assumptions=dict(fa18_span_m=FA18_SPAN_M, range_nm=RANGE_NM,
                                                                                 fov_deg=FOV_DEG, frame_px=FRAME_PX),
               figure_over_frames=ratio)
    write_json("marik_figure.json", out)
    for lev, r in levels.items():
        print(f"figure {lev}: Feret {r['feret_px']:.0f} px = {r['icon_wingspans']:.2f} icon wingspans")
    for lev, r in frames.items():
        print(f"frames {lev}: Feret {r['feret_px_median']:.1f} px = {r['jet_wingspans_median']:.2f} F/A-18E/F wingspans at "
              f"{RANGE_NM:.0f} NM (jet {jet_px:.1f} px); figure / frames {ratio[lev]:.2f}")


if __name__ == "__main__":
    main()
