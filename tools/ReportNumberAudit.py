#!/usr/bin/env python3
"""List each number typed in a Markdown report that no result file holds.

A public text should take its numbers from result files. Tables can be filled by a program; numbers in sentences
are typed by hand, and they drift when a result changes. This probe reads the report, takes every number written
with a decimal point or with three or more digits (and, with --all, every number), and looks for a value in the
result files that rounds to it at the precision written. It prints the numbers that it cannot find, with the line,
so that a person checks each one. It does not prove that a found number is the right one: a match can be chance.

    python3 -I ReportNumberAudit.py REPORT.md --results DIR_OR_FILE [...] [--skip-between START END] [--allow FILE]
    python3 -I ReportNumberAudit.py --selftest

The power of the check falls as the result files grow: with many values, most numbers of three decimals between 0
and 1 are "found" by chance. The probe prints that chance level (random numbers of the same size and precision); point
--results at a summary file, not at every result, to keep it low. Long integers (10 digits or more, such as post IDs)
and years 1900-2099 are left out unless --keep-ids.

A value matches a written number x (with d decimals) if round(v, d) == x, or round(100 v, d) == x (a fraction
written as a percent), or round(v / 1000, d) == x or round(1000 v, d) == x (m and km, g and kg), each with the sign
dropped. For a range "a-b" both ends are checked. Numbers inside code spans, links, image paths, headings' anchors,
dates (2014-11-11), times (13:57:45), and between --skip-between markers (for example tables filled by a program)
are left out. A thousands separator (1,270) is read as one number. --allow names a file of numbers to leave out (one per line, with an optional comment after "#"): for
inputs such as 0.35 deg that come from the case and not from a result.

Result files: .json (every number in the tree, and every key that is a number), .csv (every numeric cell). Exit status 0 if every number is found
or allowed, 1 if not.
"""
import argparse
import csv
import json
import math
import os
import re
import sys
import tempfile

NUM = re.compile(r"(?<![\w.,])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?(?![\w.]|,\d)")
SKIP_SPANS = [re.compile(p) for p in (r"`[^`]*`", r"\]\([^)]*\)", r"!\[[^\]]*\]", r"\d{4}-\d{2}-\d{2}(?:T\d{2}(?::?\d{2})?Z?)?",
                                      r"\d{1,2}:\d{2}(?::\d{2})?", r"https?://\S+", r"<!--.*?-->")]


def numbers_in(obj, out, path=""):
    """Append (value, key path) for every number in a JSON tree."""
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        if math.isfinite(obj):
            out.append((float(obj), path))
    elif isinstance(obj, dict):
        for k, v in obj.items():
            kp = f"{path}.{k}" if path else str(k)
            try:                                # a numeric key (a frame number, a year) is a value the results hold
                out.append((float(k), kp + " (key)"))
            except (TypeError, ValueError):
                pass
            numbers_in(v, out, kp)
    elif isinstance(obj, (list, tuple)):
        for i, v in enumerate(obj):
            numbers_in(v, out, f"{path}[{i}]")
    elif isinstance(obj, str):
        try:
            out.append((float(obj), path))
        except ValueError:
            pass


def load_values(paths):
    vals = []
    files = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, names in os.walk(p):
                dirs[:] = [d for d in dirs if not d.startswith(".")]
                files += [os.path.join(root, n) for n in names if n.endswith((".json", ".csv"))]
        else:
            files.append(p)
    for f in files:
        name = os.path.basename(f)
        if f.endswith(".json"):
            numbers_in(json.load(open(f)), vals, name)
        elif f.endswith(".csv"):
            with open(f, newline="") as fh:
                for r, row in enumerate(csv.reader(fh)):
                    numbers_in(row, vals, f"{name}:{r}")
    return vals, files


def candidates(vals):
    """Every form of each value that a text may show, as a sorted list for a range search."""
    out = []
    for v, path in vals:
        a = abs(v)
        out += [(a, path), (100 * a, path + " x100"), (a / 1000, path + " /1000"), (1000 * a, path + " x1000")]
    out.sort()
    return out


def matches(x_text, cands):
    """Key paths of every candidate that rounds to the written number."""
    import bisect
    x = abs(float(x_text))
    d = len(x_text.split(".")[1]) if "." in x_text else 0
    half = 0.5 * 10 ** (-d) + 1e-12
    i = bisect.bisect_left(cands, (x - half, ""))
    out = []
    while i < len(cands) and cands[i][0] <= x + half:
        out.append(cands[i][1])
        i += 1
    return out


def found(x_text, cands):
    return bool(matches(x_text, cands))


def is_id_or_year(s):
    """A post ID or other long integer (10 digits or more), or a year 1900-2099."""
    if "." in s:
        return False
    return len(s) >= 10 or (len(s) == 4 and 1900 <= int(s) <= 2099)


