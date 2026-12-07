# Review brief, round 2: Gimbal attenuation (IB6830 against Gimbal)

All reviewers read this same brief. The reviewers are AI agents. Proxy personas argue from the documented
public positions of a real person; they are not that person.

## What changed

Round 1 gave 34 findings (`review/critique_*_r1.md`). `review/Responses_r1.md` answers each one and lists the
changes. `NOTES.md` is rewritten. Its tables are now filled by `scripts/tables.py` from `results/summary.json`, and
each typed number in its text was checked against `results/summary.json` with the probe
`tools/ReportNumberAudit.py` (that check has little power: most
numbers of three decimals are found somewhere by chance, so a found number can still be the wrong one).

The climatology (Table 12, short-answer point 6, the `CLIM-` placeholders in `Responses_r1.md`, `Fig6`) is still
being computed: at present it has 53-65 of 250 days per place. Do not review its numbers; they will change.

## What to review, in this order

Root: ``.

1. Your own round-1 critique, then the response to each of your findings in `review/Responses_r1.md`.
2. For each of your findings, the changed text in `NOTES.md` and the code or result that it rests on. A passage
   rewritten to answer a finding is where the next error is likely to be: read it against the numbers.
3. Then `NOTES.md` as a whole, with fresh eyes: the short answer, the claims table (M1a-M13) and the limits.

Code and results: `scripts/*.py`, `results/*.json`, the probes `SlantPathMwir.py` and `MieSpheres.py` in
`tools/`. Posts: `docs/posts/capture/posts.md`
and `capture_visibility/posts.md`.

## Rules for the reviewers

- Do not edit any file except your own critique file. Do not fetch anything from the network. Short Python checks
  that read the result files are welcome (use `python3 -I`; set `SITREC_ROOT=<SITREC_ROOT>`
  if you import `scripts/common.py`). Do not run `compute_paths.py`, `climatology.py` or `fetch_climatology3d.py`
  (slow, and a fetch is running now).
- Measure before you assert a number. If you say a value is wrong, give the value you get and how.
- Search for evidence FOR the claims of Marik von Rennenkampff as well as against them: say if the work missed
  something that supports a claim.
- Say what would change the conclusion, and by how much.

## Output

Write your critique to `review/critique_<YourPersonaName>_r2.md` in the root above. First a table with one row for
each of your round-1 findings: ID, status (closed, partly closed, open, or the fix made a new error), and one line
of reason. Then at most 8 new findings, in the form of round 1 (ID with an "r2" suffix, for example W-13r2;
severity must-fix, should-fix or minor; place; what is wrong; evidence with numbers; the fix). At most about 1,200
words. End with a short list of what you checked and found sound. Then reply with a one-paragraph summary.
