# Attenuation: IB6830 against Gimbal

Status: revised after review round 2, 2026-12-07. The reviewers are AI agents: AgentMarik and AgentZaine (each argues
from the public positions of a real person and is not that person) and Meteorologist (atmospheric physics). Their
critiques and the responses are in `docs/review/`. The tables are filled by `scripts/tables.py` from `results/summary.json`;
`ReportNumberAudit.py` lists any typed number in the text that no result file holds. Inputs and their hashes:
`PROVENANCE.md`. To run it all again: `replicate.sh`.

## The question

Mick West uses the IB6830 video (Chilean Navy, 11 November 2014: an MX-15 camera on a helicopter films an Airbus
A340-600 at 70-168 km) to show that the infrared glare of a distant jet engine can be large. Marik von Rennenkampff
says that this comparison is not valid: the IB6830 air was "literally the driest air on earth", so the attenuation
was small, and in normal humidity "IB6830 would be completely invisible". The counterpoint: in the far hypothesis
for Gimbal (ATFLIR, evening of 20 or 21 January 2015, off northeast Florida), the camera and the target are both
high, in air that holds little water.

This work calculates the attenuation along each line of sight, with the weather of each day, and the effect on the
received signal and the glare. It does not decide what the Gimbal object is.

## Short answer

The short answers are in `README.md`, with every number filled from `results/summary.json`. They are not repeated here, so that a typed copy cannot drift from the results.

## Marik von Rennenkampff's claims, one by one

The claim table is in `README.md`, with every number filled from `results/summary.json`. It is not repeated here, so that the two copies cannot drift.

## Method

**Lines of sight.** Straight chords between WGS84 ECEF points (curved Earth), 601 samples; refraction (k = 0.13) as a
sensitivity. IB6830: the camera track (helicopter, held at 1382 m) and the target track (from radar) interpolated to
each frame time (from `FramePTS.csv`; the clip starts at 16:51:55 UTC, 13:51:55 local). Gimbal: camera at the HUD
pressure altitude (25,010 ft, 375.9 hPa in the standard atmosphere, about 7.8 km in ERA5), elevation -2.01 deg
(Sitrec's reading referenced to the horizon; with literal body angles, -17.5 deg at frame 0 in the case's orientation
review, the line meets the sea near 25 km and no far target exists), bearings 261 deg (heading 315 deg assumed,
azimuth 54 deg left at frame 0) and 322 deg (7 deg right at the end), and eight bearings as a sweep. Slant ranges 6,
19 and 32 NM. Four sites: J100, J200, J300 on 30.3 N, 100-300 statute miles east of Jacksonville Beach, and C150, 150
miles off Cape Canaveral.

**Air.** ERA5 on pressure levels (z, t, q; cc, clwc, ciwc; u, v at IB6830), 0.25 deg, hourly, from NCAR RDA ds633.0.
Linear in time, bilinear in latitude and longitude, linear in height for T, ln p and ln q; geometric height from
geopotential. Gimbal at 01 UTC (sunset is near 22:30 UTC; the hour is not known), with a sweep over 21-03 UTC; the
paper's date (the evening of 24 January) as a sensitivity. IB6830 at each frame time (16:52-17:02 UTC).

**Consistency check of the air.** Radiosondes (NOAA IGRA v2): Jacksonville 72206 at 00 UTC on 21, 22 and 25 January,
and Santo Domingo, Chile, 85586 at 12 UTC on 11 November. ERA5 assimilates both stations, so agreement there checks the
processing, not ERA5 offshore. Gimbal far line through the sonde column against ERA5 at the station: 8.8 against 8.6 mm
(21 January), 12.3 against 13.9 mm (22 January). IB6830 frame 11000 through one column: sonde 88.7 mm, ERA5 at 12 UTC
116.6 mm, ERA5 at 15 UTC 95.5 mm; the 3-D field at 17 UTC gives 77.3 mm. Any error of this kind can only make IB6830
worse.

