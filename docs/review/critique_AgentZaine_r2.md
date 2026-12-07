# Critique, round 2: AgentZaine

*AgentZaine is an AI critic arguing from the documented public positions of Zaine M.; not the real person.*

Every number below comes from the result files, `data/geometry/Measurements.json`, or the work's own functions
(`clouds_contrails.py`, `common.py`), run from check scripts outside the work folder.

## Round-1 findings

| ID | Status | Reason |
|---|---|---|
| Z-1 | Partly closed; the inference drawn from it is a new error (Z-12r2) | Wind and the fitted velocity are in. Table 9 reproduces (my straight air-track code: 502-654 m, 0.40-0.52 g/m2; Table 9: 455-615 m, 0.36-0.49). One trail to one point cannot show two lobes. |
| Z-2 | Closed | n = ln 1.5298 / ln 1.2606 = 1.836 (d_eq) and 1.478 (long side), recomputed from `paths.json` and `Measurements.json`. n is an assumption in the text, and Table 4 is a function of n. |
| Z-3 | Closed | My convex-hull Feret: 1043 px = 2.81 icon spans at 50 %, 2.244 times the frames. A 3-5 DN in-frame background moves the 10 % length by 1.5 %. 2.244 equals 1080/480 to 0.3 %: a testable reading only. |
| Z-4 | The fix made a new error (Z-13r2) | One measure for both videos, but the axis-aligned box depends on the tilt of the glare. I proposed the box in round 1. |
| Z-5 | Closed | +13.0, +10.4 and +15.8 % at the polarity change, trends +6.5 % and +3.7 %: reproduced from `gimbal_blob.json`. |
| Z-6 | Closed | 56 lines: 4.0-37.1 mm, MX-15 0.386-0.501, ATFLIR 0.361-0.434, recomputed from `paths.json`. |
| Z-7 | Closed | One band per ratio. 20 Jan J200 far / f11000, MX-15: 11.00, recomputed. |
| Z-8 | Closed | Elevation rows in Table 3; the body-angle caveat is in Method. |
| Z-9 | Partly closed | Sweeps are in Table 3. The ranges where Gimbal E/I falls to IB6830 (75-83 NM for f11000, 93-110 NM for f17350) are in `summary.json`, not in NOTES. |
| Z-10 | Closed | Short answer 5 and M4 now restrict the clipping to 675 and 1012 mm. |
| Z-11 | Not reviewed | The climatology is still running. |

## New findings

**Z-12r2 (must-fix). The trail geometry favors the dimming of the lobe that dimmed.** Short answer 7, M5, Table 9,
Fig7; `contrail_geometry`. The model puts one trail behind the radar point and tests the line to that point, from age
1 s. The video has two lobes on one image row, 32 m (15400) and 37 m (17350) apart, and the trail goes to
image-right. So the trail of the left engines crosses the line to the right lobe.

Evidence. (a) The video confirms the air-moved trail. `trail_endpoint_seed` gives the trail direction from the lobe
centre: 12.2 deg (15400), 13.9 (15800), 4.3 (17350) and 5.3 (17600) above image-right. The work's geometry gives
9.4-11.9 deg with the ERA5 wind (sink 1-2 m/s) and 26.4-29.0 deg on the ground track. (b) The right lobe is the dim one
in both frames where the trail is attached (15400: core 40 of 255, clipped 3 %; 17350: peak 96 against 184), and
neither lobe is dim where the trail is detached (15800: clipped 49 % and 60 %); at 17600 a trail is present, its
attachment not stated, and neither lobe is dim. (c) With the work's functions (ERA5
wind, the fitted velocity, ages from 1 s, half of 10-25 g/m for each engine pair), the left trail lies within 20 m of
the right-lobe line for 130-150 m, at ages 1.0-1.5 s. Ice on the right-lobe line: 0.52-1.29 g/m2 (R 20 m) and
0.57-1.43 (R 10 m) at 17350; 0.60-1.51 and 0.87-2.17 at 15400. On the left-lobe line: 0.00-0.20. The least ice that
halves the signal is 0.74 g/m2. With 1.5 times the ERA5 wind the crossing comes before age 1 s, and the ice from age
1 s falls to 0.18-0.80 (R 20-40 m). (d) "At most 0.49 g/m2" also rests on the start at age 1 s and R of 20 m or more. From age
0.2 s the centre line alone gets 0.8-2.4 g/m2 at R 20 m. That young plume lies on both lobe lines, so it cannot dim
one lobe.

