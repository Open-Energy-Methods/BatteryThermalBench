# R1.1 — first *executed* upstream 2C–10C dataset QC
Date 2026-12-11. The source checkout + Python audit ran successfully through GitHub Actions against the **actual public source**, without redistribution of raw data.

## Reproduction/provenance
- Original: https://github.com/Battery-Intelligence-Lab/pouch-cell-thermal
- Upstream exact Git commit: `83054d013b288f01e1afa2da7935e0a6a67c6bc6`
- Our workflow: `.github/workflows/upstream-data-audit.yml`
- Run #1: https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48805452659
- Run #2 (detailed logs): https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48805617593
- Derived QC-only artifact: https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48805617593/artifacts/16533751856
- Five synthetic structural-QC tests passed on GitHub Actions. This does **not** mean any physics solver has been validated.

## Direct observations from source MAT files
All charge runs have uniquely identified N×4 electrical signal arrays and 95×71×N infrared arrays. The one-dimensional sample index increased by exactly one, but **seconds per sample remain unverified**. The tabulated current values are extrema, not proof of constant current throughout every record.

| source case | N electrical/IR frames | peak positive charge current (A) | electrical mean-T range (°C) | max IR spatial max−min (°C) | QC state |
|---|---:|---:|---|---:|---|
| 2C/ch | 1810 | 17.395 | 22.1986–22.3703 | 1.6074 | structural only |
| 4C/ch | 892 | 36.054 | 22.5921–22.7609 | 2.0332 | structural only |
| 6C/ch | 587 | 54.069 | 20.9317–21.0952 | 3.2249 | structural only |
| 8C/ch | 436 | 72.182 | 20.7140–20.8732 | 4.5742 | structural only |
| 10C/ch | 348 | 90.205 | 22.2211–22.3092 | 4.9803 | structural only |

Spatial range is maximum of each image's peak pixel minus minimum pixel, then maximum across frames. No emissivity or pixel masks verified. **Do not call this core–surface gradient or thermal-model error.**
A monotonic trend is present in these *raw extrema*, but different starting/ambient temperatures and unknown image regions mean that a physical C-rate causal inference is not yet warranted.

Other source records:
- 2C/dch: **QC_EXCEPTION**, nonfinite values in at least one of the N×4 electrical signal columns; raw row locations and signal identities not yet recovered.
- 4C/dch, 6C/dch, 8C/dch: structural inspection succeeded, with zero-adjacent positive current values causing a mixed-current-sign warning during overall negative-current discharge.
- 10C/dch: **QC_EXCEPTION**, nonfinite values in electrical signal array.
- These exceptions are not discarded or silently repaired. Missingness pattern must be identified before discharge use.

## Scientific checks still needed
1. Inspect upstream paper methods for the actual time base, thermography acquisition and conversion, emissivity, masks, thermal boundary, sensor placement, and authors' uncertainty. Do not equate `Sample` with elapsed seconds without confirmation.
2. **Investigate electrical mean-T stability**: fourth-column mean temperature spans only ~0.1–0.17°C even at 90 A, while IR spatial max–min is up to ~5°C. Could involve separate acquisition/processing; require original protocol, synchronization and timewise IR average comparison before interpreting.
3. Investigate nonfinites in 2C/dch and 10C/dch, including count, column, index and whether missing IR frames correspond.
4. Calculate within-image masked mean, quantiles and hotspot locations only with known active-cell pixels; document image crop. Do not fit thermal properties from raw pixel extremes alone.
5. Pre-register pulse calibration vs whole-current-profile validation. Author paper says short square wave (~±5% SOC at predefined SOC) was used for parameterization and full 2–10C profiles for independent validation. We must not assume our eventual split reproduces authors' independent fitting.
6. Only implement scientifically justified model and compare measured voltage, spatial surface T, and time traces; no cooling architecture conclusion.
7. Identify dataset license explicitly before derivative redistribution.

## Decision
**R1.1 advanced from 'data identified' to 'raw experimental arrays computationally inspected'.** All five charging electrical + IR arrays structurally accessible and parsed; two discharge cases need QC resolution. **Physical boundary qualification, calibration, validation split and model reproduction remain open; R1 not yet passed.**
