# Critique, round 2: Meteorologist (atmospheric physics and IR radiative transfer)

Reviewer: an AI agent in the Meteorologist persona. I edited no other file. My check scripts are in the session
scratchpad, not in the case.

## Round-1 findings

| ID | Status | Reason |
|---|---|---|
| W-1 | Closed | `n2_cia_tau` follows the HITRAN definition (k ρ_N2 ρ_Air, ρ_Air = ρ_N2 + ρ_O2; no set counted twice). My own reading of the files gives the same N2-only band values (0.6402, 0.7978, 0.6227) |
| W-2 | Partly closed | Formula, T_LC and U_needed agree with my `sac.py` to 0.01. But see W-15r2 (height datum) and W-16r2 (Limits) |
| W-3 | Partly closed | Cirrus is named; the clear-line chance is the top of a wide range (W-17r2); the trail evidence is missed (W-14r2) |
| W-4 | Fix made a new error | Halving paths reproduced to 0.01 g/m2; the trail-ice limit is a sampling artifact (W-13r2) |
| W-5 | Closed | Clear sky stated, clear-line column added. See W-18r2 |
| W-6 | Partly closed | `summary.py` asserts n = 250; Table 12 still a draft (not reviewed) |
| W-7 to W-12 | Closed | Text changed as asked. Not measured again, except W-8 (line RHw at most 0.27 at f11000: confirmed) |

## New findings

**W-13r2, must-fix. The trail-ice limit (0.49 g/m2) is a sampling artifact.** In `contrail_geometry`,
`ages = np.arange(1.0, 120.01, 0.5)`: the trail starts 230-270 m behind the aircraft, and distances are measured to
points 115-135 m apart. With the ERA5 wind no line sample comes within 20 m of a point. The line leaves the trail's
origin at 7.4-8.6 deg, so it stays within R for about R / sin θ. I used a continuous trail (distances to segments),
the same wind and sink, frames 14200-17600 and 10-25 g/m:

| Ice from age | R 20 m | R 40 m | R 100 m |
|---|---:|---:|---:|
| 0 s | 1.02-3.04 | 0.51-1.52 | 0.20-0.61 |
| 0.3 s | 0.42-1.74 | 0.36-1.16 | 0.18-0.55 |
| Code (from 1 s) | 0 | 0.04-0.32 | 0.14-0.49 |

The halving path (MX-15) is 0.74-2.86 g/m2 for 0.5-2 um. Dilution N = 7000 t^0.8 (Schumann et al. 1998) gives one
engine's plume a radius of 2-4 m at 0.3-1 s, so 20 m is not small; the engine offsets (10-20 m), which the model lacks,
matter at this scale. So the geometry does not exclude a contrail, and the assert at `summary.py:219` fails
(1.74 > 0.74). Fix: use segment distances, start the ice at 0.2-0.5 s, and remove "the trail drifts off the line" from
item 7, M5 and Fig. 7.

**W-14r2, must-fix. The trail shows ice in ice-saturated air, and the lobe that dims is on the trail side. This
supports Marik's "humid patch (brief contrail)".** Data: `Measurements.json` (trail end points, lobes), with the
air-frame aspect from the ERA5 wind:

| Frame | Trail length, age | Dim lobe | RHi that the ice needs | ERA5 RHi (KML / pressure height) |
|---|---|---|---:|---:|
| 15400, attached | 5.5 km, 22 s | right: contrast 169 of 181 DN, 3 % clipped | 1.00 | 0.77 / 0.78 |
| 15800, detached | 11.0 km, 41 s | none (49 %, 60 % clipped) | 1.00 | 0.84 / 0.77 |
| 17350, attached | 3.4 km, 13 s | right: contrast 96 of 186 DN, 0 % clipped | 0.96-0.98 | 0.74 / 0.66 |
| 17600, detached | at least 5.0 km, 19 s | none (72 %, 84 % clipped) | 0.97-0.98 | 0.72 / 0.64 |

Ice remains in the plume while q_amb + EI/N ≥ q_si(T + Q(1-η)/(c_p N)). A hot-gas trail is about 1 K above the air
after 5 s and 0.4 K after 20 s, so a trail 13-41 s old is ice. Both trails run to the right (end points x 1300 and 1140;
heads near 984 and 940), and in both episodes the right lobe dims. So the aircraft twice flew through air at ice
saturation (RHi 0.16-0.33 above ERA5), and each time its own trail was on the side of the lobe that dimmed. A cirrus
edge between two lines 30-37 m apart, twice, on the trail side, is less likely. The place makes this credible. At
17:01 UTC the aircraft was near 32.5 S, 70.8 W, about 65 km west of the Andes crest, with 26 m/s from 269 deg (ERA5,
326 hPa) across the ridge. Mountain-wave lifting of 0.4-0.6 km gives the cooling that formation needs (W-16r2), at
scales that ERA5 does not resolve. Fix: item 7 and M5 should say that the trail persisted, so the air was
ice-saturated and ERA5 is too dry there, and that a brief contrail is consistent with the video. Measure the trail
length frame by frame; this open test can be done now.

