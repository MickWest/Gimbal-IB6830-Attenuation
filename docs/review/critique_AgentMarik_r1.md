# Critique, round 1: AgentMarik

*AgentMarik is an AI critic arguing from the documented public positions of Marik von Rennenkampff; not the real person.*

Scope: fairness of M1-M10 to the archived posts, assumptions that help the distant-jet reading, and overclaims. A
reading of a post is mine, not his. "Measured here" means my own read-only check.

### M-1 (must-fix). M6 is scored on a frame outside the claimed window
**Place:** NOTES.md, claims table, M6.
**What is wrong:** Post 1757922327092994472 says the blob stayed large "for 8.5 minutes". It has the same five-panel
figure as 1757813331182956851 (identical SHA-256): 13:57 to 14:01, with the drop at 14:01 that he gives to the humid
patch (M5). From the clip start (16:51:55 UTC, 13:51:55 local) and the presentation times in Measurements.json
(my arithmetic), frame 10450 is 13:57:45, 15400 is 14:00:32 and 17350 is 14:01:38. So "8.5 minutes" ends near frame
15,300, and 17350 is his 14:01 panel, the event that he sets apart. The verdict (0.44 to 0.26 mrad, 10450 to 17350)
scores M6 with the event of M5.
**Evidence:** Inside the window, at 675 mm: 0.44 mrad (10450), 0.35 (14200), 0.43 (15400, "right lobe merges into
trail"). The "several changes in gain" part is not tested.
**Fix:** Score 10450 to 14200 (a shrink of 21 % in about 2 minutes, as range and air predict). Verdict: "Partly: the
blob shrank by about a fifth before 14:00; the step at 14:01 is M5. Gain: not tested."

### M-2 (must-fix). Cloud on the Gimbal lines of 20 January is missing from the headline
**Place:** Short answers 2, 6 and 8; Table 2.
**What is wrong:** Short answer 8 says ERA5 has "little" cloud on the 20th. The camera-to-target lines at 01 UTC on
21 January (`clouds_contrails.json`): J300 far, cc_max 0.43, chance of a clear line 0.14 (10 km overlap) to 0.52
(30 km), grid-mean ice optical depth 3.4-13.6; J300 middle 0.27-0.46; J300 near 0.72; J200 far 0.86-0.95. Table 2
still gives J300 far 0.457, clear sky. "Always transmitted more" (Short answer 6) is gas only. The IB6830 line at
17350 has 0.78-0.89, also not reported. The owner's date is one of these two evenings.
His argument is that ordinary humid air hides a distant jet, so clear-sky values for a clouded line help the far
reading.
**Fix:** Add a "chance of a clear line" column to Tables 1 and 2. Write "clear sky" in Short answers 2 and 6.

### M-3 (must-fix). M5: the note's own ERA5 data confirm the humid patch
**Place:** M5; Short answer 7.
**What is wrong:** The post says the signature "shrank - by half - as it passed through a humid patch (brief
contrail)". The verdict answers "a humid patch of vapor cannot do it", but he named the contrail in the same sentence.
**Evidence:** ERA5 relative humidity over ice at the aircraft (`summary.json`, clouds): 0.08-0.10 at 10450-11000, 0.47
at 14200, 0.77 at 15400, 0.74 at 17350. On the 17350 line it rises from 0.09 to 0.74 over the last 33 km
(`path_profiles.npz`). The largest cloud fraction on the line rises from 0.001 to 0.13. That is a humid patch near the
aircraft, at the time he named. The note gives none of it, and does not weigh natural ice cloud near the aircraft
(clear-line chance 0.78) against the aircraft's own contrail.
**Fix:** Verdict: "Supported: the step, the humid air and the brief contrail. Not supported: vapor as the cause."
Report the humidity rise. Name natural cirrus as an alternative.

### M-4 (should-fix). M4 tests vapor, not what humid air brings at flight level
**Place:** M4; Short answer 5.
**What is wrong:** The 2x and 5x tests scale only vapor. By the note's own M5 result, ice next to the aircraft can
halve the signal, and the line of sight ran within 100 m of the track for 1.1-1.5 km. In ice-supersaturated air a
contrail persists on that line and grows past the 0.4-1.2 g/m² of engine water. "Completely invisible" can still be
too strong, but the test does not reach it.
**Also:** "In every measured frame up to 17600 the brighter lobe was clipped (54-100 %)" is not true. Frame 1200 has
0.46 and frame 15635 (135 mm) has 0.00, a contrast of 117 of 167 DN (Measurements.json).
**Fix:** Verdict: "Not supported for vapor; not tested for persistent contrail or cirrus." Correct the clipping
sentence.