def chance(s, cands, rng, n=200):
    """Share of random numbers of the same size and precision that the results would also 'hold'."""
    x = float(s)
    d = len(s.split(".")[1]) if "." in s else 0
    lo, hi = (x / 2, 2 * x) if x > 0 else (0.0, 1.0)
    hits = sum(found(f"{rng.uniform(lo, hi):.{d}f}", cands) for _ in range(n))
    return hits / n


def audit(report, cands, skip_between=None, allow=(), every=False, keep_ids=False, found_list=None):
    lines = open(report, encoding="utf-8").read().splitlines()
    missing = []
    inside = False
    for n, line in enumerate(lines, 1):
        if skip_between and skip_between[0] in line:
            inside = True
        if inside:
            if skip_between[1] in line:
                inside = False
            continue
        text = line
        for rx in SKIP_SPANS:
            text = rx.sub(lambda m: " " * len(m.group(0)), text)
        for m in NUM.finditer(text):
            s = m.group(0).lstrip("-").replace(",", "")
            if not every and "." not in s and len(s) < 3:
                continue
            if s in allow or (not keep_ids and is_id_or_year(s)):
                continue
            if not found(s, cands):
                missing.append((n, s, line.strip()))
            elif found_list is not None:
                found_list.append((n, s))
    return missing


def read_allow(path):
    if not path:
        return set()
    return {ln.split("#")[0].strip() for ln in open(path) if ln.split("#")[0].strip()}


def selftest():
    with tempfile.TemporaryDirectory() as tmp:
        json.dump({"a": 0.45612, "b": [12.04, 0.0153], "c": {"d": "77.27"}, "e": 1530.0, "17350": {"x": "text"}},
                  open(os.path.join(tmp, "r.json"), "w"))
        with open(os.path.join(tmp, "t.csv"), "w") as fh:
            fh.write("x,y\n1,2.5\n")
        rep = os.path.join(tmp, "r.md")
        open(rep, "w").write("Transmission 0.456 and 0.46, ratio 12.0, share 1.53 %, water 77.3 mm, 1.53 km, 2.5.\n"
                             "Typed 0.999 and 314 here, frame 17350, 1,530 m, 3,141 km. Date 2014-11-11, time 13:57:45, `0.777` in code.\n"
                             "<!-- t -->\n| 0.111 |\n<!-- /t -->\nRange 0.46-12.04 and -0.0153.\n")
        vals, _ = load_values([tmp])
        miss = audit(rep, candidates(vals), skip_between=("<!-- t -->", "<!-- /t -->"))
        got = [m[1] for m in miss]
        assert got == ["0.999", "314", "3141"], got
        assert audit(rep, candidates(vals), skip_between=("<!-- t -->", "<!-- /t -->"), allow={"0.999", "314", "3141"}) == []
        assert found("1.53", candidates([(0.0153, "a")])) and found("1.53", candidates([(1530.0, "b")]))
        assert not found("1.54", candidates([(1.53, "c")]))
        assert matches("0.456", candidates(vals)) == ["r.json.a"], matches("0.456", candidates(vals))
    print("ReportNumberAudit selftest PASS")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("report", nargs="?")
    ap.add_argument("--results", nargs="+")
    ap.add_argument("--skip-between", nargs=2, metavar=("START", "END"))
    ap.add_argument("--allow")
    ap.add_argument("--all", action="store_true", help="check integers below 100 too")
    ap.add_argument("--keep-ids", action="store_true", help="check long integers (IDs) and years 1900-2099 too")
    ap.add_argument("--explain", action="store_true", help="for each found number, print the result keys that hold it")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    if not a.report or not a.results:
        ap.error("give REPORT and --results")
    vals, files = load_values(a.results)
    cands = candidates(vals)
    hits = []
    miss = audit(a.report, cands, a.skip_between, read_allow(a.allow), a.all, a.keep_ids, hits)
    import random
    rng = random.Random(1)
    ch = [chance(s, cands, rng) for _, s in hits]
    weak = sum(c > 0.5 for c in ch)
    print(f"{len(vals)} values in {len(files)} result files; {len(hits)} typed numbers found, {len(miss)} not found")
    if ch:
        print(f"power: a random number of the same size and precision would also be found in {sum(ch) / len(ch):.0%} of "
              f"cases on average; {weak} of the {len(hits)} found numbers have a chance level above 50 % (narrow --results "
              "to the summary file to raise the power)")
    for n, s, line in miss:
        print(f"  line {n}: {s}    | {line[:140]}")
    if a.explain:
        print("found numbers and the keys that hold them (first 3):")
        for n, s in hits:
            m = matches(s, cands)
            print(f"  line {n}: {s} <- {'; '.join(m[:3])}{' (+%d more)' % (len(m) - 3) if len(m) > 3 else ''}")
    sys.exit(1 if miss else 0)


if __name__ == "__main__":
    main()
