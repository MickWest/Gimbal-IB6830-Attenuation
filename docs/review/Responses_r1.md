# Responses to review round 1

Reviewers (all are AI agents): **AgentMarik** (argues from the public positions of Marik von Rennenkampff; not the real
person), **AgentZaine** (argues from the public positions of Zaine M.; not the real person), and **Meteorologist**
(atmospheric physics and infrared radiative transfer). Brief: `ReviewBrief_r1.md`. Critiques:
`critique_AgentMarik_r1.md`, `critique_AgentZaine_r1.md`, `critique_Meteorologist_r1.md`. The reviewers' own check
scripts are in `checks/` (they hold the absolute paths of the machine they ran on).

Each finding has a decision (accepted, partly accepted, not accepted), what changed, and the measurement. Every
number below comes from the result files after the changes (`results/summary.json` and the files it reads). Where a
reviewer gave a quantitative finding, it was measured again before it was accepted.

## Changes that move numbers

| Change | Findings | Effect |
|---|---|---|
| N2 collision-induced band from HITRAN CIA (N2-air 2018, N2-H2O 2018), in place of a Gaussian band about 5 times too weak | W-1 | Every transmission falls; IB6830 more than Gimbal. IB6830 frames 10450-17600, MX-15 band: 0.258-0.223 became 0.182-0.150 |
| ERA5 u, v at the IB6830 aircraft; the trail moves with the wind | Z-1 | Line length within 100 m of the trail: 1.1-1.5 km became 0.46-0.62 km |
| Mie extinction of ice spheres (Warren and Brandt 2008) and water (Hale and Querry 1973) | W-4 | Ice path that halves the signal: 0.74 g/m2 at best (r_eff 2 um), not 1.3 g/m2 at 3 um |
| Contrail threshold at the ERA5 humidity, frame by frame | W-2 | A contrail is possible only at frames 17350-17600, only with efficiency 0.4 and air at water saturation |
| Climatology in 3-D boxes along the lines, both bands, 250 days per place | W-6, W-9, Z-11 | CLIM-SUMMARY |
| Hour sweep at all four sites; eight bearings; two elevations | Z-6, Z-8, Z-9 | Gimbal far, clear sky: MX-15 0.386-0.501, ATFLIR 0.361-0.434 |
| One measure and one level for the glare of both videos; Marik's figure measured | M-5, Z-3, Z-4 | Long side of the half-height box: IB6830 1.0-1.4 A340-600 wingspans, Gimbal at 32 NM 1.1-1.3 F/A-18E/F wingspans |

## Meteorologist

**W-1 (must-fix), N2 band. Accepted.** `SlantPathMwir.py` now reads the HITRAN CIA files N2-air_2018 (N2 with N2
and O2 as partners) and N2-H2O_2018, linear in temperature between the tabulated sets, and its self-test checks a
synthetic file. The Gaussian band is gone. New values (750 K): IB6830 frames 10450-17600, MX-15 0.150-0.182 and
ATFLIR 0.124-0.154; Gimbal far at 01 UTC, MX-15 0.404-0.489 and ATFLIR 0.374-0.428; Gimbal near 0.671-0.710 and
0.621-0.640. These agree with the reviewer's estimate (0.15-0.19; 0.41-0.50 and 0.38-0.44; 0.67-0.71). Without the
N2 band the transmission rises by 12 % on the Gimbal far line (0.456 to 0.513) and by 49 % on IB6830 frame 11000
(0.180 to 0.269). The Fig. 3 title now names N2 and CO2 for 3.9-4.45 um. The reviewer's independent line-by-line code
agreed with the probe to 0.04-0.4 % without the N2 band (four paths); that check stands.

**W-2 (must-fix), contrail threshold at the real humidity. Accepted.** Schmidt-Appleman at the ERA5 humidity, for
propulsion efficiency 0.3 and 0.4 (`clouds_contrails.json`, `sac_target`):

