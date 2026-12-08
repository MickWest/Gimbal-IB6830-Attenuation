#!/usr/bin/env python3
"""Fit unresolved sources at KNOWN relative places, blurred by ONE shared kernel, to a clipped glare in a frame.

What it is for: a glare made by several sources that the camera does not resolve one by one (the engines of an
aircraft, the lights of a formation). With the places of the sources fixed by geometry, the fit gives the kernel (the
glare that ONE source makes on that camera and display) and the amplitudes. From them it gives the size of the glare
at a chosen display level for: one source alone; all the sources together at ONE place (the glare with the layout
taken out, which is what a camera shows of a source whose parts are much closer together, such as the two engines of a
fighter); and the sources at their places (the model of the measured glare, a check against the data).

Model (display domain, a linear display law is assumed; the caller gives the contrast, hot positive):
  model(x, y) = sum_k A_g(k) K(x - x0 - sx_k', y - y0 - sy_k') + b0,     shown as min(model, C)
  K, peak 1: Moffat (1 + (u/ax)^2 + (v/ay)^2)^(-beta), or Gaussian exp(-(u/ax)^2 / 2 - (v/ay)^2 / 2), where (u, v) are the
     image axes turned by theta (fixed at 0 unless --free-theta: image x right, y down).
  (sx_k', sy_k'): the source places from the caller (px, image x right and y down), turned by a free roll phi about
     their mean (with --free-roll), and multiplied by a free scale (with --free-scale; a check of the geometry).
  A_g: one amplitude for each group of sources (--groups; default one group).
  C: the clip level of each pixel, in contrast (for black-hot: background - clip code).
Residual of each pixel inside the fit radius that the caller keeps (no symbology): (min(model, C) - min(data, C)) /
sky noise. So a clipped pixel says only that the signal reached the clip level (it is censored), and a pixel below the
clip level is fitted as it is. The values are bounded (center within a third of the fit radius, widths 0.3 px to three
fit radii, roll within 20 degrees, scale 0.7-1.3); a fit that ends on a bound lists it in "at_bound" (a sign that the
model does not describe the frame, for example a trail in the fit disk: leave such pixels out with mask_extra). Fits start from several kernels and amplitudes, and every start is reported. The formal
errors of one frame are too small (neighbor pixels share codec and display blur); use the spread over frames.

The single-source size inside a clipped glare is an EXTRAPOLATION when the single source's level-L contour lies inside
the clipped core of the whole glare (the data never show it): it rests on the kernel shape. Compare it between kernel
families (moffat, gaussian) before you use it. The size of all sources at one place reaches farther out, where the data
constrain the kernel better.

Usage:
  python3 -I MultiSourceGlareFit.py --selftest
  python3 -I MultiSourceGlareFit.py fit --image frame.png --polarity black-hot --clip-code 2 --center 990,566 \
      --sources "-11.4,-0.4;-5.6,0;5.6,0;12.3,-0.4" [--groups 0,0,1,1] [--kernel moffat|gaussian] [--level 0.5] \
      [--r-fit 30] [--annulus 55,95] [--mask "917,532,950,548;..."] [--max-code 250] [--out fit.json]
  (an image is a grayscale PNG or a .npy array of display codes; --sources-m "lat,up;..." with --mrad-per-px and
  --range-m gives the places in meters across the line of sight instead of pixels: x right, y UP.)
Library: background_contrast(...) and fit_glare(...) (see their docstrings); sizes_at_level(...).
Written 2026-12-08 for the Gimbal attenuation case (IB6830: four A340-600 engines); reusable for any glare of a few
sources at known places.
"""
import argparse
import json
import math
import sys

import numpy as np

LEVEL = 0.5


