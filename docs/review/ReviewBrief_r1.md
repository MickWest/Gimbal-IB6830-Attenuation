# Review brief, round 1: Gimbal attenuation (IB6830 against Gimbal)

All reviewers read this same brief. The reviewers are AI agents. Proxy personas argue from the documented
public positions of a real person; they are not that person.

## What to review

Root: ``.

1. `NOTES.md`: the draft findings. This is the main object of review.
2. `results/summary.json` (the headline numbers; every number in NOTES.md should be in it), and the other files
   in `results/` (`paths.json` is large: read it with a short Python script, not whole).
3. `figures/Fig1_Paths.png` ... `Fig6_Climatology.png`.
4. Code: `scripts/*.py`, and the probe `tools/SlantPathMwir.py`
   (radiative transfer: HITRAN line by line, MT_CKD 4.3 continuum, N2 band, curved-Earth chords, ERA5 sampling).
5. The archived posts that the claims table quotes:
   `docs/posts/capture/posts.md`
   and `capture_visibility/posts.md` (with their media in `media/`).

## Sources of truth

- The question and the scope are in NOTES.md, "The question". The work does not try to say what the Gimbal object
  is. It asks what the air does to the IB6830 comparison.
- The Gimbal date is the evening of 20 or 21 January 2015 (the owner's statement); the paper's date (24/25
  January) is a sensitivity row. The hour and place are not known; the work sweeps them.
- The IB6830 blob sizes in `data/geometry/Measurements.json` were measured in an earlier, separate study; take
  them as given, but you may question how they are used.

## Rules for the reviewers

- Do not edit any file except your own critique file. Do not fetch anything from the network. Short Python
  checks that read the result files are welcome (use `python3 -I`, and set `SITREC_ROOT=<SITREC_ROOT>`
  if you import `scripts/common.py`). Do not run `compute_paths.py` or `climatology.py` (slow).
- Measure before you assert a number. If you say a value is wrong, give the value you get and how.
- Say what would change the conclusion, and by how much.

## What to look for

- Errors of physics, of data handling, of geometry, or of logic; numbers in NOTES.md that the results do not
  support; claims stronger than the evidence; unfair treatment of a claim or a quote taken out of context;
  missing alternative explanations; figures that mislead.
- For each claim M1-M10 in NOTES.md: is the verdict fair to what the post says, and does the evidence support it?

## Output

Write your critique to `review/critique_<YourPersonaName>_r1.md` in the root above. At most 12 findings, at most
about 1,500 words. For each finding: an ID (e.g. M-3 for AgentMarik, Z-2, W-5 for the Meteorologist), a severity
(must-fix, should-fix, minor), the place (file and section or line), what is wrong, the evidence (with numbers),
and what change would fix it. End with a short list of what you checked and found sound. Then reply with a
one-paragraph summary.
