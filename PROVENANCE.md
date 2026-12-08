# Provenance of the inputs

Made by `scripts/provenance.py` from `inputs_manifest.json` (written 2026-12-08T03:03:08+00:00). The manifest has the URL, fetch time, size and SHA-256 of each of the 1685 files; this page groups them. `python3 -I scripts/inputs.py check` checks the files on disk against it, and `python3 -I scripts/inputs.py fetch` downloads them again.

## Data sources and licenses

- **era5**: ERA5 (Hersbach et al. 2020, doi:10.24381/cds.bd0915c6), Copernicus Climate Change Service license; subset from NCAR RDA ds633.0 (doi:10.5065/BH6N-5N20)
- **hitran**: HITRAN2020 (Gordon et al. 2022, doi:10.1016/j.jqsrt.2021.107949), HITRANonline terms
- **mtckd**: MT_CKD 4.3 (Mlawer et al. 2023, doi:10.1016/j.jqsrt.2023.108645), AER, BSD-3-Clause
- **igra**: IGRA v2 (Durre et al. 2016, doi:10.7289/V5X63K0Q), NOAA NCEI, public domain
- **hitran_cia**: HITRAN collision-induced absorption (Karman et al. 2019, doi:10.1016/j.icarus.2019.02.034), HITRANonline terms
- **optical_constants**: refractiveindex.info database (Polyanskiy 2024, doi:10.1038/s41597-023-02898-2), CC0 1.0; ice: Warren and Brandt 2008 (doi:10.1029/2007JD009744); water: Hale and Querry 1973 (doi:10.1364/AO.12.000555)

## ERA5 subsets (NCAR RDA ds633.0, OPeNDAP ASCII, no login)

| Folder | Files | MB | Fetched (UTC) | What |
|---|---:|---:|---|---|
| `data/era5/clim3d_gimbal/` | 750 | 7.2 | 2026-12-07T08:05 | z, t, q at 250-1000 hPa; 30.0-31.0 N, 79.0-77.75 W; January days 1, 4, ..., 28 at 01 UTC, 2000-2024 (one folder per year) |
| `data/era5/clim3d_ib6830/` | 750 | 15.6 | 2026-12-07T08:06 | z, t, q at 250-1000 hPa; 34.25-32.25 S, 72.25-70.5 W; November days 1, 4, ..., 28 at 17 UTC, 2000-2024 (one folder per year) |
| `data/era5/clim_gimbal_tcwv/` | 30 | 3.4 | 2026-12-07T06:47 | TCWV, 29-32 N, 81-75 W, every January day at 02 UTC, 1995-2024 |
| `data/era5/clim_ib6830_tcwv/` | 30 | 1.5 | 2026-12-07T06:47 | TCWV, 34.5-31.5 S, 72.5-70 W, every November day at 17 UTC, 1995-2024 |
| `data/era5/gimbal/` | 33 | 54.1 | 2026-12-07T06:43 | pressure levels z, t, q, cc, clwc, ciwc; 26-34 N, 82-72 W; 20-22 and 24-25 Jan 2015, 21-03 UTC |
| `data/era5/global_tcwv_2014-11/` | 4 | 0.7 | 2026-12-07T06:58 | TCWV, whole Earth at 1 degree, 2014-11-11 17 UTC |
| `data/era5/global_tcwv_2015-01/` | 4 | 0.7 | 2026-12-07T06:59 | TCWV, whole Earth at 1 degree, 2015-01-25 02 UTC |
| `data/era5/global_tcwv_2015-01_h481/` | 4 | 0.7 | 2026-12-07T07:28 | TCWV, whole Earth at 1 degree, 2015-01-21 01 UTC |
| `data/era5/global_tcwv_2015-01_h505/` | 4 | 0.7 | 2026-12-07T07:31 | TCWV, whole Earth at 1 degree, 2015-01-22 01 UTC |
| `data/era5/ib6830/` | 8 | 5.3 | 2026-12-07T06:45 | pressure levels z, t, q, cc, clwc, ciwc, u, v; 30.5-35.5 S, 73.5-69.5 W; 11 Nov 2014, 15-19 UTC |
| `data/era5/ib6830_12z/` | 3 | 0.1 | 2026-12-07T08:17 | z, t, q; 34.25-33.0 S, 72.25-71.0 W; 2014-11-11 12 UTC (the hour of the Santo Domingo sounding) |

