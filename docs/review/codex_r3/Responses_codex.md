# Responses to review round 3 (Codex)

Round 3 was three read-only reviews by Codex (OpenAI's coding agent) of draft 1 (commit 6eff43b of the public draft),
one question for each run: A, the transmission code; B, the glare code; C, the claims of the README against the result
files. The prompts and the answers are in `Codex_A_transmission.md`, `Codex_B_glare.md` and `Codex_C_readme.md`.
Codex is an AI agent. No person outside the work has checked this round.

Each finding was measured before it was accepted. Every number below comes from the run of 2026-12-07 after the
changes (`replicate.sh`, no fetch, both videos), compared with draft 1. Summary: 22 findings, 20 accepted and 2 partly
accepted. No conclusion changes. The code changes move band transmissions by at most 3e-4 of their value on the IB6830
lines and the Gimbal lines at 32 nautical miles, and the glare changes move one polarity-change value by 0.7 percentage points and the length of the
Gimbal glare by 2 %. The contact sheets for B1 found more wrong frames than the review reported, in two trackers.

## A. Transmission code

**A1, the edge of the Voigt core (accepted).** `cross_section` set the coarse Lorentz wing to zero inside 1 cm-1 and
interpolated across that edge, so some wing was counted twice and some was left out. Now the coarse grid holds the
Lorentz profile of each line to 25 cm-1, the center too, and inside 1 cm-1 the fine grid adds the Voigt profile less
the line's own interpolated wing. A new self-test compares one line at three places on the grid with the Voigt profile
to 25 cm-1: the worst relative error at 0.5-3 cm-1 from the center is 0.96 with the old code and 0.0074 with the new
(the limit of linear interpolation on 0.1 cm-1). On 600 synthetic lines (`check_A1_wing_seam.py`, which takes the tool
file as its argument) the band transmission did not get better: before, at most 9e-5 from the reference; after, at
most 2.6e-4 at 1013 hPa and at most 1e-4 at 376 and 220 hPa. The remaining error is that interpolation, which the edge
error partly canceled. It is now in the tool's text.

**A2, fixed gases on moist air (accepted).** The fixed-gas column is now that of dry air, (n_air - n_w) ds. With A1,
the total transmission changes by at most +2.7e-4 of its value on the IB6830 lines, +2.0e-4 on the Gimbal far lines,
+6.2e-4 on the range sweep to 120 nautical miles and +1.3e-3 on the swap lines (IB6830 lines through the humid Gimbal
columns). The fixed-gas part alone rises by at
most 5e-4 (IB6830) and 1.5e-3 (swap).

**A3, stale fields in the humid patch (accepted).** `saturate_tail` now computes the relative humidity and the air mass
again. `patch_f15400_ice_30km`: largest ice saturation 0.8087 becomes 1.000, air 116,749.58 becomes 116,744.81 kg/m2,
as the review said. These were reported fields only.

**A4, the edge of the humid patch on the grid (accepted).** The sample that the edge crosses is now split in two, so
the saturated length is 1, 3, 10 or 30 km exactly; `compute_paths.py` asserts it. `patch_f17350_ice_1km`: the relative
change of the MX-15 transmission goes from -7.09e-5 to -6.92e-5.

## B. Glare code

**B1, the trackers take another object (accepted; the fault is wider than reported).** The review found frame 8500,
where `ib6830_lobes.py` measured blank sky near the crosshair while the glare was off the axis. Contact sheets of the
whole track show that the lobe tracker was on another object in more frames: the crosshair (8480-8556), a dark cloud
patch (12724-12858) and the trail (14992-15054, 15476-15536, 15594-15610, 15671-16263). They also show that
`ib6830_core.py` took a corner of the white track box in the 36 white-hot frames 10847-10917 (the symbology is clipped
in white-hot). Changes:
- `ib6830_core.py`: in white-hot frames only the clipped pixels that a 3 x 3 opening keeps count (symbol lines are at
  most 2 px wide). The core of those 36 frames is now on the glare: x 934-943, y 580-600 px, 18-28 rows.
- `ib6830_lobes.py`: the core of `ib6830_core.py` is the starting place of the search, and a frame is left out when that
  script found no core (85 frames) or when the lobe measure is more than 30 px (at 675 mm) from it (183 frames). Rows:
  3,542 before, 3,267 after.
- Not accepted: to find the off-axis core of frame 8500 in `ib6830_core.py`. The earlier study leaves frame 8500 out of
  on-axis scoring because the glare is vignetted there. The script's text now says that it does not search for a glare
  more than 100 px from the middle at the start of an interval.

No number of the summary uses `ib6830_lobes.py`. The core stretches of claim M5 (frames 14000-17858) were checked on a
contact sheet: the core is on the glare in every sampled frame, and the M5 numbers do not change (height ratio 0.44).

**B2, the display switch in the "before" window (accepted).** A rule now fails a frame when its region at either level
reaches the background annulus (40 px from the target); the level then does not separate the target from its
background. The rule flags frames 371-374 and no others (the background moves from 26 to 72 DN there). Failed frames
stay in the CSV, marked, and every statistic leaves them out. The rule was written after the review pointed at those
frames. Polarity change: half-height diameter +13.0 % (no change), long axis +10.4 % to +11.1 %, short axis +15.8 % to
+16.0 %, diameter at 10 % +5.0 % to +5.7 %, Feret length at 10 % +7.6 % to +8.0 % (with B4).

**B3, the middle column (accepted).** Pixels in the middle column now count half on each side. Frame 10450: 179 left
and 201 right, as the review said.

**B4, two Feret conventions (accepted).** One function, `common.feret_corners` (the two farthest pixel corners), now
serves the Gimbal frames, IB6830 and Marik von Rennenkampff's figure. Navy frames, white-hot, half height: 1.253 becomes
1.277 F/A-18E/F wingspans at 30 nautical miles; his figure over the frames: 2.24 becomes 2.20 (half height) and 2.50
becomes 2.46 (10 %). Claim M9a: 18.2-22.0 m becomes 18.6-22.3 m, 1.34-1.61 becomes 1.36-1.64 F/A-18E/F wingspans.

**B5, inverted black-hot "raw" levels (accepted).** `background_raw` and `core_extreme_raw` are now the raw display codes.
`background` and `peak_contrast` keep their target-positive units, which the script's text now states.

**B6, the 90th percentile as the peak (partly accepted).** The 90th percentile within 4 px is a robust peak on purpose
(one noisy pixel does not set the level). The code stays; the text now says what it does.

**B7, sample covariance (accepted).** The axes now use the moments of the region's own pixels, divided by n.

**B8, frames 0 and 1 (partly accepted).** The code keeps frames 2-1030 on purpose: frames 0 and 1 are the same picture
as frame 2. The text said "all 1031 frames"; it now says frames 2-1030 and why.

## C. README claims

**C1 (accepted).** The text no longer says that more vapor "would not hide" IB6830. It gives the signal that remains
and says that this work has no detection threshold for the camera. M4: "Not supported for vapor: it lowers the signal
by a limited factor. For ice, open."

**C2 (accepted).** A saturated last 30 km changes the MX-15 transmission by -2.50 % at frame 15400 and -1.33 % at
frame 17350. The text gives both, as changes of transmission, not of the core height.

**C3 (accepted).** The trail shows air at the aircraft colder or wetter than ERA5 gives, not ice saturation: a
short-lived trail does not need ice-saturated air. Short answer 8 and M5 now say so.

**C4 (accepted).** The IB6830 ranges are for frames 10450-17600. The text now also gives the largest value over all
twelve reference frames: 0.234 (MX-15) and 0.204 (ATFLIR), at frame 1200. `summary.py` asserts that every Gimbal far
line (hourly sweep, bearing sweep, and the lines with cloud behind the target) passes more than every reference frame.

**C5 (accepted).** M9a and M14: the Gimbal comparison holds only for an assumed fighter at 32 nautical miles, and "all
other examples" is not tested.

**C6 (accepted).** Frames 1408 to 14200 span 7 min 9 s, not the 8.5 minutes.

**C7 (accepted).** The hourly sweep (56 lines, 4 sites, 21-03 UTC, both evenings) holds 3.95-37.08 mm, the quoted range;
the bearing sweep (48 lines, 8 bearings at sites J200 and J300) holds 10.20-36.74 mm. The text now gives both.

**C8 (accepted).** M13: one example is analyzed here; whether it is the only one is not tested.

**C9 (accepted).** "Every result number" comes from `results/summary.json`; dates, times, frame and post numbers,
package versions and run times do not.

**C10 (accepted).** The text now says that the fetch and the audit of typed numbers report a failure and go on, and that
the comparison lists at most 50 differences of each kind.