**W-15r2, should-fix. The IB6830 target heights are pressure altitudes.** The KML altitudes are exact 100-ft steps
(1,900 ... 29,101 ft; cruise at FL310), so they are Mode C. `IB6830Geometry` uses them as geometric heights; the Gimbal
camera is converted. At the ISA pressure the target is 206-232 m higher in ERA5 and 1.4-2.0 K colder (frames
14200-17600). At 17350, T - T_LM becomes -1.2 / -2.9 K for η 0.3 / 0.4 (was +0.4 / -1.3), and the RHw needed is 0.99 /
0.98 / 0.95 for η 0.3 / 0.35 / 0.4 (ERA5: 0.44). At 15400: +2.2 / +0.5 K (was +3.7 / +2.0). So "efficiency 0.4 or
more" becomes "0.3 or more"; for an engine of this generation in climb, 0.4 is an upper bound. Band values rise by
0.003 (f11000 MX-15 0.180 to 0.183; f17350 0.151 to 0.154). Fix: `height_of_pressure(isa_pressure_hpa(alt / FT))`.

**W-16r2, should-fix. Limits: "an error of 2-4 K ... would allow a contrail" is not right.** At constant specific
humidity a contrail needs 4.2-5.0 K of cooling at 17350 and 5.2-5.6 K at 15400 (η 0.3-0.4; 3.7-4.7 and 4.7-5.3 K at the
pressure heights). At the ERA5 relative humidity it needs 6.3-10.9 K (Table 8, T - T_LC). Cooling of 2-4 K only reaches
T_LM, which needs water saturation: round-1 W-2 again. Fix: "air 4-6 K colder at the same specific humidity (lifting of
0.4-0.6 km), or humidity near water saturation".

**W-17r2, should-fix. The clear-line chance depends on the size of the cloud elements.** At f17350 the code gives 0.78
(means of 10-km segments). 1 - max cc gives 0.87; random overlap of 5-, 2- and 1-km segments gives 0.61, 0.38 and 0.15.
Cirrus elements of 1-10 km are common, so the chance of meeting cloud is 0.13-0.85, not "about 0.2". The in-cloud ice is
0.06 g/kg (0.03 g/m3), so a 400-m chord halves the signal even at r_eff 30 um. The f11000 reason is also wrong: the
condensate there is not "about 1 g/kg" but 1.6-4.8 g/kg in-cloud, at 3-7.5 km, in air at RHw 0.09-0.27. That is an
ERA5 inconsistency, not a cloud. The decision not to spread it stands, for that reason. Fix: give the range, for the
Gimbal lines too (J300: 0.06 against 0.52).

**W-18r2, should-fix. The Gimbal cloud background is computed but not reported.** In `gimbal_background_cloud`, ERA5
has no cloud (cc max 0.00) on the extended line, out to 220-450 km, with its lowest point at 3.85-3.99 km. This is so
at every site and bearing at 01 UTC on 22 January (the evening of 21 January) and at 00-03 UTC on 25 January. At 01 UTC
on 21 January only J300 (cc ≥ 0.3 from 9-12 NM), C150 b322 (cc ≥ 0.1 from 61 NM) and J200 b322 (cc 0.18 at 239 NM)
have cloud. At 21 UTC on 20 January J200, J300 and C150 have cloud. The video shows clouds behind the target, and at
-2.01 deg the line cannot meet cloud below 3.85 km. So the fields of the 21 January evening and of the paper's date do
not reproduce the scene. The site-hours that do are wetter (J300, 01 UTC on 21 January: 28.7 mm, ATFLIR 0.374; C150,
21 UTC on 20 January: 0.361, the minimum of the sweep). Table 4 uses J200, which has no cloud background there. The
direction holds (0.361 > 0.154), but this partly supports Marik's point that the Gimbal air was not the driest. Fix:
report this, and give the ratios for the site-hours that have a cloud background.

## What would change the conclusion

The transmission comparison is robust. The largest effect found here is +2 % for IB6830 (W-15r2), and the
cloud-background site-hours keep 0.361 > 0.154. M5 changes: with W-13r2 and W-14r2, the leading candidate is the
aircraft's own contrail in an ice-saturated patch that ERA5 misses. A frame-by-frame record of the trail length and of
the dim lobe, and GOES-13 imagery at 17:00 UTC, would decide it.

## Checked and found sound

- Band transmission, my line-by-line code with my own N2 CIA against the probe (750 K, MX-15 / ATFLIR): f11000 0.1806 /
  0.1520 against 0.1798 / 0.1511; Gimbal far E21 J200 0.4568 / 0.4093 against 0.4565 / 0.4089; f17350 0.1518 / 0.1257
  against 0.1509 / 0.1246; f11000 with no water 0.3830 against 0.3828.
- CIA sets (228-363 K; N2-H2O 250-350 K), T interpolation, units, self-test.
- `MieSpheres.py`: series, lognormal r_eff, mass extinction; f11000 halving paths, 0.5-30 um, both bands.
- Cloud fraction rather than spread-out condensate as the measure.
- Table 5 and the no-N2 row of Table 7.
