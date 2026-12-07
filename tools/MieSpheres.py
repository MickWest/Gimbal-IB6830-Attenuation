#!/usr/bin/env python3
"""Mie extinction of spheres, and the bulk mass extinction of a lognormal size distribution of ice or water.

    python3 -I private/probes/MieSpheres.py --selftest
    python3 -I private/probes/MieSpheres.py table --nk FILE.yml --reff 1,3,10 [--sigma-g 1.5] [--um 3,5]

Import it from a case script (it has a main guard): `mie_q(m, x)`, `read_nk(path)`, `mass_extinction(lam_um, n, k,
r_eff_um, sigma_g, rho)`.

MIE. The Bohren and Huffman (1983) BHMIE series (downward recurrence for the log derivative), vectorized over size
parameter. Returns the extinction and scattering efficiencies and the asymmetry parameter. Checked against the
book's example (m = 1.55, x = 5.213: Qext = Qsca = 3.10543), the large-sphere limit Qext -> 2, and the small-sphere
absorption limit Qabs = 4 x Im((m^2 - 1)/(m^2 + 2)).

BULK. A lognormal number distribution n(r) with geometric width sigma_g; the effective radius r_eff = (integral r^3
n) / (integral r^2 n) = r_g exp(2.5 ln^2 sigma_g). Mass extinction coefficient beta = integral pi r^2 Qext n dr /
integral (4/3) pi r^3 rho n dr (m^2 per kg of condensate); a layer with water path W (kg m-2) has optical depth
beta W. For a point source seen through a narrow field of view, extinction (not absorption alone) is the loss: the
light scattered by particles larger than the wavelength leaves at angles near lambda / (2 r), far wider than a pixel.

INDEX. `read_nk` reads a refractiveindex.info YAML table (wavelength um, n, k), for example Warren and Brandt (2008)
ice, database/data/main/H2O/nk/Warren-2008.yml (public domain, CC0).
"""
import argparse
import math
import re
import sys

import numpy as np


def mie_q(m, x):
    """Qext, Qsca, g for complex index m (k > 0 absorbing) and size parameters x (array)."""
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        # the upward recurrence of psi and chi overflows for small x beyond its own last term; those terms are masked
        return _mie_q(m, x)


def _mie_q(m, x):
    x = np.atleast_1d(np.asarray(x, float))
    m = complex(m)
    nstop = int(np.max(x) + 4 * np.max(x) ** (1 / 3) + 2)
    nmx = int(max(nstop, np.max(np.abs(m * x)))) + 16
    y = m * x
    # log derivative D_n(y), downward recurrence
    D = np.zeros((nmx + 1, x.size), complex)
    for n in range(nmx, 0, -1):
        D[n - 1] = n / y - 1.0 / (D[n] + n / y)
    psi0, psi1 = np.cos(x), np.sin(x)
    chi0, chi1 = -np.sin(x), np.cos(x)
    xi1 = psi1 - 1j * chi1
    qext = np.zeros(x.size)
    qsca = np.zeros(x.size)
    gsum = np.zeros(x.size)
    an1 = bn1 = None
    for n in range(1, nstop + 1):
        live = n <= (x + 4 * x ** (1 / 3) + 2)
        psi = (2 * n - 1) * psi1 / x - psi0
        chi = (2 * n - 1) * chi1 / x - chi0
        xi = psi - 1j * chi
        an = ((D[n] / m + n / x) * psi - psi1) / ((D[n] / m + n / x) * xi - xi1)
        bn = ((D[n] * m + n / x) * psi - psi1) / ((D[n] * m + n / x) * xi - xi1)
        an = np.where(live, an, 0)
        bn = np.where(live, bn, 0)
        qext += (2 * n + 1) * np.real(an + bn)
        qsca += (2 * n + 1) * (np.abs(an) ** 2 + np.abs(bn) ** 2)
        gsum += (2 * n + 1) / (n * (n + 1)) * np.real(an * np.conj(bn))
        if an1 is not None:
            gsum += (n - 1) * (n + 1) / n * np.real(an1 * np.conj(an) + bn1 * np.conj(bn))
        an1, bn1 = an, bn
        psi0, psi1, chi0, chi1, xi1 = psi1, psi, chi1, chi, psi - 1j * chi
    qext *= 2 / x ** 2
    qsca *= 2 / x ** 2
    g = 4 / (x ** 2 * np.maximum(qsca, 1e-300)) * gsum
    return qext, qsca, g


