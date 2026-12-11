# R1.1 — A123 high-rate pouch-cell dataset, source-file verification and audit protocol

**Date:** 2026-12-11. **Status:** source files verified on GitHub, numerical QC not yet executed on full raw dataset. No fitting, simulation, model reproduction, or validated XFC cooling claims.

## Evidence checked directly
Source: https://github.com/Battery-Intelligence-Lab/pouch-cell-thermal
Paper: https://doi.org/10.1016/j.jpowsour.2025.238764 (publication text must be checked before thermal model boundary selection).
The repository README states:
- `data/exp/CC/{2,4,6,8,10}C/{ch,dch}/Expivium.mat`: N-by-4 sample, voltage, current, mean surface T.
- Corresponding `ExpIR.mat`: Ny-by-Nz-by-N spatial infrared temperature field.
- 1C CC data omitted because of a camera calibration defect.
- Short square-wave pulse tests at SOC 30%, 50%, 70%.

**GitHub connector directly accessed the actual 5 charging Expivium MAT file blobs** (not inferred from README). Approximate packed binary byte sizes, based on GitHub content base64:

| charge | file | Git blob SHA | bytes |
|---|---|---|---:|
| 2C | `data/exp/CC/2C/ch/Expivium.mat` | `a4eddfd7b44733ce3ccd898e3e6af8da452585c9` | 31843 |
| 4C | `data/exp/CC/4C/ch/Expivium.mat` | `96c629086680b34fa51960146fe3f350a3bd158b` | 17014 |
| 6C | `data/exp/CC/6C/ch/Expivium.mat` | `f1cbe7895df2a717ec2a51a1d10736c0a9810ef7` | 11960 |
| 8C | `data/exp/CC/8C/ch/Expivium.mat` | `ce73ddc5da810589a2e0aed22331cc553e943402` | 9345 |
| 10C | `data/exp/CC/10C/ch/Expivium.mat` | `8ecbde359b7ceec0693cf7fb4314cb4248834c99` | 7325 |

**IR file verified:** `data/exp/CC/10C/ch/ExpIR.mat`, blob SHA `427e7dc84aef7baf02e61780805f813691d5a9fa`, ~2.7MB. These are *Git blob SHA identifiers*, not SHA-256 file digest and not proof of numeric content validity. Base64 header identified MATLAB 5 .mat format. The environment used for this review cannot DNS-resolve github.com for `git clone`; therefore full local binary acquisition and analysis were not achieved.

## New reproducible audit
`scripts/audit_pouch_cell_thermal.py`:
- Looks for all ten CC `2–10C × (ch,dch)` source pairs.
- Locates uniquely defined N×4 electrical matrix, checks finite measurements, sample indexing, broad voltage/temperature plausibility, and current sign changes.
- Locates unique 3D IR tensor, checks finite values and broad temperature plausibility, identifies time dimension **only if unambiguous** against electrical sample count, reports per-frame *spatial max–min* when time axis uniquely matches.
- Hashes individual accessible source files with SHA-256, records shape, variable name and explicit source metadata gaps.
- **Does not** interpret `Sample` as elapsed seconds, infer SOC, silently reshape data, infer pixel spacing, integrate heat generation, fit parameters or claim synchronisation.
- If missing/ambiguous, reports an explicit blocker rather than fabricating a result.

Local commands with downloaded source repository:
```bash
python -m pip install numpy scipy pytest
python -m pytest -q tests/test_audit_pouch_cell_thermal.py
python scripts/audit_pouch_cell_thermal.py /path/to/pouch-cell-thermal/data/exp --output output/pouch_cell_audit.json
```

**Tests:** synthetic test cases have been committed. No local test run on the original raw data was completed in this session; do not describe the audit as having passed measured-data QC.

## Must resolve before model development
1. Retrieve repository files, record immutable source commit and SHA-256, inspect MATLAB variable names, units and sizes. Check whether IR frames are aligned with electrical measurements.
2. Extract experimental cell geometry, cooling boundary, mounting, reference temperature, time sampling, emissivity calibration, thermography window and masks from original publication/supplement.
3. Identify charge SOC windows and whether the nominal 10C profile was terminated early; do not equate 10C label with completed full-charge delivery.
4. Pre-register holdouts by experiment not individual pixel/time sample, with controls for calibration overlap with original model fitting.
5. Establish physically comparable no-fit electrical and thermal baselines and error definitions (surface mean, spatial RMS, peak, hotspot location).
6. Attempt published model reproduction **only after** the above are confirmed and after original model/materials are available. Authors' claimed error is not our reproduction.
7. Acquire measured **flow, pressure, auxiliary power and cooling boundaries** before architecture comparison.

## Scientific decision
**R1.1: partial qualification only.** Original experiment files are present and an audit procedure exists. The raw-array QC and published thermal-model reproduction remain unexecuted. This does not constitute a validated electro-thermal model.
