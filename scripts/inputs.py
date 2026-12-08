#!/usr/bin/env python3
"""Every input of the attenuation work: where it came from, when, and its SHA-256. Fetch it again and check it.

    python3 scripts/inputs.py manifest            write inputs_manifest.json from the files in data/ (and check them)
    python3 scripts/inputs.py check               check every local file against inputs_manifest.json
    python3 scripts/inputs.py fetch [--only KIND] download every input that has a URL and is not in data/, then check

Run from the work folder (the one that holds scripts/ and data/). KIND is one of era5, hitran, mtckd, igra.

What "check" can say for each file: "same" (hash equal), "differs", or "missing". Some sources change in place, and
for them "differs" after a fetch is expected and is not an error:
  - HITRANonline serves the current edition of the line list (HITRAN2020 when fetched).
  - NOAA IGRA v2 "data-por" files hold the whole record of a station and grow every day. The soundings that the work
    uses are the extracted CSV files (data/igra/extracted_*.csv): soundings.py makes them from the zip, and their
    hashes must stay the same.
ERA5 subsets from NCAR RDA (ds633.0) and the MT_CKD file at a fixed commit should give the same bytes.

Other inputs have no URL that a script can use: the Gimbal video (U.S. Navy release; a person downloads it), the
geometry files (from Sitrec and from an earlier IB6830 study; they are in data/geometry/), and the archived posts.
The manifest lists them with their hashes.
"""
import argparse
import datetime as dt
import glob
import hashlib
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(WORK, "data")
MANIFEST = os.path.join(WORK, "inputs_manifest.json")
UA = "attenuation-replication/1.0 (research script)"

MTCKD_COMMIT = "7ef52feaf18fb91eebf565edf67c3ba89126ee0f"
MTCKD_URL = f"https://raw.githubusercontent.com/AER-RC/MT_CKD_H2O/{MTCKD_COMMIT}/data/absco-ref_wv-mt-ckd.nc"
HITRAN_Q_URL = "https://hitran.org/data/Q/q{id}.txt"
IGRA_URL = "https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/{st}-data.txt.zip"
SITREC_COMMIT = "71cff6a89bc1475df224756de689090cdd187ded"
CIA_URL = "https://hitran.org/data/CIA/main/{name}"
RII_COMMIT = "37773dce8128ccabcd9d5108d9958d6041244661"
RII_URL = f"https://raw.githubusercontent.com/polyanskiy/refractiveindex.info-database/{RII_COMMIT}/database/data/main/H2O/nk/{{name}}"

