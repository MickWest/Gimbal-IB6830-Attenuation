# Critique, round 1: AgentZaine

*AgentZaine is an AI critic arguing from the documented public positions of Zaine M.; not the real person.*

Scope: geometry and free choices. I recomputed numbers from `results/`, and I measured two things that the work did
not: the IB6830 trail geometry with wind, and Marik's "to scale" figure.

## Findings

**Z-1 (must-fix). The trail is put on the ground track, not on the air track.** Short answer 7, M5;
`clouds_contrails.py` `contrail_geometry`. The trail sits at past radar positions, with a sink only. Exhaust moves
with the air, so the trail lies behind the aircraft along its air-relative heading. The ERA5 subset has no u or v.
The Santo Domingo sounding (`data/igra/CIM00085586_2014-11-11_12Z.csv`) gives 260°/19.5 m/s at 400 hPa (7.37 km)
and 280°/32.9 m/s at 300 hPa (9.38 km); the radar track is 031.0° ± 0.1°. I copied `contrail_geometry` and moved
each trail point by W × age. With W = 0 I get the work's 1.50, 1.18, 1.25, 1.12 km (frames 14200, 15400, 17350,
17600). With 274°/29 m/s the air-relative aspect is 8.6-10.8°, not 3.5-4.3°, and the line is within 100 m of the
trail for 0.39-0.42 km; with 15 m/s, 6.1-7.1° and 0.62-0.68 km. The ice on the line falls in proportion, to about
0.13-0.40 g/m^2, against 1.27 g/m^2 needed to halve the signal at 3 µm (0.42 at 1 µm). Also, the 4-s radar velocity
is 209-299 m/s at those frames, so the fixes are noisy along the track. Fix: fetch ERA5 u, v, move the trail with
the wind, and make claim 7 and M5 conditional on the wind and the crystal size.

**Z-2 (must-fix). The exponent n is one parameter fitted to one ratio.** Short answer 4, M6, Fig5a, `glare.py`.
n = ln(1.4920)/ln(29.77/23.62) = 1.728 (recomputed). With zero degrees of freedom, "the clean pair follows
irradiance^(1/1.73)" is true by construction. (a) The same pair with the mean lobe D50 (19.9 → 16.4 px) gives
n = 2.07. (b) ±1 px on each diameter gives n = 1.40-2.26; ±3 px (the D50 uncertainty in `BlobMeasurements.csv`)
gives 1.02-5.8. (c) The other 675 mm frames miss the n = 1.73 line by −29 % (1408), +35 % (8500), +32 % (15400),
+1.5 % (15800) and −7 % (17350); each has an exclusion or "trail" label given by inspection. (d) The envelope holds
two resolved lobes, 18.0 → 15.0 px apart: geometry alone gives 1.179 of the measured 1.26.
For M6, the drop 0.44 → 0.26 mrad ends at 17350, which NOTES puts down to ice. The clean drop is 0.44 → 0.35 mrad
(−21 %); in meters 53.6 → 50.1 m (0.84 → 0.79 A340 wingspans). Relative to the aircraft the envelope hardly
changed, which is one fair reading of "consistently large". Fix: call n an assumption, give the glare factor as a
function of n, and use the clean pair in M6 with both readings.

**Z-3 (must-fix). M9: a measurement of the figure does not support "draws the faint outer glow".**
`capture_visibility/media/1689394719980437504_0.jpg`. Its pixel blocks are 21.2 figure px (autocorrelation along
the rotated grid). The drawn jet, 370 figure px, is 17.5 source px: an F/A-18E/F at 30 NM on 0.35°/428 px is 17.2 px.
Along the long axis, at half the figure's own peak, the blob is 942-968 figure px: 2.6 jet widths, 45 source px. At
10 % it is 3.1-3.2 jet widths, only 20 % more. In the 428-px frames (2, 100, 300) the same axis is 19.3-21.6 px at
half height and 23-25 px at 10 %. The figure is a uniform copy of the blob at 2.1-2.4 times the pixel count at every
level. The source copy's scale makes the difference, not the threshold. A 1080-line copy on a 480-line scale gives
2.25; check which copy he used. Fix: replace the sentence with this measurement.

**Z-4 (should-fix). M9 and Fig5b compare two different measures.** Gimbal: the long axis. IB6830: the
area-equivalent diameter (0.62-1.02 wingspans). The IB6830 long side (`whole_half_height_bbox_px`) gives 0.87-1.55
(1.49 at 8500). Use one measure. Also, the Gimbal lengths scale with the field of view, which the case does not
identify (0.26-0.40°, README item 2): 17-20 m becomes 12.4-22.7 m (0.91-1.67 wingspans).

