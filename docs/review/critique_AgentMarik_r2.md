# Critique, round 2: AgentMarik

*AgentMarik is an AI critic arguing from the documented public positions of Marik von Rennenkampff; not the real person.*

A reading of a post is mine, not his. "My check" is a read-only computation on the result files or with the note's own
functions.

## Round-1 findings

| ID | Status | Reason |
|---|---|---|
| M-1 | Closed | M6 is scored inside the window (10450-14200): 0.440 to 0.349 mrad, 53.6 to 50.1 m. See M-18r2 |
| M-2 | Closed | Cloud and clear-line chance are given; checked (J200 21-22 UTC, J300 21-00 UTC: 0.00; J300 01 UTC: 0.14, 0.06) |
| M-3 | Partly closed; new error | Humid air and cirrus are reported, but the contrail is set aside by a threshold that the video contradicts (M-13r2) and a sampling artifact (M-12r2) |
| M-4 | Closed | New verdict; clipping sentence right. See M-17r2 |
| M-5 | Closed | One measure and level; figure measured. Verdict wording: M-15r2 |
| M-6, M-7, M-8, M-9, M-10 | Closed | Checked against `summary.json` |
| M-11 | Partly closed | Archived claims missing (M-16r2); M13 under-credited (M-15r2) |

## New findings

### M-12r2 (must-fix). The 0.49 g/m2 bound comes from where the model starts the trail
**Place:** Short answer 7; M5; Table 9; Fig7.
**What is wrong:** `contrail_geometry` starts the trail at age 1 s and measures to points 0.5 s (125-140 m) apart. At
1 s the trail is already 27-39 m off the line (my check), so R20 is 0 at every frame with the ERA5 wind. The line meets
the trail only at ages 1-3.5 s, where a plume is tens of meters wide, not 100 m.
**Evidence:** My check, same code and inputs, trail from 0.05 s in 0.05 s steps, distance to the trail as a line, ERA5
wind, sink 1 m/s, frames 14200-17600, 25 g/m (10 g/m): R10 4.9-5.9 (2.0-2.3) g/m2; R20 2.6-3.0 (1.0-1.2); R40 1.3-1.5
(0.5-0.6); R100 0.51-0.61. As written, the code gives R100 0.43-0.51, near the note. Halving path: 0.74 g/m2 at 2 um,
1.07 at 1 um, 2.86 at 0.5 um. With half the water per lobe, a 10-20 m plume gives 0.5-2.9 g/m2. Near the threshold only
part of the water condenses, so this is "can", not "does".
**Fix:** Start the trail at the engines, one trail per engine pair (lobes 32 m apart), a radius that grows with age, the
line to each lobe. Until then: "not decided", not "the wind moves the trail off the line".

