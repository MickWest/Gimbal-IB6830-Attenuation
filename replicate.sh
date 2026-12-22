#!/usr/bin/env bash
# Run the whole attenuation work again, from the public inputs to the figures, the summary and the tables.
#
#   bash replicate.sh                                  fetch the inputs, compute, compare
#   SKIP_FETCH=1 bash replicate.sh                     use the inputs already in data/
#   GIMBAL_WMV="/path/to/2 - GIMBAL.wmv" bash replicate.sh    also measure the Gimbal glare from the Navy video
#   MARIK_FIG=/path/to/1689394719980437504_0.jpg ...   also measure Marik von Rennenkampff's figure
#   IB6830_VIDEO="/path/to/Chilean Navy 13-51-55 from HD 1080p.mp4" ...   also measure the IB6830 glare frame by frame
#                                                       (needs OpenCV; about 7 min for the four steps)
#
# Needs: Python 3.10+ with numpy, scipy, matplotlib, pillow (requirements.txt); ffmpeg only with GIMBAL_WMV; network
# access to thredds.rda.ucar.edu, hitran.org, raw.githubusercontent.com and www.ncei.noaa.gov (no login).
# The tools: tools/ beside scripts/ (a public copy), else $SITREC_ROOT/private/probes. The videos are downloaded by
# hand: the U.S. Navy release "2 - GIMBAL.wmv" (SHA-256 78a347be...386cd) and the IB6830 1080p MP4 (the author's copy,
# with no public source; PROVENANCE.md gives its SHA-256).
# The fetch gets only what data/ does not hold: 1,658 files (1,620 of them small ERA5 subsets), with a pause after each
# request. A full fetch takes 1-3 h, set by the rate limit of the ERA5 server. Measured on the author's Mac on
# 2026-12-08, with SKIP_FETCH=1 and both videos: 15 min in all (cross-section tables 2.4 min, slant paths 1.3 min,
# clouds and trails 3 min, the IB6830 frame-by-frame steps 6.7 min, climatology 0.8 min, the rest under 1 min).
set -euo pipefail
cd "$(dirname "$0")"
if [ -f tools/SlantPathMwir.py ]; then P="$PWD/tools"
else P="${SITREC_ROOT:?set SITREC_ROOT, or run from a copy that has tools/}/private/probes"; fi
FRAMES="${FRAMES:-$PWD/data/frames_navair428}"
MARIK_FIG="${MARIK_FIG:-$PWD/../../source/attenuation/x-mvonren-20261206/capture_visibility/media/1689394719980437504_0.jpg}"
export MPLCONFIGDIR="${MPLCONFIGDIR:-${TMPDIR:-/tmp}/mpl}"
log() { printf '\n== %s  %s\n' "$(date -u +%H:%M:%S)" "$*"; }

log "keep the reference results"
[ -f results/summary_reference.json ] || cp results/summary.json results/summary_reference.json

if [ -z "${SKIP_FETCH:-}" ]; then
  log "fetch the inputs and check their hashes (HITRAN and IGRA may differ: they change in place)"
  python3 -I scripts/inputs.py fetch || true
fi
python3 -I scripts/inputs.py check || { echo "an input that must not change has changed or is missing: stop"; exit 1; }

log "self-tests of the tools"
python3 -I "$P/SlantPathMwir.py" --selftest
python3 -I "$P/Era5RdaSubset.py" --selftest
python3 -I "$P/MieSpheres.py" --selftest
python3 -I "$P/ReportNumberAudit.py" --selftest
python3 -I "$P/MultiSourceGlareFit.py" --selftest

python3 -I scripts/test_clouds.py

log "cross-section tables (HITRAN line by line; a few minutes)"
python3 -I "$P/SlantPathMwir.py" tables --hitran data/hitran --out data/xs_table_cut25.npz
python3 -I "$P/SlantPathMwir.py" tables --hitran data/hitran --fixed-cut 5 --out data/xs_table_fixedcut5.npz

log "slant paths (891 lines of sight)";            python3 scripts/compute_paths.py
log "radiosondes against ERA5";                    python3 scripts/soundings.py
log "clouds, contrail threshold, trail geometry";   python3 scripts/clouds_contrails.py
if [ -n "${GIMBAL_WMV:-}" ]; then
  log "Gimbal frames from the Navy release";        python3 scripts/frames_from_navair.py --video "$GIMBAL_WMV" --out "$FRAMES"
  log "Gimbal glare size";                         python3 scripts/gimbal_blob.py --frames "$FRAMES"
else log "GIMBAL_WMV not set: the Gimbal glare sizes in results/gimbal_blob.* are used as they are"; fi
if [ -f "$MARIK_FIG" ]; then log "Marik von Rennenkampff's figure, same measure"; python3 scripts/marik_figure.py --image "$MARIK_FIG"
else log "the figure of post 1689394719980437504 is not here (set MARIK_FIG): results/marik_figure.json is used as it is"; fi
if [ -n "${IB6830_VIDEO:-}" ]; then
  log "IB6830 glare: hand lobe marks against the clipped lobes"; python3 scripts/ib6830_lobe_marks.py --video "$IB6830_VIDEO"
  log "IB6830 glare core, frame by frame";        python3 scripts/ib6830_core.py --video "$IB6830_VIDEO" --step 2
  log "IB6830 glare at half height, frame by frame"; python3 scripts/ib6830_lobes.py --video "$IB6830_VIDEO" --step 2
  log "IB6830 glare as four engines and one blur"; python3 scripts/ib6830_sources.py --video "$IB6830_VIDEO"
else log "IB6830_VIDEO not set: results/ib6830_*.json and .csv are used as they are"; fi
log "glare and irradiance";                        python3 scripts/glare.py
log "engine plume share";                          python3 scripts/plume.py
log "climatology (3-D boxes)"
[ -n "${SKIP_FETCH:-}" ] || python3 scripts/fetch_climatology3d.py
python3 scripts/climatology.py
log "figures";                                     python3 scripts/figures.py
log "summary (its asserts check each claim of order in the text)"; python3 scripts/summary.py > /dev/null
NOTES=NOTES.md; [ -f "$NOTES" ] || NOTES=docs/Details.md
log "tables of $NOTES";                            python3 scripts/tables.py "$NOTES"
log "typed numbers of $NOTES that no result holds (a person checks each one)"
python3 -I "$P/ReportNumberAudit.py" "$NOTES" --results results/summary.json --skip-between "<!-- table:" "<!-- /table -->" \
  --allow audit_allow.txt || true

log "compare with the reference results"
python3 -I scripts/compare_summary.py results/summary_reference.json results/summary.json --rtol 1e-3