# ------------------------------------------------------------------------------------------------ background
def background_contrast(gray, center, polarity="black-hot", clip_code=2, annulus=(55.0, 95.0), valid=None, order=2,
                        exclude=None, half=None):
    """Background, contrast and clip level around a glare.

    gray: 2-D array of display codes. center: (x, y) px. A quadratic (order 2) or plane (order 1) background is fitted
    to the valid pixels of the annulus, with 3-sigma clipping (4 passes); exclude: an optional boolean array of pixels
    to leave out of it (a trail). Returns a dict: x0, y0 (origin of the crop), contrast (hot positive), clip (contrast
    of the clip level of each pixel), clipped (boolean), valid, sky_sigma, background (the fitted codes), C0 (clip level
    at the center). half: half size of the crop (default annulus[1] + 2)."""
    half = int(half or annulus[1] + 2)
    cx, cy = int(round(center[0])), int(round(center[1]))
    y0, x0 = max(cy - half, 0), max(cx - half, 0)
    a = np.asarray(gray, float)[y0:cy + half + 1, x0:cx + half + 1]
    v = np.ones(a.shape, bool) if valid is None else np.asarray(valid, bool)[y0:cy + half + 1, x0:cx + half + 1]
    yy, xx = np.indices(a.shape)
    X, Y = (xx + x0 - center[0]) / 100.0, (yy + y0 - center[1]) / 100.0
    rr = np.hypot(X, Y) * 100.0
    m = (rr > annulus[0]) & (rr < annulus[1]) & v
    if exclude is not None:
        m &= ~np.asarray(exclude, bool)[y0:cy + half + 1, x0:cx + half + 1]
    basis = [np.ones_like(X), X, Y] + ([X * X, X * Y, Y * Y] if order >= 2 else [])
    basis = np.array(basis)
    use = m.copy()
    sig = 1.0
    for _ in range(4):
        coef = np.linalg.lstsq(basis[:, use].T, a[use], rcond=None)[0]
        bg = np.einsum("i,iyx->yx", coef, basis)
        res = a - bg
        sig = 1.4826 * float(np.median(np.abs(res[use] - np.median(res[use]))))
        use = m & (np.abs(res) < max(3 * sig, 3.0))
    if polarity == "black-hot":
        contrast, clip = bg - a, bg - clip_code
        clipped = a <= clip_code
    else:
        contrast, clip = a - bg, (255.0 - clip_code) - bg
        clipped = a >= 255 - clip_code
    c_ = (int(round(center[1])) - y0, int(round(center[0])) - x0)
    return dict(x0=x0, y0=y0, contrast=contrast, clip=clip, clipped=clipped, valid=v, sky_sigma=max(sig, 0.5),
                background=bg, C0=float(clip[c_]), polarity=polarity, clip_code=clip_code, annulus=list(annulus))


# ------------------------------------------------------------------------------------------------ the model
def kernel(du, dv, ax, ay, beta, kind):
    q = (du / ax) ** 2 + (dv / ay) ** 2
    if kind == "gaussian":
        return np.exp(-0.5 * q)
    return (1.0 + q) ** (-beta)


class _Model:
    def __init__(self, sources, groups, kind, free_theta, free_roll, free_scale, oversample):
        self.s = np.asarray(sources, float)
        self.s_mean = self.s.mean(0)
        self.g = np.asarray(groups, int)
        self.ng = int(self.g.max()) + 1
        self.kind, self.ft, self.fr, self.fs = kind, free_theta, free_roll, free_scale
        o = (np.arange(oversample) + 0.5) / oversample - 0.5
        self.sub = np.array([(a, b) for a in o for b in o])
        names = ["x0", "y0", "ln_ax", "ln_ay"] + (["ln_beta_m05"] if kind == "moffat" else [])
        names += (["theta"] if free_theta else []) + (["phi"] if free_roll else []) + (["ln_scale"] if free_scale else [])
        names += [f"ln_A{g}" for g in range(self.ng)] + ["b0"]
        self.names = names

    def unpack(self, p):
        d = dict(zip(self.names, p))
        out = dict(x0=d["x0"], y0=d["y0"], ax=math.exp(d["ln_ax"]), ay=math.exp(d["ln_ay"]),
                   beta=0.5 + math.exp(d["ln_beta_m05"]) if self.kind == "moffat" else None,
                   theta=d.get("theta", 0.0), phi=d.get("phi", 0.0), scale=math.exp(d.get("ln_scale", 0.0)),
                   A=[math.exp(d[f"ln_A{g}"]) for g in range(self.ng)], b0=d["b0"])
        return out

    def places(self, q):
        c, s = math.cos(q["phi"]), math.sin(q["phi"])
        d = (self.s - self.s_mean) * q["scale"]
        return self.s_mean * q["scale"] + np.stack([c * d[:, 0] - s * d[:, 1], s * d[:, 0] + c * d[:, 1]], 1)

    def image(self, q, X, Y, amps=None, places=None):
        pl = self.places(q) if places is None else places
        A = [q["A"][g] for g in self.g] if amps is None else amps
        ct, st = math.cos(q["theta"]), math.sin(q["theta"])
        m = np.zeros_like(X, float)
        for (ox, oy) in self.sub:
            for (sx, sy), a in zip(pl, A):
                dx, dy = X + ox - q["x0"] - sx, Y + oy - q["y0"] - sy
                du, dv = ct * dx + st * dy, -st * dx + ct * dy
                m += a * kernel(du, dv, q["ax"], q["ay"], q["beta"], self.kind)
        return m / len(self.sub) + q["b0"]