LICENSES = {
    "era5": "ERA5 (Hersbach et al. 2020, doi:10.24381/cds.bd0915c6), Copernicus Climate Change Service license; "
            "subset from NCAR RDA ds633.0 (doi:10.5065/BH6N-5N20)",
    "hitran": "HITRAN2020 (Gordon et al. 2022, doi:10.1016/j.jqsrt.2021.107949), HITRANonline terms",
    "mtckd": "MT_CKD 4.3 (Mlawer et al. 2023, doi:10.1016/j.jqsrt.2023.108645), AER, BSD-3-Clause",
    "igra": "IGRA v2 (Durre et al. 2016, doi:10.7289/V5X63K0Q), NOAA NCEI, public domain",
    "hitran_cia": "HITRAN collision-induced absorption (Karman et al. 2019, doi:10.1016/j.icarus.2019.02.034), "
                  "HITRANonline terms",
    "optical_constants": "refractiveindex.info database (Polyanskiy 2024, doi:10.1038/s41597-023-02898-2), CC0 1.0; "
                         "ice: Warren and Brandt 2008 (doi:10.1029/2007JD009744); water: Hale and Querry 1973 "
                         "(doi:10.1364/AO.12.000555)",
}
SKIP_DIRS = {".claude"}  # the agent harness leaves empty marker folders; they are not inputs


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for b in iter(lambda: fh.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def npz_content_sha256(p):
    """SHA-256 of the arrays of an .npz (names, dtypes, shapes and bytes, in name order). A zip stores the write time
    of each member, so the file hash changes at every rebuild; this one changes only when a number does."""
    import numpy as np
    h = hashlib.sha256()
    with np.load(p, allow_pickle=False) as z:
        for k in sorted(z.files):
            a = np.ascontiguousarray(z[k])
            h.update(f"{k}|{a.dtype.str}|{a.shape}|".encode())
            h.update(a.tobytes())
    return h.hexdigest()


def mtime_utc(p):
    return dt.datetime.fromtimestamp(os.path.getmtime(p), dt.timezone.utc).isoformat(timespec="seconds")


def rel(p):
    return os.path.relpath(p, WORK)


def entry(path, kind, url=None, fetched=None, fetched_is_mtime=False, note=None, volatile=False, **kw):
    e = dict(path=rel(path), kind=kind, bytes=os.path.getsize(path), sha256=sha256_file(path))
    if path.endswith(".npz"):
        e["content_sha256"] = npz_content_sha256(path)
    if url:
        e["url"] = url
    e["fetched_utc"] = fetched or mtime_utc(path)
    if fetched_is_mtime or not fetched:
        e["fetched_utc_source"] = "file modification time"
    if volatile:
        e["volatile"] = True
    if note:
        e["note"] = note
    e.update(kw)
    return e


def http_date(headers_path):
    """The Date of the last HTTP response in a saved header file, as ISO UTC (None if absent)."""
    if not os.path.exists(headers_path):
        return None
    dates = re.findall(r"^date:\s*(.+)$", open(headers_path).read(), flags=re.I | re.M)
    if not dates:
        return None
    return dt.datetime.strptime(dates[-1].strip(), "%a, %d %b %Y %H:%M:%S GMT").replace(
        tzinfo=dt.timezone.utc).isoformat(timespec="seconds")


def build():
    out = []
    # ERA5: the manifests that Era5RdaSubset.py wrote (one per output folder)
    for man in sorted(glob.glob(os.path.join(DATA, "era5", "**", "manifest.json"), recursive=True)):
        if SKIP_DIRS & set(man.split(os.sep)):
            continue
        base = os.path.dirname(man)
        for m in json.load(open(man)):
            p = os.path.join(base, m["file"])
            if not os.path.exists(p):
                print(f"missing: {rel(p)}", file=sys.stderr)
                continue
            e = entry(p, "era5", url=m["url"], fetched=m.get("fetched_utc"))
            if e["sha256"] != m["sha256"]:
                raise SystemExit(f"{rel(p)}: hash differs from its fetch manifest")
            out.append(e)
    # HITRAN line lists and partition sums
    urls = {}
    for line in open(os.path.join(DATA, "hitran", "fetch_lines.txt")):
        mol = line.split()[0]
        urls[mol] = re.search(r"url=(\S+)", line).group(1)
    for mol, u in urls.items():
        out.append(entry(os.path.join(DATA, "hitran", f"{mol}.par"), "hitran", url=u, volatile=True,
                         note="HITRANonline line-by-line API, .par format, 1950-3400 cm-1"))
    for q in sorted(glob.glob(os.path.join(DATA, "hitran", "q*.txt")), key=lambda s: int(re.search(r"q(\d+)", s).group(1))):
        gid = re.search(r"q(\d+)\.txt", q).group(1)
        out.append(entry(q, "hitran", url=HITRAN_Q_URL.format(id=gid), volatile=True, note="total internal partition sum"))
    for f in ("fetch_lines.txt", "fetch_q.txt"):
        out.append(entry(os.path.join(DATA, "hitran", f), "record", note="log of the HITRAN fetch"))
    # HITRAN collision-induced absorption (N2 band near 4.3 um)
    for name in ("N2-air_2018.cia", "N2-H2O_2018.cia", "N2-N2_2021.cia"):
        p = os.path.join(DATA, "hitran", "cia", name)
        out.append(entry(p, "hitran_cia", url=CIA_URL.format(name=name), fetched=http_date(p.replace(".cia", ".headers.txt")),
                         note="used: N2-air and N2-H2O; N2-N2 is kept as a check" if name.startswith("N2-N2") else None))
        out.append(entry(p.replace(".cia", ".headers.txt"), "record", note="HTTP headers of the fetch"))
    # optical constants of ice and liquid water (Mie)
    for name in ("Warren-2008.yml", "Hale.yml"):
        p = os.path.join(DATA, "ice", name)
        out.append(entry(p, "optical_constants", url=RII_URL.format(name=name),
                         fetched=http_date(p.replace(".yml", ".headers.txt"))))
        for ext in (".headers.txt", ".source.txt"):
            out.append(entry(p.replace(".yml", ext), "record", note="fetch record"))
    # MT_CKD
    out.append(entry(os.path.join(DATA, "mtckd", "absco-ref_wv-mt-ckd.nc"), "mtckd", url=MTCKD_URL,
                     note=f"fetched from the master branch, which was commit {MTCKD_COMMIT} ('changes for release of mt4.3', "
                          "2024-04-17); the URL names that commit"))
    # IGRA
    for st in ("USM00072206", "CIM00085586"):
        z = os.path.join(DATA, "igra", "raw", f"{st}-data.txt.zip")
        hdr = open(os.path.join(DATA, "igra", "raw", f"{st}-headers.txt")).read()
        lm = re.search(r"Last-Modified:\s*(.+)", hdr)
        dd = re.search(r"\nDate:\s*(.+)", "\n" + hdr)
        fetched = dt.datetime.strptime(dd.group(1).strip(), "%a, %d %b %Y %H:%M:%S GMT").replace(
            tzinfo=dt.timezone.utc).isoformat(timespec="seconds") if dd else None
        out.append(entry(z, "igra", url=IGRA_URL.format(st=st), fetched=fetched, volatile=True,
                         server_last_modified=lm.group(1).strip() if lm else None,
                         note="station period of record; grows daily"))
        out.append(entry(os.path.join(DATA, "igra", "raw", f"{st}-headers.txt"), "record", note="HTTP headers of the IGRA fetch"))
    for f in sorted(glob.glob(os.path.join(DATA, "igra", "extracted_*.csv"))):
        out.append(entry(f, "derived", note="made by scripts/soundings.py from the IGRA zip; must not change"))
    for f in sorted(glob.glob(os.path.join(DATA, "igra", "[A-Z]*.csv"))):
        out.append(entry(f, "earlier", note="an earlier extraction of the same sounding, used by soundings.py as a check"))
    # geometry: copies of files from other repositories
    src = {
        "Chile Chopper Track from video GPSTime.kml": f"Sitrec repository, data/chilean/, commit {SITREC_COMMIT}",
        "IB6830 - Incorporating Radar Positions.kml": f"Sitrec repository, data/chilean/, commit {SITREC_COMMIT}",
        "GimbalData.csv": f"Sitrec repository, data/gimbal/, commit {SITREC_COMMIT} (hand digitization of the Gimbal HUD)",
        "FramePTS.csv": "IB6830 reference study (Thermal case, work/ThermalIB6830Reference/analysis, commit 6855273363d8): "
                        "presentation time of each frame of the IB6830 video",
        "BlobMeasurements.csv": "IB6830 reference study (same commit): glare sizes for each lobe, D50 and D10",
        "Measurements.json": "IB6830 reference study (same commit): whole-glare half-height sizes and clipping",
        "ObservedHUDIntervals.json": "IB6830 reference study (same commit): the camera mode (IR or EO) and the focal "
                                     "length of each frame interval, read from the video's symbology",
    }
    for name, s in src.items():
        out.append(entry(os.path.join(DATA, "geometry", name), "geometry", note=s))
    # derived tables (regenerated by replicate.sh; listed so a rebuild can be compared)
    fm = os.path.join(DATA, "frames_navair428", "frames_manifest.json")
    if os.path.exists(fm):
        out.append(entry(fm, "derived", rebuilt=True, note="made by scripts/frames_from_navair.py; holds the SHA-256 of each of the 1031 "
                                             "frames (the frames are not in the manifest one by one)"))
    for f, cmd in (("xs_table_cut25.npz", "SlantPathMwir.py tables --hitran data/hitran --out data/xs_table_cut25.npz"),
                   ("xs_table_fixedcut5.npz", "SlantPathMwir.py tables --hitran data/hitran --fixed-cut 5 --out data/xs_table_fixedcut5.npz")):
        p = os.path.join(DATA, f)
        if os.path.exists(p):
            out.append(entry(p, "derived", rebuilt=True, note=cmd))
    man = dict(made_utc=dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), licenses=LICENSES,
               manual_inputs=[
                   dict(name="2 - GIMBAL.wmv", sha256="78a347be1bd12e28b26ca435d7bd30f4c746e20b34586d3ff1bd074a62e386cd",
                        source="U.S. Navy release of 2020-04-27 (NAVAIR FOIA reading room, https://www.navair.navy.mil/foia/documents)",
                        note="a person downloads it; frames_from_navair.py checks the hash and crops the sensor image"),
                   dict(name="Chilean Navy 13-51-55 from HD 1080p.mp4",
                        sha256="7260e74fd43e35bc44c49dda8005079a882e44ca1789422b5b5e4a457d935c93",
                        source="the Chilean Navy video of IB6830 (11 November 2014), an HD 1080p copy held by the author; "
                               "the earlier IB6830 study used the same copy. It is the author's copy, with no public source",
                        note="optional: ib6830_lobe_marks.py, ib6830_core.py, ib6830_lobes.py and ib6830_sources.py read it (IB6830_VIDEO); "
                             "without it, results/ib6830_*.json and .csv are used as they are"),
                   dict(name="archived X posts", path="../../source/attenuation/x-mvonren-20261206/",
                        note="captured with XPostCapture.py; each folder has a manifest.json of URLs, fetch times and SHA-256"),
               ],
               files=out)
    with open(MANIFEST, "w") as fh:
        json.dump(man, fh, indent=1)
    kinds = {}
    for e in out:
        kinds[e["kind"]] = kinds.get(e["kind"], 0) + 1
    print(f"{len(out)} files: {kinds}; wrote {rel(MANIFEST)}")


