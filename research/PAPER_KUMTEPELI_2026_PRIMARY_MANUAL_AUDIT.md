# Primary paper manual audit — Kumtepeli et al. (2026)
**Completed 2026-12-11.** Full accessible HTML main-text inspected section by section (Introduction; Experiments; equations/model; parameter estimation; results; limitations; conclusion). **Supplementary material Table A1/A2/A3/A4 PDF not individually inspected** in this tranche; do not claim a cover-to-cover supplement review.

**Citation:** V. Kumtepeli, M. E. Wojtala, E. C. Tredenick, C. W. Monroe, D. A. Howey, *Electrochemical–thermal modelling of high power Li-ion pouch cells*, *Journal of Power Sources* 663 (2026), article 238764. DOI https://doi.org/10.1016/j.jpowsour.2025.238764 . HTML source: https://www.sciencedirect.com/science/article/pii/S037877532502600X . Open-access article, CC BY 4.0 (paper license); verify separate original experimental dataset license before redistribution.

## What was measured
- 9 Ah high-power A123 Systems LFP/graphite pouch cell, 195 × 145 × 4.12 mm; 52 layers. The paper compares its electrode geometry with a 20 Ah A123 energy pouch cell.
- Ivium Octoboost 16000, six 16 A channels paralleled to 96 A, 16 mm² electrical leads. Copper terminal bars double as tab heat sinks; acrylic holder leaves largest pouch faces exposed to room air.
- FLIR A35sc infrared camera at 0.78 m. Black Krylon paint emissivity 0.95–0.97; independent Omega P-M class A RTD (±0.1°C) behind reference felt square provided reference/background ambient temperature. Air-conditioned isolated room; **initial temperatures 21.7°C ± 0.74°C**, not fixed equal across all runs. Original paper Figure 1 documents physical fixture and IR view.
- Gaussian spatial image smoothing (MATLAB `imgaussfilt` sigma=3) used for contour plots, e.g. Figure 2. A raw array image's pixel extrema will **not equal smoothed published extrema**.
- Pulse: 2C and 4C square wave, 100 s; 8C 50 s, at 30%, 50%, 70% SOC. Only 8C pulses actually used to fit due to stronger thermal SNR.
- Whole-current charge and discharge at 2C, 4C, 6C, 8C, 10C were **entirely held out** by the paper's authors from model parameter optimization.

## Governing physics and assumptions
- Homogenized multi-layer 3D pouch including anode/cathode, current collectors, tabs and copper bars. Separator enforced as interface boundary condition, not explicit volume.
- Local heat equation: volumetric effective heat storage equals in-plane conduction plus electronic/electrolyte Joule dissipation, kinetic irreversible reaction heat and entropic reversible heat. Surface Newton boundary h(T−T∞).
- Local fractional SOC evolves via reaction current; conduction/charge conservation in solid and electrolyte. Linearized Butler–Volmer. **No explicit solid diffusion or electrolyte transport**.
- Uses full-cell pseudo-OCP rather than separate electrode OCP. During pulse fitting, local OCP linearization; for full CC validation, measured full pseudo-OCP and external SOC-dependent reaction entropy substituted. Charge/discharge OCP hysteresis treated separately by pseudo-OCP curves; full dynamic hysteresis omitted.
- Model is not identical to a simple ECM or 2-node surface model; a 3+0D spatial model can create surface hot-spot movement.
- Thermal boundary `h` was **fitted** (~9.45–9.95 W/m²/K across SOC anchor points), not an independently measured convection coefficient. The fitted effective in-plane `k` (187, 220, 218 W/m/K) has **poor identifiability**; authors warn of artificially high values from parameter insensitivity. Never transplant those numbers as measured material properties.
- Exchange current `a i0` fixed at upper bound 500 A/cm³; ionic conductivity and exchange current not independently identifiable. Other parameters were correlated; authors discuss SOC-varying `Cp` and conductivity as possibly unphysical effects of hysteresis and sensitivity.
- Pulse optimization in MATLAB/COMSOL LiveLink, minimizing normalized errors in voltage, spatially averaged surface T, and fixed hot/cold-point temperatures. Predicted model uses COMSOL; original GitHub repository currently directly shows **data files**, but executable original COMSOL model code was not verified in the publicly inspected paths.

## Original authors' quantitative observations
- At 10C discharge, surface average increased by ~10.5°C in under 6 minutes; spatial max−min at end ~5.8°C; 77% of visible cell area within 1.5°C of surface maximum (paper Section 4.1).
- For 10C charging, authors report validation voltage RMSE <15.5 mV and thermal RMSE <0.35°C, but the complete numerical breakdown is in supplemental Table A4 (not yet audited).
- Authors acknowledge model shortcomings near terminal SOC, imperfect reversible heat reproduction, uncertain initial stoichiometry, fitted thermal properties lack sensitivity, and nonunique kinetic parameters.

## Critical new cross-check from *our actual executed raw dataset QC*
Experiment 10C/ch `Expivium.mat` has **348 rows**, peak 90.2048 A, and the 4th column spans **22.2211–22.3092°C**. But unmasked pixel mean of corresponding `ExpIR.mat` differs from the 4th channel by mean **+3.5538°C** (RMSE 4.4027°C; instantaneous max difference +7.9302°C). The 2C/ch difference mean +0.7772°C and max +1.8225°C. This systematic increasing difference is **incompatible with treating column 4 as the IR field's spatial-average cell temperature** without correction. Original paper documents an independent, nearly stable ambient RTD used for IR calibration: **working interpretation: column 4 likely reference/ambient channel**, but name and pipeline must be traced in original MATLAB acquisition source before a final semantic classification.

**Do not use the fourth column as measured cell surface temperature in model fitting.** For now only `ExpIR.mat` represents spatially resolved cell T; define cell mask, smoothing, calibration, spatial averaging and source conversion before model validation.

Two apparent dataset anomalies: 2C/dch and 10C/dch have one nonfinite *voltage* and *current* at their very last sample (row 1816 and 361, zero-indexed). Temperature and IR cells finite. Exclude exactly the terminal invalid VI row from electrical residuals only (if validated); do not remove entire discharge traces, silently interpolate, or drop IR frames.

## Scientific decision
**Do not yet build a physics fit on `Expivium` fourth temperature channel.** First reproduce image-derived mean/peak/cold tracks with paper's mask and raw-vs-Gaussian smoothing conventions; verify timestamps and ambient baseline. Then implement baseline geometry-informed spatial model rather than expecting lumped two-node model to resolve measured in-plane hot spots. An ECM/lumped model can remain a transparent low-fidelity benchmark, not an equivalent substitute for authors' 3+0D model.

## Remaining primary evidence dependency
Supplementary Table A1 exact run conditions, Table A2 physical coefficients and geometry, Table A3 fitting errors, Table A4 holdout errors, full source dataset README / file license, original COMSOL geometry/mesh/parameters if publicly available.