def fit_glare(bc, center, sources_px, groups=None, kind="moffat", r_fit=30.0, level=LEVEL, free_theta=False,
              free_roll=True, free_scale=False, oversample=2, starts=None, mask_extra=None):
    """Fit the model to the contrast of background_contrast() (bc).

    center: (x, y) px, the first guess of the place that the source offsets are measured from. sources_px: (n, 2)
    offsets (x right, y down) px. groups: one integer per source (sources of a group share an amplitude). r_fit: radius
    (px) of the fit disk about center. mask_extra: a boolean array of the crop's shape, True = leave the pixel out.
    Returns a dict with the best fit, every start, the sizes at the level (sizes_at_level) and the model's own
    measured region against the data's."""
    from scipy.optimize import least_squares
    src = np.asarray(sources_px, float)
    groups = [0] * len(src) if groups is None else list(groups)
    M = _Model(src, groups, kind, free_theta, free_roll, free_scale, oversample)
    H, W = bc["contrast"].shape
    yy, xx = np.indices((H, W))
    X, Y = xx + bc["x0"], yy + bc["y0"]
    keep = bc["valid"] & (np.hypot(X - center[0], Y - center[1]) <= r_fit)
    if mask_extra is not None:
        keep &= ~mask_extra
    Xk, Yk = X[keep].astype(float), Y[keep].astype(float)
    data = np.minimum(bc["contrast"][keep], bc["clip"][keep])
    clipk = bc["clip"][keep]
    sig = bc["sky_sigma"]
    C0 = bc["C0"]

    def resid(p):
        q = M.unpack(p)
        return (np.minimum(M.image(q, Xk, Yk), clipk) - data) / sig

    if starts is None:
        starts = []
        widths = (1.5, 3.0, 6.0)
        amps = (2.0, 8.0, 40.0)
        betas = (1.5, 3.0) if kind == "moffat" else (None,)
        for w_ in widths:
            for a_ in amps:
                for b_ in betas:
                    starts.append(dict(ax=w_, ay=w_, A=a_, beta=b_))
    # bounds: center within a third of the fit radius, widths 0.3 px to 3 fit radii, beta 0.8-50, roll within 20 deg,
    # scale 0.7-1.3, amplitudes 0.05-10^4 clip levels, offset within half a clip level
    dc = max(8.0, r_fit / 3.0)
    lim = {"x0": (center[0] - dc, center[0] + dc), "y0": (center[1] - dc, center[1] + dc),
           "ln_ax": (math.log(0.3), math.log(3 * r_fit)), "ln_ay": (math.log(0.3), math.log(3 * r_fit)),
           "ln_beta_m05": (math.log(0.3), math.log(50.0)), "theta": (-math.pi / 2, math.pi / 2),
           "phi": (-math.radians(20), math.radians(20)), "ln_scale": (math.log(0.7), math.log(1.3)),
           "b0": (-0.5 * C0, 0.5 * C0)}
    lo = np.array([lim.get(n, (math.log(0.05 * C0), math.log(1e4 * C0)))[0] for n in M.names])
    hi = np.array([lim.get(n, (math.log(0.05 * C0), math.log(1e4 * C0)))[1] for n in M.names])
    rows = []
    for st in starts:
        p0 = [center[0], center[1], math.log(st["ax"]), math.log(st["ay"])]
        if kind == "moffat":
            p0.append(math.log(st["beta"] - 0.5))
        p0 += ([0.0] if free_theta else []) + ([0.0] if free_roll else []) + ([0.0] if free_scale else [])
        p0 += [math.log(st["A"] * C0)] * M.ng + [0.0]
        p0 = np.clip(np.array(p0, float), lo + 1e-9, hi - 1e-9)
        try:
            r = least_squares(resid, p0, x_scale="jac", max_nfev=2000, bounds=(lo, hi))
        except Exception as e:                                           # a start that fails is reported, not hidden
            rows.append(dict(start=st, ok=False, error=str(e)))
            continue
        q = M.unpack(r.x)
        at = [n for n, v, a, b in zip(M.names, r.x, lo, hi) if min(v - a, b - v) < 1e-6 * max(1.0, abs(b - a))]
        rows.append(dict(start=st, ok=bool(r.success), cost=float(2 * r.cost), n=int(keep.sum()), p=r.x.tolist(),
                         fit=q, at_bound=at, sizes=sizes_at_level(q, kind, C0, level, len(src), groups)))
    good = [r for r in rows if r.get("cost") is not None]
    if not good:
        raise RuntimeError("no start converged")
    best = min(good, key=lambda r: r["cost"])
    q = best["fit"]
    r = least_squares(resid, np.array(best["p"]), x_scale="jac", max_nfev=1, bounds=(lo, hi))   # Jacobian at the best
    J = r.jac
    try:
        cov = np.linalg.inv(J.T @ J) * max(best["cost"] / max(best["n"] - len(best["p"]), 1), 1.0)
        formal = dict(zip(M.names, np.sqrt(np.diag(cov)).tolist()))
    except np.linalg.LinAlgError:
        formal = None
    near = [x for x in good if x["cost"] <= best["cost"] + 4.0]
    res_img = np.full(bc["contrast"].shape, np.nan)
    res_img[keep] = resid(np.array(best["p"])) * sig
    # the measured region at the level, on the data and on the model (same pixels, same rule)
    mod_full = M.image(q, X.astype(float), Y.astype(float))
    lev = level * C0
    reg_data = _region(np.minimum(bc["contrast"], bc["clip"]) >= lev, bc["valid"], center, bc["x0"], bc["y0"])
    reg_model = _region(np.minimum(mod_full, bc["clip"]) >= lev, bc["valid"], center, bc["x0"], bc["y0"])
    out = dict(kind=kind, level=level, C0=C0, sky_sigma=sig, r_fit=r_fit, n_pixels=int(keep.sum()),
               n_clipped=int((keep & bc["clipped"]).sum()), sources_px=src.tolist(), groups=groups,
               best=dict(cost=best["cost"], chi2_per_pixel=best["cost"] / best["n"], fit=q, sizes=best["sizes"],
                         at_bound=best["at_bound"],
                         places_px=M.places(q).tolist(), formal_1sigma=formal),
               starts_within_dchi2_4=len(near), starts=len(rows),
               spread_within_dchi2_4={k: [min(x["sizes"][k] for x in near), max(x["sizes"][k] for x in near)]
                                      for k in ("one_source_width_px", "one_source_height_px", "one_source_d_eq_px",
                                                "all_at_one_place_width_px", "all_at_one_place_height_px",
                                                "all_at_one_place_d_eq_px")},
               region_data=reg_data, region_model=reg_model, all_starts=rows)
    out["_images"] = dict(model=np.minimum(mod_full, bc["clip"]), residual=res_img, keep=keep)
    return out


