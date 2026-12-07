# Critique, round 1: Meteorologist (atmospheric physics and IR radiative transfer)

Reviewer: an AI agent in the Meteorologist persona. I read NOTES.md, the results, the scripts and
`SlantPathMwir.py`, and ran short checks with my own code, the case's HITRAN and MT_CKD files, and the local HITRAN
CIA file `~/Data/Spectroscopy/HITRAN-CIA/N2-N2_2021.cia`. I edited no other file.

## Findings

**W-1, must-fix. The N2 band is about 5 times too weak and too narrow.** `SlantPathMwir.py`, `transmission()`:
`4.5e-7 exp(-((nu-2330)/85)^2)` cm-1 amagat-2. The HITRAN N2-N2 fundamental (Lafferty et al. sets, 228-272 K) has
2.1-2.3e-6 at 2330, 1.4-1.6e-6 at 2400, 0.9e-6 at 2450 and 0.3e-6 at 2500 cm-1 (Gaussian: 0.23e-6, 0.06e-6,
0.008e-6); integral 3.5e-4 against 6.8e-5 cm-2 amagat-2. The error sits in the 3.9-4.17 um window. I replaced the
Gaussian in the saved 1 cm-1 spectra (exact for a smooth band) with the HITRAN band at the rho^2-weighted path
temperature:

| Path (750 K) | MX-15 now | MX-15, HITRAN | x1.24 (O2 partner) | ATFLIR now | ATFLIR, HITRAN |
|---|---:|---:|---:|---:|---:|
| IB6830 f11000 | 0.255 | 0.189 | 0.183 | 0.257 | 0.164 |
| IB6830 f17350 | 0.224 | 0.160 | 0.154 | 0.228 | 0.137 |
| Gimbal far E21 J200 | 0.508 | 0.465 | 0.457 | 0.482 | 0.421 |
| Gimbal far E20 J200 | 0.497 | 0.453 | 0.446 | 0.475 | 0.414 |
| Gimbal near E21 J200 | 0.703 | 0.691 | 0.689 | 0.650 | 0.634 |

The short-answer ranges become about: IB6830 0.15-0.19; Gimbal far 0.41-0.50 (MX-15) and 0.38-0.44 (ATFLIR); near
0.67-0.71. The air factor goes from 1.9-2.2 to 2.2-2.6, and the E/I ratios rise by 17-23 %. Every conclusion keeps
its direction and gets stronger. But "N2 band +5 % if removed" understates the error, and Fig. 3's title is wrong
for 3.9-4.2 um. Fix: use the HITRAN CIA table (T-interpolated) or the MT_CKD N2 fundamental, with an O2 and H2O
partner factor, and add a self-test against a tabulated value.

**W-2, must-fix. The contrail threshold is compared at the wrong humidity.** Item 7: "within 2 K of the contrail
threshold, so brief contrails are possible". That is T against T_LM, the threshold for water-saturated air. ERA5 at
the aircraft has RHw 0.49-0.55 (`sac_target`), so T_LC is -43.8 to -46.6 C and the air is 6.0-10.9 K too warm (eta
0.3-0.4). At f15400 (T -34.5 C) the air is 2.0-3.7 K warmer than T_LM itself: no contrail at any humidity. At
f17350-17600 a contrail needs RHw 0.98-1.00 (RHi 1.44-1.45, near homogeneous freezing). Fix: give T_LC at the ERA5
humidity and the humidity a contrail needs, frame by frame.

**W-3, should-fix. Natural cloud at the aircraft is a missing alternative, and it is Marik's "humid patch".** ERA5
puts cloud in the last 9-22 km of the f15400 and f17350 lines, at the aircraft (cc to 0.054 and 0.133, liquid and
ice at -30 to -38 C). RHi in the last 20 km rises from 0.06-0.10 (f11000) to 0.10-0.77 (f15400) and 0.29-0.89
(f17350). The f17350 line has grid-mean LWP 51 and IWP 70 g/m2, P(clear) 0.78. Inside such cloud the air is near
water saturation, the only place where W-2 allows a contrail. So M5's "humid patch" is supported in the
meteorological sense; "vapor gives 2 %" answers only the vapor reading. The one-lobe dimming still points to
something within tens of metres of the aircraft. Fix: add natural cloud to item 7 and M5 with these numbers, and
say whether the trail in the video lengthens and persists (ice) or fades within a few hundred metres (hot exhaust).

**W-4, should-fix. Geometric optics fails for small crystals.** `iwp_to_halve` uses Q_ext = 2. My Mie calculation
(ice spheres, approximate Warren-Brandt index at 3.8-4.9 um, lognormal sigma_g 1.5) gives the IWP that halves the
signal: r_eff 0.5 um 3.8-7.4 g/m2 (table 0.21); 1 um 1.3-2.8 (0.42); 2 um 0.8-1.4 (0.85); 3 um 0.9-1.2 (1.27);
5 um 1.4-1.5 (2.12). "If the crystals are small" is backwards below 1.5 um; the best size is 2-3 um. Seconds-old
contrail crystals are mostly 0.5-1.5 um. Two effects act the other way: a young trail 20-40 m wide puts about 3 times
more ice on the line than the 100 m cylinder (IWP scales as 1/R), and air at RHi 0.74 sublimates ice. Fix: Mie or
anomalous-diffraction values, and a range over (R, r_eff) in place of one number.