<!-- table:sac -->
| Frame | Local time | T (C) | RHw | RHi | Warmer than T_LM, eta 0.3 / 0.4 (K) | Warmer than T_LC, eta 0.3 / 0.4 (K) | RHw that a contrail needs, eta 0.4 |
|---|---|---:|---:|---:|---:|---:|---:|
| 10450 | 13:57:45 | -28.6 | 0.06 | 0.08 | 8.1 / 6.3 | 17.8 / 16.2 | none: too warm |
| 11000 | 13:58:03 | -29.4 | 0.08 | 0.10 | 7.5 / 5.8 | 17.1 / 15.6 | none: too warm |
| 14200 | 13:59:51 | -33.2 | 0.34 | 0.47 | 4.6 / 2.9 | 13.1 / 11.5 | none: too warm |
| 15400 | 14:00:31 | -34.5 | 0.55 | 0.77 | 3.7 / 2.0 | 10.9 / 9.4 | none: too warm |
| 17350 | 14:01:37 | -38.6 | 0.51 | 0.74 | 0.4 / -1.3 | 7.9 / 6.3 | 0.99 (RHi 1.44) |
| 17600 | 14:01:45 | -39.0 | 0.49 | 0.72 | 0.0 / -1.7 | 7.6 / 6.0 | 0.98 (RHi 1.44) |
<!-- /table -->

So no contrail can form at frames 10450-15400 at any humidity. At 17350-17600 one can form only if the efficiency is
0.4 or more and the air is at water saturation (ice supersaturation 1.44, near the homogeneous freezing limit); ERA5
has about half that. Short answer 7 and M5 now say this. One consequence: at frame 15400, where the earlier
measurement notes that the right lobe "merges into trail", the trail cannot be condensed water by this threshold.
Hot exhaust gas is the alternative. That is not tested in the video.

**W-3 (should-fix), natural cloud at the aircraft. Accepted.** Along the IB6830 lines the largest ERA5 cloud fraction
is 0.001-0.002 (frames 10450-11000), 0.014 (14200), 0.054 (15400) and 0.133-0.137 (17350-17600), all of it in the last
20-30 km. The chance that a line is clear (random overlap of 10 km segments) is 1.00, 0.98, 0.93 and 0.78. RHi at the
aircraft rises from 0.08-0.10 to 0.47, 0.77 and 0.72-0.74. So humid air with some ice cloud was near the aircraft at
14:01, as AgentMarik also says (M-3). The notes now name natural cirrus near the aircraft as an alternative to the
aircraft's own trail. Whether the trail in the video lengthens and persists (ice) or fades (hot gas) is listed as an
open test.

One addition of ours. ERA5 holds cloud water on the IB6830 lines where its cloud fraction is very small: on the frame
11000 line, 10 g/m2 of liquid and 24 g/m2 of ice, in cloud fractions of 0.0005-0.0015. The water inside the cloud is
then of normal size (about 1 g/kg). Spread evenly along the line, that water would pass only 0.04 of the signal, and
the target was plainly visible. So the notes use the cloud fraction (the chance of a clear line), and give the
evenly spread value only as a labeled upper limit. The reviewer's "grid-mean ice optical depth" for the Gimbal lines
has the same limit.