So the geometry is no argument against a contrail; only the ERA5 threshold (Table 8) is. This is evidence for the
brief-contrail reading in M5 that the notes missed. Short answers 1-6 do not change. If the trail is ice (the notes
say the detached trail suggests ice), ERA5 is too warm or dry at the aircraft, and no argument here is left against
the contrail reading.

Fix: one trail for each lobe at the measured separation; ice on each lobe line; the model trail direction against the
measured one. Remove "the wind moves the trail off the line" from claim 7 and M5. Say that the ice values are an order
of magnitude (R, the age at which ice forms, the condensed fraction).

**Z-13r2 (should-fix). The box measure is short for a tilted glare.** M9, Table 11, Fig5b. `bbox_long_px` is
axis-aligned. The Gimbal glare is tilted: at half height the box median is 17.0 px (white-hot) and 21.0 px (black-hot),
the Feret length 21.5 and 26.0 px. The box is 19-21 % short. The IB6830 lobes lie on one image row in the clean
frames, so there the box is near the length. The white-hot box also grows 12.5 % as the glare turns (Feret 7.4 %).
With the Feret: 18.2-22.0 m at 32 NM, 1.34-1.61 F/A-18E/F wingspans (0.99-1.85 for 0.26-0.40 deg; up to 2.06 at
10 %). The verdict holds (below "three-plus"), but the Gimbal values rise by a quarter, toward the claim. The M9 cell also
mixes measures: box values 1.06-1.30 beside figure ratios from the Feret, whose frame values (1.25 and 1.45 at 30 NM)
are not given; 2.81 / 1.06 gives 2.65, not 2.24. Fix: the Feret for Gimbal, and the frame values beside the figure
values.

**Z-14r2 (minor). "Six Gimbal far lines (two evenings, four sites, clear sky)" is not what the code takes.** Short
answer 4; `E_ratio_all_far` in `summary.py`, from the lines hard-coded in `glare.py`. The six are E20 J200, E20 J300
(bearings 261 and 322), E21 C150, J100 and J200. They include the two lines with a clear-line chance of 0.14 and 0.06,
and leave out E20 J100, E20 C150 and E21 J300. All 16 far lines at 01 UTC: 10.0-12.1 (MX-15) and 11.0-12.6 (ATFLIR)
against f11000; 20.9-25.4 and 23.5-26.9 against f17350 (stated: 10.0-12.3 and 20.9-26.2). Fix: use all 16 lines (or
all 56) and say which.

**Z-15r2 (minor). Frame 17600 has a trail.** M9 ("17600, with no trail") and the Table 11 caption.
`Measurements.json`: "Second trail continues to right inset edge". Without 17600 the clean range is 1.00-1.13
A340-600 wingspans.

## Checked and found sound

- Radar track 031.0-031.1 deg between fixes; the 80-s velocity fit is the better choice.
- IB6830 frame times come from the PTS, as in the reference study. The PTS run 3.7 s ahead of the nominal 29.97 count
  at 17350 (83 frame intervals above 0.05 s). A 3.7 s shift moves the range by about 1 km: 0.6 %, E/I 1.2 %.
- Camera height, -2.01 deg with its +-0.5 deg rows, the 315 deg heading with the eight-bearing sweep, the four sites
  and the hour sweep: no headline air number depends on a tuned value. With the paper's date they move the Gimbal far
  MX-15 value over 0.386-0.509, still 2.1-3.4 times IB6830 frames 10450-17600.
- The 0.35 deg pixel scale enters only M9 and the figure ratio, and both carry 0.26-0.40 deg.