**W-5, should-fix. "Little cloud on the 20th" understates ERA5.** 20 Jan, 01Z: J200 far cc_max 0.054, grid-mean ice
tau 4.5-18, P(clear) 0.86; J300 far cc_max 0.43, P(clear) 0.14. At 21-22Z the J200 far lines are in cloud (cc
0.71-0.98, P(clear) below 0.01). Cloud acts against Gimbal, so Tables 2-3, the hour sweep and the climatology are
clear-sky comparisons. The target is visible, so thick cloud on the real line is excluded; thin cirrus is not. Fix:
write "clear sky" in items 1, 2 and 6, and report ERA5 cloud for both videos in the same way.

**W-6, should-fix. The climatology ran on half its sample.** `climatology.json` (07:34 UTC) has n = 110 (IB6830)
and 125 (Gimbal), not 250. Day 1 has 17-18 entries, days 25-28 have 2-6; IB6830 has no 2023 and one day each in
2009, 2014, 2018 and 2024. The fetch was still writing (228-229 of 250 now). Fig. 6 says "Every day". The gap (0.27
against 0.40) will survive; event-day ranks can move. Fix: rerun when complete; assert n = 250.

**W-7, should-fix. The sondes are not an independent check of ERA5.** ERA5 assimilates 72206 and 85586, so
agreement at the station and launch time is expected; it checks the processing, not ERA5 160-480 km offshore. The
Santo Domingo sonde (12Z) is compared with ERA5 at 15Z; the event is 17Z. The sonde has a moist layer at 840-850 hPa
(q about 5.6 g/kg) at the camera height, where ERA5 at 17Z has 1.3 g/kg; 28 % of the f11000 path water lies below
2 km. That uncertainty only makes IB6830 worse. Fix: call it a consistency check.

**W-8, should-fix. M1 is judged on the column, not on the air of the line.** TCWV at the camera counts the marine
layer below 1.4 km, which the line does not cross. In relative terms the line's air was very dry: ERA5 RH about 11 %
at the camera, RHi 0.06-0.10 at the aircraft for f8500-f11000, typical of subsidence above the SE Pacific
stratocumulus. Marik's phrase has a basis in RH; it fails for attenuation because absorption follows the absolute
amount (1.4 g/m3 at the camera even at 11 % RH) over a long low path. Fix: say this in M1/M2.

**W-9, minor. Climatology mixes a biased column and two bands.** The land column (33.25 S, 71.25 W) gives 168.5 mm
against 77.3 mm (3-D), so its tau is low by about 0.05 (0.203 against 0.255); Gimbal uses the ATFLIR band, IB6830 the
MX-15 band. "Lowest 0.40 against highest 0.27" mixes both. Use a sea point near the camera and one band; label Fig. 6.

**W-10, minor. The plume sentence in Limits is not right.** A hot CO2+H2O exhaust (650 K, 4 % each, 0.33 atm,
2-20 m; HITRAN lines, so hot bands are low) transmits 0.007-0.042 on the Gimbal far line and 0.001-0.008 on IB6830
(MX-15): a ratio of 5-7, not "the same". A 50/50 metal/plume source keeps the gray-body ratio (1.9-2.0; 2.55-2.65
with W-1) and halves the transmitted fraction. Say that.

**W-11, minor. Aerosol and O3 are left out.** On a 125-170 km path at 1.4-5 km, a free-tropospheric 4 um extinction
of 0.0005-0.002 /km gives tau 0.06-0.3, more near the inversion; the Gimbal path at 6-8 km has much less. O3 near
2110 cm-1 is below 1 %. Both omissions favor IB6830; say so.

**W-12, minor. Number mismatches.** TCWV 11.0 mm (1 deg map) and 10.25 mm (0.25 deg series, which gives the 26th
percentile) for the same place and hour. Limits: continuum x0.5 gives +2.3 % for IB6830, not +1 %.

## Independent band-transmission check

My own single-layer line-by-line code: separate Curtis-Godson p and T for water and air, HITRAN gamma_self in place
of p(1 + 4 x_w), Voigt to 0.5 cm-1 on a 0.0025 cm-1 grid, Lorentz 0.5-25 cm-1, lines kept by S u > 1e-7, MT_CKD
4.3, no N2 band. Against the probe's full path with no N2 band:

| Path | Mine | Probe | Difference |
|---|---:|---:|---:|
| Gimbal far E21, MX-15 | 0.5139 | 0.5135 | +0.1 % |
| Gimbal far E21, ATFLIR | 0.4897 | 0.4895 | +0.04 % |
| IB6830 f11000, MX-15 | 0.2701 | 0.2690 | +0.4 % |
| IB6830 f11000, fixed gases only | 0.4798 | 0.4795 | +0.06 % |

The probe on one homogeneous layer gives 0.5141 (Gimbal), so the (ln p, T) table interpolation adds under 0.1 %.
The line-by-line part is sound; only the N2 band (W-1) is wrong.

## Checked and found sound

- Voigt and Doppler widths, line-strength scaling, the 25 cm-1 pedestal, the MT_CKD radiation term and densities
  (1013 hPa, 296 K); the CO2 cut-5 bound (+1.8 %, +2.7 %).
- Photon-radiance weighting; the 1 cm-1 spectra reproduce the band values to 1e-4.
- ERA5 interpolation (time, place, height for T, ln p, ln q); geopotential to height (latitude gravity: about 11 m at
  8 km); the camera on the 375.9 hPa surface is the right reference above FL180.
- IGRA v2 columns, dew point over water, hypsometric fill; Jacksonville launches after sunset (no solar dry bias).
- Schmidt-Appleman formula and T_LC iteration; the Gimbal "13-21 K too warm, even saturated" margin.
- The saturated-tail test, and the argument that vapor cannot dim one of two lobes 36 m apart.
- M2, M3, M4 and M8 stand, stronger with W-1. M5 needs W-2 to W-4. M6, M7, M9 and M10 are outside this persona.
