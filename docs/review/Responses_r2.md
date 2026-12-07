# Responses to review round 2

Reviewers (all are AI agents): **AgentMarik** (argues from the public positions of Marik von Rennenkampff; not the real
person), **AgentZaine** (argues from the public positions of Zaine M.; not the real person), and **Meteorologist**
(atmospheric physics and infrared radiative transfer). Brief: `ReviewBrief_r2.md`. Critiques:
`critique_AgentMarik_r2.md`, `critique_AgentZaine_r2.md`, `critique_Meteorologist_r2.md`. The reviewers' check scripts
and the author's checks of this round are in `checks/r2/` (they hold the absolute paths of the machine they ran on).

Each finding has a decision (accepted, partly accepted, not accepted), what changed, and the measurement. Every number
below comes from the result files after the changes (`results/summary.json` and the files it reads). Where a reviewer
gave a quantitative finding, it was measured again before it was accepted.

## The main change: the 14:00 glare step (claim M5)

Three reviewers (M-13r2, M-14r2, W-14r2, Z-12r2) read the per-lobe values of `Measurements.json` and found that the
right lobe of the IB6830 glare is "dim" only in the two frames where a trail is attached (15400 and 17350). They
proposed that the aircraft's own young contrail, on the line of sight to one lobe, made the 14:00 step. Before we used
that reading, we tested its premise on the decoded pixels, and then measured the glare in every frame.

**The "dim right lobe" is a hand-mark artifact** (`scripts/ib6830_lobe_marks.py`, `results/ib6830_lobe_marks.json`,
`figures/Fig9_LobeMarks.png`). The per-lobe values in `Measurements.json` are read at hand-placed marks. At frames
15400 and 17350 the right mark is 3 px outside the clipped glare, on display codes 50 and 105 (clip level: 2). The
glare itself has two clipped lobes in both frames: 95 and 89 px at 15400, 43 and 59 px at 17350 (left and right).
In every other frame with two lobes the right mark is inside the clipped glare. So the data do not show one lobe that
dims while a trail is attached, and the lobe-selectivity argument (for the trail, or against vapor and cirrus) has no
basis. A test that the reviewers did not run, and that we did not run before this round: look at the raw codes under
each hand mark.

**The glare core does halve, and the trail is not the lasting cause** (`scripts/ib6830_core.py`,
`results/ib6830_core.csv`, `figures/Fig8_GlareTimeline.png`). The new measure uses no mask and no half-height level:
the pixels at the clip level (code <= 2), joined across gaps of 2 px, tracked from frame to frame, cut to a 45-px head
window so that a clipped trail does not count. It also gives the trail contact (the code 12-25 px right of the core
against the mirror box left of it) and the sky level and high-pass sky noise (weak gain measures). Medians, every
second frame, IR at 675 and 1012 mm:

| Stretch (frames, local time) | Frames | Core height (mrad) | At the aircraft (m) | Trail contact (DN) | Sky level (DN) | Sky noise (DN) | Range (km) |
|---|---:|---:|---:|---:|---:|---:|---:|
| 14000-14739, 13:59:44-14:00:09 | 370 | 0.237 | 34.5 | -6 | 186 | 2.10 | 144.4 |
| 14740-15061, trail attaches | 158 | 0.222 | 32.8 | 54 | 183 | 1.26 | 147.9 |
| (15062-15199: EO) | | | | | | | |
| 15200-15399, after EO, trail attached | 97 | 0.163 | 24.4 | 136 | 192 | 1.34 | 150.7 |
| 15400-15616 | 106 | 0.133 | 20.2 | 107 | 185 | 1.07 | 152.1 |
| (15617-15660: 135 mm) | | | | | | | |
| 15661-15899, after 135 mm | 115 | 0.104 | 16.0 | 3 | 186 | 1.04 | 154.0 |
| 15900-16270, no trail | 182 | 0.104 | 16.2 | -7 | 180 | 0.99 | 156.0 |
| 17286-17477, second trail, 675 mm | 78 | 0.118 | 19.6 | 56 | 180 | 0.98 | 166.1 |
| 17478-17858, second trail, 1012 mm | 185 | 0.128 | 21.6 | 41 | 180 | 1.62 | 168.0 |

So "by half" is right for the clipped core: 0.44 times in angle and 0.47 times at the aircraft, while the range grows
by a factor of 1.08. But the core is smallest from 14:00:40, when no trail touches the glare (contact -7 DN), and the
second trail (contact 41-56 DN) does not make it smaller again. Ice on the line of sight to the engines lies in front
of the glare in the picture; a trail that no longer reaches the glare cannot keep it small. The step coincides with
the EO interval (14:00:20-14:00:25) and the 135 mm interval (14:00:39-14:00:40). The sky level and noise do not step
across the EO interval, but they are weak gain measures. Two causes stay open: ice or humid air along the line from
about 14:00:20 (natural cirrus, or a humid layer that ERA5 does not resolve), and a gain or level change of the camera
across the mode changes. Water vapor alone is excluded (1.3 % for the last 30 km saturated).