def read_nk(path):
    rows = []
    for line in open(path):
        if re.match(r"^\s+\d+(\.\d+)?(E[+-]?\d+)?\s+\S+\s+\S+\s*$", line):
            a, b, c = line.split()[:3]
            rows.append((float(a), float(b), float(c)))
    a = np.array(rows)
    return a[:, 0], a[:, 1], a[:, 2]


def lognormal_radii(r_eff_um, sigma_g, n=400):
    """Radii (um) and number weights of a lognormal with the given effective radius."""
    s = math.log(sigma_g)
    rg = r_eff_um / math.exp(2.5 * s * s)
    lnr = np.linspace(math.log(rg) - 4.5 * s, math.log(rg) + 4.5 * s, n)
    w = np.exp(-0.5 * ((lnr - math.log(rg)) / s) ** 2)
    return np.exp(lnr), w / w.sum()


def mass_extinction(lam_um, n_re, k_im, r_eff_um, sigma_g=1.5, rho=917.0):
    """Mass extinction coefficient (m^2/kg) at each wavelength for a lognormal of spheres."""
    r, w = lognormal_radii(r_eff_um, sigma_g)
    out = np.empty(len(lam_um))
    vol = np.sum(w * (4 / 3) * math.pi * (r * 1e-6) ** 3) * rho
    for i, (lam, nn, kk) in enumerate(zip(lam_um, n_re, k_im)):
        qe, _, _ = mie_q(complex(nn, kk), 2 * math.pi * r / lam)
        out[i] = np.sum(w * math.pi * (r * 1e-6) ** 2 * qe) / vol
    return out


def selftest():
    ok = True
    qe, qs, g = mie_q(1.55, [2 * math.pi * 0.525 / 0.6328])
    print(f"BH example: Qext {qe[0]:.5f} Qsca {qs[0]:.5f} (book 3.10543, 3.10543), g {g[0]:.4f}")
    ok &= abs(qe[0] - 3.10543) < 2e-4 and abs(qs[0] - 3.10543) < 2e-4
    qe, _, _ = mie_q(complex(1.33, 0.01), [2000.0])
    print(f"large sphere Qext {qe[0]:.4f} (-> 2)")
    ok &= abs(qe[0] - 2) < 0.02
    m = complex(1.5, 0.1)
    qe, qs, _ = mie_q(m, [1e-3])
    ray = 4e-3 * ((m * m - 1) / (m * m + 2)).imag
    print(f"small sphere Qabs {qe[0] - qs[0]:.6e} (Rayleigh {ray:.6e})")
    ok &= abs((qe[0] - qs[0]) / ray - 1) < 1e-3
    r, w = lognormal_radii(5.0, 1.5)
    reff = np.sum(w * r ** 3) / np.sum(w * r ** 2)
    ok &= abs(reff / 5.0 - 1) < 0.01
    # large non-absorbing-ish spheres: beta -> 3 Qext / (4 rho r_eff) with Qext ~ 2
    b = mass_extinction([4.0], [1.33], [1e-4], 200.0, 1.2, 917.0)[0]
    ok &= abs(b / (3 * 2 / (4 * 917.0 * 200e-6)) - 1) < 0.05
    print("selftest", "PASS" if ok else "FAIL")
    return 0 if ok else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--selftest", action="store_true")
    sub = ap.add_subparsers(dest="cmd")
    t = sub.add_parser("table")
    t.add_argument("--nk", required=True)
    t.add_argument("--reff", default="1,3,10")
    t.add_argument("--sigma-g", type=float, default=1.5)
    t.add_argument("--um", default="3,5")
    t.add_argument("--rho", type=float, default=917.0)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(selftest())
    if a.cmd == "table":
        lam, n, k = read_nk(a.nk)
        lo, hi = (float(v) for v in a.um.split(","))
        m = (lam >= lo) & (lam <= hi)
        for re_ in (float(v) for v in a.reff.split(",")):
            beta = mass_extinction(lam[m], n[m], k[m], re_, a.sigma_g, a.rho)
            print(f"r_eff {re_:g} um: " + ", ".join(f"{l:.2f}:{b:.0f}" for l, b in zip(lam[m][::3], beta[::3])) + " m2/kg")
    else:
        ap.print_help()


if __name__ == "__main__":
    main()