def _region(mask, valid, center, x0, y0):
    """The connected region of mask that holds the pixel nearest the center (else the largest part): pixel count,
    area-equivalent diameter, box width and height (px), largest caliper length between pixel corners."""
    from scipy.ndimage import label
    from scipy.spatial import ConvexHull
    lab, n = label(mask & valid)
    if n == 0:
        return dict(pixels=0)
    cy, cx = int(round(center[1])) - y0, int(round(center[0])) - x0
    k = lab[cy, cx] if 0 <= cy < lab.shape[0] and 0 <= cx < lab.shape[1] else 0
    if k == 0:
        k = 1 + int(np.argmax(np.bincount(lab.ravel())[1:]))
    ys, xs = np.nonzero(lab == k)
    pts = np.concatenate([np.stack([xs + dx, ys + dy], 1) for dx in (-.5, .5) for dy in (-.5, .5)]).astype(float)
    try:
        pts = pts[ConvexHull(pts).vertices]
    except Exception:
        pass
    d = np.sqrt(((pts[:, None, :] - pts[None, :, :]) ** 2).sum(-1))
    return dict(pixels=int(xs.size), d_eq_px=float(2 * math.sqrt(xs.size / math.pi)),
                width_px=int(xs.max() - xs.min() + 1), height_px=int(ys.max() - ys.min() + 1), feret_px=float(d.max()))


