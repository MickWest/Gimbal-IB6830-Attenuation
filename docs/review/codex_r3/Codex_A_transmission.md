# Codex review A (transmission) of the public draft, commit 6eff43b, 2026-12-07

Job task-mxdqvryi-y27qvd, gpt via the openai-codex companion, effort medium, read-only, no network.

## Prompt

    Read-only review of a public draft repository: this folder, git commit 6eff43b. Do not edit any file. Send no network request: every input you need is already in data/ or results/. Do not run replicate.sh or inputs.py. You may run short offline Python checks.
    
    Already known, do not re-derive: a fresh environment made from requirements.txt reproduces every number in results/summary.json exactly, so reproducibility is not the question. Two review rounds by AI agents (docs/review/) checked the water columns, the band limits and the cloud fractions; do not repeat their findings.
    
    Question (one deliverable): is there a bug in the clear-air line-of-sight transmission code that changes a number in results/paths.json?
    
    Read: tools/SlantPathMwir.py, scripts/compute_paths.py, scripts/common.py, scripts/soundings.py. For the intended method read only the section "Method" of docs/Details.md.
    
    Look for: unit errors (mixing ratio types, hPa against Pa, km against m), the curved-Earth path (segment heights, refraction), the band weighting (750 K gray source, the MX-15 and ATFLIR bands), interpolation of the ERA5 levels, the water-vapor continuum, and sign errors.
    
    Output: at most 8 findings, most severe first. For each: file:line, what is wrong, which number in results/paths.json changes and by about how much (check it offline if you can), and how sure you are. If nothing changes a number, say so in one line. Under 600 words.

## Result

Yes. I found two issues in the absorption calculation and two in the saturated-patch rows of `results/paths.json`.

1. **The line cores and wings overlap or leave gaps.** `tools/SlantPathMwir.py:379–384` zeros the coarse-grid wing inside 1 cm⁻¹, interpolates across that boundary, then adds the fine-grid core. For a line centered on a coarse-grid node, the wing at 1.005 cm⁻¹ gets only 5% of its neighboring coarse-grid value, although the method calls for nearly the full wing there. Other line positions double-count absorption just inside the boundary. This affects `IB6830_ref_f11000.bands.MX15_3-5um_750K.total` (reported **0.18305048**). **High confidence in the defect.** I couldn’t determine the net band change from the archived 1 cm⁻¹ averages, which discard the fine-grid structure at issue.

2. **Fixed-gas abundances are applied to moist air.** `tools/SlantPathMwir.py:524–528` multiplies dry-air mole fractions such as 398 ppm CO₂ by the total molecular column. The fixed-gas column should use `(n_air - n_w) * ds_cm`. For `G_sweep_level_E21_6nm`, the reported air and water masses imply a water mole fraction of 0.000350. Using the neighboring 5 and 7 NM rows to estimate sensitivity to column length, the MX-15 750 K `fixed_lines_only` transmission rises by about **0.000018**, from **0.747151 to 0.747169**. Total transmission also rises. **High confidence in the direction, moderate in the estimated magnitude.**

3. **Patch humidity and air mass retain their unpatched values.** `scripts/compute_paths.py:50–51` updates vapor pressure and density but leaves two derived fields stale. In `patch_f15400_ice_30km`, `rh_ice_max` changes from **0.808747 to 1.000000**. The code’s density equation gives an air-column change of −0.608 times the added vapor column, so `air_kg_m2` changes from **116749.585 to 116744.812**. These are reporting errors. The absorption calculation already receives the updated vapor density. **High confidence.**

4. **The saturation boundary is rounded to the sampling grid.** `scripts/compute_paths.py:44` assigns each sample’s entire integration weight to one side of the boundary. In `patch_f17350_ice_1km`, the weights cover **1,022.4 m** of saturated air. Splitting the interval at exactly 1,000 m would raise MX-15 750 K `total` from **0.15413704 by about 0.00000024**, estimated from the archived patched and unpatched rows. **High confidence in the length error, moderate in the transmission estimate.**