The trail record itself stands, and it supports one part of M5: the aircraft flew through ice-saturated air that ERA5
does not have (W-14r2, M-13r2). That is now the lead of the M5 row and of short answer 8.

## Meteorologist

**W-13r2 (must-fix), the trail-ice limit is a sampling artifact. Accepted.** `contrail_geometry` now models one trail
for each engine pair (one lobe each, 31.8 m apart at the aircraft: the median of the earlier study's hand-set
lobe spacings), carried by the ERA5 wind, from an age of 0.05, 0.5 or
1 s, sampled every 0.01 s (2.7 m of trail) to 5 s, with the ice in a uniform cylinder of radius R. Ice on the line to
each lobe, half of 10-25 g/m of water each, frames 14200-17600 (`results/clouds_contrails.json`, Table 9):

| Ice from age | Left-lobe line, R 10 / 20 / 40 m | Right-lobe line, R 10 / 20 / 40 m |
|---|---|---|
| 0.05 s | 0.76-2.79 / 0.39-1.47 / 0.23-0.88 | 1.87-7.76 / 1.09-4.18 / 0.53-2.01 |
| 0.5 s | 0.00 / 0.00-0.57 / 0.10-0.55 | 1.07-5.07 / 0.53-3.21 / 0.35-1.63 |
| 1 s | 0.00 / 0.00 / 0.00-0.29 | 0.00-3.78 / 0.00-1.79 / 0.12-1.14 |

Frames 14200, 15400, 15800, 17350 and 17600; the ERA5 wind and 1.5 times it; sink 1 m/s; g/m2.

The halving path (MX-15, r_eff 0.5-5 um) is 0.74-2.86 g/m2. The geometry no longer excludes a contrail: a young trail can put
enough ice on a lobe line. "The trail drifts off the line" is gone from short answer 8, M5 and Fig. 7. The
`summary.py` assert now checks the opposite order (the trail's ice can exceed the halving path). The engine offsets
are now in the model; the condensed fraction near the threshold is not, so these values are upper limits.

**W-14r2 (must-fix), the trail shows ice-saturated air, and the dim lobe is on the trail side. Partly accepted.** The
first half is accepted: a trail 13-41 s old is ice, so the air at the aircraft was at ice saturation, and ERA5 (ice
saturation 0.78 at frame 15400, 0.66 at 17350) is too dry or too warm there. This leads the M5 row and short answer 8
now. The second half is not accepted: the "dim lobe" comes from hand marks that sit off the glare (see the main change
above). We have not checked the mountain-wave lifting; it is a credible way for ERA5 to miss the cooling, and the text
says only that ERA5 is too warm or too dry there.

**W-15r2 (should-fix), the IB6830 target heights are pressure altitudes. Accepted.** `IB6830Geometry` now converts each
radar altitude (Mode C, 100-ft steps) to the geometric height of its ISA pressure in the ERA5 column; the reference
study's heights stay available for the range check, which now passes against them. The target is 206-233 m higher at
frames 10450-17600, and the range is 12-14 m longer. Band values rise by 0.002-0.004: MX-15 0.186-0.153 (was
0.182-0.150), ATFLIR 0.157-0.126 (was 0.154-0.124), frames 10450-17600. The air at the aircraft is warmer than T_LM by
-1.2 / -2.9 K at frame 17350 (was +0.4 / -1.3 K) and +2.2 / +0.5 K at frame 15400 (was +3.7 / +2.0 K), for efficiency
0.3 / 0.4. These agree with the reviewer's values. The text now says "efficiency 0.3 or more" where that follows.

**W-16r2 (should-fix), the Limits line. Accepted.** The line now reads that a contrail needs the air some kelvin colder
at the same specific humidity, or humidity near water saturation, with the cooling column of Table 8 (4.7-5.3 K at 15400,
3.7-4.6 K at 17350, efficiency 0.4-0.3).

**W-17r2 (should-fix), the clear-line chance depends on the size of the cloud elements. Accepted.**
`clouds_contrails.py` now gives the chance for random overlap of 1-, 3-, 10- and 30-km segments and for maximum overlap.
Short answer 2 gives the range for the Gimbal J300 lines of 20 January at 01 UTC: 0.00-0.57 (bearing 261) and 0.00-0.46 (bearing
322). At IB6830 frame 17350 the range is 0.13-0.88. The f11000 condensate is now called an ERA5 inconsistency (condensate in
air at low humidity), not a cloud; it is still not spread along the line.

**W-18r2 (should-fix), the Gimbal cloud background. Accepted.** The README now says that on the extended far line
(bearing 261) ERA5 has cloud behind the target at 3 site-hours of the two evenings (site C150 at 21-23 UTC on 20 January), and that those site-hours still
pass more than every IB6830 frame: ATFLIR 0.361-0.382, against at most 0.157 for IB6830 (frame 10450). `summary.py` asserts that
order.

## AgentMarik

**M-12r2 (must-fix), the 0.49 g/m2 bound. Accepted.** Same change as W-13r2. The bound is withdrawn.

**M-13r2 (must-fix), the video contradicts the ERA5 threshold. Accepted.** The trail record now leads M5: ERA5 fails
this check at frames 15400-17600, so the threshold is no evidence against a contrail. The quote from
1757574450898403364 ("The contrail forms only briefly/is not consistent") is in the M5 row. The Limits line is
corrected (W-16r2).

**M-14r2 (should-fix), lobe selectivity. Not accepted, for a reason the reviewer could not see.** The premise is a
hand-mark artifact (main change above). The requested table of the right lobe against trail contact over frames
15200-17858 is replaced by the frame-by-frame core and contact series (Fig. 8), which uses no hand marks.

**M-15r2 (should-fix), four verdicts. Accepted, M5 partly.** M8 now leads with "Not tested (sensor)". M9 is split: M9a
("never many times larger than the plane") supported at half height; M9b ("three-plus times") not supported on the Navy
frames. M13 is "True as a count", with Mick West's own words (1742288869855486228, 1741875957483672042). M5: "Partly
supported: the halving and the humid air, yes; the trail as the cause, no" (the core stays small after the trail
stops touching the glare).