def check(only=None):
    man = json.load(open(MANIFEST))
    bad = 0
    counts = {}
    for e in man["files"]:
        if only and e["kind"] != only:
            continue
        p = os.path.join(WORK, e["path"])
        if not os.path.exists(p):
            st = "made later" if e["kind"] == "derived" else "missing"
        elif "content_sha256" in e:
            st = "same" if npz_content_sha256(p) == e["content_sha256"] else "differs"
        else:
            st = "same" if sha256_file(p) == e["sha256"] else "differs"
        counts[(e["kind"], st)] = counts.get((e["kind"], st), 0) + 1
        if st == "made later":
            continue
        if st != "same":
            if e.get("volatile") and st == "differs":
                flag = "(expected: source changes in place)"
            elif e.get("rebuilt") and st == "differs":
                flag = "(derived: replicate.sh makes it again; compare the results)"
            else:
                flag = ""
            print(f"{st:8s} {e['path']} {flag}")
            if not flag:
                bad += 1
    for (k, s), n in sorted(counts.items()):
        print(f"{k:9s} {s:8s} {n}")
    return bad


def fetch_one(url, dest, retries=6):
    """Download one file. Returns (ok, the number of requests sent, retries included)."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    sent = 0
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            sent += 1
            with urllib.request.urlopen(req, timeout=900) as r, open(dest + ".part", "wb") as fh:
                for b in iter(lambda: r.read(1 << 20), b""):
                    fh.write(b)
            os.replace(dest + ".part", dest)
            return True, sent
        except urllib.error.HTTPError as ex:
            if ex.code in (400, 403, 404):
                print(f"HTTP {ex.code} for {url}: not retried", file=sys.stderr)
                return False, sent
            wait = int(ex.headers.get("Retry-After", 30 * (attempt + 1))) if ex.code == 429 else 10 * (attempt + 1)
            print(f"HTTP {ex.code}; waiting {wait} s", file=sys.stderr)
            time.sleep(wait)
        except Exception as ex:  # network errors: back off and retry
            print(f"{type(ex).__name__}: {ex}; retry", file=sys.stderr)
            time.sleep(10 * (attempt + 1))
    return False, sent


def fetch(only=None, delay=1.0, refresh=False):
    """Fetch only what the local copy (the cache) does not hold. A file that is present with its recorded hash is never
    requested. A volatile file (its source changes in place) that is present is kept even when its hash differs, unless
    refresh is set. Every request is followed by a pause, for every server."""
    man = json.load(open(MANIFEST))
    todo = [e for e in man["files"] if e.get("url") and (not only or e["kind"] == only)]
    sent = files = 0
    for i, e in enumerate(todo):
        dest = os.path.join(WORK, e["path"])
        if os.path.exists(dest) and not (refresh and e.get("volatile")):
            if sha256_file(dest) == e["sha256"]:
                continue
            if e.get("volatile"):
                print(f"kept {e['path']} (present; its source changes in place, so the hash can differ; --refresh "
                      "fetches it again)")
                continue
        ok, n = fetch_one(e["url"], dest)
        sent += n
        files += 1
        print(f"[{i + 1}/{len(todo)}] {'ok ' if ok else 'FAIL'} {e['path']} ({n} request{'s' if n > 1 else ''})")
        time.sleep(delay)
    print(f"{len(todo)} inputs with a URL; {len(todo) - files} from the local copy; {files} fetched with "
          f"{sent} requests (retries included)")
    return check(only)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("manifest")
    c = sub.add_parser("check")
    c.add_argument("--only")
    f = sub.add_parser("fetch")
    f.add_argument("--only")
    f.add_argument("--delay", type=float, default=1.0, help="pause after each request, s")
    f.add_argument("--refresh", action="store_true", help="fetch a volatile input again even when it is present")
    a = ap.parse_args()
    if a.cmd == "manifest":
        build()
        sys.exit(1 if check() else 0)
    if a.cmd == "check":
        sys.exit(1 if check(a.only) else 0)
    sys.exit(1 if fetch(a.only, a.delay, a.refresh) else 0)


if __name__ == "__main__":
    main()
