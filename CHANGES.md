# Changes

## Draft 3, four engines (the first public version)

- IB6830 is an A340-600 with four engines, and each lobe of its glare is one engine pair. Two parts of the work now
  use the published engine stations:
  - The glare is fitted as four sources at the engine places with one shared blur (`scripts/ib6830_sources.py`, with
    the new tool `tools/MultiSourceGlareFit.py`; Fig 10, Table 11b). With the four engines at one place the IB6830
    glare would be a quarter to a third shorter; short answer 5 and claims M9a, M14 and M15 say so.
  - The trail model has one trail for each engine, a plume that grows by the dilution law of Schumann et al. (1998)
    as well as plumes of fixed radius, and a line of sight to each engine; a lobe's signal is the mean of its two
    engines. Short answer 8, Fig 7 (redrawn), Table 9 and the new Table 9b. The conclusion of short answer 8 does not
    change: a young trail can halve a lobe, but only while it is in front of the glare.
- `PROVENANCE.md` names the published values in the code (engine stations, dilution law).
- US spelling in the text, the code and `tools/SlantPathMwir.py` (license, center, `summarize`). Quotes, names and
  the review records keep their own spelling. A full run again gave the same summary, byte for byte.

## Draft 2, figures in the text (not published)

- The nine figures are now shown in `README.md`, each beside the short answer that it supports and with a caption,
  and in `docs/Details.md` below the table that it belongs to. No figure, result or number changed.

## Draft 2 (not published)

- Review round 3 by Codex: 22 findings, 20 accepted and 2 partly accepted; see
  `docs/review/codex_r3/Responses_codex.md`. No conclusion changed.
- `tools/SlantPathMwir.py`: the Lorentz wing is no longer cut at the edge of the Voigt core, and the fixed gases are
  on the column of dry air. Band transmissions change by at most 3e-4 of their value on the IB6830 lines and the
  Gimbal lines at 32 nautical miles.
- The humid-patch test saturates exactly the stated length and reports its humidity and air mass.
- Glare: one Feret length (pixel corners) in every script; the Gimbal display switch (frames 371-374) is left out of
  the statistics by a rule; the IB6830 core tracker ignores symbol lines in white-hot frames; the IB6830 lobe tracker
  starts from the core tracker's place and leaves out frames where it is not on the glare.
- README: several claims made narrower (vapor and visibility, ice saturation, the IB6830 ranges by frame, the 7 min 9 s
  of the size frames, the two Gimbal sweeps, M9a, M13, M14, what `replicate.sh` does on a failure).

## Draft 1 (not published)

- First public draft, built from the private case record by `public_src/build_public.py` (not part of this
  repository). Two review rounds by AI agents; see `docs/review/`.
