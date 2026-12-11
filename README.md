# BatteryThermalBench

**Research stage: literature and experimental-data qualification only.**

This independent Open Energy Methods research project is investigating defensible electro-thermal and thermal-management benchmarks for lithium-ion cells and modules under fast charging. **No solver, cooling-performance comparison, validated parameter set, or battery-safety claim exists yet.**

Work begins with a paper-by-paper source review, software and experimental data audit, and a pre-registered verification and validation framework. Only after these are qualified will numerical development start.

- [Research protocol](research/RESEARCH_PROTOCOL.md)
- [Paper-by-paper literature register](research/PAPER_REVIEW_REGISTER.md)
- [Existing software and datasets](research/SOFTWARE_DATA_AUDIT.md)

The repository is not affiliated with or endorsed by DTU or the MSCA TRAIN-FAST project. References to that call describe research motivation only.

- [Direct experimental data audit: Oxford, Stanford and NASA (2026-11-23)](research/DATASET_AUDIT_01_OXFORD_STANFORD_NASA.md)

- [R1 Oxford record QC, anomaly exclusions, pre-registered evaluation splits and raw-data blockers](research/R1_OXFORD_QC_AND_HOLDOUT_PROTOCOL.md)
- [Reproducible structural audit script](scripts/audit_oxford_structural.py)

- [R1 dataset qualification tranche 02: 10C spatial thermography, P42A pulse measurements, Chen, pack and core sensors](research/R1_DATASET_QUALIFICATION_TRANCHE_02.md)

## R1.1 — high-rate experimental-source qualification (2026-12-11)
The original Battery Intelligence Lab 2C, 4C, 6C, 8C and 10C electrical MAT files and the 10C IR MAT file have been verified as GitHub objects, but **not yet numerically reproduced locally**.
- [Experimental source-file verification and scientific decision](research/R1_1_HIGH_RATE_SOURCE_AUDIT.md)
- [Read-only MATLAB data QC script](scripts/audit_pouch_cell_thermal.py)
- [Synthetic regression tests](tests/test_audit_pouch_cell_thermal.py)

No model has been calibrated; no independent thermal-model validation or cooling-system comparison exists. No raw third-party data are vendored.

## R1.1 measured-data qualification, executed 2026-12-11
- [Executed source-array audit and exact upstream provenance](research/R1_1_EXECUTED_HIGH_RATE_QC_RESULTS.md)
- [Manual review of Kumtepeli et al. (2026) primary paper](research/PAPER_KUMTEPELI_2026_PRIMARY_MANUAL_AUDIT.md)
- [Detailed nonfinite terminal-row and IR reference-temperature diagnostics](scripts/investigate_pouch_anomalies.py)
- [Best-possible uniform-surface temperature representation benchmark](scripts/spatial_uniform_oracle.py)
- [Reproducible upstream-data GitHub Actions workflow](.github/workflows/upstream-data-audit.yml)

The original 2C and 10C discharge arrays contain one nonfinite terminal voltage/current row each, not a fully invalid experiment. The electrical-file fourth-temperature channel is **not yet qualified as mean battery surface temperature**; measured surface arrays are provided in `ExpIR.mat`. The paper's ambient reference temperature measurement is a likely explanation, requiring source-code confirmation.

## R1.2 — experimentally observed IR nonuniformity (executed)
[Measured 2C–10C IR means, spatial representation lower bound, terminal-sample QC, and original-paper methodology](research/R1_2_MEASURED_SPATIAL_BENCHMARK.md). This is **an experimental-data analysis and a nonpredictive spatial-oracle benchmark**, not an electro-thermal simulation or cooling validation. Reproduction: [GitHub Actions run 48806327378](https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48806327378).
