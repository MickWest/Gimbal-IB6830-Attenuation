# Codex review B (glare) of the public draft, commit 6eff43b, 2026-12-07

Job task-mxdqvs7u-e4euj0, gpt via the openai-codex companion, effort medium, read-only, no network.

## Prompt

    Read-only review of a public draft repository: this folder, git commit 6eff43b. Do not edit any file. Send no network request: every input you need is already in data/ or results/. Do not run replicate.sh or inputs.py. You may run short offline Python checks.
    
    Already known, do not re-derive: a fresh environment made from requirements.txt reproduces every number in results/summary.json exactly, so reproducibility is not the question. Two review rounds by AI agents (docs/review/) checked the water columns, the band limits and the cloud fractions; do not repeat their findings.
    
    Question (one deliverable): is there a bug in the glare measurement code that changes a number in results/gimbal_blob.json, results/glare.json, results/ib6830_core.json, results/ib6830_lobes.json or results/marik_figure.json?
    
    Read: scripts/gimbal_blob.py, scripts/glare.py, scripts/ib6830_core.py, scripts/ib6830_lobes.py, scripts/marik_figure.py, scripts/frames_from_navair.py, scripts/common.py. For the intended method read only the section "Method" of docs/Details.md.
    
    Look for: thresholds measured against the wrong level (peak, plateau, background), a Feret length or bounding box computed wrongly, pixel to angle to metres conversions (field of view, frame size, range, wingspan), frames that are included or left out by mistake, and the white-hot and black-hot handling.
    
    Output: at most 8 findings, most severe first. For each: file:line, what is wrong, which number changes and by about how much (check it offline if you can), and how sure you are. If nothing changes a number, say so in one line. Under 600 words.

## Result

Yes. At commit `6eff43b`, the clearest target-identification error is independently checkable against the reference position for IB6830 frame 8500.

1. **`scripts/ib6830_lobes.py:105` and `scripts/ib6830_core.py:55` — the searches miss an off-axis target.** At frame 8500, `Measurements.json` places the fully clipped core at (1426, 865). The lobe tracker accepts (947, 503.5), about 600 px away, and measures a 4 px height against the reference box’s 38 px. Rejecting that detection alone takes `ib6830_lobes.json`’s `n_frames` from 3542 to 3541. Recovering the actual clipped core takes `ib6830_core.json`’s `n_found` from 4320 to 4321 for that correction alone. **High confidence.**

2. **`scripts/gimbal_blob.py:70` — the white-hot sample includes the display transition.** Frame 372’s nominal glare spans 495 px at L10 and covers 70,378 pixels. Frames 371–374 all have anomalous extents. Excluding those four from the before-switch window changes the L10 Feret jump in `gimbal_blob.json` and `glare.json` from **7.62% to about 8.12%**. **High confidence** that frame 372 measures background structure, **moderate** on the exact exclusion window.

3. **`scripts/ib6830_lobes.py:188` — the left/right split drops the middle column.** For odd body widths, both strict inequalities exclude pixels at `mid`. Frame 10450 in `ib6830_lobes.json` reports 380 clipped pixels, but 172 left plus 194 right gives 366. Splitting the middle column equally gives **179 left and 201 right**. Five of seven check frames lose pixels this way. **High confidence.**

4. **`scripts/gimbal_blob.py:60` — the Feret conventions differ across scripts.** Adding 1 px to a centre-to-centre diagonal understates the caliper length of square pixels. `ib6830_lobes.py:79` uses pixel corners. Applying that convention to Gimbal bounds the white-hot L50 median at **21.84–21.93 px**, versus **21.518 px** reported. That changes `marik_figure.json`’s frame measurement from **1.253 to 1.27–1.28 wingspans**. **High confidence** on the numerical convention difference.

5. **`scripts/gimbal_blob.py:101` — black-hot “raw” levels are inverted.** The code records extrema from `255 − g`. The median `black-hot_core_max_raw` is **255**, corresponding to a hottest raw pixel code of **0**. The reported background median of **191** likewise corresponds to raw **64**. **High confidence.**

6. **`scripts/gimbal_blob.py:84` — the documented peak and implemented threshold differ.** The local 90th percentile gives median white-hot `peak_contrast` **134 DN**. Using the measured component maximum minus its background gives **138 DN**, raising the median half-height threshold from **67 to 69 DN**. **High confidence** on the difference. A robust peak may have been intended.

7. **`scripts/gimbal_blob.py:51` — sample covariance inflates the moment axes.** The region contains the full pixel population. Using its population moments changes the white-hot L50 median major axis from **21.307 to 21.236 px** and black-hot from **24.942 to 24.884 px**. **High confidence.**

8. **`scripts/gimbal_blob.py:112` — frames 0 and 1 are omitted.** The Method specifies all 1031 frames, and the manifest lists both. Starting at zero changes `gimbal_blob.json`’s `n_frames` from **1029 to 1031**. **High confidence** on the count.

