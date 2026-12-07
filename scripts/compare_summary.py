#!/usr/bin/env python3
"""Compare two summary.json files number by number (a rerun against the reference).

    python3 scripts/compare_summary.py results/summary_reference.json results/summary.json [--rtol 1e-6]

Prints each number that differs by more than rtol (relative), with its key path, and the largest relative
difference. Exit 0 when all agree, 1 when any differ, 2 when the structure differs.
"""
import argparse
import json
import math
import sys


def walk(a, b, path, out, struct):
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b)):
            if k not in a or k not in b:
                struct.append(f"{path}/{k}: only in {'second' if k not in a else 'first'}")
                continue
            walk(a[k], b[k], f"{path}/{k}", out, struct)
    elif isinstance(a, list) and isinstance(b, list):
        if len(a) != len(b):
            struct.append(f"{path}: list length {len(a)} against {len(b)}")
            return
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, f"{path}[{i}]", out, struct)
    elif isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool):
        if a == b:
            return
        d = abs(a - b) / max(abs(a), abs(b), 1e-300)
        if math.isnan(d):
            d = 0.0 if (math.isnan(a) and math.isnan(b)) else float("inf")
        out.append((d, path, a, b))
    elif a != b:
        struct.append(f"{path}: {a!r} against {b!r}")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("first")
    ap.add_argument("second")
    ap.add_argument("--rtol", type=float, default=1e-6)
    a = ap.parse_args()
    out, struct = [], []
    walk(json.load(open(a.first)), json.load(open(a.second)), "", out, struct)
    for s in struct[:50]:
        print("structure:", s)
    big = sorted([o for o in out if o[0] > a.rtol], reverse=True)
    for d, p, x, y in big[:50]:
        print(f"{d:10.3g}  {p}: {x} -> {y}")
    print(f"{len(out)} numbers differ at all; {len(big)} by more than {a.rtol:g}; largest {max([o[0] for o in out], default=0):.3g}")
    sys.exit(2 if struct else (1 if big else 0))


if __name__ == "__main__":
    main()
