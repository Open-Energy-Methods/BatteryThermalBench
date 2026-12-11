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
