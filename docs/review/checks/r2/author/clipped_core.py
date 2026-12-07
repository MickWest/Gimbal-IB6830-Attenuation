"""Clipped core of the IB6830 glare, frame by frame (code <= 2, black-hot): pixel count, rows and columns spanned.
Scratch check for the timeline measure."""
import cv2, numpy as np, csv, json, sys
from scipy.ndimage import label
V = "<videos>/Chilean Navy 13-51-55 from HD 1080p.mp4"
iv = json.load(open('data/geometry/ObservedHUDIntervals.json'))
mode = {}
for x in iv:
    for f in range(x['frame_start'], x['frame_end'] + 1):
        mode[f] = f"{x['mode']}{x['focal_mm'] or ''}"
a0, a1, step = int(sys.argv[1]), int(sys.argv[2]), int(sys.argv[3])
cap = cv2.VideoCapture(V)
i, last = 0, None
out = []
while i <= a1:
    if i >= a0 and (i - a0) % step == 0 and mode.get(i, '').startswith('IR') and mode[i] != 'IR27':
        ok, f = cap.read()
        g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        cx, cy = last if last else (959, 540)
        x0, y0 = max(cx - 150, 0), max(cy - 150, 0)
        sub = g[y0:cy + 150, x0:cx + 150]
        lab, n = label(sub <= 2)
        if n:
            sizes = np.bincount(lab.ravel())[1:]
            k = 1 + int(np.argmax(sizes))
            comp = lab == k
            ys, xs = np.nonzero(comp)
            last = (int(x0 + xs.mean()), int(y0 + ys.mean()))
            med = float(np.median(sub))
            out.append(dict(frame=i, mode=mode[i], clipped_px=int(comp.sum()), rows=int(np.ptp(ys) + 1), cols=int(np.ptp(xs) + 1),
                            x=last[0], y=last[1], sky=med))
        else:
            out.append(dict(frame=i, mode=mode[i], clipped_px=0, rows=0, cols=0, x=None, y=None, sky=float(np.median(sub))))
            last = None
    else:
        cap.grab()
    i += 1
for r in out:
    print(r['frame'], r['mode'], r['clipped_px'], r['rows'], r['cols'], round(r['sky'], 1))
json.dump(out, open(f'clipped_{a0}_{a1}.json', 'w'))
