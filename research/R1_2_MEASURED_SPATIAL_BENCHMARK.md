# R1.2 — measured spatial nonuniformity and sensor-channel audit

Date: **2026-12-11**. This report contains *independently executed numerical summaries of the original upstream measured IR arrays*, not model predictions.

## Provenance and reproducibility
Upstream `Battery-Intelligence-Lab/pouch-cell-thermal`, checkout `83054d013b288f01e1afa2da7935e0a6a67c6bc6`; analyses run in https://github.com/Open-Energy-Methods/BatteryThermalBench/actions/runs/48806327378 , scripts `spatial_uniform_oracle.py`, `audit_pouch_cell_thermal.py`, `investigate_pouch_anomalies.py`. All 10 synthetic regression tests passed in this run. Full original MAT files are not vendored.

## Corrected data interpretation: electrical channel 4 is **NOT** cell spatial-average T
From original paper, FLIR A35sc IR camera at 0.78 m recorded spatial cell temperatures; independent ±0.1°C RTD behind a felt reference square provided a background/ambient reference. Initial air-conditioned room temperature ~21.7 ±0.74°C; cell painted black emissivity 0.95–0.97.

Our raw `Expivium.mat` fourth temperature channel is almost constant even at 90 A; at 10C charge it changes 22.2211→22.3092°C while the actual `ExpIR.mat` *unmasked spatial average* changes 22.1155→30.2394°C. The IR mean is **+3.5538°C** above channel 4 on average over 10C charge, and up to +7.9302°C in a single frame. These observations support the working hypothesis that channel 4 is a reference/ambient T channel. **Column semantics remain provisional until traced to original acquisition code.** It cannot substitute for measured cell-surface temperature.

## First reproducible, model-free surface benchmark
A spatially uniform (lumped surface) representation assigned the **actual measured pixel mean at each frame**. By least-squares optimality, this is a *best-case, nonpredictive spatial approximation* across included pixels. Compute per-frame RMSE as spatial standard deviation; aggregate all-pixel/time error and raw max−min. This is **not** a model simulation, thermal model error or core-surface gradient. Pixel region supplied by source MAT was used without verified paper mask or smoothing (published contour plots use Gaussian `imgaussfilt` sigma=3).

| charge | N frames | IR frame mean first (°C) | IR frame mean final (°C) | rise in IR mean (°C) | unmasked oracle spatial RMSE over all pixels/time (°C) | max spatial max−min (°C) |
|---|---:|---:|---:|---:|---:|---:|
| 2C | 1810 | 22.1330 | 24.0598 | 1.9267 | 0.1305 | 1.6074 |
| 4C | 892 | 22.5703 | 25.9444 | 3.3741 | 0.1745 | 2.0332 |
| 6C | 587 | 20.7385 | 26.1858 | 5.4473 | 0.2551 | 3.2249 |
| 8C | 436 | 20.5229 | 27.7509 | 7.2280 | 0.3315 | 4.5742 |
| 10C | 348 | 22.1155 | 30.2394 | 8.1239 | 0.3982 | 4.9803 |

**Caveat:** the mean rise is *within each measured experiment*, not across identical starting temperatures. Unequal initial T, IR active-cell crop, smoothing, sensor timing and pixel uncertainty prevent unconditional causal attribution. The oracle result shows that a uniform-surface model cannot represent all pixel temperatures exactly; a spatial model is valuable if hotspots or surface fields are the target. However, the low oracle RMSE compared with some maximum pixel ranges suggests **edge extrema alone must not justify complex modeling**. Observables determine necessary fidelity.

## Discharge QC correction
All 10 records are now structurally inspected. 2C/dch has N=1817, final row index 1816 has nonfinite V and I only; 10C/dch has N=362, final row index 361 has nonfinite V and I only. For electrical analysis, retain N−1 valid paired V/I samples and flag `TERMINAL_ROW_VOLTAGE_CURRENT_NONFINITE`; retain IR temperature and final frame if thermally valid. Do not silently drop entire discharge trajectories. Voltage/I nonfinites occur at exactly the terminal sample in both records. All supplied IR tensors were finite in this audit.

## Paper-level model qualification
- Source: Kumtepeli et al. (2026), J. Power Sources 663, 238764, DOI 10.1016/j.jpowsour.2025.238764, manually read primary HTML.
- 9Ah A123 LFP/Gr pouch 195×145×4.12mm; 52 layers; tabs heat-sunk by copper bars; exposed faces freely cool in room air.
- Main model: spatial 3+0D homogenized multilayer electrochemical–thermal continuum (COMSOL), irreversible+reversible heat, local SOC and spatial conduction; ignores solid/electrolyte diffusion.
- Parameterized using 8C50s short pulses at 30%, 50%, 70% SOC; whole 2–10C CC tests independently used for paper validation.
- Paper's `h≈9.45–9.95 W/m²/K` is fitted, **not an independent measured convection coefficient**; ~187–220 W/m/K effective conductivity estimates are poorly identifiable. Do not claim exact hardware thermal transport properties from these values.
- Author-reported 10C-charge model accuracy <15.5mV and <0.35°C RMSE **not yet reproduced by BatteryThermalBench**. Supplementary Table A1/A2/A3/A4 remains separately unaudited.

## Outcome and next scientific step
1. The source **contains usable time-index-aligned electrical/IR experiment arrays** for all five CC charging rates. It is now a credible experimental benchmark candidate, rather than a mere literature lead.
2. Do **not** train or score models against `Expivium` fourth column as if it were the cell mean.
3. Reconstruct paper's spatial image masks and fixed hot/cold positions, verify source time base and ambient reference RTD, and inspect supplementary parameters and geometry.
4. Implement a verified **spatially aware** reduced model with honest baseline comparison; parameter identification must use only pulse runs and not CC validation cases.
5. Only after a charge/thermal simulation is independently evaluated on held-out CC experiments report numerical model predictive accuracy or cooling implications.

**Gate:** raw-data structure and basic QC PASSED with explicit terminal-row anomalies; physical measurement transformation and original-model reproducibility NOT YET PASSED.
