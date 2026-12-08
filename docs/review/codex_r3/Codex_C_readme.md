# Codex review C (readme) of the public draft, commit 6eff43b, 2026-12-07

Job task-mxdqvsfx-vok1tu, gpt via the openai-codex companion, effort medium, read-only, no network.

## Prompt

    Read-only review of a public draft repository: this folder, git commit 6eff43b. Do not edit any file. Send no network request: every input you need is already in data/ or results/. Do not run replicate.sh or inputs.py. You may run short offline Python checks.
    
    Already known, do not re-derive: a fresh environment made from requirements.txt reproduces every number in results/summary.json exactly, so reproducibility is not the question. Two review rounds by AI agents (docs/review/) checked the water columns, the band limits and the cloud fractions; do not repeat their findings.
    
    Question (one deliverable): does each claim in README.md follow from the result files, with no overclaim?
    
    Read README.md in full. Check its numbers and claims against results/summary.json (the build fills most numbers from it) and the other files in results/. Use docs/Details.md only to find where a number comes from.
    
    Look for: a number typed in the text that no result file holds or that differs from it, a sentence that says more than its number supports (for example "rules out" where the result is a range), a claim-table verdict that its evidence cell does not support, and a statement in "Run it" that does not match replicate.sh or requirements.txt.
    
    Output: at most 10 findings, most severe first. For each: the README line number, the quoted words, what the result file says, and the fix in one sentence. If you find none, say so in one line. Under 700 words.

## Result

1. **Lines 29, 102 and 186 — “More vapor would not hide IB6830” and “Ice on the line can do it.”** `results/summary.json` gives retained signal fractions of 0.41–0.77 for the vapor multipliers and an ice column that halves the signal. Neither calculation gives the camera’s detection threshold. Report the signal changes and leave visibility under those conditions undecided.

2. **Lines 157–158 and 187 — “Water vapor cannot halve the core” and “1.3 %.”** In `summary.json`, saturating the last 30 km with respect to water reduces MX-15 transmission by 1.33% at frame 17350 and 2.50% at frame 15400. Neither result predicts the height of the clipped core. Give both percentages and limit the conclusion to the modeled change in transmission.

3. **Lines 158–163 and 187 — “The trail itself shows that the air at the aircraft was at ice saturation.”** The reported ice saturation ratios of 0.78 and 0.66 are ERA5 estimates. A short-lived exhaust contrail can form in ice-subsaturated ambient air, and the video supplies no independent humidity measurement. Say the trail suggests conditions favorable to formation and remove M5’s verdict that ambient ice saturation was established.

4. **Lines 67–70, 185 and 209–210 — “every IB6830 line” and “at most 0.157 for IB6830.”** `results/paths.csv` gives 0.204 ATFLIR and 0.234 MX-15 transmission at frame 1200, both above the quoted IB6830 maxima. Qualify those ranges with “frames 10450–17600.” The earlier frame still passes less signal than the cited Gimbal lines.

5. **Lines 191 and 197 — “neither glare is many times the plane” and “in line with all other examples.”** `summary.json` gives Gimbal’s size in *assumed F/A-18E/F wingspans* at 32 nautical miles and IB6830’s size in actual A340-600 wingspans. It supplies neither the Gimbal object’s wingspan nor measurements of “all other examples.” State the two measured comparisons and mark the broader claims untested.

6. **Line 188 — “These frames cover the 8.5 minutes.”** `paths.csv` timestamps frames 1408 and 14200 at 16:52:42 and 16:59:51 UTC, only 7 minutes 9 seconds apart. Describe the three samples as spanning 7:09 and leave consistency over the full 8.5 minutes untested.

7. **Lines 53–55 and 65–66 — “four sites, eight bearings, 21-03 UTC, both evenings.”** The `sweeps` entries in `summary.json` give 56 lines for the four-site hourly sweep and a separate 48-line eight-bearing sweep at J200 and J300. Attribute the quoted hourly range to the 56 lines and describe the bearing test separately.

8. **Line 196 — “True as a count.”** The results analyze one identified long-range example. They contain no inventory establishing that it is the only example. Change M13’s verdict to “One example analyzed here; uniqueness untested.”

9. **Lines 60–61 and 280 — “Every number in this file comes from `results/summary.json`.”** The summary contains modeled and measured values, while the README also gives external post IDs, software requirements and a ten-minute runtime documented in `replicate.sh`. Limit the provenance claim to the numerical results drawn from the summary.

10. **Lines 235–240 — “stops at the first failure” and “it lists each difference.”** `replicate.sh` explicitly continues after fetch and number-audit failures, and `compare_summary.py` prints at most 50 structural differences and 50 above-tolerance numerical differences. Document the two nonfatal steps and the reporting caps.

