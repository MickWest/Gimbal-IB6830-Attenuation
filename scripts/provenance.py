#!/usr/bin/env python3
"""Write PROVENANCE.md from inputs_manifest.json, so that the text and the hashes cannot disagree.

    python3 scripts/provenance.py

One table row for each input group (ERA5 is grouped by folder; the full list with every hash is the manifest).
"""
import collections
import json
import os

WORK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    man = json.load(open(os.path.join(WORK, "inputs_manifest.json")))
    files = man["files"]
    L = ["# Provenance of the inputs", "",
         f"Made by `scripts/provenance.py` from `inputs_manifest.json` (written {man['made_utc']}). The manifest has "
         f"the URL, fetch time, size and SHA-256 of each of the {len(files)} files; this page groups them. "
         "`python3 -I scripts/inputs.py check` checks the files on disk against it, and "
         "`python3 -I scripts/inputs.py fetch` downloads them again.", "",
         "## Data sources and licences", ""]
    for k, v in man["licences"].items():
        L.append(f"- **{k}**: {v}")
    L += ["", "## ERA5 subsets (NCAR RDA ds633.0, OPeNDAP ASCII, no login)", "",
          "| Folder | Files | MB | Fetched (UTC) | What |", "|---|---:|---:|---|---|"]
    what = {"gimbal": "pressure levels z, t, q, cc, clwc, ciwc; 26-34 N, 82-72 W; 20-22 and 24-25 Jan 2015, 21-03 UTC",
            "ib6830": "pressure levels z, t, q, cc, clwc, ciwc, u, v; 30.5-35.5 S, 73.5-69.5 W; 11 Nov 2014, 15-19 UTC",
            "clim_gimbal_tcwv": "TCWV, 29-32 N, 81-75 W, every January day at 02 UTC, 1995-2024",
            "clim_ib6830_tcwv": "TCWV, 34.5-31.5 S, 72.5-70 W, every November day at 17 UTC, 1995-2024",
            "clim3d_gimbal": "z, t, q at 250-1000 hPa; 30.0-31.0 N, 79.0-77.75 W; January days 1, 4, ..., 28 at 01 UTC, "
                             "2000-2024 (one folder per year)",
            "clim3d_ib6830": "z, t, q at 250-1000 hPa; 34.25-32.25 S, 72.25-70.5 W; November days 1, 4, ..., 28 at 17 UTC, "
                             "2000-2024 (one folder per year)",
            "ib6830_12z": "z, t, q; 34.25-33.0 S, 72.25-71.0 W; 2014-11-11 12 UTC (the hour of the Santo Domingo sounding)",
            "global_tcwv_2014-11": "TCWV, whole Earth at 1 degree, 2014-11-11 17 UTC",
            "global_tcwv_2015-01": "TCWV, whole Earth at 1 degree, 2015-01-25 02 UTC",
            "global_tcwv_2015-01_h481": "TCWV, whole Earth at 1 degree, 2015-01-21 01 UTC",
            "global_tcwv_2015-01_h505": "TCWV, whole Earth at 1 degree, 2015-01-22 01 UTC"}
    g = collections.OrderedDict()
    for e in files:
        if e["kind"] == "era5":
            g.setdefault(e["path"].split("/")[2], []).append(e)
    for k, ee in g.items():
        t = sorted(e["fetched_utc"] for e in ee)
        span = t[0][:16] if t[0][:10] == t[-1][:10] else f"{t[0][:10]} to {t[-1][:10]}"
        L.append(f"| `data/era5/{k}/` | {len(ee)} | {sum(e['bytes'] for e in ee) / 1e6:.1f} | {span} | {what.get(k, '')} |")
    L += ["", "Example request (each file's own URL is in the manifest):", "", "```",
          next(e["url"] for e in files if e["kind"] == "era5" and "/gimbal/" in e["path"]), "```", "",
          "## Other inputs", "", "| File | Bytes | SHA-256 | Source | Fetched (UTC) |", "|---|---:|---|---|---|"]
    for e in files:
        if e["kind"] in ("era5", "record"):
            continue
        src = e.get("url") or e.get("note", "")
        if e.get("url") and e.get("note"):
            src = f"{e['url']} ({e['note']})"
        if e.get("volatile"):
            src += "; changes in place at the source"
        L.append(f"| `{e['path']}` | {e['bytes']} | `{e['sha256'][:16]}` | {src} | {e['fetched_utc'][:19]}"
                 f"{' (file time)' if e.get('fetched_utc_source') else ''} |")
    L += ["", "## Inputs that a person supplies", ""]
    for m in man["manual_inputs"]:
        L.append(f"- **{m['name']}**" + (f", SHA-256 `{m['sha256']}`" if m.get("sha256") else "") +
                 (f": {m['source']}" if m.get("source") else "") + f". {m['note']}.")
    L += ["", "## Published values in the code", "",
          "- A340-600 engines (`scripts/common.py`, `A340_ENGINES`): lateral stations 9.37 m (inner) and 19.27 m (outer) "
          "from the centerline, and inlet stations 27.32 m and 33.95 m from the nose, from Airbus, \"A340-500/-600 "
          "Aircraft Characteristics - Airport and Maintenance Planning\", July 2023, sections 2-2-0 and 2-12-0. The "
          "outer engines' height above the inner ones (0.953 m) comes from Sitrec's 3D model of the aircraft: an estimate.",
          "- Dilution of an engine plume (`scripts/clouds_contrails.py`, `DILUTION_N1`, `DILUTION_P`): N = 7000 (t / 1 s)^0.8 "
          "kg of air per kg of fuel, Schumann et al. (1998), Atmospheric Environment 32, 3097-3103. Water emission index "
          "1.25 kg per kg of fuel (`EI_H2O`), the value for kerosene (Schumann 1996)."]
    L += ["", "## Tools", "",
          "- `SlantPathMwir.py`, `Era5RdaSubset.py`, `MieSpheres.py` and `MultiSourceGlareFit.py`: Sitrec knowledge-base "
          "probes (copied to `tools/`). Their SHA-256 at the time of each run is in the `run` record of each result file "
          "(`results/*.json`).",
          "- Python packages and versions: the `run` record of each result file.", ""]
    with open(os.path.join(WORK, "PROVENANCE.md"), "w") as fh:
        fh.write("\n".join(L))
    print(f"wrote PROVENANCE.md ({len(L)} lines)")


if __name__ == "__main__":
    main()