**Absorption.** Line by line from HITRAN (H2O, CO2, N2O, CH4, CO), Voigt profile within 1 cm-1 of each line on a
0.005 cm-1 grid, Lorentz wings to 25 cm-1, the 25 cm-1 pedestal removed for H2O (MT_CKD convention). Water continuum:
MT_CKD 4.3. N2 collision-induced band: HITRAN CIA N2-air (2018) and N2-H2O (2018), linear in temperature between the
tabulated sets. Cross-section tables on 10 pressures by 8 temperatures, with the path columns spread on the nodes
with bilinear weights in (ln p, T). Band values weighted by the photon radiance of a gray body at 500, 750 and 1000
K. The Meteorologist's own line-by-line code agreed with this code to 0.04-0.4 % on four paths (without the N2 band).

**Condensed water.** The largest ERA5 cloud fraction on each line and the chance of a clear line. The chance depends on
the size of the cloud elements, which ERA5 does not give: random overlap of 1-, 3-, 10- and 30-km segments, and maximum
overlap (one element along the whole line). The tables give the 10-km value; the text gives the range. ERA5 cloud water is a
grid-box mean, and it can sit in a very small cloud fraction: on the IB6830 frame 11000 line, 8 g/m2 of liquid and 25
g/m2 of ice in cloud fractions of at most 0.005, in air whose relative humidity (to water) is at most 0.27 on the line.
That is an inconsistency of ERA5, not a cloud. Spread evenly, that water would pass 0.05 of the signal, and the target
was plainly visible; so the cloud fraction, not the spread-out water, is the measure here. Ice and liquid extinction by Mie theory (spheres, Warren and Brandt 2008 for
ice, Hale and Querry 1973 for water, lognormal sizes with sigma_g 1.5). The Schmidt-Appleman contrail threshold
(Schumann 1996) at the ERA5 humidity, for propulsion efficiency 0.3 and 0.4. The IB6830 trail: one trail for each engine pair (one
lobe of the glare each, 31.8 m apart at the aircraft: the median of the earlier study's hand-set lobe spacings; the wing level and across the air velocity). Each point of age a
is the engine pair's position at the time t - a, moved by the ERA5 wind (and 1.5 times it) times a and down by 1 m/s
times a, sampled every 0.01 s to 5 s and every 0.05 s to 60 s. Ice (half of 10-25 g of water per metre for each pair)
fills a cylinder of radius R from an age of 0.05, 0.5 or 1 s; the ice on the line to each lobe is the line's length in
each cylinder times the ice density. The condensed fraction near the threshold is not modelled, so these values are
upper limits and an order of magnitude. The IB6830 radar altitudes are Mode C pressure altitudes (100-ft steps): each
becomes the geometric height of its ISA pressure in the ERA5 column (206-233 m higher at frames 10450-17600).

**Glare.** E/I = transmission / range^2 in one band. IB6830 sizes: the half-height measurements of an earlier study
(`Measurements.json`). Gimbal sizes: `gimbal_blob.py` on frames 2-1030 of the Navy release (428 x 428 px; frames 0
and 1 are the same picture as frame 2), with the same measures. A frame fails when its region at either level reaches
the background annulus (40 px from the target); the four failed frames, 371-374, are the display switch at the
polarity change, and every statistic leaves them out (Codex review B2; the rule was written after the review pointed
at those frames). Every Feret length (Gimbal frames, IB6830, Marik's figure) is the distance between the two farthest
pixel corners (Codex review B4). Marik's figure: `marik_figure.py`, with the same measure.

**Climatology.** Column water at both places for every day of the event month, 1995-2024; the world map of column
water at each event hour; and the same line-of-sight code on ERA5 3-D boxes around the lines, days 1, 4, ..., 28 of
2000-2024.

## Results

Table 1. IB6830, 750 K gray source.

<!-- table:ib_frames -->
| Frame | Local time | Range (km) | Target height (m) | Water (mm) | MX-15 3-5 um | ATFLIR 3.7-5 um | Largest cloud fraction | Chance of a clear line |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 1200 | 13:52:35 | 69.8 | 5143 | 56.5 | 0.234 | 0.204 | 0.000 | 1.00 |
| 8500 | 13:56:39 | 110.2 | 7169 | 68.5 | 0.196 | 0.166 | 0.001 | 1.00 |
| 10450 | 13:57:45 | 121.7 | 7577 | 73.5 | 0.186 | 0.157 | 0.003 | 1.00 |
| 11000 | 13:58:03 | 125.0 | 7687 | 74.8 | 0.183 | 0.154 | 0.005 | 1.00 |
| 14200 | 13:59:51 | 143.6 | 8302 | 83.2 | 0.169 | 0.141 | 0.018 | 0.98 |
| 15400 | 14:00:31 | 151.4 | 8521 | 87.8 | 0.163 | 0.136 | 0.071 | 0.90 |
| 17350 | 14:01:37 | 165.8 | 9055 | 95.1 | 0.154 | 0.128 | 0.123 | 0.77 |
| 17600 | 14:01:45 | 167.6 | 9116 | 96.2 | 0.153 | 0.127 | 0.125 | 0.77 |
<!-- /table -->

Table 2. Gimbal at 01 UTC, bearing 261 deg (the start of the video). Bearing 322 deg changes a transmission by at most
0.014 (MX-15) and 0.008 (ATFLIR), and the water by at most 2.2 mm.

<!-- table:gimbal_01z -->
| Evening | Site | Near, 6 NM: water mm / ATFLIR | Middle, 19 NM | Far, 32 NM | Far, MX-15 | Far: chance of a clear line, bearing 261 / 322 |
|---|---|---:|---:|---:|---:|---:|
| 20 Jan | J100 | 1.1 / 0.633 | 4.2 / 0.503 | 8.1 / 0.419 | 0.474 | 1.00 / 1.00 |
| 20 Jan | J200 | 1.3 / 0.631 | 5.7 / 0.497 | 14.4 / 0.401 | 0.445 | 0.86 / 0.88 |
| 20 Jan | J300 | 2.8 / 0.621 | 12.6 / 0.475 | 28.7 / 0.374 | 0.404 | 0.14 / 0.06 |
| 20 Jan | C150 | 0.4 / 0.640 | 2.0 / 0.515 | 5.4 / 0.428 | 0.489 | 1.00 / 1.00 |
| 21 Jan | J100 | 1.6 / 0.629 | 6.3 / 0.495 | 13.2 / 0.405 | 0.451 | 1.00 / 1.00 |
| 21 Jan | J200 | 1.5 / 0.630 | 5.8 / 0.497 | 11.7 / 0.409 | 0.456 | 1.00 / 1.00 |
| 21 Jan | J300 | 1.4 / 0.631 | 5.2 / 0.499 | 10.5 / 0.412 | 0.462 | 1.00 / 1.00 |
| 21 Jan | C150 | 1.1 / 0.633 | 4.4 / 0.503 | 8.8 / 0.417 | 0.470 | 1.00 / 1.00 |
<!-- /table -->

![Lines of sight and the water vapor along them](../figures/Fig1_Paths.png)

*The lines of sight on a curved Earth and the water vapor added up along each (IB6830 frames 11000 and 17350; the Gimbal line at site J200 on the 21 January evening, with the near, middle and far targets on it).*

Table 3. Every group of lines, clear sky, 750 K.

<!-- table:sweeps -->
| Lines (clear sky) | Number | Water (mm) | MX-15 | ATFLIR |
|---|---:|---:|---:|---:|
| far, 01 UTC, 4 sites, 2 bearings, 2 evenings | 16 | 5.4-28.7 | 0.404-0.489 | 0.374-0.428 |
| far, 21-03 UTC, 4 sites, 2 evenings | 56 | 4.0-37.1 | 0.386-0.501 | 0.361-0.434 |
| far, 8 bearings, J200 and J300 | 48 | 10.2-36.7 | 0.387-0.463 | 0.362-0.413 |
| far, elevation -1.5 and -2.5 deg | 4 | 10.2-17.8 | 0.425-0.471 | 0.385-0.422 |
| far, paper's date (24 Jan evening), 21-03 UTC | 28 | 3.3-26.4 | 0.411-0.509 | 0.379-0.439 |
| middle, 01 UTC | 16 | 2.0-12.6 | 0.513-0.584 | 0.475-0.515 |
| near, 01 UTC | 16 | 0.4-2.9 | 0.671-0.710 | 0.621-0.640 |
| IB6830 frames 10450-17600 | 6 | 73.5-96.2 | 0.153-0.186 | 0.127-0.157 |
<!-- /table -->

![Clear-sky transmission against slant range in the ATFLIR band](../figures/Fig2_TransmissionRange.png)

*Clear-sky transmission against slant range in the ATFLIR band: Gimbal lines looking down or level on both evenings, and the real IB6830 lines.*

Table 4. Received signal per unit intensity, Gimbal far against IB6830, in one band; the glare size factor for three
values of the assumed slope n (same source, aspect and camera).

<!-- table:ratios -->
| Pair (site J200, bearing 261) | Band | E/I ratio | From range | From air | Size factor, n = 1.5 | n = 2 | n = 3 |
|---|---|---:|---:|---:|---:|---:|---:|
| 20 Jan far / IB6830 11000 | MX15 | 10.8 | 4.45 | 2.43 | 4.9 | 3.3 | 2.2 |
| 20 Jan far / IB6830 11000 | ATFLIR | 11.6 | 4.45 | 2.60 | 5.1 | 3.4 | 2.3 |
| 20 Jan far / IB6830 17350 | MX15 | 22.6 | 7.83 | 2.88 | 8.0 | 4.8 | 2.8 |
| 20 Jan far / IB6830 17350 | ATFLIR | 24.6 | 7.83 | 3.15 | 8.5 | 5.0 | 2.9 |
| 21 Jan far / IB6830 11000 | MX15 | 11.1 | 4.45 | 2.49 | 5.0 | 3.3 | 2.2 |
| 21 Jan far / IB6830 11000 | ATFLIR | 11.8 | 4.45 | 2.65 | 5.2 | 3.4 | 2.3 |
| 21 Jan far / IB6830 17350 | MX15 | 23.2 | 7.83 | 2.96 | 8.1 | 4.8 | 2.9 |
| 21 Jan far / IB6830 17350 | ATFLIR | 25.1 | 7.83 | 3.21 | 8.6 | 5.0 | 2.9 |
<!-- /table -->

![Received signal per unit intensity against slant range](../figures/Fig4_Irradiance.png)

*Transmission / range squared against slant range: the fall along a line of constant transmission is the range part, the distance below the line of full transmission is the air part.*

Table 5. Which gases take the signal (each column keeps only the named absorbers).

<!-- table:absorbers -->
| Line (MX-15, 750 K) | All | Water only | All but water | N2 band only | Other gases' lines only | Signal factor if no water |
|---|---:|---:|---:|---:|---:|---:|
| IB6830 frame 11000 | 0.183 | 0.630 | 0.385 | 0.642 | 0.482 | 2.10 |
| IB6830 frame 17350 | 0.154 | 0.601 | 0.357 | 0.625 | 0.455 | 2.32 |
| Gimbal far, 21 Jan, J200 | 0.456 | 0.862 | 0.565 | 0.798 | 0.622 | 1.24 |
| Gimbal far, 20 Jan, J200 | 0.445 | 0.848 | 0.563 | 0.794 | 0.622 | 1.27 |
<!-- /table -->

![Spectral transmission, IB6830 frame 11000 and the Gimbal far line](../figures/Fig3_Spectra.png)

*Spectral transmission of IB6830 frame 11000 and the Gimbal far line (21 January), with water vapor alone in gray.*

Table 6. Each line through the air of another place or day (one column used along the whole line).

<!-- table:swap -->
| Line | One column along the whole line | Water (mm) | MX-15 | ATFLIR |
|---|---|---:|---:|---:|
| IB6830 frame 11000 | IB6830 camera column | 66.8 | 0.190 | 0.160 |
| IB6830 frame 11000 | IB6830 inland column | 186.6 | 0.126 | 0.108 |
| IB6830 frame 11000 | Gimbal J200, 20 Jan evening | 267.6 | 0.104 | 0.090 |
| IB6830 frame 11000 | Gimbal J200, 21 Jan evening | 75.6 | 0.179 | 0.151 |
| Gimbal far, 21 Jan | its own column (J200) | 11.4 | 0.458 | 0.410 |
| Gimbal far, 21 Jan | IB6830 camera column | 3.0 | 0.509 | 0.439 |
| Gimbal far, 21 Jan | IB6830 inland column | 5.7 | 0.489 | 0.428 |
<!-- /table -->

Table 7. Sensitivity to the method.

<!-- table:sensitivity -->
| Change (MX-15 band, 750 K) | Gimbal far, 21 Jan, J200 | IB6830 frame 11000 |
|---|---:|---:|
| As computed | 0.456 | 0.183 |
| Water continuum x 0.5 | 0.459 | 0.189 |
| Water continuum x 2 | 0.451 | 0.174 |
| CO2, N2O, CH4, CO wings cut at 5 cm-1 | 0.460 | 0.185 |
| No N2 band | 0.514 | 0.272 |
| Refraction, k = 0.13 | 0.457 | 0.184 |
<!-- /table -->

Table 8. Contrail threshold at the IB6830 aircraft, at the ERA5 humidity.

<!-- table:sac -->
| Frame | Local time | T (C) | RHw | RHi | Warmer than T_LM, eta 0.3 / 0.4 (K) | Warmer than T_LC, eta 0.3 / 0.4 (K) | RHw that a contrail needs, eta 0.4 |
|---|---|---:|---:|---:|---:|---:|---:|
| 10450 | 13:57:45 | -30.1 | 0.09 | 0.12 | 6.9 / 5.2 | 16.5 / 15.0 | none: too warm |
| 11000 | 13:58:03 | -30.8 | 0.11 | 0.15 | 6.4 / 4.7 | 15.8 / 14.3 | none: too warm |
| 14200 | 13:59:51 | -34.6 | 0.51 | 0.71 | 3.5 / 1.8 | 11.0 / 9.5 | none: too warm |
| 15400 | 14:00:31 | -36.3 | 0.55 | 0.78 | 2.2 / 0.5 | 9.5 / 7.9 | none: too warm |
| 17350 | 14:01:37 | -40.5 | 0.44 | 0.66 | -1.2 / -2.9 | 6.6 / 5.0 | 0.95 (RHi 1.41) |
| 17600 | 14:01:45 | -41.0 | 0.43 | 0.64 | -1.6 / -3.3 | 6.2 / 4.7 | 0.93 (RHi 1.39) |
<!-- /table -->

Table 9. The two IB6830 trails (one for each engine pair) and the lines of sight to the two lobes: ERA5 wind, sink 1
m/s, trail radius 20 m, 10-25 g of water per meter of flight (half for each pair), all of it as ice from the age given.
Upper limits: the condensed fraction is not modelled. The measured trail direction comes from the hand-set trail end
points of the earlier study.

<!-- table:trail -->
| Frame | ERA5 wind at the aircraft (from) | Aspect from tail-on, ground / air (deg) | Ice on the left-lobe line, ice from 0.05 s (g/m2) | Right-lobe line, from 0.05 s | Left-lobe line, from 0.5 s | Right-lobe line, from 0.5 s | Right-lobe line, from 1 s | Trail direction above image-right, measured / model (deg) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 14200 | 260 deg, 22.9 m/s | 3.8 / 7.7 | 0.56-1.39 | 1.63-4.08 | 0.23-0.57 | 1.28-3.21 | 0.72-1.79 | - |
| 15400 | 264 deg, 24.3 m/s | 3.8 / 7.9 | 0.59-1.47 | 1.65-4.13 | 0.12-0.30 | 1.07-2.69 | 0.48-1.19 | 12.2 / 15.1 |
| 15800 | 265 deg, 24.7 m/s | 3.8 / 7.8 | 0.58-1.44 | 1.62-4.05 | 0.10-0.25 | 1.03-2.59 | 0.45-1.12 | 13.9 / 15.0 |
| 17350 | 271 deg, 27.4 m/s | 3.9 / 8.6 | 0.57-1.42 | 1.67-4.18 | 0.00-0.00 | 0.93-2.31 | 0.37-0.92 | 4.3 / 7.4 |
| 17600 | 272 deg, 27.7 m/s | 4.0 / 8.9 | 0.50-1.24 | 1.39-3.48 | 0.00-0.00 | 0.77-1.91 | 0.28-0.70 | 5.3 / 9.0 |
<!-- /table -->

Table 10. Ice water path on the IB6830 line that halves the signal (g/m2), by effective radius of the crystals.
Crystals in a trail seconds old are 0.5-5 um.

<!-- table:halve -->
| Line | Band | 0.5 um | 1 um | 2 um | 3 um | 5 um | 10 um | 30 um | 60 um |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| IB6830 frame 11000 | MX15 | 2.86 | 1.07 | 0.75 | 0.87 | 1.50 | 3.59 | 11.74 | 24.18 |
| IB6830 frame 11000 | ATFLIR | 3.95 | 1.41 | 0.85 | 0.90 | 1.45 | 3.54 | 11.70 | 24.12 |
| IB6830 frame 17350 | MX15 | 2.84 | 1.06 | 0.74 | 0.87 | 1.50 | 3.59 | 11.75 | 24.18 |
| IB6830 frame 17350 | ATFLIR | 3.87 | 1.38 | 0.84 | 0.90 | 1.45 | 3.55 | 11.71 | 24.13 |
<!-- /table -->

![Ice that the trails can put on each lobe's line, against the ice that halves the signal](../figures/Fig7_Trail.png)

*The ice that the two IB6830 trails can put on each lobe's line (bars, by age of the ice; they do not belong to the radius axis) against the ice that halves the signal (line, by effective radius).*

Table 11. Glare sizes at half height. IB6830 1200 is at 135 mm; 8500 is off-axis; 15400 and 17350 have a trail
attached, and 17600 has a trail (Z-15r2). The IB6830 length is the long side of the hand box (the two lobes lie on one
image row, so the box is the length there); the Gimbal glare is tilted, so its length is the largest caliper length
(Feret) of the half-height region (Z-13r2).

<!-- table:sizes -->
| Glare at half height | Focal length (mm) | Area-equivalent diameter (mrad) | Length (mrad): IB6830 box, Gimbal Feret | Length at the target (m) | Length / wingspan |
|---|---:|---:|---:|---:|---:|
| IB6830 1200 | 135 | 0.678 | 0.813 | 56.8 | 0.90 A340-600 |
| IB6830 8500 | 675 | 0.682 | 0.858 | 94.5 | 1.49 A340-600 |
| IB6830 10450 | 675 | 0.440 | 0.591 | 72.0 | 1.13 A340-600 |
| IB6830 11000 | 1012 | 0.375 | 0.513 | 64.1 | 1.01 A340-600 |
| IB6830 14200 | 675 | 0.349 | 0.444 | 63.7 | 1.00 A340-600 |
| IB6830 15400 | 675 | 0.427 | 0.651 | 98.5 | 1.55 A340-600 |
| IB6830 17350 | 675 | 0.263 | 0.532 | 88.3 | 1.39 A340-600 |
| IB6830 17600 | 1012 | 0.236 | 0.345 | 57.9 | 0.91 A340-600 |
| Gimbal white-hot, far (32 NM) | - | 0.204 | 0.313 | 18.6 (13.8-21.2) | 1.36 (1.01-1.56) F/A-18E/F |
| Gimbal black-hot, far (32 NM) | - | 0.236 | 0.377 | 22.3 (16.6-25.5) | 1.64 (1.22-1.87) F/A-18E/F |
<!-- /table -->

![Glare size against received signal, and glare length at the target against range](../figures/Fig5_Glare.png)

*a: IB6830 glare size against the received signal, with the slope n through the clean pair. b: the half-height length at the target against range, IB6830 and Gimbal (geometry, not optics).*

![IB6830 glare core, trail contact, sky noise and range, frame by frame](../figures/Fig8_GlareTimeline.png)

*The IB6830 glare frame by frame: the height of the clipped core, the trail contact, the sky noise and the range (`scripts/ib6830_core.py`).*

![Hand lobe marks against the clipped lobes](../figures/Fig9_LobeMarks.png)

*The hand lobe marks of `Measurements.json` (red rings) against the clipped lobes (blue crosses) (`scripts/ib6830_lobe_marks.py`).*

Table 12. Line-of-sight climatology, ERA5 3-D boxes, clear sky.

<!-- table:climatology -->
| Line | Days | Water, median (10th-90th percentile), mm | MX-15, lowest-highest | ATFLIR, lowest-highest | Event days, ATFLIR |
|---|---:|---:|---:|---:|---|
| IB6830 f11000 | 250 | 91.4 (44.2-173.6) | 0.094-0.253 | 0.082-0.205 | 2014-11-11 17 UTC: 0.154 (percentile 63) |
| IB6830 f17350 | 250 | 111.1 (53.3-209.8) | 0.075-0.221 | 0.064-0.179 | 2014-11-11 17 UTC: 0.128 (percentile 62) |
| Gimbal far b261 | 250 | 13.3 (2.9-45.3) | 0.335-0.544 | 0.321-0.455 | 2015-01-21 01 UTC: 0.401 (percentile 46); 2015-01-22 01 UTC: 0.409 (percentile 53); 2015-01-25 02 UTC: 0.430 (percentile 82) |
| Gimbal far b322 | 250 | 13.0 (3.5-43.6) | 0.338-0.542 | 0.323-0.455 | 2015-01-21 01 UTC: 0.399 (percentile 42); 2015-01-22 01 UTC: 0.409 (percentile 52); 2015-01-25 02 UTC: 0.432 (percentile 86) |
<!-- /table -->

![Band transmission of the same lines through the air of other days](../figures/Fig6_Climatology.png)

*The same lines through the air of other days of the event months, with the event days as black diamonds.*

## Figures

Each figure is shown above, below its table, and with a longer caption beside its short answer in `README.md`. The files: `figures/Fig1_Paths.png` (the lines and the water along them), `Fig2_TransmissionRange.png` (transmission against
range, one band), `Fig3_Spectra.png`, `Fig4_Irradiance.png` (transmission / range^2), `Fig5_Glare.png` (glare size
against irradiance, and as a length at the target), `Fig6_Climatology.png`, `Fig7_Trail.png` (the trail's ice against
the ice that halves the signal), `Fig8_GlareTimeline.png` (the IB6830 glare core frame by frame, with the trail
contact, the sky noise and the range), `Fig9_LobeMarks.png` (the hand lobe marks against the clipped lobes).

## Limits and open tests

- ERA5 resolves 0.25 deg and 37 levels; a thin humid or cloudy layer can be missed.
- Aerosol and O3 are left out. On the long, low IB6830 path a free-tropospheric aerosol could take 0.06-0.3 of optical
  depth more (Meteorologist's estimate); the high Gimbal path much less. Both omissions favor IB6830.
- The source is a gray body. A hot exhaust gas emits mostly where the air absorbs: for such a source the Gimbal far line
  passes 6.0-9.5 times the IB6830 share, against 2.4-3.2 for a gray body (`plume.py`; HITRAN lacks some hot bands, so
  this is a lower limit).
- The Gimbal pixel scale (0.35 deg over 428 px) and the elevation (-2.01 deg) come from the case and are not identified.
- The slope n of the glare response is an assumption; the glare factor in Table 4 is a function of it.
- The trail model is an order of magnitude (water 10-25 g per meter; uniform round trails of one radius; no growth,
  sublimation or condensed fraction; the lobe spacing from hand marks).
- Open tests that would decide M5: is there cirrus along the IB6830 line in satellite imagery (GOES-13) at 17:00-17:02
  UTC? Did the camera's gain or level change across the EO and 135 mm intervals of 14:00:20-14:00:40 (a calibration
  frame, or the same scene before and after)? The trail shows that the ERA5 air is too warm or too dry at the aircraft
  at frames 15400-17350: a contrail there needs the air 4.7-5.3 K (frame 15400) or 3.7-4.6 K (frame 17350) colder at the
  same specific humidity (efficiency 0.4-0.3; lifting of a few hundred meters, as over the Andes, would do it), or
  humidity near water saturation (Table 8).
- The core measure is the height of the pixels at the clip level. It depends on the display, as every size here does;
  where a bar of the crosshair lies on the core, it can hide part of it (open markers in Fig8).
- The cameras differ. This work compares the air and the range, not the whole chain.

## Reusable parts

In `tools/`: `SlantPathMwir.py` (curved-Earth slant paths through ERA5 or a sounding, HITRAN line
by line, MT_CKD, HITRAN N2 CIA, band transmission), `Era5RdaSubset.py` (ERA5 subsets from NCAR RDA by OPeNDAP, no login,
with a manifest), `MieSpheres.py` (Mie extinction of spheres from tabulated refractive indices),
`ReportNumberAudit.py` (typed numbers in a report that no result file holds), `XPostCapture.py` (X posts with media).
In this folder: `scripts/tables.py` (Markdown tables from a summary, between markers), `scripts/ib6830_core.py` (the
clipped core of a glare frame by frame, with no symbology mask, with a trail contact and a sky-noise gain measure),
`scripts/ib6830_lobe_marks.py` (hand marks against the clipped pixels), `scripts/inputs.py` (an input manifest with
fetch and check; `.npz` tables compared by their arrays).