def sizes_at_level(q, kind, C0, level, n_sources, groups):
    """Closed-form sizes of the level contour (level x C0) of ONE source (amplitude of its group; the mean over groups is
    also given) and of ALL sources at one place (the sum of the amplitudes). Width and height along the kernel axes u, v
    (image x and y when theta = 0), area-equivalent diameter. A source whose amplitude is below the level has size 0."""
    A_src = [q["A"][g] for g in groups]
    A_one = float(np.mean(A_src))
    A_all = float(np.sum(A_src))

    def semi(A):
        t = A / (level * C0)
        if t <= 1:
            return 0.0, 0.0
        f = math.sqrt(2 * math.log(t)) if kind == "gaussian" else math.sqrt(t ** (1.0 / q["beta"]) - 1.0)
        return q["ax"] * f, q["ay"] * f

    a1, b1 = semi(A_one)
    aa, ba = semi(A_all)
    return dict(one_source_amplitude_over_C0=A_one / C0, all_amplitude_over_C0=A_all / C0,
                one_source_width_px=2 * a1, one_source_height_px=2 * b1, one_source_d_eq_px=2 * math.sqrt(a1 * b1),
                all_at_one_place_width_px=2 * aa, all_at_one_place_height_px=2 * ba,
                all_at_one_place_d_eq_px=2 * math.sqrt(aa * ba))


def strip_images(res):
    """The fit result without its image arrays and with the starts made small, for a JSON file."""
    r = {k: v for k, v in res.items() if k != "_images"}
    r["all_starts"] = [dict(start=x["start"], cost=x.get("cost"), ok=x.get("ok"),
                            sizes={k: x["sizes"][k] for k in ("one_source_width_px", "one_source_height_px",
                                                              "all_at_one_place_width_px", "all_at_one_place_height_px")}
                            if "sizes" in x else None) for x in res["all_starts"]]
    return r


# ------------------------------------------------------------------------------------------------ self-test
def _synthetic(src, kind, ax, ay, beta, A_over_C, bg=222.0, noise=3.9, seed=1, size=201, center=(100.3, 100.6)):
    rng = np.random.default_rng(seed)
    yy, xx = np.indices((size, size)).astype(float)
    m = np.zeros((size, size))
    for (sx, sy) in src:
        m += kernel(xx - center[0] - sx, yy - center[1] - sy, ax, ay, beta, kind)
    C = bg - 0.0
    code = bg - A_over_C * C * m + rng.normal(0, noise, m.shape)
    return np.clip(np.round(code), 0, 255), center


def selftest():
    ok = True
    src = [(-11.2, -0.4), (-5.5, 0.0), (5.5, 0.0), (12.2, -0.4)]            # IB6830-like layout at 675 mm (px)
    cases = [("moffat", 2.0, 4.0, 2.5, 6.0), ("gaussian", 2.5, 4.5, None, 6.0), ("moffat", 3.0, 3.0, 1.8, 20.0)]
    for kind, ax, ay, beta, AC in cases:
        g, c = _synthetic(src, kind, ax, ay, beta, AC)
        bc = background_contrast(g, c, "black-hot", clip_code=2)
        res = fit_glare(bc, (c[0] + 1.0, c[1] - 1.0), src, kind=kind, r_fit=35,
                        starts=[dict(ax=2.0, ay=2.0, A=5.0, beta=2.0), dict(ax=5.0, ay=5.0, A=30.0, beta=3.0)])
        truth = sizes_at_level(dict(A=[AC * bc["C0"]], ax=ax, ay=ay, beta=beta), kind, bc["C0"], LEVEL, 4, [0, 0, 0, 0])
        b = res["best"]["sizes"]
        for k in ("one_source_width_px", "one_source_height_px", "all_at_one_place_width_px", "all_at_one_place_height_px"):
            e = b[k] / truth[k] - 1
            good = abs(e) < 0.05
            ok &= good
            print(f"selftest {kind:8s} {k:28s} fit {b[k]:6.2f} truth {truth[k]:6.2f}  {e:+.3f}  {'ok' if good else 'FAIL'}")
        good = res["region_model"]["pixels"] and abs(res["region_model"]["pixels"] / res["region_data"]["pixels"] - 1) < 0.05
        ok &= bool(good)
        print(f"selftest {kind:8s} model region {res['region_model']['pixels']} px against data {res['region_data']['pixels']} px "
              f"{'ok' if good else 'FAIL'}; chi2/pixel {res['best']['chi2_per_pixel']:.2f}")
    # power: a wrong layout (the pairs at half their spacing) must fit worse
    g, c = _synthetic(src, "moffat", 2.0, 4.0, 2.5, 6.0)
    bc = background_contrast(g, c, "black-hot", clip_code=2)
    st = [dict(ax=2.0, ay=2.0, A=5.0, beta=2.0), dict(ax=5.0, ay=5.0, A=30.0, beta=3.0)]
    right = fit_glare(bc, c, src, r_fit=35, starts=st)["best"]["cost"]
    wrong = fit_glare(bc, c, [(x * 0.5, y) for x, y in src], r_fit=35, starts=st)["best"]["cost"]
    good = wrong > right + 100
    ok &= good
    print(f"selftest power: chi2 true layout {right:.0f}, layout at half spacing {wrong:.0f}  {'ok' if good else 'FAIL'}")
    print("SELFTEST", "PASS" if ok else "FAIL")
    return ok