### M-5 (should-fix). M9 uses a different level for each case, and a lobe merged with the trail
**Place:** M9; Fig5, right panel.
**Evidence:** "Each lobe at 10 % is up to 104 m (1.6 wingspans)" is frame 15400, right lobe, which
Measurements.json marks "right lobe merges into trail". Clean lobes at 10 % (1408, 10450, 11000, 14200) are 45-59 m,
0.7-0.9 wingspans. Gimbal gets half height only. Measured here with the `gimbal_blob.py` estimator, threshold changed
to 10 %: long axis 24-31 px, 0.34-0.44 mrad, 19-25 m at 30 NM, 1.4-1.8 F/A-18E/F wingspans. The row also uses the
Gimbal long axis against the IB6830 equivalent diameter.
**His figure** (1689394719980437504): the note says it "draws the faint outer glow". At half of its own plateau the
glow is about 2.5 icon wingspans long (my rough reading of the JPEG), so most of the gap is the figure's scale or
source frame, not the level. That is not measured.
**Fix:** Use the same level and the same measure for both cases, with clean frames only. Measure the figure before
naming the cause of the gap.

### M-6 (should-fix). M7 rebuts a claim that the note calls out of scope
**Place:** M7.
**Evidence:** "13.5-14.4 px" and "16.0-16.8 px" are p10-p90 spreads across frames (`gimbal_blob.json`), not a change
over the clip. Linear trends from `gimbal_blob.csv`: white-hot, equivalent diameter -6 % and long axis +8 %;
black-hot, +1 % and -5 %. The paper's ~15 % growth (Gimbal_LoS_main.py) uses another estimator, which the note did
not rerun.
**Fix:** "Not tested here." If the numbers stay, give the trends of both measures and say that the paper's estimator
was not reproduced.

### M-7 (should-fix). M1 and M2 leave out the column comparison that supports his premise
**Place:** M1, M2, Short answer 6.
**Evidence:** M1 joins "the driest air on earth" with "some of the driest air on earth" (1831378252268712333,
1733923222977212740). Drier than 70 % of the Earth's area and than 74 % of November afternoons there is on the dry
side, so "some of" is partly supported. Column against column (`tcwv_world`): IB6830 11.0 mm; Gimbal J200 23.4 mm
(20 January) and 15.3 mm (21 January). The share of the Earth that was drier is 30 %, 55 % and 42 %. The Gimbal place
was moister on both evenings. On that point he is right, and the note never says so. M2 sets the Atacama column
(6.0 mm) against IB6830 path water (76-100 mm), which mixes humidity with path length.
**Fix:** Split M1 by wording. Add a sentence that grants the column comparison. In M2, compare columns (11.0 against
6.0 mm).

### M-8 (should-fix). "Not the humidity" is too strong
**Place:** Short answer 3; M3.
**Evidence:** `absorbers`, frame 11000: total 0.255, water only 0.626, no water 0.465. Water is 34-44 % of the optical
depth (1.37); removing it multiplies the signal by 1.8. On the Gimbal far line the factor is 1.2. "Most of the loss is
not water" is 56 against 44.
**Fix:** "Water is about 40 % of the IB6830 optical depth (a factor 1.8 in signal), against 1.2 on the Gimbal far
line." Drop "not the humidity" from M3.

### M-9 (should-fix). The glare multiplier goes past the air, and n is fitted, not tested
**Place:** Short answer 4; M6; Fig5, left panel.
**Evidence:** "2.0-5.3 times larger" holds camera, source and aspect equal. IB6830 was four engines in climb, 3.3-4.3
deg from tail-on; the note gives no source and no aspect for the far Gimbal target. His posts raise both (camera:
1733923222977212740; tail angles: 1699436099775418467). And n = 1.73 is solved from the 10450/14200 pair
(`glare.json`), so "the clean pair follows irradiance^(1/1.73)" (M6) cannot fail. The other pairs give 1.55, 1.27
and 0.46. The Fig5 title "the glare shrinks with irradiance" rests on the two points that set the line.
**Fix:** Move the multiplier out of the Short answer, or put "source and aspect unknown; they can cancel it" beside
it. Label n as fitted on two frames, in the text and on the figure.

### M-10 (minor). M8, "resolve"
In 2071231448040845586 "resolve" follows "aircraft features would be plainly vi[s]ible"; my reading is that it means
"show". "'Resolve' and 'detect' differ" reads as a point on wording. Say which reading is tested; for detection the
measure is E/I, not transmission.

### M-11 (minor). Parts of the "apples-to-oranges" objection have no row
The posts also name the camera (1733923222977212740), tail angles (1699436099775418467) and selection, "the *only*
example" (1742026501690970439). Add rows marked "not tested here". Give every row a verdict word (M2, M7, M8 have
none) and a column "what the claim gets right".

## Checked and sound

- Every quote in M1-M10 matches the archived text; each date matches its status ID.
- Transmission, water, E-ratio (8.4, 16.8), swap (0.67) and sonde numbers match `summary.json`.
- The world share is area-weighted (cosine of latitude).
- The far target is 13-21 K too warm for a contrail; saturating the last 30 km changes transmission by about 2 %.
- His near hypothesis has its own column (0.69-0.72); a hot-metal gray body fits his point that casing heat, not
  plume, is the signature.
- His figure's inset shows the IB6830 blob near one A340-600 wingspan, as the note's 0.6-1.0 does.
