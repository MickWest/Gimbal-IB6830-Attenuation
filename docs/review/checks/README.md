# Reviewers' check scripts, round 1 (2026-12-06)

The reviewers of round 1 (AI agents: Meteorologist, AgentZaine, AgentMarik; see `../ReviewBrief_r1.md`) wrote these
scripts to test the first draft. They are kept as written, as the record of what each finding rests on. They are not
part of the pipeline, and `replicate.sh` does not run them.

They hold absolute paths of the author's machine (in a public copy they are replaced by placeholders such as
`<frames>`): the case's frames folder, the HITRAN CIA files of a
local folder, and this work folder. To run one elsewhere, change those paths first. Several read files of the first
draft (`results/*.json`, `data/xs_table_cut25.npz`) that later runs changed, so a rerun need not print what the
reviewer saw. The critiques (`../critique_*_r1.md`) give the numbers that each reviewer reported; the responses
(`../Responses_r1.md`) say what the work changed and give the new numbers.

The critiques do not name the scripts, so the author of each script is not recorded. The finding IDs below are those
of `../Responses_r1.md` that the script's subject belongs to.

| Script | What it checks | Findings |
|---|---|---|
| `indep.py` | An independent line-by-line 3-5 um band transmission (own Voigt and Lorentz grids, HITRAN self-broadening, one Curtis-Godson layer) | W-1 |
| `probe_hom.py` | The probe on the same homogeneous layer as `indep.py`, for a like-for-like comparison | W-1 |
| `cia.py` | The HITRAN N2-N2 CIA band (2021 file) against the Gaussian stand-in of the first draft | W-1 |
| `n2fix.py` | The effect of a temperature-weighted HITRAN N2 band on the path transmissions of the first draft | W-1 |
| `mie.py` | Mie extinction of ice and water spheres (Bohren and Huffman), for the halving ice path | W-4 |
| `sac.py` | The Schmidt-Appleman threshold (T_LM, T_LC) at the ERA5 humidity, and the humidity that a contrail needs | W-2, Z-1 |
| `ibcloud.py` | ERA5 cloud fraction and ice saturation along the IB6830 lines | W-3, M-3 |
| `plume.py` | A hot CO2 and H2O exhaust layer as the source, against a gray body | W-10, M-8 |
| `trail_wind.py` | The IB6830 trail moved by the ERA5 wind, against the line of sight | Z-1 |
| `radar_segments.py` | Ground speed and bearing between the IB6830 radar fixes | Z-1 |
| `blob_levels.py`, `gblob_levels.py` | Glare size of the Gimbal frames at several levels above the background, by polarity | M-5, Z-4, Z-5 |
| `axis_profile.py` | The glare's long axis in the frames and the profile of Marik von Rennenkampff's figure | M-5, Z-3 |
| `marik_fig.py`, `marik_fig2.py` | The icon and glare extents in Marik von Rennenkampff's figure | Z-3 |
| `marik_block.py`, `marik_block2.py` | Compression-block structure in that figure (autocorrelation of derivatives) | Z-3 |

## Round 2 (`r2/`)

The round-2 scripts are in one folder for each reviewer. They are as the reviewers left them, with one change: in
`r2/AgentZaine/trail3.py` and `trail4.py` the path of `trail2.py` now points to its copy beside it. Most of them name the case folder by
its absolute path on the author's machine; change `W` to run them elsewhere.

| Script | What it checks | Findings |
|---|---|---|
| `Meteorologist/indep.py`, `gas_tau.py`, `n2own.py` | Band transmission with an own line-by-line code and own N2 CIA, against the probe | W-1 |
| `Meteorologist/halve_own.py` | The ice path that halves the MX-15 signal, own Mie code | W-4, W-13r2 |
| `Meteorologist/trail_cont.py` | The trail as a continuous line (distance to segments), ice from 0, 0.3 and 1 s | W-13r2 |
| `Meteorologist/persist.py`, `persist2.py` | The humidity at which a trail of a given age keeps its ice | W-14r2 |
| `Meteorologist/pa_sac.py`, `pa_tr.py` | The target at the pressure height of its Mode C altitude: contrail threshold and band values | W-15r2 |
| `Meteorologist/dT_need.py` | The cooling at constant specific humidity that a contrail needs | W-16r2 |
| `Meteorologist/cloudprof.py` | The clear-line chance for cloud elements of several sizes | W-17r2, W-18r2 |
| `AgentMarik/young_trail.py` | A trail from 0.05 s in 0.05 s steps, the ice on the line for R 10-100 m | M-12r2 |
| `AgentZaine/trail2.py`, `trail3.py`, `trail4.py`, `where.py` | One trail for each engine pair, the ice on the line to each lobe, the measured trail direction | Z-12r2 |
| `author/two_lobe_trail.py` | The author's independent check of M-12r2 and Z-12r2: two trails, from 0.05 s, the ice on each lobe line | M-12r2, Z-12r2 |
| `author/clipped_core.py` | The author's first look at the clipped core of the IB6830 glare frame by frame (before `scripts/ib6830_lobes.py`) | M-14r2, W-14r2, Z-12r2 |