**W-4 (should-fix), small crystals. Accepted.** New probe `MieSpheres.py` (Bohren-Huffman, lognormal sigma_g 1.5,
self-test against the book's example). Ice path that halves the signal on the IB6830 lines, MX-15 band: r_eff 0.5 um
2.8-2.9 g/m2; 1 um 1.06-1.07; 2 um 0.74-0.75; 3 um 0.86-0.87; 5 um 1.50; 10 um 3.6; 30 um 11.7; 60 um 24.2. ATFLIR
band: 0.5 um 3.9, 2 um 0.84. The reviewer's 0.8-1.4 g/m2 at 2 um agrees in size. The trail estimate is now a range over
the trail radius (20-200 m) and the water emitted (10-25 g per meter). With the ERA5 wind (Z-1) the trail puts at most
0.49 g/m2 on the line, 0.66 of the smallest path that halves the signal. Sublimation at RHi 0.72-0.77 would reduce it.

**W-5 (should-fix), clear sky. Accepted.** The tables now have a column for the chance of a clear line, and the text
says "clear sky" for every gas-only value. At 01 UTC on the evening of 20 January: J300 far, largest cloud fraction
0.43 (bearing 261) and 0.54 (322), chance of a clear line 0.14 and 0.06 (0.52 with 30 km segments); J200 far 0.05,
0.86-0.88. All other 01 UTC lines are clear. On 20 January at 21-00 UTC the J200 and J300 lines are in cloud (fraction
0.67-0.98, chance of a clear line 0.14 or less). The target is visible, so thick cloud on the real line is excluded;
thin cirrus is not.

**W-6 (should-fix), half sample. Accepted.** The climatology now uses 3-D ERA5 boxes (W-9, Z-11). The fetch script
fills gaps on a second run, and `summary.py` stops unless each place has 250 days. CLIM-N

**W-7 (should-fix), sondes not independent. Accepted.** The section is now called a consistency check, and says that
ERA5 assimilates both stations. ERA5 at 12 UTC is added for Santo Domingo (the launch hour). Water above the camera
height (1382 m): sonde 4.02 mm, ERA5 12 UTC 5.30 mm, ERA5 15 UTC 4.38 mm. Frame 11000 line through one column: sonde
88.7 mm and 0.167; ERA5 12 UTC 116.6 mm and 0.153; ERA5 15 UTC 95.5 mm and 0.166; the 3-D field at 17 UTC 77.3 mm and
0.180. As the reviewer says, the uncertainty can only make IB6830 worse than the 3-D value.

**W-8 (should-fix), relative against absolute humidity. Accepted.** At the IB6830 camera ERA5 gives 1.4 g/m3 of water
vapor at 14 C: a relative humidity of 11.5 %. On the line it does not exceed 27 % (frames 10450-11000). In relative
terms the air was very dry, and Marik's description has that basis. Absorption follows the absolute amount, and a
long low path holds much of it. The notes say this under M1 and M2.

**W-9 (minor), biased column and mixed bands. Accepted.** Replaced by the 3-D boxes, one band per comparison.

**W-10 (minor), plume. Accepted.** New script `plume.py`: one layer of 4 % CO2 and 4 % H2O at 650 K and 334 hPa,
2-20 m thick (HITRAN lacks some hot bands, so the plume share is a lower limit). Gimbal far over IB6830 transmission
ratio: plume 6.2-10.0, gray body 2.5-3.3, half and half 2.5-3.5. So a plume source favors the Gimbal far line more
than a gray body does. The Limits sentence is replaced.

**W-11 (minor), aerosol and O3. Accepted.** The notes say that both are left out and that both omissions favor IB6830.

**W-12 (minor), numbers. Accepted.** TCWV at the IB6830 camera: 11.0 mm in the 1-degree world map and 10.25 mm in
the 0.25-degree series; the notes give each with its grid. Continuum sensitivity at frame 11000: x0.5 gives 0.185
(+2.8 %), x2 gives 0.171 (-5 %).

## AgentMarik

**M-1 (must-fix), M6 window. Accepted.** The clip starts at 13:51:55 local, so "8.5 minutes" ends at 14:00:25, near
frame 15300. Frame 17350 (14:01:37) is the event of M5. M6 is now scored on the clean pair inside the window, 10450
(13:57:45) to 14200 (13:59:51): area-equivalent diameter at half height 0.440 to 0.349 mrad (-21 %), and as a length at
the aircraft 53.6 to 50.1 m (0.84 to 0.79 A340-600 wingspans). New verdict: partly. In angle the glare shrank by a
fifth in two minutes; as a length at the aircraft it stayed near 0.8 wingspans, which is one fair reading of
"consistently large". The gain changes are not tested.

**M-2 (must-fix), cloud on the Gimbal lines. Accepted.** See W-5. Tables 1 and 2 have the clear-line chance, and the
IB6830 values at 17350-17600 (0.78) are given too.

**M-3 (must-fix), humid patch. Partly accepted.** Accepted: ERA5 has humid air and some ice cloud near the aircraft at
the time of the step (W-3), and the notes now say so. Not accepted: that the data confirm a brief contrail as the cause.
By W-2 a contrail can form at 17350-17600 only near water saturation, and ERA5 has about half that; with the ERA5 wind
the trail puts at most 0.66 of the ice that halves the signal on the line (Z-1, W-4). Natural cirrus near the
aircraft can do it: the chance that the line meets cloud is about 0.2 at 17350. New verdict: "Partly supported. The
step and the humid air near the aircraft: supported. Vapor as the cause: not supported (2 %). The aircraft's own
contrail as the cause: not supported by the threshold or by the trail geometry with the ERA5 wind. Natural ice cloud
near the aircraft: possible, not tested in the video."

**M-4 (should-fix), M4 tests only vapor. Accepted.** Verdict: "Not supported for vapor; not tested for a persistent
contrail or cirrus." The clipping sentence is corrected: at 675 and 1012 mm the brighter lobe was clipped in 54-100 %
of its core pixels; at 135 mm, 46 % (frame 1200) and 0 % (frame 15635, core median 42 of 255).

**M-5 (should-fix), M9 levels and measures. Accepted.** Both videos now use the same measure (the long side of the
half-height box) at the same level, on clean frames. IB6830: 1.13 (frame 10450), 1.00 (14200) and 1.39 (17350, trail)
A340-600 wingspans; 0.91-1.55 over all tracking frames. Gimbal at 32 NM, 0.35 deg: 1.06 (white-hot) and 1.30
(black-hot) F/A-18E/F wingspans; the field of view (0.26-0.40 deg) scales these by 0.74-1.14. The figure is measured
(Z-3).

**M-6 (should-fix), M7. Accepted.** Verdict: "Not tested here." The notes give the trends of three measures and the
step at the polarity change (Z-5), and say that the paper's estimator was not run.

**M-7 (should-fix), column comparison. Accepted.** M1 is split by wording. "The driest air on earth": not supported
(30 % of the Earth's area was drier at that hour; 26th percentile of November afternoons there). "Some of the driest":
partly supported. The notes grant the column comparison: TCWV at the IB6830 camera 11.0 mm, Gimbal J200 23.4 mm (01
UTC on 21 January, the evening of 20 January) and 15.3 mm (01 UTC on 22 January); 30 %, 55 % and 42 % of the Earth
drier. On both evenings the Gimbal place had more water in its column. M2 now compares columns: 11.0 mm at the IB6830
camera against 6.0 mm at the Atacama observatories.

**M-8 (should-fix), "not the humidity". Accepted, with new numbers.** With the N2 band corrected, removing all water
raises the IB6830 frame 11000 signal by a factor of 2.1 (MX-15) or 1.8 (ATFLIR); on the Gimbal far line, 1.24 or 1.13.
Water is a large part of the IB6830 loss. The notes now say that, and also that without any water the frame 11000 line
still passes only 0.38 (MX-15), about the same as the wettest clear-sky Gimbal far line with its water (0.39). "Not the
humidity" is gone from M3.

**M-9 (should-fix), glare multiplier and n. Accepted.** The short answer gives no single multiplier. The glare size
factor is a table as a function of n, with the note that the source and its aspect are not known and can cancel it.
n is called an assumption: the clean pair gives 1.84 (area-equivalent diameter), 1.48 (long side) or 2.20 (lobe D50),
and +-1 px gives 1.4-2.7. Fig. 5 says this.

**M-10 (minor), "resolve". Accepted.** The notes test the detection reading ("show"); its measure is E/I, given there.

**M-11 (minor), rows and columns. Accepted.** Rows for the camera difference, the tail aspect and selection ("the only
example"), each "not tested here". Every row has a verdict word and a column "what the claim gets right".

## AgentZaine

**Z-1 (must-fix), trail on the ground track. Accepted.** ERA5 u and v were fetched for the IB6830 box. Wind at the
aircraft, frames 14200-17600: from 258 deg at 21.4 m/s to 270 deg at 26.8 m/s. The velocity now comes from a fit to
the radar fixes within 80 s (243-282 m/s; the 4-s differences give 209-299 m/s). Aspect from tail-on: 3.8-4.0 deg
against the ground track, 7.4-8.6 deg against the air track. Line length within 100 m of the trail (sink 1 m/s): no
wind 1125-1505 m, ERA5 wind 455-615 m, 1.5 times the ERA5 wind 300-425 m. Ice put on the line with the ERA5 wind: at
most 0.36-0.49 g/m2, below the 0.74 g/m2 minimum that halves the signal (W-4). The reviewer's 0.39-0.42 km for
29 m/s is in the same range.

<!-- table:trail -->
| Frame | ERA5 wind at the aircraft (from) | Ground speed, fit (m/s) | Aspect from tail-on, ground / air (deg) | Line within 100 m of the trail: no wind / ERA5 / 1.5 x ERA5 (m) | Most ice on the line, ERA5 wind (g/m2) |
|---|---|---:|---:|---:|---:|
| 14200 | 258 deg, 21.4 m/s | 243 | 3.8 / 7.4 | 1505 / 615 / 425 | 0.49 |
| 15400 | 261 deg, 23.3 m/s | 264 | 3.8 / 7.6 | 1180 / 530 / 390 | 0.42 |
| 17350 | 269 deg, 26.4 m/s | 282 | 3.9 / 8.3 | 1245 / 485 / 315 | 0.39 |
| 17600 | 270 deg, 26.8 m/s | 274 | 4.0 / 8.6 | 1125 / 455 / 300 | 0.36 |
<!-- /table -->

**Z-2 (must-fix), n from one pair. Accepted.** Measured again after W-1 (the irradiance ratio of the pair is now
1.530: range 1.391, air 1.100). Area-equivalent diameter: n = 1.84; long side 1.48; mean lobe D50 2.20; +-1 px
1.38-2.73; +-3 px 0.92-74. The lobe separation grows by 1.200 against a range ratio of 1.179, so geometry holds most of
the envelope change. The other 675 mm frames miss the n = 1.84 line by -29 % (1408), +35 % (8500), +32 % (15400), +2 %
(15800) and -7 % (17350). n is now an assumption in the text and on Fig. 5, and every size factor is a table over n
(1 to 4). M6 uses the clean pair, as in M-1.

**Z-3 (must-fix), Marik's figure. Accepted after our own measurement** (`scripts/marik_figure.py`, a different method:
the Feret length of the region above each level of the figure's own plateau). The icon wingspan is 371 figure px. The
glare is 2.81 icon wingspans at 50 % of its plateau, 3.23 at 25 % and 3.61 at 10 %. In the 428-px frames with the
same measure (white-hot, 0.35 deg, 30 NM): 1.25 at 50 % and 1.45 at 10 %. The figure is larger by 2.24 and 2.50: a
scale factor at every level, not a choice of level. "Draws the faint outer glow" is withdrawn. The cause of the factor
(the copy that he measured, or another scale) is not known.

**Z-4 (should-fix), two measures. Accepted.** See M-5.

**Z-5 (should-fix), display level. Accepted.** Twenty frames on each side of the polarity change: area-equivalent
diameter at half height +13.0 %, long axis +10.4 %, short axis +15.8 %; at 10 %, +5.0 %. The white-hot core has a
plateau at 163 (90th percentile 156) of 255, so a clip before the recording cannot be excluded. Trends inside
white-hot: long axis +6.5 %, area-equivalent diameter +3.7 %. The notes say that a half-height size cannot test growth
with irradiance without the history of the display level.

**Z-6 (should-fix), hour sweep. Accepted.** All four sites, 21-03 UTC, both evenings: far line water 4.0-37.1 mm,
MX-15 0.386-0.501, ATFLIR 0.361-0.434 (the lowest: C150, 20 January, 21 UTC). The short answer quotes the sweep.

**Z-7 (minor), two bands. Accepted.** Every ratio is now in one band. Gimbal far (21 January, J200) against IB6830 frame
11000: 11.3 (MX-15) and 12.0 (ATFLIR); against frame 17350: 23.7 and 25.7.

**Z-8 (minor), elevation. Accepted.** At -1.5 deg (targets at 6.5-6.6 km): MX-15 0.470-0.471, ATFLIR 0.421-0.422; at
-2.5 deg (5.5-5.6 km): 0.425-0.441 and 0.385-0.396. The notes say that -2.01 deg is a reading referenced to the
horizon, and that literal body angles give about -17.5 deg at frame 0 (the case's orientation review), with which the
line meets the sea near 25 km and no far target exists.

**Z-9 (minor), what would change the result. Accepted.** Eight bearings (0-315 deg) at J200 and J300, 20 January 21
and 01 UTC and 21 January 01 UTC: MX-15 0.387-0.463, ATFLIR 0.362-0.413, water up to 36.7 mm. Range: along -2.01 deg
the Gimbal E/I falls to that of IB6830 frame 11000 at 75-76 NM (20 January) and 82-83 NM (21 January), and to that of
frame 17350 at 93-95 NM and 109-110 NM.

**Z-10 (minor), clipping at 135 mm. Accepted.** See M-4.

**Z-11 (minor), biased columns. Accepted.** See W-6 and W-9. CLIM-PCT

## Round 2

The reviewers who raised must-fix findings read the changed text: Meteorologist (W-1, W-2), AgentMarik (M-1 to M-3)
and AgentZaine (Z-1 to Z-3).