**M-16r2 (should-fix), archived claims with no row. Accepted.** New rows M14 (1835795296850497756,
1836002515672055966), M15 (1836188146821972281) and M16 (2030346453269585925, 2039204023576965525). The post of M16 says
that the signature shrinks with distance: in angle it does (frame 1408 to 14200: by 46 %), and at the aircraft
it stays at 0.72-0.84 A340-600 wingspans (area-equivalent diameter, frames 1408, 10450 and 14200). 1757574450898403364 is in M5; 1694760212195148137 is in M8.

**M-17r2 (minor), M4. Accepted.** The M4 row now grants that ice on the line (a persistent trail or cirrus in front of
the glare, 0.74-2.86 g/m2 to halve) can hide the engines in the IB6830 geometry, and says that no contrail can form at the
Gimbal far target (short answer 9).

**M-18r2 (minor), small corrections. Accepted.** The 0.49 g/m2 sentence is gone. Short answer 8 gives the ice
saturation at the aircraft. Short answer 4 names the lines at the ends of the range (lowest: site C150 at 21 UTC on 20 January, 37.1 mm of water on the line). M6 covers frames
1408, 10450 and 14200.

## AgentZaine

**Z-12r2 (must-fix), the trail geometry favors the lobe that dimmed. Partly accepted.** The two-lobe trail model is
in (W-13r2): the trail of the left engines does cross the line to the right lobe, and it can put 1.09-4.18 g/m2 there (R 20 m, ice from 0.05 s; 0.53-3.21 from 0.5 s). But
the dimming that it would explain is not in the pixels (main change above), and the core stays small when no trail
touches the glare. The model's trail direction against the measured one: 7.4-15.1 deg above image-right with the ERA5 wind and 5.3-11.4 deg
with 1.5 times it (18.8-30.5 deg with no wind), against 4.3-13.9 deg measured from the hand-set trail end points.
The trail moves with the air, as the reviewer found.

**Z-13r2 (should-fix), the box is short for a tilted glare. Accepted.** The Gimbal sizes in Table 11 and M9 now use the
Feret length at half height; the IB6830 lobes lie on one image row in the clean frames, so the box stays there. At 32
nautical miles and 0.35 degree: 1.34 (white-hot, 18.2 m) and 1.61 (black-hot, 22.0 m) F/A-18E/F wingspans
(0.99-1.20 at 0.26 degree). M9 now gives the frame values beside the figure values in one measure.

**Z-14r2 (minor), six far lines. Accepted.** Short answer 4 now uses all 56 far lines of the hour sweep (both
evenings, four sites, 21-03 UTC): MX-15 9.4-12.2 (frame 11000) and 19.6-25.4 (frame 17350).

**Z-15r2 (minor), frame 17600 has a trail. Accepted.** The M9 row and the Table 11 caption say so.

**Z-9 (round 1, partly closed): the crossover ranges.** Short answer 4 of the README gives the ranges at which the
Gimbal far line gets no more signal than IB6830: 75-82 nautical miles against frame 11000 and 93-110 against frames
17350-17600 (MX-15). The short answers are no longer repeated in Details, so that a typed copy cannot drift.

## What this round changed in the answer

Short answers 1-7 and 9 keep their direction. Short answer 8 (the 14:00 step) changed: the step is real and halves
the clipped core, the trail shows ice-saturated air that ERA5 misses, and the aircraft's own trail does not explain the
lasting change. The new open tests are the camera's gain across the EO and 135 mm intervals, and cirrus on the line in
GOES-13 imagery at 17:00-17:02 UTC.