### M-13r2 (must-fix). The video contradicts the ERA5 threshold used against the contrail
**Place:** Short answer 7; M5; Table 8; Limits.
**Evidence:** `Measurements.json` records a trail at 15400 ("First long attached trail"), 15635, 15800 ("Detached first
trail") and 17350-17600 ("Second trail"). From its trail seeds (my arithmetic; a seed is not a measured end), the first
trail reaches 0.72, 1.10 and 1.43 km across the line at 516.9, 524.7 and 530.2 s: about 50 m/s for at least 13 s, while
detached. Hot gas does not do that; a wind-borne trail does (the note's geometry gives 34-42 m/s at the ERA5 wind; the
sonde had about 1.4 times the ERA5 wind). ERA5 says no contrail at 15400-15800 at any humidity (1.7-2.0 K above T_LM,
eta 0.4), and 8.7-9.4 K too warm at its own humidity. So ERA5 is too warm or too dry near the aircraft there, or the trail
is a natural cloud feature. Either way ice lies near the aircraft, and the threshold cannot count against a contrail at
17350. The Limits line "an error of 2-4 K ... would allow a contrail" holds only at water saturation; at the ERA5 humidity
it takes 6.0-9.4 K. His words: "The contrail forms only briefly/is not consistent" (1757574450898403364).
**Fix:** Lead M5 with the trail record; say that ERA5 fails this check; drop the threshold as evidence against.

### M-14r2 (should-fix). Lobe selectivity is used against vapor, not against cirrus
**Place:** Short answer 7; M5.
**Evidence** (`Measurements.json`, lobe 1 = positive x): the right lobe falls below the clip level only in the two
attached-trail frames: 15400 (169 of 181 DN, 3 % of core clipped) and 17350 (96 of 186 DN, 0 %). It is at the clip level
at 10450 and 14200 (100 %), 15800, trail detached (60 %), and 17600 (84 %). At 17350 the left lobe is 54 % clipped, as at
15800 (49 %): not halved, so a common gain step is unlikely too. The trail lies to the right in every frame (seeds at x
1050-1575, lobes 932-995). The lines are 32 m apart at the aircraft, so vapor or cirrus wider than that dims both. Only
ice with structure of tens of meters at the aircraft fits. Two frames are few.
**Fix:** Apply the test to cirrus. Tabulate the right-lobe peak against trail attached, detached or absent, frames
15200-17858.

### M-15r2 (should-fix). Four verdicts under-credit the claim
- **M5:** "Supported: the step, the humid air, and a brief trail at both times one lobe dims. Vapor as the cause: not
  supported." His word "atmospheric attenuation" fails as vapor and holds as condensed water.
- **M9** joins two claims. "Exhaust is never many times larger than the plane in IR" agrees with both videos at half
  height (IB6830 0.87-1.55 wingspans; Gimbal at 32 NM 1.06-1.30). Split: M9a supported; M9b ("three-plus times")
  not supported on the Navy frames.
- **M13:** Mick West says so too: "Chile is the only one we have at a long range" (1742288869855486228; also
  1741875957483672042). Verdict: "True as a count; dry air as the reason: not supported on the path (Tables 1, 3)."
- **M8:** 2071231448040845586 is about the sensor at the aircrew's range. Lead with "not tested (sensor)".

### M-16r2 (should-fix). Archived claims with no row
- 1835795296850497756 ("in line with all other examples") and 1836002515672055966 ("so small"): Table 11 supports them
  (0.91-1.13 A340-600 wingspans, clean frames). "you scaled it incorrectly": not testable here.
- 1836188146821972281: he agrees that the video shows IB6830 (say so); Gimbal would need a glare "multiple times larger
  than any aircraft": Table 11 gives 14.4-17.8 m at 32 NM. Not supported at half height.
- 2030346453269585925, 2039204023576965525 (2026): the IB6830 signature "shrinks with distance over ~7 min". In angle it
  does (0.647 mrad at 1408 to 0.349 at 14200). Put these beside M6: in angle it shrinks; at the aircraft it stays near
  0.8 wingspans. Each statement fits one measure; do not set them against each other.
- 1757574450898403364 (M-13r2); 1694760212195148137 ("nothing to see" at 30 NM) to M8.

### M-17r2 (minor). M4: a point to grant
If the trail caused the step, a persistent trail in colder, ice-supersaturated air could hide engines seen near tail-on:
0.5-2.9 g/m2 per lobe at 2 um leaves about 0.07-0.6 of the signal (my arithmetic). That supports M4 for IB6830's geometry,
not for Gimbal: no contrail forms at the far target (12.0-20.7 K too warm).

### M-18r2 (minor). Small corrections
- Short answer 7 quotes 0.49 g/m2 from frame 14200, where no contrail forms; at 17350 the model gives 0.39.
- Give the peak humidity: RHi in the last 20 km reaches 0.84-0.89 at 15635-17600 (0.10 at 11000).
- Short answer 4: the low end (9.99) comes from the two 20 January J300 lines (clear-line chance 0.14, 0.06). Say so.
- M6: frame 1408 (675 mm, 13:52:42, banked) is in the window: 45.6 m at the aircraft, then 53.6 and 50.1 m, while the
  angle falls 46 %. It covers the 8.5 minutes, not 2.

**What would change the conclusion.** The lobe table and a young-trail model decide M5: if the right lobe dims only with an
attached trail and the model puts 0.74 g/m2 or more on its line, the trail is the cause; if it dims with no trail, it is
not. None of this changes Short answers 1-4: a trail is local to the IB6830 line and can only make IB6830 harder.

## Checked and sound

- Quotes and dates in M1a-M13 match the archived posts.
- Table 8, the 1.6 % patch value, the Gimbal cloud figures, the M6 sizes, the clipping range, and M9's 2.81, 3.61, 2.24
  and 2.50 match the result files.
- The size factors in Short answer 4 follow from E/I 10.0-26.2 with n = 1.5, 2 and 3.
