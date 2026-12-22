# Infrared attenuation in the IB6830 and Gimbal videos: was the IB6830 air too dry to compare?

The IB6830 video (Chilean Navy, 11 November 2014) shows the infrared glare of an Airbus A340-600 at
70-168 km. It is often given as an example of how large the glare
of a distant jet can be in a thermal camera, and so as a comparison for the Gimbal video (U.S. Navy, January 2015).
Marik von Rennenkampff says that the comparison is not valid: the IB6830 air was "literally the driest air on earth",
so the air took little of the signal. This repository calculates how much of the infrared signal the air took on each
line of sight, with the weather of each day, and what that means for the glare. Words used here are explained in the
[Glossary](#glossary).

**Author:** Mick West, Metabunk (https://www.metabunk.org). **Status:** revised after public draft 3. **Who did the work:** AI
agents, directed by the author. Claude (Anthropic's AI) wrote the code, ran it and wrote the texts. Three AI reviewers
(also Claude) checked it in two rounds: an atmospheric physicist, and two "proxy" reviewers that argue from the public
positions of Marik von Rennenkampff and of a second critic of the author's Gimbal analysis. A proxy reviewer is not the
person. In a third round Codex (OpenAI's AI) reviewed the code and the claims of draft 1. Codex subsequently revised
the cloud calculation and water comparison. See [Status](#status-who-made-this-and-who-checked-it).

## In five sentences

1. Each IB6830 line of sight from the helicopter camera to the airliner held 73.5-96.2 mm of
   water vapor (frames 10450-17600), more than the Gimbal paths at 6, 19 and 32 nautical miles
   (4.0-37.1 mm for a far target at 32 nautical miles), because the IB6830 camera was
   at 1.4 km and looked up through the lower air, and the Gimbal camera was at
   7.9 km and looked down into dry air.
2. So, in clear sky, the IB6830 lines passed 0.153-0.186 of the signal of a hot gray source in the
   3-5 um band of its camera (frames 10450-17600; at most 0.234 in any of the twelve
   reference frames, from frame 1200), and the far Gimbal lines 0.386-0.501 in the same band.
3. The air of the IB6830 day was dry in relative terms (11.5 % relative humidity at the camera) but not in absolute
   terms: 30 % of the Earth's area had less
   water in its column at that hour.
4. More vapor would lower the IB6830 signal by a limited factor: twice the vapor leaves
   0.77 of the signal, and the air of the Gimbal
   evening of 20 January leaves 0.57 (this work has no
   detection threshold for the camera, so it does not say at what signal the glare would vanish); a cloud or a persistent
   trail on the line is a different question: the core of the IB6830 glare halves at 14:00, and its cause (ice or humid
   air on the line, or a gain change of the camera) is open.
5. The air does not make IB6830 the easier case for a visible glare; this does not show what the Gimbal object is,
   because the cameras, the sources and their aspects differ.

## The question

Mick West uses IB6830 to show that the infrared glare of a distant jet engine can be large. Marik von Rennenkampff
says that the IB6830 air was very dry, so its attenuation was small, and that in normal humidity IB6830 "would be
completely invisible". The counterpoint: in the far hypothesis for Gimbal (an aircraft about 32 nautical miles away),
the camera and the target are both high, in air that holds little water.

This work calculates the attenuation along each line of sight, with the weather of each day, and the effect on the
received signal and the glare. It does not decide what the Gimbal object is.

**IB6830.** A Chilean Navy helicopter at 1382 m with an MX-15 camera filmed Iberia flight IB6830
(Airbus A340-600) from 13:51:55 local time (16:51:55 UTC). The camera track and the aircraft's radar track give each
line of sight.

**Gimbal.** An F/A-18F with an ATFLIR camera, off the coast of northeast Florida. This work takes the date as the
evening of 20 or 21 January 2015 (the author's reading); the date of the evening of 24 January, used in a paper by
Peings and von Rennenkampff (arXiv:2306.08773), is a sensitivity case. The hour and the place are not known, so the
work sweeps them: four sites 100-300 statute miles off the coast, the hours 21-03 UTC, eight bearings. The camera is
at the altitude on the display, 25,010 ft, and looks down 2.01 degrees. Three ranges: 6, 19 and 32 nautical miles.

## Short answer

All numbers here are calculated, for clear sky and a 750 K gray-body source, unless a sentence says otherwise.
"MX-15" means the 3-5 um band of the IB6830 camera, "ATFLIR" the 3.7-5 um band of the Gimbal camera. Every result
number in this file comes from `results/summary.json` (the build fills it in); dates, times, frame and post numbers,
package versions and run times do not.

1. **The IB6830 sightlines held more water vapor than the Gimbal paths at 6, 19 and 32 nautical miles.** IB6830, frames 10450-17600
   (122-168 km): 73.5-96.2 mm of precipitable water along the path.
   Gimbal, far target (32 nautical miles, 59 km slant), four sites, 21-03 UTC,
   both evenings (56 lines): 4.0-37.1 mm; eight bearings at
   sites J200 and J300 (48 lines): 10.2-36.7 mm.

   ![Lines of sight on a curved Earth, and the water vapor added up along each line](figures/Fig1_Paths.png)

   *Left: the height of each line of sight against the distance from the camera, on a curved Earth. The IB6830 lines
   (orange; frames 11000 and 17350) start near the sea and climb through the lower air. The Gimbal line (blue; site
   J200, bearing 261 degrees, evening of 21 January) starts high and looks down; the near, middle and far targets are
   points on it. Right: the water vapor along each line, added up from the camera. Most of the IB6830 water is near the
   start, where the line is low.*

2. **So, in clear sky, each IB6830 reference path passed less signal in both bands than the Gimbal paths at 6, 19 and 32 nautical miles.** IB6830,
   frames 10450-17600: 0.153-0.186 (MX-15) or 0.127-0.157 (ATFLIR); all twelve
   reference frames, from frame 1200 at 70 km: at most 0.234 or
   0.204; Gimbal far, hourly,
   0.386-0.501 or 0.361-0.434; Gimbal near (6 nautical
   miles) at 01 UTC 0.671-0.710 or 0.621-0.640.

   Clouds can reduce the signal further. With independent 10 km segments, the model gives a low
   chance of a clear 32 NM path at 261° at J200 from 21 to 22 UTC on January 20 and at J300
   from 21 UTC that day to 00 UTC on January 21.

   At J300 at 01 UTC on January 21 the modeled chance of a clear 32 NM path ranges from
   0.00 to 0.57
   at 261° and from 0.00 to 0.46
   at 322°. The low estimates use independent 1 km segments. Both round to zero. The high
   estimates assume maximum cloud overlap along the entire path. ERA5 cannot resolve the actual
   arrangement of clouds. Thin cirrus could lie in front of a visible target.

   ![Clear-sky transmission against slant range in the ATFLIR band, Gimbal curves and IB6830 dots](figures/Fig2_TransmissionRange.png)

   *Clear-sky transmission against slant range in one band (ATFLIR, 3.7-5 um), for a 750 K gray source. Curves: a
   Gimbal line from site J200 at 01 UTC, looking down 2.0 degrees (solid) or level (dotted), on the evenings of 20 and
   21 January. Dots: the real IB6830 lines of sight, every 150th frame. Dashed verticals: the three Gimbal ranges. Every
   IB6830 dot is below the Gimbal curves at those ranges. In the MX-15 band (3-5 um) each value is a little higher.*

3. **Water is a large part of the IB6830 loss, but the rest is larger.** Without any water the IB6830 frame 11000 line
   would pass 0.385 (MX-15) in place of 0.183:
   water costs a factor of 2.10 there, and
   1.24 on a Gimbal far line. The rest is CO2, the N2
   band, N2O, CH4 and CO, which scale with the amount of air on a long, low path.

   ![Spectral transmission over 3-5 um for IB6830 frame 11000 and the Gimbal far line, with water vapor alone in gray](figures/Fig3_Spectra.png)

   *Spectral transmission over 3-5 um (means over 1 cm-1). Top: IB6830 frame 11000. Bottom: the Gimbal far line of
   21 January. Color: all absorbers. Gray: water vapor alone. Water vapor shapes 3-3.9 um and 4.5-5 um. The N2 band
   (light shade) and CO2 (dark shade) close the middle of the band on both lines; on the long, low IB6830 line the
   closed part is wider.*

4. **Range sets most of the received signal.** In one band, for one source, the signal per unit source intensity
   (transmission / range squared) on all 56 Gimbal far lines of the hour sweep (the
   evenings of 20 and 21 January, four sites, 21-03 UTC each hour, clear sky) is, in the MX-15 band,
   9.4-12.2 times that of IB6830 frame 11000 and
   19.6-25.4 times that of frame 17350 (ATFLIR band:
   10.4-12.5 and 22.1-26.6). The
   range gives a factor of 4.45 and
   7.83 of that; the air gives the rest. The lowest value is on
   site C150 at 21 UTC on 20 January (37.1 mm of water on the line), the highest on
   site C150 at 02 UTC on 21 January (4.0 mm of water on the line). For the Gimbal far line to get
   no more signal than IB6830 frames 11000-17600, its source would have to be
   75-110 nautical miles
   away (MX-15 band).

   ![Received signal per unit source intensity against slant range, Gimbal squares and IB6830 dots, with lines of constant transmission](figures/Fig4_Irradiance.png)

   *The received signal per unit source intensity (transmission / range squared) against slant range, both axes
   logarithmic, ATFLIR band. Gray lines: constant transmission (tau = 1, 0.5 and 0.25). The fall along a gray line is
   the range part; the distance of a point below the tau = 1 line is the air part. Squares: the Gimbal near, middle and
   far lines (blue: 21 January; aqua: 20 January). Dots: IB6830 frames 8500-17600. Clear sky; the source intensity, the
   aperture and the display are not included.*

5. **What that means for the glare depends on the optics, which this work does not know.** If the glare's size grows
   as the received signal to the power 1/n, the size factor for n = 1.5, 2 and 3 is
   4.4-8.6, 3.1-5.0
   and 2.1-2.9 (MX-15 band). One clean pair of IB6830 frames gives
   n = 1.83, and one pixel of measurement error moves it to
   1.4-2.7. These factors are for the same source,
   aspect and camera; the Gimbal source and its aspect are not known, and they can cancel the factor.

   ![a: IB6830 glare size against received signal with lines for n; b: glare length at the target against range for IB6830 and Gimbal](figures/Fig5_Glare.png)

   *a: the IB6830 glare size (area-equivalent diameter at half height) against the received signal per unit intensity,
   MX-15 band, both axes logarithmic. The dashed line goes through the clean pair of frames 10450 and 14200 and sets n;
   the dotted lines are n = 1 and n = 3. The labels mark the frames with a trail, the off-axis frame and the oblique
   frame. b: the long side of the half-height box as a length at the target, against range. Orange: IB6830. Blue: the
   Gimbal glare if the object is at the near, middle or far range (filled: black-hot; open: white-hot; bars: a field of
   view of 0.26-0.40 degree). Dotted: three wingspans for scale. The cameras differ, so panel b compares geometry, not
   optics.*

   The IB6830 glare comes from four engines, and their layout is a part of its length. The A340-600 has two engines
   under each wing: 9.9 m apart in a pair, and
   38.5 m between the outer engines (0.61 of the
   63.45 m wingspan; the published engine stations, see `PROVENANCE.md`). Each lobe of the
   glare is one pair. A fit of four sources at the engine places, as the camera sees them, with one blur shared by all
   four (`scripts/ib6830_sources.py`; figure below) takes the layout out. At half height, in the clean frames 10450,
   11000 and 14200 (each the mean of 41 frames around it, with two shapes of blur):
   - the glare of one engine is 27-31 m long
     (0.43-0.49 wingspans);
   - the four engines at one place would give 43-49 m
     (0.67-0.77 wingspans);
   - the measured glare is 63-66 m long; with the four engines at one place it would be
     25-32 % shorter.

   (The long side of the measured glare is across the aircraft; that of one engine's glare, and of four engines at one
   place, is up and down.)

   The two engines of an F/A-18E/F are side by side in its rear fuselage, a small part of its wingspan apart (this work
   did not measure that spacing). So, per wingspan, the IB6830 glare without its layout is the smaller one: the Gimbal
   glare at 32 nautical miles is 1.8-2.4 times as many F/A-18E/F
   wingspans as the IB6830 glare is A340-600 wingspans. In meters it is the other way: the IB6830 glare without its
   layout is 1.9-2.6 times as long as the Gimbal glare at 32 nautical miles.
   Neither unit is a unit of glare. The size of a glare is set by the signal and the optics, and the cameras differ.

   ![The IB6830 glare as four engines with one shared blur: data, model and residual in three clean frames](figures/Fig10_EngineFit.png)

   *The IB6830 glare as four engines with one shared blur (`scripts/ib6830_sources.py`), in frames 10450, 11000 and
   14200. Each row: the frame (contrast above the sky, clipped at the display limit; bar: 20 m at the aircraft), the
   model, and the frame minus the model in the fit disk, all in units of the clip level. Blue crosses: the four engine
   places, from the published engine stations and the aircraft's direction from the camera, with a fitted center and
   roll. Orange: half of the clip level. At half height, dashed ellipse: one engine alone; solid ellipse: the four
   engines at one place.*

6. **More water vapor would lower the IB6830 signal by a limited factor.** Twice the vapor on the IB6830 lines leaves
   0.77 (frame 11000) and
   0.75 (frame 17350) of the signal; five times leaves
   0.46 and
   0.42. Through the air column of the 20 January
   evening at site J200 (267.6 mm on the same line):
   0.57. At 675 and 1012 mm focal length the brighter lobe of
   the IB6830 glare was clipped at the display (54-100 % of its core
   pixels), so a smaller signal need not make a smaller picture. This work has no detection threshold for the camera,
   so it does not say at what signal the glare would vanish. A persistent trail or cirrus on the line is not tested
   by these numbers.
7. **In column terms the IB6830 air was dry but not extreme; in relative terms it was very dry.** Total column water at
   the IB6830 camera point: 11.0 mm at 17 UTC.
   30 % of the Earth's area was drier at
   that hour, and the day was at the
   26th percentile of
   November afternoons there (1995-2024). The Gimbal columns were wetter:
   23.4 mm and
   15.3 mm at site J200 at 01 UTC on 21 and 22 January.
   The relative humidity at the IB6830 camera was 11.5 %, and on the line it did
   not exceed 27 % (frame 11000). Absorption follows the absolute amount of
   water, and a long, low path holds a lot of it. Put through the air column of the 21 January evening at site J200, the
   IB6830 frame 11000 line passes 0.98 of what it passed in its
   own air. Over 250 November days (17 UTC) and 250 January days (01 UTC) of 2000-2024 (days 1, 4, ..., 28), the IB6830 frame 11000 line passed at most 0.253 (MX-15), and the Gimbal far line (bearing 261) at least 0.335. The event day of IB6830 is at percentile 63 of its own month, and the Gimbal evenings of 20 and 21 January at percentiles 46 and 53.

   ![Band transmission of the same lines through the air of 250 other days, IB6830 in November and Gimbal in January](figures/Fig6_Climatology.png)

   *The same lines of sight through the air of other days, clear sky, ATFLIR band, 750 K: days 1, 4, ..., 28 of the
   event month in 2000-2024 (250 days each). Dots: other days. Black diamonds: the event days (the 24 January evening
   is the date of the paper, a sensitivity case). On no November day does an IB6830 line pass as much as a Gimbal far
   line on any January day.*

8. **The IB6830 glare core halves at 14:00, and the aircraft's own trail does not explain it.** The clipped core of the
   glare (the pixels at the clip level; figure below) is
   0.237 mrad high at 13:59:44-14:00:09 (frames 14000-14739) and
   0.104 mrad at 14:00:49-14:01:01 (frames 15900-16270): in angle
   0.44 times, at the aircraft
   0.47 times (the range grows by a factor of
   1.08). In that sense "by half" is right. The order of events:
   - a trail first touches the glare at 14:00:09 (frames 14740-15061), and the core stays at
     0.222 mrad;
   - after the EO interval of 14:00:20-14:00:25 the heavy trail is still attached, and the core is
     0.163 mrad (frames 15200-15399);
   - from 14:00:40 no trail touches the glare (trail contact -7 DN), and
     the core is smallest;
   - a second trail touches the glare at 14:01:35-14:01:42, and the core does not shrink again
     (0.118 mrad).

   ![IB6830 glare frame by frame: clipped core height, trail contact, sky noise and range against the on-screen clock](figures/Fig8_GlareTimeline.png)

   *The IB6830 glare frame by frame, against the on-screen clock (local time). Top: the height of the clipped core
   (display code 2 or less), in mrad. Filled markers: the core is clear of the crosshair boxes; open markers: it touches
   them, and a bar of the crosshair can hide part of it. Second: trail contact, the display code left of the core minus
   that right of it (a trail attached on the right gives a positive value). Third: sky noise, a weak measure of the
   camera gain. Bottom: the range. Shaded: the EO and 135 mm intervals, which are not measured. Dotted: the frames of
   the hand measurements.*

   Ice on the line of sight to the engines must lie in front of the glare in the picture. When the trail no longer
   reaches the glare, it cannot keep the glare small. The data do not separate two other causes: ice or a humid layer
   along the line that starts near 14:00:20, and a change of the camera's gain or level across the EO and 135 mm
   intervals. Across the EO interval the sky level goes from
   183 to 192 DN
   and the high-pass sky noise from 1.26 to
   1.34 DN: no step, but these are weak measures of the gain. The half-height size changes less than the core:
   0.349 mrad at frame 14200 and 0.320 mrad at
   frame 15800 (area-equivalent diameter).

   An earlier reading, that one lobe of the glare dims only when a trail is attached (frames 15400 and 17350), came
   from hand marks. In both frames the right mark is 3 px outside
   the clipped glare, and both lobes are clipped (95 and
   89 px at frame 15400; 43 and
   59 px at frame 17350; figure below).

   ![Hand lobe marks of the earlier study against the clipped lobes in nine IB6830 frames](figures/Fig9_LobeMarks.png)

   *The hand lobe marks of the earlier study (red rings) against the clipped lobes in the decoded frames (display code
   2 or less; blue crosses at their centers), in each reference frame with two lobes. Hot is dark; the white-hot frame
   10850 is inverted. In seven frames both marks are on clipped pixels. In frames 15400 and 17350 the right mark is
   outside the clipped glare, where the trail joins it, and the two clipped lobes have a similar size. A clipped area
   shows only that the signal reached the display limit, not how bright the lobe was.*

   Water vapor changes the signal by a few percent only: making the last 30 km of the line saturated with respect to
   water changes the MX-15 transmission by 2.5 % at frame 15400
   and 1.3 % at frame 17350. These are changes of the
   transmission; the height of a clipped core is not modeled. The trail itself shows that the air at the aircraft was
   colder or wetter than ERA5 gives (ERA5 ice saturation 0.78 at frame 15400 and
   0.66 at frame 17350). A short-lived trail does not need ice-saturated air; a
   trail that persists does. At its own specific humidity the ERA5 air needs
   4.7-5.3 K of cooling at
   frame 15400 and 3.7-4.6 K
   at frame 17350 for a contrail (propulsion efficiency 0.4-0.3). So ERA5 is too warm or too dry at the aircraft there.
   The trail model has one trail for each of the four engines, carried by the ERA5 wind (and 1.5 times it). Its plume
   grows by the dilution law of Schumann et al. (1998): a radius of 0.9-1.5 m at 0.05 s,
   2.9-4.9 m at 1 s and 15-25 m at 60 s. In the air the camera
   sees the aircraft 7.7-8.9 degrees from tail-on, so no line of sight meets the young plume of its
   own engine. The line to each engine crosses only the trails of engines on the aircraft's left of it, so the lines to
   the right lobe cross more trails than those to the left lobe (`docs/Details.md`, Table 9). When the ice forms is not
   known here (0.05, 0.5 and 1 s are tested). With the dilution law and crystals of 0.5-5 um, the trails can leave as
   little as 0.002 of the right lobe's signal with ice from 0.05 s and
   0.009 with ice from 0.5 s; with ice only from 1 s they leave at
   least 0.53. A trail of fixed radius 2-40 m with ice from 1 s can still
   leave as little as 0.17. The left lobe keeps at least
   0.51 with the dilution law. So a young trail can halve a lobe's
   signal (figure below), but only while it is in front of the glare.

   ![The ice that halves the signal, and the ice that the four IB6830 engine trails can put on the lines of sight](figures/Fig7_Trail.png)

   *Left: the ice along a line of sight that halves the signal (Mie, MX-15 band), by the effective radius of the
   crystals. Gray: the radii of crystals in a trail seconds old (0.5-5 um), where the line is lowest. Right: the ice
   that the four engine trails can put on the lines of sight to the engines of each lobe, by the age from which the
   trail holds ice (frames 14200-17600, ERA5 wind and 1.5 times it). Wide bars: round trails of fixed radius 2-40 m.
   Black lines: the radius and content of the dilution law. Orange: the right-lobe engines. Gray: the left-lobe engines.
   A bar that reaches the bottom includes zero. The two panels share the ice axis: a bar above the lowest point of the
   left curve can halve the signal of a line.*
9. **No contrail can form at the Gimbal far target.** At its height (about
   6.1 km) the air is 12.0-20.7 K too
   warm for a contrail even in saturated air (propulsion efficiency 0.4), over every site, evening and hour tested.

What this does not show: that the ATFLIR would display a distant jet as Gimbal shows its object. The two cameras differ
in aperture, detector, gain and display, and the sources and their aspects differ (four engines in a climb seen near
tail-on, against an unknown source). On the air and the range alone, IB6830 is the harder case for a visible glare,
not the easier one.

## Marik von Rennenkampff's claims, one by one

The quotes are from his posts on X, archived on 2026-12-06 (`docs/posts/`, with the URL, the capture time and the
SHA-256 of each capture). A post is at `https://x.com/mvonren/status/<number>`. The reading of a post is ours.

| # | Claim (post, date) | Verdict | What the claim gets right | Result |
|---|---|---|---|---|
| M1a | "IB6830 was recorded in the driest air on earth" (1742319221533774212, 2024-01-02; also 1757563895198429363, 1742264678976495678) | Not supported | The relative humidity was very low: 11.5 % at the camera, at most 27 % on the line | Column water at the camera 11.0 mm; 30 % of the Earth's area was drier at that hour |
| M1b | "Some of the driest air on earth" (1831378252268712333) | Partly supported | Drier than most of the Earth at that hour; the Gimbal columns were wetter | Not dry enough to make the path short of water: 73.5-96.2 mm on the lines |
| M2 | "the air above Chile has the lowest levels of water vapor ... (Think observatories)" (1742026501690970439, 2024-01-02) | Not supported for this line | True of the high Atacama: 6.0 mm in the column at Chajnantor at that hour | The IB6830 camera was 1274 km south of Chajnantor, and its line started at 1.4 km, far below that plateau |
| M3 | Dry air means minimal attenuation in IB6830 (1742264678976495678; 1733923222977212740) | Not supported | Water does cost IB6830 a factor of 2.1 (MX-15) | Clear-sky transmission IB6830 0.153-0.186 (frames 10450-17600; at most 0.234 in any reference frame, from frame 1200), against 0.386-0.501 for every Gimbal far line of the hourly sweep (MX-15) |
| M4 | "If the larger air mass had 'normal' humidity, IB6830 would be completely invisible." (1757793359052329071, 2024-02-14) | Not supported for vapor: it lowers the signal by a limited factor. For ice, open | More water would lower the signal; a trail or cirrus in front of the glare with 0.74-2.86 g/m2 of ice on the line halves the signal (Mie, crystals 0.5-5 um), and more ice lowers it more. This work has no detection threshold for the camera, so it does not say how much ice would hide the glare. That holds for the IB6830 geometry; at the Gimbal far target no contrail can form (short answer 9) | 2 x vapor: 0.77 of the signal; 5 x: 0.46; the 20 January Florida column: 0.57 |
| M5 | The signature "shrank - by half - as it passed through a humid patch (brief contrail)" (1757813331182956851, 1757591563251916941, 2024-02-14); "The contrail forms only briefly/is not consistent" (1757574450898403364, 2024-02-14) | Partly supported: the halving, and air at the aircraft colder or wetter than ERA5, yes; the trail as the cause, no | The clipped core halves in angle (0.44 times), and the trail shows air at the aircraft colder or wetter than ERA5 gives (short answer 8) | The core stays small after the trail stops touching the glare, so the trail does not keep it small. Water vapor on the line changes the transmission by a few percent (2.5 % and 1.3 % for a saturated last 30 km). Ice or humid air along the line, or a gain or level change across the EO and 135 mm intervals, can be the cause. Not decided |
| M6 | IB6830 "remained a consistently large blob for 8.5 minutes despite 'several' changes in gain" (1757922327092994472, 2024-02-15) | Partly supported | As a length at the aircraft the glare stayed near 0.8 wingspans | At 675 mm, area-equivalent diameter: 0.647 mrad (frame 1408, 13:52:42), 0.440 mrad (frame 10450) and 0.349 mrad (frame 14200) in angle, 46 % less; 45.6, 53.6 and 50.1 m at the aircraft. These frames span 7 min 9 s (13:52:42 to 13:59:51); the rest of the 8.5 minutes is not measured here. The gain changes are not tested |
| M7 | "infrared 'glare' shrinks as the heat source ... gets further away. But 'Gimbal' grows" (1823336947462414411, 2024-08-13) | Not tested here | The first part agrees with the IB6830 frames | A half-height size cannot test growth without the history of the display level: it changes by 13.0 % at the polarity change alone |
| M8 | "FLIR systems do not normally register engine exhaust 30+ miles away" (1757563895198429363); "There's no footage of a tail-on jet at 30 nautical miles because there's nothing to see" (1694760212195148137, 2023-08-24); "ATFLIR doesn't resolve engine exhaust beyond ~20 miles" (2071231448040845586, 2026-06-28) | Not tested (sensor). Not supported as a limit set by the air | Range does cut the signal, and the sensitivity of the ATFLIR at the aircrew's range is not known here | At 32 nautical miles the clear-sky ATFLIR transmission is 0.361-0.434, and the signal per unit intensity is 10.4-26.6 times that of IB6830 frames 11000 and 17350, where the MX-15 showed a clipped glare |
| M9a | "Exhaust is never many times larger than the plane in IR" (1742319221533774212) | Supported for IB6830 at half height. For Gimbal, only if the object is a fighter at 32 nautical miles (an assumption) | At half height the IB6830 glare is about one A340-600 wingspan, and with its four engines at one place it would be a quarter to a third shorter. The Gimbal glare is one to two F/A-18E/F wingspans if the object is such a jet at 32 nautical miles; the size of the Gimbal object is not known | IB6830: 1.00-1.13 A340-600 wingspans at 675 and 1012 mm in frames 10450, 11000 and 14200 (no trail; the two lobes lie on one image row, so the box is the length). With the four engines at one place the glare would be 25-32 % shorter, 0.67-0.77 wingspans, and one engine's glare is 0.43-0.49 (short answer 5). Gimbal, Navy frames, largest caliper length (Feret) at half height, 0.35 degree field, 32 nautical miles: 18.6-22.3 m, 1.36-1.64 F/A-18E/F wingspans (1.01-1.87 for a field of 0.26-0.40 degree) |
| M9b | The Gimbal glare is "three-plus times longer than the wingspan of an F/A-18" at 30 nautical miles (1689394719980437504, 2023-08-09) | Not supported on the Navy frames; his figure is at another scale | - | Navy frames, white-hot, Feret, 30 nautical miles, 0.35 degree: 1.28 wingspans at half height and 1.47 at 10 % of the peak. His figure, same measure: 2.81 and 3.61 icon wingspans, which is 2.20 and 2.46 times the frames |
| M10 | "LT Graves says no" (to exhaust at 30+ nautical miles) (1689784038771634176) | Not testable here | - | Testimony |
| M11 | The two cameras differ (1733923222977212740) | Not tested here | The cameras differ in aperture, detector, gain and display | This work compares the air and the range only |
| M12 | The aspect differs (1699436099775418467) | Not tested here | IB6830 was 3.8-4.0 degrees from tail-on (ground track, frames 14200-17600); the aspect of the Gimbal source is not known | - |
| M13 | IB6830 is "the *only* example" (1742026501690970439) | One example is analyzed here; whether it is the only one is not tested. Dry air as the reason is not supported on the path (short answers 1-3) | Mick West says so too: "Chile is the only one we have at a long range" (1742288869855486228, 2024-01-02; also 1741875957483672042) | One case is one case |
| M14 | The IB6830 exhaust "is, in fact, in line with all other examples" (1835795296850497756, 2024-09-16), and the IB6830 glare is "so small" (1836002515672055966, 2024-09-17); "you scaled it incorrectly" (1835795296850497756) | Supported for IB6830 at half height. "All other examples" is not tested here, and the scaling claim is not testable here | At half height the IB6830 glare is about one A340-600 wingspan; with its four engines at one place it would be a quarter to a third shorter | 1.00-1.13 wingspans in the clean frames 10450, 11000 and 14200; 0.67-0.77 with the four engines at one place (M9a). The scale of his zoomed picture is not known here |
| M15 | He agrees that the video shows IB6830; Gimbal would need a glare "multiple times larger than any aircraft" (1836188146821972281, 2024-09-17) | Not supported at half height | The video shows IB6830: this work uses that identification | At half height the Gimbal glare is 18.6-22.3 m at 32 nautical miles (M9a): one to two fighter wingspans, not "multiple times" a large aircraft. That is shorter than the glare of one IB6830 engine at half height, 27-31 m (another camera, range and engine; short answer 5). A glare is not the size of a body |
| M16 | The IB6830 signature "shrinks with distance over ~7 min" (2030346453269585925, 2026-03-07; 2039204023576965525, 2026-04-01; the posts show IB6830 frames at 13:52:43 and 13:59:53) | Supported in angle | In angle the glare shrinks | Area-equivalent diameter at 675 mm: 0.647 mrad (frame 1408, 13:52:42) to 0.349 mrad (frame 14200). At the aircraft it does not shrink: 0.72, 0.84 and 0.79 A340-600 wingspans as an area-equivalent diameter at frames 1408, 10450 and 14200 (M6). Each statement fits one measure: they do not contradict each other |

## What this shows, and what it does not show

- The IB6830 paths absorbed more of the signal in clear air than the Gimbal paths at 6, 19 and 32 nautical miles.
  The comparison can reverse at greater distances, as it does in the downward-looking test at 120 nautical miles
  on the evening of January 20.
  At 32 nautical miles the Gimbal paths pass 2.1-3.2 times as much (MX-15 band), and the range adds a
  factor of 4.4-7.8.
- The Gimbal video shows clouds behind the target. On the extended far line (bearing 261 degrees) ERA5 has cloud
  behind the far target at 3 site-hours of the 20 and 21 January evenings, and
  none at most of the others, so most of the clear-sky lines do not reproduce the scene. The site-hours that do are
  wetter, and still pass more than every IB6830 frame: ATFLIR band
  0.361-0.382, against at most 0.204 for the
  twelve IB6830 reference frames (frame 1200 included).
- It does not show what the Gimbal object is, or that a distant jet would look as Gimbal does in an ATFLIR.
- The ERA5 weather model resolves 0.25 degree and 37 pressure levels. A thin humid or cloudy layer can be missed.
- Aerosol and ozone are left out. Both would take more from the long, low IB6830 path than from the high Gimbal path.
- The source is a gray body. The hot gas of an exhaust emits mostly where the air absorbs: for such a source the
  Gimbal far line passes 6.2 times the IB6830 share, against
  2.5 for a gray body (MX-15 band, a 20 m layer; `scripts/plume.py`).
- The Gimbal pixel scale (0.35 degree over 428 pixels) and the look-down angle (2.01 degrees) come from earlier work and
  are not measured here.
- The slope n of the glare's response is an assumption; the glare factors are a function of it.
- The trail model is an order of magnitude: 10-25 g of water per meter of flight, a round, uniform plume for each
  engine (fixed radius, or the dilution law), all the water as ice from a set age, no loss of ice, and no descent of
  the plumes into the wing's two wake vortices. The lines of sight end at the engine exhausts.
- The four-engine fit uses the published lateral engine stations; the outer engines' height above the inner ones comes
  from a 3D model (an estimate). It holds the engines' places fixed and fits one blur for all four, one amplitude for
  each pair, a center and a roll; a fitted scale of the layout comes out at
  0.92-1.00. The blur is a shape that the fit chooses (Moffat or Gaussian; they agree to
  0.5 %), not a measured response of the camera. The clipped core hides
  the peak of each lobe, so the amplitude of a pair is not well fixed in one frame.

The full method, every table and every sensitivity are in [`docs/Details.md`](docs/Details.md).

## Run it

Start with a fresh copy of this revision. The script saves the first summary in
`results/summary_reference.json` for later comparisons. A copy used for an earlier revision
can retain that older reference even after a Git update.

Requirements: Python 3.10 or later, and the packages in `requirements.txt`. About 2 GB of disk.

```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
bash replicate.sh
```

`replicate.sh` runs every step and stops at the first failure of a computing step (the fetch and the audit of typed
numbers report a failure and go on): the self-tests of the tools, the inputs check, the
absorption tables (HITRAN line by line, a few minutes), the lines of sight, the clouds and contrails, the glare,
the plume, the climatology, the summary, the tables and the figures. It writes `results/`, `figures/` and the tables
of `docs/Details.md`, and compares the new `results/summary.json` with the one in the repository. That last step
exits with 0 when every number agrees to 0.1 %, 1 when a number differs by more, and 2 when an entry is missing or new;
it lists the differences (at most 50 of each kind).

How long. The first run fetches the inputs: 1-3 hours, set by the rate limit of the ERA5 server, with a pause after
each request. A later run fetches nothing that `data/` holds (`SKIP_FETCH=1` skips the step). The computation took 15
minutes on the author's Mac, with both videos.

What it fetches. The inputs are listed in [`PROVENANCE.md`](PROVENANCE.md) with their source, fetch time and SHA-256.
The repository holds the inputs that are free to copy (the measured geometry, the optical constants of ice and water, the extracted soundings). `python3 -I scripts/inputs.py fetch` downloads the rest from the public sources (ERA5 from NCAR RDA, HITRAN, MT_CKD, IGRA: no login) and checks each file against its SHA-256; the ERA5 server limits the request rate, so the fetch takes about 2-3 hours. The Gimbal video is a U.S. Navy release that a person downloads (`PROVENANCE.md` names the file
and its SHA-256); without it, the glare-size step uses `results/gimbal_blob.csv` as it is. The frame-by-frame measures of
the IB6830 glare (`scripts/ib6830_core.py`, `ib6830_lobe_marks.py`, `ib6830_lobes.py`, `ib6830_sources.py`) read the Chilean Navy video:
give a copy as `IB6830_VIDEO=/path/to/video.mp4 bash replicate.sh`. The copy used here is the author's, with no public
source (`PROVENANCE.md` gives its SHA-256); another copy can have other pixels. These steps also need OpenCV
(`pip install opencv-python-headless`; 5.1.0 here) and are optional: without the video, `results/ib6830_*.json` and
`.csv` are used as they are. The Gimbal steps need `ffmpeg`.

## Status: who made this, and who checked it

The author directed the work and made the decisions. Claude (Anthropic's AI) wrote the code, ran it and wrote the
texts. The reviews were by AI agents (Claude) in two rounds, each with three reviewers:

- **Meteorologist:** an atmospheric physicist (infrared radiative transfer, HITRAN, MT_CKD, cloud and ice optics,
  contrails). It ran its own line-by-line code, which agreed with this work's code to 0.04-0.4 % on four paths, and it
  found that the first draft's N2 band was wrong.
- **AgentMarik:** a proxy reviewer that argues from the public positions of Marik von Rennenkampff. It is not him.
- **AgentZaine:** a proxy reviewer that argues from the public positions of a critic of the author's Gimbal analysis on
  the Metabunk forum. It is not that person.

The critiques and the responses are in `docs/review/`. Round 1 gave 34 findings, all accepted or partly accepted; the
changes are listed in `docs/review/Responses_r1.md`. In round 2 each reviewer read the changes made for its own findings and the new work. It gave 17 findings: 14 accepted, 2 partly accepted, and 1 not accepted, because its premise (hand-set marks of the two lobes of the IB6830 glare) failed on the pixels; see `docs/review/Responses_r2.md`.

Round 3 (draft 2): Codex (OpenAI's coding agent) read draft 1 without running it, in three runs with one question each:
is there a fault in the transmission code, in the glare code, and does each claim of this file follow from the result
files? It gave 22 findings: 20 accepted and 2 partly accepted, each measured before it was accepted. No conclusion
changed. The changes, with the numbers before and after, are in `docs/review/codex_r3/Responses_codex.md`.

Draft 3 adds the four engines of the A340-600 (the four-engine glare fit, Fig 10 and Table 11b; the four engine trails,
Fig 7 and Tables 9 and 9b). The [change log](CHANGES.md) describes the later corrections to cloud overlap and the water comparison.

## Layout

| Path | Holds |
|---|---|
| `README.md` | This text |
| `PROVENANCE.md` | Every input: source, license, fetch time, SHA-256 |
| `replicate.sh` | One script that runs everything |
| `scripts/` | The analysis (Python) |
| `tools/` | General tools: `SlantPathMwir.py` (line-by-line infrared transmission on curved-Earth paths), `Era5RdaSubset.py` (ERA5 from NCAR RDA, no login), `MieSpheres.py` (Mie extinction), `ReportNumberAudit.py` (typed numbers that no result holds), `MultiSourceGlareFit.py` (a clipped glare as several sources at known places with one shared blur) |
| `data/` | The inputs, or the scripts that fetch them |
| `results/` | The results (JSON and CSV); `summary.json` holds every result number of the texts |
| `figures/` | The figures (each is also shown in this file, beside the short answer that it supports) |
| `docs/Details.md` | The method, every table, the limits |
| `docs/review/` | The briefs, the critiques and the responses of the reviews |
| `docs/posts/` | The archived text of the posts that the claims table quotes |

## Glossary

- **Band transmission:** the share of a source's signal that reaches the camera, averaged over the camera's band
  with the spectrum of the source as weight.
- **ERA5:** the global weather reanalysis of the European Centre for Medium-Range Weather Forecasts (hourly, 0.25
  degree).
- **Gray body:** a source with the same emissivity at every wavelength.
- **HITRAN:** the standard database of molecular absorption lines.
- **MT_CKD:** the standard model of the water-vapor continuum (absorption between the lines).
- **N2 band:** absorption by colliding nitrogen molecules near 4.3 um.
- **Precipitable water (mm):** the water vapor along a path, as the depth of liquid water that it would make.
- **Propulsion efficiency:** the share of the fuel's energy that moves the aircraft; it sets the contrail threshold.
- **Schmidt-Appleman threshold:** the temperature below which an engine's exhaust makes a contrail.
- **Total column water vapor (TCWV):** the water vapor in a vertical column from the ground to the top of the air.

## License

See [`LICENSE`](LICENSE): MIT for the code, texts, figures and results made for this repository, with exceptions for
third-party data and quotations. Three geometry files from the Sitrec repository (the two IB6830 tracks and the
Gimbal HUD table) are under the Sitrec License ([`LICENSE-Sitrec.md`](LICENSE-Sitrec.md)), not under MIT.
