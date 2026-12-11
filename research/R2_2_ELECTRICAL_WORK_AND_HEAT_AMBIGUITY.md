# R2.2 — electrical heat-source ambiguity and work ledger

## Prior executed evidence
Run 48826629237, commit 0025a5d7479394c511e216a2ccfe54397047d157: 36 tests passed; all 24 conditional calibration fits converged with full local numerical rank and no active bounds; 48 lower-rate transfer diagnostics executed. Midpoint, nominal initial SOC one-RC results:

| Nominal SOC | 8C temporal tail RMSE mV | 2C transfer after burn-in mV | 4C transfer after burn-in mV | R0 mOhm | R1 mOhm |
|---|---:|---:|---:|---:|---:|
|30|5.151|11.796|9.590|0.886|0.823|
|50|4.397|11.773|7.304|0.862|0.754|
|70|4.421|11.367|7.224|0.863|0.641|

Directional nominal SOC R0=0.456/0.550/0.542 mOhm; tail RMSE 5.470/4.377/4.324 mV. Do not select OCP model using diagnostic transfer records without relabeling them. Timing remains inferred, no independent-cell validation.

## New energy accounting
The exact constant-parameter RC resistor heat is integral(I^2 R0 + p^2/R1) dt. Its polarization work is integral(I*p)dt, with the difference stored in C1. Choose midpoint pseudo-OCP as a bookkeeping reference, not a proven equilibrium OCV. On each left-held measured interval:
W_obs_mid = Q_ohmic + Q_RC + delta_E_RC + W_branch + W_bias + W_residual + W_sampling.
W_branch=I*(U_selected-U_mid)*dt. W_sampling reconciles left-sampled polarization power with exact continuous integration. W_bias and W_residual are signed bookkeeping terms, not heat. Branch work may reflect hysteresis, relaxation, coordinate error or other model discrepancy; it is NOT automatically irreversible heat. Even a closed charge loop does not establish a heat partition without a thermodynamic hysteresis model. Report resistor-only and resistor-plus-branch-work separately as conditional scenarios, not rigorous lower/upper bounds.

Reuse all 12 one-RC fits from corrected pulse transfer JSON. Propagate initial polarization through training interval and account only on tail intervals [2000,2499), 499 s conditional. No target voltage fitting; observed voltage only enters residual work. Same measured current and reference definition within each SOC convention. Verify algebraic closure and independent stored-energy endpoint identity; synthetic checks for steady, direction-dependent reference, bias/residual, zero-current relaxation and invalid window. No CC reads. No calorimetry, entropy mapping, thermal boundary fit or safety claim. The electrical ledger is a necessary diagnostic, not validation of physical heat generation. Source paper DOI 10.1016/j.jpowsour.2025.238764.

## Next gate
Inspect executed ledger, quantify scenario sensitivity, and qualify ambient channel and electrode entropy coordinates before thermal estimation. Consider fitting effective thermal response with explicit boundary/heat scenarios only after declaring assumptions; report conditional parameter uncertainty, not independently measured properties.