**Z-5 (should-fix). The Gimbal half-height size depends on the display level.** `gimbal_blob.py`, M7. Frames 362
and 382, 0.7 s apart, straddle the polarity change: d_eq 14.4 → 16.4 px (+14 %; medians 14.0 → 16.6, +18 %). The
display alone changes the size as much as the IB6830 change that sets n. In white-hot the core sits on a plateau at
140-154 DN while the HUD reaches 230-239 DN; `clipped_fraction` assumes the clip at 255, so its 0 % cannot exclude
an upstream clip. In black-hot the contrast falls from 58 to 51 DN and the half level moves with it. "A few percent"
holds for d_eq; the white-hot major axis grows 7 % (20.4 → 21.8 px, first and last five samples) and the black-hot
minor axis 11 %. Fix: say that a half-height size cannot test growth with irradiance without the display level
history, and give all three axes.

**Z-6 (should-fix). The headline ranges leave out the hour sweep.** Short answer 1-2, M3. The hour is not known, but
"5-29 mm" and "0.46-0.54" are for 01 UTC. J200 on 20 January at 21 UTC gives 35.5 mm and 0.442. J300, the wettest
site at 01 UTC (28.7 mm), was not swept. Fix: sweep all sites, or quote 0.44-0.54 with the caveat.

**Z-7 (minor). "For one camera" mixes two bands.** Short answer 4, Fig2, Fig4. 8.4 is Gimbal in the ATFLIR band
over IB6830 in the MX-15 band. With one band at frame 11000: 8.86 (MX-15) or 8.33 (ATFLIR; IB6830 0.257 in
`paths.json`).

**Z-8 (minor). Elevation: report the test, and the convention.** −2.01° is a Sitrec slider value (step 0.001)
inside a displayed integer bin. `G_el` at −1.5° and −2.5° gives targets at 6.59 and 5.47 km and MX-15 transmission
0.479-0.521; NOTES omits it. The case's review (`notes/GimbalIndependentOrientationReview.md`) shows that literal
body angles give −17.5° at frame 0. Then the line meets the sea near 25 km and a 32 NM target cannot exist, so the
far hypothesis needs the horizon-referenced reading. Say so.

**Z-9 (minor). Say what would change the result.** Heading 315° is an archived assumption; the case's free-wind
branch points near 180° (speculation). Bearings 261° and 322° both look toward land; run eight bearings at J300,
20 January, 21 UTC. Range: along −2.01°, Gimbal E/I falls to that of IB6830 frame 11000 only at 74 NM (20 Jan) or
79 NM (21 Jan), and never to frame 17350 within 80 NM (`G_sweep_el`, one band). Put that in NOTES.

**Z-10 (minor). "In every measured frame up to 17600 the brighter lobe was clipped (54-100 %)" is false at
135 mm:** 46 % at frame 1200, 0 % at frame 15635 (core median 42 DN). Restrict it to 675 and 1012 mm, and note that
at 135 mm a loss of half would show.

**Z-11 (minor). The climatology columns are biased.** `climatology.py`, point 33.25 S, 71.25 W. On the event day this
column puts 168 mm on the frame 11000 line (3-D: 77 mm) and gives 0.203 (3-D: 0.255); the Gimbal column gives 0.472
(3-D at 02 UTC: 0.508). Scaled by these ratios, "highest 0.27" becomes about 0.34 and "lowest 0.40" about 0.43; the
gap stays. Also report that the event day's line water was at the 69th percentile and its transmission at the 33rd:
that bears more on M1 than TCWV at the camera.

## Checked and found sound

- Camera height: 25,010 ft ISA = 375.8 hPa (recomputed); ERA5 7.78-7.91 km, sondes 7.79-7.87 km. The sondes hold
  0.13-0.20 mm of water above 7.6 km, so a few hundred meters change nothing.
- Far line: target 6.06 km at 59.26 km and −2.01° (5.56 and 6.59 km at ±0.5°), dip 2.85°; all match `paths.json`.
- E/I ratio at frame 11000: 8.397 recomputed. M9 lengths: 16.7-19.9 m at 55.56 km.
- IB6830 geometry: asserted equal to `Measurements.json` within 1 m; frame times from `FramePTS.csv`.
- Elevation (±0.02), bearing (≤0.014) and hour (≤0.07) move the Gimbal far transmission far less than the gap to
  IB6830 (0.22-0.26). The air result rests on no tuned value; the glare-size results do (Z-2 to Z-5).

## Summary

The core air result holds against every geometric choice I could vary: camera height, elevation bin, bearing, hour
and range (crossover 74-79 NM). Three parts present choices as measurements. The trail explanation (claim 7, M5)
puts the trail on the ground track; with the sounding's 25-30 m/s westerly the overlap and the ice fall to about a
third. The exponent n, and through it the 2.0-5.3 glare factor and the M6 wording, is a zero-dof fit that also
allows n = 1.0-5.8. The M9 account of Marik's figure fails a measurement of the figure: the difference is a scale
factor of about 2.2, not a threshold.