Example request (each file's own URL is in the manifest):

```
https://thredds.rda.ucar.edu/thredds/dodsC/files/g/d633000/e5.oper.an.pl/201501/e5.oper.an.pl.128_129_z.ll025sc.2015012500_2015012523.nc.ascii?Z[0:1:3][0:1:36][224:1:256][1112:1:1152],time[0:1:3],latitude[224:1:256],longitude[1112:1:1152],level[0:1:36]
```

## Other inputs

| File | Bytes | SHA-256 | Source | Fetched (UTC) |
|---|---:|---|---|---|
| `data/hitran/H2O.par` | 4399808 | `0c54ea9a2ef8fec5` | https://hitran.org/lbl/api?iso_ids_list=1,2,3,4,5,6&numin=1950&numax=3400&head=False&fixwidth=0&request_params=par_line (HITRANonline line-by-line API, .par format, 1950-3400 cm-1); changes in place at the source | 2026-12-07T06:44:17 (file time) |
| `data/hitran/CO2.par` | 19976397 | `74e3ce5d8369c1dd` | https://hitran.org/lbl/api?iso_ids_list=7,8,9,10,11,12,13,14&numin=1950&numax=3400&head=False&fixwidth=0&request_params=par_line (HITRANonline line-by-line API, .par format, 1950-3400 cm-1); changes in place at the source | 2026-12-07T06:44:37 (file time) |
| `data/hitran/N2O.par` | 27066193 | `e8206b1ffc3985bf` | https://hitran.org/lbl/api?iso_ids_list=21,22,23,24,25&numin=1950&numax=3400&head=False&fixwidth=0&request_params=par_line (HITRANonline line-by-line API, .par format, 1950-3400 cm-1); changes in place at the source | 2026-12-07T06:44:51 (file time) |
| `data/hitran/CO.par` | 108836 | `3f7d9bf20d126e08` | https://hitran.org/lbl/api?iso_ids_list=26,27,28&numin=1950&numax=3400&head=False&fixwidth=0&request_params=par_line (HITRANonline line-by-line API, .par format, 1950-3400 cm-1); changes in place at the source | 2026-12-07T06:44:58 (file time) |
| `data/hitran/CH4.par` | 16196278 | `2081eab1f96d7f2b` | https://hitran.org/lbl/api?iso_ids_list=32,33,34&numin=1950&numax=3400&head=False&fixwidth=0&request_params=par_line (HITRANonline line-by-line API, .par format, 1950-3400 cm-1); changes in place at the source | 2026-12-07T06:45:23 (file time) |
| `data/hitran/q1.txt` | 179998 | `3d6812b28d411597` | https://hitran.org/data/Q/q1.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:24 (file time) |
| `data/hitran/q2.txt` | 179998 | `08efeff76e4b1d8a` | https://hitran.org/data/Q/q2.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:24 (file time) |
| `data/hitran/q3.txt` | 179998 | `99c9f4d901ca95a5` | https://hitran.org/data/Q/q3.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:25 (file time) |
| `data/hitran/q4.txt` | 179998 | `1de5c3a00b51323f` | https://hitran.org/data/Q/q4.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:25 (file time) |
| `data/hitran/q5.txt` | 179998 | `14c3947f11224894` | https://hitran.org/data/Q/q5.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:26 (file time) |
| `data/hitran/q6.txt` | 179998 | `6b395529aa081598` | https://hitran.org/data/Q/q6.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:27 (file time) |
| `data/hitran/q7.txt` | 179998 | `ad1c625eea737733` | https://hitran.org/data/Q/q7.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:27 (file time) |
| `data/hitran/q8.txt` | 179998 | `eb3ea36542f22e24` | https://hitran.org/data/Q/q8.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:28 (file time) |
| `data/hitran/q9.txt` | 125998 | `5df8544e44060891` | https://hitran.org/data/Q/q9.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:28 (file time) |
| `data/hitran/q10.txt` | 125998 | `7f574c6efa3193f5` | https://hitran.org/data/Q/q10.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:29 (file time) |
| `data/hitran/q11.txt` | 125998 | `016bb0a3b559a3f5` | https://hitran.org/data/Q/q11.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:30 (file time) |
| `data/hitran/q12.txt` | 125998 | `7f4e1feb88d25d26` | https://hitran.org/data/Q/q12.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:30 (file time) |
| `data/hitran/q13.txt` | 179998 | `3d547c39cf2b6612` | https://hitran.org/data/Q/q13.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:31 (file time) |
| `data/hitran/q14.txt` | 125998 | `5aaf3063bb88043a` | https://hitran.org/data/Q/q14.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:31 (file time) |
| `data/hitran/q21.txt` | 179998 | `9afea5328b9639eb` | https://hitran.org/data/Q/q21.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:32 (file time) |
| `data/hitran/q22.txt` | 179998 | `3267f62650f1861b` | https://hitran.org/data/Q/q22.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:32 (file time) |
| `data/hitran/q23.txt` | 179998 | `9c75047a296eca59` | https://hitran.org/data/Q/q23.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:33 (file time) |
| `data/hitran/q24.txt` | 179998 | `c5a669535f0fbb96` | https://hitran.org/data/Q/q24.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:34 (file time) |
| `data/hitran/q25.txt` | 179998 | `84b0d7e5ecd3c541` | https://hitran.org/data/Q/q25.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:34 (file time) |
| `data/hitran/q26.txt` | 323998 | `2cd7ded504d40fdd` | https://hitran.org/data/Q/q26.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:35 (file time) |
| `data/hitran/q27.txt` | 323998 | `688ee72227b76152` | https://hitran.org/data/Q/q27.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:36 (file time) |
| `data/hitran/q28.txt` | 323998 | `bfee51457c5b9e4e` | https://hitran.org/data/Q/q28.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:36 (file time) |
| `data/hitran/q32.txt` | 89998 | `114694a9c8f5faa7` | https://hitran.org/data/Q/q32.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:37 (file time) |
| `data/hitran/q33.txt` | 89998 | `cfb5aefa40cf4934` | https://hitran.org/data/Q/q33.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:37 (file time) |
| `data/hitran/q34.txt` | 89998 | `541cf1e8dc6b7a14` | https://hitran.org/data/Q/q34.txt (total internal partition sum); changes in place at the source | 2026-12-07T06:45:38 (file time) |
| `data/hitran/cia/N2-air_2018.cia` | 1576722 | `13d42dff2c153eac` | https://hitran.org/data/CIA/main/N2-air_2018.cia | 2026-12-07T07:46:37 |
| `data/hitran/cia/N2-H2O_2018.cia` | 219153 | `ded770acfde8b2b1` | https://hitran.org/data/CIA/main/N2-H2O_2018.cia | 2026-12-07T07:46:38 |
| `data/hitran/cia/N2-N2_2021.cia` | 5692968 | `f0525f75c667802e` | https://hitran.org/data/CIA/main/N2-N2_2021.cia (used: N2-air and N2-H2O; N2-N2 is kept as a check) | 2026-12-07T07:46:35 |
| `data/ice/Warren-2008.yml` | 18675 | `a8577eaa1fabb924` | https://raw.githubusercontent.com/polyanskiy/refractiveindex.info-database/37773dce8128ccabcd9d5108d9958d6041244661/database/data/main/H2O/nk/Warren-2008.yml | 2026-12-07T08:06:40 |
| `data/ice/Hale.yml` | 4965 | `df1af6b4352c3378` | https://raw.githubusercontent.com/polyanskiy/refractiveindex.info-database/37773dce8128ccabcd9d5108d9958d6041244661/database/data/main/H2O/nk/Hale.yml | 2026-12-07T08:09:10 |
| `data/mtckd/absco-ref_wv-mt-ckd.nc` | 83576 | `69944eb8b045c268` | https://raw.githubusercontent.com/AER-RC/MT_CKD_H2O/7ef52feaf18fb91eebf565edf67c3ba89126ee0f/data/absco-ref_wv-mt-ckd.nc (fetched from the master branch, which was commit 7ef52feaf18fb91eebf565edf67c3ba89126ee0f ('changes for release of mt4.3', 2024-04-17); the URL names that commit) | 2026-12-07T06:50:19 (file time) |
| `data/igra/raw/USM00072206-data.txt.zip` | 86236205 | `203eeb6df955885b` | https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/USM00072206-data.txt.zip (station period of record; grows daily); changes in place at the source | 2026-12-07T07:04:48 |
| `data/igra/raw/CIM00085586-data.txt.zip` | 17541067 | `dbc38eb0793b6559` | https://www.ncei.noaa.gov/data/integrated-global-radiosonde-archive/access/data-por/CIM00085586-data.txt.zip (station period of record; grows daily); changes in place at the source | 2026-12-07T07:04:55 |
| `data/igra/extracted_CIM00085586_2014-11-11_12Z.csv` | 2484 | `d7da1e89380c3cfe` | made by scripts/soundings.py from the IGRA zip; must not change | 2026-12-08T02:52:23 (file time) |
| `data/igra/extracted_USM00072206_2015-01-21_00Z.csv` | 10172 | `c960fe54b91d110a` | made by scripts/soundings.py from the IGRA zip; must not change | 2026-12-08T02:52:20 (file time) |
| `data/igra/extracted_USM00072206_2015-01-22_00Z.csv` | 9285 | `f63553ca264a0829` | made by scripts/soundings.py from the IGRA zip; must not change | 2026-12-08T02:52:21 (file time) |
| `data/igra/extracted_USM00072206_2015-01-25_00Z.csv` | 9504 | `e66f3289ab42bf1f` | made by scripts/soundings.py from the IGRA zip; must not change | 2026-12-08T02:52:22 (file time) |
| `data/igra/CIM00085586_2014-11-11_12Z.csv` | 1752 | `b5b126d115c51eed` | an earlier extraction of the same sounding, used by soundings.py as a check | 2026-12-07T07:04:27 (file time) |
| `data/igra/USM00072206_2015-01-25_00Z.csv` | 3731 | `f2173167f35084c0` | an earlier extraction of the same sounding, used by soundings.py as a check | 2026-12-07T07:04:27 (file time) |
| `data/geometry/Chile Chopper Track from video GPSTime.kml` | 2455 | `394b8a76cde92b4f` | Sitrec repository, data/chilean/, commit 71cff6a89bc1475df224756de689090cdd187ded | 2026-12-07T07:00:17 (file time) |
| `data/geometry/IB6830 - Incorporating Radar Positions.kml` | 5759 | `c5c6712bada2028f` | Sitrec repository, data/chilean/, commit 71cff6a89bc1475df224756de689090cdd187ded | 2026-12-07T07:00:17 (file time) |
| `data/geometry/GimbalData.csv` | 159756 | `236243e345c9db64` | Sitrec repository, data/gimbal/, commit 71cff6a89bc1475df224756de689090cdd187ded (hand digitization of the Gimbal HUD) | 2026-12-07T07:00:17 (file time) |
| `data/geometry/FramePTS.csv` | 193156 | `8ad3d5da811a9920` | IB6830 reference study (Thermal case, work/ThermalIB6830Reference/analysis, commit 6855273363d8): presentation time of each frame of the IB6830 video | 2026-12-07T07:00:17 (file time) |
| `data/geometry/BlobMeasurements.csv` | 7894 | `27cc7cff706bbe9d` | IB6830 reference study (same commit): glare sizes for each lobe, D50 and D10 | 2026-12-07T07:00:17 (file time) |
| `data/geometry/Measurements.json` | 209795 | `9b6e601bd4a350ac` | IB6830 reference study (same commit): whole-glare half-height sizes and clipping | 2026-12-07T07:00:17 (file time) |
| `data/geometry/ObservedHUDIntervals.json` | 11523 | `f102baba6c4fba5e` | IB6830 reference study (same commit): the camera mode (IR or EO) and the focal length of each frame interval, read from the video's symbology | 2026-12-07T09:05:41 (file time) |
| `data/frames_navair428/frames_manifest.json` | 86060 | `e89cde4167836ee5` | made by scripts/frames_from_navair.py; holds the SHA-256 of each of the 1031 frames (the frames are not in the manifest one by one) | 2026-12-08T02:53:20 (file time) |
| `data/xs_table_cut25.npz` | 158195842 | `f22c3009708b03aa` | SlantPathMwir.py tables --hitran data/hitran --out data/xs_table_cut25.npz | 2026-12-08T02:49:44 (file time) |
| `data/xs_table_fixedcut5.npz` | 158321699 | `f083a921c26ef88b` | SlantPathMwir.py tables --hitran data/hitran --fixed-cut 5 --out data/xs_table_fixedcut5.npz | 2026-12-08T02:50:55 (file time) |

## Inputs that a person supplies

- **2 - GIMBAL.wmv**, SHA-256 `78a347be1bd12e28b26ca435d7bd30f4c746e20b34586d3ff1bd074a62e386cd`: U.S. Navy release of 2020-04-27 (NAVAIR FOIA reading room, https://www.navair.navy.mil/foia/documents). a person downloads it; frames_from_navair.py checks the hash and crops the sensor image.
- **Chilean Navy 13-51-55 from HD 1080p.mp4**, SHA-256 `7260e74fd43e35bc44c49dda8005079a882e44ca1789422b5b5e4a457d935c93`: the Chilean Navy video of IB6830 (11 November 2014), an HD 1080p copy held by the author; the earlier IB6830 study used the same copy. It is the author's copy, with no public source. optional: ib6830_lobe_marks.py, ib6830_core.py, ib6830_lobes.py and ib6830_sources.py read it (IB6830_VIDEO); without it, results/ib6830_*.json and .csv are used as they are.
- **archived X posts**. captured with XPostCapture.py; each folder has a manifest.json of URLs, fetch times and SHA-256.

## Published values in the code

- A340-600 engines (`scripts/common.py`, `A340_ENGINES`): lateral stations 9.37 m (inner) and 19.27 m (outer) from the centerline, and inlet stations 27.32 m and 33.95 m from the nose, from Airbus, "A340-500/-600 Aircraft Characteristics - Airport and Maintenance Planning", July 2023, sections 2-2-0 and 2-12-0. The outer engines' height above the inner ones (0.953 m) comes from Sitrec's 3D model of the aircraft: an estimate.
- Dilution of an engine plume (`scripts/clouds_contrails.py`, `DILUTION_N1`, `DILUTION_P`): N = 7000 (t / 1 s)^0.8 kg of air per kg of fuel, Schumann et al. (1998), Atmospheric Environment 32, 3097-3103. Water emission index 1.25 kg per kg of fuel (`EI_H2O`), the value for kerosene (Schumann 1996).

## Tools

- `SlantPathMwir.py`, `Era5RdaSubset.py`, `MieSpheres.py` and `MultiSourceGlareFit.py`: Sitrec knowledge-base probes (copied to `tools/`). Their SHA-256 at the time of each run is in the `run` record of each result file (`results/*.json`).
- Python packages and versions: the `run` record of each result file.