# ------------------------------------------------------------------------------------------------ command line
def _read_image(path):
    if path.endswith(".npy"):
        return np.load(path).astype(float)
    try:
        from PIL import Image
        a = np.asarray(Image.open(path).convert("L"), float)
    except ImportError:
        import matplotlib.image as mpimg
        a = mpimg.imread(path)
        a = (a[..., :3].mean(-1) if a.ndim == 3 else a) * (255.0 if a.max() <= 1.0 else 1.0)
    return a


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    f = sub.add_parser("fit", help="fit one frame")
    f.add_argument("--image", required=True)
    f.add_argument("--polarity", choices=("black-hot", "white-hot"), default="black-hot")
    f.add_argument("--clip-code", type=float, default=2.0)
    f.add_argument("--center", required=True, help="x,y px")
    f.add_argument("--sources", help="x,y;x,y;... px from the center (x right, y down)")
    f.add_argument("--sources-m", help="right,up;... meters across the line of sight (with --mrad-per-px, --range-m)")
    f.add_argument("--mrad-per-px", type=float)
    f.add_argument("--range-m", type=float)
    f.add_argument("--groups", help="one integer per source; sources of a group share an amplitude")
    f.add_argument("--kernel", choices=("moffat", "gaussian"), default="moffat")
    f.add_argument("--level", type=float, default=LEVEL)
    f.add_argument("--r-fit", type=float, default=30.0)
    f.add_argument("--annulus", default="55,95")
    f.add_argument("--mask", help="boxes x0,y0,x1,y1;... to leave out (symbology)")
    f.add_argument("--max-code", type=float, default=None, help="leave out pixels above this code (bright symbology)")
    f.add_argument("--no-roll", action="store_true")
    f.add_argument("--free-theta", action="store_true")
    f.add_argument("--free-scale", action="store_true")
    f.add_argument("--out")
    a = ap.parse_args(argv)
    if a.selftest:
        return 0 if selftest() else 1
    if a.cmd != "fit":
        ap.print_help()
        return 2
    g = _read_image(a.image)
    valid = np.ones(g.shape, bool)
    for box in (a.mask or "").split(";"):
        if box.strip():
            x0, y0, x1, y1 = (int(v) for v in box.split(","))
            valid[y0:y1 + 1, x0:x1 + 1] = False
    if a.max_code is not None:
        valid &= g <= a.max_code
    c = tuple(float(v) for v in a.center.split(","))
    if a.sources:
        src = [tuple(float(v) for v in s.split(",")) for s in a.sources.split(";")]
    elif a.sources_m and a.mrad_per_px and a.range_m:
        k = 1e3 / a.range_m / a.mrad_per_px
        src = [(float(s.split(",")[0]) * k, -float(s.split(",")[1]) * k) for s in a.sources_m.split(";")]
    else:
        ap.error("give --sources, or --sources-m with --mrad-per-px and --range-m")
    groups = [int(v) for v in a.groups.split(",")] if a.groups else None
    bc = background_contrast(g, c, a.polarity, a.clip_code, tuple(float(v) for v in a.annulus.split(",")), valid)
    res = fit_glare(bc, c, src, groups, a.kernel, a.r_fit, a.level, a.free_theta, not a.no_roll, a.free_scale)
    b = res["best"]
    print(json.dumps(dict(fit=b["fit"], sizes=b["sizes"], chi2_per_pixel=b["chi2_per_pixel"],
                          region_data=res["region_data"], region_model=res["region_model"],
                          spread=res["spread_within_dchi2_4"]), indent=1))
    if a.out:
        with open(a.out, "w") as fh:
            json.dump(strip_images(res), fh, indent=1, default=float)
    return 0


if __name__ == "__main__":
    sys.exit(main())
